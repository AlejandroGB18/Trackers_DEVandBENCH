# Investigación: cómo leer la v4, cuánto pesa el detector y qué revisar antes de creerle

> **Fecha:** 2026-12-15 · **Preguntas:** (1) ¿Qué nos dicen los resultados de la v4? (2) ¿Se puede mejorar? (3) ¿Cuánto
> influyó el detector y cómo se mejoraría? (4) ¿Qué significa cada métrica? (5) ¿Qué números son sospechosos y qué hay
> que revisar por si hay errores en la tubería, en las reglas o en los datos?
>
> **Se apoya en** [`investigacion-hota-v4.md`](investigacion-hota-v4.md) (por qué bajó HOTA: ~69 % por detección,
> recall 39 → 26, HOTA sigue a DetA con r = 0.98, cota ≈ 49 con asociación perfecta, HOTA = 100, `uav0000297_02761`,
> literatura). **No se repite aquí.** Este documento agrega mediciones nuevas del detector y una auditoría de la
> tubería. Donde corrige al anterior, lo dice.
>
> **Convención** (la misma del documento anterior):
> **[V]** = verificado hoy en la fuente primaria enlazada ·
> **[Repo]** = número leído en un CSV o documento del repo (se da la ruta) ·
> **[Derivado]** = cálculo propio para este documento (scripts en el scratchpad de la sesión, no en el repo; se
> describe qué hacen) ·
> **[Propuesta]** = idea o estimación, no medida ·
> **[NV]** = no verificado.
>
> **Qué se corrió y qué no.** No se corrió ningún tracker ni el benchmark, y no se escribió nada en `benchmark/runs` ni
> en `datos/`. Test-dev de VisDrone y el test de UAVDT siguen cerrados (D39.7, D44.11).
> - **Lectura descriptiva** (sin decidir nada) de: GT convertido y anotaciones originales de val y test-dev, las
>   detecciones ya existentes (`datos/detecciones_visdrone/yolo8x` y `yolo8x_1024`, conf ≥ 0.05), las de UAVDT de
>   ajuste (`datos/detecciones/yolo8x_640`) y las salidas ya existentes de los trackers (`benchmark/runs/v4`, `v4_val`).
>   El emparejamiento detector–GT es el del harness: regiones ignoradas por área (≥ 50 %), húngaro con IoU ≥ 0.5 contra
>   vehículos y distractores, y las detecciones que caen en un distractor se descartan.
> - **Detector corrido en la Mac, solo en val** (6 secuencias de `v4.yaml`, split ajuste), CPU, `yolo8x_best.pt`, salida
>   en el scratchpad:
>   (a) 300 frames (50 por secuencia, equiespaciados) a imgsz 640 con `conf=0.001`, `iou=0.7`, `max_det=1000`;
>   (b) 90 frames (15 por secuencia) por **teselas** de 640 px sin reescalar, solape 20 %, más el frame completo a 640,
>   unidas con NMS agnóstica de clase a IoU 0.5 (estilo SAHI, implementación propia, no la librería);
>   (c) los mismos 90 frames a imgsz 1280.
>   Nada de esto elige una perilla de la v4: solo dice qué opciones valen la pena para una versión futura.

---

## En una página

| # | Pregunta | Respuesta corta |
|---|---|---|
| 1 | ¿Qué dicen los resultados? | **Una afirmación limpia y varias lecturas condicionadas.** Homo-Sort v3 mantiene la identidad mejor que BoT-SORT en datos no vistos (HOTA +1.76 [+1.10, +2.30], AssA +3.30 [+2.18, +4.34]) [Repo]. Todo lo demás (empate con UCMC, 1024, P1, P2) es secundario y, como se ve en §5, varias de esas lecturas tienen problemas de medición. El valor absoluto (~34) describe al par "este detector + este tracker", no al tracker |
| 2 | ¿Se puede mejorar? | **Sí, sobre todo por el detector.** En los trackers el margen está en la **continuidad** (AssRe 52.7 contra AssPr 78.1: se cortan tracks, casi no se confunden), no en evitar cambios de identidad. En la tubería hay arreglos baratos: NMS agnóstica de clase, recalibrar umbrales en val, corregir un artefacto de P1 y medir el fps real. Cualquier número nuevo necesita un **test limpio nuevo** (test-dev está gastado) |
| 3 | ¿Influyó el detector? | **Mucho, y ahora sabemos mejor por qué.** Corrijo al documento anterior: **el tamaño sí importa dentro de VisDrone.** En val, un vehículo que mide < 16 px en la entrada de 640 casi nunca se detecta (recall 0–9 %), y es el 41 % del GT de val y el 32 % del de test-dev [Derivado]. **Pero a igual tamaño el detector rinde mucho peor que en UAVDT** (16–32 px: 45–48 % contra 92 %), así que también hay cambio de dominio. La **oclusión** pesa tanto como el tamaño: recall 57 % sin oclusión, 18–28 % con oclusión parcial, 8–14 % con fuerte, y la mitad del GT está ocluido. El detector, además, da **confianzas más bajas** en VisDrone (mediana de los aciertos 0.62 contra 0.80 en UAVDT), así que `conf_high` 0.20 deja fuera el 22 % de sus aciertos [Derivado] |
| 3b | ¿Cómo mejorarlo? | De más barato a más caro (§3.4): NMS agnóstica (−23 % de cajas falsas sin perder recall, en val) → umbrales recalibrados en val (recall del detector +7 puntos) → **reentrenar o afinar en VisDrone train**, idealmente a mayor resolución (la palanca grande). **Teselas e imgsz 1280 se probaron en val y no ayudan sin reentrenar** (teselas: recall +3, precisión 87 → 44 %; 1280: peor que 640). Las dos primeras se ensayan en val; reentrenar exige un test nuevo |
| 4 | Métricas | Tabla completa en §4 con los valores de Homo-Sort v3 y cómo se leen. Lo clave: **HOTA = √(DetA·AssA)** promediado en 19 umbrales; **DetA** baja (24) por **recall** (26), no por precisión (68); **AssA** (49) baja por **AssRe** (cortes), no por AssPr (cambios); **IDF1** 43 tiene IDP 79 contra IDR 30 (misma historia); **MOTA** 25.7 está dominado por los FN |
| 5 | Dudas | 22 puntos en §5. **Ninguno invalida la hipótesis principal**, pero cuatro cambian lecturas secundarias o textos ya escritos: (1) las detecciones duplicadas entre clases inflan los FP de UCMC (4.8 % de sus cajas son duplicados, contra 0.5 % de Homo-Sort); (2) P1 tiene un artefacto (AssA = 0 cuando un tramo no tiene aciertos), sus tramos están desbalanceados y un solo video pesa ~40 %; (3) la caída de precisión del decisor (P2) se concentra en ego alto y en frames con H no fiable, y P2 solo mide sobre el ~30 % de vehículos que se detectan; (4) el fps de VisDrone es supuesto (30), y de él dependen `max_miss_sec`, la ventana de `moving`, los tramos de ego y las latencias |

