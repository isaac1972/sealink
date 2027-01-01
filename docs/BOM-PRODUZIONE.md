# 🏭 BOM di produzione — sealink (componenti ampiamente disponibili)

> **Obiettivo:** per la produzione in serie usare **solo componenti ampiamente disponibili e facilmente identificabili** (distributori Digi-Key / Mouser / Robot-Italy / TME / store ufficiali). via da prodotti obsoleti, dismessi o "nicchia" (Adafruit STEMMA, Heltec CubeCell, connettori specifici).
>
> **Levata a disposizione:** firmware e scatole 3D possono essere **riscritti/rigenerati** → non siamo vincolati ai board attuali.
>
> **Legenda disponibilità:** 🟢 ampio e identificabile · 🟡 disponibile MA con riserva (revisione/brand/connettore) · 🔴 obsoleto/dismesso → **sostituire**.
>
> Versione: audit del 2027-01-01. I prezzi sono indicativi IVA inclusa.

---

## ⭐ Le 5 modifiche critiche (sintesi)

| # | Oggi (problema) | Disponibilità | Sostituto di produzione |
|---|---|---|---|
| 1 | **Heltec HTCC-AB01 V2** (nodo) | 🔴 **dismessa** | **Rak Wireless WisBlock RAK4630** (nRF52840+SX1262) ← consigliato · OR Seeed T1000-E · OR PCB custom |
| 2 | **Sensori Adafruit STEMMA QT** (SHT31-D, INA219, LIS3DH) | 🟡 connettore Adafruit + spedizione EU | **break-out I2C standard** (SHT30/SHT31, INA219, LIS2DW12/LSM6DS3) da Digi-Key/Mouser/Robot-Italy |
| 3 | **Batteria JST SH1.25** (specifico HTCC-AB01) | 🟡 connettore di nicchia | **JST-PH 2.0 mm** standard OR **saldatura diretta** dei fili batteria |
| 4 | **Cavi Qwiic / STEMMA QT** | 🟡 Adafruit-specific | **saldatura diretta** dei sensori sulla base board OR cavetti JST SH 4-pin standard |
| 5 | **LilyGO T-Beam "V1.2"** + PMU AXP2101/IP5306 | 🟡 revisioni confuse | **LilyGO T-Beam V1.1 (AXP2101)** ben documentata OR board ESP32-LoRa standard |

**Tutto il resto** (cavi, pressacavi, viti, filamento, antenna, 18650, buck, DS18B20, galleggianti, passivi, attrezzi) è 🟢 **già ampiamente disponibile** → non cambia.

---

## 📋 Audit completo per sezione

### 1. Gateway (1 pezzo)

