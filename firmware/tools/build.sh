#!/usr/bin/env bash
# Compiles the node and/or gateway firmware with the project-local toolchain
# installed by setup-toolchain.sh. Nothing outside <repo>/.toolchain is touched.
#
# Usage: firmware/tools/build.sh [node|gateway|all] [--upload PORT] [--board FQBN]
#   --board selects the node board definition: CubeCell-Board-V2 (HTCC-AB01 V2,
#   USB-C, the default) or CubeCell-Board (first revision, micro-USB). The two
#   wire the battery/ADC inputs to different pins, so a mismatch shows up as a
#   wrong battery voltage, not as a compile error.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TC="$ROOT/.toolchain"
[[ -x "$TC/bin/arduino-cli" ]] || { echo "run firmware/tools/setup-toolchain.sh first" >&2; exit 1; }

export ARDUINO_DIRECTORIES_DATA="$TC/arduino/data"
export ARDUINO_DIRECTORIES_USER="$TC/arduino/user"
export ARDUINO_DIRECTORIES_DOWNLOADS="$TC/arduino/downloads"
CLI="$TC/bin/arduino-cli"

TARGET="${1:-all}"
shift || true
UPLOAD_PORT=""
NODE_FQBN="CubeCell:CubeCell:CubeCell-Board-V2"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --upload) UPLOAD_PORT="$2"; shift 2 ;;
    --board)  NODE_FQBN="CubeCell:CubeCell:$2"; shift 2 ;;
    *) echo "unknown option: $1" >&2; exit 1 ;;
  esac
done

# The sketches include "boatmon_protocol.h", a symlink to the single copy in
# protocol/. Recreate it if a download dropped the link.
for d in node gateway; do
  [[ -e "$ROOT/firmware/$d/boatmon_protocol.h" ]] || ln -s ../../protocol/boatmon_protocol.h "$ROOT/firmware/$d/boatmon_protocol.h"
done

GATEWAY_FQBN="esp32:esp32:t-beam:Revision=Radio_SX1262,PSRAM=disabled,FlashFreq=80,DebugLevel=none"

build() { # name fqbn sketch
  echo ">>> compiling $1 ($2)"
  # shellcheck disable=SC2086
  if [[ -n "$UPLOAD_PORT" ]]; then
    "$CLI" compile --upload --port "$UPLOAD_PORT" --fqbn "$2" "$ROOT/firmware/$3"
  elif [[ "$3" == "gateway" ]]; then
    # The t-beam board definition has no partition menu: switch to no_ota here,
    # which gives a 2 MB app and a 2 MB LittleFS for the offline backlog.
    "$CLI" compile --warnings default --fqbn "$2" \
      --build-property "build.partitions=no_ota" --build-property "upload.maximum_size=2097152" \
      "$ROOT/firmware/$3"
  else
    "$CLI" compile --warnings default --fqbn "$2" "$ROOT/firmware/$3"
  fi
}

case "$TARGET" in
  node) build node "$NODE_FQBN" node ;;
  gateway) build gateway "$GATEWAY_FQBN" gateway ;;
  all) build node "$NODE_FQBN" node; build gateway "$GATEWAY_FQBN" gateway ;;
  *) echo "usage: $0 [node|gateway|all] [--upload PORT] [--board CubeCell-Board-V2|CubeCell-Board]" >&2; exit 1 ;;
esac
