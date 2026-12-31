"""Gateway ingest: timestamp resolution, de-duplication, storage and state.

Everything for one uplink batch runs in a single transaction together with the
alert evaluation, so the dashboard never shows measurements without the alerts
they imply (or the other way round).
"""

from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass

from . import codec, db
from .codec import FLAG_BILGE_LOW, Measurement
from .db import write_tx

EPOCH_FLOOR = 1_000_000_000  # rx_time at or above this is a Unix timestamp
MAX_AGE_S = 400 * 86400  # older entries are stamped with server time
FUTURE_TOLERANCE_S = 300

TS_DEVICE_CLOCK = 0  # gateway clock (NTP / GPS / server)
TS_UPTIME = 1  # derived from gateway uptime
TS_SERVER = 2  # receive time


@dataclass
class IngestResult:
    accepted: int
    duplicates: int
    server_time: int


def resolve_ts(entry: codec.Entry, batch: codec.Batch, server_now: int) -> tuple[int, int]:
    """Returns (timestamp, quality) for one entry; see docs/PROTOCOLLO.md."""
    ts, quality = server_now, TS_SERVER
    if entry.rx_time >= EPOCH_FLOOR:
        ts, quality = entry.rx_time, TS_DEVICE_CLOCK
    elif batch.time_valid:
        age = (batch.gateway_uptime - entry.rx_time) & 0xFFFFFFFF
        if age <= MAX_AGE_S:
            ts, quality = batch.gateway_time - age, TS_UPTIME
    if ts > server_now + FUTURE_TOLERANCE_S or ts < server_now - MAX_AGE_S:
        ts, quality = server_now, TS_SERVER
    return ts, quality


def state_key(metric: str, channel: int | None) -> str:
    return metric if channel is None else f"{metric}@{channel}"


def dew_point(temp_c: float, humidity_pct: float) -> float | None:
    """Magnus formula; None outside the valid humidity range."""
    if not (0.0 < humidity_pct <= 100.0):
        return None
    gamma = math.log(humidity_pct / 100.0) + (17.62 * temp_c) / (243.12 + temp_c)
    return 243.12 * gamma / (17.62 - gamma)


def entry_measurements(entry: codec.Entry) -> list[Measurement]:
    result = codec.measurements(entry)
    temp = next((m.value for m in result if m.metric == "temp" and m.channel is None), None)
    humidity = next((m.value for m in result if m.metric == "humidity"), None)
    if temp is not None and humidity is not None:
        dew = dew_point(temp, humidity)
        if dew is not None:
            result.append(Measurement("dewpoint", round(dew, 2)))
    return result


def _record_events(
    conn: sqlite3.Connection,
    boat_id: int,
    node_id: int,
    ts: int,
    old_flags: int,
    new_flags: int,
    rebooted: bool,
) -> None:
    if rebooted:
        conn.execute(
            "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, ?, ?, 'reboot', ?)",
            (boat_id, node_id, ts, "Riavvio del nodo (perdita di alimentazione o reset)" if node_id else "Riavvio del gateway"),
        )
    if (new_flags & FLAG_BILGE_LOW) and not (old_flags & FLAG_BILGE_LOW):
        conn.execute(
            "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, ?, ?, 'bilge_activation', ?)",
            (boat_id, node_id, ts, "Sentina: galleggiante basso attivato (avvio pompa)"),
        )


def _update_node_state(
    conn: sqlite3.Connection, boat_id: int, entry: codec.Entry, ts: int, server_now: int, measurements: list[Measurement]
) -> None:
    row = conn.execute(
        "SELECT flags, state, last_boot FROM nodes WHERE boat_id = ? AND node_id = ?", (boat_id, entry.node_id)
    ).fetchone()
    state: dict = db.loads(row["state"], {}) if row else {}
    for m in measurements:
        state[state_key(m.metric, m.channel)] = m.value
    # Keep the state small: it is rewritten on every packet.
    if len(state) > 64:
        state = dict(list(state.items())[-64:])
    kind = "gateway" if entry.node_id == codec.GATEWAY_NODE_ID else "node"
    if row is None:
        conn.execute(
            "INSERT INTO nodes (boat_id, node_id, name, kind, last_seq, last_boot, last_msg, flags, v_batt_mv, rssi, "
            "snr_x4, state, last_seen, ingested_at, boot_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (boat_id, entry.node_id, "", kind, entry.seq, entry.boot, entry.msg_type, entry.flags, entry.v_batt_mv,
             entry.rssi, entry.snr_x4, db.dumps(state), ts, server_now),
        )
        return
    rebooted = row["last_boot"] != entry.boot
    conn.execute(
        "UPDATE nodes SET last_seq = ?, last_boot = ?, last_msg = ?, flags = ?, v_batt_mv = ?, rssi = ?, snr_x4 = ?, "
        "state = ?, last_seen = ?, ingested_at = ?, boot_count = boot_count + ? WHERE boat_id = ? AND node_id = ?",
        (entry.seq, entry.boot, entry.msg_type, entry.flags, entry.v_batt_mv, entry.rssi, entry.snr_x4, db.dumps(state),
         ts, server_now, 1 if rebooted else 0, boat_id, entry.node_id),
    )
    _record_events(conn, boat_id, entry.node_id, ts, row["flags"], entry.flags, rebooted)


def ingest_batch(conn: sqlite3.Connection, gateway: sqlite3.Row, body: bytes, firmware: str = "") -> IngestResult:
    batch = codec.decode_batch(body)
    boat_id = gateway["boat_id"]
    server_now = db.now()
    accepted = duplicates = 0

    with write_tx(conn):
        conn.execute(
            "UPDATE gateways SET last_seen = ?, firmware = ? WHERE id = ?", (server_now, firmware[:32], gateway["id"])
        )
        for entry in batch.entries:
            ts, quality = resolve_ts(entry, batch, server_now)
            cursor = conn.execute(
                "INSERT OR IGNORE INTO packets (boat_id, node_id, boot, seq, msg_type, flags, v_batt_mv, rssi, snr_x4, "
                "ts, ts_quality, ingested_at, gateway_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (boat_id, entry.node_id, entry.boot, entry.seq, entry.msg_type, entry.flags, entry.v_batt_mv, entry.rssi,
                 entry.snr_x4, ts, quality, server_now, gateway["id"]),
            )
            if cursor.rowcount == 0:
                duplicates += 1
                continue
            measurements = entry_measurements(entry)
            conn.executemany(
                "INSERT INTO measurements (boat_id, node_id, ts, metric, channel, value) VALUES (?, ?, ?, ?, ?, ?)",
                [(boat_id, entry.node_id, ts, m.metric, m.channel, m.value) for m in measurements],
            )
            _update_node_state(conn, boat_id, entry, ts, server_now, measurements)
            accepted += 1

        if accepted:
            from . import alerts  # imported here: alerts depends on this module

            alerts.evaluate_boat(conn, boat_id, server_now)

    return IngestResult(accepted, duplicates, server_now)


__all__ = [
    "IngestResult",
    "ingest_batch",
    "resolve_ts",
    "entry_measurements",
    "dew_point",
    "state_key",
    "TS_DEVICE_CLOCK",
    "TS_UPTIME",
    "TS_SERVER",
]