| Voce | Oggi | Disp. | Sostituto / nota produzione |
|---|---|---|---|
| Board LoRa+GPS | LilyGO T-Beam V1.2 SX1262 868 | 🟡 | **T-Beam V1.1 (AXP2101)** ben documentata, oppure una **ESP32-LoRa standard** con codice prodotto stabile. Il gateway è **alimentato a 12 V** → i consumi non sono critici (l'ESP32 va bene qui). |
| Cella 18650 | 18650 3,6V 2600-3400 mAh con PCB, flat/button top | 🟢 | invariato — ampiamente disponibile (Mouser/Digi-Key/Amazon). Marchi: Panasonic/LG/Samsung OR proteggete Chinese (KeepPower, EBL). |
| Buck 12/24V→5V | LM2596HV 60V | 🟢 | invariato — modulo comune (LM2596HV / XL7015 80V). |
| Pigtail USB-C 90° | USB-C maschio 90° a saldare 4 pin | 🟢 | invariato — OR simply cut a USB-C cable. |
| Accelerometro (tilt) | Adafruit LIS3DH (prod.2809) | 🟡 | **LIS3DH è un pezzo ST un po' datato** → per produzione usa un accel I2C corrente: **LSM6DS3TR-C** OR **LIS2DW12TR** OR **IIS3DWB** (tutti Digi-Key/Mouser, ~€3-5). Qualsiasi accel I2C va per il tilt. |
| Pigtail IPEX→SMA | u.FL→SMA femmina dado+rondella RG178 | 🟢 | invariato — comune (Mouser/Digi-Key/AliExpress). |
| Antenna LoRa 868 gw | 868MHz SMA maschio gomma 8-10cm | 🟢 | invariato — comune (Robot-Italy/TME/Amazon). |
| Antenna GPS attiva | GPS/GNSS attiva SMA 28dB cavo 3-5m | 🟢 | invariato — comune. |
| Cavetti Dupont | F-F 200mm | 🟢 | invariato. |
| Pressacavo PG9 | Nylon IP68 PG9 | 🟢 | invariato. |

### 2. Nodi (3 pezzi) — **la parte da rifare**

| Voce | Oggi | Disp. | Sostituto / nota produzione |
|---|---|---|---|
| **Board nodo** | Heltec HTCC-AB01 V2 (ASR6502+SX1262, 868) | 🔴 **dismessa** | **Rak Wireless WisBlock**: Core **RAK4630** (nRF52840 + SX1262) + base board IO (es. RAK19007/RAK19003) + antenna IPEX. Produzione-friendly, disponibile (Rak Store / Digi-Key / Mouser, ~€25-30), **deep sleep ~1-2 µA** (batteria 1 anno OK), modulare → case facile. OR **Seeed T1000-E** (nRF52810+SX1262, compatto, ~€20). OR **PCB custom** (STM32WLE5 OR nRF52810 + SX1262) = integrazione massima, più lavoro. |
| Batteria nodo | Li-Po 1S 803040 1000 mAh (40×30×8) | 🟡 | la cella Li-Po 803040 è disponibile, MA il **connettore JST SH1.25 è specifico HTCC-AB01** → col nuovo board usa **JST-PH 2.0 mm** standard OR **saldatura diretta** dei fili. |
| Antenna LoRa 868 nodo | 868MHz SMA maschio gomma 5-8cm | 🟢 | invariato. |
| Pigtail IPEX→SMA (nodi) | u.FL→SMA | 🟢 | invariato (il RAK4630 ha IPEX). |
| **Temp/umidità** | Adafruit SHT31-D STEMMA QT (prod.2857) | 🟡 | **break-out SHT30/SHT31 I2C standard** ( Sensiron SHT3x + breakout generico, OR sensore WisBlock SHT3x). Digi-Key/Mouser/Robot-Italy ~€5-8. Niente Adafruit. |
| **Sensore corrente** | Adafruit INA219 STEMMA QT (prod.904) | 🟡 | **break-out INA219 generico** (chip comune, breakout ~€2-3 Amazon/AliExpress; OR chip INA219 + board da Digi-Key/Mouser). Niente Adafruit. |
| Sonda DS18B20 stagna | DS18B20 waterproof Ø6×50mm | 🟢 | invariato — molto comune. |
| Galleggianti sentina | 2 fili, senza mercurio, ignition-protected, chiude a massa | 🟢 | invariato — **standard nautico** (Rule-A-Matic 35A, Seaflo, Whale, Albin Pump) disponibili nei negozi nautici (Oltrevela/Voltreco) + Amazon. |
| Millefori | protoboard 10×15cm | 🟢 | invariato (col WisBlock serve poco: la base board ha già i pad). |
| Pin header 2,54 | maschi + femmine | 🟢 | invariato. |
| Filo ponticelli | AWG 26-28 Kynar | 🟢 | invariato. |
| Resistenze 4,7 kΩ | 4,7k 1/4W (pull-up 1-Wire) | 🟢 | invariato. |
| **Cavi Qwiic / STEMMA QT** | JST SH 1,0mm 4 poli | 🟡 | **saldatura diretta** dei sensori sulla base board (più affidabile in produzione) OR cavetti **JST SH 4-pin standard**. Niente Adafruit Qwiic. |
| **Cavo JST SH1.25 2 poli** | pigtail batteria | 🟡 | specifico HTCC-AB01 → **elimina** (usa JST-PH 2.0 OR saldatura). |

### 3. Cablaggio, protezioni, fissaggi — 🟢 tutto ampio

Cavo marino stagnato (2×0,5 / 3×0,5 / 2×0,75), portafusibili stagni, fusibili 5×20, pressacavi IP68 assortiti (PG5/PG7/PG9), cordoncino silicone Ø2, viti inox M2/M3, fascette nylon, biadesivo schiuma, guaina termorestringente con colla, grasso silicone dielettrico, silica gel, sigillante neutro marino, nastro alluminio+isolante → **tutti 🟢** (standard nautico/elettrico, disponibili Oltrevela/Voltreco/Amazon/Robot-Italy). **Nessun cambio.**

> ⚠️ Nota pressacavi: i **PG5** non si trovano nei negozi europei → usa il **metrico M10** (stesso foro 10,5, filetto ≥7mm) OR ordina dalla Cina. Il resto (PG7/PG9) è ampio.

### 4. Stampa 3D — 🟢 ampio

PETG 1,75mm 1kg (~€22) · TPU 1,75mm 100g (opzionale) → **🟢** invariato (comune, Prusament/Polymaker/E3D/Digi-Key/Mouser). Le scatole si **rigenerano** da `case/generate_cases.py` per il nuovo board.

### 5. Attrezzi (una tantum) — 🟢 ampio

Multimetro µA (UNI-T UT61E / Brymen BM235), stazione saldatura (Pinecil/TS101), pistola termica, spelafili (Engineer PA-06), crimapressa+capicorda, calibro, punte elicoidali, cavi USB-C dati, alimentatore banco 12V, resistenza di carico → **🟢** tutti disponibili. **Nessun cambio.**

### 6. Server e opzioni

VPS (Hetzner/Contabo/DigitalOcean) 🟢 · Dominio 🟢 · Router 4G "saponetta" (Teltonika RUT241 / Huawei E5577) 🟢 · SIM IoT/M2M 🟢 · Pannello solare nodo (opt) 🟢 · OLED SSD1306 (opt) 🟢 → **🟢** nessuno è un problema di disponibilità.

---

## ✅ BOM di produzione consigliato (sintesi finale)

### Gateway (1)
- **LilyGO T-Beam V1.1 (AXP2101) SX1262 868** (OR ESP32-LoRa standard con codice stabile) — revisioneSpecificata
- Cella 18650 protetta · Buck LM2596HV 60V · Pigtail USB-C 90° · **Accel I2C LSM6DS3TR-C OR LIS2DW12** (invece LIS3DH) · 2× pigtail IPEX→SMA · antenna LoRa 868 · antenna GPS attiva 28dB · Dupont · pressacavo PG9

### Nodi (3) — **board nuovo**
- **Rak WisBlock: Core RAK4630 (nRF52840+SX1262) + base board IO** (OR Seeed T1000-E OR PCB custom)
- Batteria Li-Po 803040 1000 mAh con **JST-PH 2.0** (OR saldatura diretta)
- Antenna LoRa 868 + pigtail IPEX→SMA
- **Sensore SHT30/SHT31 I2C standard** (invece Adafruit SHT31-D)
- **Break-out INA219 generico** (invece Adafruit INA219)
- Sonda DS18B20 stagna · 2× gallegianti sentina ignition-protected
- Millefori/pin/filo/resistenze 4,7k · **saldatura diretta** sensori (niente Qwiic)

### Cablaggio/protezioni/fissaggi/stampa 3D/attrezzi/server
→ **invariati** (tutti 🟢 ampiamente disponibili).

---

## 🔧 Cosa cambia nel progetto (lavoro tecnico)

1. **Firmware nodo** → riscrittura per **nRF52840** (Rak WisBlock) con **RadioLib SX1262**:
   - il **protocollo TLV** (`protocol/boatmon_protocol.h`) + la **logica sensori** (I2C SHT3x/INA219, 1-Wire DS18B20, GPIO galleggianti) sono **portabili** (stessa logica, cambia il core).
   - da rifare: init MCU, deep sleep nRF52 (~1-2 µA), gestione batteria/charging del RAK4630, mappa pin del board.
2. **Case** → `case/generate_cases.py` è **parametrico** → metto le nuove quote/mount del RAK4630 + base board → rigenero gli STL (nodo base/coperchio/testina SHT3x).
3. **Firmware gateway** → quasi invariato (T-Beam resta ESP32); cambio solo la libreria accel (LSM6DS3/LIS2DW12 invece di LIS3DH).
4. **BOM/lista spesa** → aggiorno `docs/SPESA-LISTA.md` + `SPESA-FASE1.html` con i sostituti.

---

## ❓ Decisioni pendenti (per proceedere)

1. **Board nodo**: **Rak WisBlock RAK4630** (modulare, consigliato) · OR **Seeed T1000-E** (compatto) · OR **PCB custom** (STM32WLE5/nRF52+SX1262, produzione vera, più lavoro)?
2. **Gateway**: tieni **T-Beam V1.1** OR passi a un **ESP32-LoRa standard** con codice stabile?
3. Confermi l'audit → allora: **riscrivo il firmware nodo** + **rigenero i case** + **aggiorno la lista spesa**.

---

*Riferimenti: `docs/SPESA-LISTA.md` (BOM originale) · `docs/CABLAGGIO.md` (pinout) · `docs/ASSEMBLAGGIO.md` (procedura) · `case/README.md` + `case/QUOTATURA.md` (scatole) · `protocol/boatmon_protocol.h` (protocollo).*