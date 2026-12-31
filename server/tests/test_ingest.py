"""Ingest endpoint: authentication, storage, de-duplication, timestamps, events."""

from __future__ import annotations

import pytest

from app import codec, security, services
from app import ingest as ingestlib
from conftest import NOW, batch, entry, ingest, seed


@pytest.fixture
def seeded(conn, clock):
    ids = seed(conn)
    return ids


def test_ingest_requires_valid_token(client, seeded):
    body = batch([entry(2, 1, [codec.rec_temp_hum(21, 50)])])
    assert client.post("/api/v1/ingest", content=body).status_code == 401
    assert ingest(client, body, token="wrong").status_code == 401
    response = ingest(client, body)
    assert response.status_code == 200 and response.json() == {"accepted": 1, "duplicates": 0, "server_time": NOW}


def test_ingest_stores_packets_measurements_and_state(client, conn, seeded):
    records = [codec.rec_temp_hum(21.6, 58.4), codec.rec_voltage(1, 12543), codec.rec_temp(0, 7.5), codec.rec_status(codec.STAT_CAPS, 0x1D)]
    response = ingest(client, batch([entry(2, 1, records, flags=codec.FLAG_BILGE_LOW, boot=9)], time_valid=True, time_s=NOW, uptime_s=1000))
    assert response.json()["accepted"] == 1

    packet = conn.execute("SELECT * FROM packets").fetchone()
    assert (packet["node_id"], packet["boot"], packet["seq"], packet["flags"], packet["ts"], packet["ts_quality"]) == (2, 9, 1, 1, NOW, ingestlib.TS_DEVICE_CLOCK)
    metrics = {(m["metric"], m["channel"]): m["value"] for m in conn.execute("SELECT * FROM measurements")}
    assert metrics == {("voltage", 0): 3.59, ("temp", None): 21.6, ("humidity", None): 58.4, ("dewpoint", None): pytest.approx(13.08, abs=0.01), ("voltage", 1): 12.543, ("temp", 0): 7.5, ("status_capabilities", None): 29.0}

    node = conn.execute("SELECT * FROM nodes WHERE node_id = 2").fetchone()
    state = __import__("json").loads(node["state"])
    assert node["flags"] == 1 and node["last_boot"] == 9 and node["boot_count"] == 1 and state["voltage@1"] == 12.543 and state["temp@0"] == 7.5
    assert node["name"] == "" and services.label_for(2, node["name"]) == "Nodo 2"

    gateway = conn.execute("SELECT * FROM gateways").fetchone()
    assert gateway["last_seen"] == NOW and gateway["firmware"] == "test-1"


def test_duplicate_entries_are_counted_not_stored(client, conn, seeded):
    body = batch([entry(2, 1, [codec.rec_temp_hum(21, 50)]), entry(2, 2, [codec.rec_temp_hum(21, 50)])])
    assert ingest(client, body).json()["accepted"] == 2
    again = ingest(client, body).json()
    assert again == {"accepted": 0, "duplicates": 2, "server_time": NOW}
    assert conn.execute("SELECT COUNT(*) FROM packets").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0] == 8  # per packet: cell voltage, temp, humidity, dew point
    # A node reset reuses sequence numbers with a new boot id: not a duplicate.
    assert ingest(client, batch([entry(2, 1, [codec.rec_temp_hum(21, 50)], boot=10)])).json()["accepted"] == 1


def test_timestamp_resolution(clock):
    b = codec.decode_batch(batch([], time_valid=True, time_s=NOW, uptime_s=1000))
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=NOW - 60), b, NOW + 5) == (NOW - 60, ingestlib.TS_DEVICE_CLOCK)
    # recorded before the clock was set: uptime 400 s of 1000 s at batch time
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=400), b, NOW + 5) == (NOW - 600, ingestlib.TS_UPTIME)
    # uptime newer than the batch's uptime (rebooted since): fall back to server time
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=5000), b, NOW + 5) == (NOW + 5, ingestlib.TS_SERVER)
    invalid = codec.decode_batch(batch([], time_valid=False))
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=400), invalid, NOW) == (NOW, ingestlib.TS_SERVER)
    # a device clock in the future or absurdly old is not trusted
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=NOW + 86400), b, NOW) == (NOW, ingestlib.TS_SERVER)
    assert ingestlib.resolve_ts(codec.Entry(1, 1, 1, 1, 0, 3600, [], rx_time=NOW - 500 * 86400), b, NOW) == (NOW, ingestlib.TS_SERVER)


def test_reboot_and_bilge_events(client, conn, seeded):
    ingest(client, batch([entry(2, 1, [], boot=5)]))
    assert conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_LOW, boot=6)], time_s=NOW + 100, uptime_s=1100))
    kinds = [r["kind"] for r in conn.execute("SELECT kind FROM events ORDER BY id")]
    assert kinds == ["reboot", "bilge_activation"]
    # the flag staying set is not a new activation; clearing and re-setting is
    ingest(client, batch([entry(2, 2, [], flags=codec.FLAG_BILGE_LOW, boot=6)], time_s=NOW + 200, uptime_s=1200))
    ingest(client, batch([entry(2, 3, [], flags=0, boot=6)], time_s=NOW + 300, uptime_s=1300))
    ingest(client, batch([entry(2, 4, [], flags=codec.FLAG_BILGE_LOW, boot=6)], time_s=NOW + 400, uptime_s=1400))
    assert conn.execute("SELECT COUNT(*) FROM events WHERE kind = 'bilge_activation'").fetchone()[0] == 2
    assert conn.execute("SELECT boot_count FROM nodes WHERE node_id = 2").fetchone()[0] == 2  # two distinct boots observed


def test_invalid_batches_are_rejected(client, conn, seeded):
    assert ingest(client, b"").status_code == 400
    assert ingest(client, b"\x02" + batch([])[1:]).status_code == 400
    assert ingest(client, batch([]) + b"\x00").status_code == 400
    assert ingest(client, b"\x00" * (codec.BATCH_MAX_LEN + 65)).status_code == 413
    assert conn.execute("SELECT COUNT(*) FROM packets").fetchone()[0] == 0


def test_gateway_cannot_write_to_another_boat(client, conn, seeded):
    other_token = "other-" + "y" * 40
    services.provision_gateway(conn, seeded["other_boat"], "Altro")
    conn.execute("UPDATE gateways SET token_hash = ? WHERE boat_id = ?", (security.token_hash(other_token), seeded["other_boat"]))
    ingest(client, batch([entry(2, 1, [codec.rec_temp(0, 1.0)])]), token=other_token)
    assert conn.execute("SELECT boat_id FROM packets").fetchone()[0] == seeded["other_boat"]


def test_revoked_gateway_is_rejected(client, conn, seeded):
    services.revoke_gateway(conn, seeded["gateway_id"])
    assert ingest(client, batch([])).status_code == 401
