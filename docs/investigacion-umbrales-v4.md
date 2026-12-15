# Investigación: ¿los umbrales de confianza del detector afectaron los resultados de la v4?

> **Fecha:** 2026-12-15 · **Pregunta:** "¿Comprobaste si de alguna forma los umbrales de confianza entre un GT y otro
> afectaron los resultados?" Es decir: los umbrales `conf_high` 0.20 y `conf_low` 0.05 se calibraron en UAVDT (D21,
> D32.1) y se congelaron para VisDrone (D44.2). ¿Cambian con ellos las métricas de la v4 y, sobre todo, la comparación
> Homo-Sort v3 contra BoT-SORT y contra los demás?
>
> **Se apoya en** [`investigacion-v4-lectura-detector.md`](investigacion-v4-lectura-detector.md) §3.3 (las confianzas
> son más bajas en VisDrone; con la regla D21 en val, `conf_high` caería en ~0.05). Eso no se repite: aquí se verifica el
> número clave y se mide **qué les pasa a los trackers**.
>
> **Convención:** **[V]** = verificado hoy en la fuente primaria enlazada · **[Repo]** = leído en un CSV o documento
> del repo (se da la ruta) · **[Derivado]** = cálculo de este documento (scripts y runs nombrados abajo) ·
> **[Propuesta]** = interpretación o idea, no medida · **[NV]** = no verificado.
>
> **Qué se corrió.** Solo VisDrone **val** (las 6 secuencias de ajuste de `v4.yaml`):
> - `bench.py ajuste --que det` (la calibración D21 del repo) → `benchmark/runs/v4_val_umbrales/ajuste/`.
> - 5 corridas completas de los 6 trackers (`correr` + `evaluar`, `--split ajuste`), una por manifiesto
>   `benchmark/diagnostico_v4_umbrales*.yaml` (copias de `v4.yaml` donde **solo** cambia `conf_high`; cabecera
>   "DIAGNÓSTICO, solo val, NUNCA --split test"). Runs `v4_val_umbrales` (0.05), `_010`, `_020` (control), `_030`, `_050`.
> - Comparación: `benchmark/analisis/umbrales_d46.py` → `runs/v4_val_umbrales/reporte/d46_{medias,pareadas}.csv`.
>
> **Qué no se tocó.** Test-dev de VisDrone y test de UAVDT siguen cerrados (D39.7, D44.11): nada se corrió con
> `--split test`. No se modificó `v4.yaml`, ningún run existente, `datos/` ni `DECISIONS.md`. Lo de UAVDT (§6) sale
> solo de CSVs y documentos existentes.

---

## En una página

