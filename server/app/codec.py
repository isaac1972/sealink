"""Reference implementation of the boatmon v1 wire format.

This mirrors ``protocol/boatmon_protocol.h`` byte for byte; the tests in
``tests/test_codec.py`` feed golden vectors produced by the C++ encoder into
this decoder, so the two never drift silently. See ``docs/PROTOCOLLO.md``.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Any

PROTO_VERSION = 1

MSG_PERIODIC = 0x01
MSG_EVENT = 0x02
MSG_BOOT = 0x03
MSG_BATCH = 0x10

FLAG_BILGE_LOW = 0x01
FLAG_BILGE_HIGH = 0x02
FLAG_TILT = 0x04
FLAG_LOW_BATT = 0x08
FLAG_SENSOR_ERR = 0x10

BATCH_TIME_VALID = 0x01
BATCH_BACKLOG = 0x02

REC_TEMP_HUM = 0x01
REC_TEMP = 0x02
REC_VOLTAGE = 0x03
REC_TILT = 0x04
REC_POSITION = 0x05
REC_STATUS = 0x06
REC_RSSI = 0x07

STAT_RESET_CAUSE = 0x01
STAT_SENSOR_ERR = 0x02
STAT_UPTIME_DAYS = 0x03
STAT_CHARGE = 0x04
STAT_CAPS = 0x06

# RSSI channels (kRecRssi).
LINK_WIFI = 0x00
LINK_CELL = 0x01

GATEWAY_NODE_ID = 0

NODE_HEADER_LEN = 10
NODE_MAX_RECORDS_BYTES = 48
NODE_MAX_PACKET_LEN = NODE_HEADER_LEN + NODE_MAX_RECORDS_BYTES + 1

BATCH_HEADER_LEN = 16
ENTRY_HEADER_LEN = 16
ENTRY_MAX_RECORDS_BYTES = 48
ENTRY_MAX_LEN = ENTRY_HEADER_LEN + ENTRY_MAX_RECORDS_BYTES
MAX_BATCH_ENTRIES = 48
BATCH_MAX_LEN = BATCH_HEADER_LEN + MAX_BATCH_ENTRIES * ENTRY_MAX_LEN

INVALID_TEMP = -32768

# Fixed length of every record type (type -> payload length, None = invalid type).
RECORD_LENGTHS = {REC_TEMP_HUM: 4, REC_TEMP: 3, REC_VOLTAGE: 3, REC_TILT: 4, REC_POSITION: 9, REC_STATUS: 2, REC_RSSI: 3}

# Payload layout per record type (struct format, little-endian).
RECORD_FORMATS = {
    REC_TEMP_HUM: "<hH",
    REC_TEMP: "<Bh",
    REC_VOLTAGE: "<BH",
    REC_TILT: "<hh",
    REC_POSITION: "<iiB",
    REC_STATUS: "<BB",
    REC_RSSI: "<Bh",
}

VOLTAGE_CHANNELS = {0: "Cella nodo", 1: "Servizi", 2: "Motore", 3: "Tampone gateway"}
TEMP_CHANNELS = {0: "Serbatoio acqua", 1: "Cabina", 2: "Vano motore", 3: "Esterno"}
STATUS_NAMES = {
    STAT_RESET_CAUSE: "reset_cause",
    STAT_SENSOR_ERR: "sensor_err",
    STAT_UPTIME_DAYS: "uptime_days",
    STAT_CHARGE: "charge",
    STAT_CAPS: "capabilities",
}
CAPABILITY_LABELS = {
    0x01: "SHT31",
    0x02: "DS18B20",
    0x04: "galleggiante basso",
    0x08: "galleggiante alto",
    0x10: "partitore ADC",
    0x20: "INA219",
}
MSG_NAMES = {MSG_PERIODIC: "periodic", MSG_EVENT: "event", MSG_BOOT: "boot"}


class ProtocolError(ValueError):
    """Raised when a frame is malformed; the caller should drop it."""


def crc8(data: bytes) -> int:
    """CRC-8/MAXIM (poly 0x31 reflected, init 0x00), as used by Dallas/OneWire."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8C if crc & 1 else crc >> 1
    return crc


@dataclass(frozen=True)
class Record:
    type: int
    raw: bytes

    def fields(self) -> tuple[Any, ...]:
        return struct.unpack(RECORD_FORMATS[self.type], self.raw)


@dataclass
class NodePacket:
    node_id: int
    seq: int
    boot: int
    msg_type: int
    flags: int
    v_batt_mv: int
    records: list[Record] = field(default_factory=list)

    @property
    def msg_name(self) -> str:
        return MSG_NAMES.get(self.msg_type, f"0x{self.msg_type:02x}")


@dataclass
class Entry(NodePacket):
    """A node packet as seen by the gateway, with link metadata and receive time."""

    rssi: int = 0
    snr_x4: int = 0
    rx_time: int = 0


