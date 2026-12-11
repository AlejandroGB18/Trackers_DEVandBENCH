# Resultados del benchmark v3 · Homo-Sort v3 en el test de UAVDT (sesgado)

La v3 es la **cuarta** corrida sobre el test de UAVDT. Se hizo el 2026-12-11 en la Mac, con la rama
`v3-uavdt-sesgada` sobre `main` en `8dba3ac`. Sus reglas se fijaron antes de correrla
([`DECISIONS.md`, D43](../benchmark/DECISIONS.md)).

**Lectura obligada: es una medición sesgada.** El test ya se vio en v1, v1.1 y v2, y la línea de cambios que llevó a la
v3 empezó con un diagnóstico motivado por test (D36). La v3 es una excepción a D39.7, decidida por el usuario porque no
había acceso al laboratorio ni a VisDrone-MOT. Solo dice si la ventaja que la v3 mostró en ajuste (D41.6) también
aparece en el test ya visto. **No sirve para afirmar que Homo-Sort es mejor que otro tracker.** Esa afirmación queda
para la v4, en VisDrone-MOT.

Reportes generados: [`resultados-v3/v3`](resultados-v3/v3/reporte/resultados.md) (oficial, yolo8x a 640) y
[`resultados-v3/v3_det1024`](resultados-v3/v3_det1024/reporte/resultados.md) (secundaria, yolo8x a 1024).
Control y comparaciones pareadas: `benchmark/analisis/v3.py` →
[`v3_control.csv`](resultados-v3/v3/reporte/v3_control.csv) y [`v3_pareadas.csv`](resultados-v3/v3/reporte/v3_pareadas.csv).

## En una página

1. **El control D43.3 pasó.** ByteTrack, BoT-SORT, las 3 versiones de UCMC y A4 (`propio_kf_v2`), corridos otra vez en
   la Mac con las detecciones del laboratorio, repiten las métricas combinadas de la v2: diferencia máxima 0.001, a 640
   y a 1024. La v3 se puede leer directamente contra la v2.
2. **De v2 a v3, Homo-Sort mejora en todo.** HOTA +1.03 [+0.49, +1.89], AssA +1.93 [+0.76, +3.83], IDF1 +1.34
   [+0.50, +2.71]. Cambios de identidad 506 → 130. Lo mismo a 1024.
3. **En el test ya visto, Homo-Sort v3 queda primero y le gana a BoT-SORT** en HOTA (+0.87 [+0.36, +1.42]), AssA
   (+0.81 [+0.13, +1.70]) e IDF1 (+1.64 [+0.91, +2.38]), con 130 cambios de identidad contra 298. A 1024 la ventaja
   crece: HOTA +1.32 [+0.45, +2.16].
4. **Detector a 1024: +4.4 a +5.2 de HOTA para todos,** igual que en la v2. El detector sigue pesando cinco veces más
   que el tracker.
5. **P1:** Homo-Sort v3 es el que menos AssA pierde con ego alto (−4.0), y la diferencia contra BoT-SORT está
   confirmada (+2.1 [+0.5, +4.6]). Contra ByteTrack y UCMC no.
6. **P2:** sin cambios. Los cuatro siguen empatados (F1 83–84).

## 1 · Ranking en test (sesgado)

Protocolo `todos`, combinado de las 20 secuencias de test, yolo8x a 640.

| Tracker | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|
| **Homo-Sort v3** (`homo_sort`) | **43.41** | 33.67 | **56.47** | **56.94** | **130** |
| BoT-SORT | 42.54 | 32.81 | 55.65 | 55.30 | 298 |
| UCMC por grupo | 42.27 | 33.66 | 53.60 | 55.13 | 614 |
| ByteTrack | 41.85 | 32.37 | 54.53 | 54.48 | 342 |
| *Referencia:* Homo-Sort v2 (A4) | 42.38 | 33.18 | 54.54 | 55.60 | 506 |
| *Referencia:* UCMC automático | 42.60 | 33.64 | 54.44 | 55.58 | 596 |
| *Cota:* UCMC oráculo por secuencia | 43.25 | 33.66 | 56.09 | 56.55 | 558 |

