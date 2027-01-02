# Cablaggio e montaggio

> **⚠️ Gen 2027 (RAK4630).** Il cablaggio qui sotto è per la **generazione HTCC-AB01 / T-Beam V1.2**. Per il nodo RAK4630 (WisBlock) i pin sono in `firmware/node-rak/config.h` (SX1262 `P1_10`/`P1_15`/`P1_06`/`P1_14`, I2C `P0_13`/`P0_14`, confermati dal datasheet) + base board RAK19007 (connettore 40 pin: I2C1 pin 19/20, AIN0/1 pin 21/22, IO1–IO6 pin 29/30/31/32/37/38). Sensori breakout I2C standard (SHT30/SHT31, INA219) con saldatura diretta, non STEMMA QT/Qwiic. BOM: `docs/BOM-PRODUZIONE.md`.

Correzioni al piano iniziale, verificate sui documenti ufficiali (Heltec `CubeCell-Arduino` e datasheet HTCC-AB01 V2 Rev 1.1, LilyGO `utilities.h` e modello STEP del T-Beam):

1. **T-Beam V1.2**: il pin **BUSY** dell'SX1262 è il **GPIO 32** (non 26; il 26 è DIO0 dei moduli SX127x). Il firmware usa CS 18, DIO1 33, RST 23, BUSY 32.
2. **HTCC-AB01** ha **un solo ingresso ADC esterno** (`ADC`, P2_1 sulla V2). Per misurare **due** batterie (servizi + motore) da uno stesso nodo servono due INA219 su I2C, non due partitori.
3. **Alimentazione sensori dal pad `VEXT`**, non da `VDD`: `VDD` è sempre attivo, `VEXT` è commutato dal firmware e si spegne nel sonno.
4. **Batteria del nodo: Li-Po 3,7 V** sul connettore SH1.25 (ingresso del gestore di carica), non celle non ricaricabili.
5. La revisione **V2** della HTCC-AB01 (USB-C, 40,64 × 22,86 mm) è quella per cui sono fatti firmware (`CubeCell-Board-V2`) e contenitori stampati (`case/`).

Tutte le connessioni a bassa tensione (sensori) sono fatte con cavo schermato/multifilare dentro la scatola; quelle che escono dalla scatola (galleggianti, sonda, testine, batterie, alimentazione) usano cavo marino stagnato 0,5–0,75 mm² e pressacavi IP68 con filetto da 10 mm (PG5 sonde e testine, PG7 galleggianti e cavo batterie, PG9 alimentazione gateway). I contenitori, le quote e la procedura passo-passo sono in `case/README.md`, `case/QUOTATURA.md` e `docs/ASSEMBLAGGIO.md`.

---

## 1. Nodo sensori — Heltec CubeCell HTCC-AB01 **V2** (definizione `CubeCell-Board-V2`)