| # | Pregunta | Respuesta corta |
|---|---|---|
| 1 | ¿Cómo actúan los umbrales en cada tracker? | Los cuatro usan el mismo esquema de dos rondas (estilo ByteTrack): detecciones ≥ `conf_high` en la 1.ª ronda y las que crean tracks; entre `conf_low` y `conf_high`, una 2.ª ronda solo con IoU. **Diferencia de diseño que importa:** Homo-Sort, BoT-SORT y ByteTrack emparejan la 1.ª ronda con **IoU × confianza ≥ 0.2**, así que una detección con confianza < 0.20 *nunca* puede continuar un track en la 1.ª ronda; UCMC usa una distancia en el suelo **sin la confianza**. Con umbrales iguales para todos la comparación es "justa" en entrada, pero **bajar `conf_high` favorece por diseño a UCMC** (§1) |
| 2 | ¿Qué da la regla D21 en val? | `conf_high` **0.05** (F1 0.448, máximo en el piso de la caché; la curva baja de forma monótona) y `conf_low` **0.05** (precisión 0.66 ≥ 0.5). Con los dos iguales **no queda segunda ronda**. Verificado: mediana de confianza de los aciertos 0.62 y 22 % de ellos < 0.20 [Derivado] (§2) |
| 3 | ¿Cambian los resultados? | **Las métricas absolutas, sí, y para peor.** Con los umbrales recalibrados **todos los trackers bajan** de HOTA salvo UCMC (Homo-Sort 35.2 → 31.7, BoT-SORT 33.5 → 31.5, ByteTrack 29.1 → 27.1, UCMC por grupo 34.8 → 34.6). El mejor HOTA de cada tracker está en 0.20–0.30, no en 0.05: **maximizar el F1 del detector no maximiza el HOTA del tracker** (§4) |
| 4 | ¿Y la comparación Homo-Sort − BoT-SORT? | ΔHOTA: **+1.45 (oficial) → +0.33 (recalibrado)**; ΔAssA +3.87 → +1.75 (6/6). En la rejilla 0.10 / 0.30 / 0.50 se queda en +1.28 / +1.19 / +1.25. **El signo no cambia nunca**, pero con la regla escrita antes (§3) el delta de HOTA cae a menos de la mitad en el punto recalibrado → **la conclusión de la v4 queda condicionada a los umbrales**: depende de que exista la segunda ronda (`conf_high` > `conf_low`). La ventaja en AssA se sostiene en todos los puntos (§5) |
| 4b | ¿Y contra los demás? | Contra **ByteTrack**, robusta (+3.9 a +5.3 en todos los puntos, 6/6). Contra **UCMC por grupo** el empate de HOTA **cambia de signo** con umbrales bajos (+0.58 → −0.39 en 0.10 → −1.48 en 0.05), como predice §1. El "empate con UCMC" de la v4 depende de los umbrales |
| 5 | ¿Importó en UAVDT (v1–v3)? | Poco a nivel de detector: en UAVDT la curva F1 es plana entre 0.05 y 0.35 (0.79–0.81) y solo el 6 % de los aciertos tiene confianza < 0.20. El único dato con otros umbrales es el barrido de UCMC (0.35/0.10 contra 0.20/0.05): +0.3 de HOTA medio. **No hay ningún dato en UAVDT de la comparación entre trackers con otros umbrales** (§6) |
| 6 | Sospechoso | (a) la regla D21 da un punto degenerado en VisDrone (máximo en el borde de la caché, `conf_high` = `conf_low`); (b) la calibración del repo cuenta como FP las detecciones sobre distractores (precisión 66.2 contra 67.7 del documento anterior); (c) con la regla D25, `oblicua_baja` (DetA 15.5) se excluiría en val; (d) el control reproduce `v4_val` byte a byte (§7) |

---

## 1. Cómo usa cada tracker los umbrales [Repo + V]

Entrada común (`benchmark/correr.py`): a todos les llega lo mismo, `cache.por_frame(f, conf_entrada)` con
`conf_entrada` = 0.05 (líneas 110 y 123); `conf_entrada` no pasa al tracker (línea 42). La caché del laboratorio se
cortó en 0.05 (D2, D44.14): **nada por debajo de 0.05 existe**.

