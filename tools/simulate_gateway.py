#!/usr/bin/env python
"""Gateway simulator: feeds a sealink server with realistic data over HTTPS.

Emulates one boat (three LoRa nodes plus the gateway's own GPS/IMU/battery
telemetry) using the same wire format as the firmware, so the whole chain —
ingest, de-duplication, alerts, dashboard — can be exercised without hardware.

Examples
  # create a demo user/boat/gateway in a local database and print the token
  python tools/simulate_gateway.py --setup

  # stream one batch every 5 minutes (as the real gateway does)
  python tools/simulate_gateway.py --token TOKEN

  # demo speed: a batch every 3 seconds, with a bilge flood after 10 batches
  python tools/simulate_gateway.py --token TOKEN --interval 3 --scenario flood --at 10

  # replay six hours of backlog in one go (entries stamped in the past)
  python tools/simulate_gateway.py --token TOKEN --backlog-hours 6
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))

from app import codec  # noqa: E402  (path set above)

NODES = {
    1: {"name": "Cabina", "sht31": True, "caps": 0x01},
    2: {"name": "Sentina + vano motore", "sht31": True, "bilge": True, "probe": 0, "caps": 0x01 | 0x02 | 0x04 | 0x08},
    3: {"name": "Batterie", "ina219": True, "caps": 0x20},
}
HOME = (44.40560, 8.90580)  # Genova


@dataclass
class Boat:
    seed: int
    rng: random.Random = field(init=False)
    seq: dict[int, int] = field(default_factory=dict)
    first_seq: dict[int, int] = field(default_factory=dict)
    boot: dict[int, int] = field(default_factory=dict)
    gw_seq: int = 0
    gw_boot: int = 0
    batch_seq: int = 0
    temp: dict[int, float] = field(default_factory=lambda: {1: 21.0, 2: 24.0, 0: 11.0})
    hum: dict[int, float] = field(default_factory=lambda: {1: 55.0, 2: 62.0})
    services: float = 12.62
    engine: float = 12.71
    cell: float = 3.58
    gw_batt: float = 3.95
    roll: float = 0.8
    pitch: float = -0.4
    lat: float = HOME[0]
    lon: float = HOME[1]
    bilge_low: bool = False
    bilge_high: bool = False
    tilt: bool = False
    sats: int = 9

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)
        for node in (*NODES, 0):
            self.seq[node] = self.rng.randrange(0, 60000)
            self.first_seq[node] = self.seq[node]
            self.boot[node] = self.rng.randrange(1, 255)
        self.gw_boot = self.boot[0]

    def step(self, scenario: str, phase: float) -> None:
        """Advance the physics a little; `phase` is 0..1 through the scenario."""
        r = self.rng
        for node in (1, 2):
            self.temp[node] += r.uniform(-0.15, 0.15)
            self.hum[node] = min(99.0, max(20.0, self.hum[node] + r.uniform(-0.6, 0.6)))
        self.temp[0] += r.uniform(-0.08, 0.08)
        self.services += r.uniform(-0.01, 0.01)
        self.engine += r.uniform(-0.01, 0.01)
        self.roll += r.uniform(-0.3, 0.3) - 0.05 * (self.roll - 0.8)
        self.pitch += r.uniform(-0.2, 0.2) - 0.05 * (self.pitch + 0.4)
        self.lat += r.uniform(-0.00001, 0.00001)
        self.lon += r.uniform(-0.00001, 0.00001)
        self.sats = max(4, min(12, self.sats + r.choice((-1, 0, 0, 1))))
        self.bilge_low = self.bilge_high = self.tilt = False
        if scenario == "flood" and phase >= 1.0:
            self.bilge_low = True
            self.bilge_high = phase >= 1.5
            self.services -= 0.004
        elif scenario == "drift" and phase >= 1.0:
            self.lat += 0.0016 * min(2.0, phase - 0.9)
        elif scenario == "tilt" and phase >= 1.0:
            self.roll += 7.5 * min(1.0, phase - 0.9)
            self.tilt = True
        elif scenario == "cold" and phase >= 1.0:
            self.temp[0] -= 1.2 * min(1.0, phase - 0.9)
        elif scenario == "discharge" and phase >= 1.0:
            self.services -= 0.25 * min(1.0, phase - 0.9)
            self.cell -= 0.6 * min(1.0, phase - 0.9)

    def node_entry(self, node_id: int, now: int, msg_type: int = codec.MSG_PERIODIC) -> codec.Entry:
        records: list[bytes] = []
        flags = 0
        if NODES[node_id].get("sht31"):
            records.append(codec.rec_temp_hum(self.temp[node_id], self.hum[node_id]))
        if NODES[node_id].get("probe") is not None:
            records.append(codec.rec_temp(NODES[node_id]["probe"], self.temp[0]))
        if NODES[node_id].get("ina219"):
            records.append(codec.rec_voltage(1, self.services * 1000))
            records.append(codec.rec_voltage(2, self.engine * 1000))
        if node_id == 2:
            flags |= (codec.FLAG_BILGE_LOW if self.bilge_low else 0) | (codec.FLAG_BILGE_HIGH if self.bilge_high else 0)
            msg_type = codec.MSG_EVENT if self.bilge_low or self.bilge_high else msg_type
        self.seq[node_id] = (self.seq[node_id] + 1) & 0xFFFF
        first = self.seq[node_id] == ((self.first_seq[node_id] + 1) & 0xFFFF)
        if first:
            records.append(codec.rec_status(codec.STAT_CAPS, NODES[node_id]["caps"]))  # like the firmware's boot packet
            msg_type = codec.MSG_EVENT if flags else codec.MSG_BOOT
        elif self.seq[node_id] % 64 == 0:
            records.append(codec.rec_status(codec.STAT_CAPS, NODES[node_id]["caps"]))
        vbat = int(self.cell * 1000) if node_id != 3 else int(3.52 * 1000)
        return codec.Entry(node_id, self.seq[node_id], self.boot[node_id], msg_type, flags, vbat, [codec.Record(r[0], r[2:]) for r in records], rssi=-88 + node_id * 4, snr_x4=28, rx_time=now)

    def gateway_entry(self, now: int, msg_type: int = codec.MSG_PERIODIC) -> codec.Entry:
        records = [
            codec.rec_position(self.lat, self.lon, self.sats),
            codec.rec_tilt(self.roll, self.pitch),
            codec.rec_status(codec.STAT_CHARGE, 2),
            codec.rec_rssi(codec.LINK_WIFI, -61),
        ]
        flags = codec.FLAG_TILT if self.tilt else 0
        self.gw_seq = (self.gw_seq + 1) & 0xFFFF  # ushort in the entry header: wrap like the other seqs
        return codec.Entry(0, self.gw_seq, self.gw_boot, codec.MSG_EVENT if self.tilt else msg_type, flags, int(self.gw_batt * 1000), [codec.Record(r[0], r[2:]) for r in records], rssi=0, snr_x4=0, rx_time=now)

    def batch(self, now: int, backlog: bool = False) -> bytes:
        entries = [self.node_entry(n, now) for n in NODES] + [self.gateway_entry(now)]
        self.batch_seq = (self.batch_seq + 1) & 0xFFFF
        return codec.encode_batch(self.batch_seq, now, 123456, codec.BATCH_TIME_VALID | (codec.BATCH_BACKLOG if backlog else 0), entries)


def send(url: str, token: str, body: bytes, insecure: bool = False) -> dict:
    request = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream", "X-Gateway-Firmware": "sim-1.0"})
    context = None
    if insecure:
        import ssl

        context = ssl._create_unverified_context()
    with urllib.request.urlopen(request, timeout=20, context=context) as response:
        return json.loads(response.read().decode())


def setup(data_dir: str | None) -> int:
    """Creates a demo tenant in the local database and prints the token."""
    from app import db, security, services
    from app.settings import Settings

    if data_dir:
        os.environ["SEALINK_DATA_DIR"] = data_dir
    settings = Settings.from_env()
    settings.require_data_dir()
    conn = db.connect(settings.db_path)
    db.migrate(conn)
    email = "demo@example.com"
    user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        user_id = services.create_user(conn, email, "Demo", "demo-password", is_admin=True)
    else:
        user_id = user["id"]
    boat = conn.execute("SELECT id FROM boats WHERE name = ?", ("Veliero Demetra",)).fetchone()
    boat_id = boat["id"] if boat else services.create_boat(conn, "Veliero Demetra", user_id)
    for node_id, spec in NODES.items():
        services.rename_node(conn, boat_id, node_id, spec["name"])
    gateway_id, token = services.provision_gateway(conn, boat_id, "T-Beam simulato")
    # Demo IP cams: synthetic snapshots in the data dir (file:// URLs) so the
    # dashboard camera tiles show real polling without physical hardware.
    import shutil
    from pathlib import Path

    demo_src = Path(__file__).resolve().parent.parent / "server" / "app" / "static" / "demo"
    cams_dir = settings.data_dir / "cams"
    entries = []
    for cam_id, cam_name in (("cabina", "Cabina"), ("poppa", "Poppa / esterna")):
        src = demo_src / f"cam-{cam_id}.jpg"
        if src.exists():
            cams_dir.mkdir(parents=True, exist_ok=True)
            dst = cams_dir / f"cam-{cam_id}.jpg"
            shutil.copyfile(src, dst)
            entries.append(
                {
                    "id": cam_id,
                    "name": cam_name,
                    "boat_id": boat_id,
                    "snapshot": dst.as_uri(),
                    "stream": f"sealink-{cam_id}",
                }
            )
    if entries:
        (settings.data_dir / "cams.json").write_text(json.dumps(entries, indent=2) + "\n")
    conn.close()
    print(f"Demo pronto. Login: {email} / demo-password   barca id {boat_id}")
    print(f"URL ingest: {settings.origin}/api/v1/ingest")
    print(f"Token gateway ({gateway_id}): {token}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default=os.environ.get("SEALINK_INGEST_URL", "http://localhost:8000/api/v1/ingest"))
    parser.add_argument("--token", help="gateway token (see --setup)")
    parser.add_argument("--setup", action="store_true", help="create the demo user/boat/gateway and exit")
    parser.add_argument("--data-dir", help="database directory for --setup")
    parser.add_argument("--interval", type=float, default=300, help="seconds between batches (gateway default: 300)")
    parser.add_argument("--count", type=int, default=0, help="batches to send (0 = forever)")
    parser.add_argument("--scenario", choices=["none", "flood", "drift", "tilt", "cold", "discharge"], default="none")
    parser.add_argument("--at", type=float, default=10, help="batch number at which the scenario starts")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--backlog-hours", type=float, default=0, help="replay this many hours of past data in one run")
    parser.add_argument("--insecure", action="store_true", help="skip TLS verification (local test servers only)")
    args = parser.parse_args(argv)

    if args.setup:
        return setup(args.data_dir)
    if not args.token:
        parser.error("--token is required (or use --setup)")

    boat = Boat(args.seed)
    sent = 0
    failures = 0
    if args.backlog_hours:
        now = int(time.time())
        stamps = list(range(now - int(args.backlog_hours * 3600), now, int(args.interval)))
        for i in range(0, len(stamps), codec.MAX_BATCH_ENTRIES):
            chunk = stamps[i : i + codec.MAX_BATCH_ENTRIES]
            entries = []
            for ts in chunk:
                boat.step(args.scenario, i / max(1, len(stamps)))
                entries += [boat.node_entry(n, ts) for n in NODES] + [boat.gateway_entry(ts)]
            for j in range(0, len(entries), codec.MAX_BATCH_ENTRIES):
                body = codec.encode_batch(boat.batch_seq, now, 123456, codec.BATCH_TIME_VALID | codec.BATCH_BACKLOG, entries[j : j + codec.MAX_BATCH_ENTRIES])
                boat.batch_seq += 1
                result = send(args.url, args.token, body, args.insecure)
                sent += 1
                print(f"backlog {sent}: accepted {result['accepted']} duplicates {result['duplicates']}")
        return 0

    while not args.count or sent < args.count:
        now = int(time.time())
        boat.step(args.scenario, (sent + 1) / max(1.0, args.at))
        try:
            result = send(args.url, args.token, boat.batch(now), args.insecure)
        except urllib.error.HTTPError as exc:
            failures += 1
            print(f"HTTP {exc.code}: {exc.read().decode(errors='replace')[:200]}", file=sys.stderr)
            if exc.code in (401, 403, 404, 413):
                return 2
        except OSError as exc:
            failures += 1
            print(f"network error: {exc}", file=sys.stderr)
        else:
            flags = ("H" if boat.bilge_high else "L" if boat.bilge_low else ".") + ("T" if boat.tilt else ".")
            print(f"batch {boat.batch_seq}: accepted {result['accepted']} duplicates {result['duplicates']}  "
                  f"sentina {boat.temp[0]:.1f}°C  servizi {boat.services:.2f}V  rollio {boat.roll:.1f}°  {flags}")
        sent += 1
        if failures >= 5:
            print("troppi errori consecutivi, esco", file=sys.stderr)
            return 1
        failures = 0
        time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
