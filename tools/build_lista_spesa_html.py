#!/usr/bin/env python3
"""Builds docs/LISTA_SPESA.html, the interactive shopping checklist (sealink).

    python3 tools/build_lista_spesa_html.py

Stdlib only. Prices are indicative unit prices in EUR including VAT; each
shopping link carries a verification level recorded at the time of the search:
V1 = product page fetched and confirmed, V2 = URL seen in search results with a
matching title (page not fetched), V3 = only a search/category page was found.
Dimensions listed under `dims` are the ones the printed enclosures and the
perfboard layout were designed on: an item that does not match does not fit.
"""
import html
import os
import re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "LISTA_SPESA.html")

# links: dict(shop, url, v, price, variant, title)
def L(shop, url, v, price="", variant="", title=""):
    """A shopping link. `v` is mandatory: V1 page fetched and confirmed, V2 seen in search results only."""
    assert v in ("V1", "V2", "V3"), v
    return dict(shop=shop, url=url, v=v, price=price, variant=variant, title=title)


def F(label, path):
    """A file inside the project (STL, preview, instructions)."""
    return dict(shop=label, url=path, v="F", price="", variant="", title="")

AMZ_IT = "Amazon.it"
AMZ_DE = "Amazon.de"
AE = "AliExpress"

SECTIONS = [
    dict(id="gw", num="1", title="Gateway", sub="1 pezzo", items=[
        dict(id="g-tbeam", qty=1, price=38, f1=1,
             name="LilyGO T-Beam V1.2 SX1262 868 MHz",
             spec="ESP32-WROOM + LoRa SX1262 (EU868) + GPS NEO-M8N/6M · revisione <b>V1.2</b> "
                  "(non «Supreme», non «S3», non «SoftRF»)",
             dims="PCB 100,13 × 32,89 mm · USB-C sul lato lungo",
             note="I V1.2 in vendita dal 2022 montano il PMU <b>AXP2101</b> (i primi l'IP5306): il firmware legge tensione e "
                  "stato di carica della 18650 da entrambi. Spesso venduto in kit con cella 18650 e antenne IPEX: in quel "
                  "caso mancano solo gli SMA passaparete."),
        dict(id="g-18650", qty=1, price=9, f1=1,
             name="Cella 18650 Li-ion",
             spec="3,6–3,7 V · 2600–3400 mAh · <b>con protezione PCB</b> · flat o button top",
             dims="lunghezza totale ≤ 69 mm (portacellula del T-Beam)",
             note="Tampone per le mancanze di 12 V: circa 20 h di funzionamento."),
        dict(id="g-buck", qty=1, price=4, f1=1,
             name="Buck converter 12/24 V → 5 V",
             spec="Modulo <b>LM2596HV 60 V</b> tipo «Mini-360», uscita regolabile (oppure XL7015 80 V)",
             dims="PCB ≤ 44,6 × 22,0 mm (vaschetta stampata)",
             note="Mai il Mini-360 standard (23 V max) su impianti a 24 V. Solo il modulo AliExpress dichiara le misure "
                  "(24 × 17 mm); gli altri misuragli il PCB (≤ 44,6 × 22,0 mm) prima di stampare il gateway. Regolare a "
                  "5,0–5,1 V a banco prima di collegare il T-Beam."),
        dict(id="g-usbc90", qty=1, price=3, f1=1,
             name="Connettore USB-C maschio a 90° a saldare",
             spec="4 pad: VBUS, GND, CC1, CC2 (oppure cavo USB-C «power only» da sacrificare)",
             dims="uscita del cavo nel piano della scheda T-Beam",
             note="Alimenta il T-Beam dal buck. CC1 e CC2 restano aperti (le resistenze da 5,1 kΩ verso massa sono "
                  "già sulla scheda del T-Beam) oppure due resistenze da 56 kΩ al 5 V."),
        dict(id="g-lis3dh", qty=1, price=7, f1=1,
             name="Adafruit LIS3DH",
             spec="Adafruit LIS3DH Triple-Axis Accelerometer Breakout · prod. <b>2809</b> · indirizzo 0x18 (SDO → GND)",
             dims="17,78 × 25,40 mm · 4 fori Ø2,5 a 2,54 mm dai bordi",
             note="Deve essere la scheda Adafruit: i moduli generici hanno ingombri diversi e non stanno nell'incasso."),
        dict(id="g-pigtail", qty=2, price=3, f1=2,
             name="Pigtail IPEX → SMA passaparete (gateway)",
             spec="u.FL/IPEX <b>maschio</b> → SMA <b>femmina</b> bulkhead con dado e rondella · cavo RG178 · 15–20 cm",
             dims="bussola SMA da 6,35 mm (foro nel case 6,5 mm)",
             note="Uno per l'antenna LoRa, uno per l'antenna GPS."),
        dict(id="g-ant-lora", qty=1, price=8, f1=1,
             name="Antenna LoRa 868 MHz (gateway)",
             spec="868 MHz · <b>SMA maschio</b> · stico in gomma (5–10 cm) oppure da albero 5 dBi",
             note="Non trasmettere mai senza antenna collegata. Nessun modello da 8–10 cm: il JCG401 da 5,4 cm va bene "
                  "in fianco di scatola, lo stico da 10,5 cm o da 19,5 cm se il gateway sta in un punto chiuso."),
        dict(id="g-ant-gps", qty=1, price=12, f1=1,
             name="Antenna GPS attiva",
             spec="GPS/GNSS attiva · <b>SMA maschio</b> · 28 dB · cavo 3–5 m · con base o flangia di montaggio",
             note="Da fissare all'aperto con vista cielo."),
        dict(id="g-dupont", qty=1, price=6.5, f1=1,
             name="Cavetti Dupont femmina–femmina",
             spec="jumper F–F da 200 mm, set da 10–20",
             note="Collegano il LIS3DH ai pin 3V3, GND, 21 (SDA), 22 (SCL) del T-Beam."),
        dict(id="g-pg9", qty=1, price=1.5, f1=1,
             name="Pressacavo PG9",
             spec="Nylon IP68 · <b>filetto 10 mm</b> · cavi 4–8 mm",
             dims="foro nel case 15,5 mm (parete + rinforzo = 4 mm)",
             note="Per il cavo 2 × 0,75 mm² dell'alimentazione 12/24 V. È nel kit di pressacavi del §3."),
    ]),
    dict(id="nod", num="2", title="Nodi", sub="3 pezzi", items=[
        dict(id="n-ab01", qty=3, price=25, f1=1,
             name="Heltec CubeCell HTCC-AB01 <b>V2</b>",
             spec="USB-C · ASR6502 + SX1262 · 868 MHz · connettore batteria a passo 1,25 mm («SH1.25»)",
             dims="40,64 × 22,86 mm · pad 2 × 11 a passo 2,54 mm",
             warn="<b>Heltec ha dismesso la serie CubeCell</b> (chip ASR6502 fuori produzione): nei negozi europei è "
                  "esaurita e nessuna fonte online conferma di avere la V2. Firmware, millefori e case sono fatti su questa "
                  "scheda: ordinala per prima, chiedi al venditore la <b>foto del connettore</b> (deve essere USB-C) e valuta "
                  "una scheda di riserva.",
             note="Deve essere la <b>V2</b> (USB-C). La prima revisione (micro-USB, 41,5 × 25 mm) richiede "
                  "<code>--board CubeCell-Board</code> e non entra nella millefori così com'è."),
        dict(id="n-lipo", qty=4, price=6, f1=2,
             name="Batteria Li-Po 1S 3,7 V 803040",
             spec="803040 · 1000 mAh · con protezione PCM · cavo 2 poli a <b>passo 1,25 mm</b>",
             dims="40 × 30 × 8 mm · connettore 1,25 mm (non PH2.0, non XH2,54)",
             note="3 + 1 di scorta. Verificare la polarità col multimetro prima di inserirla "
                  "(docs/ASSEMBLAGGIO.md §2.6)."),
        dict(id="n-ant-lora", qty=3, price=4, f1=1,
             name="Antenna LoRa 868 MHz (nodi)",
             spec="868 MHz · <b>SMA maschio</b> · gomma 5–8 cm",
             note="Esterna al contenitore: nel vano sentina l'antenna interna non basta."),
        dict(id="n-pigtail", qty=3, price=3, f1=1,
             name="Pigtail IPEX → SMA passaparete (nodi)",
             spec="come il gateway: u.FL maschio → SMA femmina bulkhead, RG178, 15–20 cm",
             dims="bussola SMA da 6,35 mm"),
        dict(id="n-sht31", qty=3, price=20, f1=1,
             name="Adafruit SHT31-D (STEMMA QT)",
             spec="Adafruit SHT31-D Temperature &amp; Humidity Breakout · prod. <b>2857</b> · indirizzo 0x44",
             dims="25,40 × 17,78 mm · 4 fori a 2,54 mm dai bordi",
             note="Una per nodo, montata nella testina ventilata esterna. Le quote sono quelle dei file Eagle ufficiali "
                  "Adafruit (la scheda prodotto ne indica di sbagliate)."),
        dict(id="n-ina219", qty=2, price=14.5, f1=0,
             name="Adafruit INA219 (STEMMA QT)",
             spec="Adafruit INA219 Current Sensor Breakout 26 V ±3,2 A · prod. <b>904</b> · indirizzi 0x40/0x41",
             dims="25,40 × 20,32 mm",
             note="Solo nodo batterie (servizi + motore)."),
        dict(id="n-ds18b20", qty=2, price=3, f1=0,
             name="Sonda DS18B20 stagna",
             spec="capsula in acciaio Ø6 × 50 mm · cavo 1–2 m · 3 fili",
             note="Una per il serbatoio + una di scorta. I colori dei fili cambiano tra produttori."),
        dict(id="n-float", qty=2, price=45, f1=0,
             name="Galleggianti sentina",
             spec="<b>2 fili · senza mercurio · protetti per vano motore («ignition protected», ISO 8846)</b>",
             note="Uno al livello basso, uno al livello alto. Il Rule-A-Matic 35A è il modello a 2 fili senza fusibile "
                  "(il 40A ha 3 fili: non va bene così com'è)."),
        dict(id="n-perf", qty=1, price=10, f1=1,
             name="Millefori",
             spec="basetta senza piste («protoboard») 10 × 15 cm · fori 1 mm · passo 2,54",
             dims="da ogni basetta 3 strisce 43,18 × 33,02 mm (17 × 13 fori)",
             note="Non usare millefori a strisce: cortocircuitano i pin."),
        dict(id="n-hdr-m", qty=3, price=2.5, f1=1,
             name="Pin header maschi 2,54 mm",
             spec="barre 1 × 40 · pin lunghi 6 mm + corti 3 mm",
             note="Per nodo: 2 × 11 pin saldati alla HTCC-AB01 + 4 pin per il connettore della testina; sul T-Beam "
                  "4 pin (3V3, GND, 21, 22). Il kit in elenco contiene anche le femmine della voce seguente."),
        dict(id="n-hdr-f", qty=3, price=2.5, f1=1,
             name="Pin header femmina 2,54 mm",
             spec="barre 1 × 40 · <b>corpo 8,5 mm</b> (l'altezza standard delle barre femmine da 2,54 mm)",
             dims="corpo 8,5 mm: rialza la scheda di circa 11 mm sulla millefori",
             note="Due barre da 11 per nodo + 4 pin per il connettore della testina. L'altezza del corpo non è scritta "
                  "nelle schede: controllala a calendario quando arriva."),
        dict(id="n-wire", qty=1, price=41, f1=1,
             name="Filo per ponticelli",
             spec="filo rigido AWG 26–28 (Kynar / brugola) · 2 colori · 10 m",
             note="L'unico filo AWG 28 trovato in Europa è costoso: in alternativa vanno bene le anime del cavo marino "
                  "2 × 0,5 mm² già in lista (§3), più rigide da piegare ma entrano nei fori da 1 mm."),
        dict(id="n-res", qty=1, price=3, f1=0,
             name="Resistenze 4,7 kΩ",
             spec="4,7 kΩ 1/4 W, confezione (+ 56 kΩ opzionali per CC1/CC2 del gateway)",
             note="Pull-up 1-Wire per il DS18B20 (una per nodo sentina)."),
        dict(id="n-qwiic", qty=4, price=2.5, f1=1,
             name="Cavi Qwiic / STEMMA QT",
             spec="JST SH 1,0 mm 4 poli: <b>500 mm × 3</b> (testine) + <b>100 mm × 1</b> (catena INA219)",
             dims="la spina JST SH passa dal pressacavo PG5",
             note="La spina entra nel connettore QT della SHT31; l'altra estremità si taglia e si salda su 4 pin. "
                  "I 500 mm li fa SparkFun; Adafruit arriva a 400 mm. Il cavo è sottile (≈ 1,5 mm): dentro al pressacavo "
                  "serve una guaina termorestringente da 3 mm, altrimenti la guarnizione non stringe."),
        dict(id="n-sh125", qty=1, price=6, f1=1,
             name="Cavo 1,25 mm 2 poli (SH1.25)",
             spec="prolunga maschio–femmina 10–20 cm, con passo <b>1,25 mm</b>",
             note="Per prolungare o invertire la polarità della batteria."),
    ]),
    dict(id="cab", num="3", title="Cablaggio, protezioni, fissaggi", sub="", items=[
        dict(id="c-cab2x05", qty=1, price=23, f1=0, name="Cavo stagnato 2 × 0,5 mm²",
             spec="bipolare in rame stagnato multifilo 2 × 0,5 mm², 20 m",
             note="Galleggianti (2 corse ≤ 5 m) e le due code con fusibile per gli INA219, più eventualmente i "
                  "ponticelli. I negozi nautici partono dal 2 × 0,75 mm²: questo è un cavo stagnato generico (UL2464), "
                  "adatto ai segnali dei galleggianti."),
        dict(id="c-cab3x05", qty=1, price=14, f1=0, name="Cavo stagnato 3 × 0,5 mm²",
             spec="tripolare in rame stagnato 3 × 0,5 mm², 5 m",
             note="Nodo batterie: servizi +, motore +, massa comune."),
        dict(id="c-cab2x075", qty=1, price=15, f1=0, name="Cavo marino stagnato 2 × 0,75 mm²",
             spec="bipolare marino stagnato 2 × 0,75 mm² (12 m)",
             note="Alimentazione 12/24 V del gateway (dal fusibile al contenitore). Questo è un cavo nautico vero "
                  "(Skyllermarks RKUB); avanza per sostituire il 2 × 0,5 se lo vuoi certificato."),
        dict(id="c-fuseholder", qty=1, price=11, f1=0, name="Portafusibili stagni",
             spec="portafusibile in linea <b>IP67 per fusibile 5 × 20 mm</b>, confezione da 10 (ne servono 3)",
             note="Uno per il gateway (1 A), due per il nodo batterie (0,5 A). I portafusibili a lama ATO non hanno "
                  "fusibili da 0,5 A: restare sul 5 × 20 mm."),
        dict(id="c-fuses", qty=1, price=10, f1=0, name="Fusibili 5 × 20",
             spec="1 A × 4 e 0,5 A × 4 (5 × 20 mm, tipo T)",
             note="Vicino al punto di prelievo, non lontano dalla batteria."),
        dict(id="c-glands", qty=1, price=18, f1=1, name="Pressacavi IP68 assortiti",
             spec="nylon IP68 con <b>filetto 10 mm</b>: PG5 × 10 · PG7 × 6 · PG9 × 2",
             dims="fori nel case: PG5 10,5 · PG7 13,0 · PG9 15,5 mm (parete + rinforzo 4 mm)",
             warn="I <b>PG5</b> non si trovano più né in Europa né su Amazon (i kit partono dal PG7). Al loro posto va "
                  "il pressacavo metrico <b>M10</b>: stesso foro da 10–10,5 mm, basta il filetto da almeno 7 mm e il campo "
                  "cavi 3–6 mm. In alternativa ordinare i PG5 dalla Cina.",
             note="Servono PG5 × 7 (3 testine, 3 cavi testina, sonda), PG7 × 3 (2 galleggianti, cavo batterie), PG9 × 1."),
        dict(id="c-cord", qty=1, price=18, f1=1, name="Cordoncino guarnizione Ø2 mm",
             spec="cordoncino in silicone 50–60 Shore A, 2 m",
             dims="Ø 2,0 mm (solco nel coperchio 2,6 × 1,56 mm)",
             note="324 mm per ogni nodo, 375 mm gateway, 116 mm testina."),
        dict(id="c-screws", qty=1, price=60, f1=1, name="Viti inox A2/A4",
             spec="M3 × 8 autofilettanti × 50 · M2 × 6 autofilettanti × 50 · 4 × 16–20 svasate × 20",
             note="Coperchi (44), millefori (12), moduli, T-Beam, orecchie. In ferramenta costano circa la metà: i "
                  "link sono per chi ordina tutto online."),
        dict(id="c-ties", qty=1, price=12, f1=1, name="Fascette nylon",
             spec="100 × 2,5 mm e 200 × 4,8 mm (set)",
             note="Buck converter (galleria sotto il piano), cavo USB-C del gateway, fasci cavi."),
        dict(id="c-foam", qty=1, price=9, f1=1, name="Biadesivo in schiuma",
             spec="nastro biadesivo in schiuma 10–12 mm o velcro adesivo",
             note="Fissa la Li-Po sul fondo della vaschetta."),
        dict(id="c-shrink", qty=1, price=16, f1=1, name="Guaina termorestringente con colla",
             spec="kit assortito Ø 1,5–6 mm <b>con colla interna</b>",
             note="Ogni saldatura all'aperto: guaina con colla, mai nastro."),
        dict(id="c-grease", qty=1, price=12, f1=0, name="Grasso al silicone dielettrico",
             spec="tubetto, per guarnizioni e O-ring dei pressacavi"),
        dict(id="c-silica", qty=1, price=10, f1=0, name="Bustine silica gel",
             spec="sachetti da 1 g, set 20–50",
             note="Una per contenitore; sostituire a ogni apertura."),
        dict(id="c-sealant", qty=1, price=17, f1=0, name="Sigillante neutro marino",
             spec="MS polymer o silicone neutro (marino)",
             note="Passaggio cavi nello scafo, teste delle viti a tenuta."),
        dict(id="c-altape", qty=1, price=25, f1=0, name="Nastro alluminio + isolante",
             spec="nastro di alluminio + gomma o schiuma isolante",
             note="La sonda DS18B20 si fissa a contatto della parete del serbatoio."),
    ]),
    dict(id="stl", num="4", title="Stampa 3D", sub="PETG, ~350 g", items=[
        dict(id="p-petg", qty=1, price=16, f1=1, name="Filamento PETG",
             spec="PETG 1,75 mm, 1 kg (o ASA se esposto al sole)",
             note="Ne servono circa 350 g per tutte le scatole. PETG, non PLA: in un gavone caldo ammorbidisce."),
        dict(id="p-tpu", qty=0, price=14, f1=0, opt=True, name="TPU (facoltativo)",
             spec="TPU 1,75 mm, bobina piccola 100–250 g",
             note="Solo per i tappi dei fori inutilizzati."),
        dict(id="stl-collaudo", qty=1, price=0, f1=1, name="collaudo_fori.stl — pezzo di collaudo",
             spec="prova da 10 minuti di tutti i diametri di foro, <b>da stampare prima</b>",
             dims="78 × 26 × 7 mm",
             note="Stampalo con le stesse impostazioni dei pezzi grandi e prova pressacavi, jack SMA e viti."),
        dict(id="stl-nodo-min", qty=1, price=0, f1=1, name="nodo_base_minima.stl — nodo cabina",
             spec="1 pressacavo PG5 (etichetta <b>4</b>, testina SHT31) + jack SMA",
             dims="129,8 × 84,1 × 26,4 mm · chiuso 120,8 × 83,8 × 30,0 mm"),
        dict(id="stl-nodo-pie", qty=1, price=0, f1=0, name="nodo_base_piena.stl — nodo sentina",
             spec="2 PG7 (<b>1</b>, <b>2</b> galleggianti) + 2 PG5 (<b>3</b> sonda, <b>4</b> testina) + jack SMA",
             dims="129,8 × 84,1 × 26,4 mm"),
        dict(id="stl-nodo-bat", qty=1, price=0, f1=0, name="nodo_base_batterie.stl — nodo batterie",
             spec="PG7 (<b>BAT</b>, cavo dei due INA219) + PG5 (<b>4</b> testina) + jack SMA",
             dims="129,8 × 84,1 × 26,4 mm"),
        dict(id="stl-nodo-cop", qty=3, price=0, f1=1, name="nodo_coperchio.stl — coperchio nodo",
             spec="uguale per tutte le basi nodo · 8 viti M3 · guarnizione 324 mm",
             dims="120,8 × 83,8 × 5,5 mm"),
        dict(id="stl-testina", qty=3, price=0, f1=1, name="sht31_testina_base.stl — testina SHT31",
             spec="scatola ventilata, 1 pressacavo PG5 · 4 viti M3 · guarnizione 116 mm",
             dims="65,3 × 41,0 × 24,4 mm · chiusa 56,3 × 41,0 × 28,0 mm"),
        dict(id="stl-testina-cop", qty=3, price=0, f1=1, name="sht31_testina_coperchio.stl — coperchio testina",
             spec="4 viti M3", dims="56,3 × 41,0 × 5,5 mm"),
        dict(id="stl-gw", qty=1, price=0, f1=1, name="gateway_base.stl — contenitore T-Beam",
             spec="vasca 18650 · vaschetta buck con galleria per fascetta · PG9 (<b>12V</b>) + 2 jack SMA (<b>LORA</b>, <b>GPS</b>)",
             dims="157,8 × 82,1 × 32,4 mm · chiuso 148,8 × 81,8 × 36,0 mm"),
        dict(id="stl-gw-cop", qty=1, price=0, f1=1, name="gateway_coperchio.stl — coperchio gateway",
             spec="8 viti M3 · guarnizione 375 mm", dims="148,8 × 81,8 × 5,5 mm"),
        dict(id="stl-tappi", qty=0, price=0, f1=0, opt=True, name="tappo_PG5.stl, tappo_PG7.stl — tappi (facoltativi)",
             spec="solo se stampi una base «piena» e lasci fori inutilizzati",
             dims="PG5 16,5 × 16,5 × 10,4 mm · PG7 19,0 × 19,0 × 10,4 mm"),
    ]),
    dict(id="too", num="5", title="Attrezzi", sub="una tantum — salta se li hai già", items=[
        dict(id="t-dmm", qty=1, price=157, f1=1, name="Multimetro con fondo scala µA",
             spec="UNI-T UT61E+ (o Brymen BM235/BM869)",
             note="Per la corrente di sonno del nodo (attesa 10–15 µA), le tensioni e la polarità della Li-Po. "
                  "Il UT61E+ in ferramenta (Leroy Merlin) costa circa 109 €."),
        dict(id="t-iron", qty=1, price=77, f1=1, name="Saldatore con punta fine + stagno",
             spec="Pinecil v2 o Miniware TS101 · punta conica 0,5–1 mm · stagno 0,5–0,6 mm con anima",
             note="Per il Pinecil servono anche l'alimentatore USB-C PD 65 W (venduto a parte) e una punta TS-B2: la "
                  "conica in dotazione di solito basta. Serve lo stagno: 50–100 g durano anni."),
        dict(id="t-heatgun", qty=1, price=21, f1=0, name="Pistola termica",
             spec="piccola, 300 W, per guaina termorestringente e formatura"),
        dict(id="t-stripper", qty=1, price=30, f1=1, name="Spelafili per filo sottile",
             spec="<b>Engineer PA-06</b> (cavo Ø 0,4–1,45 mm, 30–18 AWG)",
             note="Il PA-09 è una crimpapressa, non uno spelafili. Per il cavo da 0,75 mm² basta uno spelafili comune."),
        dict(id="t-crimp", qty=1, price=20, f1=0, name="Crimapressa + capicorda",
             spec="crimapressa a cricco autoregolante per capicorda isolati 0,25–1,5 mm² + kit capicorda",
             note="Per i capicorda dei morsetti dell'INA219 e del buck."),
        dict(id="t-caliper", qty=1, price=26, f1=1, name="Calibro digitale",
             spec="150 mm, risoluzione 0,01 mm, acciaio inox",
             note="Per verificare le quote dei pezzi stampati e dei componenti."),
        dict(id="t-bits", qty=1, price=29, f1=1, name="Punte elicoidali",
             spec="HSS <b>1,6 · 2,5 · 3,2 · 4,0 mm</b>",
             note="3,2 mm per i fori della millefori (l'unica che serve davvero); i set da 1 a 10 mm hanno 2,5 e "
                  "4,0 ma non 1,6 e 3,2: quelle due si comprano singole."),
        dict(id="t-usbc", qty=2, price=6, f1=2, name="Cavi USB-C dati",
             spec="USB-C ↔ USB-C <b>con dati</b> (non solo carica), 0,5–1 m, buona qualità",
             note="Per programmare HTCC-AB01 V2 e T-Beam dal Mac, che ha solo porte USB-C."),
        dict(id="t-psu", qty=1, price=22, f1=1, name="Alimentatore da banco 12 V",
             spec="alimentatore da tavolo 12 V, ≥ 2 A, con spina 5,5 × 2,1 mm + adattatore a morsetti a vite",
             note="Per regolare e collaudare il buck prima di montarlo (oppure la batteria di bordo)."),
        dict(id="t-load", qty=1, price=4, f1=1, name="Resistenza di carico",
             spec="10 Ω 5 W (o lampada auto)",
             note="Prova del buck a 0,5 A."),
    ]),
    dict(id="srv", num="6", title="Server e opzioni", sub="", items=[
        dict(id="s-vps", qty=1, price=5.5, f1=1, name="VPS Linux con Docker",
             spec="Hetzner Cloud (istanza più piccola) oppure Contabo, DigitalOcean",
             note="Al mese, più IVA. Serve già per la prova a banco del gateway: il firmware parla solo HTTPS."),
        dict(id="s-domain", qty=0, price=10, f1=0, opt=True, name="Dominio (facoltativo)",
             spec="un dominio o un sottodominio con certificato Let's Encrypt automatico via Caddy",
             note="Hai già <b>sealink.dev</b>: basta un sottodominio (per esempio <code>barca.sealink.dev</code>), "
                  "quindi questa voce costa 0 €. Un dominio nuovo è da rinnovare ogni anno."),
        dict(id="s-router", qty=1, price=50, f1=0, name="Router 4G «saponetta»",
             spec="Huawei E5576 (oppure Teltonika RUT241, quattro volte tanto), con SIM",
             note="Solo se a bordo non c'è già Wi-Fi: il gateway si collega al suo Wi-Fi."),
        dict(id="s-sim", qty=1, price=3, f1=0, name="SIM dati IoT/M2M",
             spec="SIM IoT a consumo, senza canone: il gateway usa pochi MB al mese",
             note="Al mese (canone zero, tariffa a consumo). Deve avere copertura nelle zone di navigazione."),
        dict(id="s-solar", qty=0, price=18, f1=0, opt=True, name="Pannello solare nodo (facoltativo)",
             spec="6 V, 1–2 W (max 7 V a vuoto), con cavo per il pin VS della HTCC-AB01",
             note="Solo se un nodo resta irraggiungibile per anni."),
        dict(id="s-oled", qty=0, price=10, f1=0, opt=True, name="OLED 0,96\" SSD1306 (facoltativo)",
             spec="display OLED I2C per T-Beam",
             note="Il firmware non lo usa."),
    ]),
]

