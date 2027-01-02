"""IP camera integration: registry, snapshot poller, dashboard + API endpoints."""

from __future__ import annotations

import json

from app import cams as cams_mod
from conftest import OUTSIDER, OWNER, login, seed

JPEG = b"\xff\xd8\xff\xd9"  # opaque payload: the server only proxies bytes


def _write_cams(settings, entries):
    settings.require_data_dir()
    (settings.data_dir / "cams.json").write_text(json.dumps(entries))


def test_registry_filters_by_boat(settings):
    _write_cams(settings, [
        {"id": "a", "name": "A", "boat_id": 1, "snapshot": "file:///x"},
        {"id": "b", "name": "B", "boat_id": 2, "snapshot": "file:///y"},
        {"id": "c", "name": "C", "snapshot": "file:///z"},  # no boat_id => every boat
        {"id": "d", "name": "D", "enabled": False, "snapshot": ""},
    ])
    reg = cams_mod.Registry(settings.data_dir)
    assert [c.id for c in reg.cams(1)] == ["a", "c"]
    assert [c.id for c in reg.cams(2)] == ["b", "c"]
    assert len(reg.cams()) == 3


def test_poller_fetches_marks_offline_and_fires_events(settings, tmp_path):
    ok = tmp_path / "ok.jpg"
    ok.write_bytes(JPEG)
    _write_cams(settings, [
        {"id": "ok", "name": "Ok", "boat_id": 1, "snapshot": ok.as_uri()},
        {"id": "gone", "name": "Gone", "boat_id": 1, "snapshot": (tmp_path / "missing.jpg").as_uri()},
    ])
    events = []
    poller = cams_mod.Poller(cams_mod.Registry(settings.data_dir), interval=5, timeout=2)
    poller.event_hook = lambda cam, online: events.append((cam.id, online))

    poller.tick()
    assert poller.status("ok").online and poller.snapshot("ok") == JPEG
    assert not poller.status("gone").online
    assert ("ok", True) in events
    assert not any(cam == "gone" for cam, _ in events)  # first poll is not a transition

    ok.unlink()
    poller.tick()
    assert ("ok", False) in events
    assert poller.snapshot("ok") == JPEG  # last good frame is kept


def test_dashboard_and_api_expose_cams(client, settings, conn):
    data = seed(conn)
    settings.require_data_dir()
    shot = settings.data_dir / "cam.jpg"
    shot.write_bytes(JPEG)
    _write_cams(settings, [
        {"id": "cabina", "name": "Cabina", "boat_id": data["boat"], "snapshot": shot.as_uri(), "stream": "sealink-cabina"},
    ])
    client.app.state.cams_poller.tick()

    login(client, OWNER, "http://testserver")
    page = client.get(f"/boats/{data['boat']}")
    assert page.status_code == 200 and "Camere" in page.text
    frag = client.get(f"/boats/{data['boat']}/fragments/cams")
    assert frag.status_code == 200 and "Cabina" in frag.text and "snapshot.jpg" in frag.text

    listing = client.get(f"/api/v1/boats/{data['boat']}/cams")
    assert listing.status_code == 200
    row = listing.json()[0]
    assert row["id"] == "cabina" and row["online"] is True and row["has_image"] is True

    snap = client.get(f"/boats/{data['boat']}/cams/cabina/snapshot.jpg")
    assert snap.status_code == 200 and snap.content == JPEG
    assert snap.headers["content-type"] == "image/jpeg"

    assert client.get(f"/boats/{data['boat']}/cams/unknown/snapshot.jpg").status_code == 404

    login(client, OUTSIDER, "http://testserver")
    denied = client.get(f"/boats/{data['boat']}/fragments/cams")
    assert denied.status_code in (403, 404)