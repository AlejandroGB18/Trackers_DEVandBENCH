# Investigación: qué dice (y qué no) el HOTA de ~34 de la v4 en VisDrone

> **Fecha:** 2026-12-15 · **Preguntas:** (1) ¿Los resultados de la v4 son concluyentes? (2) ¿Por qué bajó HOTA respecto
> a UAVDT (~42–43)? (3) ¿Nuestros trackers son malos, o bajo qué circunstancias subiría ese valor? (4) ¿Es posible un
> HOTA de 100?
>
> **Contexto que no se repite aquí:** [`resultados-v4.md`](resultados-v4.md), [`resultados-v3.md`](resultados-v3.md),
> [`resultados-v2.md`](resultados-v2.md), [`../benchmark/DECISIONS.md`](../benchmark/DECISIONS.md) (D7, D8, D28, D32,
> D44–D44.17) y [ADR 0002](adr/0002-detector-visdrone-sin-reentrenar.md).
>
> **Convención:**
> **[V]** = verificado en la fuente primaria citada el 2026-12-15 ·
> **[Repo]** = número leído en un CSV o documento de este repo (se da la ruta) ·
> **[Derivado]** = cálculo propio hecho para este documento a partir de esos CSV (los scripts no se guardaron en el
> repo; se describen en cada caso) ·
> **[Propuesta]** = idea o estimación, no medida ·
> **[NV]** = no verificado en fuente primaria.
>
> **Qué NO se hizo:** no se corrió ningún tracker ni el benchmark, y no se escribió nada en `benchmark/runs` ni en
> `datos/`. Test-dev de VisDrone y el test de UAVDT siguen cerrados (D39.7, D44.11). Lo único que se leyó de `datos/`
> fue el GT convertido, los frames y la caché de detecciones de tres secuencias para mirarlos (tamaños de caja,
> resolución, dos frames dibujados). Eso no cambia ningún número ni ninguna decisión.
>
> Abreviaturas de rutas: `v4/` = `docs/resultados-v4/v4/eval/metricas.csv` (detector a 640, el oficial);
> `v4_1024/` = `docs/resultados-v4/v4_det1024/eval/metricas.csv`; `v3/` = `docs/resultados-v3/v3/eval/metricas.csv`
> (UAVDT, Homo-Sort v3); `v2/` = `docs/resultados-v2/v2/eval/metricas.csv`. Siempre protocolo `todos`, fila
> `COMBINADO` salvo que se diga otra cosa.

---

## En una página

| # | Pregunta | Respuesta corta |
|---|---|---|
| 1 | ¿Son concluyentes? | **Sí para lo que se preguntó, no para más.** La comparación declarada (Homo-Sort v3 contra BoT-SORT, D44.10) es sólida: ΔHOTA +1.76 [+1.10, +2.30], ΔAssA +3.30 [+2.18, +4.34] [Repo]. Aguanta pruebas más conservadoras que el bootstrap: test de signo 12/14 (p ≈ 0.013), Wilcoxon p ≈ 0.001, y quitando cualquier secuencia la ventaja queda entre +1.58 y +1.95 [Derivado]. **No** establece que Homo-Sort sea mejor que UCMC en HOTA (empate), ni que el valor absoluto ~34 sea "el HOTA de Homo-Sort en VisDrone": ese número depende sobre todo del detector, que no se eligió para VisDrone. Son 14 secuencias de ~12 videos distintos, una sola clase fusionada, un solo detector y una sola corrida |
| 2 | ¿Por qué bajó? | **Sobre todo por detección.** Para Homo-Sort v3: DetA 33.7 → 24.4, AssA 56.5 → 48.9, LocA 80.8 → 79.1 (UAVDT → VisDrone) [Repo]. Como HOTA ≈ √(DetA·AssA), unos **dos tercios de la caída vienen de DetA y un tercio de AssA**; la localización casi no cambia [Derivado]. Dentro de DetA el problema es el **recall** (DetRe 39.0 → 26.1), no la precisión (DetPr 62.7 → 68.4). El detector se pierde vehículos grandes y bien visibles (no es un problema de objetos chicos), así que lo más probable es un **cambio de dominio** del detector (vistas oblicuas bajas, escenas densas) más umbrales calibrados en UAVDT |
| 3 | ¿Son malos los trackers? | **No hay evidencia de eso.** Con el mismo detector, los cuatro caen juntos, y la secuencia explica casi todo: el HOTA por secuencia va de 8.6 a 62.2 y correlaciona 0.98 con DetA [Derivado]. Si la asociación fuera perfecta (AssA = 100) con estas mismas detecciones, el HOTA **no podría pasar de ~49** (√(24.45·100)) [Derivado]. Subiría sobre todo con un **detector entrenado o ajustado en el dominio** (VisDrone train/val): con el DetA que el mismo detector logra en UAVDT el HOTA estimado sería ~41, y con el de UAVDT a 1024 ~44 [Propuesta]. Trabajos publicados con detectores entrenados en VisDrone reportan HOTA ~44–48 para BoT-SORT, con protocolos distintos al nuestro [V, preprint] |
| 4 | ¿HOTA 100? | **En teoría sí, en la práctica no.** HOTA = 100 exige detección perfecta, asociación perfecta **y** cajas que coincidan con el GT con IoU ≥ 0.95 en todos los aciertos, porque se promedia sobre 19 umbrales de 0.05 a 0.95 [V]. Incluso dándole al tracker las **cajas del GT** como detecciones, la literatura reporta HOTA 98.1 en MOT17 y 72.8 en DanceTrack [V]. Además el GT trae errores propios (D33, D44.13). Con nuestra LocA de ~79, si todas las cajas tuvieran IoU ≈ 0.79 el techo sería ~79 aunque nada más fallara [Derivado, ilustrativo] |

