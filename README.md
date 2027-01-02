# sealink — monitoraggio remoto imbarcazione

Sistema modulare per sorvegliare una barca da remoto: batterie, sentina, clima, gelo, posizione GPS, movimento/inclinazione. Nodi a batteria parlano in LoRa con un gateway di bordo (LilyGO T-Beam), che invia dati compatti via Wi-Fi a un piccolo VPS dove girano backend multi-utente, motore di allarmi e dashboard web.

> **⚠️ Revisione hardware (gen 2027) — in corso.** Il nodo passa da Heltec CubeCell HTCC-AB01 V2 a **RAK WisBlock RAK4630** (nRF52840 + SX1262, 868 MHz EU868) su base board **RAK19007**; i sensori diventano **breakout I2C standard** (SHT30/SHT31, INA219, DS18B20) con saldatura diretta, non STEMMA QT/Qwiic. Il gateway resta LilyGO **T-Beam V1.1** (SX1262 868, PMU AXP2101/IP5306). La BOM di produzione è in **`docs/BOM-PRODUZIONE.md`**, la lista spesa interattiva in **`docs/SPESA-LISTA.html`** (pubblicata su [sealink.dev/lista-spesa](https://sealink.dev/lista-spesa/)). I riferimenti a HTCC-AB01 / CubeCell / VEXT / STEMMA QT nei docs più vecchi descrivono la **generazione precedente**.

```
[Nodo 1 · Cabina]        SHT31 (T/RH)                              ──LoRa 869,525 MHz──┐
[Nodo 2 · Sentina]       SHT31 + 2 galleggianti + sonda DS18B20    ──LoRa 869,525 MHz──┼──▶ Gateway T-Beam (GPS, LIS3DH, 18650, coda offline su flash)
[Nodo 3 · Batterie]      2× INA219 (servizi, motore)               ──LoRa 869,525 MHz──┘         │ HTTPS binario (~100 B/batch)
                                                                                                      ▼
                                                       VPS: Caddy (TLS) → FastAPI + SQLite WAL → allarmi (Telegram/Email) + dashboard
```

## Struttura

| Percorso | Contenuto |
|---|---|
| `protocol/boatmon_protocol.h` | Formato binario v1, **unica fonte di verità** (nodo + gateway + test su PC) |
| `firmware/node/` | Firmware nodo **Heltec CubeCell HTCC-AB01 V2** (generazione precedente) |
| `firmware/node-rak/` | Firmware nodo **RAK WisBlock RAK4630** (nRF52840 + SX1262) — revisione gen 2027 |
| `firmware/gateway/` | Firmware gateway (LilyGO T-Beam V1.1): LoRa RX, GPS, IMU, Wi-Fi, coda offline, HTTPS |
| `firmware/tools/` | `setup-toolchain.sh`, `build.sh`, `test-variants.sh` (toolchain locale in `.toolchain/`) |
| `server/` | Backend FastAPI + SQLite WAL, API, dashboard (Jinja2 + HTMX + Chart.js + Leaflet), CLI, test |
| `tools/simulate_gateway.py` | Simulatore di gateway: provvede dati realistici e scenari (allagamento, deriva, inclinazione…) |
| `case/` | Contenitori stampati in 3D: 11 STL pronti in `stl/`, generatore parametrico, render e sezioni in `anteprime/`, quote in `QUOTATURA.md`, istruzioni di stampa in `README.md` |
| `docs/` | `LISTA_SPESA.html` (checklist acquisti interattiva con link ai prodotti esatti), `LISTA_SPESA.md` (BOM in tabelle), `ASSEMBLAGGIO.md` (procedura passo-passo, installazione a bordo, collaudo), `CABLAGGIO.md` (collegamenti pin-pin, checklist a banco), `PROTOCOLLO.md` (specifiche byte per byte), `DEPLOY.md` (VPS) |

## Avvio rapido (senza hardware)

```bash
cd server
uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python -e ".[dev]"   # oppure: pip install -e ".[dev]"

# 1. server locale con database demo
export SEALINK_DATA_DIR=/tmp/sealink-demo SEALINK_BASE_URL=http://127.0.0.1:8765
.venv/bin/uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8765 --timeout-keep-alive 330

# 2. in un altro terminale: tenant demo + token
.venv/bin/python ../tools/simulate_gateway.py --setup --data-dir /tmp/sealink-demo

# 3. dati in tempo accelerato con allagamento sentina dopo 10 batch
.venv/bin/python ../tools/simulate_gateway.py --url http://127.0.0.1:8765/api/v1/ingest --token <TOKEN> --interval 3 --scenario flood --at 10

# 4. apri http://127.0.0.1:8765  → demo@example.com / demo-password
```

Test del server: `cd server && .venv/bin/python -m pytest` (40 test: protocollo, ingest, allarmi, autenticazione, ruoli, isolatione tenant, pagine).

In produzione: `cp .env.example .env` → `docker compose up -d --build`, vedi `docs/DEPLOY.md`.

## Firmware

```bash
firmware/tools/setup-toolchain.sh        # arduino-cli + core ESP32 2.0.17 + CubeCell 1.6.0 + librerie, tutto in .toolchain/
firmware/tools/build.sh node             # nodo HTCC-AB01 V2 (CubeCell-Board-V2): 52,9 KB (40% flash) con la configurazione di default
firmware/tools/build.sh node --board CubeCell-Board   # solo per la prima revisione della HTCC-AB01 (micro-USB)
firmware/tools/build.sh gateway          # gateway T-Beam V1.2: 1,05 MB su slot OTA 1,44 MB (partizioni custom: 2 slot app + 1 MB coda offline, vedi docs/OTA.md)
firmware/tools/build.sh node --upload /dev/cu.usbserial-XXXX    # con la scheda collegata in USB
```

Configura ogni nodo in `firmware/node/config.h` (`NODE_ID`, sensori presenti, pin; la tabella per i tre nodi è in `docs/ASSEMBLAGGIO.md` §5.1) e il gateway in `firmware/gateway/gateway-secret.h` (Wi-Fi, URL, token).

> **Nodo RAK4630 (gen 2027).** Il firmware è in `firmware/node-rak/` e richiede il **core Arduino RAKwireless** (nRF52840) + RadioLib. I pin SX1262 (`P1_10`/`P1_15`/`P1_06`/`P1_14`) e I2C (`P0_13`/`P0_14`) sono già nel `config.h`, confermati dal datasheet RAK4630; i pin base-board-dipendenti (power sensori, ADC batteria, GPIO galleggianti/DS18B20) restano da verificare sull'hardware. Build con arduino-cli/PlatformIO per RAK4630; test a banco (sonno µA, risveglio, portata LoRa) dopo l'acquisto.

## Hardware: lista della spesa, scatole stampate, assemblaggio

> **Gen 2027 (RAK4630):** la BOM di produzione è `docs/BOM-PRODUZIONE.md`; la lista spesa interattiva è `docs/SPESA-LISTA.html` (pubblicata su [sealink.dev/lista-spesa](https://sealink.dev/lista-spesa/)) con link verificati per RAK Store / LilyGO / distributori. I file `LISTA_SPESA.*` e `SPESA-*` qui sotto appartengono alla **generazione HTCC-AB01**.

* `docs/LISTA_SPESA.html` — la lista della spesa **interattiva**: caselle da spuntare salvate nel browser, totali, filtri (Fase 1, facoltativi), anteprime dei pezzi da stampare e per ogni voce il **link al prodotto esatto** con il grado di verifica (scheda controllata ✓ / visto nei risultati ~). È generata da `tools/build_lista_spesa_html.py`, che contiene anche i prezzi.
* `docs/LISTA_SPESA.md` — la stessa lista in forma tabellare: quantità, specifiche esatte e note di revisione (i prezzi veri sono nell'HTML: con i prodotti collegati il nucleo viene ≈ 770 €, gli attrezzi ≈ 400 € se mancano).
* `docs/SPESA-LISTA.md`, `docs/SPESA-LISTA.html` e `docs/SPESA-FASE1.html` — la prima checklist (link di ricerca; la versione HTML ha lo stato a tre passi «da fare → ordinato → arrivato»; `SPESA-FASE1` è la lista corta della Fase 1). Tenute come riferimento: per ordinare usare `LISTA_SPESA.html`, che ha il link al prodotto esatto per tutte le voci.
* `case/` — gli 11 pezzi STL da stampare in PETG (basi, coperchi, testine, tappi, pezzo di collaudo) progettati sulle quote reali delle schede: tre varianti di base nodo (cabina, sentina, batterie), gateway con vasca 18650 e vaschetta del buck, testina SHT31 ventilata. `generate_cases.py` li rigenera cambiando ogni quota; `QUOTATURA.md` e `anteprime/` hanno i numeri e le sezioni.
* `docs/ASSEMBLAGGIO.md` — dalla stampa dei contenitori al collaudo a bordo: guarnizioni e pressacavi, millefori con la HTCC-AB01 a innesto (tabelle foro-per-foro), batteria Li-Po e verifica di polarità, testine, gateway (T-Beam, LIS3DH, buck, USB-C), firmware per ogni nodo, installazione e collaudo.

## Cosa c'è

**Nodo** — deep sleep (RAM mantenuta), heartbeat ogni 15 min, risveglio immediato dai galleggianti (o polling ogni 5 min come ripiego), letture SHT31/DS18B20/INA219/partitore, batteria propria, capability riportate al server, pacchetti binari 10–59 byte con CRC-8.

**Gateway** — ricezione LoRa con RSSI/SNR, GPS (posizione, satelliti), inclinazione LIS3DH con baseline e debounce, batteria tampone via PMU (AXP2101 o IP5306), orologio da NTP → GPS → server, coda in RAM + backlog su LittleFS sopravvive ai riavvii, batch HTTPS con TLS verificato (ISRG Root X1 pinato) e keep-alive, watchdog, invio immediato per eventi/allarmi, **aggiornamento firmware OTA** dal server (manifest + slot inattivo + verifica SHA-256: [docs/OTA.md](docs/OTA.md)).

**Server** — ingest autenticato con token (hash SHA-256, revocabile), de-duplicazione `(nodo, boot, seq, ts)`, risoluzione dei timestamp (orologio / uptime / ora server), punto di rugiada calcolato lato server, registro eventi (riavvii, avvii pompa), 16 regole di allarme con profili **Porto / Navigazione / Rimessaggio**, antifalso-positivo (posizione e inclinazione richiedono 2 campioni consecutivi), cooldown per severità, escalation, conferma, coda notifiche persistente con backoff (Telegram, SMTP), watchdog offline (un gateway morto produce un solo allarme, non uno per nodo), ruoli proprietario/skipper/meccanico/ospite, storico con bucketing automatico, retention.

**Dashboard** — login, stato per scheda (batterie, sentina, clima, sonde, posizione, inclinazione), allarmi con conferma (HTMX, auto-aggiornamento 30 s), mappa con ancora e raggio, grafici 24 h / 7 g / 30 g, registro eventi, pagina impostazioni (soglie, regole, ancora, nomi nodi, gateway, membri, profilo), mobile-first, CSP stretta senza script inline.

## Stato e prossimi passi

| Componente | Verificato | Da fare |
|---|---|---|
| Protocollo | ✅ test incrociati C++ ↔ Python su vettori dorati | — |
| Server | ✅ 50 test + simulatore end-to-end + browser (desktop/mobile) | backup automatici, downsample orario per storico > 1 anno |
| Dashboard | ✅ verificata in browser | refresh mappa live, PWA/notifiche push |
| Firmware nodo | ✅ HTCC-AB01 V2 compila (gen. precedente); 🔄 **RAK4630** (`firmware/node-rak/`) pin SX1262/I2C confermati dal datasheet | **test a banco RAK4630** (sonno µA, risveglio GPIO, portata LoRa) dopo l'hardware; completamento pin base-board |
| Contenitori STL | ✅ 11 pezzi: solidi chiusi, un corpo, ~80 punti di controllo, sezioni verificate | **stampa del collaudo fori**, poi i pezzi; misura di teste e dadi dei pressacavi reali |
| Firmware gateway | ✅ compila per T-Beam V1.2; OTA implementata (manifest, slot, SHA-256) | **test a banco**: I2C PMU (AXP2101)/LIS3DH, fix GPS, coda offline, download OTA reale, 30 giorni in barca (Fase 5) |
| LTE (SIM7080G) | ⏳ non incluso | fase 2: trasporto alternativo con intervallo di uplink più lungo |

### Correzioni al piano Gemini applicate

> _Storico della generazione HTCC-AB01 / T-Beam V1.2 — superseded dalla revisione RAK4630 (gen 2027); tenuto per riferimento._
- T-Beam V1.2: pin **BUSY = 32** (non 26).
- T-Beam V1.2: il gestore di energia dei V1.2 venduti dal 2022 è l'**AXP2101** (I2C 0x34), non l'IP5306 dei primi lotti (0x75). Il firmware riconosce entrambi e legge tensione e stato di carica della 18650 da ciascuno.
- HTCC-AB01 V2: **Heltec ha dismesso la serie CubeCell** (ASR6502 fuori produzione). Firmware e contenitori restano misurati su questa scheda: le scorte si trovano su AliExpress; cambiarla significa rifare millefori, case e firmware del nodo.
- HTCC-AB01: **un solo ADC** esterno → due canali batteria richiedono due INA219. Sensori alimentati dal pad **`VEXT`** (commutato dal firmware, spento nel sonno), mai da `VDD`/`3V3` che sono sempre attivi.
- HTCC-AB01: l'ingresso batteria è un gestore di carica per **Li-Po 3,7 V** su JST SH1.25 (soglie 3,60 V nel firmware, 3,55 V nel server), non celle non ricaricabili.
- La revisione di riferimento è la **HTCC-AB01 V2** (USB-C, CP2102, 40,64 × 22,86 mm): firmware compilato con `CubeCell-Board-V2`, contenitori e millefori misurati su di essa.
- RadioLib pinato alla **7.8.1** (la 8.0 ha cambiato API) e Adafruit BusIO alla **1.16.3** (la 1.17 non compila sul core ESP32 2.0.x).
- Payload a **record TLV** invece di struct fissa: un nodo può portare qualsiasi combinazione di sensori restando sotto i 30 byte tipici; tipi sconosciuti ignorati dal server.

## Licenza

Progetto **multi-licenza** (vedi [`LICENSES.md`](LICENSES.md)):

- **Codice** (`server/`, `firmware/`, `tools/`, `protocol/`) → [Apache-2.0](LICENSE)
- **Hardware** (scatole 3D stampate, generatore parametrico, quote in `case/`) → [CERN-OHL-W-2.0](case/LICENSE)
- **Documentazione** (`docs/`, questo README) → [CC-BY-4.0](docs/LICENSE)
