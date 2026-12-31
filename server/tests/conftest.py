"""Shared fixtures: temporary database, seeded tenants, HTTP helpers."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import codec, db, security, services
from app.main import create_app
from app.settings import Settings

OWNER = ("owner@example.com", "una-password-sicura")
SKIPPER = ("skipper@example.com", "password-skipper-1")
VIEWER = ("viewer@example.com", "password-viewer-1")
OUTSIDER = ("outsider@example.com", "password-outsider-1")
TOKEN = "gateway-token-" + "x" * 40
NOW = 1769913600  # 2026-02-01 00:00:00 UTC


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        base_url="http://testserver",
        cookie_secure=False,
        session_days=30,
        retention_days=400,
        open_registration=False,
        start_worker=False,  # tests never talk to Telegram or SMTP
        telegram_bot_token="123:abc",
        smtp_url="smtp://user:pass@smtp.example.com:587",
        email_from="sealink@example.com",
    )


@pytest.fixture
def app(settings):
    application = create_app(settings)  # lifespan (worker thread) is not started under TestClient
    return application


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def conn(settings):
    settings.require_data_dir()
    connection = db.connect(settings.db_path)
    db.migrate(connection)
    yield connection
    connection.close()


@pytest.fixture
def clock(monkeypatch):
    """Freezes the server clock; call the returned function to move it."""

    class Clock:
        t = NOW

        def set(self, seconds: int) -> None:
            self.t = seconds

        def advance(self, seconds: int) -> None:
            self.t += seconds

    state = Clock()
    monkeypatch.setattr(db, "now", lambda: state.t)
    return state


def seed(conn) -> dict:
    """Two boats: one owned by OWNER (with SKIPPER and VIEWER members), one by OUTSIDER."""
    owner = services.create_user(conn, OWNER[0], "Proprietario", OWNER[1])
    skipper = services.create_user(conn, SKIPPER[0], "Skipper", SKIPPER[1])
    viewer = services.create_user(conn, VIEWER[0], "Ospite", VIEWER[1])
    outsider = services.create_user(conn, OUTSIDER[0], "Altro", OUTSIDER[1])
    boat = services.create_boat(conn, "Barca A", owner)
    services.add_member(conn, boat, SKIPPER[0], "skipper")
    services.add_member(conn, boat, VIEWER[0], "viewer")
    other = services.create_boat(conn, "Barca B", outsider)
    conn.execute("UPDATE users SET telegram_chat_id = '424242' WHERE id = ?", (owner,))
    gateway_id, token = services.provision_gateway(conn, boat, "T-Beam")
    conn.execute("UPDATE gateways SET token_hash = ? WHERE id = ?", (security.token_hash(TOKEN), gateway_id))
    return {"boat": boat, "other_boat": other, "owner": owner, "skipper": skipper, "viewer": viewer, "outsider": outsider, "gateway_id": gateway_id}


def login(client, credentials, origin: str) -> None:
    response = client.post("/login", data={"email": credentials[0], "password": credentials[1]}, headers={"Origin": origin}, follow_redirects=False)
    assert response.status_code == 303, response.text


def ingest(client, body: bytes, token: str = TOKEN, firmware: str = "test-1"):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream", "X-Gateway-Firmware": firmware}
    return client.post("/api/v1/ingest", content=body, headers=headers)


def entry(
    node_id: int,
    seq: int,
    records: list[bytes],
    flags: int = 0,
    boot: int = 7,
    v_batt: int = 3590,
    rx_time: int | None = None,
    msg_type: int = codec.MSG_PERIODIC,
):
    """A node entry; rx_time defaults to the (possibly frozen) server clock."""
    return codec.Entry(
        node_id, seq, boot, msg_type, flags, v_batt, [codec.Record(r[0], r[2:]) for r in records],
        rssi=-80 if node_id else 0, snr_x4=30 if node_id else 0, rx_time=rx_time if rx_time is not None else db.now(),
    )


def batch(entries: list[codec.Entry], time_valid: bool = True, time_s: int | None = None, uptime_s: int = 1000) -> bytes:
    return codec.encode_batch(1, time_s if time_s is not None else db.now(), uptime_s, codec.BATCH_TIME_VALID if time_valid else 0, entries)