---

## 1. ¿Los resultados de la v4 son concluyentes?

### 1.1 Qué se decidió antes y qué salió

La v4 tenía **una** hipótesis principal declarada antes de descargar el test: Homo-Sort v3 supera a BoT-SORT en HOTA y
en AssA, con IC 95 % pareado por secuencia, y confirma solo si los dos intervalos excluyen el 0 (D44.10) [Repo:
`DECISIONS.md`]. Las demás comparaciones (UCMC, ByteTrack, 1024, P1, P2) son secundarias. Esto importa: como solo hay
una pregunta principal, no hay que corregir por comparaciones múltiples, y el resultado no se eligió después de ver
los datos.

| Comparación (640) | ΔHOTA [IC 95 %] | ΔAssA [IC 95 %] | Gana (HOTA) | Fuente |
|---|---|---|---|---|
| **v3 contra BoT-SORT (principal)** | **+1.76 [+1.10, +2.30]** | **+3.30 [+2.18, +4.34]** | 12/14 | [Repo: `resultados-v4/v4/reporte/v4_pareadas.csv`] |
| v3 contra UCMC por grupo | +0.53 [−0.43, +1.29] | +3.75 [+2.04, +5.59] | 8/14 | [Repo: `resultados-v4.md` §2] |
| v3 contra ByteTrack | +7.26 [+4.94, +10.27] | +13.74 [+9.08, +19.80] | 14/14 | ídem |

### 1.2 ¿Qué tan fuerte es la evidencia? [Derivado]

El bootstrap del repo (`benchmark/estadistica.py`) remuestrea secuencias y recombina como TrackEval. Con solo 14
unidades, un bootstrap de percentiles tiende a dar intervalos algo estrechos, así que lo contrasté con pruebas que no
dependen de eso, sobre las diferencias por secuencia de `v4/`:

| Comparación | Métrica | Media por secuencia | Secuencias a favor | Test de signo (p) | Wilcoxon (p) | Quitando una secuencia (mín – máx) |
|---|---|---|---|---|---|---|
| v3 − BoT-SORT | HOTA | +1.72 | 12/14 | 0.013 | 0.001 | +1.58 – +1.95 |
| v3 − BoT-SORT | AssA | +3.35 | 14/14 | 0.0001 | 0.0001 | +3.08 – +3.60 |
| v3 − UCMC grupo | HOTA | +0.15 | 8/14 | 0.79 | 0.90 | −0.13 – +0.37 |
| v3 − UCMC grupo | AssA | +3.57 | 13/14 | 0.002 | 0.002 | +2.92 – +4.04 |

Además, 14 secuencias no son 14 videos independientes: `uav0000297_00000` y `_02761` son el mismo video, igual que las
dos `uav0000249`. Promediando por video quedan **12 unidades**, y la ventaja contra BoT-SORT sigue: 11/12 en HOTA
(signo p ≈ 0.006) y 12/12 en AssA (p ≈ 0.0005).

**Conclusión:** la hipótesis principal no depende de una secuencia ni del método estadístico. Es la afirmación más
sólida del benchmark (D44.17 la llama "la primera afirmación limpia").

### 1.3 Lo que la v4 **sí** establece

- En datos que no se usaron para nada (VisDrone test-dev, sin fuga del detector, D44.14), con el mismo detector y sin
  reajustar nada, **Homo-Sort v3 mantiene la identidad mejor que BoT-SORT** y eso se traduce en más HOTA.
- La ventaja de asociación también existe contra UCMC (AssA +3.75), aunque UCMC compensa detectando más (DetA −1.26 para
  Homo-Sort) y el HOTA empata [Repo: `resultados-v4.md`].
- La mejora v2 → v3 se transfiere (14/14).

