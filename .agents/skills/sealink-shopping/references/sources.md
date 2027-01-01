# Fonti fidate + criteri di confronto (sealink shopping)

## Fonti fidate (in ordine di preferenza)
Per i componenti **elettronici** (la produzione richiede "amply available + identificabile"):
1. **Distributors EU** (fattura + garanzia + stock reale): **Digi-Key**, **Mouser**, **TME**, **Robot-Italy**, **Reichelt**, **Farnell/element14**, **Conrad**. 
2. **Store ufficiali del brand**: **Rak Store** (store.rakwireless.com), **LilyGO** (lilygo.cc), **Heltec** (heltec.net), **Adafruit**, **Seeed** (seeedstudio.com). 
3. **Nautica** (per i pezzi imbarcativi): **Oltrevela**, **Voltreco**, **Foreshore**, **OceanStore**, **ProMarineShop**, **Amazon.it** (rivenditore nautico). 
4. **Marketplace** (solo se above, con review): Amazon.it, AliExpress (venditore ufficiale OR con molte vendite + review). 

**Evita**: reseller/clone senza storia (es. "HeltecBMS" 3★), venditori con 0 review, listing con info contraddittorie. 

## Criteri di confronto per categoria (spec ESATTE da verificare)

### Board nodo (RAK WisBlock)
- **RAK4630** Core: nRF52840 + **SX1262** + banda **868 MHz** (EU868). 
- **Base board**: caricabatterie Li-Po + slot IO (I2C/GPIO/1-Wire/ADC) + antenna IPEX/SMA. 
- ❌ NON: HTCC-AB01 (dismessa), varianti 433/915 MHz, "HeltecBMS" clone. 

### Sensori
- **SHT30/SHT31**: I2C, addr 0x44, temp+umidità. Break-out standard (non serve STEMMA QT Adafruit). 
- **INA219**: I2C, addr 0x40/0x41, misura corrente/tensione. Break-out generico ok. 
- **DS18B20**: 1-Wire, sonda stagna Ø6×50mm, cavo 1-2m. 
- **Accelerometro (gateway)**: I2C (LSM6DS3TR / LIS2DW12 / IIS3DWB / LIS3DH). 

### Gateway
- **LilyGO T-Beam V1.1** (PMU **AXP2101**) SX1262 **868** + GPS. ❌ NON V1.0/V1.3/S3/Supreme, NON 433/915. 

### Antenne
- LoRa **868 MHz** SMA maschio (gomma nodo 5-8cm, gateway 8-10cm). 
- GPS attiva SMA 28dB cavo 3-5m. 

### Alimentazione
- Cella **18650** 3,6V 2600-3400mAh **con protezione PCB**, flat/button top ≤69mm. 
- Buck **LM2596HV 60V** OR XL7015 80V (step-DOWN, input>output). 
- Li-Po nodo 1S (803040 1000mAh OR formato base board) + connettore standard. 

### Galleggianti sentina
- **2 fili**, senza mercurio, **ignition-protected**, chiude a massa con l'acqua. Modelli: Rule-A-Matic 35A, Seaflo, Whale, Albin Pump. ISO 8846. 

### Pressacavi / cablaggio
- Nylon **IP68** filetto 10mm: PG5 (→ metrico M10 in EU), PG7, PG9. Cavo marino **stagnato** 0,5-0,75mm². 

## Come riconoscere il prodotto giusto (in pagina)
1. **Titolo** contiene modello + versione (es. "RAK4630", "T-Beam V1.1 AXP2101", "SHT31"). 
2. **Banda**: "868" / "EU868" / "EU 868" (NON 433, NON 915). 
3. **Chip**: SX1262 (non SX1276), nRF52840 (per il RAK4630). 
4. **Versione/revisione** esplicita (V1.1, V2, ecc.). 
5. **Venditore**: distributor EU OR store ufficiale (non clone). 
6. **Stock**: disponibile (non "out of stock" / "discontinued"). 

## Segnali di ALERT (non comprare)
- Marca strana/clone (es. "HeltecBMS" invece di "Heltec Automation"). 
- Review basse (≤3★) OR pochissime review su un prodotto critico. 
- Info contraddittorie (V1 vs V2, 433 vs 868) nella stessa pagina. 
- Descrizione "generata da IA" non verificata. 
- Prezzo molto sotto la media (clone) OR molto sopra (reseller). 