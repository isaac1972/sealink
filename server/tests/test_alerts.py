"""Alert rules: opening, cooldown, escalation, acknowledgement, resolution."""

from __future__ import annotations

import pytest

from app import alerts, codec, db, notify, services
from conftest import NOW, batch, entry, ingest, seed


@pytest.fixture
def seeded(conn, clock):
    ids = seed(conn)
    conn.execute("UPDATE users SET telegram_chat_id = '777' WHERE email = 'skipper@example.com'")
    return ids


def open_rules(conn, boat_id):
    return sorted(r["rule"] for r in conn.execute("SELECT rule FROM alerts WHERE boat_id = ? AND state != 'resolved'", (boat_id,)))


def queued(conn):
    return conn.execute("SELECT kind, target, subject, body FROM notifications ORDER BY id").fetchall()


def test_bilge_high_opens_critical_alert_and_notifies_both_channels(client, conn, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_LOW | codec.FLAG_BILGE_HIGH)]))
    assert open_rules(conn, boat) == ["bilge_high", "bilge_low"]
    rows = queued(conn)
    # per alert: Telegram to owner + skipper (both have a chat id), then email to all three members
    per_alert = [("telegram", "424242"), ("telegram", "777"), ("email", "owner@example.com"), ("email", "skipper@example.com"), ("email", "viewer@example.com")]
    assert [(r["kind"], r["target"]) for r in rows] == per_alert * 2
    assert all("Barca A" in r["body"] and "http://testserver/boats/1" in r["body"] for r in rows)
    assert {r["subject"] for r in rows} == {"[Barca A] 🟠 Sentina: livello basso", "[Barca A] 🔴 Sentina: livello ALTO"}
    log = [r["action"] for r in conn.execute("SELECT action FROM alert_log ORDER BY id")]
    assert log == ["opened", "opened"]


def test_cooldown_suppresses_repeats_until_it_expires(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_HIGH)]))
    clock.advance(60)
    ingest(client, batch([entry(2, 2, [], flags=codec.FLAG_BILGE_HIGH)]))
    assert len(queued(conn)) == 5  # one alert, three email readers and two chat ids
    clock.advance(29 * 60)  # 30 min since the first notification
    ingest(client, batch([entry(2, 3, [], flags=codec.FLAG_BILGE_HIGH)]))
    assert len(queued(conn)) == 10  # re-announced once the critical cooldown (30 min) elapsed
    assert [r["action"] for r in conn.execute("SELECT action FROM alert_log WHERE rule = 'bilge_high' ORDER BY id")] == ["opened", "notified"]


def test_ack_stops_repeats_but_resolution_is_logged(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_HIGH)]))
    alert_id = conn.execute("SELECT id FROM alerts WHERE rule = 'bilge_high'").fetchone()[0]
    assert alerts.acknowledge(conn, alert_id, seeded["owner"]) is True
    clock.advance(3 * 3600)
    ingest(client, batch([entry(2, 2, [], flags=codec.FLAG_BILGE_HIGH)]))
    assert len(queued(conn)) == 5
    ingest(client, batch([entry(2, 3, [], flags=0)]))
    assert open_rules(conn, boat) == []
    actions = [(r["action"], r["user_id"]) for r in conn.execute("SELECT action, user_id FROM alert_log ORDER BY id")]
    assert actions == [("opened", None), ("acknowledged", None), ("resolved", None)]


def test_battery_escalates_to_critical(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(3, 1, [codec.rec_voltage(1, 12500.0)])]))
    assert open_rules(conn, boat) == []
    ingest(client, batch([entry(3, 2, [codec.rec_voltage(1, 11900.0)])]))
    assert conn.execute("SELECT severity FROM alerts WHERE rule = 'low_batt_services'").fetchone()[0] == "warning"
    ingest(client, batch([entry(3, 3, [codec.rec_voltage(1, 11500.0)])]))
    row = conn.execute("SELECT severity, detail FROM alerts WHERE rule = 'low_batt_services'").fetchone()
    assert row["severity"] == "critical" and "servizi" in row["detail"]
    assert [r["action"] for r in conn.execute("SELECT action FROM alert_log WHERE rule = 'low_batt_services' ORDER BY id")] == ["opened", "escalated"]
    assert any("Peggiorato" in r["subject"] for r in queued(conn))


def test_climate_rules(client, conn, clock, seeded):
    boat = seeded["boat"]
    # 5 °C at 93 % RH: dew point ~4.1 °C -> condensation risk; frost on the tank probe
    ingest(client, batch([entry(4, 1, [codec.rec_temp_hum(5.0, 93.0), codec.rec_temp(0, 1.5), codec.rec_temp(2, 7.0)])]))
    assert open_rules(conn, boat) == ["condensation", "frost", "high_humidity"]
    ingest(client, batch([entry(4, 2, [codec.rec_temp_hum(22.0, 45.0), codec.rec_temp(0, 15.0), codec.rec_temp(2, 20.0)])]))
    assert open_rules(conn, boat) == []


def test_node_battery_and_sensor_error(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(5, 1, [], v_batt=3050, flags=codec.FLAG_SENSOR_ERR)]))
    assert open_rules(conn, boat) == ["low_batt_node", "sensor_error"]


