# Resultados · run `v4`

Generado por `bench.py reporte` desde `eval/`. Solo secuencias de test; combinados por suma de conteos (D14). Ranking = una entrada por tracker (D23); referencia y cota no compiten.

## Ranking

| tracker | papel | HOTA | DetA | AssA | IDF1 | MOTA | IDSW | Frag |
|---|---|---|---|---|---|---|---|---|
| homo_sort | ranking | 34.4 | 24.4 | 48.9 | 43.4 | 25.7 | 193 | 1789 |
| bytetrack | ranking | 27.2 | 21.3 | 35.2 | 33.2 | 22.0 | 623 | 1393 |
| botsort | ranking | 32.7 | 23.6 | 45.6 | 40.3 | 24.5 | 307 | 1310 |
| ucmc_grupo_train | ranking | 33.9 | 25.7 | 45.2 | 42.4 | 24.1 | 555 | 2113 |
| ucmc | referencia | 34.3 | 25.8 | 46.0 | 43.0 | 24.1 | 557 | 2146 |
| propio_kf_v2 | referencia | 33.2 | 23.6 | 47.2 | 42.0 | 24.5 | 239 | 1827 |

![Ranking](ranking.png)

### HOTA por grupo (promedio simple por secuencia, descriptivo)

| grupo | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| oblicua_alta | 33.3 | 29.1 | 34.9 | 35.0 | 8 |
| oblicua_baja | 28.0 | 22.9 | 29.9 | 29.5 | 6 |

### HOTA por luz (promedio simple por secuencia, descriptivo)

| luz | botsort | bytetrack | homo_sort | ucmc_grupo_train | secuencias |
|---|---|---|---|---|---|
| ? | 31.0 | 26.4 | 32.7 | 32.6 | 14 |

## Comparaciones pareadas (IC 95 %, bootstrap de secuencias)

Un tracker gana solo si el IC de la diferencia excluye 0; si no, es empate técnico (D28).

| A | B | metrica | delta | ic95_bajo | ic95_alto | gana_en | n_secuencias | veredicto |
|---|---|---|---|---|---|---|---|---|
| homo_sort | bytetrack | HOTA | 7.3 | 4.9 | 10.3 | 14 | 14 | gana homo_sort |
| homo_sort | bytetrack | AssA | 13.7 | 9.1 | 19.8 | 14 | 14 | gana homo_sort |
| homo_sort | bytetrack | IDF1 | 10.2 | 7.0 | 14.2 | 14 | 14 | gana homo_sort |
| homo_sort | botsort | HOTA | 1.8 | 1.1 | 2.3 | 12 | 14 | gana homo_sort |
| homo_sort | botsort | AssA | 3.3 | 2.2 | 4.3 | 14 | 14 | gana homo_sort |
| homo_sort | botsort | IDF1 | 3.1 | 1.8 | 3.9 | 13 | 14 | gana homo_sort |
| homo_sort | ucmc_grupo_train | HOTA | 0.5 | -0.4 | 1.3 | 8 | 14 | empate |
| homo_sort | ucmc_grupo_train | AssA | 3.7 | 2.0 | 5.6 | 13 | 14 | gana homo_sort |
| homo_sort | ucmc_grupo_train | IDF1 | 1.0 | -0.7 | 2.3 | 8 | 14 | empate |
| bytetrack | botsort | HOTA | -5.5 | -8.8 | -3.1 | 0 | 14 | gana botsort |
| bytetrack | botsort | AssA | -10.4 | -16.9 | -5.4 | 0 | 14 | gana botsort |
| bytetrack | botsort | IDF1 | -7.1 | -11.5 | -4.1 | 0 | 14 | gana botsort |
| bytetrack | ucmc_grupo_train | HOTA | -6.7 | -9.4 | -4.7 | 0 | 14 | gana ucmc_grupo_train |
| bytetrack | ucmc_grupo_train | AssA | -10.0 | -16.0 | -4.9 | 3 | 14 | gana ucmc_grupo_train |
| bytetrack | ucmc_grupo_train | IDF1 | -9.2 | -12.7 | -6.6 | 0 | 14 | gana ucmc_grupo_train |
| botsort | ucmc_grupo_train | HOTA | -1.2 | -1.9 | -0.6 | 2 | 14 | gana ucmc_grupo_train |
| botsort | ucmc_grupo_train | AssA | 0.4 | -1.0 | 1.9 | 7 | 14 | empate |
| botsort | ucmc_grupo_train | IDF1 | -2.1 | -3.1 | -1.0 | 1 | 14 | gana ucmc_grupo_train |

## P1 · Estabilidad de identidad por tramo de ego

