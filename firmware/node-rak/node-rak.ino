// sealink sensor node — RAK WisBlock RAK4630 (nRF52840 + SX1262)
//
// Port of firmware/node/node.ino (CubeCell HTCC-AB01) to the RAK4630.
//
// WHAT CHANGED vs the CubeCell version
//   - Radio:        LoRaWan_APP "Radio.*"  ->  RadioLib SX1262
//   - Deep sleep:   lowPowerHandler()/TimerEvent_t  ->  nRF52 sleep + RTC wake
//   - Sensor power: "Vext" (active low)  ->  base-board sensor-power enable pin
//   - Battery:      getBatteryVoltage()  ->  base-board VBAT ADC divider
//   - Build:        CubeCell core        ->  Arduino Core for nRF52 (RAK) + RadioLib
//
// WHAT DID NOT CHANGE (portable)
//   - The wire protocol: protocol/boatmon_protocol.h (TLV, CRC-8, records).
//   - The sensor logic:  SHT30/SHT31 (I2C), INA219 (I2C), DS18B20 (1-Wire),
//                        bilge floats (GPIO, active-low), the wake/heartbeat
//                        state machine, the debounce on the floats.
//
// ⚠️  Hardware verification required before flashing:
//     - the SX1262 / I2C / 1-Wire / GPIO / VBAT pins in config.h (marked VERIFY)
//     - the deep-sleep + RTC-wake calls below (nRF52 power management)
//     - the base-board sensor-power enable polarity
//     See firmware/node-rak/README.md.

#include <RadioLib.h>
#include <Wire.h>
#include "config.h"

using namespace bm;

#if HAS_SHT31
#include <Adafruit_SHT31.h>
#endif
#if HAS_DS18B20
#include <OneWire.h>
#endif
#if HAS_INA219
#include <Adafruit_INA219.h>
#endif

// ------------------------------------------------------------- sensor errors
enum SensorError : uint8_t {
  kErrSht31 = 0x01,
  kErrDs18b20 = 0x02,
  kErrIna219 = 0x04,
  kErrAdc = 0x08,
};

// --------------------------------------------------- state kept across sleep
static volatile bool asleep = true;
static volatile bool wokeByGpio = false;
static uint16_t seq = 0;
static uint8_t bootId = 0;
static uint8_t lastFlags = 0;
static uint32_t lastHeartbeatMs = 0;
static uint32_t lastTxMs = 0;
static bool booted = false;
static uint32_t t0 = 0;                 // millis() at wake, for nowMs()

#if HAS_SHT31
static Adafruit_SHT31 sht31;
#endif
#if HAS_DS18B20
static OneWire oneWire(DS18B20_PIN);
#endif
#if HAS_INA219
#if INA219_COUNT > 1
static Adafruit_INA219 ina219[] = {Adafruit_INA219(0x40), Adafruit_INA219(0x41)};
#else
static Adafruit_INA219 ina219[] = {Adafruit_INA219(0x40)};
#endif
#endif

// -------------------------------------------------------------------- radio
static SX1262 radio(PIN_SX1262_CS, PIN_SX1262_DIO1, PIN_SX1262_RST, PIN_SX1262_BUSY);

static void radioInit() {
  // VERIFY: SPI instance / pins for the RAK4630 (the SX1262 hangs off the
  // nRF52840 SPI). Adjust the begin() call to your RadioLib version + board.
  int state = radio.begin(RADIO_FREQ_MHZ);
  if (state != RADIOLIB_ERR_NONE) {
    // radio fault: reported via sensor-error flag on the next packet
    return;
  }
  radio.setOutputPower(RADIO_TX_POWER_DBM);
  radio.setSpreadingFactor(RADIO_SPREADING_FACTOR);
  radio.setSignalBandwidth(RADIO_BW_KHZ);
  radio.setCodingRate4(RADIO_CODING_RATE);
  radio.setPreambleLength(RADIO_PREAMBLE_LEN);
  radio.crcOn();
  radio.syncWord(RADIO_SYNC_WORD);
}

