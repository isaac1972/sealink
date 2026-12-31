"""Cross-language protocol check: vectors produced by the C++ encoder in
protocol/boatmon_protocol.h must decode here to exactly the same values."""

from __future__ import annotations

import shutil
import struct
import subprocess
import pathlib

import pytest

from app import codec

HERE = pathlib.Path(__file__).parent
HOST_TEST = HERE.parent.parent / "firmware" / "host_tests" / "host_protocol_test.cpp"


def _compile_host_test(tmp_path):
    compiler = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
    if compiler is None:
        pytest.skip("nessun compilatore C++ disponibile")
    binary = tmp_path / "hpt"
    subprocess.run([compiler, "-std=c++11", "-w", "-O1", "-I", str(HERE.parent.parent / "protocol"), str(HOST_TEST), "-o", str(binary)], check=True)
    return binary


def _vectors(tmp_path):
    binary = _compile_host_test(tmp_path)
    out = subprocess.run([str(binary)], check=True, capture_output=True, text=True).stdout
    vectors: dict[str, str] = {}
    for line in out.splitlines():
        name, hexdata, *_ = line.split()
        vectors[name] = hexdata
    return vectors


def test_crc8_matches_catalog_check_value():
    assert codec.crc8(b"123456789") == 0xA1


def test_cpp_vectors_decode_identically(tmp_path):
    vectors = _vectors(tmp_path)

    v1 = codec.decode_node_packet(bytes.fromhex(vectors["V1"]))
    assert (v1.node_id, v1.seq, v1.boot, v1.msg_type, v1.flags, v1.v_batt_mv) == (7, 1234, 0x5A, codec.MSG_EVENT, codec.FLAG_BILGE_LOW | codec.FLAG_SENSOR_ERR, 3590)
    kinds = [(r.type, r.fields()) for r in v1.records]
    assert kinds == [
        (codec.REC_TEMP_HUM, (216, 584)),
        (codec.REC_TEMP, (2, 183)),
        (codec.REC_VOLTAGE, (1, 12543)),
        (codec.REC_STATUS, (codec.STAT_RESET_CAUSE, 3)),
    ]

    v2 = codec.decode_node_packet(bytes.fromhex(vectors["V2"]))
    assert (v2.node_id, v2.seq, v2.boot, v2.flags, v2.v_batt_mv) == (0, 65535, 1, codec.FLAG_TILT, 3900)
    # The firmware computes lat*1e7 in float32, so the 7th decimal is rounded:
    # 44.1234567f * 1e7 = 441234560 (about 1e-6 deg, i.e. ~10 cm, of precision).
    assert [r.fields() for r in v2.records] == [
        (441234560, 87654320, 9),
        (-1234, 456),
        (0, -67),
        (codec.STAT_CHARGE, 2),
        (3, 3950),
    ]

    v3 = codec.decode_node_packet(bytes.fromhex(vectors["V3"]))
    assert (v3.node_id, v3.seq, v3.boot, v3.msg_type, v3.flags, v3.v_batt_mv, v3.records) == (1, 0, 0, codec.MSG_BOOT, 0, 3600, [])

    v4 = codec.decode_node_packet(bytes.fromhex(vectors["V4"]))
    assert [r.fields() for r in v4.records] == [(-52, 1000), (0, -128), (1, codec.INVALID_TEMP)]

    batch = codec.decode_batch(bytes.fromhex(vectors["VB"]))
    assert batch.time_valid and batch.batch_seq == 77 and batch.gateway_time == 1769913600 and batch.gateway_uptime == 123456
    assert [(e.node_id, e.seq, e.rssi, e.snr_x4, e.rx_time) for e in batch.entries] == [(7, 1234, -87, 35, 1769913540), (0, 65535, 0, 0, 1769913590)]
    assert batch.entries[0].records == v1.records

    e, consumed = codec.decode_entry(bytes.fromhex(vectors["E1"]))
    assert consumed == len(bytes.fromhex(vectors["E1"])) and e.records == v1.records


