# Resultados · run `v3_det1024`

Generado por `bench.py reporte` desde `eval/`. Solo secuencias de test; combinados por suma de conteos (D14). Ranking = una entrada por tracker (D23); referencia y cota no compiten.

## Ranking

| tracker | papel | HOTA | DetA | AssA | IDF1 | MOTA | IDSW | Frag |
|---|---|---|---|---|---|---|---|---|
| homo_sort | ranking | 48.6 | 40.3 | 59.5 | 65.2 | 39.7 | 204 | 6302 |
| bytetrack | ranking | 46.2 | 39.0 | 55.7 | 61.1 | 38.7 | 546 | 4394 |
| botsort | ranking | 47.3 | 39.4 | 57.7 | 62.7 | 39.0 | 356 | 4238 |
| ucmc_grupo_train | ranking | 47.3 | 39.7 | 57.3 | 62.9 | 35.0 | 1087 | 7009 |
| ucmc | referencia | 47.2 | 39.6 | 57.2 | 62.6 | 34.8 | 1132 | 6901 |
| propio_kf_v2 | referencia | 47.6 | 39.8 | 57.6 | 64.0 | 38.5 | 727 | 6400 |
| ucmc_oraculo_seq | cota | 47.3 | 39.7 | 57.2 | 62.7 | 35.0 | 1182 | 7060 |

![Ranking](ranking.png)

### HOTA por grupo (promedio simple por secuencia, descriptivo)

| grupo | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| cenital | 61.4 | 60.2 | 61.8 | 60.4 | 4 |
| oblicua_alta | 42.1 | 40.1 | 43.5 | 43.0 | 10 |
| oblicua_baja | 36.8 | 36.2 | 38.1 | 37.0 | 6 |

### HOTA por luz (promedio simple por secuencia, descriptivo)

| luz | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| dia | 45.5 | 43.5 | 47.1 | 46.6 | 12 |
| niebla | 44.0 | 43.4 | 44.7 | 45.1 | 3 |
| noche | 41.9 | 41.3 | 42.3 | 39.8 | 5 |

## Comparaciones pareadas (IC 95 %, bootstrap de secuencias)

Un tracker gana solo si el IC de la diferencia excluye 0; si no, es empate técnico (D28).

| A | B | metrica | delta | ic95_bajo | ic95_alto | gana_en | n_secuencias | veredicto |
|---|---|---|---|---|---|---|---|---|
| homo_sort | bytetrack | HOTA | 2.4 | 1.3 | 3.7 | 18 | 20 | gana homo_sort |
| homo_sort | bytetrack | AssA | 3.8 | 2.2 | 5.7 | 18 | 20 | gana homo_sort |
| homo_sort | bytetrack | IDF1 | 4.1 | 2.3 | 6.2 | 16 | 20 | gana homo_sort |
| homo_sort | botsort | HOTA | 1.3 | 0.5 | 2.2 | 15 | 20 | gana homo_sort |
| homo_sort | botsort | AssA | 1.8 | 0.6 | 3.0 | 14 | 20 | gana homo_sort |
| homo_sort | botsort | IDF1 | 2.4 | 1.1 | 3.8 | 15 | 20 | gana homo_sort |
| homo_sort | ucmc_grupo_train | HOTA | 1.3 | 0.6 | 2.3 | 13 | 20 | gana homo_sort |
| homo_sort | ucmc_grupo_train | AssA | 2.2 | 1.3 | 3.3 | 17 | 20 | gana homo_sort |
| homo_sort | ucmc_grupo_train | IDF1 | 2.3 | 1.3 | 3.8 | 15 | 20 | gana homo_sort |
| bytetrack | botsort | HOTA | -1.1 | -1.8 | -0.6 | 2 | 20 | gana botsort |
| bytetrack | botsort | AssA | -2.0 | -3.3 | -1.2 | 4 | 20 | gana botsort |
| bytetrack | botsort | IDF1 | -1.7 | -2.9 | -0.9 | 2 | 20 | gana botsort |
| bytetrack | ucmc_grupo_train | HOTA | -1.1 | -2.8 | 0.8 | 5 | 20 | empate |
| bytetrack | ucmc_grupo_train | AssA | -1.6 | -3.8 | 0.7 | 6 | 20 | empate |
| bytetrack | ucmc_grupo_train | IDF1 | -1.8 | -4.3 | 1.1 | 6 | 20 | empate |
| botsort | ucmc_grupo_train | HOTA | -0.0 | -1.4 | 1.7 | 7 | 20 | empate |
| botsort | ucmc_grupo_train | AssA | 0.4 | -1.0 | 2.2 | 8 | 20 | empate |
| botsort | ucmc_grupo_train | IDF1 | -0.1 | -2.0 | 2.4 | 7 | 20 | empate |

## P1 · Estabilidad de identidad por tramo de ego