MEASURES = [
    ("Heltec HTCC-AB01 <b>V2</b>", "40,64 × 22,86 mm · pad 2 × 11 a passo 2,54 mm (file distanti 20,28 mm) · "
     "USB-C sul lato corto · connettore batteria a passo 1,25 mm"),
    ("LilyGO T-Beam V1.2", "PCB 100,13 × 32,89 × 1,5 mm · portacellula 77,1 × 21 × 15 mm · USB-C sul lato lungo"),
    ("Cella 18650", "lunghezza totale ≤ 69 mm (con protezione), Ø 18,4 mm"),
    ("Li-Po 803040", "40 × 30 × 8 mm — la vaschetta nel nodo è larga 30,5 mm tra le costole"),
    ("Adafruit SHT31-D STEMMA QT (2857)", "25,40 × 17,78 mm · fori Ø2,5 a 2,54 mm dai bordi"),
    ("Adafruit INA219 STEMMA QT (904)", "25,40 × 20,32 mm · fori Ø2,5 a 2,54 mm dai bordi"),
    ("Adafruit LIS3DH (2809)", "17,78 × 25,40 mm · fori Ø2,5 a 2,54 mm dai bordi"),
    ("Buck converter", "PCB ≤ 44,6 × 22,0 mm (vaschetta del gateway)"),
    ("Barre di pin", "passo 2,54 mm · femmina con corpo 8,5 mm (rialza la scheda di circa 11 mm)"),
    ("Millefori", "passo 2,54 mm, fori 1 mm · strisce 43,18 × 33,02 mm"),
    ("Pressacavi", "filetto 10 mm (parete + rinforzo 4 mm) · fori PG5 10,5 · PG7 13,0 · PG9 15,5 mm"),
    ("Jack SMA passaparete", "bussola da 6,35 mm (foro 6,5 mm)"),
    ("Cordoncino guarnizione", "Ø 2,0 mm (solco 2,6 × 1,56 mm)"),
    ("Cavo della testina", "JST SH 1,0 mm 4 poli (la spina passa dal pressacavo PG5)"),
]