def test_offline_rules_follow_time_and_the_gateway_root_cause(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(2, 1, []), entry(0, 1, [], rx_time=NOW)]))
    assert open_rules(conn, boat) == []
    clock.advance(46 * 60)
    alerts.evaluate_boat(conn, boat, db.now())
    # the gateway went silent (15 min) before the node's 45 min limit: one root cause, not one alert per node
    assert open_rules(conn, boat) == ["gateway_offline"]
    assert [r["subject"] for r in queued(conn)] == ["[Barca A] 🔴 Gateway offline"] * 5
    conn.execute("DELETE FROM alerts")
    conn.execute("DELETE FROM notifications")
    # gateway alive, one node silent
    ingest(client, batch([entry(0, 2, [], rx_time=NOW + 46 * 60)], time_s=NOW + 46 * 60, uptime_s=3760))
    assert open_rules(conn, boat) == ["node_offline"]
    alerts.evaluate_boat(conn, boat, db.now())


def test_profile_change_resolves_position_alerts(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(0, 1, [codec.rec_position(44.10, 8.70, 8)], rx_time=NOW)]))
    services.set_anchor(conn, boat)
    clock.advance(300)
    ingest(client, batch([entry(0, 2, [codec.rec_position(44.11, 8.70, 8)], rx_time=NOW + 300)]))
    clock.advance(300)
    ingest(client, batch([entry(0, 3, [codec.rec_position(44.12, 8.70, 8)], rx_time=NOW + 600)]))
    assert open_rules(conn, boat) == ["geofence"]
    services.set_profile(conn, boat, "navigation")
    assert open_rules(conn, boat) == []
    assert conn.execute("SELECT COUNT(*) FROM alert_log WHERE action = 'resolved' AND rule = 'geofence'").fetchone()[0] == 1


def test_tilt_needs_sustained_deviation_or_gateway_flag(client, conn, clock, seeded):
    boat = seeded["boat"]
    ingest(client, batch([entry(0, 1, [codec.rec_tilt(1.0, 0.5)], rx_time=NOW)]))
    services.set_anchor(conn, boat)
    clock.advance(300)
    ingest(client, batch([entry(0, 2, [codec.rec_tilt(9.0, 0.5)], rx_time=NOW + 300)]))
    assert open_rules(conn, boat) == []  # one sample beyond 5 degrees is not enough
    clock.advance(300)
    ingest(client, batch([entry(0, 3, [codec.rec_tilt(8.0, 0.5)], rx_time=NOW + 600)]))
    assert open_rules(conn, boat) == ["tilt"]
    conn.execute("DELETE FROM alerts")
    clock.advance(300)
    ingest(client, batch([entry(0, 4, [codec.rec_tilt(8.0, 0.5)], flags=codec.FLAG_TILT, rx_time=NOW + 900)]))
    assert "tilt" in open_rules(conn, boat)


def test_disabled_rules_never_open(client, conn, clock, seeded):
    boat = seeded["boat"]
    services.update_thresholds(conn, conn.execute("SELECT * FROM boats WHERE id = ?", (boat,)).fetchone(), {"disabled_rules": ["weak_signal", "high_humidity"]})
    ingest(client, batch([entry(2, 1, [codec.rec_temp_hum(25.0, 90.0)])]))
    conn.execute("UPDATE nodes SET rssi = -120 WHERE node_id = 2")
    alerts.evaluate_boat(conn, boat)
    assert open_rules(conn, boat) == ["condensation"]


def test_worker_delivers_with_backoff_and_gives_up(client, conn, clock, settings, seeded, monkeypatch):
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_HIGH)]))
    calls = []

    def failing(*args):
        calls.append(1)
        raise OSError("rete giù")

    monkeypatch.setattr(notify, "send_telegram", failing)
    monkeypatch.setattr(notify, "send_email", failing)
    assert notify.deliver_pending(conn, settings) == 0
    row = conn.execute("SELECT status, attempts, next_attempt, error FROM notifications ORDER BY id").fetchone()
    assert row["status"] == "pending" and row["attempts"] == 1 and row["next_attempt"] == NOW + 20 and "rete giù" in row["error"]
    clock.advance(20)
    monkeypatch.setattr(notify, "send_telegram", lambda *a: calls.append("tg"))
    monkeypatch.setattr(notify, "send_email", lambda *a: calls.append("mail"))
    assert notify.deliver_pending(conn, settings) == 5
    statuses = {r["status"] for r in conn.execute("SELECT status FROM notifications")}
    assert statuses == {"sent"}

    # exhausted retries end as failed instead of looping forever
    monkeypatch.setattr(notify, "send_telegram", failing)
    monkeypatch.setattr(notify, "send_email", failing)
    clock.advance(31 * 60)  # past the critical cooldown: the alert is re-announced
    ingest(client, batch([entry(2, 2, [], flags=codec.FLAG_BILGE_HIGH)]))
    conn.execute("UPDATE notifications SET attempts = ? WHERE status = 'pending'", (len(notify.RETRY_DELAYS),))
    conn.execute("DELETE FROM notifications WHERE status = 'sent'")
    notify.deliver_pending(conn, settings)
    assert {r["status"] for r in conn.execute("SELECT status FROM notifications")} == {"failed"}


def test_housekeeping_prunes_old_rows(client, conn, clock, seeded):
    ingest(client, batch([entry(2, 1, [codec.rec_temp(0, 5.0)])]))
    assert conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0] == 2  # probe temperature + cell voltage
    clock.advance(401 * 86400)
    notify.housekeeping(conn, client.app.state.settings)
    assert conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM packets").fetchone()[0] == 0
