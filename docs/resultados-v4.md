# Resultados del benchmark v4 · Homo-Sort v3 en VisDrone2019-MOT (test limpio)

La v4 es el **primer test limpio** de Homo-Sort v3: VisDrone2019-MOT test-dev, que nadie había visto, corrido **una sola
vez** el 2026-12-15 en la Mac, con `main` en `b2b2ed0` más las enmiendas D44.14–D44.16. Todas sus reglas se fijaron antes
de descargar el test ([`DECISIONS.md`, D44](../benchmark/DECISIONS.md)); el análisis de la hipótesis quedó en código y
ensayado en val antes de correr test-dev (D44.16).

Reportes generados: [`resultados-v4/v4`](resultados-v4/v4/reporte/resultados.md) (oficial, yolo8x a 640) y
[`resultados-v4/v4_det1024`](resultados-v4/v4_det1024/reporte/resultados.md) (secundaria, yolo8x a 1024).
Hipótesis y comparaciones pareadas: `benchmark/analisis/v4.py` →
[`v4_veredicto.txt`](resultados-v4/v4/reporte/v4_veredicto.txt) y [`v4_pareadas.csv`](resultados-v4/v4/reporte/v4_pareadas.csv).
Fuga del detector: [`fuga_v4.csv`](resultados-v4/fuga_v4.csv).

## En una página

1. **La hipótesis principal (D44.10) CONFIRMA.** Homo-Sort v3 supera a BoT-SORT en **HOTA +1.76 [+1.10, +2.30]**
   (gana en 12 de 14 videos) y en **AssA +3.30 [+2.18, +4.34]** (gana en 14 de 14). Los dos intervalos excluyen el 0.
2. **Lo confirma en datos nuevos.** En la v3 sesgada (UAVDT, D43) la ventaja contra BoT-SORT era +0.87 de HOTA; en
   VisDrone, sin ningún ajuste, es el doble. Cambios de identidad: 193 contra 307.
3. **Contra UCMC el HOTA empata** (+0.53 [−0.43, +1.29]): Homo-Sort mantiene mucho mejor la identidad (AssA +3.75
   [+2.04, +5.59], IDSW 193 contra 555), pero UCMC detecta más (DetA −1.26 [−1.95, −0.64] para Homo-Sort).
4. **Contra ByteTrack gana por mucho** (HOTA +7.26 [+4.94, +10.27], AssA +13.74), y la v3 mejora a la v2 en los 14 videos (HOTA +1.23
   [+0.93, +1.62]).
5. **El detector a 1024 no ayuda en VisDrone**, al revés que en UAVDT: todos bajan entre 0.5 y 2.5 de HOTA, sin
   diferencia significativa. A 1024 la ventaja de Homo-Sort contra BoT-SORT crece a +2.56 [+1.62, +3.72].
6. **P1 y P2 no separan a los trackers.** Con mucho movimiento del dron todos pierden entre 4.6 y 6.5 de AssA, sin
   diferencias confirmadas (9 videos con los dos tramos). En P2 Homo-Sort tiene el F1 más alto (81.1) pero los
   intervalos se traslapan.
7. **No hubo fuga:** ningún frame de val ni de test-dev se parece a las 17 990 imágenes de entrenamiento del detector
   (distancia mínima 10, umbral 6).

## 1 · Ranking en test-dev (limpio)

Protocolo `todos`, combinado de las 14 secuencias de test-dev (D44.12), yolo8x a 640.

| Tracker | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **Homo-Sort v3** (`homo_sort`) | **34.43** | 24.45 | **48.93** | **43.37** | **193** |
| UCMC por grupo | 33.90 | **25.70** | 45.18 | 42.40 | 555 |
| BoT-SORT | 32.67 | 23.64 | 45.63 | 40.31 | 307 |
| ByteTrack | 27.18 | 21.30 | 35.19 | 33.16 | 623 |
| *Referencia:* UCMC automático | 34.29 | 25.78 | 46.03 | 43.00 | 557 |
| *Referencia:* Homo-Sort v2 (A4) | 33.21 | 23.57 | 47.15 | 42.02 | 239 |

`ucmc_oraculo_seq` no se corrió en la v4 (D44.15). El HOTA es más bajo que en UAVDT (34 contra 42) porque el detector
rinde menos en VisDrone: DetA 24 contra 33.

## 2 · Comparaciones pareadas (bootstrap por secuencia, IC 95 %)