| Tracker | Separación alta / baja | 1.ª ronda (tracks confirmados o perdidos) | 2.ª ronda | Nacen tracks con | Tentativos |
|---|---|---|---|---|---|
| **Homo-Sort v3** (`VD - Trackers To Real Implementation/homo_sort.py`) | `fuertes` = conf ≥ `conf_high`; `debiles` = [`conf_low`, `conf_high`) (l. 198–199) | IoU con cajas infladas 3 px **× confianza ≥ 0.20** (`match_iou`, l. 59 y 202; la fusión en `_asociar`) | Solo IoU ≥ 0.5 con las débiles, para los confirmados sin pareja, incluidos los perdidos (l. 61, 206) | Fuertes sin pareja (l. 223) | Solo con fuertes sobrantes, IoU × conf ≥ 0.3 (l. 62, 213); sin pareja mueren ya (l. 218) |
| **BoT-SORT** y **ByteTrack** (Ultralytics 8.4.192, `adaptador_ultralytics.py` l. 124–126) | `track_high_thresh` = `conf_high`; bajas = conf > `track_low_thresh` (estricto) y < alto (`byte_tracker.py` l. 337–338) | `1 − IoU·score ≤ match_thresh` 0.8, es decir **IoU × confianza ≥ 0.2** (`fuse_score: True`; `matching.fuse_score` l. 164–167; l. 397). BoT-SORT añade la GMC | Solo IoU ≥ 0.5, y **solo tracks en estado Tracked** (no los perdidos) (l. 450–452) | `new_track_thresh` = `conf_high` (l. 500) | Con altas sobrantes, IoU × conf ≥ 0.3 (l. 480) |
| **UCMC** (`tracker_ucmc.py`) | fuertes ≥ `conf_high`, débiles < `conf_high` tras filtrar < `conf_low` (l. 485, 492–493) | Distancia de Mahalanobis en el suelo, **sin la confianza** (`_asociar`, l. 467–469) | Misma distancia, débiles contra el resto | Fuertes sin pareja (l. 521) | 3 detecciones seguidas |

Además: `min_hits` 4 y `max_miss_sec` 1 s comunes (`comun.py` l. 50–53); la versión `ucmc` automática usa `conf_high`
también para estimar la altura (l. 223), pero `ucmc_grupo_train` tiene la cámara fija.

**¿Pueden los mismos umbrales favorecer a uno por diseño?** Sí, de dos formas [Derivado del código]:

1. **IoU × confianza contra distancia sin confianza.** En Homo-Sort, BoT-SORT y ByteTrack una detección con
   confianza < 0.20 no puede ganar la 1.ª ronda aunque su IoU sea 1 (0.19 × 1 < 0.2). Con `conf_high` 0.20 esas
   detecciones van a la 2.ª ronda (solo IoU) y se usan. Si `conf_high` baja a 0.05 y `conf_low` también es 0.05, pasan
   a la 1.ª ronda, **donde no pueden emparejar**, y ya no hay 2.ª ronda: solo pueden **crear tracks nuevos**, que casi
   nunca se confirman (un tentativo necesita IoU × conf ≥ 0.3). UCMC no tiene ese freno: las usa en la 1.ª ronda.
   Conclusión: **bajar `conf_high` hacia `conf_low` ayuda a UCMC frente a los otros tres por diseño**.
2. **Quién entra a la 2.ª ronda.** En Homo-Sort la 2.ª ronda incluye tracks perdidos; en Ultralytics solo los activos.
   Por eso Homo-Sort aprovecha más las detecciones débiles, y la ventaja de Homo-Sort sobre BoT-SORT *debería* crecer
   cuanto más trabajo hace la 2.ª ronda y desaparecer si la 2.ª ronda no existe [Propuesta, coherente con §5].