| tracker | bin | n_frames | n_gt_dets | secuencias | HOTA | AssA | IDSW | IDSW_por_1000 | indicativo |
|---|---|---|---|---|---|---|---|---|---|
| homo_sort | alto | 2790 | 57463 | 13 | 39.6 | 50.4 | 101 | 1.8 | False |
| homo_sort | medio | 1004 | 26071 | 12 | 29.2 | 48.2 | 51 | 2.0 | False |
| homo_sort | H_no_fiable | 515 | 9658 | 7 | 32.9 | 42.5 | 12 | 1.2 | False |
| homo_sort | bajo | 1390 | 32898 | 10 | 28.4 | 47.4 | 29 | 0.9 | False |
| bytetrack | alto | 2790 | 57463 | 13 | 30.5 | 34.9 | 400 | 7.0 | False |
| bytetrack | medio | 1004 | 26071 | 12 | 23.0 | 34.3 | 101 | 3.9 | False |
| bytetrack | H_no_fiable | 515 | 9658 | 7 | 25.5 | 31.2 | 65 | 6.7 | False |
| bytetrack | bajo | 1390 | 32898 | 10 | 24.4 | 38.3 | 57 | 1.7 | False |
| botsort | alto | 2790 | 57463 | 13 | 37.9 | 47.6 | 177 | 3.1 | False |
| botsort | medio | 1004 | 26071 | 12 | 27.1 | 43.7 | 64 | 2.5 | False |
| botsort | H_no_fiable | 515 | 9658 | 7 | 32.2 | 40.3 | 28 | 2.9 | False |
| botsort | bajo | 1390 | 32898 | 10 | 26.5 | 43.2 | 38 | 1.2 | False |
| ucmc_grupo_train | alto | 2790 | 57463 | 13 | 38.9 | 46.9 | 293 | 5.1 | False |
| ucmc_grupo_train | medio | 1004 | 26071 | 12 | 29.0 | 44.4 | 113 | 4.3 | False |
| ucmc_grupo_train | H_no_fiable | 515 | 9658 | 7 | 33.7 | 39.7 | 55 | 5.7 | False |
| ucmc_grupo_train | bajo | 1390 | 32898 | 10 | 27.7 | 42.9 | 94 | 2.9 | False |

### ΔAssA (alto − bajo), IC 95 %

| tracker | bajo | alto | dAssA | IC_inf | IC_sup | secuencias |
|---|---|---|---|---|---|---|
| homo_sort | bajo | alto | -4.6 | -8.8 | -1.1 | 9 |
| bytetrack | bajo | alto | -6.5 | -13.6 | -0.7 | 9 |
| botsort | bajo | alto | -5.0 | -12.1 | 1.0 | 9 |
| ucmc_grupo_train | bajo | alto | -4.9 | -8.2 | -1.8 | 9 |

### ¿Qué tracker pierde menos? Diferencia pareada de ΔAssA (A − B), IC 95 %

Positivo = A pierde menos AssA que B entre el tramo bajo y el alto. Gana solo si el IC excluye 0.

| A | B | dif_dAssA | IC_inf | IC_sup | secuencias | veredicto |
|---|---|---|---|---|---|---|
| homo_sort | bytetrack | 1.9 | -1.1 | 6.1 | 9 | empate |
| homo_sort | botsort | 0.4 | -2.6 | 4.7 | 9 | empate |
| homo_sort | ucmc_grupo_train | 0.4 | -1.4 | 1.9 | 9 | empate |
| bytetrack | botsort | -1.5 | -2.6 | -0.6 | 9 | botsort más estable |
| bytetrack | ucmc_grupo_train | -1.6 | -7.1 | 2.2 | 9 | empate |
| botsort | ucmc_grupo_train | -0.0 | -5.7 | 4.0 | 9 | empate |

![P1](p1.png)

## P2 · Decisor de movimiento contra movimiento real

| tracker | precision | recall | F1 | IC_inf | IC_sup | n_frames_emparejados | secuencias |
|---|---|---|---|---|---|---|---|
| homo_sort | 91.7 | 72.7 | 81.1 | 75.0 | 84.9 | 39861 | 14 |
| bytetrack | 89.2 | 65.4 | 75.4 | 67.0 | 79.9 | 34557 | 14 |
| botsort | 90.8 | 69.2 | 78.5 | 72.1 | 82.7 | 38214 | 14 |
| ucmc_grupo_train | 89.4 | 70.4 | 78.8 | 72.7 | 82.5 | 42871 | 14 |

![P2](p2.png)

### Latencias del decisor (descriptivo)

| tracker | tipo | tramos | pct_detectado | mediana_s |
|---|---|---|---|---|
| botsort | apagado | 0 | — | — |
| botsort | encendido | 595 | 49.84 | 1.18 |
| bytetrack | apagado | 0 | — | — |
| bytetrack | encendido | 595 | 46.66 | 1.45 |
| homo_sort | apagado | 0 | — | — |
| homo_sort | encendido | 595 | 50.79 | 1.29 |
| ucmc_grupo_train | apagado | 0 | — | — |
| ucmc_grupo_train | encendido | 595 | 56.66 | 1.17 |

## Secundario · Valor de conocer la cámara (UCMC)

Automática (referencia) → elegida por grupo en ajuste (ranking) → mejor por secuencia (cota).

| tracker | secuencia | HOTA | AssA | IDF1 |
|---|---|---|---|---|
| ucmc_grupo_train | COMBINADO | 33.9 | 45.2 | 42.4 |
| ucmc | COMBINADO_REFERENCIA | 34.3 | 46.0 | 43.0 |

## Secundario · Costo (ms por frame, relativo; misma máquina)

| tracker | total_ms |
|---|---|
| botsort | 22.88 |
| bytetrack | 20.44 |
| homo_sort | 20.69 |
| propio_kf_v2 | 20.47 |
| ucmc | 20.64 |
| ucmc_grupo_train | 20.53 |
