# Assemblaggio e installazione

> **⚠️ Gen 2027 (RAK4630).** La procedura qui sotto è per la **generazione HTCC-AB01 / T-Beam V1.2**. Il nodo RAK4630 (WisBlock + base board RAK19007) mantiene la stessa architettura (3 nodi + 1 gateway) ma scheda, pin e contenitori STL sono in revisione: vedi `firmware/node-rak/` + `docs/BOM-PRODUZIONE.md`. I contenitori STL attuali sono per la HTCC-AB01 e saranno rigenerati per il RAK4630.

Procedura passo-passo per costruire l'impianto descritto nel README — **1 gateway** (LilyGO T-Beam V1.2) e **3 nodi** (Heltec HTCC-AB01 V2: cabina, sentina + vano motore, batterie), ognuno con la sua testina SHT31 — poi installarlo a bordo e collaudarlo.

| Documento | Cosa contiene |
|---|---|
| `docs/LISTA_SPESA.md` | tutto quello che serve comprare, con quantità e prezzi indicativi |
| `case/README.md` | come stampare le scatole, guarnizioni, viti, pressacavi |
| `case/QUOTATURA.md` | quote di ogni foro, vite, orecchio, piedistallo (generate dal modello) |
| `case/anteprime/` | render e sezioni in piano delle basi |
| `docs/CABLAGGIO.md` | collegamenti pin-pin di ogni sensore e checklist dei test a banco |
| `docs/DEPLOY.md` | server su VPS, primo utente, token del gateway |

Tempi indicativi: stampa 22–26 h di macchina; elettronica circa 2 h per nodo, 30 min per testina, 2–3 h per il gateway; server 1 h; installazione a bordo una giornata.

**Ordine di lavoro consigliato**: stampa e collaudo dei fori → *un* nodo (cabina) e il gateway sul banco (Fase 1: provare tutto prima di fare gli altri) → server su VPS → gli altri due nodi e le altre due testine → installazione a bordo → collaudo.

## 0. Prima di iniziare

* **Li-Po**: verifica la polarità *prima* di inserirla (§2.6); non forarla, non piegarla, non cortocircuitarla; se si gonfia si sostituisce.
* **Antenna LoRa avvitata prima di accendere** nodo o gateway: trasmettere senza antenna danneggia la radio.
* **12/24 V di bordo**: ogni prelievo parte da un fusibile in portafusibile stagno vicino al polo della batteria (1 A per il gateway, 0,5 A per ogni INA219).
* Saldature: stagno con flusso, poi alcol isopropilico; ogni saldatura all'aperto coperta con guaina termorestringente **con colla**, mai nastro.
* Firmware e contenitori sono fatti per **HTCC-AB01 V2** (USB-C, 40,64 × 22,86 mm) e **T-Beam V1.2**. Con la prima revisione della AB01 (micro-USB) cambia la definizione di compilazione (`--board CubeCell-Board`, vedi `docs/CABLAGGIO.md` §3) e la scheda non entra nella millefori così com'è.

---

## 1. Stampa e preparazione dei contenitori

### 1.1 Stampa

Impostazioni (PETG, orientamento dei file, nessun supporto, 5–6 perimetri, brim) in `case/README.md` §2. Pezzi per l'impianto completo:

| Pezzo | q.tà | Per |
|---|---|---|
| `collaudo_fori.stl` | 1 | prova generale, da stampare **prima** |
| `nodo_base_minima.stl` | 1 | nodo cabina (1 PG5 + SMA) |
| `nodo_base_piena.stl` | 1 | nodo sentina (2 PG7 + 2 PG5 + SMA) |
| `nodo_base_batterie.stl` | 1 | nodo batterie (PG7 + PG5 + SMA) |
| `nodo_coperchio.stl` | 3 | tutti i nodi |
| `sht31_testina_base.stl` + `sht31_testina_coperchio.stl` | 3 + 3 | le tre testine |
| `gateway_base.stl` + `gateway_coperchio.stl` | 1 + 1 | gateway |

Le tre basi nodo hanno interno e coperchio identici: cambia solo quali fori sono praticati. Chiuse misurano: nodo 120,8 × 83,8 × 30 mm, gateway 148,8 × 81,8 × 36 mm, testina 56,3 × 41 × 28 mm.