### 1.4 Lo que **no** establece (limitaciones)

1. **El valor absoluto (34.4) no es una propiedad del tracker.** Es del par detector + tracker en este protocolo. Con
   otro detector el número cambia mucho (§2 y §3); la diferencia entre trackers puede cambiar menos, pero tampoco está
   garantizada: en UAVDT las ventajas eran más chicas (+0.87 contra BoT-SORT en la v3, sesgada).
2. **Un solo detector, fuera de dominio** (ADR 0002, D44.2). Las conclusiones valen para "trackers alimentados por un
   detector imperfecto". No dicen cómo se ordenarían con un detector bueno en VisDrone.
3. **Pocas secuencias y muy distintas.** El HOTA de Homo-Sort por secuencia va de 8.6 a 62.2 (desviación estándar 13.2)
   [Derivado de `v4/`]. Las diferencias *entre* trackers (~1–2 puntos) son pequeñas frente a las diferencias *entre*
   secuencias; el diseño pareado es lo que permite verlas.
4. **Una clase fusionada (`vehicle`, D7)**, sin peatones. Los números no son comparables con los publicados para
   VisDrone, que evalúan 5 clases (§3.3).
5. **P1 y P2 no separan a los trackers** (9 videos con los dos tramos de ego; IC traslapados) [Repo: `resultados-v4.md`
   §4–§5]. El indicio de la v3 sobre ego alto no se repitió.
6. **Una sola corrida.** El test queda cerrado (D44.11): no se puede volver a mirar test-dev para afinar nada.
7. **El GT oficial tiene errores.** Se corrigieron 19 (D44.13), pero puede haber más. En `uav0000297_02761` (f200)
   algunas cajas parecían desplazadas respecto a los autos. **Revisado el 2026-12-15: no es un error.** Son autos
   parcialmente tapados por el puente peatonal; VisDrone anota la extensión completa del objeto, incluida la parte
   oculta (ids 158 y 161 en f200 tienen `oclusión = 1` en la anotación original). En esa secuencia el 81 % de las cajas
   de vehículo (15 111 de 18 546) tienen oclusión parcial, por el puente y por el embotellamiento. Sí apareció un auto
   claramente visible sin caja en el GT (f200, a la derecha, bajo el puente): una omisión aislada. No se corrige nada
   (test cerrado).

---

## 2. ¿Por qué bajó HOTA respecto a UAVDT?

### 2.1 Cómo se calcula HOTA (lo necesario para leer la tabla)

- Para cada umbral de localización α, se emparejan predicciones con GT cuando la similitud (IoU) es ≥ α. Con esos
  emparejamientos se calcula una exactitud de detección **DetA_α = TP / (TP + FN + FP)** y una de asociación
  **AssA_α**, y **HOTA_α = √(DetA_α · AssA_α)** ([Luiten et al., §5–§6][hota] [V]; [TrackEval `hota.py`][te] [V]).
- El HOTA final es el promedio de HOTA_α sobre **19 umbrales, de 0.05 a 0.95** en pasos de 0.05 ([hota] §5 [V];
  en el código, `np.arange(0.05, 0.99, 0.05)` [V][te]). Nuestro `evaluar.py` usa los mismos 19 (`ALFAS`, línea 37)
  [Repo].
- **LocA** es la IoU media de los aciertos; DetA se descompone en **DetRe** (recall: qué fracción del GT se detectó) y
  **DetPr** (precisión: qué fracción de lo emitido era real), y AssA en AssRe y AssPr ([hota] §6 [V]).
- Al combinar secuencias, TrackEval suma los conteos (TP, FN, FP) y pondera AssA por el número de aciertos
  ([te] `combine_sequences` [V]); nuestro combinado hace lo mismo (D14) [Repo].

### 2.2 La descomposición: UAVDT contra VisDrone

Homo-Sort v3, el mismo código y el mismo detector a 640 en los dos datasets:

| Métrica | UAVDT test (`v3/`) | VisDrone test-dev (`v4/`) | Cambio |
|---|---|---|---|
| HOTA | 43.41 | 34.43 | −8.98 |
| **DetA** | **33.67** | **24.45** | **−9.22** |
| DetRe (recall) | 39.04 | 26.08 | −12.96 |
| DetPr (precisión) | 62.72 | 68.39 | +5.67 |
| AssA | 56.47 | 48.93 | −7.54 |
| AssRe / AssPr | 63.50 / 76.17 | 52.71 / 78.09 | −10.8 / +1.9 |
| LocA | 80.76 | 79.12 | −1.64 |
| HOTA(α=0.5) | 53.31 | 41.54 | −11.8 |
| IDF1 | 56.94 | 43.37 | −13.6 |

