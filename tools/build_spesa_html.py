#!/usr/bin/env python3
# Genera docs/SPESA-LISTA.html — lista completa di produzione (BOM-PRODUZIONE),
# con spunte 3-stati + campo "link al negozio" per voce (persistito in localStorage).
import json, html, os

# (id, nome, spec, qtà, prezzo, [(label,url), ...])
SEZ = [
 ("🖥️ Gateway (1 pezzo)", [
  ("gw-board","LilyGO T-Beam V1.1 (AXP2101) SX1262 868","ESP32+LoRa SX1262 EU868+GPS, revisione V1.1 PMU AXP2101 (ben documentata; NON V1.0/V1.3/S3/Supreme)","1","~38 €",[("LilyGO (collezione T-Beam)","https://lilygo.cc/collections/t-beam-series"),("Amazon.it","https://www.amazon.it/s?k=LilyGO+T-Beam+V1.1+AXP2101+SX1262+868")]),
  ("gw-cell","Cella 18650 Li-ion protetta","3,6-3,7V 2600-3400mAh CON protezione PCB, flat/button top (≤69mm)","1","~9 €",[("Amazon.it","https://www.amazon.it/s?k=cella+18650+con+protezione"),("Mouser","https://www.mouser.com/c/?q=18650%20protected")]),
  ("gw-buck","Buck converter 12/24V→5V","LM2596HV 60V (Mini-360) OR XL7015 80V, uscita regolabile","1","~6 €",[("Amazon.it","https://www.amazon.it/s?k=LM2596HV+buck+converter+60V")]),
  ("gw-usbc","Pigtail USB-C 90°","USB-C maschio 90° a saldare (4 pin) OR cavo USB-C power-only da sacrificare","1","~3 €",[("Amazon.it","https://www.amazon.it/s?k=USB-C+maschio+90%C2%B0+saldare")]),
  ("gw-accel","Accelerometro I2C (tilt)","LSM6DS3TR-C OR LIS2DW12TR OR IIS3DWB (Digi-Key/Mouser) — al posto del LIS3DH datato","1","~5 €",[("Adafruit","https://www.adafruit.com/search?q=LSM6DS3"),("Mouser","https://www.mouser.com/c/?q=LSM6DS3TR"),("Digi-Key","https://www.digikey.com/en/products/result?q=LSM6DS3TR")]),
  ("gw-ipex","Pigtail IPEX→SMA passaparete","u.FL/IPEX maschio→SMA femmina dado+rondella, RG178, 15-20cm","2","~5 €",[("Amazon.it","https://www.amazon.it/s?k=IPEX+u.FL+SMA+femmina+bulkhead+RG178")]),
  ("gw-ant-lora","Antenna LoRa 868 gateway","868MHz SMA maschio, gomma 8-10cm (o da albero 3dBi)","1","~8 €",[("Robot-Italy","https://www.robot-italy.it/catalogsearch/result/?q=antenna+868MHz"),("Amazon.it","https://www.amazon.it/s?k=antenna+LoRa+868MHz+SMA")]),
  ("gw-ant-gps","Antenna GPS attiva","GPS/GNSS attiva SMA maschio, 28dB, cavo 3-5m, con base/flangia","1","~12 €",[("Amazon.it","https://www.amazon.it/s?k=antenna+GPS+attiva+SMA+28dB")]),
  ("gw-dupont","Cavetti Dupont femmina-femmina","Jumper F-F 200mm (set 10-20)","1","~5 €",[("Amazon.it","https://www.amazon.it/s?k=cavetti+dupont+femmina+femmina+200mm")]),
  ("gw-pg9","Pressacavo PG9","Nylon IP68 PG9, foro pannello 15,2-15,5mm, filetto 10mm","1","~1.5 €",[("Amazon.it","https://www.amazon.it/s?k=pressacavo+PG9+IP68+nylon")]),
 ]),
 ("📡 Nodi (3 pezzi) — board di produzione Rak WisBlock", [
  ("nd-core","RAK4630 WisBlock Core","nRF52840 + SX1262, 868 MHz, connettore edge WisBlock — deep sleep ~1-2 µA","3","~28 €",[("Rak Store (verificato)","https://store.rakwireless.com/products/rak4630-nrf52840-sx1262-lora-bluetooth-module-for-lorawan"),("Digi-Key","https://www.digikey.com/en/products/result?q=RAK4630"),("Mouser","https://www.mouser.com/c/?q=RAK4630")]),
  ("nd-base","WisBlock Base Board","base board con caricabatterie Li-Po + solar + slot IO (I2C/GPIO/1-Wire/ADC) — es. RAK19007 2nd Gen (o RAK19000/19003)","3","~12 €",[("Rak Store (RAK19007)","https://store.rakwireless.com/products/rak19007-wisblock-base-board-2nd-gen"),("Rak Store (collezione)","https://store.rakwireless.com/collections/wisblock-base-board"),("Digi-Key","https://www.digikey.com/en/products/result?q=wisblock%20base%20board")]),
  ("nd-ant","Antenna LoRa 868 nodo","868MHz SMA OR IPEX, gomma 5-8cm","3","~6 €",[("Rak Store (Blade)","https://store.rakwireless.com/products/blade-antenna"),("Rak Store (collezione)","https://store.rakwireless.com/collections/antennas"),("Robot-Italy","https://www.robot-italy.it/catalogsearch/result/?q=antenna+868MHz+SMA")]),
  ("nd-ipex","Pigtail IPEX→SMA (nodi)","u.FL/IPEX maschio→SMA femmina dado, RG178, 15-20cm","3","~5 €",[("Amazon.it","https://www.amazon.it/s?k=IPEX+u.FL+SMA+bulkhead+RG178")]),
  ("nd-sht","Sensore temp/umidità SHT30/SHT31","break-out I2C standard (Sensiron SHT3x) — al posto dell'Adafruit SHT31-D STEMMA QT","3","~6 €",[("Adafruit","https://www.adafruit.com/search?q=SHT31"),("Mouser","https://www.mouser.com/c/?q=SHT30"),("Digi-Key","https://www.digikey.com/en/products/result?q=SHT30"),("Robot-Italy","https://www.robot-italy.it/catalogsearch/result/?q=SHT31")]),
  ("nd-ina","Sensore corrente INA219","break-out INA219 generico (chip comune) — al posto dell'Adafruit INA219 STEMMA QT","2","~3 €",[("Adafruit","https://www.adafruit.com/search?q=INA219"),("Amazon.it","https://www.amazon.it/s?k=INA219+breakout"),("Mouser","https://www.mouser.com/c/?q=INA219")]),
  ("nd-ds18b20","Sonda DS18B20 stagna","DS18B20 waterproof, capsula acciaio Ø6×50mm, cavo 1-2m 3 fili","2","~3 €",[("Adafruit","https://www.adafruit.com/search?q=DS18B20"),("Amazon.it","https://www.amazon.it/s?k=DS18B20+sonda+stagna+impermeabile")]),
  ("nd-gallegianti","Galleggianti sentina","2 fili, senza mercurio, ignition-protected, chiude a massa (Rule-A-Matic 35A / Seaflo / Whale)","2","~14 €",[("Amazon.it","https://www.amazon.it/s?k=galleggiante+sentina"),("Oltrevela","https://www.oltrelavela.com/search?q=galleggiante+sentina"),("Voltreco","https://www.voltreco.com/recherche?controller=search&s=galleggiante+sentina")]),
  ("nd-batt","Batteria Li-Po nodo","1S Li-Po (es. 803040 1000mAh OR formato adatto alla base board) con connettore standard (JST-PH 2.0 OR saldatura)","3","~6 €",[("Amazon.it","https://www.amazon.it/s?k=batteria+li-po+1S+3.7V"),("AliExpress","https://www.aliexpress.com/wholesale?SearchText=li-po+1000mAh+3.7v")]),
  ("nd-millefori","Millefori","Protoboard senza piste 10×15cm, fori 1mm, passo 2,54 (con la base board serve poco)","1","~3 €",[("Amazon.it","https://www.amazon.it/s?k=millefori+protoboard+10x15")]),
  ("nd-pinm","Pin header maschi 2,54","Barre 1×40, 2,54mm","3","~1.5 €",[("Amazon.it","https://www.amazon.it/s?k=pin+header+maschi+2.54mm")]),
  ("nd-pinf","Pin header femmina 2,54","Barre 1×40, 2,54mm (corpo 8,5mm)","3","~1.5 €",[("Amazon.it","https://www.amazon.it/s?k=pin+header+femmina+2.54mm")]),
  ("nd-filo","Filo per ponticelli","Filo rigido AWG 26-28 (Kynar/brugola), 2 colori, 10m","1","~4 €",[("Amazon.it","https://www.amazon.it/s?k=filo+rigido+AWG26")]),
  ("nd-res4k7","Resistenze 4,7 kΩ","4,7kΩ 1/4W (confezione) — pull-up 1-Wire DS18B20","1","~3 €",[("Amazon.it","https://www.amazon.it/s?k=resistenze+4.7k+1%2F4W")]),
 ]),
 ("🔌 Cablaggio, protezioni, fissaggi", [
  ("cb-c2x05","Cavo marino stagnato 2×0,5","Bipolare stagnato 2×0,5mm² (UL2464), rotolo 20m","1","~20 €",[("Amazon.it","https://www.amazon.it/s?k=cavo+stagnato+2x0.5+marino"),("Oltrevela","https://www.oltrelavela.com/search?q=cavo+stagnato+2x0.5")]),
  ("cb-c3x05","Cavo marino stagnato 3×0,5","Tripolare stagnato 3×0,5mm², rotolo 5m","1","~8 €",[("Amazon.it","https://www.amazon.it/s?k=cavo+stagnato+3x0.5+marino"),("Oltrevela","https://www.oltrelavela.com/search?q=cavo+stagnato+3x0.5")]),
  ("cb-c2x075","Cavo marino stagnato 2×0,75","Bipolare stagnato 2×0,75mm², rotolo 5m","1","~8 €",[("Amazon.it","https://www.amazon.it/s?k=cavo+stagnato+2x0.75+marino"),("Oltrevela","https://www.oltrelavela.com/search?q=cavo+stagnato+2x0.75")]),
  ("cb-fusport","Portafusibili stagni","Portafusibile impermeabile 5×20mm (OR ATO/blade stagno)","3","~4 €",[("Oltrevela","https://www.oltrelavela.com/search?q=portafusibile+stagna")]),
  ("cb-fusibili","Fusibili 5×20","1A ×4 + 0,5A ×4","1","~5 €",[("Amazon.it","https://www.amazon.it/s?k=fusibili+5x20mm")]),
  ("cb-gland","Pressacavi IP68 assortiti","Nylon IP68 filetto 10mm: PG5×10, PG7×6, PG9×2 (i PG5 → metrico M10 OR Cina)","1","~12 €",[("Amazon.it","https://www.amazon.it/s?k=pressacavi+IP68+assortiti+PG7+PG9")]),
  ("cb-cord","Cordoncino guarnizione Ø2","Silicone Ø2mm 50-60 Shore A, 2m","1","~4 €",[("Amazon.it","https://www.amazon.it/s?k=cordoncino+silicone+2mm")]),
  ("cb-viti","Viti e cacciaviti inox","M3×8 + M2×6 autofilettanti ×50 + 4×16-20 svasate ×20 (A2/A4)","1","~16 €",[("Amazon.it","https://www.amazon.it/s?k=viti+inox+M3+M2+autofilettanti")]),
  ("cb-fascette","Fascette nylon","100×2,5mm + 200×4,8mm (set)","1","~5 €",[("Amazon.it","https://www.amazon.it/s?k=fascette+nylon")]),
  ("cb-biad","Biadesivo in schiuma","Nastro biadesivo schiuma 10-12mm OR velcro adesivo","1","~5 €",[("Amazon.it","https://www.amazon.it/s?k=nastro+biadesivo+schiuma+VHB")]),
  ("cb-guaina","Guaina termorestringente c/colla","Kit assortito Ø1,5-6mm CON colla interna","1","~12 €",[("Amazon.it","https://www.amazon.it/s?k=guaina+termorestringente+con+colla")]),
  ("cb-grasso","Grasso silicone dielettrico","Tubetto, per guarnizioni e O-ring","1","~6 €",[("Robot-Italy","https://www.robot-italy.it/catalogsearch/result/?q=grasso+silicone")]),
  ("cb-silica","Bustine silica gel","Sachetti 1g (set 20-50)","1","~5 €",[("Amazon.it","https://www.amazon.it/s?k=silica+gel+bustine")]),
  ("cb-sigillante","Sigillante neutro marino","MS polymer OR silicone neutro (marino)","1","~10 €",[("Oltrevela","https://www.oltrelavela.com/search?q=sigillante+marino")]),
  ("cb-nastro","Nastro alluminio + isolante","Per fissare la sonda DS18B20 al serbatoio","1","~8 €",[("Amazon.it","https://www.amazon.it/s?k=nastro+alluminio+isolante")]),
 ]),
 ("🖨️ Stampa 3D", [
  ("3d-petg","Filamento PETG","PETG 1,75mm 1kg (OR ASA se al sole) — ~350g per tutte le scatole","1","~22 €",[("Amazon.it","https://www.amazon.it/s?k=filamento+PETG+1.75mm+1kg")]),
  ("3d-tpu","TPU (facoltativo)","TPU 1,75mm 100g — tappi fori inutilizzati","0","~8 €",[("Amazon.it","https://www.amazon.it/s?k=filamento+TPU+1.75mm")]),
 ]),
 ("🧰 Attrezzi (una tantum — salta se li hai già)", [
  ("at-mult","Multimetro con fondo scala µA","UNI-T UT61E / Brymen BM235 / USB power meter","1","~70 €",[("Amazon.it","https://www.amazon.it/s?k=multimetro+UNI-T+UT61E")]),
  ("at-sald","Stazione di saldatura","Punta fine 0,5-1mm: Pinecil/TS101 OR kit","1","~35 €",[("Amazon.it","https://www.amazon.it/s?k=Pinecil+TS101")]),
  ("at-term","Pistola termica","Per guaine e formatura","1","~20 €",[("Amazon.it","https://www.amazon.it/s?k=pistola+termica")]),
  ("at-spel","Spelafili filo sottile","Engineer PA-06 OR kit 0,2-0,75mm²","1","~30 €",[("TME","https://www.tme.eu/en/details/fut.pa-06/strippers-for-wire-cable/engineer/pa-06/")]),
  ("at-crimp","Crimapressa + capicorda","Per capicorda isolati 0,25-1,5mm²","1","~22 €",[("Amazon.it","https://www.amazon.it/s?k=crimapressa+capicorda")]),
  ("at-calibro","Calibro digitale","150mm","1","~15 €",[("Amazon.it","https://www.amazon.it/s?k=calibro+digitale+150mm")]),
  ("at-punte","Punte elicoidali","1,6 / 2,5 / 3,2 / 4,0 mm","1","~10 €",[("Amazon.it","https://www.amazon.it/s?k=punte+elicoidaliHSS+set")]),
  ("at-usbc","Cavi USB-C dati","Con dati (non solo carica) 0,5-1m, qualità","2","~8 €",[("Amazon.it","https://www.amazon.it/s?k=cavo+USB-C+dati")]),
  ("at-alim","Alimentatore banco 12V","12V ≥1A (OR batteria di bordo)","1","~15 €",[("Amazon.it","https://www.amazon.it/s?k=alimentatore+12V+1A")]),
  ("at-carico","Resistenza di carico","10Ω 5W (OR lampada auto)","1","~2 €",[("Amazon.it","https://www.amazon.it/s?k=resistenza+10+ohm+5W")]),
 ]),
 ("☁️ Server e opzioni", [
  ("sv-vps","VPS Linux + Docker","Hetzner CX22/CPX11, Contabo, DigitalOcean","1","~5 €/mese",[("Hetzner","https://www.hetzner.com/cloud")]),
  ("sv-dom","Dominio (facoltativo)",".it/.com + cert LE via Caddy (hai già sealink.dev)","1","~10 €/anno",[("Infomaniak","https://www.infomaniak.ch/")]),
  ("sv-4g","Router 4G «saponetta»","Teltonika RUT241 OR Huawei E5576/E5577 + SIM","1","~60 €",[("Amazon.it","https://www.amazon.it/s?k=router+4G+LTE+Wi-Fi+Teltonika")]),
  ("sv-sim","SIM dati IoT/M2M","1-5 GB/mese","1","~5 €/mese",[("Amazon.it","https://www.amazon.it/s?k=SIM+IoT+datos")]),
  ("sv-solar","Pannello solare nodo (opt)","5,5-7V 1-3W con cavo per la base board WisBlock","0","~10 €",[("Amazon.it","https://www.amazon.it/s?k=pannello+solare+6V+1W")]),
  ("sv-oled","OLED 0,96\" SSD1306 (opt)","I2C per T-Beam (il firmware non lo usa)","0","~5 €",[("Amazon.it","https://www.amazon.it/s?k=OLED+SSD1306+0.96+I2C")]),
 ]),
]