### 1.2 Collaudo dei fori (10 minuti)

Stampa `collaudo_fori` con le stesse impostazioni dei pezzi grandi e verifica:

1. i pressacavi PG5, PG7 e PG9 **entrano** nei rispettivi fori e il dado si avvita per intero (il collaudo è spesso 3,2 mm; nelle scatole parete + rinforzo fanno 4 mm: per questo servono pressacavi con filetto da 10 mm);
2. il jack SMA passaparete entra nel foro da 6,5 mm e il dado si avvita;
3. una vite M3 autofilettante tiene nei perni pilota Ø2,5 × 4 senza spaccarli;
4. il cordoncino Ø2 mm entra nel campione di solco (2,6 × 1,56 mm) restando sporgere di circa 0,4 mm.

I fori stampati escono 0,1–0,2 mm piccoli: se uno è stretto si allarga a mano con una punta di misura superiore o un raschietto.

### 1.3 Pulizia e prova a secco

Rimuovi bave e stringhe, in particolare nel solco dei coperchi e sul bordo d'appoggio delle basi. Chiudi ogni scatola con il suo coperchio e le viti M3 × 8 avvitate a croce, senza guarnizione: la lastra deve appoggiare uniformemente e il labbro di centraggio entrare senza forzare. Riapri.

### 1.4 Guarnizioni

Cordoncino di silicone Ø2 mm (50–60 Shore A):

| Scatola | Lunghezza da tagliare |
|---|---|
| nodo (× 3) | 324 mm |
| gateway | 375 mm |
| testina SHT31 (× 3) | 116 mm |

Le lunghezze sono già il 97 % del solco (il cordoncino si allunga leggermente e resta in sede). Unisci le due estremità con una goccia di cianoacrilato (10 min di posa), ungilo con un velo di grasso al silicone e pressalo nel solco del coperchio. In chiusura le viti si fermano quando la lastra tocca il bordo: la compressione resta al 22 %, non stringere oltre.

### 1.5 Pressacavi e jack SMA

Montali a base vuota, prima dell'elettronica:

1. Pressacavo dall'esterno con la sua guarnizione sulla parete; dado **all'interno**, sul rinforzo anulare. Stringi a mano più un quarto di giro: la tenuta è la guarnizione sulla faccia esterna, non la forza sul dado.
2. I pigtail IPEX→SMA hanno il jack SMA passaparete già sul cavo: la bussola va nel foro da 6,5 mm, rondella all'esterno e dado all'interno, con un velo di grasso al silicone sulla rondella. Il cavo rimane dentro la scatola.
3. Controlla le etichette in rilievo sul bordo della flangia: hanno lo stesso significato su tutte le basi.

> **PG5 non si trovano più in Europa** (i kit partono dal PG7). Al loro posto va il pressacavo metrico **M10**: stesso foro da 10–10,5 mm, testa di dimensioni simili; scegli quello con filetto da almeno 7 mm (4 mm di parete + dado) e campo cavi 3–6 mm. In alternativa si ordinano i PG5 dalla Cina.

Il cavo Qwiic della testina è sottile (circa 1,5 mm): perché la guarnizione stringa, infila sul cavo un pezzo di **guaina termorestringente da 3 mm** nel tratto che resta dentro al pressacavo.

| Etichetta | Significato | Passa | Parete |
|---|---|---|---|
| `1` | galleggiante sentina **basso** (GPIO2) | PG7 | sinistra |
| `2` | galleggiante sentina **alto** (GPIO3) | PG7 | sinistra |
| `3` | sonda DS18B20 del serbatoio (GPIO1) | PG5 | destra |
| `4` | cavo della testina SHT31 | PG5 | destra |
| `BAT` | cavo tripolare dei due INA219 | PG7 | sinistra |
| `ANT` | antenna LoRa | jack SMA | destra |
| `12V` | alimentazione del gateway | PG9 | destra |
| `LORA`, `GPS` | antenne del gateway | jack SMA | sinistra |

Vista dall'alto con la parete posteriore (quella delle orecchie di fissaggio) in basso: a sinistra c'è la **vaschetta della batteria**, a destra la **millefori** che porta la HTCC-AB01, lungo la parete posteriore i due **piedistalli** per i moduli.

### 1.6 Prova di tenuta