---

## 1. ¿Qué nos indican los resultados de la v4?

### 1.1 Lo que se puede escribir en la tesis sin matices

- **Hipótesis principal (D44.10): confirma.** Homo-Sort v3 contra BoT-SORT, ΔHOTA +1.76 [+1.10, +2.30] (12/14) y
  ΔAssA +3.30 [+2.18, +4.34] (14/14) [Repo: `resultados-v4/v4/reporte/v4_pareadas.csv`]. El documento anterior ya
  mostró que aguanta test de signo, Wilcoxon, quitar una secuencia y agrupar por video.
- **La ventaja es de asociación y no viene de "detectar más".** En el mismo par, ΔDetA es +0.80 [+0.30, +1.26], mucho
  menor que ΔAssA [Repo]. Los dos reciben exactamente las mismas cajas, así que el poco DetA extra de Homo-Sort debe
  venir de conservar tracks confirmados (y por tanto emitir cajas) donde BoT-SORT los pierde [Propuesta: interpretación
  no medida].
- **Se repite con el detector a 1024** (+2.56 [+1.62, +3.72], 14/14) [Repo], es decir, no depende de una sola
  configuración del detector.

### 1.2 Lo que se puede escribir con matices

| Resultado | Lectura | Matiz (detalle en §5) |
|---|---|---|
| Contra UCMC por grupo: HOTA +0.53 [−0.43, +1.29], AssA +3.75, DetA −1.26 | Empate en HOTA; Homo-Sort asocia mejor y UCMC "detecta" más | Parte de los FP y quizá de los TP de UCMC vienen de **detecciones duplicadas entre clases** que UCMC convierte en tracks paralelos (§5, duda 2). Si se limpian, la DetA de UCMC sube un poco más, no menos [Derivado]; el empate en HOTA no cambiaría de signo de forma obvia |
| Detector a 1024 no ayuda (todos −0.5 a −2.5, sin significancia) | A 1024 el detector gana vehículos chicos y pierde los medianos y grandes | La explicación escrita en `resultados-v4.md` §3 ("los frames de VisDrone son más grandes… ocupan más píxeles") **no se sostiene**: 10 de las 14 secuencias de test-dev miden 960–1360 px de ancho. Lo medido (§3.2) es el mismo patrón que `detector-v2.md` vio en UAVDT: el modelo, entrenado a 640, pierde los objetos que a 1024 quedan más grandes que en su entrenamiento |
| P1: todos pierden 4.6–6.5 de AssA con ego alto; sin diferencias entre trackers | Indicio débil | Artefacto de cálculo, tramos desbalanceados y peso concentrado en 3 videos (§5, dudas 5–6) |
| P2: F1 75–81, precisión ~90 (99 en UAVDT) | El decisor de movimiento rinde peor en VisDrone | La caída viene de que la tasa de falsas alarmas sube de 2.5 % a 9.6 % y se concentra en ego alto y H no fiable; además solo se mide sobre los vehículos detectados (§5, dudas 7–8) |

### 1.3 Una frase para la tesis

> En VisDrone2019-MOT test-dev, con un detector fijo no adaptado al dominio que encuentra uno de cada tres o cuatro
> vehículos, Homo-Sort v3 mantiene la identidad mejor que BoT-SORT (AssA +3.3) y eso se traduce en HOTA (+1.8). El nivel
> absoluto del HOTA (~34) está limitado por el detector, no por la asociación.

---

## 2. ¿Hay forma de mejorar? (trackers y tubería)

Todo lo de esta sección es **[Propuesta]**. Ninguna mejora se puede medir en test-dev (cerrado). El orden es por
relación efecto/costo esperada.

### 2.1 Dónde pierden los trackers

Con Homo-Sort v3, protocolo `todos` [Repo: `v4/eval/metricas.csv`]:

| Síntoma | Valor | Lectura |
|---|---|---|
| AssRe contra AssPr | 52.7 contra 78.1 | Un vehículo del GT queda repartido en varios IDs (cortes), pero un ID casi nunca salta de vehículo |
| IDR contra IDP | 30.0 contra 78.6 | Lo mismo, medido con IDF1 |
| IDs contra GT_IDs | 696 contra 920 | Hay **menos** IDs que vehículos: no es sobre-fragmentación, es que medio GT nunca se detecta (ML = 456 de 920) |
| Frag contra IDSW | 1789 contra 193 | Los tracks se interrumpen ~9 veces más de lo que cambian de identidad |
| vida media del track | 2.9 s en `uav0000009` (sin_gt.csv) | Tracks cortos para secuencias de 7–33 s |

Con un detector de recall ~30 %, un auto "parpadea": se detecta unos frames y otros no. El tracker lo pierde si el
hueco supera `max_miss_sec` = 1 s, y la política D6 (solo emitir con detección en el frame) no rellena los huecos.

### 2.2 Mejoras posibles en los trackers [Propuesta]

1. **Rellenar huecos al final (interpolación offline entre dos detecciones del mismo track).** Es una práctica común en
   MOT; sube DetRe y AssRe sin tocar la asociación. Choca con D6 (política de salida), así que sería una versión
   nueva y se aplicaría igual a los cuatro trackers.
2. **Segunda ronda con detecciones más débiles** (bajar `conf_low` por debajo de 0.05). En val, entre 0.05 y 0.01 el
   recall del detector sube 7 puntos (0.44 → 0.51 en los 300 frames) con precisión 0.53 (§3.3). Hoy no se puede porque
   la caché se cortó en 0.05 (D2).
3. **Ajustar `max_miss_sec` / `min_hits` en val** (no en test). D16/D22 lo prohíben para la v4; habría que abrirlo con
   presupuesto igual para los cuatro (A2 de `DECISIONS.md`).
4. Mejorar la H (Homo-Sort) solo cuando el ego es alto: P1 no muestra que Homo-Sort pierda más ahí, así que no es
   prioridad.

### 2.3 Mejoras en la tubería (baratas, no cambian la v4)

| Arreglo | Qué corrige | Costo |
|---|---|---|
| NMS agnóstica de clase antes del tracker (o `agnostic_nms=True` al detectar) | Duplicados car/truck/van sobre el mismo vehículo (§3.3, §5 duda 2) | Minutos: se puede aplicar sobre la caché existente |
| `metricas_bin` devuelve NaN (no 0) cuando un tramo no tiene aciertos | Artefacto de P1 (§5 duda 5) | Una línea en `evaluar.py` |
| Mínimo de detecciones del GT por secuencia y tramo en P1 | Tramos de 3–27 frames que entran al ΔAssA | Una regla nueva, fijada antes de la siguiente corrida |
| Medir o documentar el fps de VisDrone | `max_miss_sec`, ventana de `moving`, tramos, latencias (§5 duda 9) | Buscar la fuente; si no existe, declararlo limitación |
| Cortes de ego recalculados en val de VisDrone | En test-dev el 49 % de los frames cae en "alto" (diseñado para 33 %) | Una corrida de `ego` en val |

