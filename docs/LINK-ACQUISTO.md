# Sealink — Link di acquisto (per carrello)

> Lista completa per aggiungere i prodotti al carrello. 
> - 🟢 **link prodotto** = verificato (aperto nel browser). 
> - 🔍 **link ricerca** = porta alla ricerca del negozio → **seleziona tu la variante giusta** (più affidabile dei link profondi non verificati). 
>
> ⚠️ **Varianti critiche da selezionare**: banda **868 MHz (EU868)** · nodo = **RAK4630 868** · gateway = **T-Beam V1.1 SX1262 868** (NON "SUPREME"/"1W" se non sono V1.1 SX1262 868) · sensore pressione = **Qwiic BMP390** (no BME280). 
>
> 💡 I carrelli che riempi tu sono nella **sessione del tuo Chrome** — usa il Chrome normale (non serve la finestra CDP).

---

## 🟢 Rak Store — `store.rakwireless.com` (nodo RAK4630)

| Item | Link | Variante / nota |
|---|---|---|
| **RAK4630** (modulo nodo) | 🟢 [`/products/rak4630-nrf52840-sx1262-lora-bluetooth-module-for-lorawan`](https://store.rakwireless.com/products/rak4630-nrf52840-sx1262-lora-bluetooth-module-for-lorawan) | **8XX MHz EU868** (default) · qty 1 · ✅ verificato, già testato in carrello |
| **Base board WisBlock** (RAK19000/RAK19003) | 🔍 [`/search?q=RAK1900`](https://store.rakwireless.com/search?q=RAK1900) | USB-C + caricatore Li-Po + ingresso solare + slot IO + IPEX/SMA antenna |
| Antenna IPEX→SMA + pigtail | 🔍 [`/search?q=antenna+IPEX`](https://store.rakwireless.com/search?q=antenna+IPEX) | per il box stagna |

## 🟢 LilyGO — `lilygo.cc` (gateway T-Beam)

| Item | Link | Variante / nota |
|---|---|---|
| **T-Beam** (gateway) | 🔍 [`/collections/t-beam-series`](https://lilygo.cc/collections/t-beam-series) | ⚠️ scegli **V1.1 SX1262 868 MHz** (con AXP2101 o IP5306). NON "SUPREME"/"1W" se non conformi. Verifica revisione + banda prima di ordinare. |

## 🟢 Adafruit — `adafruit.com` (sensori + power + GPS + LTE)

> Adafruit è Shopify → la ricerca funziona. Preferisci questi (qualità nota) ai cloni.

| Item | Link ricerca |
|---|---|
| Sensore T+RH **SHT31-D / SHT30** | 🔍 [`/search?q=SHT31`](https://www.adafruit.com/search?q=SHT31) |
| **INA219** (corrente 12 V) | 🔍 [`/search?q=INA219`](https://www.adafruit.com/search?q=INA219) |
| Accelerometro **LSM6DS / LIS2DW** (per T-Beam) | 🔍 [`/search?q=LSM6DS`](https://www.adafruit.com/search?q=LSM6DS) |
| **DS18B20** sonda temperatura | 🔍 [`/search?q=DS18B20`](https://www.adafruit.com/search?q=DS18B20) |
| **BMP390** (pressione) | 🔍 [`/search?q=BMP390`](https://www.adafruit.com/search?q=BMP390) |
| **Buck step-down** 12V→5V (Rego FT04-24 / D24V5F5) | 🔍 [`/search?q=step+down+5V`](https://www.adafruit.com/search?q=step-down+5v) |
| **Host Li-Po / 18650** + TP4056 | 🔍 [`/search?q=18650+holder`](https://www.adafruit.com/search?q=18650+holder) |
| **GPS** (u-blox MAX-7 / M8N, per T-Beam/GPS) | 🔍 [`/search?q=u-blox+GPS`](https://www.adafruit.com/search?q=u-blox+GPS) |
| **SIM7080G** (LTE-M/NB-IoT, fase 2) | 🔍 [`/search?q=SIM7080`](https://www.adafruit.com/search?q=SIM7080) |

## 🔵 Distributori — Mouser / Digi-Key / TME / Robot-Italy (connettori, passivi, resina, pasta saldobrasare)

> Cerca il **part number esatto** (dai `BOM-PRODUZIONE.md`). Se non lo trovi, usa la ricerca per categoria + filtra per package/valore.

| Item | Part / cerca | Link ricerca |
|---|---|---|
| Connettori **JST-PH 2.0** + terminali + crimpatrice | JST-PH 2.0 | 🔍 [`mouser: JST-PH`](https://www.mouser.it/c/?q=JST-PH) · [`digikey`](https://www.digikey.it/it/short/hc/en-us/articles/search?q=JST-PH) |
| **Resistenza 4,7 kΩ** 0805/1206 (pull-up I2C) | 4.7k | 🔍 [`mouser: 4.7k`](https://www.mouser.it/c/?q=4.7k+resistor) |
| **Condensatori** 100nF + 10µF (decoupling) | 100nF, 10uF | 🔍 [`mouser: 100nF`](https://www.mouser.it/c/?q=100nF+capacitor) |
| **Resina UV** (per incapsulare i sensori) | resina UV / UV-cure | 🔍 [`robot-italy: resina UV`](https://www.robot-italy.com/catalogsearch/result/?q=resina+UV) |
| **Pasta saldobrasare** + flux | pasta saldobrasare | 🔍 [`mouser: solder paste`](https://www.mouser.it/c/?q=solder+paste) |
| **MOSFET / driver** per bilge (se serve) | — | 🔍 [`mouser`](https://www.mouser.it/) |

## 🟠 Amazon.it — hardware meccanico + viti + heat-set + magneti

> Per questi (meccanica, non elettronica) Amazon va benissimo. Seleziona la misura esatta.

| Item | Cerca su Amazon.it |
|---|---|
| **Viti M3** + dadi + distanziali + rondelle | [`viti m3 distanziali`](https://www.amazon.it/s?k=viti+m3+distanzialini+set) |
| **Inserti heat-set M3** | [`heat set insert m3`](https://www.amazon.it/s?k=heat+set+insert+m3) |
| **Magneti al neodimio** (sportelli box) | [`magneti neodimio`](https://www.amazon.it/s?k=magneti+neodimio) |
| **Guarnizioni / O-ring** (IP65) | [`o-ring assortiti`](https://www.amazon.it/s?k=o-ring+assortiti) |
| **Cavo solare** + **diodo Schottky** | [`cavo solare 2 metri`](https://www.amazon.it/s?k=cavo+solare) |
| **Filamento PETG** (se non stampi al Befond) | [`PETG 1.75mm`](https://www.amazon.it/s?k=PETG+1.75mm) |

## 🖨️ Stampa 3D (non acquistare — stampi tu)

- STL pronti in [`case/stl/`](../case/stl/) → **Befond** (carichi lo STL + ti arriva stampato) OR **stampa locale** (Ender-3 V2). 
- ⚠️ **STL da rigenerare** per RAK4630 + base board (ora sono per Heltec CubeCell) — vedi [`case/README.md`](../case/README.md). 
- Parti: base nodo + coperchio + testa SHT3x + box gateway + staffe + sportelletti. 

---

## ✅ Come usarla
1. Apri i link per negozio (Rak → LilyGO → Adafruit → distributore → Amazon). 
2. Per ogni riga: seleziona la **variante giusta** (banda 868, modello esatto) → **aggiungi al carrello**. 
3. **Quantità**: vedi la lista completa in [`SPESA-LISTA.md`](SPESA-LISTA.md) / la HTML interattiva. 
4. Quando hai riempo i carrelli → paghi da lì. 

## ⚠️ Promemoria varianti critiche
- **Banda 868 MHz (EU868)** su RAK4630 E T-Beam. 
- **T-Beam V1.1 SX1262** (non altre revisioni se non conformi). 
- **BMP390** (non BME280) per il datalogger pressione. 
- **18650 = cella nuda** (non pack pre-assemblato). 
- **Buck: solo step-down** (mai boost), tarato a 5.0 V col multimetro PRIMA di collegare. 