**Reparto de la caída [Derivado].** Con HOTA ≈ √(DetA·AssA), el logaritmo de la caída se reparte en partes iguales
entre los logaritmos de cada factor: ½·ln(33.67/24.45) = 0.160 y ½·ln(56.47/48.93) = 0.072, que suman 0.232 ≈
ln(43.41/34.43). Es decir, **~69 % de la caída viene de detección y ~31 % de asociación**. Dos contrafactuales lo
muestran en puntos de HOTA:

- VisDrone con el DetA de UAVDT y su propia AssA: √(33.67·48.93) ≈ **40.6**.
- VisDrone con la AssA de UAVDT y su propio DetA: √(24.45·56.47) ≈ **37.2**.

Y parte de la caída de AssA también es culpa de la detección: AssRe es la que baja (63.5 → 52.7), mientras AssPr se
mantiene. Eso es lo que pasa cuando el detector pierde un vehículo varios frames y el track se corta: el tracker no
confunde identidades (AssPr alta), sino que pierde continuidad (AssRe baja).

**La localización no es el problema:** LocA casi igual (80.8 contra 79.1).

**El problema de detección es de recall, no de precisión:** el detector emite pocas cajas falsas (DetPr 68) pero se
pierde tres de cada cuatro vehículos del GT (DetRe 26). Pasa igual en los cuatro trackers (DetRe 22.5–28.3, DetPr
63.9–68.8) [Repo: `v4/`].

### 2.3 ¿Qué secuencias arrastran el promedio? [Repo: `v4/`, homo_sort, `todos`]

| Secuencia | HOTA | DetA | DetRe | DetPr | AssA | LocA | % del GT | % de los FN |
|---|---|---|---|---|---|---|---|---|
| `uav0000297_02761_v` | **8.6** | 2.3 | **2.3** | 64.9 | 33.9 | 77.6 | 14.7 | **21.1** |
| `uav0000297_00000_v` | 14.7 | 7.8 | 8.0 | 61.2 | 28.2 | 76.2 | 3.9 | 5.2 |
| `uav0000161_00000_v` | 24.6 | 12.1 | 12.4 | 75.7 | 50.2 | 82.3 | 5.2 | 6.5 |
| `uav0000370_00001_v` | 26.0 | 18.2 | 18.8 | 75.3 | 37.3 | 83.1 | 2.0 | 2.2 |
| `uav0000249_00001_v` | 28.3 | 19.7 | 20.2 | 77.8 | 40.7 | 81.9 | 5.3 | 5.9 |
| `uav0000201_00000_v` | 29.2 | 28.3 | 29.6 | 74.0 | 30.2 | 79.9 | 9.6 | 8.8 |
| `uav0000355_00001_v` | 32.2 | 20.1 | 20.9 | 72.1 | 51.6 | 79.5 | 8.3 | 8.9 |
| `uav0000077_00720_v` | 32.5 | 23.5 | 24.1 | 80.3 | 45.0 | 83.7 | 12.3 | 12.9 |
| `uav0000120_04775_v` | 35.3 | 30.1 | 35.2 | 56.1 | 41.9 | 75.3 | 14.1 | 11.5 |
| `uav0000249_02688_v` | 37.8 | 32.1 | 35.1 | 68.0 | 44.5 | 79.1 | 4.5 | 3.8 |
| `uav0000188_00000_v` | 38.8 | 31.8 | 34.1 | 67.0 | 47.8 | 75.9 | 5.0 | 4.4 |
| `uav0000119_02301_v` | 40.3 | 30.0 | 32.7 | 65.0 | 54.7 | 76.5 | 3.1 | 2.9 |
| `uav0000306_00230_v` | 47.8 | 41.6 | 46.2 | 69.1 | 55.2 | 79.6 | 5.6 | 3.5 |
| `uav0000009_03358_v` | 62.2 | 54.8 | 60.9 | 72.8 | 71.3 | 80.6 | 6.6 | 2.3 |

- El HOTA por secuencia correlaciona **0.98 con DetA** y 0.85 con AssA [Derivado]. En UAVDT pasa lo mismo (0.995 con
  DetA en `v3/`, con HOTA por secuencia de 3.3 a 75.7) [Derivado]. En los dos datasets, **qué tan bien detecta el
  detector en cada video decide casi todo el HOTA**.
- `uav0000297_02761` sola tiene el 15 % del GT y el 21 % de los vehículos no encontrados. El detector deja ahí un
  recall de 2.3 %.
- **Sin las dos secuencias de `uav0000297`**, el HOTA combinado de Homo-Sort subiría unos **3 puntos** (de ~34.4 a
  ~37.4) [Derivado, aproximado: recombiné DetA y AssA desde los conteos medios por secuencia; ese atajo da 33.5 en vez
  de 34.43 con las 14, así que uso solo la diferencia]. Quitarlas no es legítimo para reportar (están en el test por
  reglas fijadas antes); sirve para ver que **la caída es general y no la explica un solo video**: aun sin ellas
  quedaríamos ~5–6 puntos debajo de UAVDT.

