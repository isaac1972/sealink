# OTA gateway — aggiornamenti firmware da remoto

Il gateway è l'unico dispositivo con accesso a internet: è quello che si può
aggiornare da remoto senza salire in barca. I nodi sensori hanno un feature-set
chiuso (trasmettono letture) e restano aggiornabili solo via USB in officina.

## Come funziona

- **Server**: release store in `SEALINK_FIRMWARE_DIR` (default `<data>/firmware`)
  con un `<version>.bin` per release e `manifest.json`:
  `{"version": "gw-1.1.0", "size": …, "sha256": …, "url": "/firmware/gw-1.1.0.bin"}`.
  I bin sono artefatti pubblici (hardware open): mount statico `/firmware/`.
- **Manifest**: `GET /api/v1/firmware/manifest` con Bearer token gateway (come
  l'ingest). Se `version` ≠ `X-Gateway-Firmware` del chiamante →
  `{"update_available": true, …}`.
- **Gateway** (`firmware/gateway/gateway.ino` §OTA): primo controllo 1 min dopo
  il boot, poi ogni 6 h (retry 15 min in caso di errore). Scarica il bin a chunk
  nello slot app inattivo (`Update.h`), verifica **SHA-256 over the wire + size**,
  riavvia nello slot nuovo **solo** se la verifica passa. Un download fallito non
  tocca lo slot in esecuzione: il firmware vecchio continua a ingestare.
- **Partizioni** (`firmware/gateway/partitions.csv`, flash 4 MB): nvs + otadata +
  due slot app da 1.4375 MB + LittleFS **1 MB** (coda offline) + coredump.
  L'app occupa ~1.05 MB (69% dello slot): margine per crescere.
- **Versione**: `FIRMWARE_VERSION` in `firmware/gateway/config.h`, inviata a ogni
  batch (`X-Gateway-Firmware` → `gateways.firmware`), visibile in dashboard.

## Pubblicare una release

- **Dashboard** (ruoli owner/meccanico): card **Firmware OTA** → versione + file
  `.bin` → `POST /boats/{id}/firmware`. Il manifest ripunta alla nuova release;
  i gateway la vedono al prossimo ciclo di poll.
- La **prima flashità di ogni gateway** (assemblaggio/fabbricazione) è via USB,
  come qualsiasi scheda nuova. Non essendoci hardware in campo senza OTA, dal
  primo pezzo in poi tutti gli aggiornamenti successivi arrivano via aria.

## Garanzie e limiti

- **Integrità**: TLS con CA pinata + SHA-256 del bin + size. Il core Arduino non
  ha rollback del bootloader: una release cattiva che *parte* si nota perché il
  gateway smette di riportare la nuova versione (la card mostra la divergenza).
- **Coda offline**: 1 MB invece dei 2 MB precedenti — ordine di grandezza sempre
  settimane di autonomia offline a batch/5 min.
- **Nodi sensori**: nessuna OTA per scelta (feature-set chiuso); recovery USB.
  Se mai servisse: BLE DFU sul RAK4630 (nRF52840) senza toolchain.
- **Finestra di aggiornamento**: il gateway deve avere internet (attracco o router
  di bordo); il poll è pull, niente push dal server.

## Test

- 7 test in `server/tests/test_firmware.py`: auth manifest, manifest up-to-date /
  disponibile, serving pubblico bin, ruoli upload, ripuntamento manifest,
  version rejected, card dashboard.
- **Banco hardware pending**: download OTA reale su T-Beam (come gli altri test
  a banco del gateway).