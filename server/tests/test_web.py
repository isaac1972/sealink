"""Authentication, CSRF, tenant isolation, roles, pages and history queries."""

from __future__ import annotations

import pytest

from app import codec, security, services
from conftest import NOW, OUTSIDER, OWNER, TOKEN, VIEWER, batch, entry, ingest, login, seed

ORIGIN = "http://testserver"


@pytest.fixture
def seeded(conn, clock):
    return seed(conn)


def api(client, method: str, url: str, **kwargs):
    headers = {"Origin": ORIGIN, **kwargs.pop("headers", {})}
    return client.request(method, url, headers=headers, **kwargs)


# --------------------------------------------------------------------- login


def test_login_sets_cookie_and_logout_clears_it(client, seeded):
    page = client.get("/login")
    assert page.status_code == 200 and 'name="password"' in page.text
    login(client, OWNER, ORIGIN)
    me = client.get("/api/v1/me").json()
    assert me["email"] == OWNER[0] and [b["name"] for b in me["boats"]] == ["Barca A"]
    cookie = client.cookies.get(security.SESSION_COOKIE)
    assert cookie and len(cookie) >= 40
    api(client, "post", "/logout")
    assert client.get("/api/v1/me").status_code == 401
    assert client.cookies.get(security.SESSION_COOKIE) is None


def test_wrong_password_is_rejected_and_locks_after_five_tries(client, conn, seeded):
    for _ in range(5):
        response = client.post("/login", data={"email": OWNER[0], "password": "sbagliata"}, headers={"Origin": ORIGIN})
        assert response.status_code == 401 and "non validi" in response.text
    response = client.post("/login", data={"email": OWNER[0], "password": OWNER[1]}, headers={"Origin": ORIGIN})
    assert response.status_code == 429 and "riprova" in response.text
    assert conn.execute("SELECT locked_until FROM login_throttle").fetchone()[0] > 0


def test_unknown_email_costs_the_same_as_a_wrong_password(client, seeded):
    response = client.post("/login", data={"email": "nessuno@example.com", "password": OWNER[1]}, headers={"Origin": ORIGIN})
    assert response.status_code == 401