# ----------------------------------------------------------------- shopping links
# Shared lists: the same antenna and the same pigtail are used by the gateway
# and by the three nodes.
ANT_LORA = [
    L("Nettigo (PL)", "https://nettigo.eu/products/antenna-868-mhz-5-dbi-sma-great-for-lora-modules", "V1", "",
      "stilo 195 mm, 5 dBi, SMA maschio"),
    L("Getic", "https://www.getic.com/product/jcg401-straight-compact-mobile-antenna-2-dbi-42746", "V1",
      "€ 2,07 + IVA", "JCG401: 53,7 × 10,5 mm, 2 dBi"),
    L("TinyTronics (NL)",
      "https://www.tinytronics.nl/en/communication-and-signals/wireless/antennas/868mhz/jcg401-868mhz-antenna-small-sma",
      "V2", "€ 1,75", "JCG401: 53,7 × 10,5 mm"),
    L("Amazon.it", "https://www.amazon.it/dp/B0GTL175J8", "V1", "€ 10,99 / 2 pz", "2 antenne 868 MHz SMA + cavo IPEX"),
]
PIGTAIL = [
    L("Amazon.de · 4 pezzi", "https://www.amazon.de/dp/B0GT4RCD7S?th=1", "V1", "€ 5,33",
      "Olinn U.FL/IPEX → SMA femmina passaparete, RG178 15 cm, con dadi e rondelle — variante «15 cm, Pack of 4»"),
    L("Amazon.de · 5 pezzi", "https://www.amazon.de/dp/B0B9RXM7TB?th=1", "V1", "€ 10,99",
      "TUOLNK U.FL → SMA femmina, RG178 20 cm (dado non indicato)"),
    L("Amazon.de · 5 pezzi", "https://www.amazon.de/dp/B0GYLRV1HJ", "V1", "€ 7,43",
      "pigtail U.FL → SMA femmina, RG178 15 cm"),
    L("Farnell", "https://it.farnell.com/rf-solutions/cba-uflsma20/female-sma-bulkhead-to-ufl-200mm/dp/4690779", "V2",
      "", "RF Solutions CBA-UFLSMA20, 20 cm, bulkhead"),
]
GLAND_KIT = L("Amazon.it", "https://www.amazon.it/dp/B09XGNLD4B", "V1", "€ 11,99 / 50 pz",
              "kit PG7 / PG9 / PG11 / PG13,5 / PG16 / PG19")

