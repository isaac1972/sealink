// Per-node configuration. Copy nothing: change the values for each physical
// node before flashing it. NODE_ID must be unique on the boat (1..254).
#pragma once

#include "boatmon_protocol.h"

// ---------------------------------------------------------------- identity
#define NODE_ID 2
#define NODE_NAME "Sentina + vano motore"

// ------------------------------------------------------------------- radio
// Must match firmware/gateway/config.h. 869.525 MHz sits in the 10 % duty-cycle
// European sub-band (869.400-869.650 MHz, 500 mW ERP), leaving plenty of room
// for unscheduled alarm packets on top of the heartbeat.
#define RADIO_FREQ_HZ 869525000UL
#define RADIO_TX_POWER_DBM 14
#define RADIO_SPREADING_FACTOR 9
#define RADIO_CODING_RATE 1      // 1 = 4/5
#define RADIO_PREAMBLE_LEN 8
#define RADIO_SYNC_WORD 0x12     // private network word (0x34 = LoRaWAN public)

// ------------------------------------------------------------------ timing
#define HEARTBEAT_S 900          // full sensor report every 15 minutes
#define POLL_S 0                 // 0 = off; e.g. 300 to poll the floats every 5 min
#define MIN_TX_INTERVAL_MS 15000 // caps the airtime if a float flaps

// ------------------------------------------------------------------- power
// The HTCC-AB01 battery input is a 3.7 V Li-Po/Li-Ion cell (3.5-4.2 V) on the
// SH1.25 socket, charged by the onboard manager when USB or VIN is present.
// Never fit a non-rechargeable cell there: the charger would try to charge it.
#define LOW_BATT_MV 3600         // Li-Po: ~15-20 % left at 3.60 V at rest -> months of warning
#define VBAT_CAL 1.0f            // multimeter volts / reported volts; trims the onboard divider
#define DEBUG_SERIAL 0           // 1 = Serial 115200 (adds ~1 mA, bench only)

// ----------------------------------------------------------------- sensors
#define HAS_SHT31 1              // I2C temp/humidity, address 0x44 (SDA/SCL pins)
#define HAS_DS18B20 0            // waterproof probe on DS18B20_PIN
#define DS18B20_PIN GPIO1
#define DS18B20_CHANNEL kTempTank

// Bilge switches close to GND when wet (internal pull-ups, active low).
// Both pins must sit in different PSoC4 wake groups to wake the MCU together:
// GPIO2 and GPIO3 do. See docs/CABLAGGIO.md.
#define NUM_BILGE_FLOATS 2       // 0, 1 (low only) or 2 (low + high)
#define BILGE_LOW_PIN GPIO2
#define BILGE_HIGH_PIN GPIO3

// One external battery on the ADC pin through a divider (R_top/R_bottom).
// 180k + 20k gives ratio 10 and a 33 V full scale; add 100 nF at the ADC pin.
#define HAS_ADC_VOLTAGE 0
#define ADC_VOLTAGE_CHANNEL kVbatServices
#define ADC_DIV_RATIO 10.0f
// Optional low-side MOSFET that connects the divider's bottom resistor to GND,
// so the divider draws nothing during deep sleep. 255 = not fitted.
#define ADC_ENABLE_PIN 255

// Up to two INA219 (I2C, 0x40 and 0x41) measuring services / engine batteries.
// They must be powered from the switched VEXT pad so they are off in sleep
// (VDD/3V3 is always on).
#define HAS_INA219 0
#define INA219_COUNT 1
#define INA219_CH0 kVbatServices
#define INA219_CH1 kVbatEngine