---

## 3. ¿El detector ha influido mucho? ¿Cómo mejorarlo?

### 3.1 Cuánto: lo ya establecido

El documento anterior ya cuantificó que ~69 % de la caída de HOTA de UAVDT a VisDrone viene de DetA y que, con estas
detecciones, ni una asociación perfecta pasaría de HOTA ≈ 49. Aquí se mira **dentro** del detector.

Primero, un dato que no estaba: **la composición por tipo de toma no explica la caída.** Test-dev no tiene ninguna
secuencia cenital (8 oblicuas altas, 6 bajas), pero en el test de UAVDT las cenitales eran las **peores** para
Homo-Sort (HOTA medio ponderado 33.9 contra 39–43 de las oblicuas) [Derivado de `resultados-v3/v3/eval/metricas.csv`
y `v3.yaml`]. Comparando solo oblicuas: UAVDT ~40, VisDrone ~31 (promedios ponderados por GT, no combinados) [Derivado].

### 3.2 Por qué falla: tamaño, oclusión y dominio [Derivado]

Recall del detector (no del tracker) a IoU ≥ 0.5, por vehículo del GT. "Lado@640" = √(w·h) del GT reescalado a la
entrada de 640 del detector (lado × 640 / ancho del frame). Val = 40 286 cajas; test-dev = 126 090 (descriptivo).

| | val, conf ≥ 0.05 | val, ≥ 0.20 | test-dev, ≥ 0.05 | test-dev, ≥ 0.20 | test-dev a 1024, ≥ 0.20 | UAVDT ajuste, ≥ 0.20 |
|---|---|---|---|---|---|---|
| **Recall total** | 33.9 | 26.9 | 41.4 | 32.8 | 31.1 | — |
| Lado@640 < 8 px | 0.0 | 0.0 | 2.2 | 1.8 | 6.7 | 3.0 |
| 8–16 px | 8.6 | 3.2 | 19.6 | 13.5 | 22.3 | 46.3 |
| 16–32 px | 45.1 | 36.6 | 47.6 | 38.9 | 37.3 | **89.6** |
| 32–64 px | 73.5 | 63.2 | 59.6 | 47.5 | 32.9 | **90.0** |
| ≥ 64 px | 60.5 | 50.5 | 59.1 | 48.0 | 30.1 | 45.2 |
| Sin oclusión | 58.2 | 49.0 | 57.4 | 46.3 | 44.4 | — |
| Oclusión parcial (1–50 %) | 17.5 | 11.5 | 27.5 | 21.0 | 19.2 | — |
| Oclusión fuerte (> 50 %) | 7.9 | 6.9 | 13.9 | 10.0 | 11.2 | — |

Reparto del GT: < 16 px@640 = 41 % en val y 32 % en test-dev (UAVDT ajuste: 29 %); con oclusión = 58 % en val y 51 % en
test-dev. Las clases de oclusión son las del toolkit oficial: 0 ninguna, 1 parcial (1–50 %), 2 fuerte (50–100 %)
([toolkit VisDrone-MOT, README][vdtk] [V]).

Lectura:

1. **El tamaño en la entrada del detector importa, y mucho.** Por debajo de 16 px el detector casi no ve nada. Esto
   **corrige** el §2.4 del documento anterior ("no es un problema de tamaño"): ahí se correlacionó el lado *mediano*
   de 14 secuencias con su recall, una prueba débil; por caja el efecto es claro. Ojo con la resolución: una caja de 48
   px en un frame de 3840 de ancho (`uav0000268`, en val) llega al detector con 8 px.
2. **A igual tamaño, VisDrone es mucho más difícil que UAVDT** para este detector: 16–32 px, 45–48 % contra 90 %;
   32–64 px, 60–74 % contra 90 %. Eso es cambio de dominio (apariencia, densidad, ángulos) más oclusión: aun sin
   oclusión el recall en val a 16–32 px es 64 %, lejos de 90 %. Coincide con la inferencia del documento anterior.
3. **La oclusión es tan importante como el tamaño.** Un vehículo parcialmente tapado se detecta 2–3 veces menos.
4. **La caja amodal del GT explica poco.** De los vehículos no detectados, solo el 6–15 % tiene una detección cercana
   con IoU 0.3–0.5 (lo que pasaría si el detector marca solo la parte visible); el 70–88 % no tiene **ninguna**
   detección con IoU > 0.1. El problema es que el detector no dispara, no que dispare con la caja "corta".
5. **1024 no ayuda porque cambia unos errores por otros**: gana en < 16 px (13.5 → 22.3 en test-dev) y pierde en
   ≥ 32 px (47.5 → 32.9). Es el mismo patrón que `detector-v2.md` midió en UAVDT, donde se compensaba porque la mezcla
   de tamaños era otra.

### 3.3 Umbrales, confianzas y duplicados [Derivado]

**Las confianzas son más bajas en VisDrone.** Confianza de las detecciones correctas (TP a IoU ≥ 0.5, caché ≥ 0.05):

| | Mediana | Percentil 25 | Aciertos con conf < 0.20 | Mediana de los FP |
|---|---|---|---|---|
| UAVDT ajuste | 0.80 | 0.66 | 6 % | 0.23 |
| VisDrone val | 0.62 | 0.23 | **22 %** | 0.16 |

**Curva recall–precisión en val** (los 2 382 frames de las 6 secuencias, 40 286 cajas del GT; caché del laboratorio):

| conf | 0.05 | 0.10 | 0.15 | **0.20** (actual) | 0.30 | 0.50 |
|---|---|---|---|---|---|---|
| Recall | **33.9** | 30.7 | 28.6 | 26.9 | 24.4 | 19.7 |
| Precisión | 67.7 | 74.6 | 78.4 | 81.5 | 85.5 | 90.1 |
| F1 | **45.1** | 43.5 | 41.9 | 40.5 | 37.9 | 32.3 |

Y por debajo de la caché (corrida (a), 300 frames, CPU):

| conf | 0.001 | 0.01 | 0.02 | 0.05 | 0.10 | 0.20 |
|---|---|---|---|---|---|---|
| Recall | 59.5 | 50.7 | 47.6 | 43.9 | 40.6 | 36.4 |
| Precisión | 25.6 | 53.0 | 61.2 | 71.0 | 77.8 | 83.8 |
| F1 | 35.8 | 51.8 | 53.5 | **54.3** | 53.3 | 50.7 |
| F1 con NMS agnóstica (IoU 0.7) | 38.3 | 54.1 | 55.5 | **55.7** | 54.2 | 51.2 |

