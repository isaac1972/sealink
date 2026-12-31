# Contenitori stampati in 3D

Tutto quello che serve per stampare, sigillare e fissare le scatole dei nodi, del gateway e le testine SHT31. I file STL sono già pronti in `stl/`; `generate_cases.py` li rigenera (e permette di cambiare ogni quota). La procedura passo-passo è in `../docs/ASSEMBLAGGIO.md`.

| Cartella | Contenuto |
|---|---|
| `stl/*.stl` | gli 11 pezzi pronti da stampare (orientati come vanno stampati) |
| `stl/misure.json` | ingombri, volumi e guarnizioni di ogni pezzo |
| `anteprime/*.png` | render (due viste per pezzo) e sezioni in piano delle basi |
| `QUOTATURA.md` | tabelle di quote: viti, fori, orecchie, predisposizioni interne |
| `generate_cases.py` | generatore parametrico (Python, trimesh + manifold) |

Le quote delle schede non sono approssimazioni: HTCC-AB01 V2 dal datasheet Heltec (Rev 1.1, §4.1), T-Beam V1.x dal modello STEP ufficiale LilyGO, Adafruit SHT31-D / INA219 / LIS3DH dai file Eagle di Adafruit (fori Ø2,5 a 2,54 mm dai bordi). Per i pressacavi: filetto lungo 10 mm, testa esagonale 15–19 mm tra i piani (Legrand F03595EN, Scame 805.3340.2).

---

## 1. Pezzi da stampare

Per un impianto completo (1 gateway + 3 nodi con testina SHT31):

| File | q.tà | Uso | Ingombro (mm) | Tempo / filo ca. |
|---|---|---|---|---|
| `collaudo_fori.stl` | 1 | prova da 10 minuti di tutti i diametri di foro **prima** dei pezzi grandi | 78 × 26 × 7 | 10 min / 5 g |
| `nodo_base_minima.stl` | 1 | nodo **cabina**: 1 pressacavo PG5 (`4`, testina SHT31) + SMA | 129,8 × 84,1 × 26,4 | 3,5 h / 35 g |
| `nodo_base_piena.stl` | 1 | nodo **sentina**: 2 PG7 (`1`, `2` galleggianti) + 2 PG5 (`3` sonda, `4` testina) + SMA | 129,8 × 84,1 × 26,4 | 3,5 h / 35 g |
| `nodo_base_batterie.stl` | 1 | nodo **batterie**: PG7 (`BAT`, cavo tripolare per i due INA219) + PG5 (`4` testina) + SMA | 129,8 × 84,1 × 26,4 | 3,5 h / 35 g |
| `nodo_coperchio.stl` | 3 | coperchio nodo (uguale per tutte le basi nodo) | 120,8 × 83,8 × 5,5 | 1,5 h / 25 g |
| `sht31_testina_base.stl` | 3 | testina esterna SHT31 (PG5, persienne) | 65,3 × 41,0 × 24,4 | 1 h / 13 g |
| `sht31_testina_coperchio.stl` | 3 | coperchio testina | 56,3 × 41,0 × 5,5 | 20 min / 5 g |
| `gateway_base.stl` | 1 | contenitore T-Beam (PG9 + 2 SMA) | 157,8 × 82,1 × 32,4 | 5 h / 55 g |
| `gateway_coperchio.stl` | 1 | coperchio gateway | 148,8 × 81,8 × 5,5 | 2 h / 30 g |
| `tappo_PG5.stl`, `tappo_PG7.stl` | — | solo se stampi una base «piena» e lasci fori inutilizzati | ~18 × 18 × 10 | 10 min |

Chiusi (con flangia e coperchio montati): nodo **120,8 × 83,8 × 30,0 mm**, gateway **148,8 × 81,8 × 36,0 mm**, testina **56,3 × 41,0 × 28,0 mm**. Totale: circa **350 g di PETG, 22–26 h** di stampa. I tempi sono indicativi (0,2 mm, 50 mm/s).

Le tre basi nodo hanno lo stesso interno (millefori, vaschetta batteria, due piedistalli moduli): cambia solo quali fori sono praticati. Si può usare la «piena» per tutti e tre i nodi, chiudendo i fori inutilizzati con i tappi (meglio in TPU) o con pressacavi tappo commerciali.

## 2. Impostazioni di stampa