LINKS = {
    # --- filament (PETG / TPU)
    "p-petg": [
        L("Bambu Lab (EU)", "https://eu.store.bambulab.com/products/petg-basic", "V1", "€ 15,99 / kg",
          "PETG Basic: variante «with spool», colore a piacere"),
        L("Prusa3D", "https://www.prusa3d.com/product/prusament-petg-jet-black-1kg-nfc?country=IT&currency=eur", "V1",
          "€ 28,04 / kg", "Prusament PETG Jet Black 1 kg"),
    ],
    "p-tpu": [
        L("Amazon.de", "https://www.amazon.de/dp/B078JFGZZT", "V1", "€ 13,99 / 250 g",
          "SainSmart TPU 95A, nero; spedisce in Italia"),
        L("Conrad", "https://www.conrad.com/en/p/spectrum-filaments-80262-s-flex-90a-filament-tpu-clexible-1-75-mm-250-g-jet-black-black-1-pc-s-3216520.html",
          "V2", "", "Spectrum S-Flex 90A, 250 g"),
    ],
    # --- gateway
    "g-tbeam": [
        L("Tindie (LilyGO)", "https://www.tindie.com/products/lilygo/lilygo-t-beam-v12-esp32-neo-m8n-gnss-lora-sx1262",
          "V1", "$ 37,41 + IVA", "variante «SX1262 868Mhz»"),
        L("Amazon.it (LILYGO)", "https://www.amazon.it/dp/B0CZ6VD25C", "V1", "€ 38,00",
          "variante «868Mhz» (non 433Mhz)"),
        L("AliExpress", "https://www.aliexpress.com/item/4001287221970.html", "V2", "", "LilyGO T-Beam V1.2 SX1262"),
    ],
    "g-18650": [
        L("NKON (NL)", "https://www.nkon.nl/novat/xtar-18650-2600mah-protected.html", "V1", "€ 5,75",
          "XTAR 18650 2600 mAh protetta, 18,4 × 68,5 mm"),
    ],
    "g-buck": [
        L("AliExpress", "https://www.aliexpress.com/item/1005008319059787.html", "V1", "€ 1,75",
          "buck 5–60 V → 5 V 2 A, PCB 24 × 17 mm — variante «5V»"),
        L("Amazon.it", "https://www.amazon.it/dp/B0H69XPRMB", "V1", "€ 18,75 / 5 pz",
          "LM2596HVS 60 V (misure non indicate)"),
        L("Amazon.it", "https://www.amazon.it/dp/B0HFKDW9CP", "V2", "€ 12,80 / 5 pz", "LM2596HV «Mini-360»"),
        L("ElectroDragon", "https://www.electrodragon.com/product/xl7015-dc-dc-buck-module-5-80v-input", "V1", "$ 1",
          "XL7015 80 V, 36 × 19 mm, 0,8 A"),
    ],
    "g-usbc90": [
        L("Amazon.it", "https://www.amazon.it/dp/B0CWQ593V2", "V1", "€ 8,99 / 6 pz",
          "USB-C maschio 90°, 4 pad, 25 cm"),
        L("Amazon.it", "https://www.amazon.it/dp/B0DZG5V41S", "V1", "€ 31,65",
          "6 fili con CC1/CC2, 30 cm (angolo non indicato)"),
        L("Amazon.it", "https://www.amazon.it/dp/B0CWQ6GKTN", "V2", "", "connettori USB-C a saldare"),
    ],
    "g-lis3dh": [
        L("Adafruit (US)", "https://www.adafruit.com/product/2809", "V1", "$ 4,95 + spedizione", "prod. 2809"),
        L("Robot-Italy", "https://robot-italy.com/products/2809-adafruit-lis3dh-triple-axis-accelerometer-2g-4g-8g-16g",
          "V2", "€ 7,25", "prod. 2809"),
    ],
    "g-pigtail": PIGTAIL,
    "g-ant-lora": [
        L("Electrokit (SE)", "https://www.electrokit.com/en/antenna-868mhz-3dbi-sma", "V1", "55 SEK",
          "BAT BW868JWX10: 868 MHz, 3 dBi, lungo 105 mm, SMA maschio, a snodo"),
        L("Reichelt (DE)", "https://www.reichelt.de/de/de/shop/produkt/lora_868_mhz_antenne_sma_3_dbi_omnidirektional_kippgelenk-236860",
          "V1", "€ 13,50", "Delock 89769: 868 MHz, 3 dBi, lungo 13,5 cm, a snodo"),
    ] + ANT_LORA,
    "g-ant-gps": [
        L("Soldered (HR)", "https://soldered.com/products/active-gps-antenna-sma-connector", "V1", "€ 12,95",
          "attiva 28 dB, cavo 3 m, base magnetica"),
        L("TinyTronics (NL)",
          "https://www.tinytronics.nl/en/communication-and-signals/wireless/antennas/gps/jca001-active-gnss-gps-antenna-3m-sma",
          "V2", "€ 5,75", "JCA001, attiva, cavo 3 m"),
        L("TME", "https://www.tme.eu/en/details/gps-sma-a/gps-and-gsm-car-antennas/jc-antenna/jca001-sma-a", "V2",
          "", "JCA001-SMA-A"),
    ],
    "g-dupont": [
        L("Amazon.it", "https://www.amazon.it/dp/B0HGBVY3N9", "V1", "€ 6,55", "20 cavetti da 20 cm"),
        L("Amazon.it", "https://www.amazon.it/dp/B0DQ4W56KK", "V2", "€ 8,99", "set di cavetti jumper"),
        L("Amazon.it", "https://www.amazon.it/dp/B0DLPCQHB5", "V2", "€ 10,17", "set di cavetti jumper"),
    ],
    "g-pg9": [
        GLAND_KIT,
        L("Amazon.it", "https://www.amazon.it/dp/B07Y9VZGL9", "V2", "€ 9,49 / 30 pz", "PG9, cavi 4–8 mm"),
    ],
    # --- nodes
    "n-ab01": [
        L("AliExpress · Heltec IOT Store", "https://www.aliexpress.com/item/1005006912809211.html", "V1", "€ 31,09",
          "variante «v1 868 Dev-Board»: versione USB non indicata in pagina, chiedi prima"),
        L("AliExpress · 2 pezzi", "https://www.aliexpress.com/item/1005005586099697.html", "V1", "€ 49,69 / 2 pz",
          "«Dev-Board Type-C» — variante «2pc V1 863-928»"),
        L("Amazon.de", "https://www.amazon.de/dp/B0G51N4BJK", "V1", "€ 23,99",
          "venduta come «AB01 V2», USB-C: al momento non disponibile"),
        L("Heltec", "https://heltec.org/project/htcc-ab01-v2/", "V1", "", "scheda ufficiale: serie dismessa"),
    ],
    "n-lipo": [
        L("Amazon.it", "https://www.amazon.it/dp/B0DPZNZ4D6", "V1", "€ 25,23 / 4 pz",
          "variante «1000*4»: 803040 1000 mAh, spina PH1.25"),
        L("Amazon.it", "https://www.amazon.it/dp/B0GJSH4J3S", "V2", "€ 13,97", "803040 1000 mAh"),
        L("Amazon.it", "https://www.amazon.it/dp/B0G5NM9YJ4", "V2", "€ 16,99", "803040 1000 mAh"),
    ],
    "n-ant-lora": ANT_LORA,
    "n-pigtail": PIGTAIL,
    "n-sht31": [
        L("Robot-Italy", "https://robot-italy.com/en/products/2857-adafruit-sensirion-sht31-d", "V1", "€ 20,42",
          "prod. 2857, STEMMA QT"),
        L("Adafruit (US)", "https://www.adafruit.com/product/2857", "V1", "$ 13,95 + spedizione", "prod. 2857"),
        L("Melopero", "https://melopero.com/en/products/adafruit-sensiron-sht31-d-temperature-humidity-sensor-breakout",
          "V1", "", "prod. 2857"),
    ],
    "n-ina219": [
        L("Robot-Italy", "https://robot-italy.com/products/904-ina219-high-side-dc-current-sensor-breakout-26v-3-2a-max",
          "V2", "€ 14,57", "prod. 904"),
        L("Adafruit (US)", "https://www.adafruit.com/product/904", "V1", "$ 9,95 + spedizione", "prod. 904"),
        L("RS Components", "https://ex-en.rs-online.com/product/adafruit-industries/904/70460612", "V2", "", "prod. 904"),
    ],
    "n-ds18b20": [
        L("Amazon.it", "https://www.amazon.it/dp/B0H7GH4HB3", "V1", "€ 12,49 / 4 pz", "DS18B20 stagna"),
        L("FuturaNet", "https://futuranet.it/prodotto/sensore-temperatura-impermeabile-con-ds18b20/", "V2", "",
          "DS18B20 impermeabile"),
        L("AliExpress", "https://it.aliexpress.com/item/1005007271202880.html", "V2", "", "DS18B20 waterproof"),
    ],
    "n-perf": [
        L("Amazon.it", "https://www.amazon.it/dp/B0FDQ5KGF4", "V1", "€ 9,99 / 2 pz",
          "10 × 15 cm, fori 1 mm, passo 2,54"),
        L("Amazon.it", "https://www.amazon.it/dp/B0HKG42GWY", "V2", "€ 15,99 / 2 pz", "millefori 10 × 15 cm"),
        L("Hobby Components (UK)", "https://hobby-components.com/prototyping/542-10-x-15-universal-single-sided-pcb",
          "V2", "£ 1,24", "10 × 15 cm, fori 1 mm"),
    ],
    "n-hdr-m": [
        L("Amazon.it", "https://www.amazon.it/dp/B0H9SCSG3S", "V1", "€ 13,99", "kit: 25 barre maschio + 25 femmina da 40 pin"),
        L("Amazon.it", "https://www.amazon.it/dp/B09MYBRW3F", "V2", "€ 18,99 / 10 pz", "Chanzon 40 pin × 10"),
        L("Robot-Italy", "https://robot-italy.com/en/products/2665-0-100-2-54-mm-breakaway-male-header-1x40-pin-straight-red",
          "V1", "€ 1,98", "Pololu 1 × 40 maschio (esaurito)"),
    ],
    "n-hdr-f": [
        L("Amazon.it", "https://www.amazon.it/dp/B0H9SCSG3S", "V1", "€ 13,99", "stesso kit: 25 femmine + 25 maschi"),
        L("PlexiShop", "https://plexishop.it/en/contact-strips/7097-1x40-female-round-contact-strip-2-54-mm.html", "V1",
          "€ 0,83–0,93", "femmina 1 × 40, contatti tondi"),
        L("Robot-Italy", "https://robot-italy.com/products/prt-00115-female-headers", "V2", "", "SparkFun PRT-00115"),
    ],
    "n-wire": [
        L("Amazon.it", "https://www.amazon.it/dp/B006C4A1WU", "V1", "€ 40,63 / 30 m", "Jonard 28 AWG Kynar, blu"),
        L("Amazon.it", "https://www.amazon.it/dp/B006C4A6P2", "V2", "€ 44,54 / 30 m", "Jonard 28 AWG Kynar, rosso"),
    ],
    "n-res": [
        L("Amazon.it", "https://www.amazon.it/dp/B075RGFHWX", "V1", "€ 2,50 / 50 pz", "4,7 kΩ 1/4 W 1 %"),
        L("Amazon.it", "https://www.amazon.it/dp/B0FCLMP9QC", "V1", "€ 6,99 / 100 pz",
          "56 kΩ (facoltativi, per CC1/CC2) — variante «1/4W 56KΩ»"),
    ],
    "n-qwiic": [
        L("Robot-Italy", "https://robot-italy.com/en/products/prt-14429-qwiic-cable-500mm", "V2", "€ 2,85",
          "SparkFun PRT-14429, 500 mm (servono 3)"),
        L("TME", "https://www.tme.eu/rs/en/details/sf-prt-14429/sets-and-accessories/sparkfun-electronics/prt-14429",
          "V2", "", "SparkFun PRT-14429, 500 mm"),
        L("Adafruit (US)", "https://www.adafruit.com/product/4210", "V1", "$ 0,95",
          "STEMMA QT / Qwiic 100 mm (serve 1), prod. 4210"),
    ],
    "n-sh125": [
        L("Amazon.it", "https://www.amazon.it/dp/B0BNF7S31C", "V1", "€ 5,89", "5 paia, 15 cm"),
        L("Amazon.it", "https://www.amazon.it/dp/B06WGM9W7S", "V2", "", "cavi 1,25 mm 2 poli"),
        L("Amazon.it", "https://www.amazon.it/dp/B0CNW51GCZ", "V2", "", "cavi 1,25 mm 2 poli"),
    ],
    # --- wiring, fasteners, sealing
    "n-float": [
        L("Albin Pump · Moory", "https://www.moory.it/p/interruttore-a-galleggiante-per-pompa-di-sentina-elettrica-albin-pump-bilge-float-switch-12-24-30-v/",
          "V1", "€ 36,56", "Albin Pump 12/24/32 V, ISO 8846 (in ordinazione, 3–6 giorni)"),
        L("Rule · ProMarineShop", "https://www.promarineshop.it/prodotto/rule-35a-galleggiante-per-pompe-di-sentina/",
          "V1", "€ 43,47", "Rule-A-Matic 35A, senza mercurio (protezione vano motore non dichiarata in pagina)"),
        L("Rule · Hattink (NL)", "https://www.hattink-thermoparts.com/312", "V1", "€ 55,88",
          "Rule-A-Matic 35A: pagina dichiara ISO 8846 / Ignition Protected"),
        L("SVB Marine", "https://www.svb-marine.it/it/p/rule-interruttore-a-galleggiante-rule-a-matic-14-a.html", "V2",
          "€ 49,05", "Rule-A-Matic 35A"),
    ],
    "c-cab2x05": [
        L("Amazon.it", "https://www.amazon.it/dp/B0DXVDRHW8", "V1", "€ 23,39 / 20 m",
          "UL2464 2 × 0,52 mm², rame stagnato — variante «20AWG-2C, 20 m»"),
        L("Amazon.it", "https://www.amazon.it/dp/B07Y1V13HW", "V1", "€ 12,99 / 20 m", "CARLITS 2 × 0,5 mm² stagnato"),
        L("eBay.it", "https://www.ebay.it/itm/389377119993", "V2", "€ 19,30", "CARLITS 20AWG 20 m 2 × 0,5 mm²"),
    ],
    "c-cab3x05": [
        L("Amazon.it", "https://www.amazon.it/dp/B0G3NZVZTN", "V1", "€ 13,99 / 5 m",
          "AOHEWEI 3 × 0,5 mm², rame stagnato — variante «3 fili 0,5 mm², 5 m»"),
        L("Amazon.it", "https://www.amazon.it/dp/B0DXTVQQJG", "V1", "€ 16,79 / 5 m", "HuLuWa UL2464 3 × 0,52 mm²"),
        L("Amazon.it", "https://www.amazon.it/dp/B0FCLVTM7P", "V2", "€ 19,99 / 8 m", "UL2464 20AWG 3 × 0,5 mm²"),
    ],
    "c-cab2x075": [
        L("Moory (IT)", "https://www.moory.it/p/cavo-stagnato-skyllermarks-rkub-bipolare-2-x-0-75-mm%C2%B2-12-metri-nero-rosso/",
          "V1", "€ 14,53 / 12 m", "Skyllermarks RKUB 2 × 0,75 mm², cavo marino stagnato"),
        L("Amazon.it", "https://www.amazon.it/dp/B0G3H3QM1X", "V2", "€ 13,99 / 5 m",
          "AOHEWEI 18AWG 2 × 0,75 mm² stagnato (generico)"),
        L("Moory (IT)", "https://www.moory.it/p/cavo-in-rame-stagnato-skyllermarks-rkub-tondo-bipolare-2-x-0-75-mm%C2%B2-25-metri-rosso-nero/",
          "V2", "€ 29,06 / 25 m", "Skyllermarks RKUB 2 × 0,75 mm², rotolo da 25 m"),
    ],
    "c-fuseholder": [
        L("Amazon.it", "https://www.amazon.it/dp/B0HRKGN2HW", "V1", "€ 6,22 + 5 spedizione / 10 pz",
          "portafusibile in linea IP67 per 5 × 20 mm — variante «10 pezzi»"),
        L("SVB Marine", "https://www.svb-marine.it/it/blue-sea-ato-portafusibile-in-line.html", "V2", "€ 12,95",
          "Blue Sea 5065 in linea ATO IP67 (i fusibili ATO partono da 1 A)"),
        L("Amazon.it", "https://www.amazon.it/dp/B0HRY3WNRH", "V2", "€ 14,43 / 5 pz", "portafusibili in linea ATO «grado marino» IP67"),
    ],
    "c-fuses": [
        L("Amazon.it", "https://www.amazon.it/dp/B09FLKGZ2M", "V1", "€ 9,99 / 60 pz",
          "BOJACK assortimento 5 × 20 mm tipo T (0,5 A × 5, 1 A × 5) — variante «T»"),
        L("Amazon.it", "https://www.amazon.it/dp/B0D2HPLCDV", "V2", "€ 10,49", "Electraline 61428, 200 fusibili 5 × 20 mm"),
        L("Amazon.it", "https://www.amazon.it/dp/B07KQ46H6K", "V2", "€ 10,99", "Gebildet 5 portafusibili + 150 fusibili"),
    ],
    "c-glands": [
        GLAND_KIT,
        L("Amazon.it", "https://www.amazon.it/dp/B0FX9SPV93", "V2", "€ 7,99 / 25 pz", "PG7, cavi 3–6,5 mm"),
        L("Amazon.it · M10", "https://www.amazon.it/dp/B0FP8J7HT9", "V1", "non disponibile",
          "Tunejoy M10 × 20, filetto 8 mm, cavi 3–6 mm, IP68 (al momento senza offerta)"),
        L("AliExpress · M8–M16", "https://www.aliexpress.com/item/1005011886581965.html", "V2", "",
          "kit pressacavi IP68 da M8 a M25: prendere gli M10"),
    ],
    "c-cord": [
        L("O-Ring Stocks (NL)", "https://www.o-ring-stocks.eu/o-ring-cord-2mm-vmq-mvq-silicone-fda-ec19352004-60-shore-a-red-ors194686-per-meter",
          "V1", "€ 9,00 / m", "VMQ silicone 60 Shore A, Ø 2 mm (ordina 2 m)"),
        L("Gteek", "https://www.gteek.com/en/60-sha-vmq-silicone-o-ring-cord-2-00-mm", "V2", "",
          "cordone silicone 60 ShA, Ø 2 mm"),
        L("Amazon.it", "https://www.amazon.it/dp/B09739YGNW", "V2", "€ 21,12 / 5 m",
          "cordone silicone Ø 2 mm, 70 ShA (più duro)"),
    ],
    "c-screws": [
        L("Amazon.it · M3 × 8 × 100", "https://www.amazon.it/dp/B0CTD2BJQS", "V1", "€ 28,43",
          "inox A4 a flangia — variante «M3*8*7»"),
        L("Amazon.it · M2 × 6 × 50", "https://www.amazon.it/dp/B0FQ2ZYY2F", "V1", "€ 20,83",
          "inox 304 svasate — variante «M2 x 6 mm»"),
        L("Amazon.it · M2 × 6 × 50", "https://www.amazon.it/dp/B0CSRRLWG6", "V1", "€ 14,60", "DTGN, inox 304, svasate"),
        L("Linea Nautica · M4 × 16 × 8", "https://www.lineanauticaservices.com/articolo/viti-testa-svasata-piana-con-cava-esagonale-iso-10642-dadi/?id=7111&features=793424416",
          "V1", "€ 3,50", "inox A4 con dadi (3 confezioni)"),
        L("Nautica Store · M4 × 16 × 8", "https://www.nauticastoreitalia.it/articolo/viti-testa-svasata-piana-din-965-dadi/?id=3882&features=796504016",
          "V1", "€ 3,32", "inox A4 con dadi, DIN 965"),
    ],
    "c-ties": [
        L("Leroy Merlin · 100 × 2,5", "https://www.leroymerlin.it/prodotti/fascette-nere-100x2-5-mm-sacchetto-da-100-unita-nylon-di-alta-qualita-84536827.html",
          "V2", "€ 4,73 / 100", ""),
        L("Leroy Merlin · 200 × 4,8", "https://www.leroymerlin.it/prodotti/fascette-nere-200x4-8-mm-sacchetto-da-100-unita-nylon-di-alta-qualita-84542453.html",
          "V2", "€ 7,69 / 100", ""),
        L("Amazon.it", "https://www.amazon.it/dp/B0BFWJZ4KW", "V1", "€ 11,39 / 500",
          "Amazon Basics 100–300 mm, larghezze non indicate"),
    ],
    "c-foam": [
        L("AdesiviSicurezza.it", "https://www.adesivisicurezza.it/it/nastri-biadesivi-vhb/244-nastro-3m-vhb-biadesivo-schiuma-acrilica-automotive-intero-ed-esterno-3mt.html",
          "V1", "€ 8,95", "3M VHB 10 mm × 3 m — variante «10mm x 3 Metri»"),
        L("Leroy Merlin", "https://www.leroymerlin.it/prodotti/nastro-biadesivo-3m-vhb-in-schiuma-acrilica-per-interno-ed-esterno-10mm-x-3-metri-91688656.html",
          "V2", "", "3M VHB 10 mm × 3 m"),
    ],
    "c-shrink": [
        L("Amazon.it", "https://www.amazon.it/dp/B0HBQ72RMC", "V1", "€ 15,99",
          "Ø 1,6–6,4 mm, 2 m per misura, 3:1 con colla"),
        L("Amazon.it", "https://www.amazon.it/dp/B0C65V4T2P", "V1", "€ 10,99 / 400 pz",
          "Vinabo 3:1 con colla, Ø 2,4–19 mm (manca l'1,5 mm)"),
        L("Amazon.it", "https://www.amazon.it/dp/B0GDFGJRF8", "V2", "€ 16,99 / 400 pz", "Eventronic 4:1 con colla"),
    ],
    "c-grease": [
        L("Amazon.it", "https://www.amazon.it/dp/B0FH4JZ23H", "V1", "€ 8,99", "AstraVox, tubo 30 g, per O-ring"),
        L("Amazon.it", "https://www.amazon.it/dp/B00ZM9AA22", "V1", "€ 11,90", "CFG, tubo 125 ml"),
        L("Amazon.it", "https://www.amazon.it/dp/B0BCQK7LV1", "V2", "€ 10,99", "Prounol, 100 ml"),
    ],
    "c-silica": [
        L("Amazon.it", "https://www.amazon.it/dp/B09L1PDNSN", "V1", "€ 10,09 / 50", "Sentinel Home, bustine da 1 g"),
        L("Amazon.it", "https://www.amazon.it/dp/B0CTGN5KYN", "V2", "€ 10,49 / 100", "Lens-Aid 1 g, con indicatore"),
        L("Amazon.it", "https://www.amazon.it/dp/B0D4Z21QJF", "V1", "€ 6,95", "Control Garden 1 g (conteggio incerto)"),
    ],
    "c-sealant": [
        L("NauticaItalia", "https://nauticaitalia.com/manutenzione-e-vernici/sigillanti-e-colle-nautiche/zucchini-polymar-ms-950-bianco-290-ml-sigillante-marino-adesivo-strutturale",
          "V1", "€ 16,95", "Zucchini Polymar MS 950 bianco 290 ml, MS polymer marino"),
        L("Amazon.it", "https://www.amazon.it/dp/B0BDT785H4", "V1", "€ 13,02", "Cofan sigillante MS polimero bianco 290 ml"),
        L("Amazon.it", "https://www.amazon.it/dp/B0FB464ZB8", "V1", "€ 12,19",
          "Bostik FIXPRO MSP 104 Auto e Barche, 290 ml — solo nero"),
        L("Amazon.it", "https://www.amazon.it/dp/B06Y4DJSMJ", "V1", "€ 34,90",
          "Innotec Adheseal bianco, MS polymer, 290 ml"),
        L("Amazon.it", "https://www.amazon.it/dp/B004X7PEL6", "V1", "€ 20,00",
          "Sikaflex 291i bianco 300 ml (poliuretanico, non MS)"),
    ],
    "c-altape": [
        L("Amazon.it · alluminio", "https://www.amazon.it/dp/B0C3WD5SKD", "V1", "€ 12,49",
          "tesa 60652, 50 mm × 10 m — variante «50 mm x 10 m»"),
        L("Amazon.it · isolante", "https://www.amazon.it/dp/B0H7WSZHKV", "V1", "€ 12,32",
          "SeKi nastro EPDM 20 × 4 mm, 10 m"),
        L("Amazon.it · alluminio", "https://www.amazon.it/dp/B09MDNPT13", "V2", "€ 8,36", "Lumonic 50 mm × 25 m"),
    ],
    # --- tools
    "t-dmm": [
        L("Amazon.it", "https://www.amazon.it/dp/B08NPJ58W3", "V1", "€ 157,27", "UNI-T UT61E+ (venditore terzo)"),
        L("Amazon.de", "https://www.amazon.de/dp/B08NDLYLY3", "V1", "non disponibile", "UNI-T UT61E+"),
    ],
    "t-iron": [
        L("Eles Shop (NL)", "https://eleshop.eu/pinecil-smart-mini-portable-soldering-iron.html", "V1",
          "€ 33,53 + IVA", "Pinecil v2 (solo saldatore)"),
        L("alimentatore 65 W PD", "https://eleshop.eu/compact-2-port-65w-pd-gan-fast-charging-usb-c-adapter.html",
          "V1", "€ 20,66 + IVA", "serve per il Pinecil v2"),
        L("Amazon.it · stagno", "https://www.amazon.it/dp/B08CRP4PYM", "V1", "€ 10,99",
          "stagno Sn99Ag0.3Cu0.7 senza piombo, 0,6 mm, 60 g"),
        L("Amazon.it · punta", "https://www.amazon.it/dp/B07NQ8ZS35", "V1", "€ 14,20",
          "punta conica TS-B2 per Pinecil / TS100 (se non è in dotazione)"),
        L("informaticaIT", "https://www.informaticait.it/en/19487-pine64-pinecil-v2-portable-soldering-iron-usb-c-pd-or-dc-jack-up-to-88-w-100-400-c-with-st-b2-tip-pinecil-bb2.html",
          "V2", "€ 109,30", "Pinecil v2, venditore italiano"),
    ],
    "t-heatgun": [
        L("Amazon.it", "https://www.amazon.it/dp/B09FYZKFWQ", "V1", "€ 21,14", "mini pistola termica 300 W"),
        L("Evolt", "https://www.evolt.eu/products/300-w-heat-gun-for-heat-shrink-tubing", "V2", "€ 29,90",
          "300 W per guaina termorestringente"),
    ],
    "t-stripper": [
        L("TME", "https://www.tme.eu/en/details/fut.pa-06/strippers-for-wire-cable/engineer/pa-06/", "V1",
          "~€ 30 + IVA", "Engineer PA-06, spelafili"),
    ],
    "t-crimp": [
        L("Amazon.it", "https://www.amazon.it/dp/B0GSZGT3SQ", "V1", "€ 19,99",
          "crimapressa a cricco autoregolante per capicorda 0,25–1,5 mm²"),
        L("Amazon.it · con 1280 capicorda", "https://www.amazon.it/dp/B0GRG4RPJT", "V1", "€ 19,99",
          "HSC8 6-6A + capicorda 0,5–10 mm² + spelafili"),
        L("Amazon.it · 6 in 1", "https://www.amazon.it/dp/B0DSB7TWL3", "V1", "€ 49,49",
          "Preciva, 6 matrici sostituibili + 405 terminali"),
    ],
    "t-caliper": [
        L("Utensileria Online", "https://www.utensileriaonline.it/strumenti-di-misura-c-28/calibri-ventesimali-c-28_181/calibri-digitali-c-28_181_184/calibro-digitale-vogel-germany-0150mm-centesimale-p-29874.php",
          "V1", "€ 26,13", "Vogel Germany 0–150 mm, 0,01 mm, acciaio inox"),
        L("Tutto Ferramenta", "https://www.tuttoferramenta.it/prodotto/calibro-digitale-vogel-da-0-a-150-mm-display-lcd-acciaio-inox-finitura-satinato/05472000",
          "V1", "€ 30,50", "Vogel 202002, acciaio inox"),
        L("Net Utensili", "https://www.netutensili.com/product/vogel-germany-calibro-digitale-a-corsoio-di-precisione-elettronico-202002-a-vite/",
          "V1", "€ 31,00", "Vogel 202002 con vite di bloccaggio"),
    ],
    "t-bits": [
        L("Amazon.it · 3,2 mm", "https://www.amazon.it/dp/B078W4LRYQ", "V1", "€ 12,46 / 10 pz",
          "Bosch HSS PointTeQ 3,2 × 36 × 65 mm"),
        L("Amazon.it · 1,6 mm", "https://www.amazon.it/dp/B003S7V6L4", "V1", "€ 2,37 / 10 pz",
          "HSS-TiN DIN 338N Ø 1,6 mm — variante «Ø 1.6 mm»"),
        L("Amazon.it · set 1–10 mm", "https://www.amazon.it/dp/B010NV9UHY", "V1", "€ 13,99",
          "19 punte HSS da 1 a 10 mm (2,5 e 4,0 inclusi)"),
        L("Amazon.it · set 1–13 mm", "https://www.amazon.it/dp/B0761K1KCY", "V1", "€ 26,99",
          "Bosch Professional 25 punte 1–13 mm"),
    ],
    "t-usbc": [
        L("Amazon.it · 2 pezzi", "https://www.amazon.it/dp/B09LCD851Z", "V1", "€ 11,99",
          "Anker 333 USB-C ↔ USB-C, 0,9 m — variante «3 FT, 2-Pieces» (dati USB 2.0)"),
        L("Amazon.it", "https://www.amazon.it/dp/B07PLSDPYN", "V1", "€ 6,64", "UGREEN USB-C ↔ USB-C, 1 m, dati 480 Mbps"),
        L("Amazon.it", "https://www.amazon.it/dp/B0DCNY4K5V", "V1", "€ 19,00",
          "Apple cavo USB-C 1 m (ricarica e dati USB 2.0)"),
    ],
    "t-psu": [
        L("Amazon.it", "https://www.amazon.it/dp/B07F382QXZ", "V1", "€ 13,09",
          "alimentatore 12 V 2 A, spina 5,5 × 2,1 mm"),
        L("Conrad.it", "https://www.conrad.it/it/p/mean-well-gst25a12-p1j-alimentatore-da-tavolo-tensione-fissa-12-v-2-08-a-25-w-3306647.html",
          "V1", "€ 18,84 + IVA", "Mean Well GST25A12-P1J, 12 V 2,08 A, spina 5,5 × 2,1"),
        L("Amazon.it · adattatore a morsetti", "https://www.amazon.it/dp/B0FTZDWBYG", "V1", "€ 8,42",
          "spina e presa 5,5 × 2,1 mm con morsetti a vite"),
        L("VeroLED", "https://veroled.it/distribuzione/meanwell/p/gst25a12-p1j/", "V1", "€ 12,77 + IVA",
          "Mean Well GST25A12-P1J"),
    ],
    "t-load": [
        L("Amazon.it", "https://www.amazon.it/dp/B0HS4KJX34", "V1", "€ 7,99 / 10 pz", "DTGN 10 Ω 5 W cemento ceramico"),
        L("Amazon.it", "https://www.amazon.it/dp/B0CR4H8TSG", "V1", "€ 4,10 / 5 pz", "resistenza ceramica 10 Ω 5 W"),
        L("Amazon.it", "https://www.amazon.it/dp/B0FG25S9BR", "V1", "€ 14,49 / 10 pz", "10 Ω 5 W cemento ceramico"),
    ],
    # --- server and options
    "s-vps": [
        L("Hetzner Cloud", "https://www.hetzner.com/cloud/", "V1", "da € 5,49 + IVA / mese",
          "istanza «Regular Performance» più piccola"),
    ],
    "s-domain": [
        L("Infomaniak", "https://www.infomaniak.com/en/domains", "V1", "", "domini: prezzi nel sito (IVA esclusa)"),
    ],
    "s-router": [
        L("Amazon.it", "https://www.amazon.it/dp/B07Z5LWMNZ", "V1", "€ 49,98",
          "Huawei E5576-320, 4G Cat 4, sbloccato (senza SIM)"),
        L("Amazon.it", "https://www.amazon.it/dp/B07TL2HGCH", "V1", "€ 49,98",
          "Huawei E5576-320, LTE 150 Mbps, fino a 16 dispositivi"),
        L("Bechtle · RUT241", "https://www.bechtle.com/it/shop/router-teltonika-rut241-industrial-4g--4831521--p", "V1",
          "€ 234,23", "Teltonika RUT241 industriale, con alimentatore e 4 antenne"),
        L("MediaWorld · RUT241", "https://www.mediaworld.it/it/product/_router-wlan-teltonika-rut241-137304571.html",
          "V1", "€ 216,31", "Teltonika RUT241 (venditore terzo)"),
    ],
    "s-solar": [
        L("Amazon.it · 2 pezzi", "https://www.amazon.it/dp/B0BTC38DC3", "V1", "€ 17,66",
          "2 pannelli 6 V 2 W da 120 × 110 mm"),
        L("Melopero", "https://melopero.com/products/small-6v-1w-solar-panel-silver", "V1", "€ 33,95",
          "Adafruit AD3809: 6 V 1,2 W, 113 × 89 mm, IP67, con spina DC"),
        L("Amazon.it · 2 pezzi", "https://www.amazon.it/dp/B0F15Y9FXN", "V1", "€ 25,59",
          "2 pannelli 6 V 2 W, 136 × 110 mm, cavo da 1 m"),
    ],
    "s-oled": [
        L("Amazon.it · 2 pezzi", "https://www.amazon.it/dp/B0HNRT1WXK", "V1", "€ 9,98",
          "OLED 0,96\" SSD1306 I2C 128 × 64, 4 pin"),
        L("Amazon.it · ELEGOO × 3", "https://www.amazon.it/dp/B0FKLXL3DY?th=1", "V1", "€ 13,99",
          "OLED 0,96\" I2C 128 × 64, indirizzo 0x3C"),
        L("Amazon.it · AZDelivery × 3", "https://www.amazon.it/dp/B01L9GC470?th=1", "V1", "€ 19,07",
          "AZDelivery OLED 0,96\" SSD1306 I2C — variante «3 pezzi»"),
    ],
    "s-sim": [
        L("Things Mobile", "https://www.thingsmobile.com/it/privati/sim-card-gratuita/piani", "V1",
          "0,12 € / MB · 1 € / mese", "SIM IoT a consumo, attivazione 5 €, nessun canone"),
    ],
}

