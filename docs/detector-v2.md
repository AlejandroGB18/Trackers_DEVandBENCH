# Detector de la v2 · resultado de la elección en ajuste (D38)

Corrida en el laboratorio el 2026-11-30 con [`guia-laboratorio-detector.md`](guia-laboratorio-detector.md). Solo las
30 secuencias de ajuste, sin tracker. Cada candidato con sus umbrales calibrados como D32.1. Script:
`benchmark/analisis/detectores.py`. Tablas: [`detector-v2/`](detector-v2/).

## Resultado

| Detector | conf_high | DetA | DetRe | DetPr | Recall < 16 px | 16–32 | 32–64 | ≥ 64 | ms/frame | ΔDetA vs mejor [IC 95 %] |
|---|---|---|---|---|---|---|---|---|---|---|
| **yolo8x_640** (v1) | 0.20 | 54.0 | 61.8 | **71.1** | 10.8 | 74.4 | **90.4** | 75.6 | 11.1 | −0.5 [−4.0, +2.8] |
| yolo8x_1024 | 0.20 | **54.5** | **64.2** | 68.9 | **42.4** | **81.3** | 86.0 | 58.9 | 17.8 | — |
| yolo11x_640 | 0.20 | 49.5 | 56.5 | 69.1 | 7.6 | 62.7 | 88.8 | **83.7** | **9.4** | −5.0 [−9.4, −0.7] |
| yolo11x_1024 | 0.20 | 54.1 | 63.4 | 68.7 | 31.2 | 78.3 | 88.7 | 71.8 | 16.8 | −0.4 [−2.0, +1.4] |

Tamaño = √área de la caja del GT. Recall a IoU ≥ 0.5 con el conf_high de cada uno. ms/frame = mediana por secuencia,
en la misma GPU, incluyendo leer el frame.

- **Re-evaluación en la Mac:** misma tabla. **Control (D38.3): OK.** yolo8x_640 reproduce la calibración de la v1 (conf_high 0.20, DetA 54.0).
- **Regla D38.2:** el mejor DetA es yolo8x_1024 (54.5). yolo8x_640 y yolo11x_1024 no son significativamente peores,
  y de los tres el más rápido es yolo8x_640. **Elegido: yolo8x_640**, el mismo detector de la v1.
- **yolo11x no mejora a yolo8x.** A 640 es claramente peor (−5.0, IC excluye 0); a 1024 empata.
- Los cuatro calibran el mismo umbral (0.20).

## Lo que la regla no ve: el tamaño de los vehículos

Subir a 1024 cambia **qué** se detecta, no cuánto en total:

- Los vehículos chicos se recuperan: < 16 px pasa de 11 % a 42 % de recall, y 16–32 px de 74 % a 81 %.
- Los grandes se pierden: ≥ 64 px baja de 76 % a 59 %. Probablemente es porque el modelo se entrenó a 640 y a 1024 los
  vehículos grandes salen más grandes que en el entrenamiento.
- En ajuste, las dos cosas se compensan (DetA 54.0 contra 54.5) porque casi la mitad de los vehículos miden 32–64 px.

En test la mezcla es otra (solo tamaños de las cajas del GT; no se usó ningún resultado de test):

| | < 16 px | 16–32 | 32–64 | ≥ 64 |
|---|---|---|---|---|
| ajuste | 9.6 % | 40.7 % | 44.8 % | 5.0 % |
| test | **21.2 %** | **54.4 %** | 20.3 % | 4.1 % |

Con la mezcla de test, el recall esperado sería 64 % para yolo8x_640 contra 73 % para yolo8x_1024. Es una estimación
y no un DetA (no incluye la precisión, que a 1024 baja de 71 a 69). Por eso se agregó yolo8x_1024 a la v2 como
configuración **secundaria**, declarada antes de correr test (D38.8). Así se mide directamente si la resolución mejora el
tracking cuando los vehículos son chicos, sin cambiar la regla después de ver los números.