### 2.4 ¿Por qué falla el detector? No es (solo) tamaño ni resolución

Medí en el GT convertido el lado mediano de las cajas de vehículo (√(w·h)) y la resolución de cada secuencia
[Derivado, solo GT y frames]:

- La correlación entre el lado mediano de la caja (reescalado a la entrada de 640 del detector) y DetRe es **−0.06**, y
  entre la densidad (cajas por frame) y DetRe −0.17. **No hay relación clara.**
- `uav0000297_02761` (1904×1071) tiene vehículos de lado mediano 57 px, solo 3.8 % de cajas menores a 32 px, buena luz.
  Mirando el frame 200 con la caché de detecciones: los autos de primer plano, grandes y nítidos, salen con confianzas
  de 0.05–0.37, y la fila densa de autos del fondo no sale. Solo 9 detecciones (con duplicados) frente a ~50
  vehículos del GT.
- `uav0000077_00720` tiene los vehículos más grandes (lado mediano 83 px; camiones de ganado vistos desde arriba) y
  aun así DetRe 24.
- El detector a 1024 **no mejora** VisDrone (ΔHOTA entre −0.5 y −2.5 para todos; ningún IC excluye 0), al revés que en
  UAVDT (+4.4 a +5.2) [Repo: `resultados-v4.md` §3, `resultados-v2.md`]. Si el problema fuera de resolución, ampliar
  habría ayudado.

Lo que eso sugiere **[Propuesta, no comprobado]:** el detector no reconoce bien la **apariencia** de muchos vehículos de
VisDrone (vistas oblicuas bajas y frontales, escenas urbanas densas de China, camiones con carga). Es un problema de
**dominio de entrenamiento**, no de tamaño. Dos datos del repo apoyan esa lectura:

1. El ADR 0002 describe el entrenamiento como "subconjunto curado de VisDrone" de ~1 700 imágenes, pero D44.14 encontró
   **17 990 imágenes**, y la firma de las detecciones (`datos/detecciones_visdrone/yolo8x/firma.json`, campo
   `train_args.data`) apunta a una carpeta llamada `Vigia_rgb_original_COCOAndYoloFixed`. **La composición real del
   conjunto de entrenamiento no está documentada en el repo [NV]**. Si es mayormente material propio (VIGIA) o de otra
   fuente, el cambio de dominio hacia VisDrone sería mayor de lo que dice el ADR.
2. Los umbrales `conf_high` 0.20 / `conf_low` 0.05 se calibraron en UAVDT (D32.1). En VisDrone la precisión (68) es
   mucho mayor que el recall (26): con un detector que da confianzas bajas a vehículos reales, ese corte deja fuera
   aciertos. Recalibrar en **val** de VisDrone (permitido como ajuste, D44.1 lo usó solo para comprobar) sería lo
   honesto en una versión futura; en test-dev ya no se puede (D44.11).

### 2.5 Qué dice la literatura sobre la dificultad de cada dataset

- **VisDrone-MOT:** 96 clips (56 train, 7 val, 17 test-dev, 16 test-challenge), unos 6 635 frames en test-dev,
  resolución de hasta 3840×2160, 14 ciudades de China; los autores señalan detecciones poco fiables, oclusiones largas,
  movimiento rápido, cambios fuertes de vista y escala, y escenas desde vacías hasta muy densas ([Zhu et al.,
  "Detection and Tracking Meet Drones Challenge", §3, §5.1, §7.2][visdrone] [V]). La mezcla de resoluciones aparece
  también en nuestras 14 secuencias: de 680×382 a 2720×1530 [Derivado].
- **UAVDT:** ~80 000 frames a 1024×540, un solo dron (DJI Inspire 2), solo vehículos (car, truck, bus), con regiones
  ignoradas para los vehículos demasiado pequeños ([Du et al., UAVDT, §2][uavdt] [V]; detalle en
  [`investigacion-uavdt.md`](investigacion-uavdt.md)). Es más homogéneo que VisDrone.
- **En los trabajos publicados VisDrone también sale más bajo que UAVDT** con el mismo método. Por ejemplo, FOLT (ACM
  MM 2023) reporta MOTA 42.1 / IDF1 56.9 en VisDrone test-dev y 48.5 / 68.3 en UAVDT, y en su misma tabla ByteTrack
  35.7 / 37.0 contra 41.6 / 59.1 ([FOLT, Tabla 3][folt] [V]). La caída de UAVDT a VisDrone no es exclusiva nuestra.

---

## 3. ¿Nuestros trackers son malos? ¿Cuándo subiría el HOTA?

