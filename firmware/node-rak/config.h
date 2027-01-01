// sealink sensor node — configuration for RAK WisBlock RAK4630 (nRF52840 + SX1262)
//
// Port of the CubeCell HTCC-AB01 node (firmware/node/) to the RAK4630.
// The protocol (boatmon_protocol.h) and the sensor logic are unchanged;
// only the MCU/radio/power layer is new (see node-rak.ino + README.md).
//
// Change the values for each physical node before flashing. NODE_ID must be
// unique on the boat (1..254).
#pragma once

#include "boatmon_protocol.h"   // symlink -> ../../protocol/boatmon_protocol.h

// ---------------------------------------------------------------- identity
#define NODE_ID 2
#define NODE_NAME "Sentina + vano motore"

// ------------------------------------------------------------------- radio
// Must match firmware/gateway/config.h. 869.525 MHz sits in the 10 % duty-cycle
// European sub-band (869.400-869.650 MHz, 500 mW ERP).
#define RADIO_FREQ_MHZ 869.525f
#define RADIO_TX_POWER_DBM 14
#define RADIO_SPREADING_FACTOR 9
#define RADIO_CODING_RATE 5        // 4/5
#define RADIO_BW_KHZ 125.0f
#define RADIO_PREAMBLE_LEN 8
#define RADIO_SYNC_WORD 0x12       // private network word (0x34 = LoRaWAN public)

// ------------------------------------------------------------------ timing
#define HEARTBEAT_S 900            // full sensor report every 15 minutes
#define POLL_S 0                   // 0 = off; e.g. 300 to poll the floats every 5 min
#define MIN_TX_INTERVAL_MS 15000   // caps the airtime if a float flaps

// ------------------------------------------------------------------- power
// The RAK4630 base board charges a 3.7 V Li-Po/Li-Ion cell on its battery
// input. Never fit a non-rechargeable cell: the charger would try to charge it.
#define LOW_BATT_MV 3600           // Li-Po: ~15-20 % left at 3.60 V at rest
#define VBAT_CAL 1.0f              // multimeter volts / reported volts; trims the divider
#define DEBUG_SERIAL 0             // 1 = Serial 115200 (bench only)

// ------------------------------------------------------------------ sensors
#define HAS_SHT31 1                // I2C temp/humidity SHT30/SHT31, address 0x44
#define HAS_DS18B20 0              // waterproof probe on DS18B20_PIN
#define DS18B20_PIN 14             // nRF52840 pin for 1-Wire (VERIFY on your base board)
#define DS18B20_CHANNEL kTempTank

// Bilge switches close to GND when wet (internal pull-ups, active low).
#define NUM_BILGE_FLOATS 2         // 0, 1 (low only) or 2 (low + high)
#define BILGE_LOW_PIN 13           // nRF52840 pin (VERIFY) — must wake the MCU
#define BILGE_HIGH_PIN 14          // nRF52840 pin (VERIFY)

// One external battery on the ADC pin through a divider (R_top/R_bottom).
#define HAS_ADC_VOLTAGE 0
#define ADC_VOLTAGE_CHANNEL kVbatServices
#define ADC_DIV_RATIO 10.0f
#define ADC_ENABLE_PIN 255         // 255 = not fitted

// Up to two INA219 (I2C, 0x40 and 0x41) measuring services / engine batteries.
#define HAS_INA219 0
#define INA219_COUNT 1
#define INA219_CH0 kVbatServices
#define INA219_CH1 kVbatEngine

// ============================================================ RAK4630 PINS
// ⚠️  VERIFY against the RAK4630 schematic / the WisBlock base-board pin map
//     before flashing. The values below are a starting point: the SX1262 is
//     wired to the nRF52840 over SPI on the RAK4630 core; confirm CS / DIO1 /
//     RESET / BUSY and the I2C / 1-Wire / GPIO pins on YOUR base board.
//     Sources: docs.rakwireless.com (RAK4630 + base board), WisBlock schematic.
#ifndef PIN_SX1262_CS
#define PIN_SX1262_CS   (-1)       // VERIFY: SX1262 NSS/CS  (nRF52840 GPIO)
#endif
#ifndef PIN_SX1262_DIO1
#define PIN_SX1262_DIO1 (-1)       // VERIFY: SX1262 DIO1    (nRF52840 GPIO)
#endif
#ifndef PIN_SX1262_RST
#define PIN_SX1262_RST  (-1)       // VERIFY: SX1262 RESET   (nRF52840 GPIO)
#endif
#ifndef PIN_SX1262_BUSY
#define PIN_SX1262_BUSY (-1)       // VERIFY: SX1262 BUSY    (nRF52840 GPIO)
#endif
// I2C (SHT30/SHT31 + INA219) on the WisBlock base-board I2C bus.
#ifndef PIN_WIRE_SDA
#define PIN_WIRE_SDA    (-1)       // VERIFY: SDA (default nRF52840 WisBlock I2C)
#endif
#ifndef PIN_WIRE_SCL
#define PIN_WIRE_SCL    (-1)       // VERIFY: SCL
#endif
// Sensor power rail (the WisBlock equivalent of the CubeCell "Vext"): enable
// only while reading so nothing but the MCU draws current while asleep.
#ifndef PIN_SENSOR_POWER
#define PIN_SENSOR_POWER (-1)      // VERIFY: base-board sensor/IO power enable
#endif
// Battery voltage ADC on the base board ( WisBlock VBAT divider ).
#ifndef PIN_VBAT_ADC
#define PIN_VBAT_ADC    A13        // VERIFY: base-board battery ADC (nRF52840 A13 typical)
#endif