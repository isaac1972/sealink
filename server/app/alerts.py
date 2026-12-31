"""Alert rules and their state machine.

Rules are evaluated for a whole boat after each ingested batch and once a
minute by the watchdog (that is what catches devices going silent). An alert
is opened on the first active finding, re-announced only after a per-severity
cooldown, escalated if it gets worse, and resolved when the condition clears
or the rule stops applying (profile change, rule disabled).
"""

from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass

from . import codec, db
from .db import write_tx
from .thresholds import load_thresholds

ALL_PROFILES = ("harbor", "navigation", "storage")
_SEVERITY_RANK = {"info": 0, "warning": 1, "critical": 2}
_BASE_URL = ""
_CHANNELS: tuple[str, ...] = ()


def configure(base_url: str, telegram: bool = False, email: bool = False) -> None:
    """Sets the dashboard link in notifications and which channels are set up."""
    global _BASE_URL, _CHANNELS
    _BASE_URL = base_url.rstrip("/")
    _CHANNELS = tuple(k for k, on in (("telegram", telegram), ("email", email)) if on)


@dataclass(frozen=True)
class RuleDef:
    name: str
    severity: str
    title: str
    profiles: tuple[str, ...]
    description: str


RULES: dict[str, RuleDef] = {
    d.name: d
    for d in (
        RuleDef("bilge_low", "warning", "Sentina: livello basso", ALL_PROFILES,
                "Galleggiante di preallarme attivo: acqua nella sentina."),
        RuleDef("bilge_high", "critical", "Sentina: livello ALTO", ALL_PROFILES,
                "Galleggiante di allarme attivo: acqua sopra la soglia di sicurezza."),
        RuleDef("tilt", "critical", "Inclinazione anomala", ("harbor",),
                "Rollio/beccaccio diverso dall'ancora di inclinazione."),
        RuleDef("geofence", "critical", "Barca fuori posizione", ("harbor",),
                "GPS oltre il raggio dall'ancora di posizione."),
        RuleDef("low_batt_node", "warning", "Batteria nodo scarica", ALL_PROFILES,
                "La cella del nodo è sotto la soglia: sostituirla presto."),
        RuleDef("low_batt_services", "warning", "Batteria servizi scarica", ALL_PROFILES,
                "Tensione batteria servizi sotto la soglia."),
        RuleDef("low_batt_engine", "warning", "Batteria motore scarica", ALL_PROFILES,
                "Tensione batteria avviamento sotto la soglia."),
        RuleDef("low_batt_gateway", "warning", "Batteria tampone gateway scarica", ALL_PROFILES,
                "La 18650 del gateway è scarica: verifica l'alimentazione di bordo."),
        RuleDef("frost", "warning", "Rischio gelo serbatoio", ALL_PROFILES,
                "Temperatura vicino al serbatoio acqua sotto la soglia."),
        RuleDef("frost_engine", "warning", "Rischio gelo vano motore", ALL_PROFILES,
                "Temperatura del vano motore sotto la soglia."),
        RuleDef("high_humidity", "info", "Umidità elevata", ALL_PROFILES,
                "Umidità relativa sopra la soglia: areare."),
        RuleDef("condensation", "warning", "Rischio condensa", ALL_PROFILES,
                "Temperatura vicina al punto di rugiada."),
        RuleDef("sensor_error", "warning", "Sensore in errore", ALL_PROFILES,
                "Il nodo segnala una lettura non valida."),
        RuleDef("weak_signal", "info", "Segnale radio debole", ALL_PROFILES,
                "RSSI del nodo sotto la soglia: verifica antenna/posizione."),
        RuleDef("node_offline", "warning", "Nodo offline", ALL_PROFILES,
                "Nessun pacchetto da oltre il tempo impostato."),
        RuleDef("gateway_offline", "critical", "Gateway offline", ALL_PROFILES,
                "Il gateway non contatta il server da troppo tempo."),
    )
}


@dataclass(frozen=True)
class Finding:
    node_id: int
    rule: str
    active: bool
    severity: str | None = None  # None = the rule's default severity
    value: float | None = None
    detail: str = ""


# ------------------------------------------------------------------- helpers


def _get(state: dict, key: str) -> float | None:
    value = state.get(key)
    return float(value) if isinstance(value, (int, float)) else None


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _last_values(conn: sqlite3.Connection, boat_id: int, node_id: int, metric: str, count: int) -> list[float]:
    rows = conn.execute(
        "SELECT value FROM measurements WHERE boat_id = ? AND node_id = ? AND metric = ? AND channel IS NULL "
        "ORDER BY ts DESC, id DESC LIMIT ?",
        (boat_id, node_id, metric, count),
    ).fetchall()
    return [r["value"] for r in rows]