### 3.1 Lo que separa al tracker del detector

- Con el mismo detector, los cuatro trackers caen juntos de UAVDT a VisDrone (Homo-Sort −9.0, BoT-SORT −9.9, UCMC
  −8.4, ByteTrack −14.7 de HOTA) [Derivado de `v3/` y `v4/`]. Lo que cambia entre ellos es la asociación, y ahí
  Homo-Sort es el mejor en los dos datasets.
- **Cota de asociación perfecta [Derivado].** Si AssA fuera 100 en cada umbral, HOTA_α = √DetA_α, y su promedio no
  puede superar √(DetA medio · 100) (desigualdad de Jensen). Con el DetA de Homo-Sort en VisDrone:
  **√(24.45 · 100) ≈ 49.4**. Con el de UCMC (25.70): ≈ 50.7. En UAVDT (33.67): ≈ 58.0.
  Es decir: **con este detector, ningún tracker posible, por bueno que sea asociando, pasaría de ~49–51 en VisDrone.**
  Homo-Sort ya está en 34.4 de esos ~49 posibles. Todo lo que falta por encima de ~50 es detección.
- ByteTrack sí queda claramente abajo (27.2; AssA 35.2): con un detector de bajo recall, su ronda de asociación por IoU
  sin compensación de cámara pierde mucho más la identidad. Eso es una debilidad real de ByteTrack en este escenario,
  no del benchmark.

### 3.2 Circunstancias en las que el HOTA subiría (estimaciones)

Todas son **[Propuesta]**: estimaciones con HOTA ≈ √(DetA·AssA), suponiendo que la AssA no empeora al cambiar el
detector (con más detecciones la AssA suele subir, así que tienden a ser conservadoras). Ninguna se puede medir en
test-dev, que está cerrado.

| Escenario | DetA supuesto | AssA supuesta | HOTA estimado | De dónde sale el supuesto |
|---|---|---|---|---|
| Actual (v4, 640) | 24.45 | 48.93 | 34.4 (medido) | [Repo: `v4/`] |
| Sin las dos `uav0000297` (solo diagnóstico) | ~27.3 | ~48.8 | ~37.4 | [Derivado, §2.3] |
| Detector que rinde en VisDrone como el nuestro rinde en UAVDT | 33.67 | 48.93 | ~40.6 | DetA de `v3/` |
| Ídem, y la AssA de UAVDT | 33.67 | 56.47 | ~43.6 | `v3/` |
| Detector como el nuestro a 1024 en UAVDT | 40.35 | 48.93 | ~44.4 | DetA de `v3_det1024` |
| Ídem, con la AssA de UAVDT a 1024 | 40.35 | 59.48 | ~49.0 | `v3_det1024` |
| Asociación perfecta con el detector actual | 24.45 | 100 | ≤ 49.4 | cota, §3.1 |
| Detecciones = cajas del GT (oráculo) | ~100 | alta | 70–98 en otros datasets | §4.2 |

Palancas concretas, de mayor a menor impacto esperado:

1. **Detector entrenado o afinado en VisDrone** (train de VisDrone-MOT o VisDrone-DET, con val para elegir) y
   documentar su dataset. Es la palanca grande. Los trabajos que entrenan el detector en VisDrone reportan cifras
   claramente más altas que las nuestras, aunque con otro protocolo: RAMOTS (preprint) da **HOTA 48.1** con YOLOv8l +
   BoT-SORT y 43.9 con YOLOv8x + BoT-SORT, con detectores entrenados en VisDrone2019-DET train ([RAMOTS, Tabla II][ramots]
   [V, preprint sin revisión por pares]). No dicen qué clases evalúan ni con qué herramienta, ni dicen explícitamente
   "test-dev", así que **no es comparable directamente** con nuestros 34.4.
2. **Recalibrar `conf_high`/`conf_low` en val de VisDrone** con la regla de D21 (mejor F1, precisión ≥ 0.5). Ataca el
   desequilibrio recall/precisión (26 contra 68). Efecto **no estimado**.
3. **Resolución y recorte por teselas (tiling/SAHI)** solo si el problema fuera de tamaño. Los datos de §2.4 dicen que
   no lo es en estas secuencias, y 1024 no ayudó. Prioridad baja.
4. **Mejorar la asociación** (Homo-Sort): hay margen (34.4 contra la cota de ~49), pero cada punto de AssA vale poco
   cuando DetA es 24: subir AssA de 48.9 a 55 daría ~36.7 [Derivado]. Es donde ya está la contribución de la tesis y
   donde la v4 ya mostró ventaja.

### 3.3 ¿Y comparados con lo publicado?

No se pueden poner en la misma tabla, por cuatro diferencias de protocolo:

