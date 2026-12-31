#pragma once
// Gateway configuration. The secrets live in gateway-secret.h (copy
// gateway-secret.example.h). Radio settings must match firmware/node/config.h.

#include "boatmon_protocol.h"

#include "gateway-secret.h"  // WIFI_SSID, WIFI_PASSWORD, SERVER_URL, GATEWAY_TOKEN

#define FIRMWARE_VERSION "gw-1.0.0"

// ------------------------------------------------------------------- radio
#define RADIO_FREQ_MHZ 869.525f
#define RADIO_BANDWIDTH_KHZ 125.0f
#define RADIO_SPREADING_FACTOR 9
#define RADIO_CODING_RATE 5  // RadioLib: 5 = 4/5
#define RADIO_SYNC_WORD 0x12
#define RADIO_PREAMBLE_LEN 8

// ------------------------------------------------------- LilyGO T-Beam V1.2
#define PIN_LORA_CS 18
#define PIN_LORA_DIO1 33
#define PIN_LORA_RST 23
#define PIN_LORA_BUSY 32
#define PIN_GPS_RX 34  // ESP32 receives GPS TX here
#define PIN_GPS_TX 12
#define GPS_BAUD 9600  // u-blox NEO-6M/8M default
#define PIN_I2C_SDA 21
#define PIN_I2C_SCL 22
#define PIN_LED 4  // active low
#define IP5306_ADDR 0x75
#define LIS3DH_ADDR 0x18

// ------------------------------------------------------------------ timing
// Routine batches every 5 minutes; EVENT/ALARM packets are sent at once.
// Kept just under the server's keep-alive so the TLS connection is reused.
#define UPLINK_INTERVAL_S 300
#define WIFI_RETRY_S 30
#define HTTP_TIMEOUT_MS 15000
#define NTP_POOL "pool.ntp.org"
#define GW_TELEMETRY_S 300  // the gateway's own GPS/IMU/battery entry
#define IMU_SAMPLE_MS 1000

// ------------------------------------------------------------------ alarms
// A tilt entry (kFlagTilt) goes out when roll or pitch departs from the
// baseline recorded at boot by more than the threshold for the debounce time.
#define TILT_THRESHOLD_DEG 5.0f
#define TILT_DEBOUNCE_S 10

// ----------------------------------------------------------------- storage
#define BACKLOG_PATH "/backlog.bin"
#define BACKLOG_MAX_BYTES (1024 * 1536)  // ~23 000 entries, days of offline data
#define RAM_QUEUE_ENTRIES 256            // 256 x 64 B

// ------------------------------------------------------------------ options
#define HAS_GPS 1
#define HAS_IMU 1
#define DEBUG_SERIAL 0   // 1 = Serial 115200 with human-readable logs
#define TLS_INSECURE 0   // 1 = skip certificate verification (bench only!)

// Timestamps below this are treated as "clock not set" (2025-01-01 UTC).
#define MIN_VALID_EPOCH 1735689600UL