(Los 300 frames dan recall más alto que las 6 secuencias completas porque pesan igual secuencias cortas y largas; lo
que importa es la forma de la curva. La CPU reproduce la caché del laboratorio: 3 756 contra 3 754 cajas ≥ 0.05 y las
mismas métricas en esos frames.)

Lectura:

- Con la regla D21 aplicada en val, **`conf_high` caería en ~0.05** (mejor F1) y `conf_low` en ~0.01 (precisión ≥ 0.5),
  no en 0.20 / 0.05 como en UAVDT. Es decir: **los umbrales calibrados en UAVDT están mal puestos para VisDrone** —
  pero D44.2 los congeló a propósito para que la v4 fuera una prueba de transferencia, y eso estuvo bien hecho.
- Bajar `conf_high` de 0.20 a 0.05 subiría el recall del detector 7 puntos (26.9 → 33.9 en val) a costa de precisión
  (81.5 → 67.7). Un proxy de DetA a α = 0.5 del detector solo, TP/(TP+FN+FP), pasa de 25.4 a 29.2 en val [Derivado].
  Lo que haga el tracker con eso no se puede predecir sin correrlo.
- **Duplicados entre clases.** `detectar_lab.py` usa el NMS por defecto de Ultralytics, que es **por clase**
  (`agnostic_nms` = False por defecto ([Ultralytics, predict][ul] [V])). Un mismo auto sale como `car` y como `truck`
  (o `freight car`) con cajas casi iguales. En la caché (conf ≥ 0.05, fuera de regiones ignoradas), el 14 % de las detecciones de test-dev y el 16 % de las de val
  tienen otra de **distinta clase** con IoU > 0.7. Son el 19–25 % de las detecciones falsas con conf ≥ 0.20. Con NMS
  agnóstica en val, los FP a conf 0.05 bajan 23 % (1 063 → 818) sin perder un solo acierto.
- **Qué hacen los trackers con esos duplicados** (salidas existentes): Homo-Sort deja 0.46 % de cajas duplicadas
  (IoU > 0.7 con otra del mismo frame), BoT-SORT 0.77 %, ByteTrack 0.74 %, **UCMC por grupo 4.79 %** (6.65 % en val).
  Ver §5, duda 2.
- **Otras fuentes de FP** del detector (conf ≥ 0.20, test-dev): 47 % son cajas cerca de un vehículo con IoU 0.1–0.5
  (mal localizadas o de dos vehículos pegados), 34 % no tienen nada anotado cerca (fondo o vehículos sin anotar), 19 %
  son duplicados. Peatones, motos y bicicletas: 0.5 %. Los triciclos (distractores) se descartan bien.
- **El mapeo de clases no es problema** para la evaluación (todo se fusiona en `vehicle`, D7). Como dato: el detector
  casi nunca dice `van` (las vans del GT salen como `car` el 63 % de las veces) y confunde `truck` con `freight car`.

### 3.4 Opciones para mejorar el detector, ordenadas [Propuesta]

"Costo" es tiempo de cómputo y de persona. "Efecto esperado" es lo que sugieren las mediciones de §3.2–§3.3 o la
literatura; no es una predicción de HOTA. **Todas necesitan un test limpio nuevo para reportar un número** (ver §3.5),
salvo como ensayo en val.

| # | Opción | Costo | Efecto esperado | Riesgo | Dónde se elige |
|---|---|---|---|---|---|
| 1 | **NMS agnóstica de clase** (post-proceso sobre la caché, o `agnostic_nms=True`) | Minutos, sin GPU | −23 % de FP del detector sin perder recall (val, corrida a). En HOTA, efecto chico para Homo-Sort/BoT-SORT (ya filtran casi todos), mayor para UCMC | Casi ninguno | val |
| 2 | **Recalibrar `conf_high`/`conf_low` en val con la regla D21** | Una visita al laboratorio para rehacer la caché a conf 0.01; minutos de cálculo | Recall del detector +7 puntos con `conf_high` ~0.05; segunda ronda con 0.01 | Más FP; con NMS agnóstica se compensa en parte | val |
| 3 | **Teselas / SAHI** (inferencia por recortes de 640 sin reescalar + frame completo) | ×4–×30 inferencias por frame según resolución | **Medido en val (§3.4.1): recall +3 puntos, precisión 87 → 44 %. No conviene sin reentrenar.** SAHI reporta +5 a +7 AP solo en inferencia en VisDrone/xView con otros detectores ([Akyon et al., resumen][sahi] [V]) | Muchos más FP; mucho más lento | val |
| 4 | **imgsz 1280 sin reentrenar** | ×4 tiempo | **Medido en val (§3.4.1): peor que 640** (F1 45 contra 52 a conf 0.20) | Desajuste de escala con el entrenamiento | val |
| 5 | **Afinar (fine-tuning) en VisDrone train** (VisDrone-DET train o VisDrone-MOT train), a imgsz ≥ 1024 | ~1–2 días de GPU + preparar datos + chequeo de fuga D44.6 | **La palanca grande**: ataca dominio, oclusión y escala a la vez. Trabajos con detectores entrenados en VisDrone reportan HOTA 44–48 con BoT-SORT (RAMOTS, preprint; ya citado en el documento anterior) y SAHI suma +12.7 a +14.5 AP con fine-tuning por recortes ([sahi] [V]) | Rompe ADR 0002 (detector fijo fuera de dominio): hay que decidirlo como versión nueva y gastar parte de train | val + test nuevo |
| 6 | Otro detector ya entrenado en VisDrone (pesos públicos) | Horas | Incierto | Fuga: puede haber visto test-dev o val | val + chequeo de fuga |

#### 3.4.1 Resultado de las corridas (b) y (c) en val

90 frames de val (15 por secuencia, equiespaciados), 1 765 vehículos del GT, mismo emparejamiento que arriba. Para
comparar en igualdad, a la caché de 640 también se le aplicó NMS agnóstica (IoU 0.7). [Derivado]

| Configuración | conf | Recall | Precisión | F1 | Recall < 8 px@640 | 8–16 | 16–32 | 32–64 | ≥ 64 |
|---|---|---|---|---|---|---|---|---|---|
| Frame completo a 640 (caché) | 0.20 | 36.9 | **87.2** | **51.9** | 0.0 | 4.0 | 42.9 | 68.9 | 55.2 |
| Frame completo a 640 (caché) | 0.05 | 44.2 | 76.0 | **55.9** | | | | | |
| Teselas 640 + frame completo | 0.20 | **40.1** | 43.6 | 41.8 | 1.4 | 8.5 | 45.8 | 71.8 | 55.2 |
| Teselas 640 + frame completo | 0.05 | 48.8 | 28.6 | 36.1 | | | | | |
| Frame completo a 1280 | 0.20 | 31.2 | 80.3 | 45.0 | 4.1 | 12.3 | 37.2 | 43.4 | 37.9 |
| Frame completo a 1280 | 0.01 | 51.2 | 49.5 | 50.4 | | | | | |