* **Materiale: PETG** (o ASA se esposto al sole). Non il PLA: in un gavone caldo ammorbidisce.
* **Orientamento: quello dei file.** Basi con l'apertura verso l'alto (il fondo sul piano), coperchi con la faccia piana sul piano (solco guarnizione e labbro verso l'alto).
* **Supporti: nessuno.** Ogni sbattuto è a 45° o meno: il ginocchio sotto la flangia, i perni conici delle viti, il labbro del bordo a gradoni, i rinforzi dei pressacavi a due gradini, le persienne inclinate, il tetto della galleria fascetta del gateway (2 mm, orizzontale ma corto).
* Strato 0,2 mm (0,12–0,16 sui coperchi per un solco più pulito), **5–6 perimetri** (le pareti da 2,4 mm sono piene = stagne), riempimento 25–30 % gyroid, brim 5 mm sulle basi.
* I fori stampati escono 0,1–0,2 mm stretti: per questo sono disegnati sul valore alto della gamma (PG5 10,5 · PG7 13,0 · PG9 15,5 · SMA 6,5). Stampa prima `collaudo_fori` e prova pressacavi, jack SMA e viti; se servono, allarga a mano con una punta leggermente più grande o un raschietto.
* I pressacavi devono avere il **filetto lungo 10 mm**: attraversano 4 mm di parete + rinforzo e il dado (alto 5 mm) deve avvitarsi per intero. La tenuta è la guarnizione della testa sulla faccia esterna: la parete là è piatta e piena.

## 3. Guarnizione e chiusura

Il coperchio è una lastra piatta con un **solco** (2,6 × 1,56 mm) sul lato interno e un labbro di centraggio; la base ha il bordo d'appoggio largo 4,6 mm. Si usa un **cordoncino in silicone Ø2 mm, 50–60 Shore A** (non EPDM duro: tra una vite e l'altra serve poco sforzo):

| Scatola | Lunghezza da tagliare | Viti coperchio |
|---|---|---|
| nodo (× 3) | 324 mm | 8 × M3 |
| gateway | 375 mm | 8 × M3 |
| testina SHT31 (× 3) | 116 mm | 4 × M3 |

Taglia il cordoncino al 97 % del solco (si allunga leggermente e resta in sede), unisci le due estremità con cianoacrilato (una goccia, 10 min di posa), ungilo con un velo di grasso al silicone e premi nel solco. Chiuso a croce, le viti si fermano quando il coperchio tocca il bordo: la compressione resta al 22 % e non si può stringere troppo.

## 4. Viti, pressacavi, antenne

| Fissaggio | Vite | Foro nel pezzo |
|---|---|---|
| coperchi | M3 × 8 autofilettanti inox A2/A4 (oppure inserti ottone M3 × 4 + M3 × 10) | pilota Ø2,5 × 4 (per inserti: Ø4,0 × 4) |
| orecchie di fissaggio (2 per base, sul fondo) | inox A4 da 4 mm, lunghezza secondo la parete | slot 4,5 × 8 |
| millefori del nodo (4 colonne) | M3 × 8 autofilettanti | Ø2,6 × 4 (allarga i fori della millefori a 3,2) |
| moduli Adafruit (SHT31, INA219, LIS3DH) | M2 × 6 autofilettanti, 2–4 per modulo | Ø1,6 × 4 |
| T-Beam (4 colonne sopra la vasca 18650) | M2 × 6 autofilettanti | Ø1,6 × 5 |
| Li-Po del nodo | biadesivo in schiuma (o velcro adesivo) | vaschetta con due costole |
| buck converter del gateway | fascetta da 100 mm nella galleria sotto il piano | galleria 2,8 × 2 mm, aperta ai lati |
| cavo USB-C del gateway | fascetta da 100 mm | sede fascetta sul fondo |

Pressacavi in nylon IP68, **filetto 10 mm**: **PG5** foro 10,5 (cavi 2–5 mm: sonde DS18B20, cavi testine SHT31), **PG7** foro 13,0 (3–6,5 mm: galleggianti, cavo tripolare batterie), **PG9** foro 15,5 (4–8 mm: alimentazione gateway). Il dado si serra sul rinforzo interno (parete + rinforzo = 4 mm); la tenuta vera è la guarnizione della testa all'esterno, quindi stringi a mano più un quarto di giro e non di più.

Jack **SMA** passaparete (bussola Ø6,3, dado): uno per nodo (parete destra, etichetta `ANT`), due nel gateway (parete sinistra, `LORA` e `GPS`). I fori sono da 6,5 mm. Le etichette in rilievo sul bordo della flangia restano visibili a coperchio chiuso e hanno lo stesso significato su tutte le basi: `1` galleggiante basso · `2` galleggiante alto · `3` sonda serbatoio · `4` testina SHT31 · `BAT` cavo dei due INA219 · `ANT` antenna LoRa · `12V` · `LORA` · `GPS`.

## 5. Come sono fatti dentro

