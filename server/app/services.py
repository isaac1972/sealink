"""Queries and mutations shared by the JSON API and the HTML pages."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from . import alerts, codec, db, security
from .db import write_tx

PROFILE_LABELS = {"harbor": "Porto", "navigation": "Navigazione", "storage": "Rimessaggio"}
FLAG_LABELS = (
    (codec.FLAG_BILGE_LOW, "Sentina bassa"),
    (codec.FLAG_BILGE_HIGH, "Sentina ALTA"),
    (codec.FLAG_TILT, "Inclinazione"),
    (codec.FLAG_LOW_BATT, "Batteria bassa"),
    (codec.FLAG_SENSOR_ERR, "Errore sensore"),
)
DEFAULT_HISTORY_POINTS = 300


def label_for(node_id: int, name: str) -> str:
    if name:
        return name
    return "Gateway" if node_id == codec.GATEWAY_NODE_ID else f"Nodo {node_id}"


def _node_online(node_id: int, last_seen: int | None, now: int, thresholds: dict) -> bool:
    if last_seen is None:
        return False
    minutes = thresholds["gateway_offline_min"] if node_id == codec.GATEWAY_NODE_ID else thresholds["node_offline_min"]
    return now - last_seen <= minutes * 60


def _alert_dict(row: sqlite3.Row, now: int) -> dict:
    return {
        "id": row["id"],
        "node_id": row["node_id"],
        "node": label_for(row["node_id"], row["name"] or ""),
        "rule": row["rule"],
        "title": alerts.RULES.get(row["rule"], alerts.RuleDef(row["rule"], row["severity"], row["rule"], (), "")).title,
        "severity": row["severity"],
        "state": row["state"],
        "value": row["value"],
        "detail": row["detail"],
        "opened_at": row["opened_at"],
        "age_s": now - row["opened_at"],
        "acked_by": row["acked_by"],
    }


def open_alerts(conn: sqlite3.Connection, boat_id: int, now: int | None = None) -> list[dict]:
    now = now or db.now()
    rows = conn.execute(
        "SELECT a.*, n.name FROM alerts a LEFT JOIN nodes n ON n.boat_id = a.boat_id AND n.node_id = a.node_id "
        "WHERE a.boat_id = ? ORDER BY CASE a.severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 ELSE 2 END, a.opened_at",
        (boat_id,),
    ).fetchall()
    return [_alert_dict(r, now) for r in rows]


def boat_state(conn: sqlite3.Connection, boat: sqlite3.Row, now: int | None = None) -> dict:
    now = now or db.now()
    boat_id = boat["id"]
    thresholds = security.load_thresholds(boat)
    gateway = conn.execute(
        "SELECT * FROM gateways WHERE boat_id = ? ORDER BY last_seen DESC, created_at DESC", (boat_id,)
    ).fetchall()
    primary = gateway[0] if gateway else None
    nodes = []
    for n in conn.execute("SELECT * FROM nodes WHERE boat_id = ? ORDER BY node_id", (boat_id,)).fetchall():
        online = _node_online(n["node_id"], n["last_seen"], now, thresholds)
        state = db.loads(n["state"], {})
        caps = int(state.get("status_capabilities") or 0)
        nodes.append(
            {
                "node_id": n["node_id"],
                "name": label_for(n["node_id"], n["name"]),
                "custom_name": n["name"],
                "kind": n["kind"],
                "last_seen": n["last_seen"],
                "age_s": now - n["last_seen"] if n["last_seen"] else None,
                "online": online,
                "flags": [text for bit, text in FLAG_LABELS if n["flags"] & bit],
                "flag_bits": n["flags"],
                "v_batt_v": n["v_batt_mv"] / 1000.0 if n["v_batt_mv"] else None,
                "rssi": n["rssi"] or None,
                "snr_db": n["snr_x4"] / 4.0 if n["node_id"] else None,
                "seq": n["last_seq"],
                "boot_count": n["boot_count"],
                "has_bilge": bool(caps & 0x04) or bool(n["flags"] & (codec.FLAG_BILGE_LOW | codec.FLAG_BILGE_HIGH)),
                "has_climate": bool(caps & 0x01) or "humidity" in state,
                "capabilities": [text for bit, text in codec.CAPABILITY_LABELS.items() if caps & bit],
                "state": state,
            }
        )
    gateway_node = next((n for n in nodes if n["node_id"] == codec.GATEWAY_NODE_ID), None)
    distance = None
    anchor = db.loads(boat["anchor"], None) or {}
    if gateway_node and anchor.get("lat") is not None and gateway_node["state"].get("lat") is not None:
        distance = alerts.haversine_m(
            gateway_node["state"]["lat"], gateway_node["state"]["lon"], float(anchor["lat"]), float(anchor["lon"])
        )
    return {
        "id": boat_id,
        "name": boat["name"],
        "profile": boat["profile"],
        "profile_label": PROFILE_LABELS.get(boat["profile"], boat["profile"]),
        "anchor": anchor or None,
        "distance_from_anchor_m": distance,
        "thresholds": thresholds,
        "gateway": {
            "id": primary["id"],
            "name": primary["name"],
            "firmware": primary["firmware"],
            "last_seen": primary["last_seen"],
            "age_s": now - primary["last_seen"] if primary["last_seen"] else None,
            "online": _node_online(0, primary["last_seen"], now, thresholds),
            "count": len(gateway),
        }
        if primary
        else None,
        "nodes": nodes,
        "alerts": open_alerts(conn, boat_id, now),
        "bilge_activations_24h": conn.execute(
            "SELECT COUNT(*) FROM events WHERE boat_id = ? AND kind = 'bilge_activation' AND at >= ?", (boat_id, now - 86400)
        ).fetchone()[0],
        "server_time": now,
    }


def boat_summaries(conn: sqlite3.Connection, user: security.CurrentUser) -> list[dict]:
    if user.is_admin:
        rows = conn.execute("SELECT * FROM boats ORDER BY name").fetchall()
    else:
        rows = conn.execute(
            "SELECT b.* FROM boats b JOIN memberships m ON m.boat_id = b.id WHERE m.user_id = ? ORDER BY b.name", (user.id,)
        ).fetchall()
    now = db.now()
    out = []
    for boat in rows:
        state = boat_state(conn, boat, now)
        out.append(
            {
                "id": boat["id"],
                "name": boat["name"],
                "profile": boat["profile"],
                "profile_label": state["profile_label"],
                "worst": _worst(state["alerts"]),
                "alerts": len(state["alerts"]),
                "gateway_online": state["gateway"]["online"] if state["gateway"] else False,
                "last_contact": max((n["last_seen"] or 0) for n in state["nodes"]) if state["nodes"] else None,
            }
        )
    return out


def _worst(alerts_list: list[dict]) -> str | None:
    rank = {"critical": 2, "warning": 1, "info": 0}
    active = [a for a in alerts_list if a["state"] == "open"]
    if not active:
        return "ok" if not alerts_list else "ack"
    return max(active, key=lambda a: rank[a["severity"]])["severity"]


def history(
    conn: sqlite3.Connection,
    boat_id: int,
    node_id: int,
    metric: str,
    channel: int | None,
    start: int,
    end: int,
    points: int = DEFAULT_HISTORY_POINTS,
) -> list[dict]:
    """Series of {ts, avg, min, max}; buckets adapt so at most ~points return."""
    count = conn.execute(
        "SELECT COUNT(*) FROM measurements WHERE boat_id = ? AND node_id = ? AND metric = ? AND channel IS ? AND ts BETWEEN ? AND ?",
        (boat_id, node_id, metric, channel, start, end),
    ).fetchone()[0]
    if count == 0:
        return []
    span = max(1, end - start)
    bucket = 1 if count <= points else max(1, (span + points - 1) // points)
    rows = conn.execute(
        "SELECT (ts / ?) * ? AS b, AVG(value), MIN(value), MAX(value) FROM measurements "
        "WHERE boat_id = ? AND node_id = ? AND metric = ? AND channel IS ? AND ts BETWEEN ? AND ? GROUP BY b ORDER BY b",
        (bucket, bucket, boat_id, node_id, metric, channel, start, end),
    ).fetchall()
    return [{"ts": r[0], "avg": r[1], "min": r[2], "max": r[3]} for r in rows]


def events(conn: sqlite3.Connection, boat_id: int, limit: int = 50) -> list[dict]:
    rows = conn.execute(
        "SELECT e.*, n.name FROM events e LEFT JOIN nodes n ON n.boat_id = e.boat_id AND n.node_id = e.node_id "
        "WHERE e.boat_id = ? ORDER BY e.at DESC, e.id DESC LIMIT ?",
        (boat_id, limit),
    ).fetchall()
    return [
        {"at": r["at"], "kind": r["kind"], "message": r["message"], "node": label_for(r["node_id"], r["name"]) if r["node_id"] is not None else ""}
        for r in rows
    ]


def alert_history(conn: sqlite3.Connection, boat_id: int, limit: int = 50) -> list[dict]:
    rows = conn.execute(
        "SELECT l.*, u.name AS user_name, n.name AS node_name FROM alert_log l "
        "LEFT JOIN users u ON u.id = l.user_id LEFT JOIN nodes n ON n.boat_id = l.boat_id AND n.node_id = l.node_id "
        "WHERE l.boat_id = ? ORDER BY l.at DESC, l.id DESC LIMIT ?",
        (boat_id, limit),
    ).fetchall()
    return [
        {
            "at": r["at"],
            "action": r["action"],
            "rule": r["rule"],
            "title": alerts.RULES.get(r["rule"], alerts.RuleDef(r["rule"], r["severity"], r["rule"], (), "")).title,
            "severity": r["severity"],
            "detail": r["detail"],
            "node": label_for(r["node_id"], r["node_name"] or ""),
            "user": r["user_name"] or "",
        }
        for r in rows
    ]


# ----------------------------------------------------------------- mutations


def set_profile(conn: sqlite3.Connection, boat_id: int, profile: str) -> None:
    if profile not in PROFILE_LABELS:
        raise ValueError("Profilo non valido")
    with write_tx(conn):
        conn.execute("UPDATE boats SET profile = ? WHERE id = ?", (profile, boat_id))
        conn.execute(
            "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, NULL, ?, 'profile', ?)",
            (boat_id, db.now(), f"Profilo impostato: {PROFILE_LABELS[profile]}"),
        )
        alerts.evaluate_boat(conn, boat_id)


def update_thresholds(conn: sqlite3.Connection, boat: sqlite3.Row, changes: dict) -> dict:
    from .thresholds import EDITABLE_FIELDS, save_thresholds

    thresholds = security.load_thresholds(boat)
    for key, value in changes.items():
        if key in EDITABLE_FIELDS:
            low, high = EDITABLE_FIELDS[key]
            number = float(value)
            if not low <= number <= high:
                raise ValueError(f"{key}: valore fuori intervallo ({low}–{high})")
            thresholds[key] = int(number) if key in {"geofence_m", "node_offline_min", "gateway_offline_min", "rssi_min_dbm"} else number
        elif key == "disabled_rules" and isinstance(value, list):
            thresholds[key] = [r for r in value if r in alerts.RULES]
    if thresholds["battery_critical_v"] >= thresholds["battery_low_v"]:
        raise ValueError("La soglia critica deve essere inferiore alla soglia bassa")
    with write_tx(conn):
        save_thresholds(conn, boat["id"], thresholds)
        alerts.evaluate_boat(conn, boat["id"])
    return thresholds


def set_anchor(conn: sqlite3.Connection, boat_id: int, lat: float | None = None, lon: float | None = None) -> dict | None:
    """Stores the current position/attitude as the reference (or explicit coordinates)."""
    gateway = conn.execute(
        "SELECT state FROM nodes WHERE boat_id = ? AND node_id = ?", (boat_id, codec.GATEWAY_NODE_ID)
    ).fetchone()
    if gateway is None and lat is None:
        return None
    state = db.loads(gateway["state"], {}) if gateway else {}
    if lat is None or lon is None:
        lat, lon = state.get("lat"), state.get("lon")
    anchor = {
        "lat": lat,
        "lon": lon,
        "roll": state.get("roll"),
        "pitch": state.get("pitch"),
        "ts": db.now(),
    }
    with write_tx(conn):
        conn.execute("UPDATE boats SET anchor = ? WHERE id = ?", (db.dumps(anchor), boat_id))
        conn.execute(
            "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, NULL, ?, 'anchor', ?)",
            (boat_id, anchor["ts"], "Ancora di posizione/inclinazione aggiornata" + (f" ({lat:.5f}, {lon:.5f})" if lat is not None else " (solo inclinazione)")),
        )
        alerts.evaluate_boat(conn, boat_id)
    return anchor


def rename_node(conn: sqlite3.Connection, boat_id: int, node_id: int, name: str) -> None:
    name = name.strip()[:40]
    with write_tx(conn):
        if conn.execute("SELECT 1 FROM nodes WHERE boat_id = ? AND node_id = ?", (boat_id, node_id)).fetchone():
            conn.execute("UPDATE nodes SET name = ? WHERE boat_id = ? AND node_id = ?", (name, boat_id, node_id))
        else:
            conn.execute(
                "INSERT INTO nodes (boat_id, node_id, name, kind) VALUES (?, ?, ?, ?)",
                (boat_id, node_id, name, "gateway" if node_id == codec.GATEWAY_NODE_ID else "node"),
            )


def provision_gateway(conn: sqlite3.Connection, boat_id: int, name: str) -> tuple[str, str]:
    """Creates a gateway and returns (id, token); the token is shown only once."""
    gateway_id = security.new_token()[:16]
    token = security.new_token()
    with write_tx(conn):
        conn.execute(
            "INSERT INTO gateways (id, boat_id, name, token_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (gateway_id, boat_id, name.strip()[:40] or "Gateway", security.token_hash(token), db.now()),
        )
    return gateway_id, token


def revoke_gateway(conn: sqlite3.Connection, gateway_id: str) -> bool:
    with write_tx(conn):
        cursor = conn.execute("DELETE FROM gateways WHERE id = ?", (gateway_id,))
    return cursor.rowcount > 0


def add_member(conn: sqlite3.Connection, boat_id: int, email: str, role: str) -> int:
    if role not in security.ROLES:
        raise ValueError("Ruolo non valido")
    user = conn.execute("SELECT id FROM users WHERE email = ? AND disabled = 0", (email.strip(),)).fetchone()
    if user is None:
        raise LookupError("Nessun utente con questa email: deve prima essere creato dall'amministratore")
    with write_tx(conn):
        conn.execute(
            "INSERT INTO memberships (user_id, boat_id, role) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id, boat_id) DO UPDATE SET role = excluded.role",
            (user["id"], boat_id, role),
        )
    return user["id"]


def _guard_last_owner(conn: sqlite3.Connection, boat_id: int, current_role: str, new_role: str | None) -> None:
    if current_role == "owner" and new_role is not None and new_role != "owner":
        owners = conn.execute("SELECT COUNT(*) FROM memberships WHERE boat_id = ? AND role = 'owner'", (boat_id,)).fetchone()[0]
        if owners <= 1:
            raise ValueError("Impossibile cambiare il ruolo dell'unico proprietario")


def update_member(
    conn: sqlite3.Connection,
    boat_id: int,
    user_id: int,
    role: str | None = None,
    notify_email: bool | None = None,
    notify_telegram: bool | None = None,
) -> None:
    if role is not None and role not in security.ROLES:
        raise ValueError("Ruolo non valido")
    sets, params = [], []
    if role is not None:
        sets.append("role = ?")
        params.append(role)
    if notify_email is not None:
        sets.append("notify_email = ?")
        params.append(int(notify_email))
    if notify_telegram is not None:
        sets.append("notify_telegram = ?")
        params.append(int(notify_telegram))
    if not sets:
        return
    with write_tx(conn):
        current = conn.execute("SELECT role FROM memberships WHERE boat_id = ? AND user_id = ?", (boat_id, user_id)).fetchone()
        if current is None:
            raise LookupError("Membro non trovato")
        _guard_last_owner(conn, boat_id, current["role"], role)
        params += [boat_id, user_id]
        conn.execute(f"UPDATE memberships SET {', '.join(sets)} WHERE boat_id = ? AND user_id = ?", params)


def remove_member(conn: sqlite3.Connection, boat_id: int, user_id: int) -> None:
    with write_tx(conn):
        current = conn.execute("SELECT role FROM memberships WHERE boat_id = ? AND user_id = ?", (boat_id, user_id)).fetchone()
        if current is None:
            return
        _guard_last_owner(conn, boat_id, current["role"], None if current["role"] != "owner" else "removed")
        conn.execute("DELETE FROM memberships WHERE boat_id = ? AND user_id = ?", (boat_id, user_id))


def members(conn: sqlite3.Connection, boat_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT u.id, u.email, u.name, m.role, m.notify_email, m.notify_telegram, u.telegram_chat_id != '' AS has_telegram "
        "FROM memberships m JOIN users u ON u.id = m.user_id WHERE m.boat_id = ? ORDER BY CASE m.role "
        "WHEN 'owner' THEN 0 WHEN 'skipper' THEN 1 WHEN 'mechanic' THEN 2 ELSE 3 END, u.email",
        (boat_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def gateways(conn: sqlite3.Connection, boat_id: int) -> list[dict]:
    rows = conn.execute("SELECT id, name, firmware, last_seen, created_at FROM gateways WHERE boat_id = ? ORDER BY created_at", (boat_id,)).fetchall()
    return [dict(r) for r in rows]


def create_boat(conn: sqlite3.Connection, name: str, owner_user_id: int) -> int:
    with write_tx(conn):
        cursor = conn.execute("INSERT INTO boats (name, profile, created_at) VALUES (?, 'harbor', ?)", (name.strip()[:60], db.now()))
        boat_id = cursor.lastrowid
        conn.execute("INSERT INTO memberships (user_id, boat_id, role) VALUES (?, ?, 'owner')", (owner_user_id, boat_id))
    return int(boat_id)


def create_user(conn: sqlite3.Connection, email: str, name: str, password: str, is_admin: bool = False) -> int:
    with write_tx(conn):
        cursor = conn.execute(
            "INSERT INTO users (email, name, password_hash, is_admin, created_at) VALUES (?, ?, ?, ?, ?)",
            (email.strip().lower(), name.strip()[:60], security.hash_password(password), int(is_admin), db.now()),
        )
    return int(cursor.lastrowid)


def update_user(conn: sqlite3.Connection, user_id: int, name: str | None = None, telegram_chat_id: str | None = None, password: str | None = None) -> None:
    sets, params = [], []
    if name is not None:
        sets.append("name = ?")
        params.append(name.strip()[:60])
    if telegram_chat_id is not None:
        sets.append("telegram_chat_id = ?")
        params.append(telegram_chat_id.strip()[:64])
    if password:
        if len(password) < 8:
            raise ValueError("La password deve avere almeno 8 caratteri")
        sets.append("password_hash = ?")
        params.append(security.hash_password(password))
    if not sets:
        return
    params.append(user_id)
    with write_tx(conn):
        conn.execute(f"UPDATE users SET {', '.join(sets)} WHERE id = ?", params)
        if password:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


def iso(ts: int | None) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds") if ts else ""


# ------------------------------------------------------------------ dashboard

METRIC_LABELS = {
    "temp": "Temperatura",
    "humidity": "Umidità",
    "dewpoint": "Punto di rugiada",
    "voltage": "Tensione",
    "roll": "Rollio",
    "pitch": "Beccaccio",
    "rssi": "Potenza segnale",
}
METRIC_UNITS = {
    "temp": "°C",
    "humidity": "%",
    "dewpoint": "°C",
    "voltage": "V",
    "roll": "°",
    "pitch": "°",
    "rssi": "dBm",
}


def chart_series(state: dict) -> list[dict]:
    """Every plottable series in the boat's current state, for the chart picker."""
    out = []
    for node in state["nodes"]:
        for key in sorted(node["state"]):
            metric, _, channel_text = key.partition("@")
            if metric not in METRIC_LABELS:
                continue
            channel = int(channel_text) if channel_text else None
            label = METRIC_LABELS[metric]
            if metric == "temp" and channel is not None:
                label += " · " + codec.TEMP_CHANNELS.get(channel, f"sonda {channel}")
            if metric == "voltage" and channel is not None:
                label += " · " + codec.VOLTAGE_CHANNELS.get(channel, f"canale {channel}")
            if metric == "rssi":
                label += " · " + ("Wi-Fi" if channel == 0 else "cellulare")
            out.append(
                {
                    "node": node["node_id"],
                    "metric": metric,
                    "channel": channel,
                    "label": label,
                    "unit": METRIC_UNITS[metric],
                    "node_label": node["name"],
                }
            )
    return out


