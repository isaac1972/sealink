"""Background worker: alert watchdog, notification delivery, housekeeping.

A single daemon thread inside the API process. It re-evaluates every boat's
rules once a minute (devices going silent produce no ingest to trigger it),
delivers queued Telegram/Email notifications with backoff, and prunes old
data. The ingest endpoint pokes it so fresh alerts are delivered at once.
"""

from __future__ import annotations

import logging
import smtplib
import sqlite3
import ssl
import threading
import time
import urllib.parse
import urllib.request
from email.message import EmailMessage
from urllib.parse import unquote, urlparse

from . import alerts, db
from .db import write_tx
from .settings import Settings

log = logging.getLogger("boatmon.worker")

# Seconds to wait before retry 1, 2, 3, 4 and 5; afterwards the row is marked failed.
RETRY_DELAYS = (20, 120, 600, 3600, 6 * 3600)


# ------------------------------------------------------------------ senders


def send_telegram(bot_token: str, chat_id: str, text: str) -> None:
    if not bot_token:
        raise RuntimeError("Telegram bot token non configurato")
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "disable_web_page_preview": "1"}).encode()
    request = urllib.request.Request(
        "https://api.telegram.org/bot%s/sendMessage" % bot_token,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        payload = response.read().decode("utf-8", "replace")
    if '"ok":true' not in payload:
        raise RuntimeError("Telegram ha rifiutato il messaggio: %s" % payload[:200])


def send_email(smtp_url: str, from_addr: str, to_addr: str, subject: str, body: str) -> None:
    parsed = urlparse(smtp_url)
    secure = parsed.scheme == "smtps"
    host, port = parsed.hostname, parsed.port or (465 if secure else 587)
    if not host:
        raise RuntimeError("URL SMTP non valido")
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = from_addr, to_addr, subject
    message.set_content(body)
    context = ssl.create_default_context()
    if secure:
        server: smtplib.SMTP = smtplib.SMTP_SSL(host, port, context=context, timeout=20)
    else:
        server = smtplib.SMTP(host, port, timeout=20)
        server.starttls(context=context)
    try:
        if parsed.username:
            server.login(unquote(parsed.username), unquote(parsed.password or ""))
        server.send_message(message)
    finally:
        server.quit()


# ------------------------------------------------------------------ delivery


def deliver_pending(conn: sqlite3.Connection, settings: Settings, limit: int = 20) -> int:
    now = db.now()
    rows = conn.execute(
        "SELECT * FROM notifications WHERE status = 'pending' AND next_attempt <= ? ORDER BY id LIMIT ?", (now, limit)
    ).fetchall()
    delivered = 0
    for row in rows:
        # Count the attempt before trying so a crash cannot loop forever.
        with write_tx(conn):
            conn.execute("UPDATE notifications SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
        attempts = row["attempts"] + 1
        try:
            if row["kind"] == "telegram":
                send_telegram(settings.telegram_bot_token, row["target"], row["body"])
            else:
                send_email(settings.smtp_url, settings.email_from, row["target"], row["subject"], row["body"])
        except Exception as exc:  # network/provider errors: back off and retry
            log.warning("notification %d to %s failed (attempt %d): %s", row["id"], row["kind"], attempts, exc)
            with write_tx(conn):
                if attempts > len(RETRY_DELAYS):
                    conn.execute(
                        "UPDATE notifications SET status = 'failed', error = ? WHERE id = ?", (str(exc)[:200], row["id"])
                    )
                else:
                    conn.execute(
                        "UPDATE notifications SET next_attempt = ?, error = ? WHERE id = ?",
                        (now + RETRY_DELAYS[attempts - 1], str(exc)[:200], row["id"]),
                    )
            continue
        with write_tx(conn):
            conn.execute("UPDATE notifications SET status = 'sent', sent_at = ?, error = '' WHERE id = ?", (now, row["id"]))
        delivered += 1
    return delivered


# ------------------------------------------------------------------ worker


def housekeeping(conn: sqlite3.Connection, settings: Settings) -> None:
    cutoff = db.now() - settings.retention_days * 86400
    with write_tx(conn):
        conn.execute("DELETE FROM measurements WHERE ts < ?", (cutoff,))
        conn.execute("DELETE FROM packets WHERE ts < ?", (cutoff,))
        conn.execute("DELETE FROM events WHERE at < ?", (cutoff,))
        conn.execute("DELETE FROM alert_log WHERE at < ?", (cutoff,))
        conn.execute("DELETE FROM notifications WHERE status != 'pending' AND created_at < ?", (db.now() - 30 * 86400,))
        conn.execute("DELETE FROM login_throttle WHERE touched_at < ?", (db.now() - 3600,))


class Worker(threading.Thread):
    def __init__(self, settings: Settings, interval: float = 30.0) -> None:
        super().__init__(name="boatmon-worker", daemon=True)
        self.settings = settings
        self.interval = interval
        self.wake = threading.Event()
        self.stopping = threading.Event()
        self._last_housekeeping = 0.0

    def poke(self) -> None:
        """Called by the ingest endpoint right after a commit."""
        self.wake.set()

    def stop(self) -> None:
        self.stopping.set()
        self.wake.set()

    def run(self) -> None:
        while not self.stopping.is_set():
            self.wake.wait(self.interval)
            self.wake.clear()
            if self.stopping.is_set():
                break
            conn = db.connect(self.settings.db_path)
            try:
                self.tick(conn)
            except Exception:
                log.exception("worker tick failed")
            finally:
                conn.close()

    def tick(self, conn: sqlite3.Connection) -> None:
        now = db.now()
        for boat in conn.execute("SELECT id FROM boats").fetchall():
            alerts.evaluate_boat(conn, boat["id"], now)
        deliver_pending(conn, self.settings)
        if time.monotonic() - self._last_housekeeping > 3600:
            self._last_housekeeping = time.monotonic()
            housekeeping(conn, self.settings)
            from . import security

            with write_tx(conn):
                security.purge_expired_sessions(conn)