# Local files for the printed parts: (stl name, preview name)
FILES = {
    "stl-collaudo": ("collaudo_fori", "collaudo_fori"),
    "stl-nodo-min": ("nodo_base_minima", "nodo_base_minima"),
    "stl-nodo-pie": ("nodo_base_piena", "nodo_base_piena"),
    "stl-nodo-bat": ("nodo_base_batterie", "nodo_base_batterie"),
    "stl-nodo-cop": ("nodo_coperchio", "nodo_coperchio"),
    "stl-testina": ("sht31_testina_base", "sht31_testina_base"),
    "stl-testina-cop": ("sht31_testina_coperchio", "sht31_testina_coperchio"),
    "stl-gw": ("gateway_base", "gateway_base"),
    "stl-gw-cop": ("gateway_coperchio", "gateway_coperchio"),
    "stl-tappi": ("tappo_PG5", "tappo_PG5"),
}

V_LABEL = {"V1": "scheda prodotto verificata", "V2": "link comparso nei risultati di ricerca, scheda non aperta",
           "V3": "solo pagina di ricerca: prodotto da confermare", "F": "file nel progetto"}
V_MARK = {"V1": "✓", "V2": "~", "V3": "?", "F": ""}

# Variable overrides for the dark palette (declarations only).
DARK = r"""--bg:#0f1720;--card:#17232e;--ink:#e3ebf2;--muted:#9db0c0;--line:#2a3a48;--acc:#5cc3e0;--acc2:#8fd6ea;
 --ok:#4fc08d;--soft:#1d2d3a;--dim:#e3b775;--meta:#1b2935;--top1:#12566f;--top2:#0c3d50;
 --box:#17232e;--boxline:#56707f;--partial:#182a22;--chip:#17232e;--btn:#17232e;
 --notice:#2a2412;--noticebd:#5c4a1c;--warnbg:#3a1e1a;--warnink:#f3b9b0"""