| | Nosotros (v4) | Trabajos publicados en VisDrone |
|---|---|---|
| Clases | 1 (`vehicle` = car, van, truck, bus fusionadas, D7) | 5 (pedestrian, car, van, bus, truck) evaluadas por clase ([visdrone] §7 [V]; [folt] [V]) |
| Detector | Uno fijo, no entrenado en VisDrone-MOT train (ADR 0002) | Propio, entrenado en VisDrone train (p. ej. [folt], [ramots]) |
| Métrica | HOTA de TrackEval con regiones ignoradas y distractores propios (D1, D8) | Casi siempre MOTA/IDF1 del toolkit oficial; HOTA rara vez |
| Secuencias | 14 de 17 de test-dev (D44.12) | Las 17 |

Como referencia, sin pretender compararlas: en VisDrone test-dev con 5 clases, ByteTrack 35.7 MOTA / 37.0 IDF1,
UAVMOT 36.1 / 51.0, OC-SORT 39.6 / 50.4 y FOLT 42.1 / 56.9 ([FOLT, Tabla 3][folt] [V]). Nuestro Homo-Sort v3: MOTA
25.7, IDF1 43.4 [Repo: `v4/`]. Las cifras de UAVMOT se tomaron de la tabla de FOLT; **el paper de UAVMOT (CVPR 2022)
no se pudo abrir (HTTP 403) y su protocolo queda [NV]**. Ninguno de los trabajos de VisDrone consultados (FOLT,
AMOT, JitTrack) reporta HOTA ([folt], [amot], [jittrack] [V]); el único con HOTA fue RAMOTS (preprint).

**Respuesta:** nuestros trackers no son malos; están limitados por un detector que en VisDrone encuentra uno de cada
cuatro vehículos. El valor absoluto bajo es una **consecuencia del diseño** (detector fijo fuera de dominio, elegido a
propósito para no tener fuga y comparar trackers en igualdad, ADR 0002), no un defecto de los trackers.

---

## 4. ¿Es posible un HOTA de 100?

### 4.1 Qué exige

Por la definición (§2.1), HOTA = 100 requiere, **en los 19 umbrales α de 0.05 a 0.95** ([hota] §5 [V]):

1. **Detección perfecta:** cero FN y cero FP (DetA_α = 1).
2. **Asociación perfecta:** cada vehículo del GT con un único ID de principio a fin, y cada ID en un único vehículo
   (AssA_α = 1).
3. **Localización casi perfecta:** para que un acierto cuente en α = 0.95, la caja tiene que tener **IoU ≥ 0.95** con la
   del GT. En un auto de 40×40 px eso es un error de ~1 px por borde. Con IoU 0.90 la caja ya no cuenta en el último
   umbral y el máximo baja a 18/19 ≈ 94.7. Los autores lo dicen así: el promedio sobre umbrales "ensures that the final
   HOTA score takes the actual localisation accuracy into account" ([hota] §6 [V]).

### 4.2 Techos realistas

- **Localización [Derivado, ilustrativo].** Nuestra LocA es ~79: la IoU media de los aciertos es 0.79. Si todas las
  cajas tuvieran IoU exactamente 0.79 y todo lo demás fuera perfecto, solo contarían los umbrales hasta 0.75 (15 de
  19) y el HOTA sería ~79. En la realidad las IoU se reparten alrededor de esa media, así que el número exacto difiere,
  pero el orden de magnitud muestra que **la localización sola ya pone un techo por debajo de 100**. Por eso nuestro
  HOTA(0.5) = 41.5 está 7 puntos por encima del HOTA = 34.4 [Repo: `v4/`].
- **Oráculo de detección (cajas del GT como entrada).** En DanceTrack (Sun et al., CVPR 2022) le dan a un tracker las
  cajas del GT como detecciones: con asociación solo por IoU obtienen **HOTA 98.1 en MOT17** (DetA 98.9, AssA 97.3) y
  **72.8 en DanceTrack** (DetA 98.9, AssA 53.6) ([DanceTrack, Tabla 2][dance] [V]). Ni con detección perfecta se llega
  a 100, y si los objetos se parecen y se cruzan, la asociación sola deja el techo en ~73.
- **El GT no es perfecto.** Encontramos y corregimos errores en el GT oficial de los dos datasets (D33 en UAVDT; 19
  correcciones en VisDrone, D44.13), y puede haber más (§1.4.7). Un tracker "perfecto" respecto a la realidad perdería
  puntos contra un GT con errores.

**Respuesta:** HOTA = 100 es el ideal matemático, no una meta. Valores de 90+ solo aparecen con cajas del GT en
datasets fáciles. En vídeo de dron con un detector real, la literatura consultada reporta HOTA en la franja de los 40
(§3.2), y nuestro 34 está por debajo sobre todo por el detector.

---

## 5. Afirmaciones que quedan como inferencia

