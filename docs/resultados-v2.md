# Resultados del benchmark v2 · `propio_kf` corregido, paralaje apagado y detector a 1024

La v2 es la tercera y **última** corrida sobre el test de UAVDT. Se hizo el 2026-11-30 en el laboratorio, con `main` en
`9ed8386` (PR #18). Sus reglas se fijaron antes de correrla ([`DECISIONS.md`, D39](../benchmark/DECISIONS.md)).

Informe integrado de v1, v1.1 y v2, con las métricas explicadas y figuras: [`informe-benchmark.md`](informe-benchmark.md).

**Lectura obligada: es una medición optimista.** El test se usa por tercera vez, y la configuración de `propio_kf`
salió de un diagnóstico motivado por test (D38.5). Los números limpios siguen siendo los de la
[v1.1](resultados-v1_1.md). La v2 dice cuánto pueden mejorar las correcciones, no cuánto mejoran en datos nuevos.

Reportes generados: [`resultados-v2/v2`](resultados-v2/v2/reporte/resultados.md) (oficial, yolo8x a 640) y
[`resultados-v2/v2_det1024`](resultados-v2/v2_det1024/reporte/resultados.md) (secundaria, yolo8x a 1024).
Comparaciones pareadas: `benchmark/analisis/v2.py` → [`v2_pareadas.csv`](resultados-v2/v2/reporte/v2_pareadas.csv).

## En una página

1. **La comprobación D39.3 pasó.** ByteTrack, BoT-SORT, las 3 versiones de UCMC y `propio_kf_v1_1` salieron con tracks
   idénticos byte a byte a la v1.1 (20/20 cada uno). Solo cambió `propio_kf`, y ningún track quedó marcado como
   paralaje.
2. **`propio_kf` corregido alcanza a los demás.** HOTA 40.7 → 42.4 (+1.6 [+0.7, +2.8]), AssA +4.0 [+2.7, +5.2], cambios
   de identidad 1 665 → 506. Ahora **empata con BoT-SORT, UCMC y ByteTrack** en HOTA, AssA e IDF1.
3. **El ranking queda en un empate de cuatro.** BoT-SORT 42.5, `propio_kf` 42.4, UCMC por grupo 42.3, ByteTrack 41.9.
   La única diferencia significativa es la que ya existía: BoT-SORT le gana a ByteTrack.
4. **Detector a 1024 (secundaria): +4.4 a +5.2 de HOTA para todos los trackers,** con IC que excluye 0. Es más del doble
   que cualquier diferencia entre trackers. El cuello de botella sigue siendo el detector.
5. **P2:** apagar el filtro de paralaje subió el recall del decisor entre 0.5 y 0.95 puntos en todos, como estimaba
   D35.7. Los cuatro siguen empatados (F1 ≈ 83–84).
6. **P1:** aparece un indicio de que `propio_kf` resiste mejor el ego alto, pero es frágil (sección 3).

## 1. Ranking: v1.1 contra v2 (detector oficial, 640)

| tracker | HOTA v1.1 | HOTA v2 | AssA v1.1 | AssA v2 | IDF1 v1.1 | IDF1 v2 | IDSW v1.1 | IDSW v2 |
|---|---|---|---|---|---|---|---|---|
| botsort | 42.5 | 42.5 | 55.7 | 55.7 | 55.3 | 55.3 | 298 | 298 |
| **propio_kf** | 40.7 | **42.4** | 50.6 | **54.5** | 52.7 | **55.6** | 1 665 | **506** |
| ucmc_grupo_train | 42.3 | 42.3 | 53.6 | 53.6 | 55.1 | 55.1 | 614 | 614 |
| bytetrack | 41.9 | 41.9 | 54.5 | 54.5 | 54.5 | 54.5 | 342 | 342 |

Los otros tres no cambian porque sus tracks son idénticos y HOTA no depende del decisor.

**El cambio de tracker, aislado** (`propio_kf` contra `propio_kf_v1_1`, mismo run, 20 secuencias):

| métrica | Δ | IC 95 % | gana en |
|---|---|---|---|
| HOTA | +1.6 | [+0.7, +2.8] | 13/20 |
| AssA | +4.0 | [+2.7, +5.2] | 17/20 |
| IDF1 | +3.0 | [+1.2, +5.0] | 13/20 |
| DetA | +0.1 | [−1.0, +1.7] | 9/20 |

La corrección actúa donde se esperaba, en la asociación: AssA sube 4 puntos y DetA no se mueve. En ajuste la mejora fue
de +2.5 HOTA y +4.3 AssA (D36), así que en test se repite casi igual.

**Comparaciones del ranking que tocan a `propio_kf`** (A − B):

| A vs B | HOTA | AssA | IDF1 | v1.1 → v2 |
|---|---|---|---|---|
| propio_kf vs botsort | −0.2 [−1.1, +0.7] | −1.1 [−3.0, +0.5] | +0.3 [−1.1, +1.5] | perdía en las tres → **empate** |
| propio_kf vs ucmc_grupo_train | +0.1 [−0.7, +0.9] | +0.9 [−0.5, +2.1] | +0.5 [−0.7, +1.8] | perdía en las tres → **empate** |
| propio_kf vs bytetrack | +0.5 [−0.5, +1.4] | 0.0 [−2.1, +1.7] | +1.1 [−0.5, +2.3] | perdía en AssA → **empate** |

## 2. Detector a 1024 (configuración secundaria, D39.6)

| tracker | HOTA 640 | HOTA 1024 | ΔHOTA [IC 95 %] | ΔDetA | ΔAssA | ΔIDF1 |
|---|---|---|---|---|---|---|
| propio_kf | 42.4 | 47.6 | +5.2 [+0.9, +9.6] | +6.6 | +3.1 [−1.1, +8.2] | +8.4 |
| botsort | 42.5 | 47.3 | +4.8 [+0.8, +9.0] | +6.6 | +2.0 [−1.8, +6.8] | +7.5 |
| ucmc_grupo_train | 42.3 | 47.3 | +5.1 [+0.7, +9.3] | +6.1 | +3.7 [−0.7, +8.5] | +7.7 |
| bytetrack | 41.9 | 46.2 | +4.4 [+0.5, +8.5] | +6.6 | +1.1 [−3.3, +5.9] | +6.6 |

- **La ganancia viene de detectar más:** DetA sube 6–7 puntos e IDF1 7–8, todos con IC que excluye 0. AssA sube,
  pero sin significancia.
- **No mejora en todas las secuencias:** gana en 13–14 de 20, según el tracker. Por grupo de vuelo, promedio simple de HOTA:

  | grupo | 640 | 1024 | |
  |---|---|---|---|
  | cenital | 55.8–57.6 | 60.2–61.4 | sube |
  | oblicua_alta (vehículos chicos, 10 secuencias) | 28.8–29.3 | 40.1–43.0 | **sube ~12** |
  | oblicua_baja (vehículos grandes, 6 secuencias) | 42.5–43.5 | 36.2–37.6 | **baja ~6** |

  Es el mismo patrón que se vio en ajuste (D38.8): a 1024 se recuperan los vehículos chicos y se pierden los grandes.
- **Con 1024, el ranking cambia un poco:** `propio_kf` le gana a ByteTrack (HOTA +1.4 [+0.2, +2.4]) y empata con
  BoT-SORT y UCMC. BoT-SORT sigue ganándole a ByteTrack. Esto es un análisis de sensibilidad y no cambia las
  conclusiones oficiales (D39.6).

**Lección para el sistema real:** la regla de D38.2 eligió 640 porque en ajuste las dos resoluciones empataban, pero
test tiene el doble de vehículos chicos. La resolución conviene elegirla según la altura de vuelo: 1024 para tomas
altas y 640 para bajas. Eso no se probó aquí y queda como trabajo futuro.

## 3. P1 · Ego-movimiento

Diferencia pareada de ΔAssA (cuánto AssA se pierde entre el tramo bajo y el alto; positivo = A pierde menos), 11
secuencias:

| A vs B | v1.1 | v2 (640) | v2 (1024) |
|---|---|---|---|
| propio_kf vs bytetrack | +2.0 [−0.4, +7.9] | **+1.8 [+0.6, +4.0]** | **+3.3 [+1.2, +5.7]** |
| propio_kf vs botsort | +2.8 [−0.4, +9.2] | **+2.6 [+0.3, +6.2]** | +2.0 [−0.3, +3.2] |
| propio_kf vs ucmc_grupo_train | **+3.9 [+1.3, +6.4]** | +3.7 [−0.0, +5.5] | +0.8 [−1.7, +2.3] |
| las 3 parejas sin propio_kf | empate | empate | 2 significativas, sin patrón claro |

Hay un indicio constante: `propio_kf` siempre pierde menos AssA con ego alto (la diferencia es positiva en las 9
celdas). Pero la parte significativa cambia de pareja según la corrida, son 6 comparaciones sin corrección por
comparaciones múltiples y solo hay 11 secuencias. **Conclusión de P1:** ningún tracker es robustamente más estable con
ego alto. `propio_kf`, que estabiliza el Kalman con la homografía, muestra una tendencia a favor que hay que confirmar
con más datos.

## 4. P2 · Decisor de movimiento y el filtro de paralaje

Recall del decisor (frames, todas las secuencias juntas):

| tracker | v1.1 | v2 | Δ |
|---|---|---|---|
| bytetrack | 71.1 | 71.6 | +0.5 |
| botsort | 71.3 | 71.8 | +0.6 |
| ucmc_grupo_train | 72.0 | 73.0 | +1.0 |
| `propio_kf` de la v1.1 (`propio_kf_v1_1` en la v2) | 72.3 | 73.0 | +0.7 |

En los tres primeros los tracks son idénticos, así que el aumento es solo el filtro, que en la v1/v1.1 se equivocaba
casi siempre (D35.7). Para `propio_kf`, el filtro aporta +0.7 y el cambio de tracker −0.2 (72.8 contra 73.0 dentro de
la v2). La precisión no cambia (99.2–99.3). F1 de la v2: 83.2–84.1, con IC de ±5 puntos: **los cuatro siguen
empatados**, y el tracker no cambia la capacidad de decidir qué se mueve.

## 5. Conclusiones (v2, optimistas)

1. **El problema de `propio_kf` era sobre todo la gestión de tracks tentativos. Corregido (D37), no tiene desventaja:** queda en
   empate técnico con BoT-SORT, UCMC y ByteTrack.
2. **Entre trackers, las diferencias son de ≤ 1 punto de HOTA.** Solo BoT-SORT supera a ByteTrack de forma consistente
   (v1, v1.1, v2 y 1024).
3. **El detector pesa 5 veces más que el tracker:** resolución 1024 = +5 HOTA para todos. Y depende de la altura de
   vuelo.
4. **P1 y P2 no distinguen trackers** con 20 secuencias. Hay un indicio a favor de `propio_kf` en P1.

## Reproducir

```bash
cd benchmark
python bench.py correr  --manifiesto v2.yaml --split test --run v2
python analisis/comparar_runs.py runs/v1_1 runs/v2 --v2
python bench.py evaluar --manifiesto v2.yaml --split test --run v2
python bench.py reporte --manifiesto v2.yaml --run v2
python bench.py correr  --manifiesto v2.yaml --split test --detector yolo8x_1024 --run v2_det1024   # y evaluar/reporte igual
python analisis/v2.py
```