| Comparación | Detector | ΔHOTA | ΔAssA | ΔIDF1 | Gana en (HOTA) |
|---|---|---|---|---|---|
| **v3 contra BoT-SORT (principal)** | 640 | **+1.76 [+1.10, +2.30]** | **+3.30 [+2.18, +4.34]** | +3.06 [+1.84, +3.95] | 12/14 |
| v3 contra UCMC por grupo | 640 | +0.53 [−0.43, +1.29] | +3.75 [+2.04, +5.59] | +0.97 [−0.71, +2.27] | 8/14 |
| v3 contra ByteTrack | 640 | +7.26 [+4.94, +10.27] | +13.74 [+9.08, +19.80] | +10.21 [+7.03, +14.25] | 14/14 |
| v3 contra v2 (A4) | 640 | +1.23 [+0.93, +1.62] | +1.77 [+1.29, +2.46] | +1.36 [+0.83, +2.12] | 14/14 |
| v3 contra BoT-SORT | 1024 | +2.56 [+1.62, +3.72] | +4.09 [+2.40, +6.49] | +4.04 [+2.30, +5.95] | 14/14 |
| v3 contra UCMC por grupo | 1024 | −0.21 [−1.23, +0.63] | +3.08 [+1.71, +4.42] | −0.28 [−2.38, +1.46] | 3/14 |


## 3 · Detector a 1024 (secundaria)

| Tracker | HOTA 640 → 1024 | ΔHOTA [IC 95 %] |
|---|---|---|
| Homo-Sort v3 | 34.43 → 33.21 | −1.22 [−4.35, +2.07] |
| UCMC por grupo | 33.90 → 33.42 | −0.48 [−3.41, +2.49] |
| BoT-SORT | 32.67 → 30.65 | −2.03 [−5.80, +1.40] |
| ByteTrack | 27.18 → 24.69 | −2.48 [−5.76, +0.81] |

En UAVDT, 1024 subía de 4.4 a 5.2 puntos a todos. Una explicación posible, no comprobada: los frames de VisDrone son
más grandes (hasta 3840 px) y sus vehículos ocupan más píxeles, así que el detector no gana tanto al ampliar y sí
produce más cajas dudosas.

## 4 · P1 · Identidad con mucho movimiento del dron

ΔAssA del tramo de ego bajo al alto, promediado por video (9 secuencias con los dos tramos). Menos negativo es mejor.

| Tracker | 640 | 1024 |
|---|---|---|
| Homo-Sort v3 | −4.6 [−8.8, −1.1] | −3.3 [−7.3, +2.1] |
| BoT-SORT | −5.0 [−12.1, +1.0] | −3.0 [−8.0, +3.0] |
| UCMC por grupo | −4.9 [−8.2, −1.8] | −4.8 [−7.3, −2.0] |
| ByteTrack | −6.5 [−13.6, −0.7] | −2.3 [−7.8, +2.6] |

Diferencias pareadas a 640: Homo-Sort pierde 0.4 menos que BoT-SORT [−2.6, +4.7], 0.4 menos que UCMC [−1.4, +1.9]
y 1.9 menos que ByteTrack [−1.1, +6.1]. Ninguna está confirmada. El indicio de la v3 (Homo-Sort resiste mejor que
BoT-SORT el ego alto) **no se repite** en VisDrone.

## 5 · P2 · Qué se mueve de verdad

Con la etiqueta `moving` revisada a mano (D44.13).

| Tracker | Precisión | Recall | F1 [IC 95 %] |
|---|---|---|---|
| Homo-Sort v3 | 91.7 | 72.7 | 81.1 [75.0, 84.9] |
| UCMC por grupo | 89.4 | 70.4 | 78.8 [72.7, 82.5] |
| BoT-SORT | 90.8 | 69.2 | 78.5 [72.1, 82.7] |
| ByteTrack | 89.2 | 65.4 | 75.4 [67.0, 79.9] |

La precisión baja de ~99 (UAVDT) a ~90: en VisDrone el decisor confunde más vehículos quietos con móviles. Los
intervalos de F1 se traslapan.

## 6 · Qué cambió para esta corrida

- D44.12: 4 secuencias de peatones fuera (quedan 14 en test-dev).
- D44.13: 19 correcciones al GT oficial, encontradas en la revisión de `moving`.
- D44.15: `ucmc_grupo_train` usa la cámara que UAVDT eligió para su grupo; `ucmc_oraculo_seq` fuera.
- Después de la v4, test-dev de VisDrone queda cerrado (D44.11).
