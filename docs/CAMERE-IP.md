# IP cam di terze parti — integrazione sealink

Obiettivo: vedere le telecamere di bordo (interne/esterne, di terze parti) dalla dashboard
sealink, senza dipendere dalle app/dashboard dei produttori.

## Il principio: si bypassa la dashboard del produttore

La dashboard/app di una IP cam è solo un'interfaccia sopra protocolli standard. sealink
non integra quelle interfacce: parla direttamente con gli standard che la cam espone.

| Protocollo | Cosa dà | Disponibilità |
|---|---|---|
| **RTSP** `rtsp://user:pass@ip:554/...` | video live | ~90% delle cam IP/WiFi |
| **Snapshot HTTP** (`/snapshot.jpg`, `/cgi-bin/snapshot.cgi`) | foto JPEG on-demand | quasi tutte — il più robusto |
| **ONVIF** (standard aperto, Profile S/T) | scoperta, eventi motion, streaming | molte |
| **API locale vendor** | pan/tilt, setup | Tapo, Reolink, Hikvision/Dahua (ISAPI), Amcrest |

**Difficili o chiusi** (niente RTSP locale, solo cloud): Eufy, Ring, Nest, alcune cam Tuya
a batteria. Meglio evitarli o accettarne il vincolo cloud.

### Checklist per ogni cam (5 domande)

1. L'app o il manuale espongono un **URL RTSP**? (settings "advanced"/"LAN")
2. Espone **ONVIF**? (porte tipiche 2020/8000/80)
3. Ha un **URL snapshot** HTTP?
4. Ha **API locale** documentata?
5. Serve un **hack firmware** (Wyze) o è cloud-only? → bandiera rossa

## Architettura in sealink

Il video **non** passa da LoRa/TLV né dal gateway ESP32 (banda incompatibile): l'integrazione
vive sul **VPS**, accanto a FastAPI.

```
IP cam (LAN barca) ──RTSP──▶ go2rtc (sidecar) ──WebRTC/HLS──▶ browser (live on-demand)
        └──snapshot HTTP──▶ sealink poller (FastAPI) ──JPEG cache──▶ dashboard + allarmi
```

1. **Poller snapshot** (`server/app/cams.py`, thread nel worker): legge `<data_dir>/cams.json`,
   scarica lo snapshot JPEG di ogni cam a.intervallo (`SEALINK_CAMS_INTERVAL`, default 60 s),
   tiene l'ultimo frame buono in memoria e lo serve alla dashboard via proxy autenticato
   (`/boats/<id>/cams/<id>/snapshot.jpg` e `/api/v1/boats/<id>/cams/...`: le credenziali della
   cam restano fuori dal browser). Transizioni online/offline finite nel registro eventi.
2. **go2rtc** (sidecar in `docker-compose.yml`, binario Go): ingestisce gli RTSP e li riesce come
   WebRTC/HLS per il browser con bassa latenza e senza plugin. Il pulsante "▶ live" della
   dashboard appare quando `SEALINK_GO2RTC_URL` è impostato e linka
   `{SEALINK_GO2RTC_URL}/stream.html?src=<stream>`.
3. **Niente NVR completo** (Frigate &co.) per ora: snapshot + live on-demand coprono il caso
   nautico; la registrazione/detezione oggetti è un'estensione futura.

### Realtà della banda in barca

- Gli **snapshot** sono economici (JPEG ~20-60 KB): ok anche su LTE, e sono ciò che alimenta
  dashboard e allarmi.
- Il **live** consuma dati cellulari: mostrarlo su Wi-Fi di banchina o on-demand, mai in
  streaming continuo via LTE. Coerente con la filosofia offline-queue del gateway.

## Configurazione

`<data_dir>/cams.json` (riletto a caldo, niente restart):

```json
[
  {"id": "cabina", "name": "Cabina", "boat_id": 1,
   "snapshot": "http://192.168.1.50/snapshot.jpg", "rtsp": "rtsp://user:pass@192.168.1.50:554/stream1",
   "stream": "sealink-cabina"},
  {"id": "poppa", "name": "Poppa / esterna", "boat_id": 1,
   "snapshot": "http://192.168.1.51/snapshot.jpg", "stream": "sealink-poppa"}
]
```

- `snapshot`: URL `http(s)://` oppure `file://` (utile per NVR/file locali; è così che la demo
  genera le sue tile).
- `boat_id`: opzionale — senza, la cam è visibile a tutte le barche (deploy mono-barca).
- `stream`: nome stream in `go2rtc.yaml` per il pulsante live.
- `enabled: false` per disattivare senza rimuovere.

Env del server: `SEALINK_CAMS_INTERVAL` (secondi, default 60), `SEALINK_GO2RTC_URL` (base URL
del player go2rtc, es. `http://vps-tailscale:9700` — vedere sotto).

`go2rtc.yaml` (repo root, montato nel container): un entry per stream, es.

```yaml
stream:
  sealink-cabina:
    src:
      - rtsp://user:pass@192.168.1.50:554/stream1
```

## Sicurezza

- **Non pubblicare go2rtc su internet**: esporlo via LAN/Tailscale/tunnel SSH. La dashboard
  linka `SEALINK_GO2RTC_URL`; se assente, il pulsante live semplicemente non compare.
- Le credenziali RTSP stanno in `go2rtc.yaml`/`cams.json`: file locali, **non** committare con
  password reali (il repo Shipping contiene solo esemplari vuoti).
- Il proxy snapshot del server è autenticato a sessione: il browser non vede mai URL/credenziali
  delle cam.
- RTSP onesto: VLAN/host separato per le cam, niente port-forwarding 554.

## Demo senza hardware

`tools/simulate_gateway.py --setup` semina due cam demo come **segnaposti**
(`Camera interna` / `Camera esterna`, senza snapshot): le tile mostrano lo stato
"segnaposto" finché una cam vera non è configurata in `cams.json`. È lo stato che
si vede negli screenshot di sealink.dev.

## Riferimenti

- go2rtc: https://github.com/AlexxIT/go2rtc (RTSP → WebRTC/HLS, snapshot API)
- MediaMTX (alternativa): https://github.com/bluenviron/mediamtx
- ONVIF: https://www.onvif.org (Profile S streaming, Profile T H.265)
- Frigate (NVR + object detection, estensione futura): https://github.com/blakeblackshear/frigate