# Dark colours apply when the system asks for them (unless the page is pinned to
# light) or when the page is pinned to dark.
CSS = r"""
:root{--bg:#eef3f7;--card:#fff;--ink:#15283b;--muted:#586b7d;--line:#d8e1e9;--acc:#0b6e8a;--acc2:#0a5168;
--ok:#1f8a5b;--warn:#a56a12;--bad:#b3261e;--soft:#e7f1f5;--dim:#7a4b12;--meta:#fafcfd;--top1:var(--acc);--top2:var(--acc2)}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
background:var(--bg);color:var(--ink)}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto;padding:0 16px}
.top{position:sticky;top:0;z-index:5;background:linear-gradient(180deg,var(--top1),var(--top2));color:#fff;
box-shadow:0 2px 10px rgba(0,0,0,.22)}
.top .wrap{padding-top:10px;padding-bottom:10px}
.top h1{margin:0;font-size:20px;line-height:1.2}
.top h1 small{font-weight:400;opacity:.85;font-size:14px}
.sub{margin:4px 0 8px;font-size:14px;opacity:.95}
.bar{height:6px;background:rgba(255,255,255,.22);border-radius:3px;overflow:hidden}
.bar div{height:100%;width:0;background:#bfe9a6;transition:width .25s}
.ctrl{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-top:8px;font-size:14px}
.ctrl label{display:flex;gap:6px;align-items:center;cursor:pointer;user-select:none}
.ctrl button{font:inherit;font-size:13px;padding:4px 10px;border-radius:6px;border:1px solid rgba(255,255,255,.55);
background:transparent;color:#fff;cursor:pointer}
.ctrl button:hover{background:rgba(255,255,255,.14)}
main .wrap{padding-top:16px;padding-bottom:60px}
.notice{background:var(--notice,#fff7e6);border:1px solid var(--noticebd,#f0d49a);border-radius:10px;padding:10px 14px;margin:0 0 14px;font-size:14.5px}
.legend{font-size:13px;color:var(--muted);margin:-6px 0 14px}
.legend b{color:var(--ink)}
.hint{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:9px 14px;margin:0 0 14px;font-size:14px}
details.ms{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:0 0 18px;overflow:hidden}
details.ms summary{cursor:pointer;padding:11px 14px;font-weight:600;list-style:none}
details.ms summary::before{content:"▸ ";color:var(--acc)}details.ms[open] summary::before{content:"▾ "}
details.ms table{width:100%;border-collapse:collapse;font-size:14px}
details.ms td{padding:7px 14px;border-top:1px solid var(--line);vertical-align:top}
details.ms td:first-child{width:34%;white-space:nowrap;font-weight:600}
.sec{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 18px;overflow:hidden}
.sec>h2{margin:0;padding:12px 16px;display:flex;align-items:baseline;gap:10px;font-size:18px;background:var(--soft)}
.sec>h2 .num{display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;background:var(--acc);
color:#fff;font-size:15px}
.sec>h2 small{font-weight:400;color:var(--muted);font-size:14px}
.meta{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center;padding:7px 16px;font-size:13.5px;color:var(--muted);
border-bottom:1px solid var(--line);background:var(--meta)}
.meta .done-tag{color:var(--ok);font-weight:700}
.meta button{margin-left:auto;font:inherit;font-size:12.5px;padding:2px 9px;border-radius:6px;border:1px solid var(--line);
background:var(--btn,#fff);color:var(--acc);cursor:pointer}
.item{display:grid;grid-template-columns:34px 1fr;gap:4px 8px;padding:12px 16px 12px 12px;border-bottom:1px solid var(--line);
transition:opacity .2s}
.item:last-child{border-bottom:0}
.item .tick{padding-top:2px}
.item input[type=checkbox]{position:absolute;opacity:0;width:1px;height:1px}
.item .box{display:block;width:26px;height:26px;border:2px solid var(--boxline,#9fb2c0);border-radius:7px;background:var(--box,#fff);cursor:pointer;
position:relative;transition:all .12s}
.item .box:hover{border-color:var(--acc)}
.item input:focus-visible+.box{outline:3px solid rgba(11,110,138,.35);outline-offset:2px}
.item input:checked+.box{background:var(--ok);border-color:var(--ok)}
.item input:checked+.box::after{content:"";position:absolute;left:8px;top:4px;width:6px;height:12px;border:solid #fff;
border-width:0 3px 3px 0;transform:rotate(45deg)}
.row1{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:baseline}
.row1 .qty{font-size:13px;font-weight:700;color:#fff;background:var(--acc);border-radius:5px;padding:1px 7px;white-space:nowrap}
.row1 .qty.opt{background:#8a98a5}
.row1 h3{margin:0;font-size:16.5px;flex:1 1 200px}
.row1 .price{margin-left:auto;font-weight:700;white-space:nowrap;color:var(--acc2)}
.row1 .f1{font-size:11.5px;font-weight:700;color:#fff;background:#2e7d6b;border-radius:4px;padding:1px 6px;
letter-spacing:.02em;align-self:center}
.spec,.dims,.note{margin:4px 0 0;font-size:14px}
.spec{color:var(--ink)}.spec b{color:var(--acc2)}
.dims{color:var(--dim);border-left:3px solid var(--dim);padding-left:8px}.dims span{font-weight:700}.dims b{color:inherit}
.note{color:var(--muted);font-size:13.5px}
.warn{margin:8px 0 0;padding:7px 10px;border-left:4px solid var(--bad);border-radius:6px;
font-size:13.5px;color:var(--warnink,#7a1f18);background:var(--warnbg,#fdf0ee)}
.warn b{color:inherit}
code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);padding:1px 4px;border-radius:4px}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:9px}
.links a{display:inline-flex;flex-direction:column;min-width:150px;padding:6px 10px 6px 12px;border:1px solid var(--line);
border-left:4px solid var(--acc);border-radius:8px;background:var(--chip,#fbfdfe);font-size:13.5px;line-height:1.3;position:relative}
.links a:hover{text-decoration:none;border-color:var(--acc);background:var(--soft)}
.links a b{font-size:14px}.links a small{color:var(--muted);font-size:12.5px}
.links a .v{position:absolute;right:6px;top:5px;font-style:normal;font-weight:700;font-size:12px}
.links a.v1 .v{color:var(--ok)}.links a.v2 .v{color:var(--warn)}.links a.v3 .v{color:var(--bad)}
.links a.v3{border-left-color:var(--bad)}
.thumbs{display:flex;flex-wrap:wrap;gap:8px;margin-top:9px}
.thumbs a{flex:0 0 auto;line-height:0}
.thumbs img{height:92px;border:1px solid var(--line);border-radius:8px;background:#fff}
.item.done .thumbs{display:none}
.links a.file{border-left-color:#6b7f92}
.bought{display:inline-flex;align-items:center;gap:10px;margin-top:8px;font-size:13.5px;color:var(--muted)}
.bought .st{width:30px;height:30px;border-radius:50%;border:1px solid var(--line);background:var(--btn,#fff);font-size:18px;
line-height:1;color:var(--acc);cursor:pointer}
.bought .st:hover{background:var(--soft)}
.bought .cnt{min-width:64px;text-align:center;font-weight:700;color:var(--ink)}
.item.done .row1 h3,.item.done .spec,.item.done .dims,.item.done .note{text-decoration:line-through;color:var(--muted)}
.item.done .links,.item.done .bought{display:none}
.item.partial{background:var(--partial,#fbfdf8)}
.item[hidden]{display:none}
.total{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:6px 16px;margin:0 0 18px}
.total table{width:100%;border-collapse:collapse;font-size:14.5px}
.total td{padding:7px 0;border-top:1px solid var(--line)}
.total tr:first-child td{border-top:0}.total td:last-child{text-align:right;font-weight:700}
.total tr.grand td{font-size:16px;color:var(--acc2)}
footer{font-size:13px;color:var(--muted);padding-bottom:40px}
footer code{font-size:12px}
@media (max-width:640px){
 .top h1{font-size:17px}.sub{font-size:13px}.ctrl{font-size:13px}
 .item{grid-template-columns:30px 1fr;padding:10px 10px 10px 8px}
 .links a{flex:1 1 100%}
 details.ms td:first-child{white-space:normal;width:auto}
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){__DARK__}}
:root[data-theme="dark"]{__DARK__}
@media print{
 .top{position:static}.ctrl,.bought,.meta button,.links a .v{display:none}
 body{background:#fff}.item,.sec,details.ms{break-inside:avoid}
 .item .box{border-color:#333}.item.done .box{background:#fff}
 a{color:#000}.links a{border:1px solid #999}
}
"""
CSS = CSS.replace("__DARK__", DARK.strip())

