// Host build of the shared wire protocol. Prints golden vectors as hex plus
// the expected field values so the Python decoder can be checked against the
// exact bytes the firmware produces. Also self-checks the decoders.
//
//   c++ -std=c++11 -Wall -Wextra -O1 -I../../protocol host_protocol_test.cpp -o /tmp/hpt && /tmp/hpt
//
// Exit code is non-zero if any self-check fails.

#include "boatmon_protocol.h"

#include <cstdio>
#include <cstdlib>
#include <string>

using namespace bm;

static int failures = 0;

static void check(bool ok, const char* what) {
  if (!ok) {
    std::fprintf(stderr, "FAIL: %s\n", what);
    ++failures;
  }
}

static std::string hex(const uint8_t* p, size_t n) {
  static const char* d = "0123456789abcdef";
  std::string s;
  for (size_t i = 0; i < n; ++i) {
    s += d[p[i] >> 4];
    s += d[p[i] & 0x0F];
  }
  return s;
}

static void dumpPacket(const char* name, const PacketWriter& w, uint8_t len) {
  std::printf("%s %s nrec=%u\n", name, hex(w.buf, len).c_str(), w.recordCount());
}

static void dumpEntry(const char* name, const Entry& e) {
  uint8_t tmp[kEntryMaxLen];
  size_t n = encodeEntry(e, tmp);
  std::printf("%s %s\n", name, hex(tmp, n).c_str());
}