def _sustained(conn: sqlite3.Connection, boat_id: int, node_id: int, metric: str, center: float, limit: float) -> bool:
    """True when the last two samples both depart from `center` by more than `limit`."""
    values = _last_values(conn, boat_id, node_id, metric, 2)
    return len(values) == 2 and all(abs(v - center) > limit for v in values)


# ------------------------------------------------------------------- rules


def _node_findings(conn: sqlite3.Connection, boat_id: int, node: sqlite3.Row, thresholds: dict, anchor: dict) -> list[Finding]:
    nid, flags, state = node["node_id"], node["flags"], db.loads(node["state"], {})
    out: list[Finding] = [
        Finding(nid, "bilge_low", bool(flags & codec.FLAG_BILGE_LOW), detail="galleggiante basso"),
        Finding(nid, "bilge_high", bool(flags & codec.FLAG_BILGE_HIGH), detail="galleggiante alto"),
        Finding(nid, "sensor_error", bool(flags & codec.FLAG_SENSOR_ERR), detail="flag errore sensore"),
    ]
    vbatt = node["v_batt_mv"] / 1000.0
    if nid != codec.GATEWAY_NODE_ID:
        out.append(
            Finding(nid, "low_batt_node", bool(vbatt) and vbatt < thresholds["node_low_batt_v"], value=vbatt or None,
                    detail=f"{vbatt:.2f} V" if vbatt else "")
        )
    out.append(
        Finding(nid, "weak_signal", bool(node["last_seen"]) and node["rssi"] != 0 and node["rssi"] < thresholds["rssi_min_dbm"],
                value=node["rssi"] or None, detail=f"{node['rssi']} dBm" if node["rssi"] else "")
    )
    if nid == codec.GATEWAY_NODE_ID:
        out.append(
            Finding(nid, "low_batt_gateway", bool(vbatt) and vbatt < 3.5, value=vbatt or None,
                    detail=f"{vbatt:.2f} V" if vbatt else "")
    )
    for channel, rule, label in ((1, "low_batt_services", "servizi"), (2, "low_batt_engine", "motore")):
        volts = _get(state, f"voltage@{channel}")
        if volts is None:
            out.append(Finding(nid, rule, False))
            continue
        active = volts < thresholds["battery_low_v"]
        severity = "critical" if volts < thresholds["battery_critical_v"] else "warning"
        out.append(Finding(nid, rule, active, severity if active else "warning", volts, f"{volts:.2f} V ({label})"))
    for channel, rule in ((0, "frost"), (2, "frost_engine")):
        temp = _get(state, f"temp@{channel}")
        if temp is None:
            out.append(Finding(nid, rule, False))
        else:
            out.append(Finding(nid, rule, temp < thresholds["frost_c"], value=temp, detail=f"{temp:.1f} °C"))
    humidity = _get(state, "humidity")
    if humidity is not None:
        out.append(Finding(nid, "high_humidity", humidity >= thresholds["humidity_pct"], value=humidity, detail=f"{humidity:.0f} %"))
    temp, dew = _get(state, "temp"), _get(state, "dewpoint")
    if temp is not None and dew is not None:
        margin = temp - dew
        out.append(
            Finding(nid, "condensation", margin < thresholds["dewpoint_margin_k"], value=margin,
                    detail=f"rugiada a {dew:.1f} °C, margine {margin:.1f} K")
        )
    return out


def _movement_findings(
    conn: sqlite3.Connection, boat_id: int, gateway_node: sqlite3.Row | None, thresholds: dict, anchor: dict
) -> list[Finding]:
    if gateway_node is None:
        return []
    nid = gateway_node["node_id"]
    state = db.loads(gateway_node["state"], {})
    roll, pitch = _get(state, "roll"), _get(state, "pitch")
    tilted = bool(gateway_node["flags"] & codec.FLAG_TILT)
    detail = ""
    if roll is not None and pitch is not None:
        detail = f"rollio {roll:.1f}°, beccaccio {pitch:.1f}°"
        base_roll, base_pitch = anchor.get("roll"), anchor.get("pitch")
        if base_roll is not None and base_pitch is not None:
            limit = thresholds["tilt_deg"]
            tilted = tilted or (
                _sustained(conn, boat_id, nid, "roll", float(base_roll), limit)
                or _sustained(conn, boat_id, nid, "pitch", float(base_pitch), limit)
            )
    lat, lon = _get(state, "lat"), _get(state, "lon")
    off_anchor, distance = False, None
    if lat is not None and lon is not None and anchor.get("lat") is not None:
        distance = haversine_m(lat, lon, float(anchor["lat"]), float(anchor["lon"]))
        lats = _last_values(conn, boat_id, nid, "lat", 2)
        lons = _last_values(conn, boat_id, nid, "lon", 2)
        off_anchor = distance > thresholds["geofence_m"] and len(lats) == 2 and all(
            haversine_m(a, b, float(anchor["lat"]), float(anchor["lon"])) > thresholds["geofence_m"] for a, b in zip(lats, lons)
        )
    return [
        Finding(nid, "tilt", tilted, detail=detail),
        Finding(nid, "geofence", off_anchor, value=distance, detail=f"{distance:.0f} m dall'ancora" if distance is not None else ""),
    ]


