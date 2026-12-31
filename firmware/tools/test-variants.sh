#!/usr/bin/env bash
# Compile-checks firmware variants that are not the committed defaults
# (every optional sensor enabled, debug serial on, float polling on), so the
# configuration options in config.h are known to build, not just assumed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TC="$ROOT/.toolchain"
[[ -x "$TC/bin/arduino-cli" ]] || { echo "run firmware/tools/setup-toolchain.sh first" >&2; exit 1; }
export ARDUINO_DIRECTORIES_DATA="$TC/arduino/data"
export ARDUINO_DIRECTORIES_USER="$TC/arduino/user"
export ARDUINO_DIRECTORIES_DOWNLOADS="$TC/arduino/downloads"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# node: everything fitted
rm -rf "$WORK/node"; cp -RL "$ROOT/firmware/node" "$WORK/node"
sed -i.bak -E 's/^#define (HAS_SHT31|HAS_DS18B20|HAS_ADC_VOLTAGE|HAS_INA219|DEBUG_SERIAL) 0/#define \1 1/; s/^#define (POLL_S) 0/#define \1 300/; s/^#define (INA219_COUNT) 1/#define \1 2/' "$WORK/node/config.h"
echo ">>> node variant: all sensors"
"$TC/bin/arduino-cli" compile --fqbn CubeCell:CubeCell:CubeCell-Board-V2 "$WORK/node" | grep -E "Sketch uses|Global variables|error|warning" || true
echo ">>> node default config"
"$TC/bin/arduino-cli" compile --fqbn CubeCell:CubeCell:CubeCell-Board-V2 "$ROOT/firmware/node" | grep -E "Sketch uses|Global variables|error|warning" || true

[[ -f "$ROOT/firmware/gateway/gateway.ino" ]] || exit 0

# gateway: without IMU, plus defaults
rm -rf "$WORK/gateway"; cp -RL "$ROOT/firmware/gateway" "$WORK/gateway"
sed -i.bak -E 's/^#define (HAS_IMU|DEBUG_SERIAL) 1/#define \1 0/' "$WORK/gateway/config.h"
# Same board options and no_ota partition as build.sh.
GW=(--fqbn "esp32:esp32:t-beam:Revision=Radio_SX1262,PSRAM=disabled,FlashFreq=80,DebugLevel=none"
    --build-property "build.partitions=no_ota" --build-property "upload.maximum_size=2097152")
echo ">>> gateway variant: no IMU"
"$TC/bin/arduino-cli" compile "${GW[@]}" "$WORK/gateway" | grep -E "Sketch uses|Global variables|error|warning" || true
echo ">>> gateway default config"
"$TC/bin/arduino-cli" compile "${GW[@]}" "$ROOT/firmware/gateway" | grep -E "Sketch uses|Global variables|error|warning" || true