int main() {
  check(crc8((const uint8_t*)"123456789", 9) == 0xA1, "crc8 check value");

  // ---- vector 1: engine-room node, event with bilge pre-alarm ------------
  PacketWriter w1;
  w1.begin(7, 1234, 0x5A, kMsgEvent);
  w1.add(recTempHum(21.6f, 58.4f));
  w1.add(recTemp(kTempEngine, 18.25f));
  w1.add(recVoltage(kVbatServices, 12543.0f));
  w1.add(recStatus(kStatResetCause, 3));
  uint8_t l1 = w1.finish(kFlagBilgeLow | kFlagSensorErr, 3590);
  check(!w1.overflow, "vector 1 fits");
  dumpPacket("V1", w1, l1);

  // ---- vector 2: gateway's own telemetry (node id 0) ---------------------
  PacketWriter w2;
  w2.begin(kGatewayNodeId, 65535, 1, kMsgPeriodic);
  w2.add(recPosition(44.1234567f, 8.7654321f, 9));
  w2.add(recTilt(-12.34f, 4.56f));
  w2.add(recRssi(kLinkWifi, -67));
  w2.add(recStatus(kStatCharge, 2));
  w2.add(recVoltage(kVbatGateway, 3950.0f));
  uint8_t l2 = w2.finish(kFlagTilt, 3900);
  dumpPacket("V2", w2, l2);

  // ---- vector 3: bare heartbeat ------------------------------------------
  PacketWriter w3;
  w3.begin(1, 0, 0, kMsgBoot);
  uint8_t l3 = w3.finish(0, 3600);
  dumpPacket("V3", w3, l3);

  // ---- vector 4: negative values and invalid probe ------------------------
  PacketWriter w4;
  w4.begin(200, 5, 9, kMsgPeriodic);
  w4.add(recTempHum(-5.2f, 100.0f));
  w4.add(recTemp(kTempTank, -12.75f));
  w4.add(recTempInvalid(kTempCabin));
  uint8_t l4 = w4.finish(0, 3050);
  dumpPacket("V4", w4, l4);

  // ---- self-check: node packet round trip --------------------------------
  PacketView pv;
  check(parseNodePacket(w1.buf, l1, pv), "parse V1");
  check(pv.node_id == 7 && pv.seq == 1234 && pv.boot == 0x5A && pv.msg_type == kMsgEvent, "V1 header");
  check(pv.flags == (kFlagBilgeLow | kFlagSensorErr) && pv.v_batt_mv == 3590 && pv.n_records == 4, "V1 flags");
  Record rec;
  RecordCursor cur;
  cur.init(pv);
  check(cur.next(rec) && rec.type == kRecTempHum && get_i16(rec.data) == 216 && get_u16(rec.data + 2) == 584, "V1 rec1");
  check(cur.next(rec) && rec.type == kRecTemp && rec.data[0] == kTempEngine && get_i16(rec.data + 1) == 183, "V1 rec2");
  check(cur.next(rec) && rec.type == kRecVoltage && get_u16(rec.data + 1) == 12543, "V1 rec3");
  check(cur.next(rec) && rec.type == kRecStatus && rec.data[0] == kStatResetCause && rec.data[1] == 3, "V1 rec4");
  check(!cur.next(rec), "V1 cursor ends");

  check(parseNodePacket(w4.buf, l4, pv), "parse V4");
  cur.init(pv);
  cur.next(rec);
  check(get_i16(rec.data) == -52 && get_u16(rec.data + 2) == 1000, "V4 temphum");
  cur.next(rec);
  check(get_i16(rec.data + 1) == -128, "V4 tank temp rounding");
  cur.next(rec);
  check(get_i16(rec.data + 1) == kInvalidTemp, "V4 invalid probe");

  // ---- self-check: rejects malformed packets ------------------------------
  PacketWriter bad = w1;
  bad.buf[l1 - 1] ^= 0x01;  // flip CRC
  check(!parseNodePacket(bad.buf, l1, pv), "reject bad crc");
  bad = w1;
  bad.buf[0] = 2;
  bad.buf[l1 - 1] = crc8(bad.buf, l1 - 1);
  check(!parseNodePacket(bad.buf, l1, pv), "reject bad version");
  check(!parseNodePacket(w1.buf, l1 - 1, pv), "reject truncated");
  check(!parseNodePacket(w1.buf, kNodeHeaderLen, pv), "reject header only");
  bad = w1;
  bad.buf[7] = 3;  // record count mismatch
  bad.buf[l1 - 1] = crc8(bad.buf, l1 - 1);
  check(!parseNodePacket(bad.buf, l1, pv), "reject record count mismatch");
  bad = w1;
  bad.buf[kNodeHeaderLen + 1] = 200;  // record longer than blob
  bad.buf[l1 - 1] = crc8(bad.buf, l1 - 1);
  check(!parseNodePacket(bad.buf, l1, pv), "reject oversized record");

  // ---- self-check: overflow is refused, packet stays valid ---------------
  PacketWriter big;
  big.begin(3, 1, 1, kMsgPeriodic);
  for (int i = 0; i < 20; ++i) big.add(recTempHum(1.0f, 50.0f));
  uint8_t lb = big.finish(0, 3600);
  check(big.overflow && lb <= kNodeMaxPacketLen && parseNodePacket(big.buf, lb, pv), "overflow handled");
  check(pv.n_records == 8, "overflow record count (8 x 6-byte records fill 48 bytes)");

  // ---- vector B: batch with a node entry and the gateway entry ------------
  Entry e1, e2;
  parseNodePacket(w1.buf, l1, pv);
  entryFromPacket(pv, -87, 35, 1769913540u, e1);
  parseNodePacket(w2.buf, l2, pv);
  entryFromPacket(pv, 0, 0, 1769913590u, e2);
  dumpEntry("E1", e1);
  dumpEntry("E2", e2);

  BatchWriter b;
  b.begin(1769913600u, 123456u, kBatchTimeValid, 77);
  check(b.add(e1) && b.add(e2), "batch add");
  size_t bl = b.finish();
  std::printf("VB %s\n", hex(b.buf, bl).c_str());

  check(parseNodePacket(w2.buf, l2, pv), "parse V2");
  cur.init(pv);
  cur.next(rec);
  check(rec.type == kRecPosition && get_i32(rec.data) == 441234560 && get_i32(rec.data + 4) == 87654320 && rec.data[8] == 9,
        "V2 position (float32 precision)");

  // ---- self-check: entry and batch round trip -----------------------------
  Entry d;
  size_t used = 0;
  check(decodeEntry(b.buf + kBatchHeaderLen, bl - kBatchHeaderLen, d, &used) && used == kEntryHeaderLen + e1.records_len,
        "decode E1 size");
  check(d.node_id == 7 && d.seq == 1234 && d.boot == 0x5A && d.msg_type == kMsgEvent &&
            d.flags == e1.flags && d.v_batt_mv == 3590 && d.rssi == -87 && d.snr_x4 == 35 && d.rx_time == 1769913540u &&
            d.records_len == e1.records_len && memcmp(d.records, e1.records, e1.records_len) == 0,
        "decode E1 fields");
  check(get_u16(b.buf + 6) == 2 && get_u32(b.buf + 8) == 1769913600u && get_u32(b.buf + 12) == 123456u &&
            get_u16(b.buf + 4) == 77 && b.buf[2] == kBatchTimeValid && b.buf[3] == kBatchHeaderLen,
        "batch header");
  check(!decodeEntry(b.buf + kBatchHeaderLen, 5, d, &used), "reject short entry");

  // ---- self-check: flash backlog record round trip -------------------------
  uint8_t bl_rec[kEntryMaxLen + kBacklogTagLen];
  size_t rn = encodeBacklogRecord(e2, bl_rec);
  std::printf("BR %s\n", hex(bl_rec, rn).c_str());
  check(decodeBacklogRecord(bl_rec, rn, d, &used) && used == rn && d.node_id == 0 && d.seq == 65535 && d.records_len == e2.records_len,
        "backlog round trip");
  bl_rec[1] ^= 0x40;
  check(!decodeBacklogRecord(bl_rec, rn, d, &used), "backlog rejects corruption");

  if (failures == 0) std::fprintf(stderr, "host protocol self-checks passed\n");
  return failures == 0 ? 0 : 1;
}