def _battery_level(volts: float, thresholds: dict) -> str:
    if volts < thresholds["battery_critical_v"]:
        return "crit"
    return "warn" if volts < thresholds["battery_low_v"] else "ok"


def dashboard_view(state: dict) -> dict:
    """Ready-to-render view model for the status cards (keeps templates simple)."""
    t = state["thresholds"]
    nodes = state["nodes"]
    batteries = []
    for n in nodes:
        for channel, label in ((1, "Batteria servizi"), (2, "Batteria motore")):
            volts = n["state"].get(f"voltage@{channel}")
            if volts is not None:
                batteries.append({"label": label, "volts": volts, "node": n["name"], "level": _battery_level(volts, t)})
        cell = n["v_batt_v"]
        if n["node_id"] == 0 and cell:
            batteries.append({"label": "Tampone gateway", "volts": cell, "node": "", "level": "warn" if cell < 3.3 else "ok"})
        elif n["node_id"] != 0 and cell:
            batteries.append({"label": f"Cella {n['name']}", "volts": cell, "node": "", "level": "warn" if cell < t["node_low_batt_v"] else "ok"})

    bilge_nodes = [n for n in nodes if n["has_bilge"]]
    high = any(n["flag_bits"] & codec.FLAG_BILGE_HIGH for n in bilge_nodes)
    low = any(n["flag_bits"] & codec.FLAG_BILGE_LOW for n in bilge_nodes)
    if high:
        bilge_level, bilge_text = "crit", "ALLARME: livello alto"
    elif low:
        bilge_level, bilge_text = "warn", "Preallarme: livello basso"
    elif bilge_nodes:
        bilge_level, bilge_text = "ok", "Asciutta"
    else:
        bilge_level, bilge_text = "none", "Nessun nodo con galleggianti"
    bilge = {
        "level": bilge_level,
        "text": bilge_text,
        "nodes": [n["name"] for n in bilge_nodes],
        "wet_nodes": [n["name"] for n in bilge_nodes if n["flag_bits"] & (codec.FLAG_BILGE_LOW | codec.FLAG_BILGE_HIGH)],
        "activations_24h": state["bilge_activations_24h"],
    }

    climate = []
    for n in nodes:
        s = n["state"]
        if "temp" in s and "humidity" in s:
            margin = s["temp"] - s["dewpoint"] if "dewpoint" in s else None
            level = "ok"
            if margin is not None and margin < t["dewpoint_margin_k"]:
                level = "warn"
            elif s["humidity"] >= t["humidity_pct"]:
                level = "info"
            climate.append(
                {"node": n["name"], "temp": s["temp"], "humidity": s["humidity"], "dewpoint": s.get("dewpoint"), "margin": margin, "level": level}
            )

    probes = []
    for n in nodes:
        for channel, label in codec.TEMP_CHANNELS.items():
            temp = n["state"].get(f"temp@{channel}")
            if temp is not None:
                probes.append({"label": label, "temp": temp, "node": n["name"], "level": "warn" if temp < t["frost_c"] else "ok"})

    gateway = next((n for n in nodes if n["node_id"] == 0), None)
    gs = gateway["state"] if gateway else {}
    position = {
        "lat": gs.get("lat"),
        "lon": gs.get("lon"),
        "sats": gs.get("sats"),
        "ts": gateway["last_seen"] if gateway else None,
        "distance": state.get("distance_from_anchor_m"),
        "anchor": state.get("anchor"),
    }
    tilt = {
        "roll": gs.get("roll"),
        "pitch": gs.get("pitch"),
        "level": "crit" if gateway and gateway["flag_bits"] & codec.FLAG_TILT else "ok" if gs.get("roll") is not None else "none",
        "anchor_roll": (state.get("anchor") or {}).get("roll"),
        "anchor_pitch": (state.get("anchor") or {}).get("pitch"),
    }
    charge = {0: "a batteria", 1: "in carica", 2: "caricatore collegato"}.get(int(gs.get("status_charge", 0) or 0), "")
    gateway_view = {
        **(state["gateway"] or {}),
        "battery_v": gateway["v_batt_v"] if gateway else None,
        "charge": charge,
        "wifi_rssi": gs.get("rssi@0"),
        "uptime_days": gs.get("status_uptime_days"),
    }
    return {
        "batteries": batteries,
        "bilge": bilge,
        "climate": climate,
        "probes": probes,
        "position": position,
        "tilt": tilt,
        "gateway": gateway_view,
        "nodes": nodes,
    }
