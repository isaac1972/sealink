# Lista della spesa

> **⚠️ SUPERSEDED (gen 2027).** Lista per la **generazione HTCC-AB01**. La BOM di produzione (RAK4630) è `docs/BOM-PRODUZIONE.md`; la lista interattiva è `docs/SPESA-LISTA.html` → [sealink.dev/lista-spesa](https://sealink.dev/lista-spesa/).

Tutto quello che serve per un impianto completo: **1 gateway + 3 nodi** (cabina, sentina + vano motore, batterie) con testine SHT31 esterne, più il materiale per stampare le scatole e il necessario per il server. I prezzi sono quelli dei prodotti collegati in `LISTA_SPESA.html` (IVA inclusa dove indicato, dicembre 2026 – gennaio 2027): cambiano tra venditori.

Come è organizzata: le tabelle §1–§3 sono la spesa stretta («nucleo»); §4 è il filamento; §5 gli attrezzi (se già li hai, salta); §6 server e opzioni. In fondo i totali.

Prima di ordinare le schede leggi le note su revisioni e varianti: il firmware e i contenitori sono fatti per **HTCC-AB01 V2** e **T-Beam V1.2** (PMU AXP2101 o IP5306). La **HTCC-AB01 V2 è stata dismessa** da Heltec: ordinare le scorte per prime.

La versione interattiva con il link al prodotto esatto per ogni voce è `docs/LISTA_SPESA.html`.

## 1. Gateway (1 pezzo)

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 1 | LilyGO T-Beam V1.2 SX1262 868 MHz | ESP32-WROOM + LoRa SX1262 (EU868) + GPS NEO-M8N/6M; revisione V1.2 (PMU **AXP2101** sui lotti venduti dal 2022, IP5306 sui primi: il firmware legge entrambi; non «Supreme», non «S3») | 1 | 38 | Amazon.it / AliExpress / Tindie (LilyGO ufficiale) | Spesso venduto in kit con cella 18650 e antenne IPEX: in quel caso mancano solo gli SMA (righe 6–8). |
| 2 | Cella 18650 Li-ion | 3,6–3,7 V, 2600–3400 mAh, **con protezione PCB**, flat o button top (≤ 69 mm) | 1 | 9 | Amazon.it / AliExpress | Tampone per le mancanze di 12 V: ~20 h di funzionamento. |
| 3 | Buck converter 12/24 V → 5 V | Modulo **LM2596HV 60 V** (formato «Mini-360» 43 × 21 mm, uscita regolabile) o XL7015 80 V; mai il Mini-360 standard (23 V max) su impianti a 24 V | 1 | 4 | Amazon.it / AliExpress | Regolare a 5,0–5,1 V a banco prima di collegare il T-Beam. |
| 4 | Pigtail USB-C a 90° | Connettore **USB-C maschio a 90° a saldare** (4 pin: VBUS, GND, CC1, CC2) oppure cavo USB-C «power only» da sacrificare | 1 | 3 | Amazon.it / AliExpress (set da 4–6 pezzi) | Alimenta il T-Beam dal buck: VBUS e GND al buck; CC1 e CC2 lasciali aperti (le resistenze da 5,1 kΩ verso GND sono già sulla scheda del T-Beam, che accetta VBUS senza negoziare) oppure, per rispettare le specifiche USB-C, due resistenze da 56 kΩ da CC1 e CC2 al 5 V. |
| 5 | Adafruit LIS3DH | Adafruit **LIS3DH Triple-Axis Accelerometer Breakout** (prod. 2809, 17,78 × 25,4 mm, 4 fori Ø2,5, indirizzo 0x18/0x19) | 1 | 7 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | I cloni economici hanno ingombri diversi: valgono hot glue o fascetta. |
| 6 | Pigtail IPEX → SMA passaparete | **u.FL/IPEX maschio → SMA femmina con dado** e rondella, cavo RG178, 15–20 cm | 2 | 3 | Amazon.de (Olinn, 4 pezzi) | Uno per l'antenna LoRa, uno per il GPS. |
| 7 | Antenna LoRa 868 MHz gateway | Antenna **868 MHz SMA maschio**, stico in gomma 5–10 cm (o da albero 5 dBi con cavo + passaparete sul ponte) | 1 | 8 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon / AliExpress | Non trasmettere mai senza antenna collegata. |
| 8 | Antenna GPS attiva | Antenna GPS/GNSS **attiva SMA maschio**, 28 dB, cavo 3–5 m, con base o flangia di montaggio | 1 | 12 | Amazon.it / AliExpress | Da fissare all'aperto con vista cielo (ponticello, base dell'albero, balcone di prua). |
| 9 | Cavetti Dupont femmina–femmina | Cavetti jumper Dupont **femmina–femmina** 200 mm (set da 10–20) | 1 | 5 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon / Amazon | Collegano il LIS3DH ai pin 3V3, GND, 21, 22 del T-Beam (saldare sulla fila del T-Beam i pin femmina avanzati dal kit dei nodi). |
| 10 | Pressacavo PG9 | Nylon IP68 **PG9**, foro nel pannello 15,2–15,5 mm (nel caso stampato: 15,5), cavi 4–8 mm, **filetto da 10 mm** | 1 | 1.5 | Amazon.it / AliExpress (kit assortito) | Il filetto deve attraversare 4 mm di parete + rinforzo e lasciare 5–6 mm al dado. |
| | | | | **94 €** | | *subtotale* |