| tracker | bin | n_frames | n_gt_dets | secuencias | HOTA | AssA | IDSW | IDSW_por_1000 | indicativo |
|---|---|---|---|---|---|---|---|---|---|
| homo_sort | H_no_fiable | 1263 | 41678 | 9 | 36.4 | 52.3 | 12 | 0.3 | False |
| homo_sort | alto | 5420 | 61216 | 15 | 44.1 | 56.2 | 24 | 0.4 | False |
| homo_sort | bajo | 3735 | 97932 | 16 | 57.5 | 65.8 | 46 | 0.5 | False |
| homo_sort | medio | 6120 | 136775 | 17 | 47.4 | 55.9 | 122 | 0.9 | False |
| bytetrack | H_no_fiable | 1263 | 41678 | 9 | 32.9 | 45.3 | 40 | 1.0 | False |
| bytetrack | alto | 5420 | 61216 | 15 | 42.4 | 52.7 | 80 | 1.3 | False |
| bytetrack | bajo | 3735 | 97932 | 16 | 55.1 | 62.2 | 197 | 2.0 | False |
| bytetrack | medio | 6120 | 136775 | 17 | 44.7 | 52.1 | 229 | 1.7 | False |
| botsort | H_no_fiable | 1263 | 41678 | 9 | 33.8 | 48.6 | 38 | 0.9 | False |
| botsort | alto | 5420 | 61216 | 15 | 43.4 | 54.6 | 55 | 0.9 | False |
| botsort | bajo | 3735 | 97932 | 16 | 56.3 | 64.4 | 97 | 1.0 | False |
| botsort | medio | 6120 | 136775 | 17 | 45.8 | 54.0 | 166 | 1.2 | False |
| ucmc_grupo_train | H_no_fiable | 1263 | 41678 | 9 | 36.1 | 49.5 | 72 | 1.7 | False |
| ucmc_grupo_train | alto | 5420 | 61216 | 15 | 42.3 | 54.4 | 137 | 2.2 | False |
| ucmc_grupo_train | bajo | 3735 | 97932 | 16 | 55.5 | 62.9 | 434 | 4.4 | False |
| ucmc_grupo_train | medio | 6120 | 136775 | 17 | 46.7 | 54.2 | 444 | 3.2 | False |

### ΔAssA (alto − bajo), IC 95 %

| tracker | bajo | alto | dAssA | IC_inf | IC_sup | secuencias |
|---|---|---|---|---|---|---|
| homo_sort | bajo | alto | -5.2 | -8.4 | 0.8 | 11 |
| bytetrack | bajo | alto | -7.8 | -10.7 | -3.2 | 11 |
| botsort | bajo | alto | -6.6 | -9.4 | -1.6 | 11 |
| ucmc_grupo_train | bajo | alto | -5.3 | -7.1 | -1.5 | 11 |

### ¿Qué tracker pierde menos? Diferencia pareada de ΔAssA (A − B), IC 95 %

Positivo = A pierde menos AssA que B entre el tramo bajo y el alto. Gana solo si el IC excluye 0.

| A | B | dif_dAssA | IC_inf | IC_sup | secuencias | veredicto |
|---|---|---|---|---|---|---|
| homo_sort | bytetrack | 2.7 | 0.5 | 6.4 | 11 | homo_sort más estable |
| homo_sort | botsort | 1.4 | -0.2 | 3.9 | 11 | empate |
| homo_sort | ucmc_grupo_train | 0.2 | -2.0 | 3.7 | 11 | empate |
| bytetrack | botsort | -1.2 | -3.5 | -0.3 | 11 | botsort más estable |
| bytetrack | ucmc_grupo_train | -2.5 | -6.3 | -0.3 | 11 | ucmc_grupo_train más estable |
| botsort | ucmc_grupo_train | -1.2 | -4.2 | 1.4 | 11 | empate |

![P1](p1.png)

## P2 · Decisor de movimiento contra movimiento real

| tracker | precision | recall | F1 | IC_inf | IC_sup | n_frames_emparejados | secuencias |
|---|---|---|---|---|---|---|---|
| homo_sort | 98.9 | 71.3 | 82.8 | 76.6 | 89.1 | 216330 | 20 |
| bytetrack | 98.8 | 69.7 | 81.8 | 75.6 | 88.1 | 204051 | 20 |
| botsort | 98.9 | 70.3 | 82.2 | 76.0 | 88.5 | 207624 | 20 |
| ucmc_grupo_train | 98.7 | 71.3 | 82.8 | 76.8 | 88.9 | 223428 | 20 |

![P2](p2.png)

### Latencias del decisor (descriptivo)

| tracker | tipo | tramos | pct_detectado | mediana_s |
|---|---|---|---|---|
| botsort | apagado | 0 | — | — |
| botsort | encendido | 1447 | 68.42 | 0.55 |
| bytetrack | apagado | 0 | — | — |
| bytetrack | encendido | 1447 | 67.31 | 0.70 |
| homo_sort | apagado | 0 | — | — |
| homo_sort | encendido | 1447 | 67.70 | 0.54 |
| ucmc_grupo_train | apagado | 0 | — | — |
| ucmc_grupo_train | encendido | 1447 | 71.14 | 0.61 |

## Secundario · Valor de conocer la cámara (UCMC)

Automática (referencia) → elegida por grupo en ajuste (ranking) → mejor por secuencia (cota).

| tracker | secuencia | HOTA | AssA | IDF1 |
|---|---|---|---|---|
| ucmc_grupo_train | COMBINADO | 47.3 | 57.3 | 62.9 |
| ucmc | COMBINADO_REFERENCIA | 47.2 | 57.2 | 62.6 |
| ucmc_oraculo_seq | COMBINADO_COTA | 47.3 | 57.2 | 62.7 |

## Secundario · Costo (ms por frame, relativo; misma máquina)

| tracker | total_ms |
|---|---|
| botsort | 26.72 |
| bytetrack | 23.49 |
| homo_sort | 23.98 |
| propio_kf_v2 | 23.76 |
| ucmc | 24.22 |
| ucmc_grupo_train | 23.95 |
| ucmc_oraculo_seq | 23.93 |
