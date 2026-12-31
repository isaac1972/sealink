# sealink.dev — sito

Landing page **statica** del progetto sealink (open source + kit già pronto / da montare).

## Contenuto
- `index.html` — la pagina: hero, cosa monitora, come funziona, open source, **kit**, footer.
- `style.css` — stili (design marino/tech, responsive, no dipendenze esterne).
- `CNAME` — per GitHub Pages con dominio personalizzato `sealink.dev`.

## Anteprima locale
```bash
# dal repo — apri direttamente nel browser:
open site/index.html            # macOS
# OR con un server locale:
cd site && python3 -m http.server 8080    # → http://localhost:8080
```

## Deploy — 3 opzioni

### A) GitHub Pages (gratis, consigliato per il sito)
GitHub Pages serve dalla root, da `/docs`, oppure da un branch `gh-pages`. Per servire questa cartella `site/`:
1. **Branch `gh-pages`** (semplice): publica il contenuto di `site/` su un branch `gh-pages` e imposta Pages su quel branch. Oppure
2. **GitHub Action**: workflow che pubblica `site/` su Pages a ogni push (posso aggiungerlo su richiesta).
3. **DNS** (lo gestisci tu su Infomaniak): CNAME `sealink.dev` → `isaac1972.github.io`, **OR** record A verso i IP di GitHub Pages (`185.199.108.153` … `185.199.111.153`).
4. Il file `CNAME` in questa dir contiene già `sealink.dev` (Pages lo usa come dominio personalizzato + emette il cert TLS automaticamente).

### B) Caddy sul VPS
Se `sealink.dev` deve ospitare **il sito** (e l'app dashboard sta su un subdominio, es. `app.sealink.dev`), aggiungi un vhost statico:
```caddy
sealink.dev {
    root * /var/www/sealink
    file_server
    encode zstd gzip
}
```
+ copia `site/` in `/var/www/sealink`.
> Nota: l'app (FastAPI dashboard) di questo repo usa già `docker-compose.yml` + `Caddyfile` con `reverse_proxy`. Se vuoi l'app su `sealink.dev`, tieni il **sito** su `www.sealink.dev` OR l'app su `app.sealink.dev` — cosi il dominio "nudo" resta il sito.

### C) Netlify / Cloudflare Pages / Vercel
Carica la dir `site/` (build command: *none*, publish directory: `site`), poi collega il dominio `sealink.dev` + DNS.

## Da personalizzare prima del launch
- **Email contatti** in `index.html`: il mailto usa `isaac@sealink.dev` — sostituiscilo con la tua email kit/prezzi (OR una pagina/ form dedicato).
- **Prezzi/disponibilità kit**: la sezione "Kit" è segnaposto ("in arrivo") — aggiungi listino quando pronto.
- **Social preview image** (og:image): crea un'immagine 1200×630 + referenziala in `index.html` per un'anteprima bella su social/messenger.