## 2. Nodi (3 pezzi)

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 11 | Heltec CubeCell HTCC-AB01 **V2** | **HTCC-AB01 V2** (USB-C, ASR6502 + SX1262, 868 MHz, 40,64 × 22,86 mm, connettore batteria JST **SH1.25**) — non la prima revisione micro-USB | 3 | 25 | AliExpress (Heltec IOT Store, 2 pezzi) | **Heltec ha dismesso la serie CubeCell** (ASR6502 fuori produzione): nei negozi europei è esaurita, nessuna fonte online conferma la V2: chiedi la foto del connettore (USB-C) prima di ordinare. Il firmware di default è compilato per la V2 (`CubeCell-Board-V2`); la prima revisione (micro-USB, 41,5 × 25 mm) richiede `--board CubeCell-Board` e quote del case diverse. |
| 12 | Batteria Li-Po 1S 3,7 V | **803040 1000 mAh** (40 × 30 × 8 mm) con **protezione PCM** e cavo **JST SH1.25 2 poli** | 4 | 6 | Amazon.it / AliExpress | 3 + 1 di scorta. **Verificare la polarità col multimetro** prima di inserirla (rosso = +): i cavi SH1.25 in commercio hanno polarità alternate. Per raddoppiare l'autonomia: 103450 2000 mAh (vanno adattate le quote del vano). |
| 13 | Antenna LoRa 868 MHz nodo | Antenna **868 MHz SMA maschio**, gomma 5–8 cm | 3 | 4 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon / AliExpress | Esterna al contenitore (il vano sentina è umido e spesso sotto la linea di galleggiamento: l'antenna interna non basta). |
| 14 | Pigtail IPEX → SMA passaparete (nodi) | u.FL/IPEX maschio → SMA femmina con dado, RG178, 15–20 cm | 3 | 3 | Amazon.de (Olinn, 4 pezzi) | Come il gateway. |
| 15 | Adafruit SHT31-D | Adafruit **SHT31-D Temperature & Humidity Breakout** STEMMA QT (prod. 2857, 25,4 × 17,8 mm, 4 fori, indirizzo 0x44) | 3 | 20 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | Una per nodo, montata nella testina ventilata esterna. |
| 16 | Adafruit INA219 | Adafruit **INA219 Current Sensor Breakout 26 V ±3,2 A** STEMMA QT (prod. 904, 25,4 × 20,3 mm, 4 fori, indirizzi 0x40/0x41 con ponticello) | 2 | 14.5 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | Solo nodo batterie (servizi + motore). Per misurare solo la tensione bastano 2 fili per batteria. |
| 17 | Sonda DS18B20 stagna | **DS18B20 waterproof**, capsula acciaio Ø6 × 50 mm, cavo 1 m (o 2 m) 3 fili | 2 | 3 | Amazon.it / AliExpress | Una per il serbatoio + una di scorta. |
| 18 | Galleggianti sentina | **2 fili**, senza mercurio, **protetti per vano motore («ignition protected»)**, contatto che chiude a massa con l'acqua (Rule-A-Matic 35A, Albin Pump): ISO 8846 dichiarata in scheda | 2 | 45 | Nautica (Voltreco, Foreshore, Oltrevela, OceanStore) / Amazon / Moory, ProMarineShop | Uno al livello basso, uno al livello alto. Il Rule 35A è il modello a 2 fili (il 40A ne ha 3). |
| 19 | Millefori | Basetta **millefori senza piste** («protoboard») 10 × 15 cm, fori da 1 mm, passo 2,54 | 1 | 10 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | Si ricavano 3 strisce 43,18 × 33,02 mm (17 × 13 fori). Non usare millefori *a strisce*: cortocircuiterebbero i pin. |
| 20 | Pin header maschi 2,54 mm | Barre di pin maschi 1 × 40, 2,54 mm (pin lunghi 6 mm + corti 3 mm) | 3 | 2.5 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon (set) | Per nodo: 2 × 11 pin saldati alla HTCC-AB01 (pin lunghi attraverso i pad) + 1 × 4 pin per il connettore della testina; sul T-Beam 4 pin sulla fila (3V3, GND, 21, 22) per il LIS3DH. |
| 21 | Pin header femmina 2,54 mm | Barre di pin femmina 1 × 40, 2,54 mm (corpo 8,5 mm) | 3 | 2.5 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon (set) | Per nodo 2 × 11 pin saldate alla millefori: rialzano la scheda di circa 11 mm, così sotto resta libero il connettore batteria e la scheda si può sfilare; + 4 pin per il connettore della testina. |
| 22 | Filo per ponticelli | Filo isolato rigido AWG 26–28 (tipo Kynar/brugola), 2 colori, 10 m; vanno bene anche le anime del cavo marino 2 × 0,5 mm² | 1 | 41 | Amazon.it / AliExpress | L'unico AWG 28 trovato in Europa è costoso (Jonard, rocchetto da 30 m). Ponticelli sul lato saldature della millefori e fili dei sensori fino ai fori. |
| 23 | Resistenze 4,7 kΩ | 4,7 kΩ 1/4 W (confezione) | 1 | 3 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | Pull-up 1-Wire per il DS18B20 (una per nodo sentina); dallo stesso set due 56 kΩ se vuoi le Rp su CC1/CC2 del connettore USB-C del gateway. |
| 24 | Cavi Qwiic / STEMMA QT | Cavi **JST SH 1,0 mm 4 poli** (Qwiic): 500 mm × 3 e 100 mm × 1 | 4 | 2.5 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon | 500 mm: la spina entra nel connettore QT della SHT31 dentro la testina e passa dal pressacavo PG5; l'altra estremità si taglia e si salda su una barra di 4 pin che va nella millefori. 100 mm: concatena i due INA219 del nodo batterie. |
| 25 | Cavo JST SH1.25 2 poli | Cavo/pigtail **JST SH1.25 2 poli** maschio-femmina 10–20 cm (set) | 1 | 6 | Amazon.it / AliExpress | Per prolungare/invertire la polarità della batteria se serve. |
| | | | | **390 €** | | *subtotale* |

## 3. Cablaggio, protezioni, fissaggi

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 26 | Cavo stagnato 2 × 0,5 mm² | Bipolare **stagnato** multifilo 2 × 0,5 mm² (UL2464), rotolo da 20 m: nei negozi nautici non esiste sotto il 2 × 0,75 | 1 | 23 | Amazon.it / AliExpress | Galleggianti: 2 corse dal nodo sentina ai galleggianti (≤ 5 m ciascuna); dallo stesso rotolo le due code, ciascuna col suo portafusibile, dal nodo batterie ai positivi delle due batterie. |
| 27 | Cavo stagnato 3 × 0,5 mm² | Tripolare stagnato 3 × 0,5 mm², 5 m | 1 | 14 | Amazon.it / AliExpress | Nodo batterie: una corsa dal contenitore nodo a una scatola di derivazione stagna vicino alle batterie (servizi +, motore +, massa comune). |
| 28 | Cavo marino stagnato 2 × 0,75 mm² | Bipolare marino stagnato 2 × 0,75 mm² (Skyllermarks RKUB), 12 m | 1 | 15 | Moory / Nautica (Voltreco, Foreshore, Oltrevela, OceanStore) / Amazon | Alimentazione 12/24 V del gateway (dal fusibile al contenitore). |
| 29 | Portafusibili stagni | Portafusibile in linea **IP67** per fusibile **5 × 20 mm**, confezione da 10 (ne servono 3); i portafusibili ATO non hanno fusibili da 0,5 A | 1 | 11 | Amazon.it / AliExpress | Uno all'attacco della batteria servizi per il gateway (1 A); due per il nodo batterie (0,5 A ciascuno, uno sul positivo di ogni batteria, vicino al polo). |
| 30 | Fusibili | 5 × 20 mm tipo T: 1 A × 4 e 0,5 A × 4 ( assortimento) | 1 | 10 | Amazon.it / AliExpress | Vicino al punto di prelievo, non lontano dalla batteria. |
| 31 | Pressacavi IP68 assortiti | Nylon IP68 con **filetto da 10 mm**: **PG5** (foro pannello 10,5) × 10, **PG7** (13,0) × 6, **PG9** (15,5) × 2 | 1 | 18 | Amazon.it (kit PG7–PG19) + AliExpress per i PG5 | **I PG5 non si trovano nei negozi europei**: al loro posto va il pressacavo metrico M10 (stesso foro, filetto ≥ 7 mm, cavi 3–6 mm), oppure ordinarli dalla Cina. Servono: PG5 × 7 (3 testine, 3 cavi testina sui nodi, sonda serbatoio), PG7 × 3 (2 galleggianti, cavo batterie), PG9 × 1. Nei contenitori la parete + rinforzo è spessa 4 mm: con filetti corti il dado non si avvita. |
| 32 | Connettori SMA passaparete | SMA femmina con dado (bussola Ø6,3) — se i pigtail non li hanno già integrati | 0 | 0 | Amazon.it / AliExpress | I pigtail «SMA femmina bulkhead» li includono. |
| 33 | Cordoncino guarnizione Ø2 mm | Cordoncino **silicone Ø2 mm** 50–60 Shore A, 2 m | 1 | 18 | Amazon.it / AliExpress / O-Ring Stocks | 324 mm per ogni nodo, 375 mm gateway, 116 mm testina (≈ 1,5 m in tutto). |
| 34 | Cacciaviti e viti inox | Set viti inox A2/A4: **M3 × 8 autofilettanti** × 50, **M2 × 6 autofilettanti** × 50, **4 × 16–20 testa svasata** × 20 | 1 | 60 | Amazon.it / AliExpress / negozi nautici (in ferramenta circa la metà) | Coperchi (44), millefori (12), moduli, T-Beam, orecchie. |
| 35 | Fascette | Fascette nylon 100 × 2,5 mm e 200 × 4,8 mm (set) | 1 | 12 | Amazon.it / AliExpress / Leroy Merlin | Buck converter (galleria sotto il piano), cavo USB-C del gateway, fasci cavi; tagliare le code. |
| 36 | Biadesivo in schiuma | Nastro biadesivo in schiuma 10–12 mm o velcro adesivo, rotolo | 1 | 9 | Amazon.it / AliExpress / ferramenta | Fissa la Li-Po sul fondo della vaschetta (le costole la tengono ferma lateralmente) e, se serve, il pigtail USB-C. |
| 37 | Guaina termorestringente con colla | Kit assortito Ø1,5–6 mm con colla | 1 | 16 | Amazon.it / AliExpress | Ogni saldatura all'aperto: guaina con colla, mai nastro. |
| 38 | Grasso al silicone | Grasso al silicone dielettrico (tubetto) | 1 | 12 | Amazon.it / AliExpress | Guarnizioni e O-ring dei pressacavi. |
| 39 | Bustine silica gel | Sachetti 1 g (set da 20–50) | 1 | 10 | Amazon.it / AliExpress | Una per contenitore; sostituire ad ogni apertura. |
| 40 | Sigillante | Sigillante neutro **MS polymer** marino (Zucchini Polymar MS 950) o silicone neutro | 1 | 17 | NauticaItalia / Amazon | Passaggio cavi nello scafo, teste delle viti a tenuta. |
| 41 | Nastro alluminio + isolante | Nastro di alluminio + gomma isolante (o schiuma) per la sonda serbatoio | 1 | 25 | Nautica (Voltreco, Foreshore, Oltrevela, OceanStore) / Amazon / ferramenta | La sonda DS18B20 si fissa a contatto della parete del serbatoio. |
| | | | | **270 €** | | *subtotale* |

## 4. Stampa 3D

I modelli sono in `case/stl/` (vedi `case/README.md`).

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 42 | Filamento PETG | PETG 1,75 mm, 1 kg (o ASA se esposto al sole) | 1 | 16 | Bambu Lab / Prusa3D / Amazon.it / AliExpress | Ne servono ~350 g per tutte le scatole. |
| 43 | TPU (facoltativo) | TPU 1,75 mm, 250 g (tappi fori) | 0 | 14 | Amazon.it / AliExpress | Solo per i tappi dei fori inutilizzati. |
| | | | | **16 €** | | *subtotale* |

## 5. Attrezzi (se non li possiedi già)

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 1 | Multimetro con fondo scala µA | Capace di misurare 1–10 µA (es. UNI-T UT61E+, Brymen BM235/869) | 1 | 157 | Amazon.it / AliExpress | Per verificare la corrente di sonno del nodo (attesa ~10–15 µA). |
| 2 | Saldatore + stagno | Saldatore con punta fine (0,5–1 mm) per i pin della HTCC-AB01: Pinecil v2 + alimentatore USB-C PD 65 W + stagno 0,5–0,6 mm | 1 | 77 | Amazon.it / AliExpress | Pin a 2,54 mm e cavi sottili. |
| 3 | Pistola termica | Per guaine e formatura | 1 | 21 | Amazon.it / AliExpress | Anche un asciugacapelli va bene. |
| 4 | Spelafili per filo sottile | Es. Engineer PA-06 (il PA-09 è una crimapressa), o kit spelafili 0,2–0,75 mm² | 1 | 30 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon / Amazon | I cavi dei sensori sono AWG 26–28. |
| 5 | Crimapressa + capicorda | Crimapressa a cricco autoregolante per capicorda isolati 0,25–1,5 mm² + kit capicorda | 1 | 20 | Amazon.it / AliExpress | Per i terminali dell'INA219 e del buck. |
| 6 | Calibro | Calibro digitale 150 mm, 0,01 mm | 1 | 26 | Amazon.it / AliExpress | Verificare le quote dei pezzi stampati. |
| 7 | Punte elicoidali | Punte 1,6 / 2,5 / 3,2 / 4,0 mm | 1 | 29 | Amazon.it / AliExpress | Allargare i fori delle millefori a 3,2; inserti; fori stretti dopo la stampa. |
| 8 | Cavi USB-C dati | Cavo USB-C ↔ USB-C **con dati** (non solo carica) 0,5–1 m, di buona qualità (il Mac ha solo porte USB-C) | 2 | 6 | Amazon.it / AliExpress | Per programmare le schede. |
| 9 | Alimentatore da banco 12 V | Alimentatore da tavolo 12 V ≥ 2 A con spina 5,5 × 2,1 mm + adattatore a morsetti (o batteria di bordo) per le prove a banco | 1 | 22 | Amazon.it / AliExpress | Per il collaudo del gateway prima dell'installazione. |
| 10 | Resistenza di carico | Resistenza 10 Ω 5 W (o lampada auto) per provare il buck | 1 | 4 | Robot-Italy, Melopero, TME, RS/Farnell, Amazon |  |
| | | | | **398 €** | | *subtotale* |

## 6. Server e opzioni

Il backend gira su un VPS con Docker (vedi `docs/DEPLOY.md`); a bordo serve solo una rete Wi-Fi a cui il gateway si collega: la «saponetta» 4G o il router di bordo.

| # | Componente | Specifica esatta | q.tà | € cad. | Dove / cosa cercare | Note |
|---|---|---|---|---|---|---|
| 1 | VPS | VPS Linux (es. Hetzner Cloud, Contabo, DigitalOcean) con Docker | 1 | 5.5 | Hetzner/Contabo/DigitalOcean | Al mese. Vedi docs/DEPLOY.md. |
| 2 | Dominio (facoltativo) | Dominio o sottodominio + certificato Let's Encrypt automatico via Caddy (sealink.dev è già disponibile: costa 0 €) | 1 | 10 | Qualsiasi registrar | All'anno. In alternativa un sottodominio gratuito (DuckDNS) o l'IP pubblico. |
| 3 | Router 4G «saponetta» | Router LTE Wi-Fi (es. Huawei E5576, Teltonika RUT241) con SIM | 1 | 50 | Amazon.it / AliExpress / Teltonika dealers | Se non c'è già Wi-Fi a bordo; il gateway si collega al suo Wi-Fi. |
| 4 | SIM dati | SIM IoT a consumo, senza canone (il gateway usa pochi MB al mese) | 1 | 3 | Qualsiasi operatore | Al mese. Serve copertura sulle zone di navigazione. |
| 5 | Pannello solare nodo (facoltativo) | Pannello solare 5,5–7 V, 1–3 W con cavo per pin VS della HTCC-AB01 | 0 | 10 | Amazon.it / AliExpress | Solo se un nodo resta irraggiungibile per anni: la scheda ricarica la Li-Po anche da VS. |
| 6 | OLED 0,96" (facoltativo) | Display OLED SSD1306 0,96" I2C per T-Beam (opzionale, il firmware non lo usa) | 0 | 5 | Amazon.it / AliExpress |  |
| | | | | **68 €** | | *subtotale* |

## Totali

| Voce | Importo indicativo |
|---|---|
| Gateway | 94 € |
| 3 nodi con testine SHT31 | 390 € |
| Cablaggio, protezioni, fissaggi | 270 € |
| Filamento | 16 € |
| **Nucleo (tutto tranne attrezzi e opzioni)** | **770 €** |
| Attrezzi (una tantum, se mancanti) | 398 € |
| Server primo anno (VPS + dominio) | 76 € |
| Opzioni: router 4G + SIM primo anno | 86 € |

Acquisti in ordine di priorità se si vuole partire in piccolo: prima §1 gateway + 1 nodo (HTCC-AB01 V2, Li-Po, antenna, SHT31) + filamento, per la **Fase 1 a banco** (vedi `docs/ASSEMBLAGGIO.md`); poi gli altri due nodi e i galleggianti.
