#!/usr/bin/env bash
# Installs a project-local Arduino toolchain under <repo>/.toolchain so both
# firmwares can be compiled without touching the user's global Arduino setup.
# Everything here is removable with: rm -rf .toolchain
#
# Usage: firmware/tools/setup-toolchain.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TC="$ROOT/.toolchain"
BIN="$TC/bin"
ADATA="$TC/arduino/data"
AUSER="$TC/arduino/user"
ADL="$TC/arduino/downloads"
mkdir -p "$BIN" "$ADATA" "$AUSER/libraries" "$ADL"

export ARDUINO_DIRECTORIES_DATA="$ADATA"
export ARDUINO_DIRECTORIES_USER="$AUSER"
export ARDUINO_DIRECTORIES_DOWNLOADS="$ADL"

ARDUINO_CLI_VERSION="1.6.1"
ESP32_CORE_VERSION="2.0.17"
CUBECELL_CORE_VERSION="1.6.0"

ESP32_INDEX="https://espressif.github.io/arduino-esp32/package_esp32_index.json"
CUBECELL_INDEX="https://raw.githubusercontent.com/HelTecAutomation/CubeCell-Arduino/master/package/package_CubeCell_index.json"
CUBECELL_DL="https://resource.heltec.cn/download"

log() { printf '\n\033[1;34m[toolchain]\033[0m %s\n' "$*"; }

# Heltec's archives are wrapped in one extra directory; the package layout
# expects the content directly under <tool>/<version> and hardware/<arch>/<ver>.
flatten() {
  local dir="$1" only
  [[ -d "$dir" ]] || return 0
  only="$(ls -A "$dir")"
  if [[ "$(printf '%s\n' "$only" | wc -l | tr -d ' ') -eq 1 && -d "$dir/$only" ]]; then
    mv "$dir/$only" "$dir.tmp"
    rmdir "$dir"
    mv "$dir.tmp" "$dir"
  fi
}

# ---------------------------------------------------------------- arduino-cli
if [[ -x "$BIN/arduino-cli" ]]; then
  log "arduino-cli already present"
else
  OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
  ARCH="$(uname -m)"
  case "$OS/$ARCH" in
    darwin/arm64) CLI_OS="macOS"; CLI_ARCH="ARM64" ;;
    darwin/x86_64) CLI_OS="macOS"; CLI_ARCH="64bit" ;;
    linux/x86_64) CLI_OS="Linux"; CLI_ARCH="64bit" ;;
    linux/aarch64) CLI_OS="Linuxarm64"; CLI_ARCH="" ;;
    *) echo "Unsupported host $OS/$ARCH" >&2; exit 1 ;;
  esac
  if [[ -n "$CLI_ARCH" ]]; then
    ASSET="arduino-cli_${ARDUINO_CLI_VERSION}_${CLI_OS}_${CLI_ARCH}.tar.gz"
  else
    ASSET="arduino-cli_${ARDUINO_CLI_VERSION}_${CLI_OS}.tar.gz"
  fi
  URL="https://github.com/arduino/arduino-cli/releases/download/v${ARDUINO_CLI_VERSION}/${ASSET}"
  log "downloading $URL"
  curl -fsSL --retry 3 "$URL" | tar -xz -C "$BIN"
  chmod +x "$BIN/arduino-cli"
fi
CLI="$BIN/arduino-cli"
"$CLI" version

# ---------------------------------------------------------------- ESP32 core
ALL_INDEXES="$ESP32_INDEX,$CUBECELL_INDEX"
"$CLI" core update-index --additional-urls "$ALL_INDEXES"
if "$CLI" core list | grep -q "esp32:esp32@$ESP32_CORE_VERSION"; then
  log "esp32 core $ESP32_CORE_VERSION already installed"
else
  log "installing esp32 core $ESP32_CORE_VERSION (several hundred MB)"
  "$CLI" core install "esp32:esp32@$ESP32_CORE_VERSION" --additional-urls "$ESP32_INDEX"
fi

# ------------------------------------------------------------- CubeCell core
# Heltec publishes macOS toolchain builds for x86_64 only. On Apple Silicon
# arduino-cli reports an arm64 host and cannot match them, so the platform and
# its tools are unpacked by hand into the package directory (they run under
# Rosetta 2).
PKG="$ADATA/packages/CubeCell"
if [[ -d "$PKG/hardware/CubeCell/$CUBECELL_CORE_VERSION" ]]; then
  log "CubeCell core $CUBECELL_CORE_VERSION already installed"
else
  log "installing CubeCell core $CUBECELL_CORE_VERSION (manual unpack)"
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  curl -fsSL --retry 3 -o "$TMP/core.zip" \
    "$CUBECELL_DL/ASR650x-Arduino-${CUBECELL_CORE_VERSION}-BoardManager.zip"
  mkdir -p "$PKG/hardware/CubeCell"
  mkdir -p "$PKG/hardware/CubeCell/$CUBECELL_CORE_VERSION" "$PKG/tools"
  unzip -q "$TMP/core.zip" -d "$PKG/hardware/CubeCell/$CUBECELL_CORE_VERSION"
  flatten "$PKG/hardware/CubeCell/$CUBECELL_CORE_VERSION"
  fetch_tool() { # name version url
    local dest="$PKG/tools/$1/$2"
    [[ -d "$dest" ]] && return 0
    mkdir -p "$dest"
    curl -fsSL --retry 3 "$3" | tar -xz -C "$dest"
    flatten "$dest"
  }
  fetch_tool gcc-arm-none-eabi 8-2019-q3 "$CUBECELL_DL/gcc-arm-none-eabi-8-2019-q3-update-macos.tar.gz"
  fetch_tool CubeCellelftool 0.0.1 "$CUBECELL_DL/CubeCellelftool-0.0.1-macos.tar.gz"
  fetch_tool CubeCellflash 0.0.1 "$CUBECELL_DL/CubeCellflash-0.0.1-macos.tar.gz"
  if [[ "$(uname -s)" == "Darwin" ]]; then
    # macOS blocks these unnotarized x86_64 tools under Rosetta (SIGKILL on
    # cc1plus). Ad-hoc signing plus clearing the quarantine flag, restricted to
    # this project's .toolchain folder, lets them run. Revert: rm -rf .toolchain
    log "ad-hoc signing CubeCell tools for Rosetta (macOS only)"
    while IFS= read -r -d '' f; do
      file "$f" | grep -q 'Mach-O' && codesign --force --sign - "$f" 2>/dev/null || true
    done < <(find "$PKG/tools" -type f -print0)
    xattr -dr com.apple.quarantine "$PKG/tools" 2>/dev/null || true
  fi
fi
"$CLI" core list --additional-urls "$ALL_INDEXES"

# ----------------------------------------------------------------- libraries
install_lib() { # name[@version]
  local dir="${1%%@*}"
  if [[ -d "$AUSER/libraries/$dir" ]]; then
    log "library $dir already installed"
  else
    "$CLI" lib install "$1"
  fi
}
# Pins: RadioLib 8.0 changed the begin()/IRQ API; Adafruit BusIO 1.17 does not
# compile against ESP32 core 2.0.x. Install BusIO first so dependents keep it.
install_lib "RadioLib@7.8.1"
install_lib "Adafruit BusIO@1.16.3"
install_lib "TinyGPSPlus@1.0.3"
install_lib "Adafruit SHT31 Library@2.2.2"
install_lib "Adafruit INA219@1.2.3"
install_lib "Adafruit LIS3DH@1.3.0"
install_lib "Adafruit Unified Sensor@1.1.14"

log "done. Toolchain lives in $TC (not committed to git)"