JS = r"""
(function(){
  // Not 'sealink-spesa-v1': that key belongs to docs/SPESA-LISTA.html, which stores
  // {itemId: 0|1|2}; both pages live on the file:// origin.
  var KEY='sealink-spesa-links-v1';
  function $(s,r){return (r||document).querySelector(s)}
  function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))}
  var state={bought:{},hideDone:false,showOpt:true,f1only:false,theme:''};
  try{var s=JSON.parse(localStorage.getItem(KEY));if(s&&typeof s==='object'){state.bought=s.bought||{};state.hideDone=!!s.hideDone;
    state.showOpt=s.showOpt!==false;state.f1only=!!s.f1only;
    state.theme=(s.theme==='light'||s.theme==='dark')?s.theme:'';}}catch(e){}
  function applyTheme(){document.documentElement.setAttribute('data-theme',state.theme);
    $('#theme').textContent='Tema: '+(state.theme==='light'?'chiaro':state.theme==='dark'?'scuro':'automatico')}
  function save(){try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){}}
  function euro(n){return '€ '+n.toLocaleString('it-IT',{minimumFractionDigits:0,maximumFractionDigits:2})}
  function maxOf(it){return Math.max(1,+it.dataset.qty)}
  function itemEls(sec){return $$('.item',sec)}
  function render(){
    var tNeed=0,tSpent=0,tDone=0,tReq=0;
    $$('.sec').forEach(function(sec){
      var need=0,spent=0,done=0,req=0,any=false;
      itemEls(sec).forEach(function(it){
        var qty=+it.dataset.qty,price=+it.dataset.price,opt=it.dataset.opt==='1';
        var b=Math.max(0,Math.min(state.bought[it.dataset.id]||0,maxOf(it)));
        var isDone=qty>0?b>=qty:b>0;
        var cb=$('input[type=checkbox]',it);if(cb.checked!==isDone)cb.checked=isDone;
        it.classList.toggle('done',isDone);
        it.classList.toggle('partial',qty>1&&b>0&&b<qty);
        var c=$('.cnt',it);
        if(c)c.textContent=qty>0?b+' / '+qty+' acquistat'+(b===1?'o':'i'):(b?'acquistato':'facoltativo');
        var show=true;
        if(state.hideDone&&isDone)show=false;
        if(!state.showOpt&&opt)show=false;
        if(state.f1only&&!(+it.dataset.f1>0))show=false;
        it.hidden=!show;if(show)any=true;
        if(qty>0){req++;need+=price*qty;spent+=price*b;if(isDone)done++}else{spent+=price*b}
      });
      sec.hidden=!any;tNeed+=need;tSpent+=spent;tDone+=done;tReq+=req;
      $('.sec-prog',sec).textContent=done+' / '+req;
      $('.sec-prog',sec).classList.toggle('done-tag',req>0&&done===req);
      $('.sec-spent',sec).textContent=euro(spent);
      $('.sec-need',sec).textContent=euro(need);

      var cell=$('#totals .t-'+sec.id.replace('sec-',''));if(cell)cell.textContent=euro(spent)+' spesi · '+euro(need)+' stimati';
    });
    $('#k-done').textContent=tDone;$('#k-req').textContent=tReq;
    $('#k-spent').textContent=euro(tSpent);$('#k-need').textContent=euro(tNeed);
    $('#k-left').textContent=euro(Math.max(0,tNeed-tSpent));
    $('#totals .t-all').textContent=euro(tNeed)+' · '+euro(tSpent);
    $('#bar').style.width=(tReq?100*tDone/tReq:0)+'%';
    $('#hideDone').checked=state.hideDone;$('#showOpt').checked=state.showOpt;$('#f1only').checked=state.f1only;
    $('#f1hint').hidden=!state.f1only;
  }
  function setBought(id,n){state.bought[id]=n;save();render()}
  document.addEventListener('change',function(e){
    var t=e.target;
    if(t.id==='hideDone'||t.id==='showOpt'||t.id==='f1only'){
      if(t.id==='hideDone')state.hideDone=t.checked;if(t.id==='showOpt')state.showOpt=t.checked;if(t.id==='f1only')state.f1only=t.checked;
      save();render();return}
    var it=t.closest&&t.closest('.item');if(!it||t.type!=='checkbox')return;
    setBought(it.dataset.id,t.checked?maxOf(it):0);
  });
  document.addEventListener('click',function(e){
    var b=e.target.closest&&e.target.closest('button.st');if(!b)return;
    var it=b.closest('.item'),m=maxOf(it),cur=Math.max(0,Math.min(state.bought[it.dataset.id]||0,m));
    setBought(it.dataset.id,Math.max(0,Math.min(m,cur+(+b.dataset.d))));
  });
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('.meta button.all');if(!a)return;
    itemEls(a.closest('.sec')).forEach(function(it){if(!it.hidden)setBought(it.dataset.id,maxOf(it))});
  });
  // Two-step confirmation instead of confirm(): native dialogs block the page
  // and are unreliable when the file is opened from disk.
  var resetArm=0;
  $('#reset').addEventListener('click',function(){
    var b=this;
    if(Date.now()<resetArm){resetArm=0;state.bought={};save();render();b.textContent='Azzera';return}
    resetArm=Date.now()+4000;b.textContent='Sicuro? Clicca di nuovo';
    setTimeout(function(){if(Date.now()>=resetArm)b.textContent='Azzera'},4000);
  });
  $('#print').addEventListener('click',function(){window.print()});
  $('#theme').addEventListener('click',function(){
    state.theme=state.theme===''?'light':state.theme==='light'?'dark':'';save();applyTheme()});
  function flash(b,msg){var t='Copia ciò che manca';b.textContent=msg;setTimeout(function(){b.textContent=t},2500)}
  function copyBySelection(txt){
    var ta=document.createElement('textarea');ta.value=txt;ta.setAttribute('readonly','');
    ta.style.cssText='position:fixed;top:-1000px;left:-1000px;opacity:0';
    document.body.appendChild(ta);ta.select();ta.setSelectionRange(0,ta.value.length);
    var ok=false;try{ok=document.execCommand('copy')}catch(e){ok=false}
    document.body.removeChild(ta);return ok;
  }
  $('#copy').addEventListener('click',function(){
    var lines=[];$$('.item').forEach(function(it){var q=+it.dataset.qty,b=Math.min(state.bought[it.dataset.id]||0,Math.max(1,q));
      if(q-b>0){var h=$('h3',it),sp=$('.spec',it),a=$('.links a',it);
        lines.push('×'+(q-b)+' '+(h?h.textContent:'')+' — '+(sp?sp.textContent:'')+(a&&/^https?:/.test(a.href)?' — '+a.href:''))}});
    var txt='sealink — ancora da comprare\n'+lines.join('\n'),b=this;
    function fallback(){flash(b,copyBySelection(txt)?'Copiato ('+lines.length+' voci)':'Copia non riuscita')}
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(function(){flash(b,'Copiato ('+lines.length+' voci)')},fallback)}
    else fallback();
  });
  applyTheme();
  render();
})();
"""