Pinout del core (`variants/CubeCell-Board-V2/pins_arduino.h`; sulla prima revisione `ADC` è P2_3 invece di P2_1 e la batteria si legge da un pin diverso, da qui l'opzione `--board`):

| Etichetta | Porta PSoC4 | Uso nel firmware | Note |
|---|---|---|---|
| `GPIO0` | P0_2 | `ADC_ENABLE_PIN` (MOSFET del partitore) | libero se `HAS_ADC_VOLTAGE 0` |
| `GPIO1` | P6_1 | `DS18B20_PIN` | 1-Wire, pull-up 4,7 kΩ verso `VEXT` |
| `GPIO2` | P6_2 | `BILGE_LOW_PIN` | risveglio da deep sleep (gruppo 12) |
| `GPIO3` | P6_4 | `BILGE_HIGH_PIN` | risveglio da deep sleep (gruppo 13) |
| `GPIO4` | P0_7 | **non usare** | è il LED RGB di bordo |
| `GPIO5` | P0_6 | libero | |
| `GPIO6` | P3_2 | abilita l'uscita `VEXT` (gestito dal firmware) | LOW = `VEXT` a 3,3 V, HIGH = spenta |
| `GPIO7` | P3_3 | `VBAT_ADC_CTL` / USER_KEY | gestito dal core per leggere la batteria |
| `SDA` / `SCL` | P0_1 / P0_0 | SHT31, INA219 | I2C |
| `ADC` | P2_1 | partitore esterno (opzionale) | 0–3,3 V, `analogReadmV()` restituisce mV |
| `VEXT` (Ve) | P3_2 | **alimenta i sensori qui** | uscita 3,3 V commutata da GPIO6: spenta durante il sonno |
| `VDD` / `3V3` | — | sempre attivo | **mai** per i sensori: resterebbero accesi nel sonno (un INA219 da solo ~1 mA) |

### 1.1 SHT31 (temperatura / umidità)

| SHT31 | HTCC-AB01 |
|---|---|
| VDD | `VEXT` |
| GND | `GND` |
| SDA | `SDA` |
| SCL | `SCL` |
| ADDR | non collegato (indirizzo 0x44) |

Le pull-up I2C del modulo SHT31 vanno al suo VDD, quindi si spengono insieme al rail. Se aggiungi pull-up esterne, collegalo a `VEXT`, mai a `VDD`/`3V3`.

Nel progetto la SHT31 sta nella **testina ventilata esterna** (`case/stl/sht31_testina_*`) e arriva al nodo con un cavo Qwiic che passa dal pressacavo PG5 con etichetta `4` (sul retro della millefori si salda su una barra di 4 pin: vedi §1.6).

### 1.2 DS18B20 sonda stagna (serbatoio acqua)

| DS18B20 | HTCC-AB01 |
|---|---|
| Rosso (VDD) | `VEXT` |
| Giallo/Verde (DQ) | `GPIO1` + resistenza 4,7 kΩ tra DQ e `VEXT` |
| Nero (GND) | `GND` |

Sonda a contatto con la parete del serbatoio (nastro alluminio + schiuma isolante sopra). Canale 0 «Serbatoio acqua» nel protocollo. Nel progetto il cavo della sonda entra dal pressacavo PG5 con etichetta `3` e si salda su tre fori liberi della millefori (§1.6).

### 1.3 Galleggianti sentina (2 livelli)

| Galleggiante | HTCC-AB01 |
|---|---|
| Contatto comune | `GND` |
| Contatto basso | `GPIO2` (pull-up interna, chiuso = bagnato) |
| Contatto alto | `GPIO3` (pull-up interna, chiuso = bagnato) |

Perché proprio GPIO2 e GPIO3: il PSoC4 può svegliarsi dal deep sleep da un solo GPIO per "gruppo" di porte (esempi Heltec `LowPower_WakeUpByGPIO`); GPIO2 e GPIO3 appartengono a gruppi diversi, quindi entrambi possono svegliare il nodo contemporaneamente. **Da verificare a banco**: se il risveglio da GPIO2/3 non funzionasse sulla tua revisione, imposta `POLL_S 300` in `config.h` — il nodo si sveglia ogni 5 minuti, legge i galleggianti e invia solo se sono cambiati.

Cablaggio: cavo bipolare stagnato dal galleggiante al nodo (pressacavi PG7, etichette `1` = livello basso e `2` = livello alto), saldature con guaina termorestringente con colla, nessun PCB scoperto vicino alla sentina. I galleggianti vanno scelti **senza mercurio e protetti per il vano motore** («ignition protected").

### 1.4 Batterie barca (servizi + motore): due INA219

L'HTCC-AB01 ha un solo ADC, quindi il nodo "Batterie" usa due INA219 su I2C (indirizzi 0x40 e 0x41, ponticello A0 chiuso sul secondo) alimentati da `VEXT`, avvitati sui due piedistalli del contenitore. Il cavo tripolare stagnato entra dal pressacavo PG7 con etichetta `BAT`:

| INA219 #1 (servizi) | HTCC-AB01 | Esterno |
|---|---|---|
| VCC | `VEXT` | |
| GND | `GND` | |
| SDA | `SDA` | |
| SCL | `SCL` | |
| VIN+ / VIN− | — | positivo batteria servizi **dopo** fusibile 1 A (VIN+ verso batteria, VIN− verso l'utilizzatore se misuri anche la corrente; altrimenti ponticello) |

Secondo INA219 identico per la batteria motore, con il ponticello A0 chiuso (indirizzo 0x41). Ogni positivo di batteria arriva al nodo **dopo** il proprio portafusibile stagno da 0,5 A; il negativo è in comune (massa). In `config.h`: `HAS_INA219 1`, `INA219_COUNT 2`.

Alternative a un solo canale: partitore **180 kΩ + 20 kΩ** sul pin `ADC` (rapporto 10, fondo scala 33 V), condensatore 100 nF su `ADC`, MOSFET a basso lato (2N7002/AO3400) sul resistore di piede comandato da `GPIO0` per azzerare il consumo nel sonno, diodo TVS sul positivo. Calibra `ADC_DIV_RATIO` confrontando con un multimetro (le resistenze all'1% e la referencia interna danno ±3 %).

### 1.5 Alimentazione del nodo

Il connettore batteria della HTCC-AB01 (JST **SH1.25**, 2 poli) è l'ingresso di un gestore di carica per **cella Li-Po / Li-ion 3,7 V (3,5–4,2 V)**: la scheda ricarica la cella a ~80 mA quando è presente la USB, 5 V sul pin `VIN` oppure un pannello da 5,5–7 V sul pin `VS`. **Non collegare celle non ricaricabili (ER14505 al Li-SOCl2)**: il carichitore tenterebbe di ricaricarle. Una cella da 1000 mAh tipo 803040 (40 × 30 × 8 mm) con protezione PCM e cavo SH1.25 sta nel vano batteria del case stampato; **verifica la polarità con il multimetro prima di inserirla** (rosso sul +), i cavi SH1.25 in commercio hanno polarità alternate.

| Soglia | Dove | Significato |
|---|---|---|
| 3,60 V | `LOW_BATT_MV` in `config.h` | flag «batteria bassa» nel pacchetto (~15–20 % residuo) |
| 3,55 V | `node_low_batt_v` (Impostazioni dashboard) | allarme «Batteria nodo scarica» |

Con ~0,1 mA medi il preavviso dura mesi. Ricarica: coperchio aperto e cavo USB-C **ad angolo retto** (l'uscita del cavo nel piano della scheda: dritto non entra, la parete è a 14 mm), oppure si sfila la HTCC-AB01 dalle barre di pin (è montata a innesto, §1.6) e si ricarica a banco; ~12 h per 1000 mAh; oppure celle da 2000 mAh (103450, 50 × 34 × 10 mm: il vano nel generatore STL è parametrico) per raddoppiare l'autonomia.

Budget energetico stimato (da misurare a banco, Fase 1):

| Voce | Valore |
|---|---|
| Deep sleep (Heltec dichiara 3,5 µA; 11 µA alimentata dalla batteria, datasheet §3.4) | ~0,25 mAh/giorno |
| Risveglio ogni 15 min: sensori + TX SF9 ~0,3 s a 150 mA | ~1,5 mAh/giorno |
| Totale | ~600 mAh/anno → ~1 anno con 1000 mAh, ~3 anni con 2000 mAh |

`VBAT_CAL` in `config.h` corregge il partitore di bordo: confronta la tensione letta (registro/dash) con il multimetro e imposta `reale / letta`.

### 1.6 Montaggio elettrico su millefori (a innesto)

La HTCC-AB01 non si avvita al contenitore: due barre di pin **maschio** da 11 si saldano ai suoi pad (pin lunghi attraverso i pad, corti verso il basso) e si innestano in due barre di pin **femmina** da 11 saldate a una striscia di millefori 17 × 13 fori, avvitata al fondo. Il corpo delle barre femmina rialza la scheda di circa 11 mm: sotto resta libero il connettore batteria (sul retro, lato USB-C), e la scheda si toglie senza saldature. Con l'USB-C che guarda la parete destra (pin map ufficiale V2), **fila 10 = J2** (`GND VS 3V3 VEXT GND SCL SDA GPIO0 GPIO5 GPIO4 RST`) è la fila anteriore, **fila 2 = J3** (`GND VIN MOSI MISO SCK TX RX GPIO3 GPIO2 GPIO1 ADC`) quella posteriore, colonne 2–12 (colonna 12 = pad 1 `GND`, lato USB-C; colonna 2 = pad 11 `RST` / `ADC`); le file 11–13, attaccate a J2, sono libere per i sensori; l'IPEX sta sopra la scheda all'estremità opposta all'USB. Tutti i collegamenti dei sensori si fanno quindi tra i fori della millefori, non sui pad della scheda: la tabella foro-per-foro è in `docs/ASSEMBLAGGIO.md` §2.4.

---

## 2. Gateway — LilyGO T-Beam V1.2

Tutto ciò che è radio (SX1262) e GPS (u-blox) è già a bordo; servono solo l'antenna LoRa (connettore IPEX/"LoRa" e **non** quella GPS), l'antenna GPS passiva/attiva sul secondo IPEX, l'IMU e l'alimentazione.

| Funzione | T-Beam V1.2 | Note |
|---|---|---|
| SX1262 | CS 18, DIO1 33, RST 23, BUSY 32, SCK 5, MISO 19, MOSI 27 | a bordo |
| GPS NEO-6M | ESP32 RX 34 ← GPS TX, ESP32 TX 12 → GPS RX, 9600 baud | a bordo |
| I2C | SDA **21**, SCL **22** | condiviso con il PMU (AXP2101 a 0x34, oppure IP5306 a 0x75) |
| LED | GPIO 4 (attivo basso) | lampeggia quando offline |
| PMU (AXP2101 / IP5306) | gestisce la 18650 e la carica via USB | letto via I2C: AXP2101 registri 0x00/0x01 (stato) e 0x34–0x35 (tensione, 1 mV per passo); IP5306 registri 0x70/0x71/0x78 |

### 2.1 LIS3DH (inclinazione / movimento)

| LIS3DH | T-Beam V1.2 |
|---|---|
| VCC | `3V3` |
| GND | `GND` |
| SDA | `SDA` (21) |
| SCL | `SCL` (22) |
| SDO | `GND` → indirizzo 0x18 |

Monta il modulo **fisso e solidale allo scafo** (biadesivo + vite), orientato con gli assi orizzontali a barca in piano. Il firmware registra il rollio/beccaccio di riferimento 10–20 s dopo l'accensione e allarma se si discosta oltre `TILT_THRESHOLD_DEG` (5°) per più di `TILT_DEBOUNCE_S` (10 s).

### 2.2 Alimentazione dalla batteria di bordo

```
Batteria servizi ── fusibile 1 A ── buck 12/24 V → 5 V (input ≥ 30 V, automotive) ── USB-C del T-Beam
                                                                                            │
                                                                            18650 Li-Ion nel T-Beam (tampone, ~4 h senza 12 V)
```

- Buck con ingresso >= 30 V e protezione da transienti (gli alternatori spingono sopra i 15 V e i picchi superano i 30 V); uscita 5,0–5,2 V verificata al multimetro prima di collegare.
- L'uscita 5 V va alla porta **USB-C** del T-Beam (adattatore USB-C "power only" o cavo sacrificato): il PMU (AXP2101 o IP5306) carica la 18650 e alimenta la scheda. Non saldare direttamente sul pin della batteria.
- Posizione: in alto, zona asciutta, lontano dal motore e dal VHF; scatola IP66/IP67 con pressacavi e bustina di silica gel.

### 2.3 Cablaggio riassunto

```
[Nodo 1 Cabina]        SHT31                          ──LoRa 869 MHz──┐
[Nodo 2 Sentina+moto]  SHT31 + 2 galleggianti + DS18B20 ──LoRa 869 MHz──┼──▶ [T-Beam gateway] ──Wi-Fi saponetta──▶ [VPS]
[Nodo 3 Batterie]      2× INA219                        ──LoRa 869 MHz──┘      + LIS3DH + GPS + 18650
```

Ogni nodo ha il proprio `NODE_ID` (1–254) in `firmware/node/config.h`.

---

## 3. Compilazione e caricamento

```bash
# una sola volta: toolchain locale in .toolchain/ (arduino-cli + core ESP32 e CubeCell + librerie)
firmware/tools/setup-toolchain.sh

firmware/tools/build.sh node                # compila il nodo (HTCC-AB01 V2, USB-C)
firmware/tools/build.sh node --board CubeCell-Board   # solo per la prima revisione (micro-USB)
firmware/tools/build.sh gateway             # compila il gateway (T-Beam V1.2)
firmware/tools/test-variants.sh             # compila anche le configurazioni opzionali

# con la scheda collegata via USB:
firmware/tools/build.sh node    --upload /dev/cu.usbserial-XXXX  # HTCC-AB01 V2 (ponte USB-seriale CP2102)
firmware/tools/build.sh gateway --upload /dev/cu.usbserial-XXXX # T-Beam (CP210x/CH9102)
```

Le due revisioni della HTCC-AB01 portano batteria e ADC su pin diversi del PSoC: la definizione `CubeCell-Board-V2` legge la batteria sul pin giusto per la V2 (rapporto del partitore 2:1, come nel core). Se la tensione letta fosse sballata di un fattore 2,45× o 1/2,45× hai compilato con la definizione dell'altra revisione.

Prima di caricare il gateway copia `firmware/gateway/gateway-secret.example.h` in `gateway-secret.h` e inserisci Wi-Fi, URL e token ottenuto da `python -m app.cli provision-gateway`.

Su Apple Silicon macOS blocca il compilatore CubeCell (x86_64, non notarizzato): lo script di setup lo firma ad-hoc e rimuove la quarantena **solo dentro `.toolchain/`**. Nell'IDE Arduino comparirà la stessa finestra di sicurezza per `cc1plus`: si sblocca da *Impostazioni → Privacy e sicurezza → Apri comunque*.

## 4. Checklist test a banco (Fase 1)

1. **Corrente di sonno**: multimetro in serie alla batteria del nodo, `DEBUG_SERIAL 0`: atteso 10–15 µA (Heltec dichiara 11 µA da batteria). Se è di più, controllare che i sensori siano su `VEXT` e non su `VDD`/`3V3`.
2. **LoRa**: nodo e gateway a 1 m, poi a 10 m attraverso pareti; verificare RSSI/SNR nella tabella «Nodi e gateway» (atteso −40…−90 dBm, SNR > 5 dB a corto raggio).
3. **Risveglio sentina**: chiudere il contatto su GPIO2 → il pacchetto deve arrivare entro 2–3 s (tipo «evento» nel registro). Ripetere per GPIO3.
4. **DS18B20**: confronto con un termometro; se il nodo segnala `Errore sensore`, verificare la resistenza di pull-up su `VEXT`.
5. **Tensioni INA219/partitore**: confronto con il multimetro, ±3 %.
6. **Gateway**: `Wire.scan()`/registro eventi con IMU e PMU trovati (`gateway up: … pmu=1`); primo fix GPS con antenna fuori casa (30 s–5 min); orologio validato (le ore nel registro diventano corrette).
7. **Assenza rete**: spegnere la saponetta 1 ora, riaccendere: i dati devono comparire retrodatati (qualità «uptime») senza buchi.
