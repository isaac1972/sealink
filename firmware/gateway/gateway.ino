// sealink onboard gateway — LilyGO T-Beam V1.2 (ESP32 + SX1262 + GPS, PMU AXP2101 or IP5306)
//
// Receives the nodes' LoRa packets, adds link metadata and its own telemetry
// (GPS, tilt, buffer battery), and uploads compact binary batches to the VPS
// over HTTPS. Anything that cannot be uploaded right away is kept in RAM and,
// when the link is down, appended to a LittleFS backlog file that survives
// reboots and is drained once the server answers.
//
// Board: "T-Beam". Build with firmware/tools/build.sh gateway.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <Update.h>
#include <mbedtls/sha256.h>
#include <LittleFS.h>
#include <esp_timer.h>
#include <esp_task_wdt.h>
#include <RadioLib.h>
#include <TinyGPSPlus.h>
#include <Wire.h>

#include "config.h"
#include "tls_ca.h"
#if HAS_IMU
#include <Adafruit_LIS3DH.h>
#include <Adafruit_Sensor.h>
#endif

using namespace bm;

#if DEBUG_SERIAL
#define LOG(...) Serial.printf(__VA_ARGS__)
#else
#define LOG(...) \
  do {           \
  } while (0)
#endif

// ------------------------------------------------------------------ hardware
SX1262 radio = new Module(PIN_LORA_CS, PIN_LORA_DIO1, PIN_LORA_RST, PIN_LORA_BUSY);
TinyGPSPlus gps;
HardwareSerial gpsSerial(1);
#if HAS_IMU
Adafruit_LIS3DH imu = Adafruit_LIS3DH();
#endif
static WiFiClientSecure tlsClient;  // persistent so HTTP keep-alive can reuse the TLS session

static volatile bool packetReceived = false;
static void IRAM_ATTR onRadioReceive() { packetReceived = true; }

// --------------------------------------------------------------------- time
// 64-bit uptime in seconds; millis() would wrap after 49.7 days.
static uint32_t uptimeSeconds() { return (uint32_t)(esp_timer_get_time() / 1000000); }
static uint32_t nowMs() { return (uint32_t)(esp_timer_get_time() / 1000); }
static bool clockValid() { return time(nullptr) >= (time_t)MIN_VALID_EPOCH; }

// Epoch when the clock is set, otherwise seconds since boot. The server tells
// the two apart by magnitude (an epoch is far above 1e9).
static uint32_t rxTimeNow() {
  time_t t = time(nullptr);
  return (t >= (time_t)MIN_VALID_EPOCH) ? (uint32_t)t : uptimeSeconds();
}
static const uint32_t kEpochFloor = 1000000000UL;

// ---------------------------------------------------------------- RAM queue
struct RamQueue {
  Entry items[RAM_QUEUE_ENTRIES];
  uint16_t head;
  uint16_t count;

  RamQueue() : head(0), count(0) {}
  bool push(const Entry& e) {
    if (count >= RAM_QUEUE_ENTRIES) return false;
    items[(head + count) % RAM_QUEUE_ENTRIES] = e;
    ++count;
    return true;
  }
  Entry& at(uint16_t i) { return items[(head + i) % RAM_QUEUE_ENTRIES]; }
  void pop(uint16_t n) {
    if (n > count) n = count;
    head = (uint16_t)((head + n) % RAM_QUEUE_ENTRIES);
    count = (uint16_t)(count - n);
  }
};
static RamQueue ramQueue;

static struct {
  uint32_t rxPackets, rxInvalid, ramDropped, flashDropped, batchesSent, batchesFailed;
} stats;

// ------------------------------------------------------------------- status
static uint16_t batchSeq = 0;
static uint16_t gwSeq = 0;
static uint8_t gwBootId = 0;
static bool radioOk = false;
static bool imuOk = false;
static bool pmuOk = false;
static uint8_t pmuKind = kPmuNone;
static bool ntpStarted = false;
static bool wasOnline = false;
static bool uplinkUrgent = false;
static uint32_t nextUplinkMs = 0;
static uint32_t lastWifiAttemptMs = 0;

