# 🛒 Lista della spesa — sealink (checklist acquisti)

> **⚠️ SUPERSEDED (gen 2027).** Questa lista è per la **generazione HTCC-AB01**. La BOM di produzione (RAK4630 + T-Beam V1.1 + sensori I2C standard) è `docs/BOM-PRODUZIONE.md`; la lista interattiva con i link verificati è `docs/SPESA-LISTA.html` → pubblicata su [sealink.dev/lista-spesa](https://sealink.dev/lista-spesa/).
>
> **Versione aggiornata:** la checklist interattiva con i link al prodotto esatto è [`SPESA-LISTA.html`](SPESA-LISTA.html) (si apre nel browser, le caselle restano salvate, c'è anche l'elenco dei pezzi da stampare). Questo file è la prima versione con i link di ricerca.
>
> **Per partire subito (Fase 1):** gateway + 1 nodo + filamento + attrezzi essentiali, **un prodotto consigliato per voce** (~20 voci, niente da scegliere) → [`SPESA-FASE1.html`](SPESA-FASE1.html). Le scatole si stampano da `case/stl/`.

Versione **operativa** di questa checklist: ogni voce ha la **casella da spuntare** 🔲 + i **link d'acquisto** (Amazon.it / AliExpress / negozi specifici). I link sono di **ricerca** (sempre aggiornati sul miglior venditore/prezzo); per i link al **prodotto esatto** + le caselle salvate usa [`SPESA-LISTA.html`](SPESA-LISTA.html). Prezzi indicativi IVA inclusi, dic 2026.

> ⚠️ **Prima di ordinare le schede**: firmware e case sono per **HTCC-AB01 V2** (USB-C) e **T-Beam V1.2** (PMU AXP2101 o IP5306: il firmware legge entrambi). Verifica la revisione! La **HTCC-AB01 V2 è stata dismessa** da Heltec: restano le scorte (AliExpress).

**Ordine di partenza consigliato (Fase 1 a banco):** §1 gateway + 1 nodo (HTCC-AB01 V2, Li-Po, antenna, SHT31) + filamento. Poi gli altri 2 nodi + galleggianti.

---

## 1. Gateway (1 pezzo)

- [ ] **LilyGO T-Beam V1.2 SX1262 868** ×1 — *ESP32+LoRa SX1262 EU868+GPS, revisione V1.2 (PMU AXP2101 o IP5306; non Supreme/S3)* (~€38)  
      🛒 [LilyGO ufficiale](https://www.lilygo.cc/) · [Amazon.it](https://www.amazon.it/s?k=LilyGO+T-Beam+V1.2+SX1262+868) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=LilyGO+T-Beam+V1.2+SX1262)

- [ ] **Cella 18650 Li-ion** ×1 — *3,6-3,7V 2600-3400mAh CON protezione PCB, flat/button top (≤69mm)* (~€9)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=cella+18650+con+protezione) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=18650+battery+protected)

- [ ] **Buck converter 12/24V→5V** ×1 — *LM2596HV 60V (Mini-360 43×21mm, uscita regolabile) o XL7015 80V* (~€6)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=LM2596HV+buck+converter+60V) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=LM2596HV+60V)

- [ ] **Pigtail USB-C a 90°** ×1 — *USB-C maschio 90° a saldare (4 pin) o cavo USB-C power-only da sacrificare* (~€3)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=USB-C+maschio+90%C2%B0+saldare) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=USB-C+male+90%E5%BA%A6+solder)

- [ ] **Adafruit LIS3DH** ×1 — *Accelerometro LIS3DH Triple-Axis (prod.2809, addr 0x18/0x19)* (~€7)  
      🛒 [Adafruit](https://www.adafruit.com/products/2809) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=LIS3DH) · [Melopero](https://www.melopero.com/it/catalogsearch/result/?q=LIS3DH) · [TME](https://www.tme.eu/it/Result/?q=LIS3DH)

- [ ] **Pigtail IPEX→SMA passaparete** ×2 — *u.FL/IPEX maschio→SMA femmina dado+rondella, RG178, 15-20cm* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=IPEX+u.FL+SMA+femmina+bulkhead+RG178) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=IPEX+SMA+bulkhead+RG178)

- [ ] **Antenna LoRa 868 gateway** ×1 — *868MHz SMA maschio, gomma 8-10cm (o da albero 3dBi)* (~€8)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=antenna+LoRa+868MHz+SMA) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=LoRa+antenna+868MHz+SMA) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=antenna+868MHz)

- [ ] **Antenna GPS attiva** ×1 — *GPS/GNSS attiva SMA maschio, 28dB, cavo 3-5m, con base/flangia* (~€12)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=antenna+GPS+attiva+SMA+28dB) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=active+GPS+antenna+SMA)