(Recall por tamaño a conf 0.20.)

Lectura:

- **Las teselas, sin reentrenar, no sirven con este detector.** Suben el recall solo 3 puntos (36.9 → 40.1) y multiplican
  los falsos por ~10 (96 → 914 a conf 0.20): la precisión cae de 87 % a 44 %. Las teselas recortan vehículos en el borde
  y el modelo, entrenado con frames completos, dispara sobre fragmentos y fondo. Los vehículos < 16 px casi no se
  recuperan (4 % → 8.5 %): **no es solo un problema de píxeles, el modelo no reconoce esos vehículos**. El resultado de
  SAHI ([sahi]) usa detectores y fine-tuning distintos; no contradice esto, pero no se transfiere gratis.
- **1280 es peor que 640**: gana un poco en < 16 px y pierde mucho en ≥ 32 px (68.9 → 43.4), el mismo patrón que 1024
  (§3.2). Es el desajuste de escala de un modelo entrenado a 640.
- Conclusión práctica: **los trucos de inferencia no rescatan a este detector en VisDrone**. La palanca es el
  entrenamiento (opción 5). Son 90 frames y una implementación propia de teselas (sin el post-proceso de la librería
  SAHI), así que es un indicio fuerte pero no una medición definitiva.

### 3.5 ¿De dónde saldría un test limpio nuevo?

- **VisDrone test-dev**: gastado (D44.11).
- **UAVDT test**: gastado (D39.7).
- **VisDrone-MOT train (56 secuencias, sin usar)**: se podría partir por **video** (no por secuencia: hay secuencias que
  son tramos del mismo video, como `uav0000297_00000` y `_02761`) en una parte para afinar/elegir y otra reservada como
  test. Antes, el chequeo de fuga de D44.6 contra las 17 990 imágenes del detector, porque no sabemos de qué se
  compone ese conjunto (duda 1). **[Propuesta]**
- **VisDrone test-challenge**: si su GT es público hoy no se verificó **[NV]**.

---

## 4. Qué significa cada métrica (con los valores de Homo-Sort v3)

Todas salen de TrackEval 1.3.0 (D1) con el preprocesado de `benchmark/evaluar.py`. Protocolo `todos`, fila
`COMBINADO` de `v4/eval/metricas.csv` [Repo]. Definiciones de HOTA según [Luiten et al.][hota] y
[TrackEval `hota.py`][te] (verificadas en el documento anterior); las fórmulas de MOTA e IDF1 se comprobaron con los
conteos del CSV [Derivado].

### 4.1 Familia HOTA

| Métrica | Valor | Qué mide | Cómo leerla aquí |
|---|---|---|---|
| **HOTA** | 34.43 | Para cada umbral de IoU α (0.05…0.95, 19 valores), √(DetA_α · AssA_α); luego el promedio | Resume detección y asociación con el mismo peso. Sube lento: hay que mejorar las dos |
| **DetA** | 24.45 | TP / (TP + FN + FP), promediado en α. Un TP es una caja del tracker emparejada con una del GT con IoU ≥ α | Uno de cada cuatro "eventos" (acierto, faltante o falso) es acierto |
| **DetRe** | 26.08 | TP / (TP + FN): qué parte del GT se encontró | **El problema.** Se pierde ~3 de cada 4 vehículos-frame |
| **DetPr** | 68.39 | TP / (TP + FP): qué parte de lo emitido era real | Aceptable; ~1 de cada 3 cajas emitidas es falsa o está mal ubicada para α altos |
| **AssA** | 48.93 | Para cada TP, compara el track del GT y el track predicho que lo forman: TPA / (TPA + FNA + FPA) (cuántos frames comparten contra cuántos no); promedio sobre todos los TP | Mide si "el mismo vehículo lleva el mismo ID y ese ID solo es de ese vehículo" |
| **AssRe** | 52.71 | La parte "recall" de AssA: de la vida del vehículo del GT, qué fracción cubre el mismo ID | Baja = tracks cortados (fragmentación) |
| **AssPr** | 78.09 | La parte "precisión": de la vida del ID predicho, qué fracción está sobre el mismo vehículo | Alta = el ID casi nunca salta a otro vehículo |
| **LocA** | 79.12 | IoU media de los TP | La caja está bien ubicada; no es el cuello de botella |
| **HOTA(0.5)** | 41.54 | HOTA solo en α = 0.5 | Más comparable con MOTA/IDF1, que usan IoU 0.5 |

### 4.2 Métricas clásicas (CLEAR e Identity, IoU ≥ 0.5)

| Métrica | Valor | Qué mide | Lectura |
|---|---|---|---|
| **MOTA** | 25.66 | 1 − (FN + FP + IDSW) / GT. Aquí 1 − (85 773 + 7 765 + 193) / 126 090 [Derivado] | Dominado por los FN (85 773); los IDSW casi no pesan. Por eso MOTA casi no distingue trackers |
| **MOTP** | 76.42 | IoU media de los aciertos CLEAR | Parecida a LocA |
| **IDF1** | 43.37 | Empareja cada ID del GT con a lo más un ID predicho para toda la secuencia y cuenta frames bien asignados: 2·IDTP / (2·IDTP + IDFP + IDFN) = media armónica de IDP e IDR (2·78.56·29.96 / 108.52 = 43.4) [Derivado] | Mezcla detección e identidad |
| **IDP / IDR** | 78.56 / 29.96 | Precisión y recall de identidad | La misma historia que DetPr/DetRe y AssPr/AssRe |
| **IDSW** | 193 | Veces que un vehículo del GT cambia de ID predicho entre dos frames en que está emparejado | Bajo en todos porque con recall 26 % hay pocos frames emparejados seguidos; no es lo mismo que "buena asociación" |
| **Frag** | 1 789 | Veces que un vehículo emparejado deja de estarlo y luego vuelve | Muy alto frente a IDSW: confirma la fragmentación |
| **MT / PT / ML** | 151 / 313 / 456 | Vehículos seguidos ≥ 80 % / 20–80 % / < 20 % de su vida | La mitad del GT (ML) casi nunca se sigue |

### 4.3 Protocolos

| Protocolo | GT evaluado | Qué se descarta (distractor) | HOTA Homo-Sort | Pregunta |
|---|---|---|---|---|
| `todos` | Todos los vehículos | Triciclos | 34.43 | Rendimiento general (el de la hipótesis) |
| `moviles` | Vehículos con `moving` = 1 | Quietos y dudosos (una predicción sobre ellos se borra, no cuenta como FP) | 31.44 | ¿Sigue bien lo que se mueve? |
| `estaticos` | `moving` = 0 | Móviles y dudosos | 36.15 | ¿Mantiene el ID de lo quieto? |
| `e2e_moviles` | `moving` = 1, y **solo entran las predicciones que el tracker marcó en movimiento** | Dudosos | 25.69 | Sistema completo: detectar + seguir + decidir que se mueve |