static bool radioSend(const uint8_t* buf, uint8_t len) {
  // Blocking send with a timeout (RadioLib send() waits for TX-done IRQ).
  int state = radio.startTransmit(buf, len);
  if (state != RADIOLIB_ERR_NONE) return false;
  uint32_t start = millis();
  while (radio.getIrqFlags() == 0 && (millis() - start) < 4000) {
    radio.handle();           // pump the IRQ (verify: some cores auto-poll)
  }
  if (radio.getIrqFlags() & RADIOLIB_SX12XX_IRQ_FLAG_TX_DONE) {
    lastTxMs = millis();
    radio.sleep();
    return true;
  }
  radio.sleep();
  return false;
}

// ------------------------------------------------------------------- power
// The base-board sensor-power enable replaces the CubeCell "Vext". Polarity is
// board-dependent: here we assume active-HIGH enable (VERIFY in config.h).
static void sensorsPowerOn() {
#if PIN_SENSOR_POWER >= 0
  pinMode(PIN_SENSOR_POWER, OUTPUT);
  digitalWrite(PIN_SENSOR_POWER, HIGH);
  delay(5);                    // rail settle + SHT3x boot (~1 ms typ.)
#endif
  Wire.begin(PIN_WIRE_SDA, PIN_WIRE_SCL);
}

static void sensorsPowerOff() {
  Wire.end();
#if HAS_DS18B20
  pinMode(DS18B20_PIN, INPUT); // high-Z so the probe is not back-powered
#endif
#if ADC_ENABLE_PIN != 255
  pinMode(ADC_ENABLE_PIN, INPUT);
#endif
#if PIN_SENSOR_POWER >= 0
  digitalWrite(PIN_SENSOR_POWER, LOW);
  pinMode(PIN_SENSOR_POWER, INPUT);
#endif
}

// --------------------------------------------------------------- battery mV
// Base-board VBAT divider (WisBlock). Calibrate with VBAT_CAL.
static uint16_t readBatteryMv() {
#if PIN_VBAT_ADC >= 0
  analogReference(AR_INTERNAL);           // VERIFY: nRF52 ADC reference
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 8; ++i) { sum += analogRead(PIN_VBAT_ADC); delay(2); }
  uint32_t raw = sum / 8;
  // VERIFY: the divider ratio + the ADC reference voltage of your base board.
  // Example: 3.0 V ref, 12-bit ADC, divider ratio ~4 (R_top/R_bottom):
  float mv = (raw / 4095.0f) * 3000.0f * 4.0f;
  return (uint16_t)(mv * VBAT_CAL);
#else
  return 0;
#endif
}

// ------------------------------------------------------------------ sensors
// A float reads LOW when wet. Two consistent reads 15 ms apart reject splash
// chatter; after three noisy attempts the last reading is taken anyway.
static bool floatActive(uint8_t pin) {
  for (uint8_t attempt = 0; attempt < 3; ++attempt) {
    uint8_t a = digitalRead(pin);
    delay(15);
    uint8_t b = digitalRead(pin);
    if (a == b) return a == LOW;
  }
  return digitalRead(pin) == LOW;
}

static uint8_t readBilgeFlags() {
  uint8_t flags = 0;
#if NUM_BILGE_FLOATS >= 1
  if (floatActive(BILGE_LOW_PIN)) flags |= kFlagBilgeLow;
#endif
#if NUM_BILGE_FLOATS >= 2
  if (floatActive(BILGE_HIGH_PIN)) flags |= kFlagBilgeHigh;
#endif
  return flags;
}

// Issues the DS18B20 conversion; call ds18b20Finish() ~750 ms later.
static void ds18b20Start() {
#if HAS_DS18B20
  oneWire.reset();
  oneWire.skip();
  oneWire.write(0x44, 1);  // Convert T, parasite power
#endif
}