- [ ] **Cavetti Dupont femmina-femmina** ×1 — *Jumper F-F 200mm (set 10-20)* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=cavetti+dupont+femmina+femmina+200mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=dupont+wires+female-female+20cm)

- [ ] **Pressacavo PG9** ×1 — *Nylon IP68 PG9, foro pannello 15,2-15,5mm, filetto 10mm* (~€1.5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pressacavo+PG9+IP68+nylon) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=cable+gland+PG9+IP68)


> **Subtotale:** ~€100


## 2. Nodi (3 pezzi)

- [ ] **Heltec CubeCell HTCC-AB01 V2** ×3 — *HTCC-AB01 V2 (USB-C, ASR6502+SX1262, 868MHz, JST SH1.25) — NON prima revisione micro-USB* (~€20)  
      🛒 [Heltec](https://heltec.net/?s=HTCC-AB01&post_type=product) · [Amazon.it](https://www.amazon.it/s?k=Heltec+CubeCell+HTCC-AB01) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=Heltec+CubeCell+HTCC-AB01+V2)

- [ ] **Batteria Li-Po 1S 3,7V** ×4 — *803040 1000mAh (40×30×8mm) con protezione PCM + cavo JST SH1.25 2 poli* (~€6)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=batteria+li-po+803040+1000mAh+JST) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=803040+li-po+1000mAh+JST+1.25)

- [ ] **Antenna LoRa 868 nodo** ×3 — *868MHz SMA maschio, gomma 5-8cm* (~€6)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=antenna+LoRa+868MHz+SMA+gomma) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=LoRa+antenna+868+SMA)

- [ ] **Pigtail IPEX→SMA (nodi)** ×3 — *u.FL/IPEX maschio→SMA femmina dado, RG178, 15-20cm* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=IPEX+u.FL+SMA+bulkhead+RG178) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=IPEX+SMA+bulkhead+RG178)

- [ ] **Adafruit SHT31-D** ×3 — *Temp&Umidità SHT31-D STEMMA QT (prod.2857, addr 0x44)* (~€7)  
      🛒 [Adafruit](https://www.adafruit.com/products/2857) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=SHT31-D) · [Melopero](https://www.melopero.com/it/catalogsearch/result/?q=SHT31) · [TME](https://www.tme.eu/it/Result/?q=SHT31)

- [ ] **Adafruit INA219** ×2 — *Sensore corrente INA219 26V ±3,2A STEMMA QT (prod.904)* (~€9)  
      🛒 [Adafruit](https://www.adafruit.com/products/904) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=INA219) · [Melopero](https://www.melopero.com/it/catalogsearch/result/?q=INA219) · [TME](https://www.tme.eu/it/Result/?q=INA219)

- [ ] **Sonda DS18B20 stagna** ×2 — *DS18B20 waterproof, capsula acciaio Ø6×50mm, cavo 1-2m 3 fili* (~€3)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=DS18B20+sonda+stagna+impermeabile) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=DS18B20+waterproof+probe)

- [ ] **Galleggianti sentina** ×2 — *2 fili, senza mercurio, ignition-protected, chiude a massa (Rule/Seaflo/Whale)* (~€14)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=galleggiante+sentina) · [Voltreco](https://www.voltreco.com/recherche?controller=search&s=galleggiante+sentina) · [Amazon.it](https://www.amazon.it/s?k=galleggiante+sentina+barca)

- [ ] **Millefori** ×1 — *Protoboard senza piste 10×15cm, fori 1mm, passo 2,54* (~€3)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=millefori+protoboard+10x15) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=universal+pcb+10x15)

- [ ] **Pin header maschi 2,54** ×3 — *Barre 1×40, 2,54mm (pin lunghi 6mm + corti 3mm)* (~€1.5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pin+header+maschi+2.54mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=male+header+2.54mm+strip)

- [ ] **Pin header femmina 2,54** ×3 — *Barre 1×40, 2,54mm (corpo 8,5mm)* (~€1.5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pin+header+femmina+2.54mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=female+header+2.54mm)

- [ ] **Filo per ponticelli** ×1 — *Filo rigido AWG 26-28 (Kynar/brugola), 2 colori, 10m* (~€4)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=filo+KWIK+Kynar+AWG26) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=AWG26+hook-up+wire)

- [ ] **Resistenze 4,7 kΩ** ×1 — *4,7kΩ 1/4W (confezione) — pull-up 1-Wire DS18B20* (~€3)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=resistenze+4.7k+1%2F4W) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=4.7k+resistor+1%2F4W)