**Fuentes externas.** El artículo de ByteTrack usa por defecto un umbral de detección τ = 0.6 ("the default detection
score threshold τ is 0.6"), crea tracks con las cajas altas sin pareja, usa solo IoU en la 2.ª asociación, y muestra
(Fig. 3, τ de 0.2 a 0.8) que BYTE es más robusto al umbral que SORT ([Zhang et al., ByteTrack, §3–4.2][bt] [V]). En el
código oficial, `det_thresh = track_thresh + 0.1` para crear tracks y la banda baja empieza en 0.1 fijo
([ifzhang/ByteTrack, `byte_tracker.py`][btcode] [V]). Ultralytics trae 0.25 / 0.1 / 0.25 (alto / bajo / nuevo) en
`bytetrack.yaml` y `botsort.yaml` (leído en la instalación local 8.4.192 [V]) y su documentación aconseja bajar
`track_low_thresh` con un detector ruidoso ([Ultralytics, Track][ul] [V]). Defaults de BoxMOT: [NV].

---

## 2. Recalibración en VisDrone val con la regla D21 [Derivado]

Se usó el código del repo tal cual (`ajuste.det_eval`, el mismo de D32.1 y D38.2): `bench.py ajuste --split ajuste
--manifiesto v4.yaml --run v4_val_umbrales --que det` (solo lee; no cambia `v4.yaml`).

| conf | 0.05 | 0.10 | 0.15 | **0.20** (v4) | 0.30 | 0.50 |
|---|---|---|---|---|---|---|
| Precisión | 66.2 | 72.9 | 76.7 | 79.6 | 83.7 | 88.1 |
| Recall | 33.9 | 30.7 | 28.6 | 27.0 | 24.4 | 19.7 |
| F1 | **44.8** | 43.2 | 41.6 | 40.3 | 37.7 | 32.2 |

`runs/v4_val_umbrales/ajuste/det_curva.csv`. **Resultado: `conf_high` 0.05, `conf_low` 0.05, `conf_entrada` 0.05.**
El máximo de F1 está en el primer punto de la rejilla, que es el piso de la caché: el óptimo real podría estar más
abajo y no se puede medir (el documento anterior lo estimó cerca de 0.05 con detecciones a 0.001 en 300 frames).

**Número clave verificado:** confianza de los aciertos a IoU ≥ 0.5 (caché ≥ 0.05, regiones ignoradas y distractores
como en el harness): 13 640 aciertos, **mediana 0.615**, percentil 25 0.231, **22.2 % por debajo de 0.20**; mediana de
los FP 0.160. Coincide con el documento anterior (0.62, 22 %).

---

## 3. Regla de lectura (escrita antes de correr los trackers)

Se escribió en este archivo antes de lanzar las corridas, igual que D45.4. Referencia: `v4_val` (0.20 / 0.05), donde
Homo-Sort − BoT-SORT da ΔHOTA +1.45.

1. **Principal.** Con los umbrales recalibrados (0.05 / 0.05), si la ventaja de Homo-Sort sobre BoT-SORT en HOTA
   **cambia de signo o se reduce a menos de la mitad** (< +0.73), la conclusión de la v4 queda **condicionada a los
   umbrales**. Si baja menos de la mitad (o sube), es un matiz.
2. **Rejilla** (`conf_high` 0.10, 0.30, 0.50; `conf_low` 0.05): si en algún punto ΔHOTA cambia de signo, se reporta
   como sensibilidad.
3. Con 6 secuencias se lee el **cambio del delta**, no la significancia. ByteTrack y UCMC: misma regla, secundaria.
4. Control: `v4_val_umbrales_020` repite `v4_val`; si no lo reproduce, los cambios menores que esa diferencia no se
   leen.

---

## 4. Métricas por tracker y umbral [Derivado]

Media por secuencia (6 de val, protocolo `todos`); IDSW sumado. `conf_low` = `conf_entrada` = 0.05 en todas.
Fuente: `runs/v4_val_umbrales/reporte/d46_medias.csv`.

| `conf_high` | Tracker | HOTA | DetA | AssA | IDF1 | IDSW |
|---|---|---|---|---|---|---|
| **0.05** (recalibrado) | Homo-Sort v3 | 31.65 | 22.33 | 50.90 | 35.99 | 23 |
| | BoT-SORT | 31.45 | 22.53 | 49.34 | 35.98 | 51 |
| | UCMC por grupo | **34.59** | 27.36 | 46.44 | 40.08 | 191 |
| | ByteTrack | 27.12 | 19.94 | 41.38 | 30.58 | 89 |
| 0.10 | Homo-Sort v3 | 33.42 | 23.55 | 53.31 | 38.28 | 29 |
| | BoT-SORT | 31.72 | 22.89 | 49.22 | 36.16 | 65 |
| | UCMC por grupo | **34.62** | 27.05 | 46.94 | 40.33 | 136 |
| | ByteTrack | 27.62 | 20.17 | 42.17 | 31.26 | 96 |
| **0.20** (oficial = control) | Homo-Sort v3 | **35.21** | 24.68 | 56.67 | 40.09 | 25 |
| | BoT-SORT | 33.48 | 24.31 | 51.03 | 38.29 | 54 |
| | UCMC por grupo | 34.84 | 26.48 | 49.13 | 40.49 | 78 |
| | ByteTrack | 29.06 | 21.45 | 43.52 | 33.11 | 87 |
| 0.30 | Homo-Sort v3 | **35.21** | 24.59 | 56.89 | 39.91 | 25 |
| | BoT-SORT | 33.81 | 24.33 | 52.20 | 38.56 | 48 |
| | UCMC por grupo | 35.15 | 25.45 | 53.34 | 40.57 | 68 |
| | ByteTrack | 29.96 | 21.77 | 45.58 | 34.73 | 74 |
| 0.50 | Homo-Sort v3 | **33.66** | 22.76 | 57.29 | 37.02 | 16 |
| | BoT-SORT | 31.78 | 22.52 | 50.72 | 35.48 | 36 |
| | UCMC por grupo | 33.38 | 23.00 | 55.40 | 37.04 | 40 |
| | ByteTrack | 28.92 | 20.24 | 46.61 | 32.98 | 54 |

(`propio_kf_v2` y `ucmc` automático, fuera del ranking, están en el CSV: siguen el mismo patrón.)

Lectura:

- **Bajar el umbral empeora a los trackers que fusionan la confianza.** De 0.20 a 0.05, Homo-Sort pierde 3.6 de HOTA,
  BoT-SORT 2.0 y ByteTrack 1.9; UCMC por grupo, 0.25. Y no es solo asociación: el **recall de Homo-Sort baja**
  (DetRe 26.6 → 24.0; FN sumados 29 642 → 30 823) aunque le llegan más detecciones. Es el mecanismo de §1: las
  detecciones de 0.05–0.20 pierden la 2.ª ronda y no pueden ganar la 1.ª. UCMC, que no fusiona la confianza, sí las
  usa (DetA 26.5 → 27.4) a cambio de más FP (2 529 → 3 862) e IDSW (78 → 191).
- **El mejor HOTA de cada tracker está en 0.20–0.30**, no en el punto que elige la regla D21. Es decir: la regla "mejor
  F1 del detector" sirvió en UAVDT (curva plana, §6) pero **en VisDrone escoge un punto malo para los trackers**.
- El HOTA absoluto de la v4 (~34 en test-dev) **no está deprimido por los umbrales**: en val, ningún otro `conf_high`
  probado sube el HOTA de Homo-Sort por encima del oficial (0.30 empata).

---

## 5. La comparación: Homo-Sort − X, pareado por secuencia [Derivado]

Bootstrap pareado (D28, `estadistica.bootstrap_pareado`, n = 2000, protocolo `todos`), igual que `nms_d45.py`. El
delta es sobre conteos combinados de las 6 secuencias (por eso no es la resta de las medias de §4). "g/6" = en cuántas
secuencias gana Homo-Sort. Fuente: `runs/v4_val_umbrales/reporte/d46_pareadas.csv`.

| `conf_high` | vs BoT-SORT ΔHOTA | vs BoT-SORT ΔAssA | vs UCMC por grupo ΔHOTA | vs ByteTrack ΔHOTA |
|---|---|---|---|---|
| **0.05** (recalibrado) | **+0.33** [+0.02, +0.57] 4/6 | +1.75 [+1.21, +2.23] 6/6 | **−1.48** [−4.74, +0.90] 1/6 | +4.17 [+2.11, +6.15] 6/6 |
| 0.10 | +1.28 [+0.60, +2.54] 6/6 | +2.58 [+0.86, +6.31] 6/6 | −0.39 [−2.42, +1.15] 2/6 | +4.83 [+2.80, +6.72] 6/6 |
| **0.20** (oficial) | +1.45 [+0.55, +2.88] 5/6 | +3.87 [+1.45, +8.62] 6/6 | +0.58 [−0.65, +1.48] 4/6 | +5.26 [+2.96, +7.20] 6/6 |
| 0.20 (control) | +1.45 (idéntico) | +3.87 (idéntico) | +0.58 (idéntico) | +5.26 (idéntico) |
| 0.30 | +1.19 [+0.33, +2.75] 5/6 | +3.42 [+1.20, +8.00] 6/6 | +0.37 [−0.78, +1.21] 2/6 | +4.44 [+2.14, +6.64] 6/6 |
| 0.50 | +1.25 [+0.24, +2.94] 5/6 | +4.08 [+1.25, +10.26] 6/6 | +0.40 [−0.15, +0.88] 5/6 | +3.89 [+1.59, +6.17] 6/6 |

ΔDetA de Homo-Sort − BoT-SORT: −0.19 (0.05), +0.62, +0.35, +0.20, +0.12. ΔIDF1: +0.18, +1.92, +1.72, +1.24, +1.19.

**Aplicación de la regla (§3):**

1. **Principal: se cumple la condición.** Con los umbrales recalibrados, ΔHOTA pasa de +1.45 a **+0.33** (−77 %, menos
   de la mitad). Por la regla escrita antes, **la conclusión de la v4 (D44.17) queda condicionada a los umbrales.** El
   signo no cambia y la ventaja en AssA sigue en 6/6 (+1.75), pero en HOTA casi desaparece.
2. **Rejilla: ningún cambio de signo.** Con cualquier `conf_high` > `conf_low` (0.10–0.50) el delta se queda entre
   +1.19 y +1.45 (82–100 % del oficial). La sensibilidad no es gradual: **se concentra en el punto donde la 2.ª ronda
   desaparece** (0.05 = 0.05).
3. Secundarias: contra ByteTrack, robusta en todos los puntos (−21 % en el peor). Contra UCMC por grupo, el signo
   **cambia** con umbrales bajos (0.10 y 0.05), como predice §1.

**Cómo escribirlo en la tesis [Propuesta]:**

> La ventaja de Homo-Sort v3 sobre BoT-SORT se repite en val de VisDrone con `conf_high` entre 0.10 y 0.50 (ΔHOTA
> +1.2 a +1.5), pero se reduce a +0.3 si los dos umbrales coinciden (0.05, lo que da la regla de calibración en
> VisDrone), porque entonces desaparece la segunda ronda de asociación, que es donde Homo-Sort aprovecha mejor las
> detecciones débiles. La ventaja en AssA se mantiene en todos los casos. El empate con UCMC depende de los umbrales:
> con umbrales bajos UCMC queda por delante, porque su asociación no pondera la confianza.

**Por qué esto no reabre la v4 [Propuesta].** El punto recalibrado no es "el bueno" con otros números: empeora a tres
de los cuatro trackers y es un caso límite de la regla (máximo en el borde de la caché). La v4 se fijó con 0.20 / 0.05
antes de mirar test-dev (D44.2) y en val ese punto es, además, el mejor o casi el mejor para todos. Lo que este
diagnóstico añade es una **condición de validez**: la afirmación principal vale "con asociación en dos rondas", y eso
tiene que constar. Medirlo en test-dev no se puede (cerrado); para una v5, fijar los umbrales y la regla antes del test
nuevo, y no usar "mejor F1" si su máximo cae en el borde de la caché.

---

## 6. ¿Importaron los umbrales en UAVDT (v1–v3)? [Repo + Derivado de CSVs existentes]

- **La calibración era estable.** Curva del detector en ajuste de UAVDT (`runs/v1_ajuste/ajuste/det_curva.csv`): F1
  0.792 (0.05), 0.805 (0.10), 0.808 (0.15), **0.808 (0.20)**, 0.806 (0.25), 0.804 (0.30), 0.800 (0.35). Cualquier
  `conf_high` entre 0.10 y 0.35 está a menos de 0.01 de F1 del elegido. En VisDrone la curva cae de 0.448 a 0.377 en
  el mismo tramo.
- **Pocos aciertos bajo 0.20:** 6 % en UAVDT contra 22 % en VisDrone (documento anterior, §3.3). El freno de §1
  (IoU × confianza ≥ 0.2) afectaba a muy pocas detecciones en UAVDT.
- **Los cuatro detectores candidatos de la v2 calibraron el mismo 0.20** ([`detector-v2.md`](detector-v2.md)), y el
  control reprodujo D32.1.
- **El único dato de trackers con otros umbrales en UAVDT** es el barrido de cámara de UCMC del día 2, corrido con los
  umbrales viejos 0.35 / 0.10 (D32.4; `runs/v1_ajuste/barrido_dia2/barrido.json`) contra el definitivo con 0.20 / 0.05
  (`barrido/`). En las 1 360 celdas de ajuste comunes, el HOTA de UCMC sube en promedio **+0.30** (mediana +0.17, de
  −4.3 a +4.0 por celda); DetA +0.58, AssA −0.08 [Derivado]. Es decir, para UCMC el cambio de umbrales en UAVDT fue
  menor.
- **No existe en UAVDT ninguna corrida de Homo-Sort, BoT-SORT o ByteTrack con otros umbrales** con el detector
  oficial (`prueba_mac` usó 0.35 / 0.10 pero con `yolo8n`, no reportable, D20). Así que **no se puede afirmar nada** sobre
  si la comparación de la v1–v3 depende de los umbrales; por la curva plana es probable que poco [Propuesta]. Medirlo
  exigiría corridas en ajuste de UAVDT (no se hicieron, por la consigna de este diagnóstico).

---

## 7. Cosas sospechosas o para anotar

1. **La regla D21 es frágil fuera de UAVDT.** En VisDrone su máximo cae en el borde de la caché y produce
   `conf_high` = `conf_low`, una configuración que cambia el algoritmo (sin 2.ª ronda), no solo un número. Para una
   versión futura: exigir `conf_high` > `conf_low` o calibrar por HOTA del tracker en ajuste con presupuesto igual
   para todos (A2 de `DECISIONS.md`) [Propuesta].
2. **Precisión de la calibración del repo contra la del documento anterior** (66.2 contra 67.7 a 0.05): `ajuste.det_eval`
   cuenta como FP las detecciones sobre distractores (tricycle), que el harness descarta. No cambia el punto elegido
   (el F1 es monótono igual), pero los números no son idénticos.
3. **D25 en val:** la misma corrida de `ajuste` da DetA 15.5 en `oblicua_baja` (< 20), que con la regla D25 de UAVDT
   se propondría excluir. D44 no aplicó D25 en VisDrone; es solo un dato, no decide nada aquí.
4. **El control es exacto:** `v4_val_umbrales_020` reproduce `v4_val` byte a byte (salidas de Homo-Sort y BoT-SORT
   idénticas, mismas métricas). Las diferencias de §4–§5 son por los umbrales, no ruido de ejecución.
5. **Detalle de Ultralytics:** la banda baja es `score > track_low_thresh` (estricto) y la de Homo-Sort es `≥ conf_low`.
   Con la caché cortada en 0.05 la diferencia afecta solo a cajas con confianza exactamente 0.05; despreciable, pero
   no es idéntico.
6. **Con 6 secuencias** los IC son anchos y dos secuencias (`uav0000137`, `uav0000339`) concentran la ventaja oficial
   (+4.4 y +2.4); en 0.05 todas quedan entre −0.3 y +0.7. Es un diagnóstico, no una conclusión.

[bt]: https://ar5iv.labs.arxiv.org/html/2110.06864
[btcode]: https://github.com/ifzhang/ByteTrack/blob/main/yolox/tracker/byte_tracker.py
[ul]: https://docs.ultralytics.com/modes/track/
