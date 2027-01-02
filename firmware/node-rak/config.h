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
// CONFIRMED from the RAK4630 datasheet
// (docs.rakwireless.com/product-categories/wisduo/rak4630-module/datasheet)
// + the "Interface Access" guide. Pin format: nRF52840 P-name with the dot
// replaced by an underscore (P1.10 -> P1_10), per the RAKwireless convention.
//
// SX1262 (wired to the nRF52840 INSIDE the RAK4630 core — fixed, not on the
// base board):  NSS/CS=P1.10  DIO1=P1.15  NRESET=P1.06  BUSY=P1.14
//   (SCK=P1.11  MOSI=P1.12  MISO=P1.13;  DIO2->antenna switch, DIO3->TCXO,
//    use the SX1262 DCDC regulator, not the LDO)
// I2C (RAK4630 main bus, broken out by the WisBlock base board): SDA=P0.13 SCL=P0.14
//   (2nd bus I2C_2: SDA=P0.24 SCL=P0.25)
//
// ⚠️ Base-board-dependent (RAK19007 / your WisBlock base) — VERIFY on hardware:
//   sensor-power rail, VBAT ADC, 1-Wire (DS18B20), bilge-float GPIOs.
//   WisBlock base connector: I2C1=pin19/20, AIN0/1=pin21/22, IO1..IO6=pin29/30/31/32/37/38.
#ifndef PIN_SX1262_CS
#define PIN_SX1262_CS   P1_10      // SX1262 NSS/CS  (datasheet P1.10)
#endif
#ifndef PIN_SX1262_DIO1
#define PIN_SX1262_DIO1 P1_15      // SX1262 DIO1    (datasheet P1.15)
#endif
#ifndef PIN_SX1262_RST
#define PIN_SX1262_RST  P1_06      // SX1262 NRESET  (datasheet P1.06)
#endif
#ifndef PIN_SX1262_BUSY
#define PIN_SX1262_BUSY P1_14      // SX1262 BUSY    (datasheet P1.14)
#endif
// I2C (SHT30/SHT31 + INA219) on the RAK4630 main I2C bus.
#ifndef PIN_WIRE_SDA
#define PIN_WIRE_SDA    P0_13      // I2C SDA (datasheet P0.13/I2C_SDA)
#endif
#ifndef PIN_WIRE_SCL
#define PIN_WIRE_SCL    P0_14      // I2C SCL (datasheet P0.14/I2C_SCL)
#endif
// Sensor power rail (the WisBlock equivalent of the CubeCell "Vext"): enable
// only while reading so nothing but the MCU draws current while asleep.
// ⚠️ VERIFY: your WisBlock base board may not have a switched sensor rail; if the
//   sensors sit on an always-on 3V3 you may need a base-board IO to gate them.
#ifndef PIN_SENSOR_POWER
#define PIN_SENSOR_POWER (-1)      // VERIFY: base-board sensor/IO power enable
#endif
// Battery voltage ADC on the base board (WisBlock VBAT divider).
// ⚠️ VERIFY: RAK4630 ADC inputs are AIN2=P0.04, AIN3=P0.05, AIN7=P0.31; the base
//   board routes VBAT to one of the WisBlock AIN0/AIN1 (connector pin 21/22).
#ifndef PIN_VBAT_ADC
#define PIN_VBAT_ADC    P0_04      // VERIFY: base-board battery ADC (candidate AIN2)
#endif