- [ ] **Cavi Qwiic / STEMMA QT** ×4 — *JST SH 1,0mm 4 poli: 500mm ×3 + 100mm ×1* (~€2)  
      🛒 [Adafruit](https://www.adafruit.com/search?q=Qwiic+cable) · [Amazon.it](https://www.amazon.it/s?k=cavo+Qwiic+JST+SH+4+poli) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=JST+SH+4+pin+cable)

- [ ] **Cavo JST SH1.25 2 poli** ×1 — *Pigtail JST SH1.25 2 poli M-F 10-20cm (set)* (~€6)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=JST+SH1.25+2+poli+cavo) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=JST+SH+1.25+2+pin+cable)


> **Subtotale:** ~€223


## 3. Cablaggio, protezioni, fissaggi

- [ ] **Cavo marino stagnato 2×0,5** ×1 — *Bipolare stagnato 2×0,5mm², rotolo 20m* (~€20)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=cavo+stagnato+2x0.5) · [Amazon.it](https://www.amazon.it/s?k=cavo+marino+stagnato+2x0.5)

- [ ] **Cavo marino stagnato 3×0,5** ×1 — *Tripolare stagnato 3×0,5mm², rotolo 5m* (~€8)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=cavo+stagnato+3x0.5) · [Amazon.it](https://www.amazon.it/s?k=cavo+marino+stagnato+3x0.5)

- [ ] **Cavo marino stagnato 2×0,75** ×1 — *Bipolare stagnato 2×0,75mm², rotolo 5m* (~€8)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=cavo+stagnato+2x0.75) · [Amazon.it](https://www.amazon.it/s?k=cavo+marino+stagnato+2x0.75)

- [ ] **Portafusibili stagni** ×3 — *Portafusibile impermeabile 5×20mm (o ATO/blade stagno)* (~€4)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=portafusibile+stagna) · [Amazon.it](https://www.amazon.it/s?k=portafusibile+impermeabile+barca)

- [ ] **Fusibili 5×20** ×1 — *1A ×4 + 0,5A ×4* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=fusibili+5x20mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=5x20mm+fuse)

- [ ] **Pressacavi IP68 assortiti** ×1 — *Nylon IP68 filetto 10mm: PG5 ×10, PG7 ×6, PG9 ×2* (~€12)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pressacavi+IP68+assortiti+PG5+PG7+PG9) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=cable+gland+IP68+assortment+PG7+PG9)

- [ ] **Cordoncino guarnizione Ø2** ×1 — *Silicone Ø2mm 50-60 Shore A, 2m* (~€4)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=cordoncino+silicone+2mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=silicone+cord+2mm+o-ring)

- [ ] **Viti e cacciaviti inox** ×1 — *M3×8 + M2×6 autofilettanti ×50 + 4×16-20 svasate ×20 (A2/A4)* (~€16)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=viti+inox+M3+M2+autofilettanti) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=stainless+screws+M2+M3+assrt)

- [ ] **Fascette nylon** ×1 — *100×2,5mm + 200×4,8mm (set)* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=fascette+nylon) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=nylon+cable+ties)

- [ ] **Biadesivo in schiuma** ×1 — *Nastro biadesivo schiuma 10-12mm o velcro adesivo* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=nastro+biadesivo+schiuma+VHB) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=foam+adhesive+tape)

- [ ] **Guaina termorestringente c/colla** ×1 — *Kit assortito Ø1,5-6mm CON colla interna* (~€12)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=guaina+termorestringente+con+colla) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=adhesive+lined+heat+shrink)

- [ ] **Grasso silicone dielettrico** ×1 — *Tubetto, per guarnizioni e O-ring* (~€6)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=grasso+silicone+dielettrico) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=grasso+silicone)

- [ ] **Bustine silica gel** ×1 — *Sachetti 1g (set 20-50)* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=silica+gel+bustine) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=silica+gel+sachets)

- [ ] **Sigillante neutro marino** ×1 — *MS polymer o silicone neutro (marino)* (~€10)  
      🛒 [Oltrevela](https://www.oltrelavela.com/search?q=sigillante+marino) · [Amazon.it](https://www.amazon.it/s?k=sigillante+MS+polymer+marino)

- [ ] **Nastro alluminio + isolante** ×1 — *Per fissare la sonda DS18B20 al serbatoio* (~€8)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=nastro+alluminio+isolante) · [Oltrevela](https://www.oltrelavela.com/search?q=nastro+alluminio)


> **Subtotale:** ~€136


## 4. Stampa 3D

- [ ] **Filamento PETG** ×1 — *PETG 1,75mm 1kg (o ASA se al sole) — ~350g per tutte le scatole* (~€22)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=filamento+PETG+1.75mm+1kg) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=PETG+filament+1.75mm)

