"""Per-boat thresholds (stored as JSON in boats.settings) and their defaults.

Values are in engineering units: volts, degrees Celsius, percent, metres,
minutes. ``disabled_rules`` lists rule names the owner switched off.
"""

from __future__ import annotations

import sqlite3

from . import db

DEFAULT_THRESHOLDS: dict = {
    "node_low_batt_v": 3.55,
    "battery_low_v": 12.0,
    "battery_critical_v": 11.8,
    "frost_c": 3.0,
    "humidity_pct": 75.0,
    "dewpoint_margin_k": 2.0,
    "tilt_deg": 5.0,
    "geofence_m": 100,
    "node_offline_min": 45,
    "gateway_offline_min": 15,
    "rssi_min_dbm": -110,
    "cooldown_min": {"critical": 30, "warning": 120, "info": 1440},
    "disabled_rules": [],
}

# Numeric fields editable from the settings form, with their validation range.
EDITABLE_FIELDS: dict[str, tuple[float, float]] = {
    "node_low_batt_v": (3.0, 4.0),
    "battery_low_v": (10.0, 13.0),
    "battery_critical_v": (9.0, 12.5),
    "frost_c": (-5.0, 10.0),
    "humidity_pct": (40.0, 100.0),
    "dewpoint_margin_k": (0.0, 10.0),
    "tilt_deg": (1.0, 30.0),
    "geofence_m": (20, 2000),
    "node_offline_min": (5, 1440),
    "gateway_offline_min": (2, 1440),
    "rssi_min_dbm": (-125, -80),
}


def load_thresholds(boat: sqlite3.Row) -> dict:
    stored = db.loads(boat["settings"], {})
    merged = {**DEFAULT_THRESHOLDS, **{k: v for k, v in stored.items() if k != "cooldown_min"}}
    merged["cooldown_min"] = {**DEFAULT_THRESHOLDS["cooldown_min"], **stored.get("cooldown_min", {})}
    disabled = stored.get("disabled_rules", [])
    merged["disabled_rules"] = [r for r in disabled if isinstance(r, str)]
    return merged


def save_thresholds(conn: sqlite3.Connection, boat_id: int, thresholds: dict) -> None:
    conn.execute("UPDATE boats SET settings = ? WHERE id = ?", (db.dumps(thresholds), boat_id))
