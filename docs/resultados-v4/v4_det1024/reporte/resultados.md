# Resultados · run `v4_det1024`

Generado por `bench.py reporte` desde `eval/`. Solo secuencias de test; combinados por suma de conteos (D14). Ranking = una entrada por tracker (D23); referencia y cota no compiten.

## Ranking

| tracker | papel | HOTA | DetA | AssA | IDF1 | MOTA | IDSW | Frag |
|---|---|---|---|---|---|---|---|---|
| homo_sort | ranking | 33.2 | 23.6 | 47.2 | 41.5 | 22.5 | 198 | 2060 |
| bytetrack | ranking | 24.7 | 19.5 | 31.8 | 29.4 | 17.9 | 674 | 1475 |
| botsort | ranking | 30.6 | 22.0 | 43.1 | 37.5 | 20.7 | 356 | 1361 |
| ucmc_grupo_train | ranking | 33.4 | 25.6 | 44.1 | 41.8 | 20.5 | 665 | 2770 |
| ucmc | referencia | 33.4 | 25.6 | 43.9 | 41.7 | 20.4 | 654 | 2749 |
| propio_kf_v2 | referencia | 31.8 | 22.5 | 45.2 | 39.5 | 20.9 | 295 | 2055 |

![Ranking](ranking.png)

### HOTA por grupo (promedio simple por secuencia, descriptivo)

| grupo | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| oblicua_alta | 33.1 | 28.4 | 35.8 | 36.3 | 8 |
| oblicua_baja | 24.4 | 19.5 | 27.0 | 28.7 | 6 |

### HOTA por luz (promedio simple por secuencia, descriptivo)

| luz | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| ? | 29.4 | 24.6 | 32.0 | 33.0 | 14 |

## Comparaciones pareadas (IC 95 %, bootstrap de secuencias)

Un tracker gana solo si el IC de la diferencia excluye 0; si no, es empate técnico (D28).

| A | B | metrica | delta | ic95_bajo | ic95_alto | gana_en | n_secuencias | veredicto |
|---|---|---|---|---|---|---|---|---|
| homo_sort | bytetrack | HOTA | 8.5 | 6.0 | 11.6 | 14 | 14 | gana homo_sort |
| homo_sort | bytetrack | AssA | 15.4 | 10.7 | 21.4 | 14 | 14 | gana homo_sort |
| homo_sort | bytetrack | IDF1 | 12.1 | 8.4 | 16.3 | 13 | 14 | gana homo_sort |
| homo_sort | botsort | HOTA | 2.6 | 1.6 | 3.7 | 14 | 14 | gana homo_sort |
| homo_sort | botsort | AssA | 4.1 | 2.4 | 6.5 | 14 | 14 | gana homo_sort |
| homo_sort | botsort | IDF1 | 4.0 | 2.3 | 5.9 | 13 | 14 | gana homo_sort |
| homo_sort | ucmc_grupo_train | HOTA | -0.2 | -1.2 | 0.6 | 3 | 14 | empate |
| homo_sort | ucmc_grupo_train | AssA | 3.1 | 1.7 | 4.4 | 11 | 14 | gana homo_sort |
| homo_sort | ucmc_grupo_train | IDF1 | -0.3 | -2.4 | 1.5 | 6 | 14 | empate |
| bytetrack | botsort | HOTA | -6.0 | -9.6 | -3.1 | 1 | 14 | gana botsort |
| bytetrack | botsort | AssA | -11.3 | -18.8 | -5.5 | 2 | 14 | gana botsort |
| bytetrack | botsort | IDF1 | -8.1 | -13.0 | -4.5 | 0 | 14 | gana botsort |
| bytetrack | ucmc_grupo_train | HOTA | -8.7 | -11.3 | -6.6 | 0 | 14 | gana ucmc_grupo_train |
| bytetrack | ucmc_grupo_train | AssA | -12.3 | -18.3 | -7.6 | 0 | 14 | gana ucmc_grupo_train |
| bytetrack | ucmc_grupo_train | IDF1 | -12.4 | -15.5 | -9.8 | 0 | 14 | gana ucmc_grupo_train |
| botsort | ucmc_grupo_train | HOTA | -2.8 | -4.3 | -1.5 | 1 | 14 | gana ucmc_grupo_train |
| botsort | ucmc_grupo_train | AssA | -1.0 | -3.9 | 0.8 | 3 | 14 | empate |
| botsort | ucmc_grupo_train | IDF1 | -4.3 | -6.5 | -2.1 | 2 | 14 | gana ucmc_grupo_train |

## P1 · Estabilidad de identidad por tramo de ego