Con uno spezzone di cavo del diametro giusto in ogni pressacavo e il coperchio chiuso con la guarnizione, immergi ogni scatola 30 minuti a 30 cm in un secchio, con un foglio di carta assorbente dentro. Alla riapertura la carta deve essere asciutta. Se è bagnata: solco pulito, guarnizione ben seduta, coperchio chiuso a croce, pressacavo leggermente più stretto; poi ripeti la prova.

---

## 2. Nodo (× 3)

Ogni nodo: base stampata con pressacavi e jack SMA, striscia di millefori che porta la HTCC-AB01 **a innesto**, Li-Po nella vaschetta, moduli sui piedistalli, antenna sul jack `ANT`. I tre nodi differiscono solo per ciò che si collega (§2.9).

### 2.1 Striscia di millefori

1. Da una basetta millefori **senza piste** ricava una striscia di **17 colonne × 13 file** di fori (43,18 × 33,02 mm: il taglio passa 1,27 mm oltre il centro del foro d'angolo). Non usare millefori a strisce di rame: cortocircuitano i pin.
2. Posala nella scatola con la **colonna 1 a sinistra** (verso la vaschetta batteria) e la **fila 1 verso la parete posteriore**. Segna a pennarello l'angolo (1,1): da qui si contano colonne (1–17) e file (1–13).
3. Allarga a **3,2 mm** i fori delle quattro colonne di fissaggio: **(1,12), (9,12), (16,12), (16,1)**.
4. Fissa la striscia con 4 × M3 × 8 e tienila avvitata anche mentre saldi: resta dritta.

### 2.2 Barre di pin femmina (il rialzo)

Taglia due barre da 11 pin **femmina** e inseriscile **con la presa verso l'alto** nei fori **fila 2, colonne 2–12** e **fila 10, colonne 2–12**. Saldale dal **lato sotto** della millefori, dove escono i reofori. Il corpo di queste barre rialza la scheda di circa 11 mm: sotto restano liberi il connettore della batteria e i cavi, e la HTCC-AB01 si può sfilarne senza saldature.

### 2.3 Ponticelli sul lato saldature

Sul retro della millefori, con filo rigido AWG 26–28, porta i segnali utili ai fori liberi delle file 11–12 (lato componenti). Tra le due barre (file 3–9) e a destra di esse (colonne 13–17) non c'è nulla: passaci i fili. Fai solo le righe del tuo nodo:

| Segnale | Dal reoforo della barra | Ai fori liberi | Nodo |
|---|---|---|---|
| GND | (12, 10) — J2 pin 1 | (11, 12) | tutti |
| VEXT | (9, 10) — J2 pin 4 | (12, 12) | tutti |
| SDA | (6, 10) — J2 pin 7 | (13, 12) | tutti |
| SCL | (7, 10) — J2 pin 6 | (14, 12) | tutti |
| GND | (12, 10) | (3, 12) · (6, 11) · (7, 11) | sentina |
| VEXT | (9, 10) | (5, 12) | sentina |
| GPIO1 | (3, 2) — J3 pin 10 | (4, 12) | sentina |
| GPIO2 | (4, 2) — J3 pin 9 | (6, 12) | sentina |
| GPIO3 | (5, 2) — J3 pin 8 | (7, 12) | sentina |

Come sono orientate le barre: con l'USB-C della HTCC-AB01 che guarda la parete destra (pin map ufficiale della V2), la fila 10 è l'intestazione **J2** (`GND VS 3V3 VEXT GND SCL SDA GPIO0 GPIO5 GPIO4 RST`, dalla colonna 12 alla 2) e la fila 2 la **J3** (`GND VIN MOSI MISO SCK TX RX GPIO3 GPIO2 GPIO1 ADC`, dalla colonna 12 alla 2). La colonna 12 è sempre il pin 1 `GND`, quello dal lato dell'USB-C.

### 2.4 Fori dei sensori (lato componenti)

| Foro | Segnale | Cosa ci va | Nodo |
|---|---|---|---|
| (11, 12) · (12, 12) · (13, 12) · (14, 12) | GND · VEXT · SDA · SCL | barra maschio da **4 pin**: presa per il cavo della testina | tutti |
| (11, 11) · (12, 11) · (13, 11) · (14, 11) | come il foro sopra | fili dei due INA219, ponticellati sotto ai fori della fila 12 | batterie |
| (3, 12) | GND | DS18B20 nero | sentina |
| (4, 12) | GPIO1 | DS18B20 giallo (DQ) + una gamba della resistenza da 4,7 kΩ | sentina |
| (5, 12) | VEXT | DS18B20 rosso + l'altra gamba della resistenza | sentina |
| (6, 12) | GPIO2 | filo del galleggiante **basso** | sentina |
| (6, 11) | GND | ritorno del galleggiante basso | sentina |
| (7, 12) | GPIO3 | filo del galleggiante **alto** | sentina |
| (7, 11) | GND | ritorno del galleggiante alto | sentina |

I colori dei fili della sonda DS18B20 cambiano tra produttori (rosso = alimentazione; poi giallo o verde = dato, nero o bianco = massa): controlla la scheda della tua. I galleggianti a 2 fili non hanno polarità.

Con il multimetro in continuità verifica ogni foro contro il reoforo della barra che deve raggiungere (per esempio (14, 12) ↔ (7, 10)) e che non ci siano cortocircuiti tra fori adiacenti della stessa fila.

### 2.5 La HTCC-AB01

> Heltec ha dismesso la serie CubeCell (chip ASR6502 fuori produzione): la V2 si trova come scorte su AliExpress e dai rivenditori di mercato, non più nei negozi europei. Prima di ordinare chiedi al venditore la foto del connettore: deve essere USB-C.

1. Salda due barre di 11 pin **maschio** ai pad della scheda: **pin lunghi attraverso i pad dal lato inferiore** (la base di plastica resta sotto la scheda), stagno sul lato componenti, dove i pin spuntano di circa 2 mm. I pin corti guardano in basso: sono quelli che entrano nelle barre femmina. La coppia di fori `1 2` al centro della scheda (GPIO7/GPIO6) resta libera.
2. **Prova la scheda sul banco prima di montarla**: carica il firmware (§5.1) via USB-C con `DEBUG_SERIAL 1`, collega una Li-Po e verifica sul monitor seriale che legga la batteria e i sensori. Poi rimetti `DEBUG_SERIAL 0` e ricarica.

### 2.6 Batteria Li-Po: polarità

Il connettore batteria della scheda è uno socket **JST SH1.25 a 2 poli, sul retro, dal lato dell'USB-C**. Prima di inserire la spina:

1. Multimetro in continuità tra un pad `GND` della scheda (per esempio J2 pin 1) e i due contatti dello socket: il contatto che **suona** è il **−**.
2. Multimetro in volt continui sui due contatti della spina della batteria: se leggi +3,7…4,2 V con il puntatore rosso su un contatto, quello è il **+**.
3. Se il + della batteria andrebbe nel − della scheda, scambia i due fili nella spina (si liberano sollevando la linguetta con un ago) oppure usa un cavo SH1.25 di prolunga invertendo i fili. Solo ora inserisci la spina.

### 2.7 Montaggio nella scatola

1. Fissa la Li-Po sul fondo della vaschetta con un quadrato di biadesivo in schiuma: sta tra le due costole, con il cavo che esce verso destra. Fai passare il cavo sopra la costola di destra, poi **lungo il bordo posteriore della millefori (fila 1)** fino all'estremità dell'USB-C.
2. Innesta la HTCC-AB01 sulle barre femmina: **USB-C verso la parete destra**, la fila con `SCL SDA RST` verso il davanti (file libere). Premi piano finché la base di plastica appoggia sulle barre femmina.
3. Inserisci la spina SH1.25 della batteria nello socket **sotto la scheda, dal lato dell'USB-C** (lo spazio del rialzo serve a questo), poi avvita la millefori (4 × M3 × 8) stringendo a croce.
4. Pigtail IPEX: il cavo del pigtail già montato nel foro `ANT` (§1.5) arriva fin qui. Il connettore **IPEX sta sopra la scheda**, all'estremità opposta all'USB-C: collega lo spinotto u.FL al connettore IPEX (si monta sollevando la linguetta e premendo; non tirare il cavo).
5. Moduli: le schede INA219 (solo nodo batterie) vanno negli incassi dei due piedistalli lungo la parete posteriore, morsetti verso il pressacavo `BAT`, avvitate con 2–4 × M2 × 6.
6. Cavi dai pressacavi: fai passare i cavi dei sensori, stringi i pressacavi e saldali dove previsto (§2.4 e §2.9). Le due sedi per fascetta sul fondo, lungo la parete posteriore, servono se vuoi raccogliere i cavi.
7. Bustina di silica gel da 1 g sul fondo, guarnizione nel coperchio, coperchio con 8 × M3 × 8 a croce.

### 2.8 Ricarica

Per ricaricare la Li-Po: coperchio aperto e cavo USB-C **ad angolo retto** nel connettore della scheda, con l'uscita del cavo nel piano della scheda (un cavo dritto non entra: la parete è a 14 mm), per circa 12 h. In alternativa sfila la scheda dalle barre (prima lo spinotto u.FL e il cavo della batteria) e ricaricala sul banco, oppure togli la batteria dalla vaschetta e caricala con un caricatore Li-Po 1S.

### 2.9 I tre nodi

| Nodo | Base | `NODE_ID` | Sensori | Etichette usate |
|---|---|---|---|---|
| Cabina | `nodo_base_minima` | 1 | testina SHT31 | `4` |
| Sentina + vano motore | `nodo_base_piena` | 2 | testina SHT31, sonda DS18B20, 2 galleggianti | `4`, `3`, `1`, `2` |
| Batterie | `nodo_base_batterie` | 3 | testina SHT31, 2 × INA219 | `4`, `BAT` |

* **Cabina**: solo il cavo della testina, dal pressacavo `4` alla barra da 4 pin.
* **Sentina**: il cavo della sonda DS18B20 passa dal pressacavo `3` e si salda nei fori (3, 12)–(5, 12), con la resistenza da 4,7 kΩ tra DQ e VEXT negli stessi fori. I due galleggianti passano da `1` e `2`, corrono sopra la batteria fino alle file libere della millefori e si saldano: basso in (6, 12)/(6, 11), alto in (7, 12)/(7, 11).
* **Batterie**: il cavo tripolare entra da `BAT`. Servizi + → morsetto VIN+ del primo INA219 (quello a sinistra), motore + → VIN+ del secondo, massa comune → GND di entrambi e ai morsetti VIN−. Chiudi il ponticello **A0** sul retro del secondo INA219 (indirizzo 0x41); il primo resta a 0x40. VCC, GND, SDA e SCL dei due moduli (o il cavo Qwiic da 100 mm che li concatena, con quattro fili dal primo modulo) vanno ai fori (11–14, 11). Ogni positivo di batteria arriva al nodo dopo il proprio portafusibile da 0,5 A (§6.4).

---

## 3. Testina SHT31 (× 3)

1. Fai passare il cavo Qwiic da 500 mm attraverso il pressacavo PG5 della testina, **prima la spina**, poi stringi il pressacavo sul cavo (con la guaina da 3 mm del §1.5, altrimenti la guarnizione non stringe su un cavo così sottile).
2. Inserisci la spina in uno dei due connettori QT della scheda SHT31-D (indirizzo 0x44; il pin ADDR resta aperto).
3. Appoggia la scheda nell'incasso del piedistallo, fori allineati, e fissala con 2–4 × M2 × 6 (fori pilota Ø1,6 già stampati).
4. Bustina di silica gel, guarnizione, coperchio con 4 × M3 × 8.
5. L'altra estremità del cavo (quella tagliata) si salda a una barra femmina da 4 pin: **nero GND, rosso VEXT, blu SDA, giallo SCL** (colori standard Qwiic). La barra si innesta sui 4 pin maschi della millefori del nodo; il pin 1 è il foro (11, 12), cioè GND.

---

## 4. Gateway

### 4.1 Sul banco, prima di montare

1. Inserisci la 18650 nel portacellula del T-Beam rispettando la polarità stampata.
2. Server: segui `docs/DEPLOY.md` (VPS, dominio, Caddy) e ottieni il token con `python -m app.cli provision-gateway --boat "<nome barca>" --name "T-Beam"`. Il firmware del gateway usa solo **HTTPS** con certificato Let's Encrypt: senza il server attivo non si può provare l'invio.
3. Copia `firmware/gateway/gateway-secret.example.h` in `gateway-secret.h` e inserisci Wi-Fi, `SERVER_URL` e token; per il primo collaudo metti `DEBUG_SERIAL 1` in `firmware/gateway/config.h`.
4. Avvita le antenne LoRa e GPS e collegale alle due prese IPEX del T-Beam con i pigtail (mai accendere senza antenna LoRa).
5. Carica il firmware con un cavo USB-C **con dati**: `firmware/tools/build.sh gateway --upload /dev/cu.usbserial-XXXX`. La porta si chiama `cu.usbserial-…` (ponte USB-seriale CP210x o CH9102): se non compare, installa il driver del ponte.
6. Monitor seriale a 115200 baud: `gateway up: radio=1 imu=… pmu=…`. `radio=1` subito; `imu=1` con il LIS3DH collegato (§4.3); `pmu=1` con il gestore di energia della scheda (AXP2101 sui V1.2 venduti dal 2022, IP5306 sui primi: il firmware legge entrambi).

### 4.2 T-Beam nella scatola

1. Base con già montati i due jack SMA (`LORA`, `GPS`) e il pressacavo `12V` (§1.5).
2. T-Beam **componenti verso l'alto** sulle quattro colonne sopra la vasca: l'estremità con il GPS verso la parete sinistra (quella degli jack SMA), il bordo con l'USB-C verso il davanti (dove stanno LIS3DH e buck), il portacellula della 18650 che scende nella vasca. Fissalo con 4 × M2 × 6 nei fori della scheda (sono da 2 mm: le viti autofilettanti passano).
3. Salda 4 pin maschi sulla fila di fori del T-Beam in corrispondenza di **3V3, GND, 21 (SDA), 22 (SCL)**.
4. Pigtail: dai due jack SMA alle due prese IPEX del T-Beam, vicino all'estremità GPS. Segui le scritte sulla scheda (`LORA` / `GPS`): se sono scambiati non arrivano pacchetti dai nodi o non arriva il fix GPS; in tal caso scambiali.

### 4.3 LIS3DH

Cavetti Dupont femmina–femmina dal LIS3DH ai pin del T-Beam: **VCC → 3V3, GND → GND, SDA → 21, SCL → 22, SDO → GND** (indirizzo 0x18). Monta la scheda nell'incasso del piedistallo (2–4 × M2 × 6) con gli assi orizzontali a barca in piano: il firmware memorizza il rollio/beccaccio di riferimento 10–20 s dopo l'accensione e allarma se supera 5° per più di 10 s.

### 4.4 Buck converter 12/24 V → 5 V

1. **Prima di collegarlo al T-Beam**: alimenta il buck a 12 V, multimetro sull'uscita e trimmer a **5,05 V**. Prova sotto carico con la resistenza da 10 Ω 5 W (0,5 A): la tensione deve restare 5,0–5,1 V.
2. Posalo nella vaschetta a destra, ingresso verso il pressacavo `12V` e uscita verso il T-Beam. Fai passare una fascetta da 100 mm nella galleria che passa sotto la basetta (è aperta ai due lati del piano), chiudila sopra i componenti e taglia la coda.
3. Ingresso: dal pressacavo `12V`, + e − della batteria servizi (dopo il fusibile da 1 A, §6.4) ai morsetti IN+ / IN−. Uscita: 5 V e GND ai fili del connettore **USB-C a 90° a saldare** (VBUS = 5 V, GND). CC1 e CC2: lasciali aperti (le resistenze da 5,1 kΩ verso massa sono già sulla scheda del T-Beam) oppure, per rispettare le specifiche USB-C, due resistenze da 56 kΩ da CC1 e CC2 al 5 V. Isola con guaina con colla.
4. Inserisci la spina USB-C nel T-Beam con l'angolo verso il basso, raccogli il cavo con una fascetta nella sede sul fondo e passa alla chiusura.

### 4.5 Chiusura

Cavi raccolti, bustina di silica gel, guarnizione, coperchio con 8 × M3 × 8 a croce.

---

## 5. Firmware e server

### 5.1 Ogni nodo

`firmware/tools/setup-toolchain.sh` una sola volta (arduino-cli e core dentro `.toolchain/`; nulla fuori dal progetto). Per ogni nodo, a turno, modifica `firmware/node/config.h`:

| Opzione | Cabina | Sentina | Batterie |
|---|---|---|---|
| `NODE_ID` | 1 | 2 | 3 |
| `NODE_NAME` | `"Cabina"` | `"Sentina + vano motore"` | `"Batterie"` |
| `HAS_SHT31` | 1 | 1 | 1 |
| `HAS_DS18B20` | 0 | 1 | 0 |
| `NUM_BILGE_FLOATS` | 0 | 2 | 0 |
| `HAS_INA219` / `INA219_COUNT` | 0 / 1 | 0 / 1 | 1 / 2 |
| `POLL_S` | 0 | 0 | 0 |
| `DEBUG_SERIAL` | 0 (1 solo per le prove) | 0 | 0 |

```bash
firmware/tools/build.sh node --upload /dev/cu.usbserial-XXXX   # HTCC-AB01 V2 (USB-C)
```

La porta è `cu.usbserial-…` o `cu.usbmodem-…`: confronta `ls /dev/cu.*` con la scheda scollegata e collegata. Scrivi il `NODE_ID` sul coperchio a pennarello indelebile. Il firmware è già compilato per la V2 (`CubeCell-Board-V2`): se la tensione di batteria letta fosse sballata di un fattore 2,45 o 1/2,45 hai la prima revisione → `--board CubeCell-Board`.

### 5.2 Gateway e server

Il gateway si carica con `firmware/tools/build.sh gateway --upload PORT` dopo aver messo Wi-Fi, URL e token in `gateway-secret.h`; il token esce da `python -m app.cli provision-gateway` e viene mostrato una sola volta (`docs/DEPLOY.md`). I nomi dei nodi si possono cambiare in *Impostazioni* sulla dashboard.

---

## 6. Installazione a bordo

### 6.1 Posizioni

| Pezzo | Dove | Perché |
|---|---|---|
| Gateway | in alto, zona asciutta, lontano da motore e antenna VHF (almeno 1 m), vicino alla saponetta Wi-Fi (entro 1 m) | riceve LoRa da tutti i nodi, vede il GPS, raggiunge il Wi-Fi |
| Nodo cabina | dentro un gavone o dietro il quadro strumenti, con l'antenna libera di spuntare | clima della cabina |
| Nodo sentina | il più in alto e asciutto possibile **sopra** il livello dell'acqua della sentina, mai nella sentina bagnata | l'acqua non deve mai raggiungere la scatola |
| Nodo batterie | fuori dal vano delle batterie al piombo (i vapori corrodono l'elettronica): entrano solo i cavi | — |
| Testine | su una paratia interna a metà altezza, **dritte** (fondo orizzontale), riparate da pioggia e spruzzi diretti, lontane da fornello e sole diretto | le persienne tengono fuori gli schizzi solo se la scatola è dritta |

Le scatole si fissano con le due orecchie posteriori (2 × inox A4 da 4 mm, testa svasata, sigillante sulle teste) oppure si appoggiano su una mensola con biadesivo o Velcro adesivo.

### 6.2 Antenne

* LoRa dei nodi: antenna in gomma avvitata direttamente sul jack `ANT`. Se la scatola sta in un punto chiuso (gavone profondo, sotto il pavimento) prolunga con un cavo SMA e porta l'antenna dove «vede» il gateway.
* LoRa del gateway: antenna sul jack `LORA`, verticale, il più in alto possibile, lontana dall'antenna VHF e da grandi superfici metalliche (serbatoio in acciaio, albero).
* GPS: antenna attiva con vista cielo (ponticello, base dell'albero, arco di poppa), cavo da 3–5 m fino al jack `GPS`.

### 6.3 Passaggio dei cavi

* I cavi devono arrivare alle scatole **da sotto**: falli scendere circa 10 cm sotto il pressacavo e poi risalire (cappio di gocciolamento), così l'acqua che scorre lungo il cavo cade prima del pressacavo.
* I passaggi attraverso scafo e parati si sigillano con MS polymer neutro.
* Etichetta ogni cavo alle due estremità (`1`, `2`, `3`, `4`, `BAT`, `12V`).

### 6.4 Alimentazione e fusibili

* Gateway: dal positivo della batteria servizi → portafusibile stagno da 1 A entro 10 cm dal polo → cavo 2 × 0,75 mm² → pressacavo `12V` → buck. Il negativo del buck alla massa della batteria.
* Nodo batterie: dal contenitore del nodo il cavo tripolare 3 × 0,5 mm² corre a una scatola di derivazione stagna vicino alle batterie; da lì due code bipolari 2 × 0,5 mm², ciascuna con il proprio portafusibile stagno da **0,5 A** sul positivo (servizi e motore), e la massa in comune. I fili arrivano al nodo dal pressacavo `BAT`.
* I nodi cabina e sentina non hanno alimentazione esterna: arrivano solo i cavi dei sensori; l'energia viene dalla Li-Po interna.

### 6.5 Galleggianti e sonda

* Galleggiante **basso** (`1`): un paio di centimetri **sopra** il livello a cui la pompa si spegne, così non allarma ogni volta che la pompa lavora. Galleggiante **alto** (`2`): dove l'acqua comincia a bagnare ciò che non deve bagnarsi (basamenti, cablaggi, pavimento).
* Cavi dei galleggianti: stagni, 2 × 0,5 mm², senza connettori scoperti tra galleggiante e nodo; le saldature solo dentro il contenitore del nodo.
* Sonda DS18B20: a contatto della parete esterna del serbatoio dell'acqua, nel terzo inferiore, fissata con nastro di alluminio e coperta di isolante; mai al sole diretto.

### 6.6 Chiusura finale

Chiudi tutte le scatole con bustina di silica gel nuova e guarnizione ingrassata; stringi i pressacavi; avvita le antenne; dai 12 V al gateway.

---

## 7. Collaudo

### 7.1 Banco (Fase 1)

La checklist completa è in `docs/CABLAGGIO.md` §4. In sintesi:

1. Corrente di sonno del nodo con multimetro in serie alla batteria (attesa 10–15 µA).
2. LoRa nodo–gateway a 1 m, poi a 10 m attraverso pareti (RSSI −40…−90 dBm, SNR > 5 dB).
3. Risveglio dai galleggianti: chiudi il contatto, il pacchetto «evento» arriva entro 2–3 s.
4. DS18B20 e INA219 confrontati con il multimetro (±3 %).
5. Gateway: radio, IMU, PMU (AXP2101 o IP5306), fix GPS con l'antenna fuori casa, orologio validato.
6. Rete assente: spegni la saponetta per un'ora, riaccendila: i dati arrivano retrodatati senza buchi.
7. Togli il 12 V al gateway: resta acceso sulla 18650; ricollegalo: passa in carica.

### 7.2 A bordo

1. RSSI di ogni nodo dalla posizione definitiva (tabella «Nodi e gateway» nella dashboard): migliore di −100 dBm e SNR > 0, altrimenti sposta antenna o scatola.
2. Galleggianti: sollevali uno alla volta o allaga leggermente la sentina con un secchio; `1` deve allarmare entro pochi secondi, `2` quando l'acqua lo raggiunge. Poi svuota.
3. GPS: la posizione sulla mappa è quella dell'ormeggio.
4. 12 V tolto e rimesso: la dashboard mostra il passaggio batteria → carica.
5. Dopo 24 h apri le scatole: carta assorbente e silica gel senza segni di umidità.

### 7.3 Primo mese

Le tensioni dei nodi devono restare stabili (oscillazioni di pochi centesimi di volt), il registro eventi senza riavvii, le tre testine in accordo tra loro (differenze sotto 1 °C). Dopo 30 giorni in barca (Fase 5) il sistema può considerarsi rodato.

---

## 8. Manutenzione

* Ogni apertura di una scatola: guarnizione pulita e ingrassata, **bustina di silica gel nuova**, coperchio chiuso a croce.
* Ricarica delle Li-Po quando la dashboard segnala «batteria bassa» (3,55 V): coperchio aperto e cavo USB-C ad angolo retto (§2.8).
* Fusibili e pressacavi a vista: dadi dei pressacavi serrati a mano, nessun ossido sui morsetti dell'INA219.
* Aggiornare il firmware: nodo → sfila la HTCC-AB01 dalle barre (o cavo USB-C ad angolo retto); gateway → coperchio aperto, stacca la spina USB-C del buck e collega il cavo dati.
* Aggiornamento del server: `docs/DEPLOY.md` §4.
