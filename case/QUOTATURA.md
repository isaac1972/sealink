# Quote dei contenitori stampati

Generate da `generate_cases.py` (riferimento: `stl/misure.json`). Tutte le misure in mm.
Origine: angolo inferiore sinistro del corpo visto dall'alto (flangia ed orecchie escluse),
con la parete posteriore — quella delle orecchie di fissaggio — in basso; z dal fondo della scatola.

Le sezioni in piano sono in `anteprime/*_sezioni.png` (stesse coordinate).

## nodo – base piena (sentina: 2 × PG7 + 2 × PG5 + SMA)

* esterno chiuso (con flangia, coperchio montato): **120.8 × 83.8 × 30.0**
* orecchie: sporgono 11.0 per lato oltre le pareti sinistra/destra
* interno: **103 × 66 × 24** (pareti 2.4, fondo 2.4)
* viti coperchio: 8 × M3, foro pilota Ø2.5 × 4.0 (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4
* guarnizione: cordoncino Ø2.0 in solco 2.6 × 1.56 nel coperchio, lunghezza tagliata ~324 mm
* coperchio: spesso 3.6 + rilievo 0.6, labbro di centraggio 1.2 × 1.4

### Viti coperchio (centri, dall'alto)

| # | x | y |
|---|---|---|
| 1 | -0.4 | -0.4 |
| 2 | 108.2 | -0.4 |
| 3 | -0.4 | 71.2 |
| 4 | 108.2 | 71.2 |
| 5 | 35.9 | -3.2 |
| 6 | 35.9 | 74.0 |
| 7 | 71.9 | -3.2 |
| 8 | 71.9 | 74.0 |

### Fori sulle pareti

| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |
|---|---|---|---|---|---|
| pressacavo | sinistra | 1 | 13.0 (PG7) | 15.9 | 10.4 |
| pressacavo | sinistra | 2 | 13.0 (PG7) | 34.4 | 10.4 |
| pressacavo | destra | 4 | 10.5 (PG5) | 14.9 | 10.4 |
| pressacavo | destra | 3 | 10.5 (PG5) | 28.9 | 10.4 |
| SMA | destra | ANT | 6.5 | 42.4 | 13.8 |

### Orecchie di fissaggio

| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |
|---|---|---|---|---|---|
| sinistra | -5.2 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |
| destra | 113.0 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |

### Interno

* piedistallo «pad@10.5» x 12.9..40.1, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* piedistallo «pad@53.0» x 55.4..82.6, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* colonna «perfboard» Ø7.0 in (52.7, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (73.0, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 33.7), alta 4.0, foro Ø2.6 × 4.0
* costola «vaschetta batteria» x 11.8..13.8, y 25.4..68.4, alta 3.0
* costola «vaschetta batteria» x 44.3..46.3, y 25.4..68.4, alta 3.0
* sede fascetta in (46.4, 8.4), galleria lungo x, sul fondo
* sede fascetta in (92.4, 8.4), galleria lungo x, sul fondo

## nodo – base minima (cabina: 1 × PG5 + SMA)

* esterno chiuso (con flangia, coperchio montato): **120.8 × 83.8 × 30.0**
* orecchie: sporgono 11.0 per lato oltre le pareti sinistra/destra
* interno: **103 × 66 × 24** (pareti 2.4, fondo 2.4)
* viti coperchio: 8 × M3, foro pilota Ø2.5 × 4.0 (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4
* guarnizione: cordoncino Ø2.0 in solco 2.6 × 1.56 nel coperchio, lunghezza tagliata ~324 mm
* coperchio: spesso 3.6 + rilievo 0.6, labbro di centraggio 1.2 × 1.4

### Viti coperchio (centri, dall'alto)

| # | x | y |
|---|---|---|
| 1 | -0.4 | -0.4 |
| 2 | 108.2 | -0.4 |
| 3 | -0.4 | 71.2 |
| 4 | 108.2 | 71.2 |
| 5 | 35.9 | -3.2 |
| 6 | 35.9 | 74.0 |
| 7 | 71.9 | -3.2 |
| 8 | 71.9 | 74.0 |

### Fori sulle pareti

| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |
|---|---|---|---|---|---|
| pressacavo | destra | 4 | 10.5 (PG5) | 14.9 | 10.4 |
| SMA | destra | ANT | 6.5 | 42.4 | 13.8 |

### Orecchie di fissaggio

| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |
|---|---|---|---|---|---|
| sinistra | -5.2 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |
| destra | 113.0 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |

### Interno

* piedistallo «pad@10.5» x 12.9..40.1, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* piedistallo «pad@53.0» x 55.4..82.6, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* colonna «perfboard» Ø7.0 in (52.7, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (73.0, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 33.7), alta 4.0, foro Ø2.6 × 4.0
* costola «vaschetta batteria» x 11.8..13.8, y 25.4..68.4, alta 3.0
* costola «vaschetta batteria» x 44.3..46.3, y 25.4..68.4, alta 3.0
* sede fascetta in (46.4, 8.4), galleria lungo x, sul fondo
* sede fascetta in (92.4, 8.4), galleria lungo x, sul fondo

## nodo – base batterie (2 × INA219: PG7 + PG5 + SMA)

* esterno chiuso (con flangia, coperchio montato): **120.8 × 83.8 × 30.0**
* orecchie: sporgono 11.0 per lato oltre le pareti sinistra/destra
* interno: **103 × 66 × 24** (pareti 2.4, fondo 2.4)
* viti coperchio: 8 × M3, foro pilota Ø2.5 × 4.0 (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4
* guarnizione: cordoncino Ø2.0 in solco 2.6 × 1.56 nel coperchio, lunghezza tagliata ~324 mm
* coperchio: spesso 3.6 + rilievo 0.6, labbro di centraggio 1.2 × 1.4

### Viti coperchio (centri, dall'alto)

| # | x | y |
|---|---|---|
| 1 | -0.4 | -0.4 |
| 2 | 108.2 | -0.4 |
| 3 | -0.4 | 71.2 |
| 4 | 108.2 | 71.2 |
| 5 | 35.9 | -3.2 |
| 6 | 35.9 | 74.0 |
| 7 | 71.9 | -3.2 |
| 8 | 71.9 | 74.0 |

### Fori sulle pareti

| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |
|---|---|---|---|---|---|
| pressacavo | sinistra | BAT | 13.0 (PG7) | 15.9 | 10.4 |
| pressacavo | destra | 4 | 10.5 (PG5) | 14.9 | 10.4 |
| SMA | destra | ANT | 6.5 | 42.4 | 13.8 |

### Orecchie di fissaggio

| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |
|---|---|---|---|---|---|
| sinistra | -5.2 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |
| destra | 113.0 | 10.0 | 4.5 × 8.0 | 6 | 20.0 |

### Interno

* piedistallo «pad@10.5» x 12.9..40.1, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* piedistallo «pad@53.0» x 55.4..82.6, y 2.9..24.4, alto 5.0, incasso 25.4×20.32 prof. 1.0, 6 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* colonna «perfboard» Ø7.0 in (52.7, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (73.0, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 61.6), alta 4.0, foro Ø2.6 × 4.0
* colonna «perfboard» Ø7.0 in (90.8, 33.7), alta 4.0, foro Ø2.6 × 4.0
* costola «vaschetta batteria» x 11.8..13.8, y 25.4..68.4, alta 3.0
* costola «vaschetta batteria» x 44.3..46.3, y 25.4..68.4, alta 3.0
* sede fascetta in (46.4, 8.4), galleria lungo x, sul fondo
* sede fascetta in (92.4, 8.4), galleria lungo x, sul fondo

## gateway – base (PG9 + 2 × SMA)

* esterno chiuso (con flangia, coperchio montato): **148.8 × 81.8 × 36.0**
* orecchie: sporgono 11.0 per lato oltre le pareti sinistra/destra
* interno: **131 × 64 × 30** (pareti 2.4, fondo 2.4)
* viti coperchio: 8 × M3, foro pilota Ø2.5 × 4.0 (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4
* guarnizione: cordoncino Ø2.0 in solco 2.6 × 1.56 nel coperchio, lunghezza tagliata ~375 mm
* coperchio: spesso 3.6 + rilievo 0.6, labbro di centraggio 1.2 × 1.4

### Viti coperchio (centri, dall'alto)

| # | x | y |
|---|---|---|
| 1 | -0.4 | -0.4 |
| 2 | 136.2 | -0.4 |
| 3 | -0.4 | 69.2 |
| 4 | 136.2 | 69.2 |
| 5 | 45.3 | -3.2 |
| 6 | 45.3 | 72.0 |
| 7 | 90.5 | -3.2 |
| 8 | 90.5 | 72.0 |

### Fori sulle pareti

| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |
|---|---|---|---|---|---|
| pressacavo | destra | 12V | 15.5 (PG9) | 51.4 | 12.9 |
| SMA | sinistra | LORA | 6.5 | 14.4 | 19.4 |
| SMA | sinistra | GPS | 6.5 | 30.4 | 19.4 |

### Orecchie di fissaggio

| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |
|---|---|---|---|---|---|
| sinistra | -5.2 | 13.0 | 4.5 × 8.0 | 6 | 26.0 |
| destra | 141.0 | 13.0 | 4.5 × 8.0 | 6 | 26.0 |

### Interno

* piedistallo «lis3dh» x 14.4..40.4, y 41.4..59.8, alto 5.0, incasso 25.4×17.78 prof. 1.0, 4 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)
* colonna «tbeam» Ø6.0 in (14.8, 8.2), alta 15.4, foro Ø1.6 × 5.0
* colonna «tbeam» Ø6.0 in (14.8, 35.9), alta 15.4, foro Ø1.6 × 5.0
* colonna «tbeam» Ø6.0 in (109.9, 8.2), alta 15.4, foro Ø1.6 × 5.0
* colonna «tbeam» Ø6.0 in (109.9, 35.9), alta 15.4, foro Ø1.6 × 5.0
* vasca 18650: cavità interna x 23.9..102.0, y 10.8..33.3, pareti fino a 15.4 sopra il fondo, spessore 2.4
* vasca buck: cavità interna x 74.4..119.0, y 41.4..63.4, pareti fino a 9.4 sopra il fondo, spessore 1.6
* piano d'appoggio x 71.4..121.4, y 37.9..65.9, alto 4.0
* sede fascetta in (68.4, 46.4), galleria lungo x, sul fondo
* galleria fascetta (buck) x 70.9..121.8, y 51.5..54.3, alta 2.0 a partire da 0.2 sopra il fondo: passa sotto la basetta del buck ed è aperta ai due bordi del piano

## testina SHT31 – base (PG5)

* esterno chiuso (con flangia, coperchio montato): **56.3 × 41.0 × 28.0**
* orecchie: sporgono 11.0 per lato oltre le pareti sinistra/destra
* interno: **38.5 × 23.2 × 22.0** (pareti 2.4, fondo 2.4)
* viti coperchio: 4 × M3, foro pilota Ø2.5 × 4.0 (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4
* guarnizione: cordoncino Ø2.0 in solco 2.6 × 1.56 nel coperchio, lunghezza tagliata ~116 mm
* coperchio: spesso 3.6 + rilievo 0.6, labbro di centraggio 1.2 × 1.4

### Viti coperchio (centri, dall'alto)

| # | x | y |
|---|---|---|
| 1 | -0.4 | -0.4 |
| 2 | 43.7 | -0.4 |
| 3 | -0.4 | 28.4 |
| 4 | 43.7 | 28.4 |

### Fori sulle pareti

| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |
|---|---|---|---|---|---|
| pressacavo | sinistra | — | 10.5 (PG5) | 14.9 | 9.4 |

### Orecchie di fissaggio

| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |
|---|---|---|---|---|---|
| sinistra | -5.2 | 9.0 | 4.5 × 8.0 | 6 | 18.0 |
| destra | 48.5 | 9.0 | 4.5 × 8.0 | 6 | 18.0 |

### Interno

* piedistallo «sht31» x 11.4..39.4, y 4.1..24.1, alto 5.0, incasso 25.4×17.78 prof. 1.0, 4 fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)

## Pezzi stampati

| file | ingombro x × y × z | volume solido | facce |
|---|---|---|---|
| nodo_base_piena.stl | 129.8 × 84.1 × 26.4 | 58 cm³ | 16890 |
| nodo_base_minima.stl | 129.8 × 84.1 × 26.4 | 59 cm³ | 14718 |
| nodo_base_batterie.stl | 129.8 × 84.1 × 26.4 | 59 cm³ | 15572 |
| nodo_coperchio.stl | 120.8 × 83.8 × 5.5 | 35 cm³ | 4262 |
| gateway_base.stl | 157.8 × 82.1 × 32.4 | 86 cm³ | 15530 |
| gateway_coperchio.stl | 148.8 × 81.8 × 5.5 | 42 cm³ | 4268 |
| sht31_testina_base.stl | 65.3 × 41.0 × 24.4 | 19 cm³ | 9528 |
| sht31_testina_coperchio.stl | 56.3 × 41.0 × 5.5 | 8 cm³ | 3340 |
| tappo_PG5.stl | 16.5 × 16.5 × 10.4 | 1 cm³ | 1532 |
| tappo_PG7.stl | 19.0 × 19.0 × 10.4 | 2 cm³ | 1532 |
| collaudo_fori.stl | 78.0 × 26.0 × 7.2 | 5 cm³ | 3650 |

Il volume «solido» è quello del modello; la stampa con riempimento al 25 % pesa circa un terzo (PETG 1,27 g/cm³).