| tracker | bin | n_frames | n_gt_dets | secuencias | HOTA | AssA | IDSW | IDSW_por_1000 | indicativo |
|---|---|---|---|---|---|---|---|---|---|
| homo_sort | alto | 2790 | 57463 | 13 | 39.8 | 50.5 | 104 | 1.8 | False |
| homo_sort | medio | 1004 | 26071 | 12 | 25.9 | 44.5 | 53 | 2.0 | False |
| homo_sort | H_no_fiable | 515 | 9658 | 7 | 34.2 | 44.4 | 15 | 1.6 | False |
| homo_sort | bajo | 1390 | 32898 | 10 | 24.6 | 38.8 | 26 | 0.8 | False |
| bytetrack | alto | 2790 | 57463 | 13 | 30.0 | 34.2 | 417 | 7.3 | False |
| bytetrack | medio | 1004 | 26071 | 12 | 19.1 | 28.9 | 108 | 4.1 | False |
| bytetrack | H_no_fiable | 515 | 9658 | 7 | 23.4 | 28.8 | 63 | 6.5 | False |
| bytetrack | bajo | 1390 | 32898 | 10 | 18.1 | 26.7 | 86 | 2.6 | False |
| botsort | alto | 2790 | 57463 | 13 | 37.7 | 47.2 | 169 | 2.9 | False |
| botsort | medio | 1004 | 26071 | 12 | 23.6 | 40.5 | 75 | 2.9 | False |
| botsort | H_no_fiable | 515 | 9658 | 7 | 31.2 | 39.6 | 32 | 3.3 | False |
| botsort | bajo | 1390 | 32898 | 10 | 20.1 | 31.0 | 80 | 2.4 | False |
| ucmc_grupo_train | alto | 2790 | 57463 | 13 | 39.6 | 47.8 | 361 | 6.3 | False |
| ucmc_grupo_train | medio | 1004 | 26071 | 12 | 27.0 | 41.0 | 133 | 5.1 | False |
| ucmc_grupo_train | H_no_fiable | 515 | 9658 | 7 | 35.1 | 41.1 | 63 | 6.5 | False |
| ucmc_grupo_train | bajo | 1390 | 32898 | 10 | 25.1 | 36.3 | 108 | 3.3 | False |

### ΔAssA (alto − bajo), IC 95 %

| tracker | bajo | alto | dAssA | IC_inf | IC_sup | secuencias |
|---|---|---|---|---|---|---|
| homo_sort | bajo | alto | -3.3 | -7.3 | 2.1 | 9 |
| bytetrack | bajo | alto | -2.3 | -7.8 | 2.6 | 9 |
| botsort | bajo | alto | -3.0 | -8.0 | 3.0 | 9 |
| ucmc_grupo_train | bajo | alto | -4.8 | -7.3 | -2.0 | 9 |

### ¿Qué tracker pierde menos? Diferencia pareada de ΔAssA (A − B), IC 95 %

Positivo = A pierde menos AssA que B entre el tramo bajo y el alto. Gana solo si el IC excluye 0.

| A | B | dif_dAssA | IC_inf | IC_sup | secuencias | veredicto |
|---|---|---|---|---|---|---|
| homo_sort | bytetrack | -1.0 | -2.6 | 1.6 | 9 | empate |
| homo_sort | botsort | -0.3 | -1.8 | 2.1 | 9 | empate |
| homo_sort | ucmc_grupo_train | 1.5 | -0.6 | 4.5 | 9 | empate |
| bytetrack | botsort | 0.7 | -1.7 | 1.7 | 9 | empate |
| bytetrack | ucmc_grupo_train | 2.5 | -1.6 | 5.5 | 9 | empate |
| botsort | ucmc_grupo_train | 1.8 | -2.3 | 5.7 | 9 | empate |

![P1](p1.png)

## P2 · Decisor de movimiento contra movimiento real

| tracker | precision | recall | F1 | IC_inf | IC_sup | n_frames_emparejados | secuencias |
|---|---|---|---|---|---|---|---|
| homo_sort | 89.2 | 73.2 | 80.4 | 74.8 | 84.1 | 39247 | 14 |
| bytetrack | 87.2 | 61.6 | 72.2 | 64.1 | 77.5 | 32196 | 14 |
| botsort | 88.8 | 68.6 | 77.4 | 70.8 | 81.8 | 36475 | 14 |
| ucmc_grupo_train | 87.1 | 70.7 | 78.0 | 71.5 | 82.3 | 44209 | 14 |

![P2](p2.png)

### Latencias del decisor (descriptivo)

| tracker | tipo | tramos | pct_detectado | mediana_s |
|---|---|---|---|---|
| botsort | apagado | 0 | — | — |
| botsort | encendido | 595 | 50.76 | 1.21 |
| bytetrack | apagado | 0 | — | — |
| bytetrack | encendido | 595 | 47.00 | 1.32 |
| homo_sort | apagado | 0 | — | — |
| homo_sort | encendido | 595 | 52.84 | 1.36 |
| ucmc_grupo_train | apagado | 0 | — | — |
| ucmc_grupo_train | encendido | 595 | 58.94 | 1.02 |

## Secundario · Valor de conocer la cámara (UCMC)

Automática (referencia) → elegida por grupo en ajuste (ranking) → mejor por secuencia (cota).

| tracker | secuencia | HOTA | AssA | IDF1 |
|---|---|---|---|---|
| ucmc_grupo_train | COMBINADO | 33.4 | 44.1 | 41.8 |
| ucmc | COMBINADO_REFERENCIA | 33.4 | 43.9 | 41.7 |

## Secundario · Costo (ms por frame, relativo; misma máquina)

| tracker | total_ms |
|---|---|
| botsort | 22.86 |
| bytetrack | 20.43 |
| homo_sort | 20.71 |
| propio_kf_v2 | 20.49 |
| ucmc | 20.73 |
| ucmc_grupo_train | 20.64 |