- Que la causa de la baja detección sea el **dominio de entrenamiento** del detector (§2.4) es una inferencia: se
  descartó tamaño y resolución con datos, pero la composición del dataset de 17 990 imágenes no se conoce.
- `uav0000297_02761`: el recall de 2.3 % es del detector, no del GT. En f60 y f200 deja sin detectar autos grandes y
  claros bajo el puente (en f60 encuentra 1 de unos 8; entre 1 y 4 cajas con conf ≥ 0.2 por frame contra ~50 del GT),
  y donde sí detecta, su caja cae sobre la del GT (desfase mediano cercano a 0). Además, con 81 % de cajas con
  oclusión parcial y GT de extensión completa, una detección de solo la parte visible queda con IoU < 0.5 aunque el
  auto esté encontrado; esto también baja el recall medido **[Derivado]**.
- Las estimaciones de §3.2 suponen que AssA no depende del detector, lo cual no es cierto en general (más detecciones
  suelen subir AssRe). Son órdenes de magnitud, no predicciones.
- El ajuste del bootstrap con 14 unidades (§1.2) se contrastó con pruebas no paramétricas, pero sigue tratando las 14
  secuencias como muestra representativa de "vídeo urbano de dron", lo que no se puede comprobar.

---

## 6. Fuentes

Propias (este repo): [`resultados-v4.md`](resultados-v4.md), [`resultados-v3.md`](resultados-v3.md),
[`resultados-v2.md`](resultados-v2.md), [`resultados-v1_1.md`](resultados-v1_1.md),
[`../benchmark/DECISIONS.md`](../benchmark/DECISIONS.md) (D7, D8, D14, D21, D28, D32, D33, D39.7, D44–D44.17),
[ADR 0002](adr/0002-detector-visdrone-sin-reentrenar.md), `benchmark/evaluar.py`, `benchmark/estadistica.py`, y los
`metricas.csv` de `docs/resultados-v2/v2`, `docs/resultados-v3/v3`, `docs/resultados-v3/v3_det1024`,
`docs/resultados-v4/v4` y `docs/resultados-v4/v4_det1024`.

Externas:

- [hota]: Luiten et al., "HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking", IJCV 2020 —
  https://arxiv.org/abs/2009.07736 (texto leído en https://ar5iv.labs.arxiv.org/html/2009.07736)
- [te]: TrackEval, `trackeval/metrics/hota.py` —
  https://github.com/JonathonLuiten/TrackEval/blob/master/trackeval/metrics/hota.py
- [visdrone]: Zhu et al., "Detection and Tracking Meet Drones Challenge", TPAMI 2021 — https://arxiv.org/abs/2001.06303
- [uavdt]: Du et al., "The Unmanned Aerial Vehicle Benchmark: Object Detection and Tracking", ECCV 2018 —
  https://arxiv.org/abs/1804.00518
- [folt]: "FOLT: Fast Multiple Object Tracking from UAV-captured Videos Based on Optical Flow", ACM MM 2023
  — https://arxiv.org/abs/2308.07207
- [ramots]: "RAMOTS: A Real-Time System for Aerial Multi-Object Tracking based on Deep Learning and Big Data
  Technology", preprint 2025 — https://arxiv.org/abs/2502.03760
- [amot]: Ma et al., "Tracking the Unstable: Appearance-Guided Motion Modeling for Robust Multi-Object Tracking in
  UAV-Captured Videos", preprint 2025 — https://arxiv.org/abs/2508.01730
- [jittrack]: Shan y Zhang, "JitTrack: Onboard Multi-Object Tracking Against Viewpoint Jitter for Agile UAVs",
  preprint 2026 — https://arxiv.org/abs/2608.10485
- [dance]: Sun et al., "DanceTrack: Multi-Object Tracking in Uniform Appearance and Diverse Motion", CVPR 2022 —
  https://arxiv.org/abs/2111.14690
- UAVMOT (Liu et al., "Multi-Object Tracking Meets Moving UAV", CVPR 2022): el paper no se pudo abrir (HTTP 403); sus
  cifras se citan solo a través de la tabla de [folt]. Repo: https://github.com/LiuShuaiyr/UAVMOT

[hota]: https://arxiv.org/abs/2009.07736
[te]: https://github.com/JonathonLuiten/TrackEval/blob/master/trackeval/metrics/hota.py
[visdrone]: https://arxiv.org/abs/2001.06303
[uavdt]: https://arxiv.org/abs/1804.00518
[folt]: https://arxiv.org/abs/2308.07207
[ramots]: https://arxiv.org/abs/2502.03760
[amot]: https://arxiv.org/abs/2508.01730
[jittrack]: https://arxiv.org/abs/2608.10485
[dance]: https://arxiv.org/abs/2111.14690