**Nodo** (interno 103 × 66 × 24). A destra la **millefori 17 × 13 fori** (43,18 × 33,02 mm, foro 1-1 a 1,27 mm dal bordo) avvitata su quattro colonne. Sopra la millefori due barre di pin **femmina** da 11 (file 2 e 10) su cui si innestano due barre di pin **maschio** saldate alla HTCC-AB01 V2: la scheda sta sollevata di circa 11 mm sulla millefori, così sotto resta libero lo socket SH1.25 della batteria (sul retro, lato USB-C), e la scheda si sfila senza saldature. L'USB-C guarda la parete destra; l'IPEX è sopra la scheda, all'estremità opposta all'USB; i sensori si saldano nelle file libere 11–13, attaccate alla fila J2 (I2C, VEXT). A sinistra la **vaschetta della Li-Po 803040** (30 × 40 mm, due costole da 3 mm; si fissa con biadesivo) e, lungo la parete posteriore, i due **piedistalli moduli** con incasso per INA219 o SHT31 (sono praticati entrambi i pattern di fori). Ogni pressacavo ha spazio libero per il dado: niente di stampato entro 9–11 mm dal suo asse. Dettagli e coordinate: `QUOTATURA.md`.

**Gateway** (interno 131 × 64 × 30): il T-Beam sta con i componenti verso l'alto su quattro colonne, con l'holder 18650 che scende in una vasca (la cella si sostituisce togliendo il coperchio). L'estremità GPS guarda la parete con i due SMA, il bordo con l'USB-C guarda la fascia dei moduli: LIS3DH a sinistra, **buck converter a destra in una vaschetta con pareti da 5 mm** su un piano spesso 4 mm, con una **galleria** che passa sotto la basetta per la fascetta; il pressacavo 12 V è accanto. Gli SMA sono a quota 19,4 e il pressacavo a 12,9 dal fondo: le loro teste escono sotto il ginocchio della flangia.

**Testina SHT31** (interno 38,5 × 23,2 × 22): scatola ventilata con persienne inclinate (lato esterno più basso: la condensa e gli schizzi non entrano) su entrambe le pareti lunghe, nessuna apertura nel coperchio, cavo in ingresso da un PG5 sulla parete corta; tra pressacavo e piedistallo della SHT31 restano 9 mm per il dado.

Le orecchie di fissaggio sono due lame verticali sul fondo delle pareti corte, sul lato posteriore: la scatola si appoggia con la parete posteriore alla paratia e si fissa con due viti da 4 mm. Il fondo è piatto: la si può anche semplicemente appoggiare su una mensola (nastro biadesivo/Velcro adesivo) senza usare le orecchie.

## 6. Verifiche fatte sul modello

`generate_cases.py` controlla ogni pezzo prima di scriverlo: solido chiuso (*watertight*), un solo corpo, volume positivo, e un'ottantina di punti che devono essere pieni o vuoti (fori di pressacavi e SMA, anelli di rinforzo, incassi dei piedistalli, colonne, vasche, costole, galleria e sede fascetta, fori delle orecchie, ginocchio e perni della flangia). Le sezioni in `anteprime/*_sezioni.png` sono nello stesso sistema di coordinate di `QUOTATURA.md`.

Non è verificabile sul modello e va provato sui pezzi stampati: l'ingombro reale di teste e dadi dei tuoi pressacavi (per questo c'è `collaudo_fori`) e la posizione esatta di socket SH1.25 e IPEX sul retro della HTCC-AB01 (la scheda è sollevata di circa 11 mm proprio per non dipenderne).

## 7. Cambiare le quote

```bash
case/.venv/bin/python case/generate_cases.py                 # riscrive stl/, anteprime/, QUOTATURA.md
case/.venv/bin/python case/generate_cases.py --sections      # + sezioni in piano delle basi
case/.venv/bin/python case/generate_cases.py --no-preview --only nodo_coperchio
```

I parametri sono in `DEFAULTS` (spessori, flangia, guarnizione, viti, orecchie) e nelle funzioni `node_box()` (varianti, pressacavi, piedistalli, colonne, costole della vaschetta), `gateway_box()`, `sht31_head()`. Esempi: batteria 103450 (50 × 34 × 10) invece della 803040 → in `BATT_RIBS` allarga la vaschetta e in `node_box()` allarga l'interno (`inner=`); viti autofilettanti invece degli inserti → `screw_hole_d` è già 2,5; per gli inserti M3 × 4 metti `screw_hole_d=4.0`.

L'ambiente Python è locale alla cartella (`case/.venv`, creato con `uv venv` + `uv pip install trimesh manifold3d shapely matplotlib numpy networkx scipy`); non installa nulla fuori dal progetto.
