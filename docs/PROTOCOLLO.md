# Protocollo binario boatmon — versione 1

Fonte unica di verità: `protocol/boatmon_protocol.h` (C++ usato da nodo e gateway), con decoder di riferimento in `server/app/codec.py`. I test `server/tests/test_codec.py` compilano il codice C++ su PC e verificano che i vettori prodotti dall'encoder C++ vengano decodificati identicamente in Python: le due implementazioni non possono divergere in silenzio.

Tutti gli interi sono **little-endian**. Ogni pacchetto node→gateway è di 10–59 byte; un batch gateway→server vale 16 byte + 16 byte per voce + i record.

## 1. Pacchetto nodo → gateway (LoRa)

| Offset | Dimensione | Campo         | Note |
|-------:|-----------:|---------------|------|
| 0      | 1          | `proto`       | versione, `0x01` |
| 1      | 1          | `node_id`     | 1–254 univoco per barca; `0` = il gateway stesso |
| 2      | 2          | `seq`         | u16 progressivo, si azzera al reset del nodo |
| 4      | 1          | `boot`        | u8 casuale scelto a ogni avvio: distingue le sequenze dopo un reset |
| 5      | 1          | `msg_type`    | `0x01` periodico, `0x02` evento, `0x03` primo pacchetto dopo il reset |
| 6      | 1          | `flags`       | bit0 sentina bassa, bit1 sentina ALTA, bit2 inclinazione, bit3 batteria nodo bassa, bit4 errore sensore |
| 7      | 1          | `n_records`   | numero di record TLV che seguono |
| 8      | 2          | `v_batt_mv`   | tensione della cella del mittente in mV (0 = ignota) |
| 10     | n          | record TLV    | `[tipo u8][lunghezza u8][payload]`, max 48 byte |
| fine   | 1          | `crc8`        | CRC-8/MAXIM (poly 0x31 riflessa, init 0x00) su tutti i byte precedenti |

`seq` e `boot` insieme formano la chiave di de-duplicazione sul server: `(barca, nodo, boot, seq, ts)`. Un batch ritrasmesso dal gateway viene scartato; un nodo che si riavvia (seq da 0, `boot` nuovo) no.

### 1.1 Record (TLV)

| Tipo | Lunghezza | Payload | Note |
|-----:|----------:|---------|------|
| `0x01` TEMP_HUM | 4 | `i16 temp×10`, `u16 umidità×10` | SHT31 |
| `0x02` TEMP | 3 | `u8 canale`, `i16 temp×10` | DS18B20; `0x8000` = sonda presente ma lettura non valida |
| `0x03` VOLTAGE | 3 | `u8 canale`, `u16 mV` | canale 0 cella nodo, 1 servizi, 2 motore, 3 tampone gateway |
| `0x04` TILT | 4 | `i16 rollio×100`, `i16 beccaccio×100` | gradi in centesimi |
| `0x05` POSITION | 9 | `i32 lat×1e7`, `i32 lon×1e7`, `u8 satelliti` | calcolato in float32 → precisione ~1e-6° |
| `0x06` STATUS | 2 | `u8 codice`, `u8 valore` | codici sotto |
| `0x07` RSSI | 3 | `u8 canale`, `i16 dBm` | canale 0 Wi-Fi, 1 cellulare |

Codici STATUS: `0x01` causa reset, `0x02` bitmask errore sensori, `0x03` giorni di uptime, `0x04` carica (0 a batteria, 1 in carica, 2 caricatore collegato), `0x06` capacità del nodo (bit: 0x01 SHT31, 0x02 DS18B20, 0x04 galleggiante basso, 0x08 galleggiante alto, 0x10 partitore ADC, 0x20 INA219).

Un tipo sconosciuto viene **saltato trasparentemente** dal server: un nodo con firmware più nuovo continua a funzionare con un server più vecchio.

### 1.2 Parametri radio (identici su entrambi i lati)

869,525 MHz · banda 125 kHz · SF9 · CR 4/5 · preambolo 8 · intestazione esplicita · CRC · sync word `0x12` · 14 dBm. La frequenza ricade nella sotto-banda europea 869,400–869,650 MHz (duty cycle 10 %, 500 mW ERP). Un pacchetto da 25 byte dura in aria circa 170 ms: con un heartbeat ogni 15 minuti si occupa lo 0,02 % del tempo.

