"""Runtime configuration, read from environment variables (BOATMON_*)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw else default


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    base_url: str
    cookie_secure: bool
    session_days: int
    retention_days: int
    open_registration: bool
    start_worker: bool = True
    telegram_bot_token: str = ""
    smtp_url: str = ""
    email_from: str = "boatmon@localhost"
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "boatmon.db"

    @property
    def origin(self) -> str:
        return self.base_url.rstrip("/")

    @classmethod
    def from_env(cls) -> "Settings":
        base_url = os.environ.get("BOATMON_BASE_URL", "http://localhost:8000").rstrip("/")
        return cls(
            data_dir=Path(os.environ.get("BOATMON_DATA_DIR", "data")).resolve(),
            base_url=base_url,
            cookie_secure=_bool("BOATMON_COOKIE_SECURE", base_url.startswith("https://")),
            session_days=_int("BOATMON_SESSION_DAYS", 30),
            retention_days=_int("BOATMON_RETENTION_DAYS", 400),
            open_registration=_bool("BOATMON_OPEN_REGISTRATION", False),
            start_worker=_bool("BOATMON_WORKER", True),
            telegram_bot_token=os.environ.get("BOATMON_TELEGRAM_BOT_TOKEN", ""),
            smtp_url=os.environ.get("BOATMON_SMTP_URL", ""),
            email_from=os.environ.get("BOATMON_EMAIL_FROM", "boatmon@localhost"),
        )

    def require_data_dir(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
