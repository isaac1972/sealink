"""SQLite storage: connection factory, schema migrations and small helpers.

One database file per deployment, opened in WAL mode so readers never block
the ingest writer. Connections are created per request (opening SQLite costs
a fraction of a millisecond at this scale), which keeps threading trivial.
"""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 2

_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE users (
            id            INTEGER PRIMARY KEY,
            email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
            name          TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin      INTEGER NOT NULL DEFAULT 0,
            telegram_chat_id TEXT NOT NULL DEFAULT '',
            disabled      INTEGER NOT NULL DEFAULT 0,
            created_at    INTEGER NOT NULL
        );

        CREATE TABLE boats (
            id         INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            profile    TEXT NOT NULL DEFAULT 'harbor'
                       CHECK (profile IN ('harbor', 'navigation', 'storage')),
            settings   TEXT NOT NULL DEFAULT '{}',
            anchor     TEXT,
            created_at INTEGER NOT NULL
        );

        CREATE TABLE memberships (
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            boat_id    INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            role       TEXT NOT NULL CHECK (role IN ('owner', 'skipper', 'mechanic', 'viewer')),
            notify_email   INTEGER NOT NULL DEFAULT 1,
            notify_telegram INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (user_id, boat_id)
        );

        CREATE TABLE gateways (
            id         TEXT PRIMARY KEY,
            boat_id    INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            name       TEXT NOT NULL DEFAULT 'Gateway',
            token_hash TEXT NOT NULL UNIQUE,
            firmware   TEXT NOT NULL DEFAULT '',
            last_seen  INTEGER,
            created_at INTEGER NOT NULL
        );

        -- node_id 0 is the gateway's own telemetry. One row per device with
        -- its latest state; history lives in packets/measurements.
        CREATE TABLE nodes (
            boat_id     INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id     INTEGER NOT NULL,
            name        TEXT NOT NULL DEFAULT '',
            kind        TEXT NOT NULL DEFAULT 'node',
            last_seq    INTEGER,
            last_boot   INTEGER,
            last_msg    INTEGER,
            flags       INTEGER NOT NULL DEFAULT 0,
            v_batt_mv   INTEGER NOT NULL DEFAULT 0,
            rssi        INTEGER NOT NULL DEFAULT 0,
            snr_x4      INTEGER NOT NULL DEFAULT 0,
            state       TEXT NOT NULL DEFAULT '{}',
            last_seen   INTEGER,
            ingested_at INTEGER,
            boot_count  INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (boat_id, node_id)
        );

        CREATE TABLE packets (
            id          INTEGER PRIMARY KEY,
            boat_id     INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id     INTEGER NOT NULL,
            boot        INTEGER NOT NULL,
            seq         INTEGER NOT NULL,
            msg_type    INTEGER NOT NULL,
            flags       INTEGER NOT NULL,
            v_batt_mv   INTEGER NOT NULL,
            rssi        INTEGER NOT NULL,
            snr_x4      INTEGER NOT NULL,
            ts          INTEGER NOT NULL,
            ts_quality  INTEGER NOT NULL,
            ingested_at INTEGER NOT NULL,
            gateway_id  TEXT NOT NULL,
            UNIQUE (boat_id, node_id, boot, seq, ts)
        );
        CREATE INDEX packets_ts ON packets(boat_id, ts);

        CREATE TABLE measurements (
            id      INTEGER PRIMARY KEY,
            boat_id INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id INTEGER NOT NULL,
            ts      INTEGER NOT NULL,
            metric  TEXT NOT NULL,
            channel INTEGER,
            value   REAL NOT NULL
        );
        CREATE INDEX measurements_series ON measurements(boat_id, node_id, metric, channel, ts);
        CREATE INDEX measurements_ts ON measurements(ts);

        -- Current (unresolved) alerts, one row per boat/node/rule.
        CREATE TABLE alerts (
            id             INTEGER PRIMARY KEY,
            boat_id        INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id        INTEGER NOT NULL,
            rule           TEXT NOT NULL,
            severity       TEXT NOT NULL CHECK (severity IN ('critical', 'warning', 'info')),
            state          TEXT NOT NULL CHECK (state IN ('open', 'ack')),
            value          REAL,
            detail         TEXT NOT NULL DEFAULT '',
            opened_at      INTEGER NOT NULL,
            last_notified  INTEGER,
            last_value_at  INTEGER NOT NULL,
            acked_by       INTEGER REFERENCES users(id),
            acked_at       INTEGER,
            UNIQUE (boat_id, node_id, rule)
        );

        CREATE TABLE alert_log (
            id       INTEGER PRIMARY KEY,
            boat_id  INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id  INTEGER NOT NULL,
            rule     TEXT NOT NULL,
            action   TEXT NOT NULL,
            severity TEXT NOT NULL,
            value    REAL,
            detail   TEXT NOT NULL DEFAULT '',
            user_id  INTEGER,
            at       INTEGER NOT NULL
        );
        CREATE INDEX alert_log_boat ON alert_log(boat_id, at);

        CREATE TABLE events (
            id      INTEGER PRIMARY KEY,
            boat_id INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            node_id INTEGER,
            at      INTEGER NOT NULL,
            kind    TEXT NOT NULL,
            message TEXT NOT NULL
        );
        CREATE INDEX events_boat ON events(boat_id, at);

        CREATE TABLE sessions (
            token_hash TEXT PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            ip         TEXT NOT NULL DEFAULT '',
            user_agent TEXT NOT NULL DEFAULT ''
        );

        -- Notification outbox: written in the same transaction as the alert,
        -- delivered by the worker thread, retried with backoff.
        CREATE TABLE notifications (
            id            INTEGER PRIMARY KEY,
            boat_id       INTEGER NOT NULL REFERENCES boats(id) ON DELETE CASCADE,
            user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            alert_id      INTEGER,
            kind          TEXT NOT NULL CHECK (kind IN ('telegram', 'email')),
            target        TEXT NOT NULL,
            subject       TEXT NOT NULL,
            body          TEXT NOT NULL,
            status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'sent', 'failed')),
            attempts      INTEGER NOT NULL DEFAULT 0,
            next_attempt  INTEGER NOT NULL,
            error         TEXT NOT NULL DEFAULT '',
            created_at    INTEGER NOT NULL,
            sent_at       INTEGER
        );
        CREATE INDEX notifications_pending ON notifications(status, next_attempt);
        """,
    ),
    (
        2,
        """
        CREATE TABLE login_throttle (
            key       TEXT PRIMARY KEY,
            failures  INTEGER NOT NULL DEFAULT 0,
            locked_until INTEGER NOT NULL DEFAULT 0,
            touched_at INTEGER NOT NULL DEFAULT 0
        );
        """,
    ),
]


def now() -> int:
    return int(time.time())


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=10, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def migrate(conn: sqlite3.Connection) -> list[int]:
    """Applies pending migrations; returns the versions applied."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    applied: list[int] = []
    for target, sql in _MIGRATIONS:
        if target <= version:
            continue
        conn.execute("BEGIN IMMEDIATE")
        try:
            # executescript() would commit the open transaction first, so the
            # statements run one by one instead. Comment lines are dropped
            # first: a ";" inside a comment would otherwise split a statement.
            clean = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
            for statement in clean.split(";"):
                if statement.strip():
                    conn.execute(statement)
            conn.execute(f"PRAGMA user_version={target}")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
        applied.append(target)
        version = target
    return applied


@contextmanager
def write_tx(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Serialises writers up front so SQLite never fails mid-transaction.

    Re-entrant: a call made while the connection already holds a transaction
    joins it instead of opening a nested one.
    """
    owns = not conn.in_transaction
    if owns:
        conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except Exception:
        if owns:
            conn.execute("ROLLBACK")
        raise
    else:
        if owns:
            conn.execute("COMMIT")


def dumps(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def loads(text: str | None, default: Any = None) -> Any:
    if not text:
        return default
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return default