## 2. Batch gateway → server (HTTPS `POST /api/v1/ingest`)

Intestazione `Authorization: Bearer <token gateway>`, corpo `application/octet-stream`.

| Offset | Dimensione | Campo            | Note |
|-------:|-----------:|------------------|------|
| 0      | 1          | `proto`          | `0x01` |
| 1      | 1          | `msg_type`       | `0x10` batch |
| 2      | 1          | `flags`          | bit0 orologio valido, bit1 dati da coda offline |
| 3      | 1          | `header_len`     | 16 (per estensioni future) |
| 4      | 2          | `batch_seq`      | u16 progressivo del gateway |
| 6      | 2          | `n_entries`      | numero di voci (max 48) |
| 8      | 4          | `gateway_time`   | epoch UNIX alla creazione del batch (valido solo con flags.bit0) |
| 12     | 4          | `gateway_uptime` | secondi dall'accensione alla creazione del batch |
| 16     | …          | voci             | una per pacchetto ricevuto, vedi sotto |

### 2.1 Voce (16 byte + record)

| Offset | Dimensione | Campo        | Note |
|-------:|-----------:|--------------|------|
| 0      | 1          | `node_id`    | 0 = telemetria del gateway |
| 1      | 2          | `seq`        | |
| 3      | 1          | `boot`       | |
| 4      | 1          | `msg_type`   | |
| 5      | 1          | `flags`      | |
| 6      | 1          | `records_len`| byte di record che seguono (max 48) |
| 7      | 2          | `v_batt_mv`  | |
| 9      | 2          | `rssi`       | i16 dBm misurati dal gateway (0 per la voce del gateway) |
| 11     | 1          | `snr_x4`     | i8, SNR in quarti di dB |
| 12     | 4          | `rx_time`    | vedi §3 |
| 16     | n          | record TLV   | copiati dal pacchetto LoRa |

### 2.2 Risposta del server

`200 OK` con `{"accepted": N, "duplicates": M, "server_time": <epoch>}`. Il gateway usa `server_time` come sorgente oraria di ripiego quando né NTP né il GPS hanno funzionato. Errori: `400` batch illeggibile, `401` token mancante/revocato, `413` corpo oltre 3,1 KB.

## 3. Tempo di ricezione (`rx_time`)

Il gateway non ha un RTC alimentato: dopo un riavvio l'orologio è valido solo quando arriva NTP (Wi-Fi), il tempo dal GPS oppure la risposta del server. Convenzione, per singola voce:

- `rx_time ≥ 1 000 000 000` → è un'epoca UNIX (qualità 0);
- altrimenti sono **secondi di uptime** e il server risale all'epoca con `gateway_time − (gateway_uptime − rx_time)` (qualità 1), solo se il risultato è ragionevole;
- in tutti gli altri casi il server usa l'ora di ricezione (qualità 2).

Quando l'orologio diventa valido il gateway riscrive le voci ancora in coda (RAM e file su flash) convertendo l'uptime in epoca, quindi il caso "misto" esiste solo finché il gateway non ha sincronizzato.

## 4. Coda offline del gateway

File `/backlog.bin` su LittleFS: sequenza di `[len u8][voce][crc8]`. Alla riconnessione le voci vengono inviate a gruppi di 48 e cancellate **solo dopo** la conferma del server; un invio fallito lascia il resto intatto. Dimensione massima 1,5 MB ≈ 23 000 voci ≈ settimane di offline con 3 nodi.

## 5. Consumo di dati

| Modalità | Per batch | Al giorno (288 batch) |
|---|---:|---:|
| Connessione TLS riusata (keep-alive 330 s) | ~350 B (4 voci + intestazioni HTTP) | ~0,1 MB |
| Nuovo handshake TLS per batch (keep-alive assente) | ~6 KB | ~1,8 MB |

Con Wi-Fi tramite saponetta il primo caso è trascurabile; un SIM M2M con 500 MB/10 anni richiede il primo caso e un intervallo di uplink più lungo (es. 30 min per i dati di routine, invio immediato solo per gli eventi). Vedi `docs/DEPLOY.md`.