`moving` es la etiqueta del GT (D12, revisada a mano, D44.13). En test-dev, 61 % de las cajas son móviles, 38 %
quietas, 0.9 % dudosas [Derivado de `GT_Dets`]. En UAVDT eran 82 / 16 / 1.4 (D34.3).

### 4.4 P1, P2 y la estadística

- **Tramos de ego (P1).** `ego_px` = movimiento de la imagen por frame, medido con la H de referencia y normalizado a un
  ancho de 960 px. Cortes congelados en UAVDT: bajo < 0.328 ≤ medio < 1.241 ≤ alto (D32.3). **ΔAssA** = AssA del tramo
  alto − AssA del tramo bajo, por secuencia, promediado con peso = mínimo de detecciones del GT de los dos tramos, en las
  secuencias que tienen los dos. Negativo = pierde identidad con más ego. `H_no_fiable` (frames donde la H de referencia
  falló) queda fuera.
- **Decisor (P2).** Sobre los pares (vehículo del GT, track) emparejados por CLEAR a IoU 0.5, se compara la bandera
  `en_movimiento` del tracker con `moving` del GT (dudosos fuera). **Precisión** = de los marcados en movimiento, cuántos
  se movían; **recall** = de los que se movían, cuántos se marcaron; **F1** = media armónica. Homo-Sort: 91.7 / 72.7 /
  81.1 [Repo: `p2.csv`].
- **IC 95 % pareado.** Se remuestrean las 14 secuencias con reemplazo 2 000 veces; en cada réplica se combinan los
  conteos como TrackEval (no se promedia HOTA) y se calcula Δ = A − B; el IC es el percentil 2.5–97.5
  (`estadistica.py`, `bootstrap_n` = 2 000) [Repo]. "Gana" solo si el IC excluye 0 (D28).
- **"Gana en".** En cuántas secuencias la diferencia **por secuencia** es > 0. Ojo: el Δ reportado es del combinado
  (+1.76) y "gana en" es por secuencia; no tienen por qué coincidir (la media simple por secuencia es +1.72, documento
  anterior).

---

## 5. Dudas y revisiones pendientes

Lista de comprobación. Cada punto dice **qué es sospechoso**, **por qué importa**, **cómo comprobarlo** y **si afecta la
conclusión principal** (Homo-Sort v3 > BoT-SORT en HOTA y AssA). Las marcadas ✅ ya se comprobaron hoy y salieron bien;
se dejan para que conste.

1. **Composición real del conjunto de entrenamiento del detector.**
   - *Sospechoso:* el ADR 0002 y D20 dicen "~1 700 imágenes curadas de VisDrone"; D44.14 encontró 17 990, y la firma
     apunta a `Vigia_rgb_original_COCOAndYoloFixed/dataset.yaml`.
   - *Por qué importa:* toda la lectura "fuera de dominio" depende de qué vio el detector. Si incluye frames de
     VisDrone-MOT train, un test futuro sacado de train tendría fuga; si es mayormente VIGIA/COCO, la caída de dominio
     es mayor de lo que dice el ADR.
   - *Cómo:* en el laboratorio, listar las rutas de `dataset.yaml` y contar imágenes por origen; actualizar ADR 0002.
   - *Afecta la principal:* no (D44.6 descartó fuga contra val y test-dev con distancia mínima 10). Afecta la
     descripción del detector en la tesis.

2. **Detecciones duplicadas entre clases (NMS por clase) e inflado de FP de UCMC.**
   - *Sospechoso:* 14 % de las detecciones de test-dev tienen un gemelo de otra clase con IoU > 0.7; UCMC emite 4.8 %
     de cajas duplicadas contra 0.5 % de Homo-Sort, y tiene 12 453 FP contra 7 765.
   - *Por qué importa:* cambia la lectura de "UCMC detecta más" (DetA +1.26 sobre Homo-Sort). Un duplicado no puede
     ser TP dos veces, así que suma FP; si UCMC los limpiara, su DetPr y su DetA **subirían** (proxy a α = 0.5: de 31.3
     a ~31.9 quitando todos los duplicados [Derivado]). Puede que, además, algunos tracks paralelos "rescaten" TP
     cuando el otro gemelo pierde identidad, lo que bajaría su AssA.
   - *Cómo:* (a) contar, por tracker, pares de IDs que comparten > 50 % de su vida con IoU > 0.7; (b) en **val**, aplicar
     NMS agnóstica a la caché y volver a correr los trackers (ajuste permitido como ensayo).
   - *Afecta la principal:* no (Homo-Sort y BoT-SORT tienen 0.5–0.8 %). Afecta la comparación secundaria con UCMC.

3. **El texto de `resultados-v4.md` §3 sobre 1024 y el §2.4 del documento anterior sobre el tamaño.**
   - *Sospechoso:* §3 atribuye que 1024 no ayude a que "los frames de VisDrone son más grandes (hasta 3840 px)"; en
     test-dev el más ancho mide 2720 y 10 de 14 miden 960–1360. El documento anterior dice "no es un problema de
     tamaño"; por caja, sí lo es (§3.2).
   - *Por qué importa:* son afirmaciones que pueden pasar a la tesis.
   - *Cómo:* ya medido aquí (§3.2). Corregir los dos textos como "explicación no comprobada → explicación medida".
   - *Afecta la principal:* no.

4. **Umbrales calibrados en UAVDT mal puestos para VisDrone.**
   - *Sospechoso:* con la regla D21 en val, el mejor F1 está en el piso de la caché (0.05), no en 0.20; 22 % de los
     aciertos tienen conf < 0.20.
   - *Por qué importa:* los cuatro trackers comparten umbrales, así que la comparación es justa, pero el DetA absoluto
     queda bajo por diseño. También cambia el papel de la segunda ronda (ByteTrack-style), que en VisDrone hace más
     trabajo.
   - *Cómo:* ya medido (§3.3). Para una versión futura: caché a conf 0.01 en val, calibrar con D21.
   - *Afecta la principal:* no; fue congelado a propósito (D44.2). Va a limitaciones.

5. **P1: AssA = 0 cuando un tramo no tiene aciertos.**
   - *Sospechoso:* en `uav0000249_00001_v` el tramo bajo tiene 3 frames, 0 TP y AssA = 0.0, DetA = 0.0
     [Repo: `por_bin_ego.csv`]. `metricas_bin` calcula AssA = AssSum / max(1, TP), que da 0 en vez de "no definido".
     Esa secuencia entra al ΔAssA con +41.6.
   - *Por qué importa:* un número inventado entra a P1. Por el peso (63 detecciones del GT) el efecto es chico: el ΔAssA
     de Homo-Sort pasa de −4.59 a −4.94 sin ella; BoT-SORT de −4.96 a −5.32 [Derivado].
   - *Cómo:* devolver NaN cuando TP = 0 en `metricas_bin` y recalcular el reporte desde `eval/` (es reanálisis de salidas
     existentes; declararlo post hoc).
   - *Afecta la principal:* no. P1 sigue sin diferencias.

