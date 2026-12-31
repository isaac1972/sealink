// sealink sensor node — Heltec CubeCell HTCC-AB01 (CubeCell-Board)
//
// Wakes on an RTC timer (heartbeat / poll) or on a bilge float, reads the
// sensors enabled in config.h, sends one compact LoRa packet to the onboard
// gateway and goes back to deep sleep. RAM is retained across PSoC4 deep
// sleep, so the sequence number and the last reported flags survive.
//
// Power budget per wake (SF9, ~25-byte packet): ~1.5 s awake at ~6 mA average,
// of which ~100 ms is radio TX at ~120 mA. At one wake every 15 min that is
// well under 1 mAh/day on top of a few uA of sleep current.
//
// Board: "CubeCell-Board (HTCC-AB01)". Build with firmware/tools/build.sh.

#include "LoRaWan_APP.h"
#include "config.h"

using namespace bm;

#if HAS_SHT31 || HAS_INA219
#include <Wire.h>
#endif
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
static RadioEvents_t radioEvents;
static TimerEvent_t wakeTimer;
static volatile bool asleep = true;
static volatile bool wokeByGpio = false;
static uint16_t seq = 0;
static uint8_t bootId = 0;
static uint8_t lastFlags = 0;
static uint32_t lastHeartbeatMs = 0;
static uint32_t lastTxMs = 0;
static bool txDone = false;
static bool txTimeout = false;
static bool booted = false;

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

// --------------------------------------------------------------- ISR context
static void onWakeTimer() { asleep = false; }
static void onFloatChange() {
  wokeByGpio = true;
  asleep = false;
}
static void onTxDone(void) { txDone = true; }
static void onTxTimeout(void) { txTimeout = true; }

// RTC milliseconds, monotonic across deep sleep (SysTick-based millis() is not).
static uint32_t nowMs() { return (uint32_t)TimerGetCurrentTime(); }

// -------------------------------------------------------------------- radio
static void radioInit() {
  radioEvents.TxDone = onTxDone;
  radioEvents.TxTimeout = onTxTimeout;
  Radio.Init(&radioEvents);
  Radio.SetChannel(RADIO_FREQ_HZ);
  Radio.SetTxConfig(MODEM_LORA, RADIO_TX_POWER_DBM, 0, 0 /* 125 kHz */, RADIO_SPREADING_FACTOR,
                    RADIO_CODING_RATE, RADIO_PREAMBLE_LEN, false /* explicit header */, true /* CRC */,
                    0, 0, false /* no IQ inversion */, 3000);
  Radio.SetSyncWord(RADIO_SYNC_WORD);
}

static bool radioSend(const uint8_t* buf, uint8_t len) {
  txDone = false;
  txTimeout = false;
  Radio.Send((uint8_t*)buf, len);
  uint32_t start = nowMs();
  while (!txDone && !txTimeout && (uint32_t)(nowMs() - start) < 4000) {
    Radio.IrqProcess();
  }
  if (!txDone) {
    Radio.Sleep();
    return false;
  }
  lastTxMs = nowMs();
  return true;
}

// ------------------------------------------------------------------- power
// Vext is active low: it enables the VEXT pad that feeds the sensors, so
// nothing but the MCU draws current while asleep.
static void sensorsPowerOn() {
  pinMode(Vext, OUTPUT);
  digitalWrite(Vext, LOW);
  delay(5);  // rail settle + SHT31 boot (1 ms typ.)
#if HAS_SHT31 || HAS_INA219
  Wire.begin();
#endif
}

static void sensorsPowerOff() {
#if HAS_SHT31 || HAS_INA219
  Wire.end();
#endif
#if HAS_DS18B20
  pinMode(DS18B20_PIN, INPUT);  // high-Z so the probe is not back-powered
#endif
#if ADC_ENABLE_PIN != 255
  pinMode(ADC_ENABLE_PIN, INPUT);
#endif
  pinMode(Vext, OUTPUT);
  digitalWrite(Vext, HIGH);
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
  uint32_t start = nowMs();
  while (oneWire.read_bit() == 0) {  // DSTH stays low while converting
    if ((uint32_t)(nowMs() - start) > 1000) return false;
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
    float mv = analogReadmV(ADC);
    if (mv >= 0.0f && mv < 3300.0f) {
      sum += (uint32_t)(mv + 0.5f);
      ++good;
    }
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
  uint16_t vbat = getBatteryVoltage();  // mV, handles the VBAT_ADC_CTL switch
  vbat = (uint16_t)(vbat * VBAT_CAL);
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

static void enterSleep(uint32_t ms) {
  Radio.Sleep();
  turnOffRGB();
  sensorsPowerOff();
  TimerSetValue(&wakeTimer, ms);
  TimerStart(&wakeTimer);
  asleep = true;
}

// --------------------------------------------------------------------- arduino
void setup() {
  turnOffRGB();
  bootId = (uint8_t)(getID() ^ (getID() >> 8) ^ nowMs());
#if DEBUG_SERIAL
  Serial.begin(115200);
#endif
  radioInit();

#if NUM_BILGE_FLOATS >= 1
  PINMODE_INPUT_PULLUP(BILGE_LOW_PIN);
  attachInterrupt(BILGE_LOW_PIN, onFloatChange, FALLING);
#endif
#if NUM_BILGE_FLOATS >= 2
  PINMODE_INPUT_PULLUP(BILGE_HIGH_PIN);
  attachInterrupt(BILGE_HIGH_PIN, onFloatChange, FALLING);
#endif
  TimerInit(&wakeTimer, onWakeTimer);
}

void loop() {
  if (asleep) {
    lowPowerHandler();  // returns after the RTC timer or a float interrupt
    Radio.IrqProcess();
    return;
  }

  wokeByGpio = false;
  uint32_t now = nowMs();

  // Whether the wake came from the timer or from a float interrupt, the pins
  // decide: a packet goes out only on the heartbeat or on a real level change.
  bool heartbeatDue = !booted || (uint32_t)(now - lastHeartbeatMs) >= (uint32_t)HEARTBEAT_S * 1000UL;
  bool quiet = booted && (uint32_t)(now - lastTxMs) < MIN_TX_INTERVAL_MS;
  bool send = heartbeatDue || (!quiet && readBilgeFlags() != lastFlags);

  if (send) {
    lastFlags = readAndSend(booted ? kMsgPeriodic : kMsgBoot);
    booted = true;
    if (heartbeatDue) lastHeartbeatMs = nowMs();
  }

  uint32_t untilHeartbeat = booted ? (uint32_t)HEARTBEAT_S * 1000UL - (uint32_t)(nowMs() - lastHeartbeatMs) : 0;
  uint32_t sleepMs = untilHeartbeat;
#if POLL_S > 0
  if ((uint32_t)POLL_S * 1000UL < sleepMs) sleepMs = (uint32_t)POLL_S * 1000UL;
#endif
  if (sleepMs < 1000) sleepMs = 1000;
  if (quiet) {
    uint32_t guard = MIN_TX_INTERVAL_MS - (uint32_t)(nowMs() - lastTxMs);
    if (guard < sleepMs) sleepMs = guard;
  }
  enterSleep(sleepMs);
}
