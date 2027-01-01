# Firmware nodo — RAK WisBlock RAK4630 (nRF52840 + SX1262)

Porting del firmware nodo da **Heltec CubeCell HTCC-AB01** (`firmware/node/`) al
**RAK WisBlock RAK4630**, per usare componenti **ampiamente disponibili** in
produzione (vedi `docs/BOM-PRODUZIONE.md`).

## Cosa è cambiato / cosa no

| Layer | CubeCell (prima) | RAK4630 (ora) |
|---|---|---|
| Protocollo TLV | `boatmon_protocol.h` | **invariato** (symlink a `../../protocol/`) |
| Logica sensori | SHT31, INA219, DS18B20, float | **portata identica** (stessi lib, cambia il pin) |
| Radio LoRa | `LoRaWan_APP.h` `Radio.*` | **RadioLib** `SX1262` |
| Deep sleep | `lowPowerHandler()` / `TimerEvent_t` | **nRF52 sleep** + RTC wake ⚠️ |
| Power sensori | `Vext` (active-low) | pin enable della base board ⚠️ |
| Batteria | `getBatteryVoltage()` | ADC VBAT della base board ⚠️ |
| Build | CubeCell core | **Arduino Core for nRF52** + RadioLib |

## Setup (PlatformIO OR Arduino IDE)

1. **Board**: "RAK4630" OR "nRF52840" (Arduino Core for nRF52 — core RAK/OR
   Adafruit nRF52). In PlatformIO: `board = rak4630` OR `generic_nrf52840`.
2. **Librerie**:
   - **RadioLib** (jgromes/RadioLib) ≥ 6.x — supporta SX1262 su nRF52.
   - **Adafruit SHT31** (per SHT30/SHT31) OR una lib SHT3x generica.
   - **Adafruit INA219** (se `HAS_INA219 1`).
   - **OneWire** (se `HAS_DS18B20 1`).
3. **`boatmon_protocol.h`**: già in symlink (`boatmon_protocol.h -> ../../protocol/boatmon_protocol.h`).

## ⚠️ DA VERIFICARE sull'hardware prima di flashare

Il firmware è **strutturalmente completo** ma i dettagli hardware **devono essere
confermati sullo schema RAK4630 / base board** (non verificabili senza il board):

1. **Pin SX1262** (`config.h`): `PIN_SX1262_CS / _DIO1 / _RST / _BUSY` → sono a
   `(-1)` (placeholder). Metti i GPIO giusti dallo **schema RAK4630 / WisBlock**.
2. **Pin I2C** (`PIN_WIRE_SDA / _SCL`): il bus I2C della base board WisBlock.
3. **Pin 1-Wire / GPIO float** (`DS18B20_PIN`, `BILGE_LOW_PIN`, `BILGE_HIGH_PIN`).
4. **Power sensori** (`PIN_SENSOR_POWER`): abilitazione + **polarità** (la base
   board could enable the IO rail differently from the CubeCell `Vext`).
5. **ADC batteria** (`PIN_VBAT_ADC` + il rapporto partitore + il riferimento ADC)
   in `readBatteryMv()`.
6. **Deep sleep + RTC wake** (`enterDeepSleep()` + il wake in `loop()`): usa le
   API di power management nRF52840 del tuo core (OR il framework RAK WisBlock,
   che espone helper per il sleep + la carica batteria).
7. **RadioLib `begin()`/`send()`**: l'API esatta dipende dalla versione di
   RadioLib (6.x/7.x) — ajusta `radio.begin()` / `radio.startTransmit()` /
   `radio.handle()` se necessario.

## Build

```bash
# PlatformIO (consigliato)
pio run -e rak4630          # aggiungi environment in platformio.ini
# OR Arduino IDE: seleziona la board RAK4630/nRF52840 + compila
```

## Note

- Il **protocollo** (`protocol/boatmon_protocol.h`) è **identico** a quello del
  gateway → i packet inviati sono gli stessi del nodo CubeCell (il server non
  cambia).
- La **logica** (wake heartbeat / wake da galleggiante / debounce / debounce TX /
  capabilité every 64°) è **identica** a `firmware/node/node.ino`.
- Quando confermi i pin + il board esatto, questo firmware va **compilato +
  testato al banco** (sleep in µA, wake, TX LoRa, range) prima della produzione.