6. **P1: tramos desbalanceados, peso concentrado y confusión con la detección.**
   - *Sospechoso:* en test-dev el 49 % de los frames es "alto", 18 % medio, 24 % bajo, 9 % H no fiable (en UAVDT,
     33/33/33 por construcción y 1.7 % no fiable). De las 9 secuencias con los dos tramos, 4 tienen el tramo bajo con
     ≤ 27 frames; `uav0000120_04775` aporta ~40 % del peso y `uav0000188` otro ~20 %. Además el DetA del tramo bajo
     (17.3) es mucho menor que el del alto (31.3): las secuencias con poco ego son las de peor detección
     (`uav0000297_02761` está toda en bajo/medio).
   - *Por qué importa:* ΔAssA mezcla "efecto del ego" con "qué secuencias tienen cada tramo" y con cambios de detección
     dentro de la secuencia. El "indicio de la v3 que no se repite" puede ser solo esto.
   - *Cómo:* exigir un mínimo por secuencia y tramo (p. ej. ≥ 500 detecciones del GT en los dos: quedan 6 secuencias y
     el ΔAssA de Homo-Sort es −4.87); reportar ΔAssA junto a ΔDetA por secuencia; recalcular cortes en val de VisDrone
     para una versión futura.
   - *Afecta la principal:* no.

7. **P2: la precisión baja de 99 a 92 por falsas alarmas en ego alto, no por la prevalencia.**
   - *Sospechoso:* la tasa de falsas alarmas (quietos marcados en movimiento) sube de 2.5 % (UAVDT) a 9.6 %; la
     prevalencia de móviles baja de 82 % a 59 %. Con la tasa de UAVDT y la prevalencia de VisDrone la precisión sería
     ~97.7 %, así que **la mayor parte de la caída es del decisor o de la etiqueta, no de la mezcla** [Derivado]. Por tramo
     (Homo-Sort): falsas alarmas 2.7 % en bajo, 1.9 % en medio, **10.5 % en alto, 27.7 % en H no fiable**. Por secuencia:
     `uav0000249_02688` (especificidad 0.50, 483 FP), `uav0000306_00230` (383), `uav0000201` (150), `uav0000249_00001`
     (135) [Repo: `decisor.csv`].
   - *Por qué importa:* puede ser (a) el decisor que falla con mucho movimiento de cámara o paralaje (oblicuas, edificios
     altos), (b) la H del tracker que falla donde la de referencia también, o (c) errores en `moving` del GT justo donde
     la H de referencia no es fiable (ahí `moving` se deriva peor y depende más de la revisión humana).
   - *Cómo:* en `uav0000249_02688` y `uav0000306`, tomar 10 tracks quietos marcados en movimiento y mirarlos en video
     (¿se mueven de verdad? ¿están en planos elevados?); cruzar con el `H_ok` de `ego` y con el estado de la H de
     Homo-Sort en esos frames.
   - *Afecta la principal:* no (P2 es secundaria).

8. **P2 solo mide sobre lo que se detecta.**
   - *Sospechoso:* la confusión del decisor usa solo los pares emparejados por CLEAR (39 861 vehículos-frame para
     Homo-Sort, ~32 % del GT).
   - *Por qué importa:* con recall ~30 %, P2 evalúa el decisor en los vehículos fáciles (grandes, sin oclusión). Además
     cada tracker se evalúa sobre un subconjunto distinto (34 557 a 42 871 pares), así que los F1 no se comparan sobre la
     misma población.
   - *Cómo:* reportar n por tracker (ya está en `p2.csv`) y calcular P2 sobre la **intersección** de vehículos-frame
     emparejados por los cuatro.
   - *Afecta la principal:* no. Cambia cómo se escribe P2.

9. **fps supuesto = 30.**
   - *Sospechoso:* VisDrone no publica el fps por secuencia (el README del toolkit no lo da [V][vdtk]); el conversor
     declara 30 (D44.3). La diferencia media entre frames consecutivos es grande en varias secuencias (p. ej.
     `uav0000249_02688`, con mínimo 17 niveles de gris a 320×180, sin frames repetidos) [Derivado], lo que no prueba
     nada pero es compatible con un fps menor o con mucho movimiento.
   - *Por qué importa:* `max_miss_sec` = 1 s → 30 frames; la ventana de 1 s de `moving`; los px/frame de los tramos de
     ego; las latencias en segundos; `vida_media_s`. Todo es igual para los cuatro trackers, pero Homo-Sort y UCMC usan
     más el tiempo (Kalman) que ByteTrack.
   - *Cómo:* buscar el fps en el paper o preguntar a los autores; estimar con la velocidad de autos en tramos rectos
     (largo ~4.5 m, px por frame) en 2–3 secuencias de val.
   - *Afecta la principal:* probablemente no (mismo valor para todos), pero las cifras en segundos no son fiables.

10. **Regiones ignoradas: regla del toolkit oficial ligeramente distinta.**
    - *Sospechoso:* el toolkit descarta una predicción si ≥ 50 % de su área cae en la **unión** de regiones ignoradas y
      también **quita del GT** los objetos que caen ahí (`dropObjects.m`, que `evaluateTrackA.m` aplica al GT y a los
      resultados ([toolkit][vdtk_drop] [V], [evaluateTrackA][vdtk_eval] [V])). `evaluar.py` usa el **máximo por región** y
      no quita GT.
    - *Por qué importa:* D8 dice "regla del toolkit oficial".
    - *Cómo (hecho):* sobre las salidas de Homo-Sort en test-dev, la regla de la unión descarta 1 284 predicciones
      contra 1 264 de la nuestra (+20); 809 vehículos del GT (0.6 %) tienen ≥ 50 % dentro de la unión y en el toolkit no
      contarían [Derivado]. La suma de `descartadas_ignoradas` del CSV (1 264) coincide exactamente con mi recálculo, lo
      que además valida esa parte de `evaluar.py`.
    - *Afecta la principal:* no (efecto < 1 %, igual para todos). Corregir la redacción de D8.

11. **Recall del bus: 98 % en val, 30 % en test-dev.**
    - *Sospechoso:* salto enorme entre splits (264 cajas de bus en val, casi todas en una secuencia).
    - *Por qué importa:* puede ser un error de anotación (otra cosa etiquetada `bus`) o un tipo de bus que el detector no
      conoce.
    - *Cómo:* dibujar 20 cajas de bus no detectadas de val/test-dev (solo GT y detecciones existentes).
    - *Afecta la principal:* no.