def esc(s):
    return html.escape(s, quote=True)


def link_html(lk):
    cls = {"V1": "v1", "V2": "v2", "V3": "v3", "F": "file"}[lk["v"]]
    title = lk.get("title") or V_LABEL[lk["v"]]
    small = " · ".join(x for x in (lk.get("price"), lk.get("variant")) if x)
    mark = V_MARK[lk["v"]]
    return (f'<a class="{cls}" target="_blank" rel="noopener noreferrer" href="{esc(lk["url"])}" '
            f'title="{esc(title)}"><b>{esc(lk["shop"])}</b>'
            + (f"<small>{esc(small)}</small>" if small else "")
            + (f'<i class="v">{mark}</i>' if mark else "") + "</a>")


def plain(s):
    return re.sub(r"<[^>]+>", "", s).strip()


def item_html(it, is_print):
    qty, opt, f1 = it["qty"], it.get("opt", False), it.get("f1", 0)
    name_plain = plain(it["name"])
    links = list(LINKS.get(it["id"], []))
    thumbs = ""
    if it["id"] in FILES:
        stl, prev = FILES[it["id"]]
        links += [F("STL", f"../case/stl/{stl}.stl"), F("quote", "../case/QUOTATURA.md")]
        if it["id"] == "stl-tappi":
            links += [F("STL PG7", "../case/stl/tappo_PG7.stl")]
        links += [F("istruzioni di stampa", "../case/README.md")]
        shots = [(n, lab) for n, lab in ((prev, "dall'alto"), (prev + "_retro", "da sotto"),
                                         (prev + "_sezioni", "sezioni")) for _ in (0,)
                 if os.path.exists(os.path.join(ROOT, "case", "anteprime", n + ".png"))]
        thumbs = '<div class="thumbs">' + "".join(
            f'<a href="../case/anteprime/{n}.png" target="_blank" rel="noopener noreferrer" '
            f'title="{esc(name_plain)} — vista {lab} ingrandita">'
            f'<img loading="lazy" src="../case/anteprime/{n}.png" alt="{esc(name_plain)} — vista {lab}"></a>'
            for n, lab in shots) + "</div>"
    elif not links and not is_print:
        links.append(dict(shop="Ricerca", url="", v="V3", price="", variant=""))
    total = qty * it["price"]
    price_txt = "da stampare" if thumbs else (
        f"~€{total:g}" + (f" <small>(€{it['price']:g} cad.)</small>" if qty > 1 else ""))
    qty_txt = "facoltativo" if qty == 0 else f"×{qty}"
    parts = [f'<article class="item" data-id="{it["id"]}" data-qty="{qty}" data-price="{it["price"]}" '
             f'data-opt="{1 if opt else 0}" data-f1="{f1}">']
    parts.append(f'<div class="tick"><input type="checkbox" id="c-{it["id"]}" aria-label="Completato: {esc(name_plain)}">'
                 f'<label for="c-{it["id"]}" class="box" aria-hidden="true"></label></div>')
    parts.append('<div class="body">')
    parts.append('<div class="row1">')
    parts.append(f'<span class="qty{" opt" if qty == 0 else ""}">{qty_txt}</span>')
    parts.append(f'<h3>{it["name"]}</h3>')
    if f1:
        parts.append('<span class="f1" title="Serve già per la Fase 1 a banco">FASE 1</span>')
    parts.append(f'<span class="price">{price_txt}</span></div>')
    parts.append(f'<p class="spec">{it["spec"]}</p>')
    if it.get("dims"):
        parts.append(f'<p class="dims"><span>Misura su cui è fatto il case:</span> {it["dims"]}</p>')
    if it.get("note"):
        parts.append(f'<p class="note">{it["note"]}</p>')
    if it.get("warn"):
        parts.append(f'<p class="warn">{it["warn"]}</p>')
    if thumbs:
        parts.append(thumbs)
    if links:
        parts.append('<div class="links">' + "".join(
            link_html(lk) if lk["url"] else
            f'<a class="v3" target="_blank" rel="noopener noreferrer" '
            f'href="https://www.amazon.it/s?k={quote(name_plain)}" '
            f'title="{esc(V_LABEL["V3"])}"><b>Amazon.it (ricerca)</b>'
            f'<small>prodotto esatto non ancora individuato</small><i class="v">?</i></a>'
            for lk in links) + "</div>")
    if qty > 1:
        parts.append('<div class="bought"><span>acquistati</span>'
                     '<button type="button" class="st" data-d="-1" aria-label="meno uno">−</button>'
                     '<span class="cnt"></span>'
                     '<button type="button" class="st" data-d="1" aria-label="più uno">+</button></div>')
    parts.append("</div></article>")
    return "".join(parts)


def build():
    body = []
    for sec in SECTIONS:
        is_print = sec["id"] == "stl"
        body.append(f'<section class="sec" id="sec-{sec["id"]}"><h2><span class="num">{sec["num"]}</span> '
                    f'{sec["title"]}' + (f' <small>{sec["sub"]}</small>' if sec["sub"] else "") +
                    '</h2><div class="meta"><span>completate <b class="sec-prog"></b></span>'
                    '<span>spesi <b class="sec-spent"></b></span><span>stima <b class="sec-need"></b></span>'
                    '<button type="button" class="all">segna tutta la sezione</button></div>')
        body += [item_html(it, is_print) for it in sec["items"]]
        body.append("</section>")
    measures = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in MEASURES)
    n_items = sum(len(s["items"]) for s in SECTIONS)
    page = f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>sealink — Lista della spesa</title>
<style>{CSS}</style>
</head>
<body>
<header class="top"><div class="wrap">
<h1>Lista della spesa — <b>sealink</b> <small>checklist acquisti</small></h1>
<p class="sub"><span id="k-done">0</span>/<span id="k-req">0</span> voci completate ·
spese <b id="k-spent">€ 0</b> su <b id="k-need">€ 0</b> di stima · ne restano <b id="k-left">€ 0</b></p>
<div class="bar"><div id="bar"></div></div>
<div class="ctrl">
<label><input type="checkbox" id="hideDone"> nascondi completate</label>
<label><input type="checkbox" id="showOpt"> facoltativi</label>
<label><input type="checkbox" id="f1only"> solo Fase 1 (banco)</label>
<button type="button" id="copy">Copia ciò che manca</button>
<button type="button" id="print">Stampa</button>
<button type="button" id="theme">Tema: automatico</button>
<button type="button" id="reset">Azzera</button>
</div>
</div></header>
<main><div class="wrap">
<div class="notice"><b>Prima di ordinare:</b> firmware e case sono fatti per <b>Heltec HTCC-AB01 V2</b> (USB-C) e
<b>LilyGO T-Beam V1.2</b> (PMU AXP2101 o IP5306). La HTCC-AB01 è stata <b>dismessa da Heltec</b> e le scorte
finiscono (voce 2.1); i pressacavi PG5 non si comprano più (voce 3.6). Ogni voce con la riga <b style="color:var(--dim)">Misura su cui è fatto il case</b> indica la misura su cui è disegnato il
contenitore stampato: un prodotto con altre quote non entra. Le caselle restano salvate in questo browser; i prezzi
sono indicativi, IVA inclusa.</div>
<p class="legend">Significato del segno sui link: <b style="color:var(--ok)">✓</b> {esc(V_LABEL["V1"])} ·
<b style="color:var(--warn)">~</b> {esc(V_LABEL["V2"])} · <b style="color:var(--bad)">?</b> {esc(V_LABEL["V3"])}.
Le voci con il bollino <b>FASE 1</b> servono già per la prova a banco (1 gateway + 1 nodo).</p>
<p class="hint" id="f1hint" hidden><b>Solo Fase 1:</b> delle voci «×3» dei nodi serve 1 pezzo (Li-Po: 2, una di scorta); le quantità
e la stima restano quelle dell'impianto completo.</p>
<details class="ms"><summary>Misure di riferimento dei componenti (su cui sono disegnati i case)</summary>
<table>{measures}</table></details>
{''.join(body)}
<div class="total"><table id="totals">
<tr><td>Gateway</td><td class="t-gw"></td></tr>
<tr><td>3 nodi con testine SHT31</td><td class="t-nod"></td></tr>
<tr><td>Cablaggio, protezioni, fissaggi</td><td class="t-cab"></td></tr>
<tr><td>Filamento</td><td class="t-stl"></td></tr>
<tr><td>Attrezzi (una tantum, se mancanti)</td><td class="t-too"></td></tr>
<tr><td>Server e opzioni</td><td class="t-srv"></td></tr>
<tr class="grand"><td>Totale stimato · speso</td><td class="t-all"></td></tr>
</table></div>
<footer>Riferimenti tecnici completi: <code>docs/LISTA_SPESA.md</code> (specifiche e note di revisione) ·
<code>docs/ASSEMBLAGGIO.md</code> (procedura passo-passo) · <code>case/README.md</code> (stampa dei contenitori).
{n_items} voci · pagina generata da <code>tools/build_lista_spesa_html.py</code>.</footer>
</div></main>
<script>{JS}</script>
</body>
</html>
"""
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(page)
    core = sum(it["qty"] * it["price"] for s in SECTIONS if s["id"] in ("gw", "nod", "cab", "stl") for it in s["items"])
    print("written", OUT, "| items", n_items, "| core estimate", core)


if __name__ == "__main__":
    build()