@dataclass
class Batch:
    flags: int
    batch_seq: int
    gateway_time: int
    gateway_uptime: int
    entries: list[Entry] = field(default_factory=list)

    @property
    def time_valid(self) -> bool:
        return bool(self.flags & BATCH_TIME_VALID)


@dataclass(frozen=True)
class Measurement:
    """One scalar in engineering units, ready for storage."""

    metric: str
    value: float
    channel: int | None = None


# --------------------------------------------------------------------- decode


def decode_records(blob: bytes) -> tuple[list[Record], int]:
    """Parses a TLV blob; returns the known records and how many were skipped.

    Unknown record types are skipped transparently so a node running newer
    firmware keeps working with an older server.
    """
    records: list[Record] = []
    skipped = 0
    pos = 0
    while pos < len(blob):
        if pos + 2 > len(blob):
            raise ProtocolError("truncated record header")
        rtype, rlen = blob[pos], blob[pos + 1]
        expected = RECORD_LENGTHS.get(rtype)
        if expected is None:
            if pos + 2 + rlen > len(blob):
                raise ProtocolError("truncated unknown record")
            skipped += 1
            pos += 2 + rlen
            continue
        if rlen != expected or pos + 2 + rlen > len(blob):
            raise ProtocolError(f"bad length {rlen} for record type 0x{rtype:02x}")
        records.append(Record(rtype, blob[pos + 2 : pos + 2 + rlen]))
        pos += 2 + rlen
    return records, skipped


def decode_node_packet(buf: bytes) -> NodePacket:
    if len(buf) < NODE_HEADER_LEN + 1 or len(buf) > NODE_MAX_PACKET_LEN:
        raise ProtocolError("bad packet length")
    if buf[0] != PROTO_VERSION:
        raise ProtocolError(f"unsupported protocol version {buf[0]}")
    body = len(buf) - 1
    if crc8(buf[:body]) != buf[body]:
        raise ProtocolError("crc mismatch")
    _, node_id, seq, boot, msg_type, flags, n_records, v_batt = struct.unpack_from("<BBHBBBBH", buf, 0)
    records, skipped = decode_records(buf[NODE_HEADER_LEN:body])
    if len(records) + skipped != n_records:
        raise ProtocolError("record count mismatch")
    return NodePacket(node_id, seq, boot, msg_type, flags, v_batt, records)


def decode_entry(buf: bytes, offset: int = 0) -> tuple[Entry, int]:
    """Decodes one batch entry at ``offset``; returns the entry and bytes consumed."""
    if offset + ENTRY_HEADER_LEN > len(buf):
        raise ProtocolError("truncated entry header")
    node_id, seq, boot, msg_type, flags, rlen, v_batt, rssi, snr, rx_time = struct.unpack_from(
        "<BHBBBBHhbI", buf, offset
    )
    if rlen > ENTRY_MAX_RECORDS_BYTES or offset + ENTRY_HEADER_LEN + rlen > len(buf):
        raise ProtocolError("truncated entry records")
    records, _skipped = decode_records(buf[offset + ENTRY_HEADER_LEN : offset + ENTRY_HEADER_LEN + rlen])
    entry = Entry(node_id, seq, boot, msg_type, flags, v_batt, records, rssi=rssi, snr_x4=snr, rx_time=rx_time)
    return entry, ENTRY_HEADER_LEN + rlen


def decode_batch(buf: bytes) -> Batch:
    if len(buf) < BATCH_HEADER_LEN:
        raise ProtocolError("batch too short")
    proto, msg_type, flags, hlen, batch_seq, n_entries, gw_time, gw_uptime = struct.unpack_from("<BBBBHHII", buf, 0)
    if proto != PROTO_VERSION:
        raise ProtocolError(f"unsupported protocol version {proto}")
    if msg_type != MSG_BATCH:
        raise ProtocolError(f"unexpected message type 0x{msg_type:02x}")
    if hlen != BATCH_HEADER_LEN:
        raise ProtocolError(f"unsupported batch header length {hlen}")
    batch = Batch(flags, batch_seq, gw_time, gw_uptime)
    pos = hlen
    for _ in range(n_entries):
        entry, used = decode_entry(buf, pos)
        batch.entries.append(entry)
        pos += used
    if n_entries > MAX_BATCH_ENTRIES or len(batch.entries) != n_entries:
        raise ProtocolError("entry count mismatch")
    if pos != len(buf):
        raise ProtocolError(f"{len(buf) - pos} trailing bytes")
    return batch


# --------------------------------------------------------------------- encode


def _clamp_i16(v: float) -> int:
    return 32000 if v > 32000 else -32000 if v < -32000 else int(v + 0.5) if v >= 0 else int(v - 0.5)


def _clamp_u16(v: float) -> int:
    return 0 if v <= 0 else 65535 if v > 65535 else int(v + 0.5)