static float curRoll = 0.0f, curPitch = 0.0f;
static bool tiltActive = false;
static bool tiltCandidate = false;
static uint32_t tiltSinceMs = 0;
static uint32_t lastImuMs = 0;
static uint32_t nextTelemetryMs = 15000;  // first own entry 15 s after boot
static float baseRoll = 0.0f, basePitch = 0.0f;
static bool baselineSet = false;
static uint8_t baselineCount = 0;

static void onClockBecameValid();
static bool online();

// --------------------------------------------------------------------- PMU
// The V1.2 was built with two power-management chips: early boards carry an
// IP5306 at 0x75, boards shipped since about 2022 an X-Powers AXP2101 at 0x34
// (what every current seller lists as V1.2).  Both are detected at boot and
// only read, apart from enabling the AXP2101 battery measurements.
static bool pmuRead(uint8_t addr, uint8_t reg, uint8_t& value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, (uint8_t)1) != 1) return false;
  value = Wire.read();
  return true;
}

static bool pmuWrite(uint8_t addr, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

static bool ip5306Read(uint8_t reg, uint8_t& value) { return pmuRead(IP5306_ADDR, reg, value); }

static bool axp2101Read(uint8_t reg, uint8_t& value) { return pmuRead(AXP2101_ADDR, reg, value); }

// Register 0x78 bits 7:4 give the cell voltage in 9 coarse steps.
static uint16_t ip5306BatteryMillivolts() {
  static const uint16_t table[9] = {3000, 3200, 3400, 3600, 3800, 3900, 4000, 4100, 4200};
  uint8_t reg;
  if (!ip5306Read(0x78, reg)) return 0;
  uint8_t level = (reg >> 4) & 0x0F;
  return level < 9 ? table[level] : table[8];
}

// 0 = on battery, 1 = charging, 2 = charger present / full.
static uint8_t ip5306ChargeState() {
  uint8_t r70, r71;
  if (!ip5306Read(0x70, r70) || !ip5306Read(0x71, r71)) return 0;
  if (r70 & 0x08) return 1;
  if (r71 & 0x08) return 2;
  return 0;
}

static bool axp2101Init() {
  uint8_t id, reg;
  if (!axp2101Read(AXP2101_REG_IC_TYPE, id) || id != AXP2101_IC_TYPE) return false;
  // VBAT ADC (reg 0x30 bit 0) and battery detection (reg 0x68 bit 0) are on by
  // default; only write if a previous firmware switched them off.
  if (axp2101Read(AXP2101_REG_ADC_CTRL, reg) && !(reg & 0x01)) pmuWrite(AXP2101_ADDR, AXP2101_REG_ADC_CTRL, reg | 0x01);
  if (axp2101Read(AXP2101_REG_BAT_DET, reg) && !(reg & 0x01)) pmuWrite(AXP2101_ADDR, AXP2101_REG_BAT_DET, reg | 0x01);
  return true;
}

// Registers 0x34/0x35: 13-bit VBAT, 1 mV per step (0 when no cell is fitted).
static uint16_t axp2101BatteryMillivolts() {
  uint8_t h, l;
  if (!axp2101Read(AXP2101_REG_VBAT_H, h) || !axp2101Read(AXP2101_REG_VBAT_L, l)) return 0;
  return ((uint16_t)(h & 0x1F) << 8) | l;
}

// Register 0x01 bits 7:5: 0 standby, 1 charging, 2 discharging.
static uint8_t axp2101ChargeState() {
  uint8_t s0, s1;
  if (!axp2101Read(AXP2101_REG_STATUS2, s1)) return 0;
  uint8_t mode = (s1 >> 5) & 0x07;
  if (mode == 1) return 1;
  if (mode == 2) return 0;
  return (axp2101Read(AXP2101_REG_STATUS1, s0) && (s0 & 0x20)) ? 2 : 0;  // VBUS good, not charging: full
}

static uint16_t batteryMillivolts() {
  return pmuKind == kPmuAxp2101 ? axp2101BatteryMillivolts() : pmuKind == kPmuIp5306 ? ip5306BatteryMillivolts() : 0;
}

static uint8_t chargeState() {
  return pmuKind == kPmuAxp2101 ? axp2101ChargeState() : pmuKind == kPmuIp5306 ? ip5306ChargeState() : 0;
}

// --------------------------------------------------------------------- HTTPS
static bool online() { return WiFi.status() == WL_CONNECTED; }

static bool httpPost(const uint8_t* body, size_t len) {
  HTTPClient http;
  http.setReuse(true);
  if (!http.begin(tlsClient, SERVER_URL)) return false;
  http.addHeader(F("Content-Type"), F("application/octet-stream"));
  http.addHeader(F("Authorization"), String(F("Bearer ")) + GATEWAY_TOKEN);
  http.addHeader(F("X-Gateway-Firmware"), F(FIRMWARE_VERSION));
  http.setTimeout(HTTP_TIMEOUT_MS);
  int code = http.POST(const_cast<uint8_t*>(body), len);
  String response;
  if (code > 0) response = http.getString();
  http.end();
  if (code == 200) {
    int p = response.indexOf("\"server_time\":");
    if (p >= 0) {
      uint32_t serverTime = strtoul(response.c_str() + p + 14, nullptr, 10);
      if (!clockValid() && serverTime > MIN_VALID_EPOCH) {
        struct timeval tv = {(time_t)serverTime, 0};
        settimeofday(&tv, nullptr);
        onClockBecameValid();
      }
    }
    return true;
  }
  LOG("HTTP %d (len %u)\n", code, (unsigned)len);
  return false;
}

// Uploads up to kMaxBatchEntries entries; true if the server accepted them.
static bool uploadEntries(const Entry* entries, size_t n, bool fromBacklog) {
  static BatchWriter batch;
  batch.begin((uint32_t)time(nullptr), uptimeSeconds(),
              (clockValid() ? kBatchTimeValid : 0) | (fromBacklog ? kBatchBacklog : 0), batchSeq);
  for (size_t i = 0; i < n; ++i) {
    if (!batch.add(entries[i])) break;
  }
  size_t len = batch.finish();
  if (httpPost(batch.buf, len)) {
    batchSeq = (uint16_t)(batchSeq + 1);
    ++stats.batchesSent;
    return true;
  }
  ++stats.batchesFailed;
  return false;
}

// ---------------------------------------------------------------- flash backlog
static size_t backlogSize() {
  File f = LittleFS.open(BACKLOG_PATH, FILE_READ);
  if (!f) return 0;
  size_t size = f.size();
  f.close();
  return size;
}

static bool backlogAppend(const Entry& e) {
  uint8_t rec[kEntryMaxLen + kBacklogTagLen];
  size_t n = encodeBacklogRecord(e, rec);
  if (backlogSize() + n > BACKLOG_MAX_BYTES) {
    ++stats.flashDropped;
    return false;
  }
  File f = LittleFS.open(BACKLOG_PATH, FILE_APPEND);
  if (!f) return false;
  size_t written = f.write(rec, n);
  f.close();
  return written == n;
}

// Decodes up to maxEntries records starting at byte offset. Stops at the first
// damaged or truncated record.
static size_t backlogRead(size_t offset, Entry* out, size_t maxEntries, size_t* consumed) {
  File f = LittleFS.open(BACKLOG_PATH, FILE_READ);
  if (!f) return 0;
  f.seek(offset);
  uint8_t rec[kEntryMaxLen + kBacklogTagLen];
  size_t n = 0, used = 0;
  while (n < maxEntries && f.available() >= 1) {
    int lenByte = f.read();
    if (lenByte < (int)kEntryHeaderLen || lenByte > (int)kEntryMaxLen) break;
    rec[0] = (uint8_t)lenByte;
    if ((size_t)f.read(rec + 1, lenByte + 1) != (size_t)lenByte + 1) break;
    size_t c = 0;
    if (!decodeBacklogRecord(rec, (size_t)lenByte + kBacklogTagLen, out[n], &c)) break;
    ++n;
    used += c;
  }
  f.close();
  *consumed = used;
  return n;
}

// Rewrites the backlog keeping only records from skipBytes onward; when
// addEpoch is non-zero, uptime-based timestamps are converted to epoch time.
static void backlogRewrite(size_t skipBytes, uint32_t addEpoch) {
  File src = LittleFS.open(BACKLOG_PATH, FILE_READ);
  File dst = LittleFS.open(BACKLOG_PATH ".tmp", FILE_WRITE);
  if (!src || !dst) {
    if (src) src.close();
    if (dst) dst.close();
    return;
  }
  src.seek(skipBytes);
  Entry e;
  uint8_t rec[kEntryMaxLen + kBacklogTagLen];
  while (src.available() >= 1) {
    int lenByte = src.read();
    if (lenByte < (int)kEntryHeaderLen || lenByte > (int)kEntryMaxLen) break;
    rec[0] = (uint8_t)lenByte;
    if ((size_t)src.read(rec + 1, lenByte + 1) != (size_t)lenByte + 1) break;
    size_t c = 0;
    if (!decodeBacklogRecord(rec, (size_t)lenByte + kBacklogTagLen, e, &c)) break;
    if (addEpoch && e.rx_time < kEpochFloor) e.rx_time += addEpoch;
    dst.write(rec, encodeBacklogRecord(e, rec));
  }
  src.close();
  dst.close();
  LittleFS.remove(BACKLOG_PATH);
  LittleFS.rename(BACKLOG_PATH ".tmp", BACKLOG_PATH);
}

// Sends the backlog in batches. Entries are removed only after the server
// has accepted them; a failed upload leaves the rest in place for next time.
static void backlogDrain() {
  size_t size = backlogSize();
  if (!size) return;
  static Entry entries[kMaxBatchEntries];
  size_t offset = 0;
  while (offset < size) {
    size_t consumed = 0;
    size_t n = backlogRead(offset, entries, kMaxBatchEntries, &consumed);
    if (n == 0) break;  // damaged tail
    if (!uploadEntries(entries, n, true)) break;
    offset += consumed;
  }
  if (offset >= size) {
    LittleFS.remove(BACKLOG_PATH);
  } else {
    backlogRewrite(offset, 0);
  }
}

static void spillRamToFlash() {
  while (ramQueue.count) {
    if (!backlogAppend(ramQueue.at(0))) break;
    ramQueue.pop(1);
  }
  if (ramQueue.count) {
    stats.ramDropped += ramQueue.count;
    ramQueue.pop(ramQueue.count);
  }
}

// Moves queued entries recorded before the clock was set onto the epoch.
static void onClockBecameValid() {
  uint32_t bootEpoch = (uint32_t)time(nullptr) - uptimeSeconds();
  for (uint16_t i = 0; i < ramQueue.count; ++i) {
    Entry& e = ramQueue.at(i);
    if (e.rx_time < kEpochFloor) e.rx_time += bootEpoch;
  }
  if (backlogSize()) backlogRewrite(0, bootEpoch);
}

// ----------------------------------------------------------------- telemetry
static void queueOwnTelemetry(uint8_t msgType) {
  PacketWriter w;
  w.begin(kGatewayNodeId, gwSeq, gwBootId, msgType);
#if HAS_GPS
  if (gps.location.isValid() && gps.location.age() < 60000) {
    uint16_t sats = gps.satellites.isValid() ? gps.satellites.value() : 0;
    w.add(recPosition(gps.location.lat(), gps.location.lng(), (uint8_t)(sats > 255 ? 255 : sats)));
  }
#endif
#if HAS_IMU
  if (imuOk) w.add(recTilt(curRoll, curPitch));
#endif
  uint16_t batteryMv = pmuOk ? batteryMillivolts() : 0;
  if (pmuOk) w.add(recStatus(kStatCharge, chargeState()));
  if (online()) w.add(recRssi(kLinkWifi, WiFi.RSSI()));

  uint8_t flags = 0;
  if (tiltActive) flags |= kFlagTilt;
  if (batteryMv && batteryMv < 3300) flags |= kFlagLowBatt;
  if ((HAS_GPS && !gps.location.isValid()) || (HAS_IMU && !imuOk) || !pmuOk) flags |= kFlagSensorErr;

  uint8_t len = w.finish(flags, batteryMv);
  PacketView pv;
  Entry e;
  if (parseNodePacket(w.buf, len, pv)) {
    entryFromPacket(pv, 0, 0, rxTimeNow(), e);
    if (!ramQueue.push(e)) ++stats.ramDropped;
    gwSeq = (uint16_t)(gwSeq + 1);
  }
}

// ---------------------------------------------------------------------- IMU
#if HAS_IMU
static void handleImu(uint32_t now) {
  if (!imuOk || (uint32_t)(now - lastImuMs) < IMU_SAMPLE_MS) return;
  lastImuMs = now;
  sensors_event_t event;
  if (!imu.getEvent(&event)) return;
  float ax = event.acceleration.x, ay = event.acceleration.y, az = event.acceleration.z;
  curRoll = atan2f(ay, az) * (180.0f / (float)M_PI);
  curPitch = atan2f(-ax, sqrtf(ay * ay + az * az)) * (180.0f / (float)M_PI);

  // The boat's resting attitude is the mean of samples taken 10-20 s after boot.
  if (!baselineSet && now >= 10000 && now <= 20000) {
    baseRoll += curRoll;
    basePitch += curPitch;
    if (++baselineCount >= 8) {
      baseRoll /= baselineCount;
      basePitch /= baselineCount;
      baselineSet = true;
    }
  }

  bool tilted = baselineSet && (fabsf(curRoll - baseRoll) > TILT_THRESHOLD_DEG || fabsf(curPitch - basePitch) > TILT_THRESHOLD_DEG);
  if (tilted != tiltCandidate) {
    tiltCandidate = tilted;
    tiltSinceMs = now;
  }
  if (tilted != tiltActive && (uint32_t)(now - tiltSinceMs) >= (uint32_t)TILT_DEBOUNCE_S * 1000) {
    tiltActive = tilted;
    queueOwnTelemetry(kMsgEvent);  // goes out with the next upload, immediately if online
    uplinkUrgent = true;
  }
}
#endif

// --------------------------------------------------------------------- radio
static void handleRadio() {
  if (!packetReceived) return;
  packetReceived = false;
  uint8_t buf[kNodeMaxPacketLen];
  PacketView pv;
  Entry e;
  size_t len = radio.getPacketLength();
  bool valid = len <= sizeof(buf) && radio.readData(buf, len) == RADIOLIB_ERR_NONE && parseNodePacket(buf, len, pv);
  if (valid) {
    float rssi = radio.getRSSI();
    float snr = radio.getSNR();
    int16_t rssiDbm = (int16_t)(rssi + (rssi >= 0 ? 0.5f : -0.5f));
    float snr4 = snr * 4.0f;
    int16_t snrQ = (int16_t)(snr4 + (snr4 >= 0 ? 0.5f : -0.5f));
    if (snrQ > 127) snrQ = 127;
    if (snrQ < -127) snrQ = -127;
    entryFromPacket(pv, rssiDbm, (int8_t)snrQ, rxTimeNow(), e);
    if (!ramQueue.push(e)) ++stats.ramDropped;
    ++stats.rxPackets;
    LOG("RX node %u seq %u flags 0x%02x rssi %d snr %.1f\n", pv.node_id, pv.seq, pv.flags, rssiDbm, snr);
    // Alarms and state changes do not wait for the next routine batch.
    if (pv.msg_type == kMsgEvent || pv.msg_type == kMsgBoot || (pv.flags & (kFlagBilgeLow | kFlagBilgeHigh | kFlagTilt))) {
      uplinkUrgent = true;
    }
  } else {
    ++stats.rxInvalid;
  }
  radio.startReceive();
}

// ------------------------------------------------------------------ uplink
static void sendRamQueue() {
  static Entry entries[kMaxBatchEntries];
  for (int round = 0; round < 8 && ramQueue.count; ++round) {
    size_t n = ramQueue.count < kMaxBatchEntries ? ramQueue.count : kMaxBatchEntries;
    for (size_t i = 0; i < n; ++i) entries[i] = ramQueue.at((uint16_t)i);
    if (!uploadEntries(entries, n, false)) break;
    ramQueue.pop((uint16_t)n);
  }
}

static void handleUplink(uint32_t now) {
  bool link = online();
  if (link && !wasOnline) nextUplinkMs = now;  // came back: flush right away
  wasOnline = link;

  bool due = uplinkUrgent || (int32_t)(now - nextUplinkMs) >= 0;
  if (!due) return;
  uplinkUrgent = false;
  nextUplinkMs = now + (uint32_t)UPLINK_INTERVAL_S * 1000;

  if (!link) {
    spillRamToFlash();
    return;
  }
  backlogDrain();
  sendRamQueue();
}

// ------------------------------------------------------------------- network
static void gpsTimeFallback() {
#if HAS_GPS
  if (!gps.time.isValid() || !gps.time.isUpdated() || !gps.date.isValid()) return;
  if (gps.date.year() < 2025 || gps.date.year() > 2100) return;
  struct tm tmNow = {};
  tmNow.tm_year = gps.date.year() - 1900;
  tmNow.tm_mon = gps.date.month() - 1;
  tmNow.tm_mday = gps.date.day();
  tmNow.tm_hour = gps.time.hour();
  tmNow.tm_min = gps.time.minute();
  tmNow.tm_sec = gps.time.second();
  time_t epoch = mktime(&tmNow);
  if (epoch >= (time_t)MIN_VALID_EPOCH) {
    struct timeval tv = {epoch, 0};
    settimeofday(&tv, nullptr);
    onClockBecameValid();
    LOG("clock set from GPS\n");
  }
#endif
}

static void handleNetwork(uint32_t now) {
  if (online()) {
    if (!ntpStarted) {
      configTime(0, 0, NTP_POOL);
      ntpStarted = true;
    }
  } else if ((uint32_t)(now - lastWifiAttemptMs) >= (uint32_t)WIFI_RETRY_S * 1000) {
    lastWifiAttemptMs = now;
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
  if (!clockValid() && ntpStarted) {
    time_t t = time(nullptr);
    if (t >= (time_t)MIN_VALID_EPOCH) onClockBecameValid();
    else gpsTimeFallback();
  }
}

// ----------------------------------------------------------------------- LED
static uint32_t ledOffMs = 0;
static void ledPulse(uint16_t ms) {
  digitalWrite(PIN_LED, LOW);
  ledOffMs = nowMs() + ms;
}
static void handleLed(uint32_t now) {
  if (!online()) {  // one short flash every 2 s while disconnected
    if (now % 2000 < 60) digitalWrite(PIN_LED, LOW);
    else digitalWrite(PIN_LED, HIGH);
    return;
  }
  if ((int32_t)(now - ledOffMs) >= 0) digitalWrite(PIN_LED, HIGH);
}

// --------------------------------------------------------------------- setup
void setup() {
#if DEBUG_SERIAL
  Serial.begin(115200);
#endif
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);
  gwBootId = (uint8_t)esp_random();

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  uint8_t dummy;
  pmuKind = kPmuNone;
  if (axp2101Init()) {
    pmuKind = kPmuAxp2101;
  } else if (ip5306Read(0x78, dummy)) {
    pmuKind = kPmuIp5306;
  }
  pmuOk = pmuKind != kPmuNone;
#if HAS_IMU
  imuOk = imu.begin(LIS3DH_ADDR) && imu.getDeviceID() == 0x33;
  if (imuOk) imu.setRange(LIS3DH_RANGE_2_G);
#endif

  if (!LittleFS.begin()) {
    LOG("LittleFS mount failed, formatting\n");
    LittleFS.format();
    LittleFS.begin();
  }

  int state = radio.begin(RADIO_FREQ_MHZ, RADIO_BANDWIDTH_KHZ, RADIO_SPREADING_FACTOR, RADIO_CODING_RATE, RADIO_SYNC_WORD,
                          14, RADIO_PREAMBLE_LEN);
  radioOk = (state == RADIOLIB_ERR_NONE);
  if (radioOk) {
    radio.setPacketReceivedAction(onRadioReceive);
    radio.startReceive();
  } else {
    LOG("radio.begin failed: %d\n", state);
  }

#if HAS_GPS
  gpsSerial.begin(GPS_BAUD, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
#endif

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWifiAttemptMs = nowMs();

#if TLS_INSECURE
  tlsClient.setInsecure();
#else
  tlsClient.setCACert(TLS_CA_PEM);
#endif
  tlsClient.setTimeout(HTTP_TIMEOUT_MS / 1000);
  setenv("TZ", "UTC", 1);
  tzset();

  esp_task_wdt_init(120, true);
  esp_task_wdt_add(nullptr);
  LOG("gateway up: radio=%d imu=%d pmu=%d\n", radioOk, imuOk, pmuOk);
}

// ------------------------------------------------------------------------ OTA
// The gateway is the only device with internet access, so firmware releases
// ship from the server: poll the OTA manifest (Bearer token, like ingest),
// stream the bin into the idle app slot (partitions.csv keeps two slots +
// 1 MB backlog), verify sha256 over the wire, then reboot into it. A failed
// download never touches the running slot: the old firmware keeps ingesting
// until a good one lands.
#define OTA_CHUNK 4096
static uint32_t nextOtaMs = OTA_FIRST_CHECK_MS;

static const char* otaFindNum(const char* json, const char* key) {
  char pat[24];
  snprintf(pat, sizeof pat, "\"%s\":", key);
  const char* s = strstr(json, pat);
  return s ? s + strlen(pat) : nullptr;
}

static bool otaParseStr(const char* json, const char* key, char* out, size_t cap) {
  char pat[32];
  snprintf(pat, sizeof pat, "\"%s\":\"", key);
  const char* s = strstr(json, pat);
  if (!s) return false;
  s += strlen(pat);
  size_t i = 0;
  while (*s && *s != '"' && i + 1 < cap) out[i++] = *s++;
  out[i] = 0;
  return i > 0;
}

// -1 transport/parse error, 0 already up to date, 1 release available.
static int otaFetch(char version[32], uint32_t* size, char sha[65], char url[128]) {
  HTTPClient http;
  http.setReuse(true);
  if (!http.begin(tlsClient, String(SERVER_URL) + "/api/v1/firmware/manifest")) return -1;
  http.addHeader(F("Authorization"), String(F("Bearer ")) + GATEWAY_TOKEN);
  http.addHeader(F("X-Gateway-Firmware"), F(FIRMWARE_VERSION));
  http.setTimeout(HTTP_TIMEOUT_MS);
  int code = http.GET();
  String body = (code == 200) ? http.getString() : String();
  http.end();
  if (code != 200) {
    LOG("OTA: manifest HTTP %d\n", code);
    return -1;
  }
  if (body.indexOf(F("\"update_available\":true")) < 0) return 0;
  const char* n = otaFindNum(body.c_str(), "size");
  if (!n) return -1;
  *size = (uint32_t)strtoul(n, nullptr, 10);
  if (!otaParseStr(body.c_str(), "version", version, 32)) return -1;
  if (!otaParseStr(body.c_str(), "sha256", sha, 65)) return -1;
  if (!otaParseStr(body.c_str(), "url", url, 128)) return -1;
  return 1;
}

static bool otaDownload(const char* url, uint32_t expectSize, const char* expectSha) {
  if (!expectSize) return false;
  HTTPClient http;
  http.setReuse(true);
  if (!http.begin(tlsClient, url)) {
    LOG("OTA: download begin failed\n");
    return false;
  }
  http.addHeader(F("Authorization"), String(F("Bearer ")) + GATEWAY_TOKEN);
  http.setTimeout(HTTP_TIMEOUT_MS);
  if (http.GET() != 200) {
    LOG("OTA: download HTTP error\n");
    http.end();
    return false;
  }
  WiFiClient* stream = http.getStreamPtr();
  mbedtls_sha256_context shaCtx;
  mbedtls_sha256_starts(&shaCtx, 0);
  static uint8_t buf[OTA_CHUNK];
  uint32_t total = 0, lastLog = 0;
  bool ok = Update.begin(expectSize, U_FLASH);
  if (!ok) LOG("OTA: Update.begin failed (%d)\n", Update.getError());
  uint32_t deadline = millis() + OTA_TRANSFER_MS;
  while (ok && total < expectSize) {
    esp_task_wdt_reset();  // a transfer can outlive the telemetry loop
    size_t avail = stream->available();
    if (avail) {
      size_t n = stream->readBytes(buf, avail < sizeof buf ? avail : sizeof buf);
      if (n && Update.write(buf, n) == n) {
        mbedtls_sha256_update(&shaCtx, buf, n);
        total += n;
        if (total - lastLog >= 200000) {
          lastLog = total;
          LOG("OTA: %u/%u bytes\n", (unsigned)total, (unsigned)expectSize);
        }
      } else {
        ok = false;
        break;
      }
    } else if (!stream->connected()) {
      ok = false;  // server closed the body early
      break;
    } else if ((int32_t)(millis() - deadline) >= 0) {
      ok = false;  // stalled transfer
      break;
    }
  }
  uint8_t digest[32];
  mbedtls_sha256_finish(&shaCtx, digest);
  char got[65];
  for (int i = 0; i < 32; i++) snprintf(got + i * 2, 3, "%02x", digest[i]);
  char want[65];
  for (int i = 0; expectSha[i] && i < 64; i++) want[i] = tolower((unsigned char)expectSha[i]);
  want[64] = 0;
  bool hashOk = memcmp(got, want, 64) == 0;
  if (!hashOk || total != expectSize) LOG("OTA: verify failed (hash %d, %u/%u B)\n", hashOk, (unsigned)total, (unsigned)expectSize);
  ok = ok && total == expectSize && hashOk;
  if (ok) {
    if (!Update.end(true)) {
      LOG("OTA: Update.end failed\n");
      ok = false;
    }
  } else {
    Update.abort();
  }
  http.end();
  return ok;
}

static void checkForUpdate() {
  if (!online()) return;
  char version[32], sha[65], url[128];
  uint32_t size = 0;
  int r = otaFetch(version, &size, sha, url);
  if (r < 0) return;
  if (r == 0) {
    LOG("OTA: up to date (%s)\n", FIRMWARE_VERSION);
    return;
  }
  LOG("OTA: release %s (%u B), downloading\n", version, (unsigned)size);
  String full = String(SERVER_URL) + url;
  if (otaDownload(full.c_str(), size, sha)) {
    LOG("OTA: written, rebooting into %s\n", version);
    delay(200);
    ESP.restart();
  }
  LOG("OTA: download failed, retrying later\n");
}

// ---------------------------------------------------------------------- loop
void loop() {
  esp_task_wdt_reset();
  uint32_t now = nowMs();

#if HAS_GPS
  while (gpsSerial.available()) gps.encode(gpsSerial.read());
#endif
  if (packetReceived) handleRadio();
#if HAS_IMU
  handleImu(now);
#endif
  handleNetwork(now);

  if ((int32_t)(now - nextTelemetryMs) >= 0) {
    nextTelemetryMs = now + (uint32_t)GW_TELEMETRY_S * 1000;
    queueOwnTelemetry(kMsgPeriodic);
  }
  handleUplink(now);
  if ((int32_t)(now - nextOtaMs) >= 0) {
    nextOtaMs = now + OTA_RETRY_MS;
    checkForUpdate();
  }
  handleLed(now);
  delay(2);
}
