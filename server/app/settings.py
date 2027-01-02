"""Runtime configuration, read from environment variables (SEALINK_*)."""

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
    email_from: str = "sealink@localhost"
    cams_interval: int = 60
    go2rtc_url: str = ""
    firmware_dir_override: Path | None = None
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "sealink.db"

    @property
    def firmware_dir(self) -> Path:
        """Release store for gateway OTA bins (SEALINK_FIRMWARE_DIR)."""
        return (self.firmware_dir_override or (self.data_dir / "firmware")).resolve()

    @property
    def origin(self) -> str:
        return self.base_url.rstrip("/")

    @classmethod
    def from_env(cls) -> "Settings":
        base_url = os.environ.get("SEALINK_BASE_URL", "http://localhost:8000").rstrip("/")
        return cls(
            data_dir=Path(os.environ.get("SEALINK_DATA_DIR", "data")).resolve(),
            base_url=base_url,
            cookie_secure=_bool("SEALINK_COOKIE_SECURE", base_url.startswith("https://")),
            session_days=_int("SEALINK_SESSION_DAYS", 30),
            retention_days=_int("SEALINK_RETENTION_DAYS", 400),
            open_registration=_bool("SEALINK_OPEN_REGISTRATION", False),
            start_worker=_bool("SEALINK_WORKER", True),
            telegram_bot_token=os.environ.get("SEALINK_TELEGRAM_BOT_TOKEN", ""),
            smtp_url=os.environ.get("SEALINK_SMTP_URL", ""),
            email_from=os.environ.get("SEALINK_EMAIL_FROM", "sealink@localhost"),
            cams_interval=_int("SEALINK_CAMS_INTERVAL", 60),
            firmware_dir_override=(
                Path(raw) if (raw := os.environ.get("SEALINK_FIRMWARE_DIR", "")) else None
            ),
            go2rtc_url=os.environ.get("SEALINK_GO2RTC_URL", ""),
        )

    def require_data_dir(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
