"""Passwords, sessions, login throttling and access-control dependencies."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Iterator

from fastapi import Depends, HTTPException, Request

from . import db
from .settings import Settings
from .thresholds import load_thresholds

SESSION_COOKIE = "sealink_session"
ROLES = ("owner", "skipper", "mechanic", "viewer")

# Login throttling: 5 failures lock the account/IP pair for 15 minutes.
MAX_FAILURES = 5
LOCK_SECONDS = 900

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_MAXMEM = 64 * 1024 * 1024


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=32, maxmem=_MAXMEM)
    return "scrypt$%d$%d$%d$%s$%s" % (
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode(),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "scrypt":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(password.encode(), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected), maxmem=_MAXMEM)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ------------------------------------------------------------------ sessions


def create_session(conn: sqlite3.Connection, user_id: int, days: int, ip: str, user_agent: str) -> str:
    token = new_token()
    ts = db.now()
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at, ip, user_agent) VALUES (?, ?, ?, ?, ?, ?)",
        (token_hash(token), user_id, ts, ts + days * 86400, ip[:64], user_agent[:200]),
    )
    return token


def user_for_session(conn: sqlite3.Connection, token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    row = conn.execute(
        "SELECT u.id, u.email, u.name, u.is_admin, u.telegram_chat_id, s.expires_at "
        "FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.token_hash = ? AND u.disabled = 0",
        (token_hash(token),),
    ).fetchone()
    if row is None or row["expires_at"] < db.now():
        return None
    return row


def delete_session(conn: sqlite3.Connection, token: str | None) -> None:
    if token:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))


def purge_expired_sessions(conn: sqlite3.Connection) -> int:
    cursor = conn.execute("DELETE FROM sessions WHERE expires_at < ?", (db.now(),))
    return cursor.rowcount


# ---------------------------------------------------------------- throttling


def locked_for(conn: sqlite3.Connection, key: str) -> int:
    row = conn.execute("SELECT locked_until FROM login_throttle WHERE key = ?", (key,)).fetchone()
    if row is None:
        return 0
    remaining = row["locked_until"] - db.now()
    return remaining if remaining > 0 else 0


def register_failure(conn: sqlite3.Connection, key: str) -> int:
    """Records a failed login; returns the lock duration once the threshold is hit."""
    ts = db.now()
    row = conn.execute("SELECT failures, touched_at FROM login_throttle WHERE key = ?", (key,)).fetchone()
    # Failures older than two lock windows no longer count towards the threshold.
    failures = (row["failures"] if row and ts - row["touched_at"] < LOCK_SECONDS * 2 else 0) + 1
    locked_until = 0
    if failures >= MAX_FAILURES:
        locked_until = ts + LOCK_SECONDS
        failures = 0
    conn.execute(
        "INSERT INTO login_throttle (key, failures, locked_until, touched_at) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(key) DO UPDATE SET failures = excluded.failures, locked_until = excluded.locked_until, "
        "touched_at = excluded.touched_at",
        (key, failures, locked_until, ts),
    )
    return LOCK_SECONDS if locked_until else 0


def clear_failures(conn: sqlite3.Connection, key: str) -> None:
    conn.execute("DELETE FROM login_throttle WHERE key = ?", (key,))


# --------------------------------------------------------- FastAPI plumbing


@dataclass(frozen=True)
class CurrentUser:
    id: int
    email: str
    name: str
    is_admin: bool
    telegram_chat_id: str


@dataclass(frozen=True)
class BoatContext:
    boat: sqlite3.Row
    user: CurrentUser
    role: str  # "admin" when the user is a platform admin without a membership
    thresholds: dict


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    conn = db.connect(request.app.state.settings.db_path)
    try:
        yield conn
    finally:
        conn.close()


def _bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return None


def current_user(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> CurrentUser:
    token = request.cookies.get(SESSION_COOKIE)
    row = user_for_session(conn, token)
    if row is None:
        raise HTTPException(401, "Autenticazione richiesta")
    return CurrentUser(row["id"], row["email"], row["name"], bool(row["is_admin"]), row["telegram_chat_id"] or "")


def optional_user(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> CurrentUser | None:
    row = user_for_session(conn, request.cookies.get(SESSION_COOKIE))
    return CurrentUser(row["id"], row["email"], row["name"], bool(row["is_admin"]), row["telegram_chat_id"] or "") if row else None


def _boat_context(conn: sqlite3.Connection, user: CurrentUser, boat_id: int) -> BoatContext:
    boat = conn.execute("SELECT * FROM boats WHERE id = ?", (boat_id,)).fetchone()
    if boat is None:
        raise HTTPException(404, "Imbarcazione non trovata")
    thresholds = load_thresholds(boat)
    if user.is_admin:
        return BoatContext(boat, user, "admin", thresholds)
    membership = conn.execute(
        "SELECT role FROM memberships WHERE user_id = ? AND boat_id = ?", (user.id, boat_id)
    ).fetchone()
    if membership is None:
        # Same answer as "does not exist": other tenants cannot probe ids.
        raise HTTPException(404, "Imbarcazione non trovata")
    return BoatContext(boat, user, membership["role"], thresholds)


def boat_context(boat_id: int, user: CurrentUser = Depends(current_user), conn: sqlite3.Connection = Depends(get_db)) -> BoatContext:
    return _boat_context(conn, user, boat_id)


def device_boat(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> sqlite3.Row:
    """Resolves the gateway behind a Bearer token; used by the ingest endpoint."""
    token = _bearer(request)
    if not token:
        raise HTTPException(401, "Token gateway mancante")
    gateway = conn.execute("SELECT * FROM gateways WHERE token_hash = ?", (token_hash(token),)).fetchone()
    if gateway is None:
        raise HTTPException(401, "Token gateway non valido")
    return gateway


def require_roles(*roles: str):
    allowed = set(roles)

    def checker(ctx: BoatContext = Depends(boat_context)) -> BoatContext:
        if ctx.role != "admin" and ctx.role not in allowed:
            raise HTTPException(403, "Ruolo insufficiente per questa operazione")
        return ctx

    return checker


view_boat = boat_context
ack_alerts = require_roles("owner", "skipper", "mechanic")
change_profile = require_roles("owner", "skipper")
edit_settings = require_roles("owner", "mechanic")
manage_boat = require_roles("owner")