def _offline_findings(conn: sqlite3.Connection, boat_id: int, nodes: list[sqlite3.Row], thresholds: dict, now: int) -> list[Finding]:
    out: list[Finding] = []
    gateway_down = False
    for node in nodes:
        last = node["last_seen"]
        if last is None:
            continue
        age = now - last
        if node["node_id"] == codec.GATEWAY_NODE_ID:
            gateway_down = age > thresholds["gateway_offline_min"] * 60
            out.append(Finding(0, "gateway_offline", gateway_down, value=age / 60.0, detail=f"ultimo contatto {age // 60} min fa"))
        else:
            out.append(Finding(node["node_id"], "node_offline", age > thresholds["node_offline_min"] * 60,
                               value=age / 60.0, detail=f"ultimo contatto {age // 60} min fa"))
    # A dead gateway silences every node at once: report the root cause only.
    if gateway_down:
        out = [f for f in out if f.rule == "gateway_offline"]
    return out


# ------------------------------------------------------------- state machine


def _recipients(conn: sqlite3.Connection, boat_id: int, kind: str) -> list[tuple[int, str]]:
    """Members who want `kind` of notification for this boat, with their address."""
    column = "m.notify_telegram" if kind == "telegram" else "m.notify_email"
    rows = conn.execute(
        f"SELECT u.id, u.email, u.telegram_chat_id FROM memberships m JOIN users u ON u.id = m.user_id "
        f"WHERE m.boat_id = ? AND u.disabled = 0 AND {column} = 1",
        (boat_id,),
    ).fetchall()
    out = []
    for r in rows:
        if kind == "telegram":
            if r["telegram_chat_id"]:
                out.append((r["id"], r["telegram_chat_id"]))
        elif r["email"]:
            out.append((r["id"], r["email"]))
    return out


def _enqueue(conn: sqlite3.Connection, boat_id: int, alert_id: int | None, kind: str, subject: str, body: str, now: int) -> None:
    for user_id, target in _recipients(conn, boat_id, kind):
        conn.execute(
            "INSERT INTO notifications (boat_id, user_id, alert_id, kind, target, subject, body, status, attempts, "
            "next_attempt, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 0, ?, ?)",
            (boat_id, user_id, alert_id, kind, target, subject, body, now, now),
        )


def _notify(
    conn: sqlite3.Connection, boat: sqlite3.Row, alert_id: int | None, rule: str, severity: str, detail: str, action: str, now: int
) -> None:
    title = RULES[rule].title
    name = boat["name"]
    icon = {"critical": "🔴", "warning": "🟠", "info": "ℹ️"}[severity]
    link = f"{_BASE_URL}/boats/{boat['id']}" if _BASE_URL else ""
    if action == "resolved":
        subject = f"Risolto: {title}"
        body = f"✅ {name}: condizione tornata normale — {title}"
    elif action == "escalated":
        subject = f"{icon} Peggiorato: {title}"
        body = f"{icon} {name}: peggiorato — {title}" + (f": {detail}" if detail else "")
    else:
        subject = f"{icon} {title}"
        body = f"{icon} {name}: {title}" + (f": {detail}" if detail else "")
    if link:
        body += f"\n{link}"
    for kind in _CHANNELS:
        _enqueue(conn, boat["id"], alert_id, kind, f"[{name}] {subject}", body, now)


def _log(conn: sqlite3.Connection, boat_id: int, node_id: int, rule: str, action: str, severity: str, value, detail: str, now: int) -> None:
    conn.execute(
        "INSERT INTO alert_log (boat_id, node_id, rule, action, severity, value, detail, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (boat_id, node_id, rule, action, severity, value, detail, now),
    )


