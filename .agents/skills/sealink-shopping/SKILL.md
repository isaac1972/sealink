---
name: sealink-shopping
description: Trova i prodotti della lista spesa sealink sul web, confrontali con le specifiche esatte e aggiungi i link di acquisto alla lista. Usa quando Isaac chiede di trovare, verificare o aggiornare i link di acquisto dei componenti sealink (nodo RAK4630, sensori SHT3x/INA219, gateway T-Beam, antenne, batterie, ecc.).
---

# sealink shopping research

Workflow: per ogni voce della lista spesa → cerca sul web → **confronta con la spec esatta** → scrivi il **link di acquisto** nella lista.

## Prerequisito: browser MCP (agganciato al Chrome di Isaac)
Usa gli strumenti **`mcp__browser__*`** (MCP server `browser`, Playwright agganciato al Chrome di Isaac via CDP `http://localhost:9222` OR Chromium proprio). 
- Se gli strumenti **non** sono disponibili → di' a Isaac di configurarlo:
  ```bash
  pi mcp add browser -- npx -y @playwright/mcp@latest --cdp-endpoint http://localhost:9222
  # e avvia Chrome con CDP (profilo dedicato):
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir=/tmp/sealink-chrome &
  ```
  poi `/reload` + `/mcp` per verificare.

## Motore di ricerca: **Bing** (non Google)
Google mostra il **banner consenso EU** (muro). **Bing** è pulito (niente banner, risultati store presenti). 
URL: `https://www.bing.com/search?q=<query urlencodeata>`. 
Fallback: DuckDuckGo (`https://duckduckgo.com/?q=…`) OR la **box di ricerca del negozio** (navigate alla home del negozio → `browser_type` nella search box → `browser_press_key` Enter).

## Workflow per ogni voce
1. Leggi `assets/items.json`: ogni voce ha `id`, `name`, `spec` (requisiti esatti), `query`, `sources` (fonti fidate in ordine). 

2. **METODO PREFERITO — ricerca DIRETTA sullo store fidato** (prodotto esatto alla fonte oficial, niente redirect/reseller). `browser_navigate` alla search del primo store fidato della voce, poi estrai il link con `browser_evaluate`:
   - Rak Store: `https://store.rakwireless.com/search?q=<query>`
   - Mouser: `https://www.mouser.com/c/?q=<query>` · Digi-Key: `https://www.digikey.com/en/products/result?q=<query>` · Robot-Italy: `https://www.robot-italy.it/catalogsearch/result/?q=<query>` · TME: `https://www.tme.eu/it/Result/?q=<query>`
   - Nautica: `https://www.oltrelavela.com/search?q=<query>` / `https://www.voltreco.com/recherche?controller=search&s=<query>`
   - Store ufficiali: LilyGO `https://www.lilygo.cc/` (cerca nel sito), Adafruit `https://www.adafruit.com/search?q=<query>`
   Snippet `browser_evaluate` per gli href:
   ```js
   () => JSON.stringify(Array.from(document.querySelectorAll('a')).map(a=>({t:(a.innerText||'').trim().replace(/\s+/g,' ').slice(0,70), h:a.href})).filter(x=>x.h && !/\/search|cart|account|login/i.test(x.h)).slice(0,10))
   ```
   Poi filtra i risultati per il modello/banda giusti (vedi `references/sources.md`). 

3. **Fallback — Bing** (se lo store fidato non ce l'ha): `browser_navigate` → `https://www.bing.com/search?q=<query>` + `browser_evaluate` sugli href. ⚠️ I link Bing sono **redirect** (`https://www.bing.com/ck/a?...&u=<base64>`): il URL vero sta nel param `u` → togli il prefisso `a1` + **base64-decode**. Filtra per le fonti fidate (scarta i reseller). 

4. **Confronta** con la **spec esatta** (`references/sources.md`): marca, modello, **versione/revisione**, **banda** (868 MHz EU), chip. Scarta i non conformi. 
5. Scegli il link dalla **fonte fidata**; **verifica aprendo la pagina** (`browser_navigate` al prodotto + `browser_find` del modello → conferma titolo/spec, NON la search page). 
6. Scrive in `assets/links.json`: `{ "<id>": { "url": "...", "store": "...", "note": "spec match: ..." } }`. 
7. Riporta a Isaac: per ogni voce → **link scelto + perché (spec match) + 1 alternativa**. 

## Regole
- **NON** compilare, **NON** ordinare, **NON** fare login/checkout — solo cercare, confrontare, linkare. 
- Se un prodotto ha **varianti ambigue** (revisioni, bande, package) → riporta le alternative + i criteri, **NON** scegliere al posto di Isaac se dubbioso. 
- Verifica che il link sia il **prodotto esatto** (apri la pagina con `browser_navigate` + `browser_find` del modello → conferma titolo/spec), non la search page. 
- Le voci **generiche** (cavi, viti, filamento, attrezzi) non richiedono confronto preciso → link alla ricerca del negozio basta. 

## Output
Aggiorna `assets/links.json` + (se Isaac lo vuole) il campo link in `docs/SPESA-LISTA.html` OR un `docs/LINK-ACQUISTO.md` leggibile. 

## Riferimenti
- `references/sources.md` — fonti fidate + criteri di confronto per categoria. 
- `assets/items.json` — le voci della lista con spec + query + fonti. 