def test_pages_redirect_anonymous_visitors_to_login(client, seeded):
    for url in ("/", "/boats/1", "/boats/1/settings"):
        response = client.get(url, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/login"
    assert client.get("/api/v1/boats").status_code == 401


# ---------------------------------------------------------------------- CSRF


def test_state_changing_requests_need_a_matching_origin(client, seeded):
    login(client, OWNER, ORIGIN)
    assert client.post("/logout").status_code == 403
    assert client.post("/logout", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/logout", headers={"Referer": "https://evil.example/x"}).status_code == 403
    assert client.post("/logout", headers={"Referer": ORIGIN + "/boats/1"}, follow_redirects=False).status_code == 303
    # the device endpoint is exempt (Bearer auth, no cookies involved)
    ingest(client, batch([entry(2, 1, [codec.rec_temp(0, 1.0)])])).status_code == 200


def test_login_itself_is_protected_by_origin(client, seeded):
    assert client.post("/login", data={"email": OWNER[0], "password": OWNER[1]}, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/v1/boats").status_code == 401  # and no session was created


# ------------------------------------------------------- tenants and roles


def test_users_only_see_their_own_boats(client, seeded):
    login(client, OUTSIDER, ORIGIN)
    boats = client.get("/api/v1/boats").json()["boats"]
    assert [b["name"] for b in boats] == ["Barca B"]
    assert client.get("/api/v1/boats/1").status_code == 404  # not 403: ids are not probeable
    assert api(client, "put", "/api/v1/boats/1/profile", json={"profile": "navigation"}).status_code == 404
    assert api(client, "post", "/api/v1/boats/1/alerts/ack-all").status_code == 404
    assert client.get("/boats/1", follow_redirects=False).status_code == 404


def test_role_matrix(client, conn, seeded):
    login(client, VIEWER, ORIGIN)
    assert api(client, "put", "/api/v1/boats/1/profile", json={"profile": "navigation"}).status_code == 403
    assert api(client, "put", "/api/v1/boats/1/thresholds", json={"frost_c": 4}).status_code == 403
    assert api(client, "post", "/api/v1/boats/1/alerts/ack-all").status_code == 403
    assert api(client, "post", "/api/v1/boats/1/gateways", json={"name": "x"}).status_code == 403
    assert client.get("/api/v1/boats/1").status_code == 200  # read-only is fine

    api(client, "post", "/logout")
    login(client, ("skipper@example.com", "password-skipper-1"), ORIGIN)
    assert api(client, "put", "/api/v1/boats/1/profile", json={"profile": "navigation"}).status_code == 200
    assert api(client, "put", "/api/v1/boats/1/thresholds", json={"frost_c": 4}).status_code == 403
    assert api(client, "post", "/api/v1/boats/1/alerts/ack-all").status_code == 200
    assert conn.execute("SELECT profile FROM boats WHERE id = 1").fetchone()[0] == "navigation"

    api(client, "post", "/logout")
    login(client, OWNER, ORIGIN)
    assert api(client, "put", "/api/v1/boats/1/thresholds", json={"frost_c": 4, "disabled_rules": ["weak_signal"]}).status_code == 200
    thresholds = client.get("/api/v1/boats/1").json()["thresholds"]
    assert thresholds["frost_c"] == 4.0 and thresholds["disabled_rules"] == ["weak_signal"]
    assert api(client, "put", "/api/v1/boats/1/profile", json={"profile": "marina"}).status_code == 400
    assert api(client, "put", "/api/v1/boats/1/thresholds", json={"frost_c": "abc"}).status_code == 400
    assert api(client, "put", "/api/v1/boats/1/thresholds", json={"battery_critical_v": 13}).status_code == 400
    assert api(client, "put", "/api/v1/boats/1/thresholds", json=[1]).status_code == 400


def test_last_owner_cannot_be_removed_or_demoted(client, conn, seeded):
    login(client, OWNER, ORIGIN)
    assert api(client, "post", "/api/v1/boats/1/members", json={"email": "skipper@example.com", "role": "owner"}).status_code == 200
    assert api(client, "post", "/api/v1/boats/1/members", json={"email": "nessuno@example.com", "role": "viewer"}).status_code == 404
    assert api(client, "post", "/api/v1/boats/1/members", json={"email": OWNER[0], "role": "capitan"}).status_code == 400
    api(client, "post", "/logout")
    login(client, ("skipper@example.com", "password-skipper-1"), ORIGIN)
    assert api(client, "delete", "/api/v1/boats/1/members/1").status_code == 200  # two owners: one may leave
    assert api(client, "put", "/api/v1/boats/1/members/2", json={"role": "viewer"}).status_code == 400  # now the only owner
    assert api(client, "delete", "/api/v1/boats/1/members/2").status_code == 400
    assert api(client, "put", "/api/v1/boats/1/members/3", json={"notify_email": False}).status_code == 200  # flags are fine
    assert conn.execute("SELECT notify_email FROM memberships WHERE user_id = 3").fetchone()[0] == 0


def test_gateway_provisioning_shows_the_token_once(client, conn, seeded):
    login(client, OWNER, ORIGIN)
    created = api(client, "post", "/api/v1/boats/1/gateways", json={"name": "T-Beam poppa"}).json()
    assert created["token"] and created["ingest_url"] == ORIGIN + "/api/v1/ingest"
    stored = conn.execute("SELECT token_hash FROM gateways WHERE id = ?", (created["id"],)).fetchone()[0]
    assert stored == security.token_hash(created["token"]) and created["token"] not in stored
    assert "token" not in str(client.get("/api/v1/boats/1").json())
    assert ingest(client, batch([]), token=created["token"]).status_code == 200
    assert api(client, "delete", f"/api/v1/boats/1/gateways/{created['id']}").status_code == 200
    assert ingest(client, batch([]), token=created["token"]).status_code == 401


# --------------------------------------------------------------------- pages


def test_dashboard_and_settings_render_with_data(client, conn, seeded):
    ingest(client, batch([
        entry(0, 1, [codec.rec_position(44.1, 8.7, 8), codec.rec_tilt(1.5, -0.5), codec.rec_rssi(0, -61), codec.rec_status(codec.STAT_CHARGE, 1)], flags=0, v_batt=3950),
        entry(2, 1, [codec.rec_temp_hum(21.6, 58.4), codec.rec_voltage(1, 12543), codec.rec_temp(0, 7.5), codec.rec_status(codec.STAT_CAPS, 0x1F)], flags=codec.FLAG_BILGE_LOW),
    entry(3, 1, [codec.rec_voltage(2, 11800.0), codec.rec_status(codec.STAT_CAPS, 0x20)]),
    entry(2, 2, [codec.rec_temp_hum(21.6, 58.4), codec.rec_voltage(1, 12543), codec.rec_temp(0, 7.5)], flags=codec.FLAG_BILGE_LOW | codec.FLAG_BILGE_HIGH),
    ]))
    login(client, OWNER, ORIGIN)
    home = client.get("/", follow_redirects=False)
    assert home.status_code == 303 and home.headers["location"] == "/boats/1"  # a single boat goes straight to its dashboard
    page = client.get("/boats/1")
    assert page.status_code == 200
    for text in ("Sentina: livello ALTO", "12.54", "11.80", "21.6", "44.10000", "Conferma tutti", 'id="chart-data"', 'id="map-data"', "T-Beam"):
        assert text in page.text, text
    assert page.headers["content-security-policy"].count("'self'") >= 3
    assert "<script>" not in page.text  # every script is external or a JSON island
    for fragment in ("/boats/1/fragments/state", "/boats/1/fragments/alerts", "/boats/1/fragments/events"):
        assert client.get(fragment).status_code == 200
    settings_page = client.get("/boats/1/settings")
    assert settings_page.status_code == 200 and 'name="frost_c"' in settings_page.text and 'id="gateways"' in settings_page.text


def test_settings_forms_post_and_redirect(client, conn, seeded):
    ingest(client, batch([entry(0, 1, [codec.rec_position(44.1, 8.7, 8), codec.rec_tilt(1.5, -0.5)])]))
    login(client, OWNER, ORIGIN)
    response = api(client, "post", "/boats/1/settings/profile", data={"profile": "storage"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"].startswith("/boats/1/settings?ok=")
    assert conn.execute("SELECT profile FROM boats").fetchone()[0] == "storage"
    response = api(client, "post", "/boats/1/settings/thresholds", data={"frost_c": "2.5", "geofence_m": "150", "rule_weak_signal": "off"}, follow_redirects=False)
    assert "ok=" in response.headers["location"]
    thresholds = security.load_thresholds(conn.execute("SELECT * FROM boats").fetchone())
    assert thresholds["frost_c"] == 2.5 and thresholds["geofence_m"] == 150 and thresholds["disabled_rules"] == ["weak_signal"]
    response = api(client, "post", "/boats/1/settings/thresholds", data={"frost_c": "99"}, follow_redirects=False)
    assert "err=" in response.headers["location"]
    response = api(client, "post", "/boats/1/settings/anchor", data={}, follow_redirects=False)
    assert "ok=" in response.headers["location"]
    anchor = conn.execute("SELECT anchor FROM boats").fetchone()[0]
    assert '"lat":44.1' in anchor.replace(" ", "")
    response = api(client, "post", "/boats/1/settings/nodes/2", data={"name": "Sentina"}, follow_redirects=False)
    assert conn.execute("SELECT name FROM nodes WHERE node_id = 2").fetchone()[0] == "Sentina"
    response = api(client, "post", "/boats/1/settings/gateways", data={"name": "Nuovo"}, follow_redirects=False)
    assert response.status_code == 200 and "readonly" in response.text  # token shown once, on the rendered page
    response = api(client, "post", "/boats/1/settings/me", data={"name": "Isaac", "telegram_chat_id": "55"}, follow_redirects=False)
    assert conn.execute("SELECT name, telegram_chat_id FROM users WHERE id = 1").fetchone()[:] == ("Isaac", "55")


def test_ack_from_the_alert_fragment(client, conn, seeded):
    ingest(client, batch([entry(2, 1, [], flags=codec.FLAG_BILGE_HIGH)]))
    login(client, OWNER, ORIGIN)
    alert_id = conn.execute("SELECT id FROM alerts").fetchone()[0]
    response = api(client, "post", f"/boats/1/alerts/{alert_id}/ack", headers={"HX-Request": "true"})
    assert response.status_code == 200 and "confermato" in response.text and "Conferma tutti" not in response.text
    assert conn.execute("SELECT state FROM alerts").fetchone()[0] == "ack"


# ------------------------------------------------------------------ history


def test_history_is_bucketed_to_the_requested_points(client, conn, clock, seeded):
    rows = []
    for i in range(300):
        clock.set(NOW - 300 * 60 + i * 60)
        rows.append(entry(2, i + 1, [codec.rec_temp(0, 10.0 + i * 0.01)]))
    # send in batches of 48 (the protocol limit)
    for start in range(0, 300, 48):
        ingest(client, batch(rows[start : start + 48], uptime_s=1000))
    clock.set(NOW)
    login(client, OWNER, ORIGIN)
    raw = client.get("/api/v1/boats/1/history?node=2&metric=temp&channel=0&hours=5&points=1000").json()
    assert len(raw["points"]) == 300
    down = client.get("/api/v1/boats/1/history?node=2&metric=temp&channel=0&hours=5&points=30").json()
    assert 28 <= len(down["points"]) <= 30
    first = down["points"][0]
    assert first["min"] <= first["avg"] <= first["max"] and first["max"] - first["min"] <= 0.12
    assert client.get("/api/v1/boats/1/history?node=2&metric=temp&channel=0&hours=0").status_code == 400
    assert client.get("/api/v1/boats/1/history?node=9&metric=temp&hours=24").json()["points"] == []
    series = client.get("/api/v1/boats/1").json()
    assert series["nodes"][0]["name"] == "Nodo 2"