- [ ] **TPU (facoltativo)** ×0 — *TPU 1,75mm 100g — tappi fori inutilizzati* (~€8)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=filamento+TPU+1.75mm) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=TPU+filament+1.75mm)


> **Subtotale:** ~€22


---

# 🔧 Attrezzi (una tantum — salta se li hai già)

- [ ] **Multimetro con fondo scala µA** ×1 — *UNI-T UT61E / Brymen BM235 / USB power meter* (~€70)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=multimetro+UNI-T+UT61E) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=UNI-T+UT61E)

- [ ] **Stazione di saldatura** ×1 — *Punta fine 0,5-1mm: Pinecil/TS101 o kit* (~€35)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=Pinecil+TS101) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=TS101+pinecil+soldering)

- [ ] **Pistola termica** ×1 — *Per guaine e formatura* (~€20)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pistola+termica)

- [ ] **Spelafili filo sottile** ×1 — *Engineer PA-06 (il PA-09 è una crimapressa) o kit 0,2-0,75mm²* (~€30)  
      🛒 [TME Engineer PA-06](https://www.tme.eu/en/details/fut.pa-06/strippers-for-wire-cable/engineer/pa-06/) · [Robot-Italy](https://www.robot-italy.it/catalogsearch/result/?q=spelafili)

- [ ] **Crimapressa + capicorda** ×1 — *Per capicorda isolati 0,25-1,5mm²* (~€22)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=crimapressa+capicorda) · [AliExpress](https://www.aliexpress.com/wholesale?SearchText=crimping+tool+ferrules)

- [ ] **Calibro digitale** ×1 — *150mm* (~€15)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=calibro+digitale+150mm)

- [ ] **Punte elicoidali** ×1 — *1,6 / 2,5 / 3,2 / 4,0 mm* (~€10)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=punte+elicoidaliHSS+set)

- [ ] **Cavi USB-C dati** ×2 — *Con dati (non solo carica) 0,5-1m, qualità* (~€8)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=cavo+USB-C+dati)

- [ ] **Alimentatore banco 12V** ×1 — *12V ≥1A (o batteria di bordo)* (~€15)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=alimentatore+12V+1A)

- [ ] **Resistenza di carico** ×1 — *10Ω 5W (o lampada auto)* (~€2)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=resistenza+10+ohm+5W)


> **Subtotale attrezzi:** ~€225


---

# ☁️ Server e opzioni

- [ ] **VPS Linux + Docker** ×1 — *Hetzner CX22/CPX11, Contabo, DigitalOcean* (~€5)  
      🛒 [Hetzner](https://www.hetzner.com/cloud)

- [ ] **Dominio (facoltativo)** ×1 — * .it/.com + cert LE via Caddy (hai già sealink.dev)* (~€10)  
      🛒 [Infomaniak](https://www.infomaniak.ch/)

- [ ] **Router 4G «saponetta»** ×1 — *Huawei E5576/E5577, Teltonika RUT241 + SIM* (~€60)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=router+4G+LTE+Wi-Fi+Teltonika)

- [ ] **SIM dati IoT/M2M** ×1 — *1-5 GB/mese* (~€5)  
      🛒 [Operatore](https://www.amazon.it/s?k=SIM+IoT+datos)

- [ ] **Pannello solare nodo (opt)** ×0 — *5,5-7V 1-3W con cavo per pin VS HTCC-AB01* (~€10)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=pannello+solare+6V+1W)

- [ ] **OLED 0,96" SSD1306 (opt)** ×0 — *I2C per T-Beam (il firmware non lo usa)* (~€5)  
      🛒 [Amazon.it](https://www.amazon.it/s?k=OLED+SSD1306+0.96+I2C)


> **Subtotale server/opzioni:** ~€80 (VPS+dominio primo anno ~€70; router 4G+SIM ~€120)


---

# 💶 Totali indicativi

| Voce | Importo |
|---|---|
| Gateway | ~100 € |
| 3 nodi + testine SHT31 | ~223 € |
| Cablaggio/protezioni/fissaggi | ~136 € |
| Filamento | ~22 € |
| **NUCLEO (tot)** | **~480 €** |
| Attrezzi (se mancanti) | ~225 € |
| Server primo anno | ~70 € |
| Opzioni 4G+SIM primo anno | ~120 € |


---
*Riferimenti tecnici completi: `docs/LISTA_SPESA.md` (specifiche esatte + note revisioni/varianti) · assemblaggio: `docs/ASSEMBLAGGIO.md`.*
