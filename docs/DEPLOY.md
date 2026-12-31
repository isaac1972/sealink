# Deploy su VPS (Docker Compose + Caddy)

Requisiti: un VPS Linux (Debian/Ubuntu) con 1 vCPU e 1–2 GB RAM, Docker e Docker Compose, un **dominio** (o sottodominio) con record A che punta all'IP del VPS, porte 80 e 443 aperte.

## 1. Avvio

```bash
git clone <repo> boatmon && cd boatmon
cp .env.example .env
nano .env            # DOMAIN=boat.tuodominio.it  (+ eventuali TELEGRAM_BOT_TOKEN, SMTP_URL, EMAIL_FROM)

docker compose up -d --build
docker compose logs -f caddy     # attende il certificato Let's Encrypt al primo avvio
```

Caddy termina TLS e fa da reverse proxy al container `boatmon`; l'app non è esposta direttamente. I dati vivono nel volume `boatmon-data` (`/data/boatmon.db`, SQLite in WAL).

## 2. Primo utente, barca, gateway

```bash
# amministratore (chiede la password)
docker compose exec boatmon python -m app.cli create-user --email tuonome@example.com --name "Nome" --admin

# barca con proprietario
docker compose exec boatmon python -m app.cli create-boat --name "Veliero Demetra" --owner tuonome@example.com

# token del gateway (mostrato UNA sola volta)
docker compose exec boatmon python -m app.cli provision-gateway --boat "Veliero Demetra" --name "T-Beam"
```

Il token va in `firmware/gateway/gateway-secret.h` insieme a `SERVER_URL` (`https://boat.tuodominio.it/api/v1/ingest`) e alle credenziali Wi-Fi della saponetta. Il certificato radice pinato nel firmware è **ISRG Root X1** (Let's Encrypt): con un'autorità diversa sostituisci `firmware/gateway/tls_ca.h`.

Altri comandi: `list-users`, `add-member --boat ID --email ... --role skipper`, `list-gateways`, `rotate-token --gateway-id ID` (revoca e rilascia un nuovo token).

## 3. Notifiche

- **Telegram**: crea un bot con @BotFather (`/newbot`), scrivi un messaggio, ottieni il tuo chat id (es. con @userinfobot), inseriscilo in *Impostazioni → Il mio profilo*, poi imposta `TELEGRAM_BOT_TOKEN` in `.env` e riavvia (`docker compose up -d`).
- **Email**: `SMTP_URL=smtp://utente:password@smtp.example.com:587` (o `smtps://…:465`), `EMAIL_FROM=…`. Per utente si attiva/disattiva email e Telegram nella sezione *Membri*.

Le notifiche passano da una coda sul database (tabella `notifications`): un errore di rete viene riprovato con backoff 20 s → 2 min → 10 min → 1 h → 6 h, poi marcato fallito.

## 4. Manutenzione

```bash
# backup del database (il volume è /var/lib/docker/volumes/…; più semplice: dentro il container)
docker compose exec boatmon python -c "import sqlite3,shutil; c=sqlite3.connect('/data/boatmon.db'); c.execute(\"VACUUM INTO '/data/backup.db'\"); c.close()"
docker compose cp boatmon:/data/backup.db ./backup-$(date +%F).db

# aggiornamento
git pull && docker compose up -d --build
docker compose exec boatmon python -m app.cli init-db     # applica le migrazioni (automatiche anche all'avvio)

# log
docker compose logs -f boatmon
```

I dati grezzi (misurazioni e pacchetti) oltre `RETENTION_DAYS` (400) vengono eliminati ogni ora dal worker; allarmi ed eventi restano nella cronologia per lo stesso periodo.

## 5. consumi di dati del gateway

| Modalità | Traffico giornaliero | Quando |
|---|---:|---|
| Keep-alive riusato (uvicorn `--timeout-keep-alive 330`, uplink ogni 300 s) | ~0,1 MB | Wi-Fi saponetta: irrilevante |
| Nuovo handshake TLS a ogni batch | ~1,8 MB | se un proxy/NAT chiude la connessione |
| Fallback LTE con SIM M2M (fase 2) | aumentare l'intervallo di uplink a 30–60 min | SIM 500 MB/10 anni |

Un allarme (pacchetto «evento» con flag) viene inviato **immediatamente** indipendentemente dall'intervallo di routine.

## 6. Sicurezza — riepilogo

- Password con scrypt; sessioni in DB (hash del token), cookie `HttpOnly` + `Secure` + `SameSite=Lax`.
- Controllo dell'origine (`Origin`/`Referer`) su ogni richiesta che cambia stato fatta via cookie → CSRF bloccato.
- Gateway: token casuale a 256 bit, salvato come SHA-256, revocabile; endpoint ingest protetto da Bearer, mai da cookie.
- Multi-tenant: ogni accesso passa dall'appartenenza (`memberships`); un utente fuori dal tenant riceve `404` (non `403`) per non rivelare l'esistenza di altre barche.
- Header: CSP (`script-src 'self'`, nessuno script inline), `X-Frame-Options: DENY`, HSTS da Caddy.
- Limite di 5 tentativi di login falliti per email+IP (blocco 15 min).