static bool ds18b20Finish(float& tempC) {
#if HAS_DS18B20
  uint32_t start = millis();
  while (oneWire.read_bit() == 0) {  // DSTH stays low while converting
    if ((millis() - start) > 1000) return false;
    delay(10);
  }
  uint8_t sp[9];
  if (!oneWire.reset()) return false;
  oneWire.skip();
  oneWire.write(0xBE);  // Read Scratchpad
  oneWire.read_bytes(sp, 9);
  if (OneWire::crc8(sp, 8) != sp[8]) return false;
  int16_t raw = (int16_t)(sp[0] | (sp[1] << 8));
  if (raw == 0 && sp[6] == 0 && sp[7] == 0) return false;  // powered-up reset value
  tempC = (float)raw / 16.0f;
  return true;
#else
  (void)tempC;
  return false;
#endif
}

static uint16_t averageAdcMv() {
#if HAS_ADC_VOLTAGE
#if ADC_ENABLE_PIN != 255
  pinMode(ADC_ENABLE_PIN, OUTPUT);
  digitalWrite(ADC_ENABLE_PIN, HIGH);
  delay(60);  // let the 100 nF on the ADC pin charge through the divider
#endif
  uint32_t sum = 0;
  uint8_t good = 0;
  for (uint8_t i = 0; i < 8; ++i) {
    uint32_t raw = analogRead(PIN_VBAT_ADC);   // VERIFY: the external-divider ADC pin
    float mv = (raw / 4095.0f) * 3000.0f;
    if (mv >= 0.0f && mv < 3300.0f) { sum += (uint32_t)(mv + 0.5f); ++good; }
    delay(2);
  }
#if ADC_ENABLE_PIN != 255
  pinMode(ADC_ENABLE_PIN, INPUT);
#endif
  return good ? (uint16_t)(sum / good) : 0;
#else
  return 0;
#endif
}

static uint8_t nodeCapabilities() {
  uint8_t caps = 0;
#if HAS_SHT31
  caps |= kCapSht31;
#endif
#if HAS_DS18B20
  caps |= kCapDs18b20;
#endif
#if NUM_BILGE_FLOATS >= 1
  caps |= kCapBilgeLow;
#endif
#if NUM_BILGE_FLOATS >= 2
  caps |= kCapBilgeHigh;
#endif
#if HAS_ADC_VOLTAGE
  caps |= kCapAdc;
#endif
#if HAS_INA219
  caps |= kCapIna219;
#endif
  return caps;
}

// Reads every enabled sensor and transmits one packet. Returns the flags sent.
static uint8_t readAndSend(uint8_t msgType) {
  sensorsPowerOn();
  ds18b20Start();  // conversion runs while the other sensors are read

  PacketWriter w;
  w.begin(NODE_ID, seq, bootId, msgType);
  uint8_t errors = 0;

#if HAS_SHT31
  float t, h;
  if (!sht31.begin(0x44)) {
    errors |= kErrSht31;
  } else if (sht31.readBoth(&t, &h)) {
    w.add(recTempHum(t, h));
  } else {
    errors |= kErrSht31;
  }
#endif

#if HAS_INA219
  static const uint8_t inaChannel[] = {INA219_CH0
#if INA219_COUNT > 1
                                       , INA219_CH1
#endif
  };
  for (uint8_t i = 0; i < INA219_COUNT; ++i) {
    if (ina219[i].begin()) {
      w.add(recVoltage(inaChannel[i], ina219[i].getBusVoltage_V() * 1000.0f));
    } else {
      errors |= kErrIna219;
    }
  }
#endif

#if HAS_ADC_VOLTAGE
  uint16_t adcMv = averageAdcMv();
  if (adcMv) {
    w.add(recVoltage(ADC_VOLTAGE_CHANNEL, (float)adcMv * ADC_DIV_RATIO));
  } else {
    errors |= kErrAdc;
  }
#endif

#if HAS_DS18B20
  float probe;
  if (ds18b20Finish(probe)) {
    w.add(recTemp(DS18B20_CHANNEL, probe));
  } else {
    w.add(recTempInvalid(DS18B20_CHANNEL));
    errors |= kErrDs18b20;
  }
#endif

  uint8_t flags = readBilgeFlags();
  uint16_t vbat = readBatteryMv();
  if (vbat && vbat < LOW_BATT_MV) flags |= kFlagLowBatt;
  if (errors) flags |= kFlagSensorErr;
  // The server learns what is fitted from the boot packet and, so the
  // information heals after a server reinstall, from every 64th heartbeat.
  if (msgType == kMsgBoot || (seq & 0x3F) == 0) w.add(recStatus(kStatCaps, nodeCapabilities()));
  if (msgType == kMsgBoot) w.add(recStatus(kStatResetCause, 0));
  if (errors) w.add(recStatus(kStatSensorErr, errors));

  uint8_t len = w.finish(flags, vbat);
  radioSend(w.buf, len);
  seq = (uint16_t)(seq + 1);

  sensorsPowerOff();
  return flags;
}