# totali per sezione (somma qty*prezzo grezzo — indicativi)
def parse_price(p):
    try:
        return float(p.replace("~","").replace("€","").split("/")[0].replace(".","").replace(",",".")) if False else float("".join(c for c in p if (c.isdigit() or c==".") and not c.startswith("~")) or 0)
    except: return 0

ITEMS = []
for si,(sname, items) in enumerate(SEZ):
    for it in items:
        ITEMS.append({"section": si, "id": it[0], "name": it[1], "spec": it[2], "qty": it[3], "price": it[4], "links": it[5]})

n_item = len(ITEMS)
# sezioni
sec_html = ""
for si,(sname, items) in enumerate(SEZ):
    rows = ""
    for it in items:
        iid = it[0]
        links = " ".join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(u), html.escape(l)) for l,u in it[5])
        rows += (
          '<div class="item" data-sec="%d">'
          '<button class="st" data-id="%s" title="clicca: da fare → ordinato → arrivato"></button>'
          '<div class="bd">'
          '<div class="nm">%s <span class="q">×%s</span> <span class="pr">%s</span></div>'
          '<div class="sp">%s</div>'
          '<div class="lk">%s</div>'
          '<div class="sl"><input type="url" class="shop" data-id="%s" placeholder="🔗 incolla il link al negozio dove lo trovi…">'
          '<a class="open" href="#" target="_blank" rel="noopener" hidden>apri ↗</a>'
          '<button class="clr" title="rimuovi link" hidden>✕</button></div>'
          '</div></div>'
        ) % (si, iid, html.escape(it[1]), html.escape(it[3]), html.escape(it[4]), html.escape(it[2]), links, iid)
    sec_html += '<section class="sec"><h2>%s <span class="cnt">(%d)</span></h2>%s</section>' % (html.escape(sname), len(items), rows)