Homo-Sort v3 queda por encima incluso de la cota de UCMC, que elige la mejor cámara usando el GT de cada video.

El DetA de Homo-Sort también sube (+0.86 contra BoT-SORT, +0.49 contra la v2), aunque el detector es el mismo. Es la
política de salida: el dedup (C2) quita cajas duplicadas que contaban como falsos positivos.

## 2 · Comparaciones pareadas (bootstrap por secuencia, IC 95 %)

| Comparación | Detector | ΔHOTA | ΔAssA | ΔIDF1 | Gana en |
|---|---|---|---|---|---|
| v3 contra v2 (A4) | 640 | +1.03 [+0.49, +1.89] | +1.93 [+0.76, +3.83] | +1.34 [+0.50, +2.71] | 16/20 (HOTA) |
| v3 contra v2 (A4) | 1024 | +1.05 [+0.51, +1.83] | +1.86 [+0.90, +3.34] | +1.18 [+0.36, +2.39] | 15/20 |
| v3 contra BoT-SORT | 640 | +0.87 [+0.36, +1.42] | +0.81 [+0.13, +1.70] | +1.64 [+0.91, +2.38] | 15/20 |
| v3 contra BoT-SORT | 1024 | +1.32 [+0.45, +2.16] | +1.83 [+0.63, +3.01] | +2.43 [+1.07, +3.84] | 15/20 |

Todas excluyen el 0. En la v2, Homo-Sort contra BoT-SORT era −0.2 [−1.1, +0.7]: un empate.

## 3 · Detector a 1024 (secundaria)

| Tracker | HOTA 640 → 1024 | ΔHOTA [IC 95 %] | IDSW a 1024 |
|---|---|---|---|
| Homo-Sort v3 | 43.41 → 48.62 | +5.21 [+1.00, +9.55] | 204 |
| UCMC por grupo | 42.27 → 47.34 | +5.07 [+0.70, +9.25] | 1 087 |
| BoT-SORT | 42.54 → 47.30 | +4.76 [+0.83, +8.98] | 356 |
| ByteTrack | 41.85 → 46.21 | +4.36 [+0.46, +8.46] | 546 |

## 4 · P1 · Identidad con mucho movimiento del dron

ΔAssA del tramo de ego bajo al alto, promediado por video (11 secuencias con los dos tramos). Menos negativo es mejor.

| Tracker | 640 | 1024 |
|---|---|---|
| Homo-Sort v3 | −4.0 [−5.9, −1.0] | −5.2 [−8.4, +0.8] |
| ByteTrack | −5.3 [−8.2, −1.5] | −7.8 [−10.7, −3.2] |
| BoT-SORT | −6.1 [−8.3, −3.5] | −6.6 [−9.4, −1.6] |
| UCMC por grupo | −7.2 [−10.5, −1.9] | −5.3 [−7.1, −1.5] |

Diferencias pareadas a 640: Homo-Sort pierde 2.1 menos que BoT-SORT [+0.5, +4.6], 1.3 menos que ByteTrack
[−0.05, +3.4] y 3.2 menos que UCMC [−0.1, +5.4]. Solo la primera está confirmada. Con 11 videos sigue siendo un indicio.

## 5 · P2 · Qué se mueve de verdad

| Tracker | Precisión | Recall | F1 [IC 95 %] |
|---|---|---|---|
| Homo-Sort v3 | 99.3 | 72.9 | 84.0 [78.1, 89.7] |
| UCMC por grupo | 99.2 | 73.0 | 84.1 [78.3, 89.5] |
| BoT-SORT | 99.3 | 71.8 | 83.4 [77.5, 88.9] |
| ByteTrack | 99.3 | 71.6 | 83.2 [77.3, 88.8] |

Los intervalos se traslapan por completo: el tracker no cambia la capacidad de decidir qué se mueve.

## 6 · Cambio en el código para esta corrida

`benchmark/reporte.py` tenía fija la lista de trackers del ranking y no incluía `homo_sort`, así que P1 y P2 salían sin
él. Se agregó con el mismo color que `propio_kf`. Los runs anteriores no tienen `homo_sort` y no cambian.