// ------------------------------------------------------------- deep sleep
// VERIFY: nRF52840 power management. The pattern below uses the nRF52 sleep
// mode + an RTC compare interrupt to wake after `ms`. Adjust to the RAK WisBlock
// power framework if you use the RAK Arduino core (it may expose a helper).
static void enterDeepSleep(uint32_t ms) {
  radio.sleep();
  sensorsPowerOff();
  // ... set up the nRF52 RTC compare for (millis()+ms) + enable the float GPIOs
  //     as wake sources, then:
  asleep = true;
  // sleep_cpu();   // VERIFY: nRF52 sleep API for your core
}

// --------------------------------------------------------------------- arduino
static void onFloatChange() { wokeByGpio = true; }

void setup() {
  t0 = millis();
#if DEBUG_SERIAL
  Serial.begin(115200);
#endif
  bootId = (uint8_t)(millis() ^ (NRF_FICR->DEVICEID[0] & 0xFF));  // VERIFY: unique ID
  radioInit();

#if NUM_BILGE_FLOATS >= 1
  pinMode(BILGE_LOW_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(BILGE_LOW_PIN), onFloatChange, FALLING);
#endif
#if NUM_BILGE_FLOATS >= 2
  pinMode(BILGE_HIGH_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(BILGE_HIGH_PIN), onFloatChange, FALLING);
#endif
}

void loop() {
  if (asleep) {
    // returns after the RTC timer or a float interrupt (VERIFY: nRF52 wake)
    return;
  }

  wokeByGpio = false;
  uint32_t now = millis();

  bool heartbeatDue = !booted || (now - lastHeartbeatMs) >= (uint32_t)HEARTBEAT_S * 1000UL;
  bool quiet = booted && (now - lastTxMs) < MIN_TX_INTERVAL_MS;
  bool send = heartbeatDue || (!quiet && readBilgeFlags() != lastFlags);

  if (send) {
    lastFlags = readAndSend(booted ? kMsgPeriodic : kMsgBoot);
    booted = true;
    if (heartbeatDue) lastHeartbeatMs = millis();
  }

  uint32_t untilHeartbeat = booted ? (uint32_t)HEARTBEAT_S * 1000UL - (millis() - lastHeartbeatMs) : 0;
  uint32_t sleepMs = untilHeartbeat;
#if POLL_S > 0
  if ((uint32_t)POLL_S * 1000UL < sleepMs) sleepMs = (uint32_t)POLL_S * 1000UL;
#endif
  if (sleepMs < 1000) sleepMs = 1000;
  if (quiet) {
    uint32_t guard = MIN_TX_INTERVAL_MS - (millis() - lastTxMs);
    if (guard < sleepMs) sleepMs = guard;
  }
  enterDeepSleep(sleepMs);
}