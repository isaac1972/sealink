// boatmon_protocol.h — binary wire format shared by the LoRa sensor nodes, the
// onboard gateway and, through the Python reference decoder, the server.
//
// Pure C++11 with no Arduino/RTOS dependencies so it can be compiled and
// unit-tested on a desktop. All integers are little-endian.
//
// Layout v1
//   node packet  : 10-byte header | TLV records | crc8
//   uplink batch : 16-byte header | entries (16-byte header | TLV records)
//
// See docs/PROTOCOLLO.md for the field-by-field description.
#pragma once

#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace bm {

enum ProtoConstants : uint8_t {
  kProtoVersion = 0x01,

  // Node -> gateway message types.
  kMsgPeriodic = 0x01,  // scheduled heartbeat
  kMsgEvent    = 0x02,  // unscheduled: a watched input changed
  kMsgBoot     = 0x03,  // first packet after a reset

  // Gateway -> server.
  kMsgBatch    = 0x10,

  // Packet flags.
  kFlagBilgeLow  = 0x01,
  kFlagBilgeHigh = 0x02,
  kFlagTilt      = 0x04,
  kFlagLowBatt   = 0x08,
  kFlagSensorErr = 0x10,

  // Batch flags.
  kBatchTimeValid = 0x01,
  kBatchBacklog   = 0x02,

  // Record (TLV) types.
  kRecTempHum   = 0x01,  // len 4 : i16 temp_c*10, u16 hum_pct*10
  kRecTemp      = 0x02,  // len 3 : u8 channel, i16 temp_c*10
  kRecVoltage   = 0x03,  // len 3 : u8 channel, u16 millivolts
  kRecTilt      = 0x04,  // len 4 : i16 roll_cdeg, i16 pitch_cdeg
  kRecPosition  = 0x05,  // len 9 : i32 lat*1e7, i32 lon*1e7, u8 satellites
  kRecStatus    = 0x06,  // len 2 : u8 code, u8 value
  kRecRssi      = 0x07,  // len 3 : u8 channel, i16 dBm

  // kRecStatus codes.
  kStatResetCause = 0x01,
  kStatSensorErr  = 0x02,
  kStatUptimeDays = 0x03,
  kStatCharge     = 0x04,  // 0 = on battery, 1 = charging, 2 = charger present / full
  kStatCaps       = 0x06,  // node capability bitmask, see kCap* below

  // kStatCaps bits: which sensors the node was built with (firmware/node/config.h).
  kCapSht31    = 0x01,
  kCapDs18b20  = 0x02,
  kCapBilgeLow = 0x04,
  kCapBilgeHigh = 0x08,
  kCapAdc      = 0x10,
  kCapIna219   = 0x20,

  // RSSI channels.
  kLinkWifi = 0x00,
  kLinkCell = 0x01,

  // Battery voltage channels.
  kVbatNode     = 0x00,  // node's own cell (also in the header)
  kVbatServices = 0x01,
  kVbatEngine   = 0x02,
  kVbatGateway  = 0x03,  // gateway buffer cell

  // Temperature probe channels.
  kTempTank     = 0x00,
  kTempCabin    = 0x01,
  kTempEngine   = 0x02,
  kTempOutdoor  = 0x03,

  // Node id 0 denotes the gateway's own telemetry inside a batch.
  kGatewayNodeId = 0x00,

  kNodeHeaderLen       = 10,
  kNodeMaxRecordsBytes = 48,
  kNodeMaxPacketLen    = kNodeHeaderLen + kNodeMaxRecordsBytes + 1,  // 59

  kBatchHeaderLen      = 16,
  kEntryHeaderLen      = 16,
  kEntryMaxRecordsBytes = 48,
  kEntryMaxLen         = kEntryHeaderLen + kEntryMaxRecordsBytes,  // 64
  kMaxBatchEntries     = 48,
};

// Sizes that exceed a byte live in their own 16-bit enum.
enum ProtoSizeConstants : uint16_t {
  kBatchMaxLen = kBatchHeaderLen + kMaxBatchEntries * kEntryMaxLen,  // 3088
};

// 0x8000 in a temperature field means "sensor fitted but no valid reading".
const int16_t kInvalidTemp = INT16_MIN;

// ------------------------------------------------------------------- helpers

inline void put_u16(uint8_t* p, uint16_t v) {
  p[0] = (uint8_t)(v & 0xFF);
  p[1] = (uint8_t)(v >> 8);
}