def test_python_encoder_round_trips():
    records = [codec.rec_temp_hum(21.6, 58.4), codec.rec_temp(0, -12.75), codec.rec_voltage(1, 12543.0), codec.rec_tilt(-12.34, 4.56), codec.rec_position(44.1234567, 8.7654321, 9), codec.rec_status(codec.STAT_CAPS, 0x1F), codec.rec_rssi(0, -67)]
    body = codec.encode_node_packet(5, 300, 9, codec.MSG_EVENT, codec.FLAG_BILGE_LOW, 3590, records)
    packet = codec.decode_node_packet(body)
    assert packet.seq == 300 and packet.boot == 9 and [r.fields() for r in packet.records] == [(216, 584), (0, -128), (1, 12543), (-1234, 456), (441234567, 87654321, 9), (codec.STAT_CAPS, 0x1F), (0, -67)]


def test_measurements_normalisation():
    records = [codec.rec_temp_hum(21.6, 58.4), codec.rec_temp(0, None), codec.rec_voltage(2, 12543.0), codec.rec_position(44.1, 8.7, 7)]
    packet = codec.decode_node_packet(codec.encode_node_packet(3, 1, 1, codec.MSG_PERIODIC, 0, 3600, records))
    got = [(m.metric, m.channel, round(m.value, 4)) for m in codec.measurements(packet)]
    assert got == [
        ("voltage", 0, 3.6),
        ("temp", None, 21.6),
        ("humidity", None, 58.4),
        ("voltage", 2, 12.543),
        ("lat", None, 44.1),
        ("lon", None, 8.7),
        ("sats", None, 7.0),
    ]
    gateway = codec.decode_node_packet(codec.encode_node_packet(0, 1, 1, codec.MSG_PERIODIC, 0, 3900, []))
    assert [(m.metric, m.channel, m.value) for m in codec.measurements(gateway)] == [("voltage", 3, 3.9)]


def test_unknown_record_is_skipped_transparently():
    unknown = struct.pack("<BB", 0x7F, 3) + b"\x01\x02\x03"
    body = struct.pack("<BBHBBBBH", 1, 4, 10, 2, codec.MSG_PERIODIC, 0, 2, 3600) + codec.rec_temp(0, 5.0) + unknown
    packet = codec.decode_node_packet(body + bytes([codec.crc8(body)]))
    assert [r.fields() for r in packet.records] == [(0, 50)]


def test_malformed_inputs_are_rejected():
    good = codec.encode_node_packet(1, 1, 1, codec.MSG_PERIODIC, 0, 3600, [codec.rec_temp(0, 5.0)])
    with pytest.raises(codec.ProtocolError):
        codec.decode_node_packet(good[:-1] + bytes([good[-1] ^ 0xFF]))
    with pytest.raises(codec.ProtocolError):
        codec.decode_node_packet(b"\x02" + good[1:])
    with pytest.raises(codec.ProtocolError):
        codec.decode_node_packet(good[:5])
    with pytest.raises(codec.ProtocolError):
        codec.decode_node_packet(good + b"\x00")  # length mismatch -> record count mismatch
    bad_count = bytearray(good)
    bad_count[7] = 3
    bad_count[-1] = codec.crc8(bytes(bad_count[:-1]))
    with pytest.raises(codec.ProtocolError):
        codec.decode_node_packet(bytes(bad_count))
    with pytest.raises(codec.ProtocolError):
        codec.decode_batch(b"\x01\x10\x01\x10\x00\x00\x00\x00")
    with pytest.raises(codec.ProtocolError):
        codec.decode_batch(struct.pack("<BBBBHHII", 1, codec.MSG_BATCH, 1, 15, 0, 0, 0, 0))
    short_entry = struct.pack("<BBBBHHII", 1, codec.MSG_BATCH, 1, 16, 0, 1, 0, 0) + b"\x01\x00"
    with pytest.raises(codec.ProtocolError):
        codec.decode_batch(short_entry)