def _apply(conn: sqlite3.Connection, boat: sqlite3.Row, findings: list[Finding], thresholds: dict, now: int) -> int:
    boat_id = boat["id"]
    changed = 0
    for f in findings:
        severity = f.severity or RULES[f.rule].severity
        row = conn.execute(
            "SELECT * FROM alerts WHERE boat_id = ? AND node_id = ? AND rule = ?", (boat_id, f.node_id, f.rule)
        ).fetchone()
        if not f.active:
            if row is not None:
                conn.execute("DELETE FROM alerts WHERE id = ?", (row["id"],))
                _log(conn, boat_id, f.node_id, f.rule, "resolved", row["severity"], f.value, f.detail, now)
                if row["state"] == "open" and row["severity"] == "critical":
                    _notify(conn, boat, None, f.rule, row["severity"], "", "resolved", now)
                changed += 1
            continue

        if row is None:
            cursor = conn.execute(
                "INSERT INTO alerts (boat_id, node_id, rule, severity, state, value, detail, opened_at, last_notified, "
                "last_value_at) VALUES (?, ?, ?, ?, 'open', ?, ?, ?, ?, ?)",
                (boat_id, f.node_id, f.rule, severity, f.value, f.detail, now, now, now),
            )
            _log(conn, boat_id, f.node_id, f.rule, "opened", severity, f.value, f.detail, now)
            _notify(conn, boat, cursor.lastrowid, f.rule, severity, f.detail, "opened", now)
            changed += 1
            continue

        escalated = _SEVERITY_RANK[severity] > _SEVERITY_RANK[row["severity"]]
        cooldown = thresholds["cooldown_min"].get(severity, 120) * 60
        due = row["state"] == "open" and now - (row["last_notified"] or 0) >= cooldown
        new_severity = severity if escalated else row["severity"]
        conn.execute(
            "UPDATE alerts SET severity = ?, value = ?, detail = ?, last_value_at = ?, last_notified = ? WHERE id = ?",
            (new_severity, f.value, f.detail, now, now if (escalated or due) else row["last_notified"], row["id"]),
        )
        if escalated:
            _log(conn, boat_id, f.node_id, f.rule, "escalated", severity, f.value, f.detail, now)
            _notify(conn, boat, row["id"], f.rule, severity, f.detail, "escalated", now)
            changed += 1
        elif due:
            _log(conn, boat_id, f.node_id, f.rule, "notified", severity, f.value, f.detail, now)
            _notify(conn, boat, row["id"], f.rule, severity, f.detail, "notified", now)
            changed += 1
    return changed


def evaluate_boat(conn: sqlite3.Connection, boat_id: int, now: int | None = None) -> int:
    """Runs every rule for one boat inside its own transaction; returns state changes."""
    now = now or db.now()
    boat = conn.execute("SELECT * FROM boats WHERE id = ?", (boat_id,)).fetchone()
    if boat is None:
        return 0
    thresholds = load_thresholds(boat)
    anchor = db.loads(boat["anchor"], {})
    disabled = set(thresholds["disabled_rules"])
    profile = boat["profile"]
    nodes = conn.execute("SELECT * FROM nodes WHERE boat_id = ?", (boat_id,)).fetchall()
    gateway_node = next((n for n in nodes if n["node_id"] == codec.GATEWAY_NODE_ID), None)

    candidates: dict[tuple[int, str], Finding] = {}
    for node in nodes:
        for f in _node_findings(conn, boat_id, node, thresholds, anchor):
            candidates[(f.node_id, f.rule)] = f
    for f in _movement_findings(conn, boat_id, gateway_node, thresholds, anchor):
        candidates[(f.node_id, f.rule)] = f
    for f in _offline_findings(conn, boat_id, nodes, thresholds, now):
        candidates[(f.node_id, f.rule)] = f
    # Every rule must get a verdict so alerts close when a rule stops applying.
    for (nid, rule), f in list(candidates.items()):
        if rule in disabled or profile not in RULES[rule].profiles:
            candidates[(nid, rule)] = Finding(nid, rule, False)

    with write_tx(conn):
        return _apply(conn, boat, list(candidates.values()), thresholds, now)


def acknowledge(conn: sqlite3.Connection, alert_id: int, user_id: int) -> bool:
    now = db.now()
    with write_tx(conn):
        row = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
        if row is None:
            return False
        conn.execute("UPDATE alerts SET state = 'ack', acked_by = ?, acked_at = ? WHERE id = ?", (user_id, now, alert_id))
        _log(conn, row["boat_id"], row["node_id"], row["rule"], "acknowledged", row["severity"], row["value"], row["detail"], now)
    return True


def acknowledge_all(conn: sqlite3.Connection, boat_id: int, user_id: int) -> int:
    now = db.now()
    with write_tx(conn):
        rows = conn.execute("SELECT * FROM alerts WHERE boat_id = ? AND state = 'open'", (boat_id,)).fetchall()
        for row in rows:
            conn.execute("UPDATE alerts SET state = 'ack', acked_by = ?, acked_at = ? WHERE id = ?", (user_id, now, row["id"]))
            _log(conn, boat_id, row["node_id"], row["rule"], "acknowledged", row["severity"], row["value"], row["detail"], now)
    return len(rows)