def rec_temp_hum(temp_c: float, hum_pct: float) -> bytes:
    return struct.pack("<BBhH", REC_TEMP_HUM, 4, _clamp_i16(temp_c * 10), _clamp_u16(hum_pct * 10))


def rec_temp(channel: int, temp_c: float | None) -> bytes:
    value = INVALID_TEMP if temp_c is None else _clamp_i16(temp_c * 10)
    return struct.pack("<BBbh", REC_TEMP, 3, channel, value)


def rec_voltage(channel: int, millivolts: float) -> bytes:
    return struct.pack("<BBBH", REC_VOLTAGE, 3, channel, _clamp_u16(millivolts))


def rec_tilt(roll_deg: float, pitch_deg: float) -> bytes:
    return struct.pack("<BBhh", REC_TILT, 4, _clamp_i16(roll_deg * 100), _clamp_i16(pitch_deg * 100))


def rec_position(lat: float, lon: float, satellites: int) -> bytes:
    return struct.pack("<BBiiB", REC_POSITION, 9, int(lat * 1e7), int(lon * 1e7), satellites)


def rec_status(code: int, value: int) -> bytes:
    return struct.pack("<BBBB", REC_STATUS, 2, code, value)


def rec_rssi(channel: int, dbm: int) -> bytes:
    return struct.pack("<BBbh", REC_RSSI, 3, channel, dbm)


def encode_node_packet(
    node_id: int,
    seq: int,
    boot: int,
    msg_type: int,
    flags: int,
    v_batt_mv: int,
    records: list[bytes],
) -> bytes:
    body = struct.pack("<BBHBBBBH", PROTO_VERSION, node_id, seq, boot, msg_type, flags, len(records), v_batt_mv)
    blob = b"".join(records)
    if len(blob) > NODE_MAX_RECORDS_BYTES:
        raise ValueError("records too long for one packet")
    body += blob
    return body + bytes([crc8(body)])


def encode_entry(entry: Entry) -> bytes:
    blob = b"".join(r.type.to_bytes(1, "little") + len(r.raw).to_bytes(1, "little") + r.raw for r in entry.records)
    if len(blob) > ENTRY_MAX_RECORDS_BYTES:
        raise ValueError("records too long for one entry")
    header = struct.pack(
        "<BHBBBBHhbI",
        entry.node_id,
        entry.seq,
        entry.boot,
        entry.msg_type,
        entry.flags,
        len(blob),
        entry.v_batt_mv,
        entry.rssi,
        entry.snr_x4,
        entry.rx_time,
    )
    return header + blob


def encode_batch(batch_seq: int, time_s: int, uptime_s: int, flags: int, entries: list[Entry]) -> bytes:
    if len(entries) > MAX_BATCH_ENTRIES:
        raise ValueError("too many entries for one batch")
    body = b"".join(encode_entry(e) for e in entries)
    header = struct.pack("<BBBBHHII", PROTO_VERSION, MSG_BATCH, flags, BATCH_HEADER_LEN, batch_seq, len(entries), time_s, uptime_s)
    return header + body


# ---------------------------------------------------------------- normalise


def measurements(entry: Entry) -> list[Measurement]:
    """Expands an entry's records into scalar measurements in engineering units."""
    out: list[Measurement] = []
    if entry.v_batt_mv:
        own_cell = 3 if entry.node_id == GATEWAY_NODE_ID else 0
        out.append(Measurement("voltage", entry.v_batt_mv / 1000.0, own_cell))
    for rec in entry.records:
        if rec.type == REC_TEMP_HUM:
            t, h = rec.fields()
            if t != INVALID_TEMP:
                out.append(Measurement("temp", t / 10.0))
            out.append(Measurement("humidity", h / 10.0))
        elif rec.type == REC_TEMP:
            channel, t = rec.fields()
            if t != INVALID_TEMP:
                out.append(Measurement("temp", t / 10.0, channel))
        elif rec.type == REC_VOLTAGE:
            channel, mv = rec.fields()
            out.append(Measurement("voltage", mv / 1000.0, channel))
        elif rec.type == REC_TILT:
            roll, pitch = rec.fields()
            out.append(Measurement("roll", roll / 100.0))
            out.append(Measurement("pitch", pitch / 100.0))
        elif rec.type == REC_POSITION:
            lat, lon, sats = rec.fields()
            out.append(Measurement("lat", lat / 1e7))
            out.append(Measurement("lon", lon / 1e7))
            out.append(Measurement("sats", float(sats)))
        elif rec.type == REC_STATUS:
            code, value = rec.fields()
            out.append(Measurement(f"status_{STATUS_NAMES.get(code, f'0x{code:02x}')}", float(value)))
        elif rec.type == REC_RSSI:
            channel, dbm = rec.fields()
            out.append(Measurement("rssi", float(dbm), channel))
    return out