HTML = """<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>sealink — lista spesa completa (produzione)</title>
<style>
:root{--bg:#0e1116;--card:#161b22;--line:#232a33;--txt:#e6edf3;--mut:#8b949e;--acc:#2f81f7;--ok:#3fb950;--warn:#d29922;--done:#1f6feb}
*{box-sizing:border-box}
body{margin:0;font:15px/1.45 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--txt)}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:12px 16px}
h1{font-size:18px;margin:0 0 6px}
.bar{height:8px;background:var(--line);border-radius:6px;overflow:hidden}
.bar>i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--acc),var(--ok));transition:width .3s}
.meta{display:flex;gap:14px;align-items:center;margin-top:8px;flex-wrap:wrap;font-size:13px;color:var(--mut)}
.meta b{color:var(--txt)}
button.reset{margin-left:auto;background:#21262d;color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:5px 10px;cursor:pointer}
button.reset:hover{border-color:var(--acc)}
main{max-width:920px;margin:0 auto;padding:14px 16px 80px}
.sec{margin:22px 0 8px}
.sec h2{font-size:16px;border-bottom:1px solid var(--line);padding-bottom:6px;margin:0 0 10px}
.sec h2 .cnt{color:var(--mut);font-weight:400;font-size:13px}
.item{display:flex;gap:10px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:8px 0}
.st{flex:0 0 auto;width:26px;height:26px;border-radius:7px;border:2px solid var(--mut);background:transparent;cursor:pointer;position:relative;margin-top:2px}
.st.s1{border-color:var(--warn);background:rgba(210,153,34,.15)}
.st.s1::after{content:"⏳";font-size:13px;position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.st.s2{border-color:var(--ok);background:var(--ok)}
.st.s2::after{content:"✓";color:#06130a;font-weight:800;font-size:15px;position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.item.ordered .nm{text-decoration:line-through;text-decoration-color:var(--warn);opacity:.85}
.item.arrived .nm{text-decoration:line-through;opacity:.6}
.bd{flex:1 1 auto;min-width:0}
.nm{font-weight:600}
.nm .q{color:var(--acc);font-weight:700}
.nm .pr{color:var(--mut);font-weight:400;font-size:13px}
.sp{color:var(--mut);font-size:13px;margin:2px 0 5px}
.lk{display:flex;gap:10px;flex-wrap:wrap;font-size:13px}
.lk a{color:var(--acc);text-decoration:none}
.lk a:hover{text-decoration:underline}
.sl{display:flex;gap:6px;align-items:center;margin-top:7px}
.sl input{flex:1 1 auto;background:#0d1117;border:1px solid var(--line);border-radius:6px;color:var(--txt);padding:6px 9px;font-size:13px;min-width:0}
.sl input:focus{outline:none;border-color:var(--acc)}
.sl .open,.sl .clr{flex:0 0 auto;color:var(--acc);text-decoration:none;border:1px solid var(--line);background:#0d1117;border-radius:6px;padding:5px 8px;font-size:12px;cursor:pointer}
.sl .clr{color:var(--mut)}
.sl .open:hover{border-color:var(--acc)}
footer{max-width:920px;margin:0 auto;padding:0 16px 40px;color:var(--mut);font-size:12px}
</style></head>
<body>
<header>
<h1>🛒 sealink — lista spesa completa (produzione)</h1>
<div class="bar"><i id="prog"></i></div>
<div class="meta"><span><b id="dn">0</b>/<b id="tot">__N__</b> pezzi</span><span id="pct">0%</span><span style="color:var(--mut)">clicca il quadratino: da fare → ⏳ ordinato → ✓ arrivato · il link al negozio si salva da solo</span><button class="reset" id="reset">↺ azzera tutto</button></div>
</header>
<main>
__SEZ__
</main>
<footer>Lista di produzione (componenti ampiamente disponibili — vedi <code>docs/BOM-PRODUZIONE.md</code>). Nodo = <b>Rak WisBlock RAK4630</b>; gateway = <b>LilyGO T-Beam V1.1</b>. I prezzi sono indicativi IVA inclusa. Le scatole si stampano da <code>case/stl/</code> (non si comprano).</footer>
<script>
var KEY="sealink-spesa-v2", LKEY="sealink-spesa-link-v1";
var state={}, links={};
try{state=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){state={}}
try{links=JSON.parse(localStorage.getItem(LKEY)||"{}")}catch(e){links={}}
var tot=document.querySelectorAll(".st").length;
function save(){localStorage.setItem(KEY,JSON.stringify(state));localStorage.setItem(LKEY,JSON.stringify(links));}
function refresh(){
  var dn=0;
  document.querySelectorAll(".item").forEach(function(it){
    var id=it.querySelector(".st").dataset.id, s=state[id]||0;
    var b=it.querySelector(".st"); b.className="st"+(s?(" s"+s):"");
    it.classList.toggle("ordered",s===1); it.classList.toggle("arrived",s===2);
    if(s===2)dn++;
  });
  document.getElementById("dn").textContent=dn;
  document.getElementById("tot").textContent=tot;
  var p=Math.round(dn/tot*100);
  document.getElementById("prog").style.width=p+"%";
  document.getElementById("pct").textContent=p+"%";
}
document.querySelectorAll(".st").forEach(function(b){
  b.addEventListener("click",function(){
    var id=b.dataset.id, s=(state[id]||0)+1; if(s>2)s=0;
    state[id]=s; if(!s)delete state[id]; save(); refresh();
  });
});
function syncLink(id){
  var inp=document.querySelector('.shop[data-id="'+id+'"]');
  var op=document.querySelector('.open[href="#"][data-id="'+id+'"]')||document.querySelectorAll('.open').forEach(function(){});
}
document.querySelectorAll(".shop").forEach(function(inp){
  var id=inp.dataset.id, item=inp.closest(".item");
  var open=item.querySelector(".open"), clr=item.querySelector(".clr");
  function paint(){
    var u=links[id]||"";
    if(u){open.hidden=false;open.href=u;clr.hidden=false;}else{open.hidden=true;clr.hidden=true;}
  }
  inp.value=links[id]||""; paint();
  inp.addEventListener("input",function(){links[id]=inp.value.trim(); if(!links[id])delete links[id]; save(); paint();});
  clr.addEventListener("click",function(){inp.value="";delete links[id];save();paint();});
});
document.getElementById("reset").addEventListener("click",function(){
  if(!confirm("Azzerare spunte E link salvati?"))return;
  state={};links={};save();
  document.querySelectorAll(".shop").forEach(function(i){i.value="";});
  refresh();
  document.querySelectorAll(".open,.clr").forEach(function(e){e.hidden=true;});
});
refresh();
</script>
</body></html>"""

HTML = HTML.replace("__SEZ__", sec_html).replace("__N__", str(n_item))
out = "/Users/isaac/Desktop/project-boat-monitoring/docs/SPESA-LISTA.html"
with open(out, "w", encoding="utf-8") as f:
    f.write(HTML)
print("scritto", out, os.path.getsize(out), "byte —", n_item, "pezzi")