12. **"Vehículo mal localizado": casi la mitad de los FP del detector.**
    - *Sospechoso:* 47 % de los FP (test-dev, conf ≥ 0.20) están cerca de un vehículo del GT con IoU 0.1–0.5.
    - *Por qué importa:* pueden ser cajas que juntan dos autos pegados, cajas de la parte visible de un auto ocluido
      (GT amodal) o errores del GT.
    - *Cómo:* muestrear 30 y clasificarlas a mano.
    - *Afecta la principal:* no.

13. **Tomas (`grupo`) etiquetadas con el primer frame; 4 de 14 "dudosas".**
    - *Sospechoso:* la cámara de `ucmc_grupo_train` depende del grupo; `ucmc` automático salió mejor que la de grupo
      (HOTA 34.29 contra 33.90) [Repo].
    - *Por qué importa:* la reutilización de la cámara de UAVDT (D44.15) no aporta, y un grupo mal puesto penaliza a UCMC.
    - *Cómo:* en val, correr UCMC con la cámara del otro grupo en las secuencias dudosas y ver la sensibilidad.
    - *Afecta la principal:* no (UCMC es secundaria).

14. **La regla D2 y los docstrings dicen `conf_low` 0.10; el manifiesto usa 0.05.**
    - *Sospechoso:* D2 y `detecciones.py` hablan de 0.10; D32.1 lo cambió a 0.05 y `v4.yaml` dice 0.05.
    - *Por qué importa:* solo documentación, pero un lector puede pensar que la segunda ronda usa 0.10.
    - *Cómo:* anotar en D2 "reemplazado por D32.1".
    - *Afecta la principal:* no.

15. **La tabla de `investigacion-hota-v4.md` §2.3 y los "porcentajes del GT".** ✅ Coinciden con `metricas.csv`.

16. ✅ **Alineación de frames.** Detecciones y GT desplazadas ±1 frame dan menos recall (24.5–24.7 % contra 26.9 % a conf
    0.20 en val) [Derivado]: el frame k de las detecciones es la imagen `000000k.jpg` del GT.

17. ✅ **Rango de evaluación.** En las 20 secuencias de `v4.yaml`, las imágenes van de `0000001.jpg` a la última sin
    huecos, la anotación cubre del frame 1 al último, `rango` = `gt_frames` = [1, n_imágenes], igual que el toolkit
    (que cuenta los `.jpg`) ([evaluateTrackA][vdtk_eval] [V]). No hay pares (frame, id) duplicados en el GT convertido.

18. ✅ **Saturación de `max_det`.** El máximo de detecciones por frame en la caché es 91 (test-dev, 1024); el valor por defecto
    es 1 000 según la documentación actual ([ul] [V]); el de la versión usada (8.4.192) no lo verifiqué, pero 91 queda
    lejos de cualquier tope razonable. No hay saturación.

19. ✅ **Reproducibilidad del detector.** Con los mismos pesos, en CPU y en 300 frames de val, la Mac obtiene 3 756 cajas ≥ 0.05
    contra 3 754 de la caché del laboratorio, con las mismas métricas.

20. ✅ **Clases fuera del GT.** Las detecciones sobre peatones, motos o bicicletas son 0.1 % de las cajas; los triciclos
    se descartan como distractores. Las cajas con `score` = 0 de vehículos no existen en VisDrone-MOT (0 en las 24
    secuencias): solo las regiones ignoradas tienen score 0, como dice el toolkit ([vdtk] [V]).

21. **Independencia de las 14 secuencias.** Ya tratado en el documento anterior (12 videos); no se repite. Recordatorio:
    cualquier test nuevo sacado de VisDrone train debe partirse por video.

22. **Una sola corrida y comparación de medias distintas.** El Δ reportado es del combinado, "gana en" es por
    secuencia (§4.4). No es un error, pero conviene decirlo en la tesis para que nadie lea 12/14 como "12 de 14 veces
    el combinado".

**Resumen de impacto.** Ningún punto amenaza la conclusión principal: todos los problemas encontrados afectan por igual
a Homo-Sort y BoT-SORT, o solo a lecturas secundarias. Los que cambian textos ya escritos son 2 (UCMC), 3 (1024 y
tamaño), 5–6 (P1) y 7–8 (P2).

---

## 6. Fuentes

Propias (este repo): [`investigacion-hota-v4.md`](investigacion-hota-v4.md), [`resultados-v4.md`](resultados-v4.md),
[`detector-v2.md`](detector-v2.md), [ADR 0002](adr/0002-detector-visdrone-sin-reentrenar.md),
[`../benchmark/DECISIONS.md`](../benchmark/DECISIONS.md) (D1, D2, D6, D7, D8, D12–D14, D16, D21, D22, D28, D32, D34,
D44–D44.17), `benchmark/evaluar.py`, `benchmark/reporte.py`, `benchmark/estadistica.py`, `benchmark/gt.py`,
`benchmark/detecciones.py`, `benchmark/detectar_lab.py`, `benchmark/adaptadores/visdrone.py`, `benchmark/v4.yaml`, y los
CSV de `docs/resultados-v4/v4/{eval,reporte}`, `docs/resultados-v4/v4_det1024/{eval,reporte}`,
`docs/resultados-v3/v3/eval/` y `benchmark/runs/v4_val/eval/`.

Externas:

- [hota]: Luiten et al., "HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking", IJCV 2020 —
  https://arxiv.org/abs/2009.07736
- [te]: TrackEval, `trackeval/metrics/hota.py` —
  https://github.com/JonathonLuiten/TrackEval/blob/master/trackeval/metrics/hota.py
- [vdtk]: VisDrone2018-MOT-toolkit, README (formato, score, oclusión, categorías) —
  https://github.com/VisDrone/VisDrone2018-MOT-toolkit
- [vdtk_drop]: `eval/dropObjects.m` —
  https://github.com/VisDrone/VisDrone2018-MOT-toolkit/blob/master/eval/dropObjects.m
- [vdtk_eval]: `evaluateTrackA.m` —
  https://github.com/VisDrone/VisDrone2018-MOT-toolkit/blob/master/evaluateTrackA.m
- [ul]: Ultralytics, "Predict" (argumentos de inferencia: `agnostic_nms`, `max_det`, `iou`, `imgsz`) —
  https://docs.ultralytics.com/modes/predict/
- [sahi]: Akyon, Altinuc y Temizel, "Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection",
  ICIP 2022 — https://arxiv.org/abs/2202.06934 (solo el resumen)

[hota]: https://arxiv.org/abs/2009.07736
[te]: https://github.com/JonathonLuiten/TrackEval/blob/master/trackeval/metrics/hota.py
[vdtk]: https://github.com/VisDrone/VisDrone2018-MOT-toolkit
[vdtk_drop]: https://github.com/VisDrone/VisDrone2018-MOT-toolkit/blob/master/eval/dropObjects.m
[vdtk_eval]: https://github.com/VisDrone/VisDrone2018-MOT-toolkit/blob/master/evaluateTrackA.m
[ul]: https://docs.ultralytics.com/modes/predict/
[sahi]: https://arxiv.org/abs/2202.06934