inline void put_u32(uint8_t* p, uint32_t v) {
  p[0] = (uint8_t)(v & 0xFF);
  p[1] = (uint8_t)((v >> 8) & 0xFF);
  p[2] = (uint8_t)((v >> 16) & 0xFF);
  p[3] = (uint8_t)((v >> 24) & 0xFF);
}

inline void put_i16(uint8_t* p, int16_t v) { put_u16(p, (uint16_t)v); }
inline void put_i32(uint8_t* p, int32_t v) { put_u32(p, (uint32_t)v); }

inline uint16_t get_u16(const uint8_t* p) { return (uint16_t)(p[0] | (p[1] << 8)); }

inline uint32_t get_u32(const uint8_t* p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

inline int16_t get_i16(const uint8_t* p) { return (int16_t)get_u16(p); }
inline int32_t get_i32(const uint8_t* p) { return (int32_t)get_u32(p); }

// CRC-8/MAXIM (Dallas/OneWire): poly 0x31 reflected, init 0x00, no xor-out.
// Check value for "123456789" is 0xA1.
inline uint8_t crc8(const uint8_t* data, size_t len) {
  uint8_t crc = 0x00;
  for (size_t i = 0; i < len; ++i) {
    crc ^= data[i];
    for (uint8_t b = 0; b < 8; ++b) {
      crc = (crc & 0x01) ? (uint8_t)((crc >> 1) ^ 0x8C) : (uint8_t)(crc >> 1);
    }
  }
  return crc;
}

// Rounds a float measurement to the fixed-point scale used on the wire,
// clamping instead of overflowing (a sensor glitch must not corrupt a packet).
inline int16_t clamp_i16(float v) {
  if (v > 32000.0f) return 32000;
  if (v < -32000.0f) return -32000;
  return (int16_t)(v >= 0 ? (v + 0.5f) : (v - 0.5f));
}

inline uint16_t clamp_u16(float v) {
  if (v <= 0.0f) return 0;
  if (v > 65535.0f) return 65535;
  return (uint16_t)(v + 0.5f);
}

// ------------------------------------------------------------ record payload

struct RecordPayload {
  uint8_t type;
  uint8_t len;
  uint8_t data[9];
};

inline RecordPayload recTempHum(float temp_c, float hum_pct) {
  RecordPayload r = {kRecTempHum, 4, {0}};
  put_i16(r.data, clamp_i16(temp_c * 10.0f));
  put_u16(r.data + 2, clamp_u16(hum_pct * 10.0f));
  return r;
}

inline RecordPayload recTemp(uint8_t channel, float temp_c) {
  RecordPayload r = {kRecTemp, 3, {0}};
  r.data[0] = channel;
  put_i16(r.data + 1, clamp_i16(temp_c * 10.0f));
  return r;
}

inline RecordPayload recTempInvalid(uint8_t channel) {
  RecordPayload r = {kRecTemp, 3, {0}};
  r.data[0] = channel;
  put_i16(r.data + 1, kInvalidTemp);
  return r;
}

inline RecordPayload recVoltage(uint8_t channel, float millivolts) {
  RecordPayload r = {kRecVoltage, 3, {0}};
  r.data[0] = channel;
  put_u16(r.data + 1, clamp_u16(millivolts));
  return r;
}

inline RecordPayload recTilt(float roll_deg, float pitch_deg) {
  RecordPayload r = {kRecTilt, 4, {0}};
  put_i16(r.data, clamp_i16(roll_deg * 100.0f));
  put_i16(r.data + 2, clamp_i16(pitch_deg * 100.0f));
  return r;
}

inline RecordPayload recPosition(float lat, float lon, uint8_t satellites) {
  RecordPayload r = {kRecPosition, 9, {0}};
  put_i32(r.data, (int32_t)(lat * 10000000.0f));
  put_i32(r.data + 4, (int32_t)(lon * 10000000.0f));
  r.data[8] = satellites;
  return r;
}

inline RecordPayload recStatus(uint8_t code, uint8_t value) {
  RecordPayload r = {kRecStatus, 2, {0}};
  r.data[0] = code;
  r.data[1] = value;
  return r;
}

inline RecordPayload recRssi(uint8_t channel, int16_t dbm) {
  RecordPayload r = {kRecRssi, 3, {0}};
  r.data[0] = channel;
  put_i16(r.data + 1, dbm);
  return r;
}

// ------------------------------------------------------------ node -> gateway

// Builds one node packet. Usage:
//   PacketWriter w; w.begin(id, seq, boot, msg); w.addTempHum(...);
//   uint8_t len = w.finish(flags, vbat_mv);
struct PacketWriter {
  uint8_t buf[kNodeMaxPacketLen];
  uint8_t len;       // bytes written so far
  uint8_t overflow;  // set if a record did not fit (packet stays valid)

  void begin(uint8_t node_id, uint16_t seq, uint8_t boot, uint8_t msg_type) {
    memset(buf, 0, sizeof(buf));
    buf[0] = kProtoVersion;
    buf[1] = node_id;
    put_u16(buf + 2, seq);
    buf[4] = boot;
    buf[5] = msg_type;
    len = kNodeHeaderLen;
    overflow = 0;
  }

  bool add(const RecordPayload& r) {
    if ((uint16_t)len + 2 + r.len > kNodeHeaderLen + kNodeMaxRecordsBytes) {
      overflow = 1;
      return false;
    }
    buf[len++] = r.type;
    buf[len++] = r.len;
    memcpy(buf + len, r.data, r.len);
    len = (uint8_t)(len + r.len);
    return true;
  }

  uint8_t recordCount() const {
    uint8_t n = 0;
    for (uint8_t i = kNodeHeaderLen; i + 1 < len;) {
      i = (uint8_t)(i + 2 + buf[i + 1]);
      ++n;
    }
    return n;
  }

  // Fills flags, record count, battery and the trailing CRC. Returns the
  // total packet length.
  uint8_t finish(uint8_t flags, uint16_t v_batt_mv) {
    buf[6] = flags;
    buf[7] = recordCount();
    put_u16(buf + 8, v_batt_mv);
    buf[len] = crc8(buf, len);
    return (uint8_t)(len + 1);
  }
};

struct Record {
  uint8_t type;
  uint8_t len;
  const uint8_t* data;
};

struct PacketView {
  uint8_t node_id;
  uint16_t seq;
  uint8_t boot;
  uint8_t msg_type;
  uint8_t flags;
  uint8_t n_records;
  uint16_t v_batt_mv;
  const uint8_t* records;  // TLV blob, validated by parseNodePacket()
  uint8_t records_len;
};

// Walks the TLV blob of a packet that passed parseNodePacket().
struct RecordCursor {
  const uint8_t* p;
  uint8_t remaining;

  void init(const PacketView& pv) {
    p = pv.records;
    remaining = pv.records_len;
  }

  bool next(Record& out) {
    if (remaining == 0) return false;
    out.type = p[0];
    out.len = p[1];
    out.data = p + 2;
    p += 2 + out.len;
    remaining = (uint8_t)(remaining - 2 - out.len);
    return true;
  }
};

// Validates version, record bounds and CRC. Returns false on any error.
inline bool parseNodePacket(const uint8_t* buf, size_t len, PacketView& out) {
  if (len < kNodeHeaderLen + 1 || len > kNodeMaxPacketLen) return false;
  if (buf[0] != kProtoVersion) return false;
  size_t body = len - 1;  // everything but the CRC
  if (crc8(buf, body) != buf[body]) return false;
  out.node_id = buf[1];
  out.seq = get_u16(buf + 2);
  out.boot = buf[4];
  out.msg_type = buf[5];
  out.flags = buf[6];
  out.n_records = buf[7];
  out.v_batt_mv = get_u16(buf + 8);
  out.records = buf + kNodeHeaderLen;
  out.records_len = (uint8_t)(body - kNodeHeaderLen);
  // Walk the TLV blob: every record must be fully contained.
  uint8_t pos = 0, count = 0;
  while (pos < out.records_len) {
    if (pos + 2 > out.records_len) return false;
    uint8_t rlen = out.records[pos + 1];
    if ((uint16_t)pos + 2 + rlen > out.records_len) return false;
    pos = (uint8_t)(pos + 2 + rlen);
    ++count;
  }
  return count == out.n_records;
}

// ----------------------------------------------------------- gateway -> server

// One received node packet with link metadata, or the gateway's own telemetry
// (node_id == kGatewayNodeId). Fixed size so it can be stored in RAM rings and
// in the flash backlog without any allocator.
struct Entry {
  uint8_t node_id;
  uint16_t seq;
  uint8_t boot;
  uint8_t msg_type;
  uint8_t flags;
  uint16_t v_batt_mv;
  int16_t rssi;       // dBm at the gateway, 0 for the gateway's own entry
  int8_t snr_x4;      // SNR in quarter dB
  uint32_t rx_time;   // epoch seconds if the clock is valid, else uptime seconds
  uint8_t records_len;
  uint8_t records[kEntryMaxRecordsBytes];
};

inline void entryClear(Entry& e) { memset(&e, 0, sizeof(Entry)); }

// Copies a parsed node packet into an entry, dropping records that do not fit.
inline void entryFromPacket(const PacketView& p, int16_t rssi, int8_t snr_x4, uint32_t rx_time, Entry& e) {
  entryClear(e);
  e.node_id = p.node_id;
  e.seq = p.seq;
  e.boot = p.boot;
  e.msg_type = p.msg_type;
  e.flags = p.flags;
  e.v_batt_mv = p.v_batt_mv;
  e.rssi = rssi;
  e.snr_x4 = snr_x4;
  e.rx_time = rx_time;
  e.records_len = p.records_len;
  memcpy(e.records, p.records, p.records_len);
}

inline size_t encodeEntry(const Entry& e, uint8_t* out) {
  out[0] = e.node_id;
  put_u16(out + 1, e.seq);
  out[3] = e.boot;
  out[4] = e.msg_type;
  out[5] = e.flags;
  out[6] = e.records_len;
  put_u16(out + 7, e.v_batt_mv);
  put_i16(out + 9, e.rssi);
  out[11] = (uint8_t)e.snr_x4;
  put_u32(out + 12, e.rx_time);
  memcpy(out + kEntryHeaderLen, e.records, e.records_len);
  return (size_t)kEntryHeaderLen + e.records_len;
}

inline bool decodeEntry(const uint8_t* buf, size_t avail, Entry& e, size_t* consumed) {
  if (avail < kEntryHeaderLen) return false;
  uint8_t rlen = buf[6];
  if (rlen > kEntryMaxRecordsBytes || avail < (size_t)kEntryHeaderLen + rlen) return false;
  entryClear(e);
  e.node_id = buf[0];
  e.seq = get_u16(buf + 1);
  e.boot = buf[3];
  e.msg_type = buf[4];
  e.flags = buf[5];
  e.records_len = rlen;
  e.v_batt_mv = get_u16(buf + 7);
  e.rssi = get_i16(buf + 9);
  e.snr_x4 = (int8_t)buf[11];
  e.rx_time = get_u32(buf + 12);
  memcpy(e.records, buf + kEntryHeaderLen, rlen);
  *consumed = (size_t)kEntryHeaderLen + rlen;
  return true;
}

struct BatchWriter {
  uint8_t buf[kBatchMaxLen];
  size_t len;
  uint16_t n_entries;
  uint8_t overflow;

  void begin(uint32_t time_s, uint32_t uptime_s, uint8_t flags, uint16_t batch_seq) {
    memset(buf, 0, kBatchHeaderLen);
    buf[0] = kProtoVersion;
    buf[1] = kMsgBatch;
    buf[2] = flags;
    buf[3] = kBatchHeaderLen;
    put_u16(buf + 4, batch_seq);
    put_u32(buf + 8, time_s);
    put_u32(buf + 12, uptime_s);
    len = kBatchHeaderLen;
    n_entries = 0;
    overflow = 0;
  }

  bool add(const Entry& e) {
    size_t need = (size_t)kEntryHeaderLen + e.records_len;
    if (n_entries >= kMaxBatchEntries || len + need > sizeof(buf)) {
      overflow = 1;
      return false;
    }
    len += encodeEntry(e, buf + len);
    ++n_entries;
    return true;
  }

  // Writes the entry count; returns the batch length.
  size_t finish() {
    put_u16(buf + 6, n_entries);
    return len;
  }
};

// ------------------------------------------------------------- flash backlog
// Backlog file format (gateway LittleFS): a sequence of
//   [entry_len u8][entry bytes][crc8]   where crc8 covers the entry bytes.
const uint8_t kBacklogTagLen = 2;  // 1 length byte + 1 CRC byte per entry

inline size_t encodeBacklogRecord(const Entry& e, uint8_t* out) {
  size_t n = encodeEntry(e, out + 1);
  out[0] = (uint8_t)n;
  out[1 + n] = crc8(out + 1, n);
  return n + kBacklogTagLen;
}

inline bool decodeBacklogRecord(const uint8_t* buf, size_t avail, Entry& e, size_t* consumed) {
  if (avail < 1) return false;
  uint8_t n = buf[0];
  if (n < kEntryHeaderLen || n > kEntryMaxLen || avail < (size_t)1 + n + 1) return false;
  if (crc8(buf + 1, n) != buf[1 + n]) return false;
  if (!decodeEntry(buf + 1, n, e, consumed)) return false;
  *consumed = (size_t)1 + n + 1;
  return true;
}

}  // namespace bm
