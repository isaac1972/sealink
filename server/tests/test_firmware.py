"""Gateway OTA: manifest polling, release upload, public bin serving."""

from __future__ import annotations

import hashlib

import pytest

from app import firmware
from conftest import OWNER, TOKEN, VIEWER, login, seed

ORIGIN = "http://testserver"


@pytest.fixture
def seeded(conn, clock):
    return seed(conn)


def test_manifest_requires_gateway_token(client, seeded):
    assert client.get("/api/v1/firmware/manifest").status_code == 401


def test_manifest_up_to_date_then_available(client, seeded, settings):
    headers = {"Authorization": f"Bearer {TOKEN}"}
    r = client.get("/api/v1/firmware/manifest", headers=headers)
    assert r.status_code == 200
    assert r.json() == {"update_available": False, "version": ""}
    blob = b"\x01\x02bin"
    firmware.save_release(settings.firmware_dir, "gw-1.1.0", blob)
    data = client.get("/api/v1/firmware/manifest", headers=headers).json()
    assert data["update_available"] is True
    assert data["version"] == "gw-1.1.0"
    assert data["size"] == len(blob)
    assert data["sha256"] == hashlib.sha256(blob).hexdigest()
    assert data["url"] == "/firmware/gw-1.1.0.bin"


def test_bin_is_served_publicly(client, seeded, settings):
    firmware.save_release(settings.firmware_dir, "gw-1.1.0", b"bin")
    r = client.get("/firmware/gw-1.1.0.bin")
    assert r.status_code == 200
    assert r.content == b"bin"


def test_upload_requires_edit_role(client, seeded):
    login(client, VIEWER, ORIGIN)
    r = client.post(
        "/boats/1/firmware",
        data={"version": "gw-9.9.9"},
        files={"file": ("x.bin", b"bin", "application/octet-stream")},
        headers={"Origin": ORIGIN},
        follow_redirects=False,
    )
    assert r.status_code == 403


def test_upload_releases_and_repoints_manifest(client, seeded, settings):
    login(client, OWNER, ORIGIN)
    r = client.post(
        "/boats/1/firmware",
        data={"version": "gw-1.2.0"},
        files={"file": ("gw.bin", b"newbin", "application/octet-stream")},
        headers={"Origin": ORIGIN},
        follow_redirects=False,
    )
    assert r.status_code == 303
    manifest = firmware.load_manifest(settings.firmware_dir)
    assert manifest["version"] == "gw-1.2.0"
    assert manifest["sha256"] == hashlib.sha256(b"newbin").hexdigest()
    assert (settings.firmware_dir / "gw-1.2.0.bin").read_bytes() == b"newbin"


def test_upload_rejects_bad_version(client, seeded, settings):
    login(client, OWNER, ORIGIN)
    r = client.post(
        "/boats/1/firmware",
        data={"version": "../../etc/passwd"},
        files={"file": ("x.bin", b"bin", "application/octet-stream")},
        headers={"Origin": ORIGIN},
    )
    assert r.status_code == 422
    assert firmware.load_manifest(settings.firmware_dir) is None


def test_dashboard_shows_firmware_card(client, seeded):
    login(client, OWNER, ORIGIN)
    r = client.get("/boats/1")
    assert r.status_code == 200
    assert "Firmware OTA" in r.text