# Investigación: cómo llevar Homo-Sort más allá de BoT-SORT, propuestas agnósticas y GMC contra homografía

> **Fecha:** 2026-12-02 · **Preguntas:** (1) ¿qué haría que Homo-Sort (`propio_kf`) supere a BoT-SORT? (2) ¿Activar el
> módulo de Propuestas ayudaría a mantener el seguimiento con ego-movimiento alto? (3) GMC 2×3 de BoT-SORT contra
> homografía 3×3 de Homo-Sort: modelo, costo y cómo aligerarla, sobre todo con la telemetría del DJI.
>
> **Contexto que no se repite aquí:** [`informe-benchmark.md`](informe-benchmark.md) (métricas, ranking, §4.6, §8),
> [`resultados-v2.md`](resultados-v2.md), [`diagnostico-propio-kf.md`](diagnostico-propio-kf.md),
> [`detector-v2.md`](detector-v2.md), [`../benchmark/DECISIONS.md`](../benchmark/DECISIONS.md) (D4, D7, D10, D16,
> D35.7, D36–D39) y [`../benchmark/v2.yaml`](../benchmark/v2.yaml).
>
> **Convención:**
> **[V]** = verificado en la fuente primaria citada (paper en arXiv/ar5iv, código oficial en GitHub, documentación de
> OpenCV en su código fuente) el 2026-12-02 ·
> **[Repo]** = leído en el código de este repo (archivo:línea) ·
> **[UL]** = leído en el código de Ultralytics **8.4.192**, la versión fijada (`benchmark/requirements.txt:2`, D5) y la
> que corrió la v2 (`benchmark/runs/v2/run.json`) ·
> **[Medido]** = medición propia hecha para este documento, solo con secuencias de **ajuste** o con tiempos ya
> guardados, sin GT de test y sin correr el benchmark (§3.5) ·
> **[Inferencia]** = razonamiento propio sin fuente primaria directa.
>
> Rutas: `VD/` = `VD - Trackers To Real Implementation/`. `UL/` = `site-packages/ultralytics/trackers/`.

---

## En una página

| # | Pregunta | Respuesta corta |
|---|---|---|
| 1 | ¿Qué haría que Homo-Sort supere a BoT-SORT? | En el benchmark **BoT-SORT corre sin ReID** (`VD/adaptador_ultralytics.py:129`), así que su ventaja (AssA 55.7 contra 54.5; IDSW 298 contra 506) no viene de la apariencia. Viene de la **gestión de tracks y del estado del Kalman**: activación a los 2 aciertos, deduplicación entre tracks activos y perdidos, ronda débil solo para tracks vivos, velocidades de tamaño en cero durante la pérdida y estado `xywh`. Esas piezas son baratas de copiar y se miden en ajuste. Con 20 secuencias, una diferencia de HOTA menor a ~1.3 no se puede distinguir; en las 30 de ajuste, ~0.9. "Superar" con un número de HOTA no es un objetivo realista para el tracker solo: el objetivo medible es **IDSW y AssA** |
| 2 | ¿Activar las Propuestas ayudaría con ego alto? | **No en UAVDT, y casi seguro no donde más se necesita.** El módulo se apaga a sí mismo cuando la alineación falla (residual > 3.5, `VD/comun.py:231`) o cuando alguna H de los últimos 5 frames falló (`VD/comun.py:221`): justo con ego alto. Además, no propone donde hubo una detección en los últimos 0.5 s (`VD/comun.py:256-265`), cuando el detector "parpadea". Solo ve objetos que se mueven respecto al suelo, sus cajas son estelas de diferencia de imagen y en UAVDT agrega FP (peatones, sombras, paralaje) que bajan DetPr. El "mantener la clase" no se mide: la evaluación es agnóstica (D7). Lo que sí ayudaría con huecos del detector: re-detección local guiada por el track, a más resolución, y la recuperación centrada en observaciones de OC-SORT |
| 3 | GMC 2×3 contra homografía 3×3 | El GMC de BoT-SORT (oficial y Ultralytics) usa `estimateAffinePartial2D`: **similaridad de 4 DoF**, no afín de 6 DoF, aunque el paper diga "affine". La H tiene 8 DoF y modela un plano visto en perspectiva. Frame a frame, en ajuste, la diferencia entre la H de referencia y su mejor similaridad es de **0.5 px** (mediana del máximo en la imagen): por eso empatan. En 1 s acumulado sube a **15 px**, y a 41 px en oblicuas altas: ahí importa (tracks perdidos, ventana del decisor, Propuestas). **El costo no está en el tamaño de la matriz:** el ajuste de H cuesta 0.3–0.4 ms y el de la similaridad 0.1–0.2 ms, mientras que buscar puntos y el flujo óptico cuestan 8–9 ms. Se puede bajar de ~9 a ~3.5–5 ms con menos puntos, reutilizando los puntos o con la mitad de resolución. La telemetría permite **predecir** H (`K(R − t·nᵀ/d)K⁻¹`) e inicializar el flujo |

**Hallazgo lateral:** en el benchmark, BoT-SORT parece el más lento (21.9 contra 18.5 ms/frame) solo porque paga dos
estimaciones: la H común, que todos calculan para el decisor (13.3 ms de mediana), y su propio GMC. **Por sí solo, su
GMC es más barato que la H de Homo-Sort** (~2.1 contra ~9 ms en la Mac, §3.5). La lectura "BoT-SORT es el más caro"
del informe (§5) aplica al pipeline del benchmark, no al tracker aislado.

---

## 1. ¿Qué haría que Homo-Sort supere a BoT-SORT?

### 1.1 Qué BoT-SORT corrió realmente en el benchmark

| Aspecto | En la v2 | Fuente |
|---|---|---|
| Implementación | Ultralytics 8.4.192, no el repo oficial de NirAharon | [Repo] `benchmark/requirements.txt:2`; D5 |
| ReID | **Apagado** (`with_reid = False`) | [Repo] `VD/adaptador_ultralytics.py:129` |
| GMC | `sparseOptFlow` sobre la imagen de trabajo de 960 px, con `downscale=2` (480 px) | [Repo] `VD/tracker_botsort.py:43,80`; [UL] `utils/gmc.py:45,309-310` |
| Umbrales | `track_high_thresh = new_track_thresh = conf_high = 0.20`, `track_low_thresh = conf_low = 0.05` (los mismos de todos); `match_thresh` 0.8 y `fuse_score` True del yaml | [Repo] `VD/adaptador_ultralytics.py:124-126`; `benchmark/v2.yaml` `config_comun`; [UL] `cfg/trackers/botsort.yaml` |
| Buffer de pérdida | `max_frames_lost = track_buffer = round(1.0·30) = 30` frames (1 s a 30 fps) | [UL] `byte_tracker.py:270`; [Repo] `VD/adaptador_ultralytics.py:127` |
| Salida | Solo tracks activos con detección; luego `LibroTracks` exige `min_hits = 4` | [UL] `byte_tracker.py:512-514`; [Repo] `VD/comun.py:400` |

**Defecto latente del adaptador.** El comentario de `VD/adaptador_ultralytics.py:127` dice que Ultralytics reescala
`track_buffer` con `frame_rate/30`. En 8.4.192 no lo hace (`max_frames_lost = args.track_buffer`, [UL]
`byte_tracker.py:270`). Además, los atributos que el adaptador intenta fijar (`max_time_lost`, `buffer_size`,
`VD/adaptador_ultralytics.py:138-140`) no existen en esa versión, así que el `setattr` no se ejecuta. A 30 fps da lo
mismo: 30 frames = 1 s. **Con un DJI a 60 fps, BoT-SORT tendría 0.5 s de buffer y Homo-Sort 1 s.** Esta asimetría
habría que corregirla antes de comparar con video propio. [Repo]+[UL]

### 1.2 Comparación mecanismo por mecanismo

| # | Mecanismo | Homo-Sort (D37) | BoT-SORT (Ultralytics, como corrió) | BoT-SORT oficial / paper | ¿Explica la brecha? |
|---|---|---|---|---|---|
| M1 | **Estado del Kalman** | `(x, y, a, h)` + velocidades; ruido de proceso y de medida ∝ **h** en x e y; ruido de `a` fijo (1e-2 de proceso, 1e-5 de velocidad, 1e-1 de medida) [Repo] `VD/tracker_propio.py:84-124` | `(x, y, w, h)`; ruido de x ∝ **w** y de y ∝ **h** [UL] `utils/kalman_filter.py:289-460` | Igual; el paper lo justifica empíricamente: +0.24 HOTA en MOT17-val (Tabla 1) [V] arXiv 2206.14651 §3.1 | **Probable, chico.** En vehículos vistos desde arriba, el aspecto cambia al girar (≈2 → ≈0.5). Con `a` casi congelado, el Kalman tarda en seguir el giro, y la caja predicha pierde IoU [Inferencia] |
| M2 | **Compensación de cámara** | H de 8 DoF del `Estabilizador` común; se aplica **antes** de predecir: centro con H exacta, velocidad y covarianza con `A = H[:2,:2]/H[2,2]`, altura con √\|det A\| [Repo] `VD/tracker_propio.py:99-110,227-234` | Similaridad de 4 DoF, aplicada **después** de predecir: `R8x8 = kron(I4, R)`, tamaños con \|R\|, traslación solo al centro [UL] `utils/stracks.py:145-180`; `byte_tracker.py:304-305,375-386` | Paper: "affine" y RANSAC; corrige media y covarianza (Ec. 7-8), incluidas las velocidades [V] §3.2. Código oficial: `estimateAffinePartial2D` (4 DoF) [V] `tracker/gmc.py` | **No.** Frame a frame difieren < 1 px (§3.4). Detalle: `A = H[:2,:2]/H[2,2]` es el jacobiano de H en el origen (esquina superior izquierda), no en el centro del track. Es un error de segundo orden, ≲0.1 % por frame [Inferencia] |
| M3 | **Activación de un track nuevo** | Tentativo hasta `hits ≥ min_hits = 4`. Mientras, solo se asocia con fuertes sobrantes (`IoU·conf ≥ 0.3`) y **muere al primer fallo** [Repo] `VD/tracker_propio.py:194-216` | Pasa a "activado" al **segundo** acierto consecutivo (`update` pone `is_activated=True`). Ya activado, puede perderse y recuperarse durante 30 frames [UL] `byte_tracker.py:111-112,155,462-488` | Igual en el oficial y en ByteTrack [V] `ifzhang/ByteTrack` `byte_tracker.py` | **Sí, sospechoso n.º 1.** Un vehículo chico (recall de 11 % a 74 % según tamaño, `detector-v2.md`) que falla una vez en sus primeros 4 frames muere en Homo-Sort y renace con otro ID. En BoT-SORT basta con 2 aciertos para quedar protegido por el buffer [Inferencia, con base en el código] |
| M4 | **Duplicados** | No hay deduplicación | `remove_duplicate_stracks`: si un track activo y uno perdido tienen IoU > 0.85, se queda el más antiguo [UL] `utils/stracks.py:50,109-142` | Igual (umbral 0.15 de distancia IoU) [V] ByteTrack/BoT-SORT oficiales | **Probable.** El problema histórico de Homo-Sort eran duplicados encima del mismo vehículo (`diagnostico-propio-kf.md` §1) [Inferencia] |
| M5 | **Ronda débil** | Entran todos los confirmados sin pareja, **incluidos los perdidos** (`miss > 0`), con IoU ≥ 0.5 [Repo] `VD/tracker_propio.py:195,202-206` | Solo los tracks en estado `Tracked` (no los perdidos), IoU ≥ 0.5 sin fusión [UL] `byte_tracker.py:448-452` | Igual [V] ByteTrack oficial; paper ByteTrack §3 | Posible. Revivir un perdido con una detección débil puede pegarlo a un vecino [Inferencia] |
| M6 | **Predicción durante la pérdida** | Las 4 velocidades siguen activas [Repo] `VD/tracker_propio.py:112-116` | Velocidades de tamaño (`vw`, `vh`) en 0 si el track no está `Tracked` [UL] `bot_sort.py:77-84,114-117` | Igual (en ByteTrack solo `vh`) [V] | Chico: evita que la caja crezca o se encoja sola en 1 s [Inferencia] |
| M7 | **Costo de asociación** | IoU de cajas **infladas 3 px**; ronda fuerte con `IoU·conf`; húngaro (`linear_sum_assignment`) [Repo] `VD/tracker_propio.py:237-255` | IoU sin inflar; `fuse_score` en las rondas fuerte y de no confirmados; `lapjv` [UL] `bot_sort.py:197-210`; `utils/matching.py` | Igual | No: H5 (quitar el inflado) no cambió nada en ajuste (`diagnostico-propio-kf.md` §6) |
| M8 | **Apariencia (ReID)** | No | **No** (apagado) | Opcional: `d̂cos = 0.5·dcos` si dcos < 0.25 y dIoU < 0.5; costo = min(dIoU, d̂cos) (Ec. 12-13) [V] §3.3. Aporta +0.06 HOTA y +0.54 IDF1 en MOT17-val (Tabla 1) [V] | **No**: no se usó |
| M9 | **Umbrales y buffer** | Comunes: 0.20 / 0.05, 1 s, `min_hits` 4 en la salida [Repo] `benchmark/v2.yaml` | Iguales | — | No |

**Lectura.** De las diferencias reales, las de más peso son de **gestión de tracks** (M3, M4, M5), no de modelo de
movimiento. Es la misma familia de problemas que ya dio la mejora más grande (H4: +4.3 AssA en ajuste,
`diagnostico-propio-kf.md` §6), y encaja con que Homo-Sort aún tenga 70 % más IDSW (506 contra 298) y más
fragmentación (3 634) que BoT-SORT con el mismo detector y casi el mismo DetA (33.2 contra 32.8). [Inferencia]

### 1.3 Lo que dice la literatura sobre cada palanca

| Palanca | Evidencia primaria | Ganancia reportada | Aplicabilidad a UAVDT |
|---|---|---|---|
| Estado `xywh` | BoT-SORT §3.1, Tabla 1 [V] | +0.24 HOTA, MOT17-val | Peatones casi siempre verticales; en vehículos que giran, probablemente más [Inferencia] |
| CMC | BoT-SORT Tabla 1 [V]: la mayor ganancia individual | +0.94 HOTA, +1.62 IDF1 | Homo-Sort ya la tiene (H) |
| ReID con compuerta IoU | BoT-SORT §3.3, Tabla 1 [V] | +0.06 HOTA, +0.54 IDF1 | Vehículos de < 32 px son el 75 % del test (`detector-v2.md`); un embedding de 16–32 px discrimina poco [Inferencia]. Además, el modelo pesa y no se usó en el BoT-SORT del benchmark |
| Débiles solo con IoU | ByteTrack §4.2, Tabla 1 [V] | IoU en la 2.ª ronda: ≈ +1 MOTA frente a ReID | Ya está en ambos |
| Ruido de medida ∝ (1 − conf) (NSA) | StrongSORT §III-B, Tabla I [V] | +0.4 HOTA, MOT17-val | Barato; con detecciones débiles de 0.05–0.20 debería ayudar [Inferencia] |
| Recuperación centrada en observaciones (ORU, OCR) | OC-SORT §3.2, §4.1-4.2 [V]: sin observaciones, la varianza del error de posición del KF crece como 2T²σ²; ORU re-actualiza el KF sobre una trayectoria virtual al reencontrar el track; OCR asocia con la última observación | Grande en DanceTrack; menor en MOT17 [V] | Relevante para huecos de ≤ 1 s con ego alto (§2.5) |
| Confianza en el estado y HMIoU | Hybrid-SORT [V] | En MOT17, HMIoU sobre ByteTrack da **−0.2** HOTA; TCM ayuda más en DanceTrack | Baja prioridad |
| CMC sobre OC-SORT | Deep OC-SORT §3.2 [V]: corrige posición y velocidad, **no** área ni aspecto, y lo aplica antes de extrapolar | Mejora MOT17-val y DanceTrack-val, no MOT20 (cámara fija) | Confirma que la forma de aplicar H en Homo-Sort es estándar |
| Homografía entre frames para UAV | HomView-MOT, arXiv 2403.10830 [V, solo resumen]: proyecta cajas a un plano común para un IoU "más físico"; VisDrone y UAVDT | No verificado (sin código público en la página) | Misma idea que Homo-Sort |
| Trackers UAV con código | AMOT (AAAI 2026, `ydhcg-BoBo/AMOT`, VisDrone, UAVDT, VT-MOT-UAV) [V: el repo existe]; UAVMOT (`LiuShuaiyr/UAVMOT`) [solo en búsqueda, NO VERIFICADO]; DroneMOT (ICRA 2024, arXiv 2407.09051) [V: resumen; sin código enlazado] | No verificados | Candidatos a baseline extra (abierta A6 de DECISIONS) |

### 1.4 ¿"Superar" es medible? Tamaño de efecto

Del bootstrap pareado ya reportado:

| Comparación | IC 95 % | Error estándar aprox. (½ ancho / 1.96) | Diferencia mínima detectable, α = 0.05, potencia 80 % (≈ 2.8 × EE) |
|---|---|---|---|
| Homo-Sort − BoT-SORT, HOTA, test (20 sec.) | [−1.1, +0.7] | 0.46 | **≈ 1.3 HOTA** |
| Homo-Sort − BoT-SORT, AssA, test | [−3.0, +0.5] | 0.89 | **≈ 2.5 AssA** |
| A4 − BoT-SORT, HOTA, ajuste (30 sec.) | [−1.0, +0.3] | 0.33 | **≈ 0.9 HOTA** |

El cálculo es la aproximación normal estándar aplicada a los IC del repo [Inferencia]. Consecuencias:

- **Hoy la diferencia es −0.2 HOTA.** Para "superar" de forma demostrable con 20 secuencias haría falta ganar ~1.3
  HOTA, más que todo lo que separa a los cuatro trackers (0.6). Con el detector, un cambio de resolución vale ~5. Ningún
  cambio de tracker de la tabla 1.3 promete eso por sí solo.
- **Objetivo realista y medible:** IDSW por debajo de BoT-SORT y AssA ≥ BoT-SORT en ajuste, con IC que no excluya la
  igualdad en HOTA. Después, una medición limpia en otro test (VisDrone-MOT, D37, D39.7).
- **El ajuste ya no está virgen**: se usó para D32, D36, D37 y D38. Para no sobreajustarlo, conviene fijar antes de
  tocar nada una partición interna **de antemano** (por ejemplo 20 secuencias de desarrollo y 10 de validación,
  estratificadas por grupo de vuelo) y decidir solo con la de validación [Inferencia; misma lógica que D29/D36.1].

### 1.5 Cambios propuestos, por impacto esperado y costo

| # | Cambio | Costo | Impacto esperado | Evidencia | Cómo medirlo en ajuste |
|---|---|---|---|---|---|
| C1 | **Activación a 2 aciertos, salida a 4.** El track queda "activado" (protegido por el buffer de 1 s) desde su 2.º acierto consecutivo; solo se **emite** desde `min_hits = 4` (D6 y la salida no cambian) | ~15 líneas en `seguir` | Alto: menos renacimientos de vehículos chicos, menos Frag e IDs emitidos | [UL] `byte_tracker.py:111-112,155,462-488`; M3 | IDSW, Frag, `ids_emitidos`, AssA, IDF1; estratificar por tamaño (< 16, 16–32 px) |
| C2 | **Deduplicar activos contra perdidos** (IoU > 0.85, gana el más antiguo) | ~20 líneas | Medio: ataca el patrón de duplicados de la v1 | [UL] `utils/stracks.py:109-142`; M4 | IDSW "de ida y vuelta" (el diagnóstico de `diagnostico-propio-kf.md` §1) |
| C3 | **Ronda débil solo para tracks con `miss == 0`** | 1 línea | Bajo–medio | [UL] `byte_tracker.py:448`; M5 | IDSW; ablación individual |
| C4 | **`vw`, `vh` en 0 durante la pérdida** | 2 líneas | Bajo | [UL] `bot_sort.py:77-84`; M6 | AssA en el tramo de ego alto (huecos largos) |
| C5 | **Kalman `xywh`** con los ruidos por defecto de BoT-SORT (σp = 1/20, σv = 1/160, ∝ w o h). No es "ajustar ruidos" (D16): se adopta el modelo publicado tal cual | ~40 líneas; `estabilizar` igual (w y h escalan con s) | Bajo–medio | [V] BoT-SORT §3.1; [UL] `utils/kalman_filter.py:289-460` | AssA; estratificar tracks con giro (cambio de aspecto > 50 % en 1 s) |
| C6 | **NSA:** R × (1 − conf) | 3 líneas | Bajo | [V] StrongSORT §III-B (+0.4 HOTA) | HOTA y LocA |
| C7 | **ORU/OCR de OC-SORT**: al reencontrar un perdido, re-actualizar el KF sobre la trayectoria virtual (en coordenadas estabilizadas con H); 2.ª pasada con la última observación warpeada por H | Medio (~80 líneas) | Medio en ego alto, donde hay huecos de detección | [V] OC-SORT §3.2, §4.1-4.2 | AssA por tramo de ego; ΔAssA pareado de P1 en ajuste |
| C8 | Jacobiano local de H en el centro del track (en vez de `H[:2,:2]/H[2,2]`) | 5 líneas | Muy bajo | M2 | Solo como corrección; no se espera señal |
| C9 | ReID ligero | Alto (modelo, GPU, latencia) | Incierto para vehículos de < 32 px | [V] BoT-SORT +0.06 HOTA; ByteTrack §4.2 | Solo si C1–C7 no cierran la brecha. Para ser justo, comparar contra BoT-SORT **con** ReID |

**Orden de experimento sugerido:** C1 → C2 → C3 → C4, **uno por uno y acumulados**. La lección de D36 fue que los
cambios interactúan (H3 empeora sin H4 y mejora con H4). Después C5, C6 y C7. La regla de elección se fija antes de
correr, como D36.1.

---

## 2. ¿Activar la agnosticidad (Propuestas) ayudaría con ego alto?

### 2.1 Qué hace el módulo, en el código

| Paso | Qué hace | Dónde |
|---|---|---|
| Brecha | Resta el frame actual y el de `gap = max(2, round(0.15·fps))` = **5 frames** antes, alineado con el producto de las 5 H | [Repo] `VD/comun.py:195,223-228` |
| Apagado 1 | No propone nada si **alguna** de las 5 H falló (`not all(self.oks)`) ni durante los 5 frames siguientes a una falla | `VD/comun.py:221` |
| Apagado 2 | Si la diferencia media en la zona válida supera `max_residual = 3.5` niveles de gris, "la alineación falló" y no propone | `VD/comun.py:84,231-232` |
| Máscara | Umbral 25, apertura 2×2, dilatación 3×3, componentes conectadas | `VD/comun.py:233-236` |
| Filtros | Área 25–6000 px, borde 15 px, proporción ≤ 5, coherencia del tensor de estructura ≤ 0.80 (líneas y cables fuera) | `VD/comun.py:239-253` |
| Memoria | Descarta las que caen ≥ `proposal_overlap` **= 0.2** de su área (no 0.5) sobre una detección de los últimos **0.5 s** (warpeada con H), y las que tocan una detección actual (IoU con +2 px ≥ 0.1) | `VD/comun.py:86-87,203-214,256-265` |
| Salida | Clase **−1**, conf **0.5**: como 0.5 ≥ `conf_high` 0.20, es una detección **fuerte** que puede continuar tracks y **crear** tracks nuevos | `VD/comun.py:85,253`; `VD/tracker_propio.py:192,222` |
| Común a todos | Las Propuestas viven en `EntradaDetecciones`, la **misma** entrada para los 4 trackers. Activarlas no es una mejora exclusiva de Homo-Sort | `VD/comun.py:268-300`; `VD/tracker_botsort.py:70` |
| Apagado en el benchmark | `use_proposals=False` (D4: serían FP con clases conocidas) | DECISIONS D4 |

### 2.2 Por qué no sirve justo donde se necesita

1. **Se apaga con ego alto.** Con ego alto, la imagen alineada de hace 5 frames se parece menos a la actual: hay
   desenfoque distinto, interpolación del warp, más área sin datos y, en oblicuas, paralaje de edificios y árboles que
   la H del suelo no alinea. Todo eso sube el residual medio y dispara el apagado 2. La H también falla más seguido
   (apagado 1), y cada falla bloquea 5 frames. **El chequeo protege contra FP masivos, pero por diseño desactiva el
   módulo en el régimen de P1.** [Repo]+[Inferencia]. *No está medido cuántos frames de ego alto quedan sin
   propuestas; es lo primero que hay que medir (E2.1).*
2. **No cubre el "parpadeo" del detector.** Si el vehículo se detectó en los últimos 0.5 s, la memoria suprime su
   propuesta mientras siga dentro de su caja vieja (warpeada). Un vehículo de 20 px a 30 km/h (≈ 8 m/s) en una toma
   oblicua alta recorre del orden de unos pocos px por frame. Durante buena parte del hueco, su estela cae sobre la caja
   recordada. [Repo]+[Inferencia]
3. **Solo ve lo que se mueve respecto al suelo.** Los vehículos detenidos (semáforo, estacionados) nunca generan
   propuesta, y en UAVDT son una fracción grande del GT (por eso existe P2). [Repo]
4. **Las cajas son estelas, no vehículos.** La diferencia t contra t−5 marca la unión de la posición vieja y la nueva
   (o dos manchas, el borde delantero y el trasero). Con la dilatación, la caja sale corrida y alargada en la dirección
   del movimiento. HOTA promedia 19 umbrales de IoU (0.05–0.95), así que una caja así aporta poco aunque "acierte".
   [Inferencia]
5. **Latencia.** Un vehículo que solo ven las Propuestas necesita la brecha (5 frames), luego `min_hits = 4`
   aciertos seguidos de propuesta, y en Homo-Sort muere como tentativo al primer fallo. Son ≥ 9 frames (0.3 s) antes de
   emitir nada, y solo si la propuesta se repite sin huecos. [Repo] `VD/tracker_propio.py:194-216`
6. **FP y DetPr.** El GT de UAVDT solo tiene vehículos (D7). Peatones, bicicletas, sombras móviles, follaje y bordes de
   paralaje que pasen los filtros salen como tracks confirmados. La salida (D6) no consulta al decisor de movimiento,
   así que no los filtra. Cada FP baja DetPr y, por la media geométrica, HOTA. Las regiones ignoradas (D8) absorben solo
   parte. [Repo]+[Inferencia]
7. **"Mantener la clase" no se puede medir aquí.** Una propuesta no vota (`VD/comun.py:336-338` exige `det[5] ≥ 0`).
   Si continúa un track que ya tenía clase, el track conserva la clase votada antes (`cls_min_hits = 3`,
   `VD/comun.py:340-346`). Un track nacido solo de propuestas sale como "desconocido" (−1). Pero la evaluación de UAVDT
   fusiona todas las clases en `vehicle` y no mira la clase predicha (D7), así que no existe una métrica de "seguimiento
   de clase". Lo único medible es si se mantiene **la identidad** (AssA, IDF1, IDSW). [Repo]

### 2.3 Cuándo sí podría ayudar

[Inferencia, a comprobar con E2]

- Ego **medio**, no alto: la H es confiable y el residual queda bajo 3.5.
- Tomas **cenitales o altas** sobre suelo plano, sin paralaje.
- Vehículos **en movimiento** que el detector **nunca** ve, o que pierde por más de 0.5 s (los más chicos: recall de
  11 % para < 16 px a 640). Pero ahí el detector a 1024 ya los recupera (42 %) a un costo mucho menor en FP.
- En el sistema real (VIGIA), para objetos **fuera de las clases del detector**, que fue su propósito original. No
  para tapar huecos de vehículos.

### 2.4 Respuesta

**No para el benchmark de UAVDT, y no como solución a los huecos del detector con ego alto.** Su chequeo de residual
lo apaga en ese régimen, la memoria de 0.5 s lo calla durante los parpadeos cortos, y fuera de eso agrega FP que el GT
penaliza. Solo podría sumar en ego medio, sobre vehículos en movimiento que el detector no ve nunca, y aun así compite
con una solución más barata y ya medida: la resolución del detector.

### 2.5 Alternativas de la literatura para cubrir huecos de detección

| Alternativa | Qué hace | Estado en Homo-Sort | Evidencia | Valor esperado |
|---|---|---|---|---|
| Predicción Kalman + compensación durante la pérdida | El track sigue 1 s con su predicción estabilizada | **Ya está** (`warp` + `estabilizar` + `predecir` para todo track, también con `miss > 0`) [Repo] `VD/tracker_propio.py:227-234` | BoT-SORT §3.2: corregir velocidades es "essential" con cámara rápida [V] | Base |
| Buffer de tracks perdidos | Mantenerlos más tiempo | 1 s, común a todos (D4) | ByteTrack: 30 frames [V] §4.1 | Alargarlo rompe la paridad; probarlo para todos a la vez |
| Re-actualización centrada en observaciones (ORU) y OCR | Corrige la deriva del KF tras el hueco; reasocia con la última observación | No | OC-SORT §3.2, §4.1-4.2 [V] | Medio (C7) |
| **Detección guiada por el track** | Recortar alrededor de la caja predicha (con margen ∝ incertidumbre) y correr el detector en el recorte a **más resolución** o con umbral más bajo | No | Idea de ByteTrack: las detecciones débiles suelen ser objetos ocluidos o borrosos [V] §1. El +5 HOTA de 1024 (`detector-v2.md`) muestra que la resolución recupera chicos [Repo] | **El de mayor potencial**: ataca la causa (DetA cae 13 puntos con ego alto, `informe-benchmark.md` §4.6), sin FP de fondo, porque solo mira donde hay un track [Inferencia] |
| Umbral local más bajo | Aceptar detecciones de 0.02–0.05 solo dentro de la compuerta de un track vivo | No (piso de caché 0.05, D2) | ByteTrack [V] | Bajo costo si se rehace la caché con conf menor |
| Interpolación fuera de línea (GSI, lineal) | Rellenar huecos al final | No aplica a tiempo real (D6) | StrongSORT §IV-B [V] | Solo para análisis fuera de línea |

### 2.6 Cómo probarlo en ajuste (sin test)

Ver E2.1–E2.4 en "Propuestas de experimento".

---

## 3. GMC 2×3 (BoT-SORT) contra homografía 3×3 (Homo-Sort)

### 3.1 Grados de libertad y qué movimiento modela cada uno

| Modelo | DoF | Forma | Qué modela | Función OpenCV |
|---|---|---|---|---|
| Traslación | 2 | `[I \| t]` | Paneo puro, cámara cenital, sin giro ni zoom | `findTransformECC` con `MOTION_TRANSLATION` |
| Euclídea | 3 | `[R \| t]` | + giro sobre el eje óptico (guiñada en cenital) | `MOTION_EUCLIDEAN` (el GMC "ecc" de BoT-SORT) [V] |
| **Similaridad / "afín parcial"** | **4** | `[s·R \| t]` | + cambio de altura o zoom (escala uniforme) | **`estimateAffinePartial2D`**: "4 degrees of freedom limited to combinations of translation, rotation, and uniform scaling" [V] `calib3d.hpp` |
| Afín | 6 | `[A \| t]` | + cizalla y escala distinta en x e y: plano lejano visto oblicuo (aproximación de perspectiva débil) | `estimateAffine2D` [V] |
| **Homografía** | **8** | 3×3, `h33 = 1` | Plano visto en perspectiva desde cualquier pose, o cámara que solo rota (plano en el infinito) | **`findHomography`** [V] `calib3d.hpp`; tutorial de homografía de OpenCV [V] |

**Cámara de dron alta y casi cenital.** El suelo es casi paralelo al sensor: los términos de perspectiva (h31, h32)
son ≈ 0 y una similaridad basta. **Oblicua baja:** el suelo se aleja con la profundidad. Al avanzar o girar la
cámara, lo cercano se desplaza más que lo lejano, y eso solo lo modela la H. **Paralaje:** la H supone **un plano
dominante**. Lo que sobresale (edificios, árboles, postes) no cumple ese modelo, ni con H ni con similaridad; RANSAC lo
trata como outlier si es minoría. [Inferencia de geometría estándar; la base es el tutorial de OpenCV, que da
`H = R − t·nᵀ/d` para un plano con normal n a distancia d, y el caso de cámara que rota como plano en el infinito [V]]

### 3.2 Qué hace BoT-SORT en el código (no en el paper)

| | Paper (arXiv 2206.14651 §3.2) [V] | Código oficial `NirAharon/BoT-SORT/tracker/gmc.py` [V] | Ultralytics 8.4.192 `UL/utils/gmc.py` [UL] |
|---|---|---|---|
| Modelo | "affine", 2×3, RANSAC; no dice cuántos DoF | `estimateAffinePartial2D` (4 DoF) en ORB, SIFT y sparseOptFlow; ECC con `MOTION_EUCLIDEAN` (3 DoF) | Igual (líneas 269, 332; ECC en 74) |
| Puntos | Good Features to Track + flujo óptico disperso | sparseOptFlow: `maxCorners=1000`, `minDistance=1` | sparseOptFlow: **`maxCorners=400`**, `minDistance=0` (líneas 78-85) |
| Flujo | Rechazo local por traslación | `calcOpticalFlowPyrLK` con los parámetros por defecto (21×21, 3 niveles) | Igual (línea 323) |
| Resolución | No lo dice | `downscale=2` por defecto | `downscale=2` (línea 45) |
| ¿Enmascara detecciones? | Dice que las combina con las detecciones | **Solo ORB y SIFT**; sparseOptFlow usa `mask=None` | Igual (líneas 197-201 contra 313) |
| Cómo transforma la caja | Media `M̃x + T̃`, covarianza `M̃PM̃ᵀ`, incluidas velocidades (Ec. 6-8) | `R8x8 = kron(I4, R)`: centro, tamaño y velocidades con R; traslación solo al centro | `R8x8` con **\|R\|** en el bloque de tamaño, para que w y h no cambien de signo (línea 170) |
| Orden | Corrige y luego actualiza el KF (Ec. 9) | Predice el KF y luego aplica el GMC | Igual: `multi_predict` y luego `_pre_first_associate` (`UL/byte_tracker.py:304-305`) |
| Costo | "can be time-consuming" con imágenes grandes, pero "negligible" frente al detector; sugiere multihilo [V] §4.4 | — | — |

**Transformación de la caja:** BoT-SORT transforma **solo centro y escala** (w y h con la misma matriz), no las
esquinas. Homo-Sort aplica H exacta al centro y la parte lineal a la velocidad y la altura (`VD/tracker_propio.py:99-110`).
`Track.warp` sí warpea las **esquinas** de la caja guardada (`VD/comun.py:348-357`), pero esa caja se reemplaza por la
del Kalman antes de asociar (`VD/tracker_propio.py:234`). En la práctica, ambos hacen centro + escala. [Repo]+[UL]

### 3.3 Cómo estima y aplica H Homo-Sort

| Paso | Detalle | Dónde |
|---|---|---|
| Imagen | Gris del frame de trabajo a **960 px** con `GaussianBlur 3×3` | [Repo] `VD/comun.py:125-128` |
| Puntos | Rejilla **4×3**; en cada celda `goodFeaturesToTrack(…, 150, 0.01, 8)`: hasta **1 800** puntos, recalculados **cada frame** sobre el frame anterior | `VD/comun.py:154-165,172` |
| Flujo | `calcOpticalFlowPyrLK`, ventana 21×21, `maxLevel=3` | `VD/comun.py:174` |
| Ajuste | `findHomography(RANSAC, 1.5 px)`; maxIters 2000 y confianza 0.995 por defecto [V] `calib3d.hpp` | `VD/comun.py:177` |
| Aceptación | ≥ 30 inliers; si no, `H = I` y `ok = False` | `VD/comun.py:43,178-179` |
| No enmascara | Las cajas no se excluyen de la estimación (la H de referencia D10 sí las excluye) | `VD/comun.py:154-165`; D10 |
| Uso en el Kalman | `estabilizar` (centro con H, velocidad y covarianza con A, altura con √\|det A\|), **antes** de `predecir` | `VD/tracker_propio.py:99-110,227-234` |
| Uso en historial y decisor | `Track.warp` re-proyecta historial y flujo del suelo | `VD/comun.py:348-357` |
| "Homografía acumulada" | Solo en Propuestas: producto de las H de la brecha | `VD/comun.py:223-225` |

Nota: el `Estabilizador` es **común a los 4 trackers**, porque el decisor de movimiento (P2) lo necesita
(`VD/tracker_botsort.py:68`). BoT-SORT lo calcula *además* de su GMC.

### 3.4 ¿Importan los 8 DoF en UAVDT? [Medido]

Con la H de referencia de D10 (SIFT a 1920 px, MAGSAC, ida y vuelta ≤ 1 px; `benchmark/cache/ego/*.csv`) se tomó cada
H frame a frame y su composición en 30 frames (1 s = `max_miss_sec`) de las **30 secuencias de ajuste**. A cada una se
le ajustó la mejor similaridad (4 DoF) y la mejor afín (6 DoF) sobre una rejilla de 17×9 puntos. Se reporta el
**residuo máximo** en la imagen, en px a 960 (cota inferior del error de modelo: ajuste exacto, sin ruido de puntos).

| Grupo | ego mediano (px/frame) | Rotación p90 (°/frame) | \|escala−1\| p90 | Similaridad, 1 frame | Afín, 1 frame | Similaridad, 1 s | Afín, 1 s |
|---|---|---|---|---|---|---|---|
| Cenital | 0.45 | 0.19 | 0.001 | 0.26 | 0.23 | 2.2 | 1.8 |
| Oblicua alta | 1.19 | 0.03 | 0.003 | 1.19 | 1.01 | **40.9** | 36.6 |
| Oblicua baja | 0.35 | 0.01 | 0.001 | 0.39 | 0.30 | 13.9 | 7.4 |
| **Las 30** (mediana; p75; máx.) | | | | 0.53; 1.43; 3.99 | 0.41; 1.27; 3.95 | 15.2; 47.4; 219 | 11.3; 47.1; 204 |

Lectura:

- **Frame a frame, la similaridad basta en UAVDT:** el error de modelo (≤ 1 px típico, en la esquina más alejada) es
  del orden del ruido de posición del Kalman (σ = h/20 ≈ 1 px para un vehículo de 20 px). Es coherente con el empate
  Homo-Sort ≈ BoT-SORT en tracks con detección. [Medido]+[Inferencia]
- **En horizontes de 1 s, la perspectiva sí importa**, sobre todo en oblicuas altas (41 px). Lo usan: un track
  perdido que se predice 30 frames, la ventana de 1 s del decisor y la brecha de 0.15 s de las Propuestas. Ahí la H
  tiene ventaja teórica. En la práctica, BoT-SORT re-estima cada frame y su error se acumula de forma parecida a la
  composición medida. [Inferencia]
- En UAVDT casi no hay giro ni zoom: el movimiento es traslación más cambio de perspectiva. La afín (6 DoF) apenas
  mejora a la similaridad. [Medido]

### 3.5 ¿De dónde viene el costo? [Medido]

**Tiempos del laboratorio, v2** (mediana por frame de los `*_tiempos.csv` de `benchmark/runs/v2/`, 16 539 frames,
Linux; `benchmark/correr.py:125`):

| Tracker | total | escala | **estabilización (H común)** | tracking | movimiento |
|---|---|---|---|---|---|
| Homo-Sort | 18.5 | 3.4 | **13.3** | 1.0 | 1.1 |
| ByteTrack | 18.5 | 3.4 | 13.3 | 1.1 | 1.0 |
| BoT-SORT | 21.9 | 3.4 | 13.3 | **4.6** (incluye su GMC) | 1.1 |
| UCMC | 18.7 | 3.4 | 13.3 | 1.0 | 1.2 |

→ La H común es el **72 %** del tiempo de todos. El GMC de BoT-SORT agrega ~3.5 ms encima.

**Micro-medición en la Mac** (199 pares de frames, 1 hilo de OpenCV, imagen de trabajo de 960 px, secuencias de
ajuste; mismas funciones que el código; mediana en ms):

| Paso | M0101 (oblicua alta) | M0202 (oblicua baja) | M0210 (cenital) |
|---|---|---|---|
| **H de Homo-Sort completa** (`Estabilizador.paso`) | 9.08 | 5.66 | 9.57 |
| └ `goodFeaturesToTrack` (12 celdas × 150) | 2.52 | 1.86 | 2.72 |
| └ `calcOpticalFlowPyrLK` (21×21, 3 niveles) | **6.26** | **3.45** | **6.39** |
| └ `findHomography` RANSAC (8 DoF) | **0.44** | **0.32** | **0.44** |
| └ `estimateAffinePartial2D` RANSAC (4 DoF), mismos puntos | **0.17** | **0.08** | **0.17** |
| GMC de Ultralytics (sparseOptFlow, 400 puntos, 480 px) | 2.13 | 2.07 | 2.22 |
| H de Homo-Sort a 480 px | 3.55 | 2.38 | 4.14 |
| Diferencia máxima H contra similaridad en la rejilla (mediana / p90, px) | 0.32 / 0.72 | 0.33 / 1.29 | 0.19 / 0.39 |

**Conclusión:** el costo viene de la **estimación** (cuántos puntos, a qué resolución, con cuántos niveles de
pirámide), no del tamaño de la matriz. Cambiar H por similaridad ahorra ~0.3 ms de ~9. El flujo óptico es ~65 % y la
búsqueda de puntos ~27 %. El GMC de BoT-SORT es barato porque trabaja a la mitad de resolución con 400 puntos. **A
igual resolución y número de puntos, H y similaridad cuestan casi lo mismo.** [Medido]

Variantes más baratas de la misma H (Mac, mismas condiciones; "Δ" = mediana de la diferencia máxima en la rejilla
contra la H base, px a 960; **no es exactitud contra la verdad**, ver E3.1):

| Variante | M0101 ms | Δ px | M0202 ms | Δ px |
|---|---|---|---|---|
| Base (150 por celda, 21×21, 3 niveles) | 9.32 | — | 5.76 | — |
| 40 por celda | 4.41 | 0.13 | 4.15 | 0.25 |
| 150 por celda, 15×15, 2 niveles | 5.96 | 0.08 | 3.91 | 0.26 |
| 40 por celda, 15×15, 2 niveles | 3.50 | 0.14 | 3.15 | 0.32 |
| Reutilizar los inliers del frame anterior (redetectar solo si quedan < 50 %) | 4.98 | 0.12 | 5.85 | 0.00 |

Los scripts de medición son desechables y no se versionaron. Para repetirlo: cronometrar `Estabilizador.paso` y cada
llamada de OpenCV por separado con `time.perf_counter`, con `cv2.setNumThreads(1)` y `cv2.setRNGSeed(0)`, sobre las
secuencias de ajuste de `datos/UAVDT/UAV-benchmark-M/`. El residuo de §3.4 sale de `benchmark/cache/ego/*.csv`
ajustando `estimateAffinePartial2D` y `estimateAffine2D` (LMEDS) sobre la rejilla transformada.

### 3.6 Formas de aligerarla sin perder potencia

| # | Técnica | Ahorro medido o esperado | Riesgo | Fuente |
|---|---|---|---|---|
| L1 | **Menos puntos** (40 por celda en vez de 150) | −50 % en M0101 [Medido] | Menos inliers en escenas sin textura (agua, asfalto liso): vigilar `min_inliers` | `goodFeaturesToTrack` |
| L2 | **Reutilizar puntos**: seguir los inliers con LK y redetectar solo cuando se pierden | −45 % en M0101; nada en M0202 [Medido] | Los puntos se concentran en una zona; mantener la rejilla al redetectar | — |
| L3 | **Mitad de resolución** (480) para la H, escalando la traslación (como el GMC) | −60 % [Medido] | Pierde precisión subpíxel; con vehículos de < 16 px, medir el error contra D10 antes | [UL] `utils/gmc.py:338-340` |
| L4 | **Pirámide más corta** (15×15, 2 niveles) | −35 % [Medido] | Con desplazamientos grandes (giro rápido del DJI), LK pierde puntos. **Se compensa con L7** (flujo inicial de la telemetría) | `calcOpticalFlowPyrLK`: `maxLevel`, `OPTFLOW_USE_INITIAL_FLOW` [V] `tracking.hpp` |
| L5 | **Reusar la pirámide** del frame (`buildOpticalFlowPyramid`) para el frame siguiente | Evita reconstruir la pirámide del frame anterior [Inferencia] | — | [V] `tracking.hpp` |
| L6 | **Enmascarar detecciones** al buscar puntos | No ahorra; mejora la robustez en tráfico denso (lo que hacen ORB y SIFT de BoT-SORT y la H de referencia D10) | — | [V] `gmc.py` oficial; D10 |
| L7 | **Estimar cada N frames e interpolar**, o estimar siempre pero solo refinar | ÷N en la estimación [Inferencia] | Las H del frame intermedio son aproximadas; con ego alto el error crece. Mejor con telemetría (§3.7) | — |
| L8 | **Elegir el modelo según la toma**: similaridad en cenital o alta (residuo ≤ 0.3 px por frame, §3.4); H en oblicua | Ahorra ~0.3 ms por frame: casi nada [Medido] | No vale la complejidad; el ahorro está en L1–L4 | §3.4–3.5 |
| L9 | **USAC** (`USAC_MAGSAC`, `USAC_FAST`) en vez de RANSAC | Más preciso o más rápido según el modo [Inferencia] | — | `UsacParams` en [V] `calib3d.hpp` |
| L10 | **Una sola H para todo el pipeline:** en un sistema real con Homo-Sort, la H del tracker y la del decisor son la misma (ya lo son). No duplicar con un GMC | Evita los ~3.5 ms que hoy suma BoT-SORT | — | [Repo] §3.3 |

### 3.7 Telemetría del DJI: predecir H en vez de buscarla

**Modelo.** Para un plano con normal **n** y distancia **d** en la cámara 1, con rotación **R** y traslación **t**
entre poses, la homografía euclídea es `H = R − t·nᵀ/d`, y la de píxeles es `G ∝ K·H·K⁻¹` [V] tutorial de homografía
de OpenCV (Demo 3). Si la cámara solo rota, `G = K·R·K⁻¹` (plano en el infinito) [V] (Demo 5).

| Dato | De dónde sale en el DJI | Qué aporta a G |
|---|---|---|
| R entre frames | Actitud del gimbal (pitch, yaw, roll) + guiñada del dron | La parte que más mueve la imagen en un giro: `K·R·K⁻¹` |
| t | Diferencia de posición (GPS/RTK, velocidad) entre frames | Traslación del suelo, escalada por 1/d |
| n, d | Inclinación del gimbal + altitud sobre el suelo: d = altura·cos(inclinación) en suelo plano | La perspectiva (h31, h32). Es lo que distingue cenital de oblicua |
| K | Ficha de la cámara o calibración (hfov, A7 de DECISIONS) | Pasa de metros a píxeles |

[Geometría: [V] tutorial de OpenCV. Disponibilidad y frecuencia de los datos en cada modelo DJI: **NO VERIFICADO**;
el caso de uso del proyecto dice que habrá telemetría completa]

**Tres formas de usarla, de menos a más ambiciosa:**

1. **Inicializar el flujo óptico** con `OPTFLOW_USE_INITIAL_FLOW`: cada punto se predice con G_telemetría y LK
   solo refina. Permite 1–2 niveles de pirámide (L4) sin perder puntos en giros rápidos. [V] `tracking.hpp` documenta
   el flag. Ganancia: [Inferencia]
2. **Inicializar ECC o validar RANSAC**: `findTransformECC` admite `MOTION_HOMOGRAPHY` y pide "an initial
   transformation that roughly aligns the images" cuando hay desplazamientos fuertes [V] `tracking.hpp`. También se
   puede rechazar una H de imagen que difiera mucho de la predicha, en vez de caer a `H = I`
   (`VD/comun.py:171-181`). [Inferencia]
3. **Fusión**: G_telemetría como predicción a alta frecuencia y H de imagen cada N frames como corrección. Esto
   **atiende el régimen donde la imagen falla** (desenfoque con ego alto), que es justo donde hoy se apagan la H y las
   Propuestas. Es la versión con imagen de lo que UCMC hace con la cámara fija por secuencia (arXiv 2312.08952 §1:
   misma compensación para toda la secuencia [V]). [Inferencia]

**Riesgos** [Inferencia]: sincronización entre video y telemetría (decenas de ms bastan para desalinear con giro
rápido), latencia y frecuencia del registro, suelo no plano (pendientes, edificios), error de altitud
(barométrica contra AGL) y distorsión de lente. **Cómo medirlo:** sin vuelos propios no se puede en UAVDT (no trae
telemetría). Con el primer vuelo: comparar G_telemetría contra la H de imagen de referencia (estilo D10) en px a 960, por
segmento de ego, y medir el ahorro de tiempo de L4 con flujo inicial.

---

## 4. Propuestas de experimento (solo ajuste)

Reglas comunes: test de UAVDT cerrado (D39.7). Solo las 30 secuencias de ajuste, con las mismas detecciones (yolo8x a
640). Regla de elección escrita **antes** de correr, como D36.1. Bootstrap pareado por secuencia (D28) y una partición
interna dev/val fijada de antemano (§1.4).

### E1 · Homo-Sort contra BoT-SORT (pregunta 1)

| # | Experimento | Variantes | Métrica principal | Criterio sugerido |
|---|---|---|---|---|
| E1.1 | Gestión de tracks, uno por uno y acumulado | A4 (control, idéntico byte a byte a `runs/diag_v2b`), A4+C1, A4+C1+C2, A4+C1+C2+C3, A4+C1+C2+C3+C4 | AssA, IDSW, IDF1, Frag | Mayor AssA; HOTA no peor que A4 con IC |
| E1.2 | Estado del Kalman | Mejor de E1.1 ± C5 (`xywh`) ± C6 (NSA) | AssA; LocA | Igual |
| E1.3 | Recuperación OC-SORT | Mejor de E1.2 ± C7 | AssA por tramo de ego; ΔAssA pareado (P1) | Igual |
| E1.4 | Referencia | BoT-SORT con `with_reid` en False y en True | AssA | Solo informativo: dice cuánto vale la apariencia en vehículos chicos |
| E1.5 | Paridad de fps | Corregir el `track_buffer` del adaptador (§1.1) y comprobar que a 30 fps la salida de BoT-SORT es idéntica byte a byte | Igualdad de archivos | Debe ser idéntica |

**Tamaño de efecto:** con 30 secuencias se detecta ~0.9 HOTA o ~1.5–2 AssA. Si E1.1–E1.3 no superan eso, se reporta
"empate" y se pasa a la medición limpia en VisDrone-MOT.

### E2 · Propuestas con ego alto (pregunta 2)

| # | Experimento | Qué mide | Sin tracker | Cómo |
|---|---|---|---|---|
| E2.1 | **Cobertura del módulo** | % de frames, por tramo de ego (D32.3), con propuestas apagadas por H fallida (`VD/comun.py:221`) o por residual (`VD/comun.py:231`) | Sí | Instrumentar `Propuestas._cambios` para registrar el residual y el motivo del apagado. Histograma de residual por tramo |
| E2.2 | **Calidad de las propuestas como detector** | DetPr y DetRe de las propuestas solas contra el GT de ajuste, por tramo y por tamaño; LocA (forma de la estela) | Sí | Volcar las propuestas a la caché como si fueran un detector y evaluar con `evaluar.py` |
| E2.3 | **Complemento real** | De los GT que el detector **no** ve (FN a IoU 0.5), qué fracción cubre una propuesta, por tramo de ego y por estado (en movimiento o quieto, D34) | Sí | Cruce de FN del detector contra propuestas |
| E2.4 | Efecto en el tracking | Homo-Sort A4 con `use_proposals` False y True (y lo mismo para BoT-SORT, porque la entrada es común) | — | HOTA, DetA, **DetPr**, AssA por tramo. Hipótesis a refutar: "sube AssA en ego alto sin bajar HOTA" |

**Si E2.1 muestra que en el tramo alto las propuestas están apagadas la mayor parte del tiempo, E2.4 no hace falta.**

### E2b · Alternativa: detección guiada por el track

| # | Experimento | Cómo | Métrica |
|---|---|---|---|
| E2b.1 | Cota superior barata | Combinar las detecciones de 640 con las de 1024 (ya cacheadas en `detecciones/yolo8x_1024`) **solo dentro de la compuerta de tracks vivos sin detección** | DetA, AssA y Frag por tramo de ego, contra A4 |
| E2b.2 | Versión real | Recorte de la caja predicha con margen ∝ √P, detector a la resolución nativa en el recorte | Lo mismo + ms/frame |

### E3 · Costo y precisión de la H (pregunta 3)

| # | Experimento | Cómo | Métrica |
|---|---|---|---|
| E3.1 | **Exactitud contra la referencia** | Para cada variante (L1–L4, L6, similaridad en vez de H), error contra la H de D10 (`benchmark/cache/ego`) por grupo de vuelo y tramo de ego | Error máximo y mediano en la rejilla, px a 960; % de frames con `ok=False` |
| E3.2 | Costo | Mismo cronometraje que §3.5, en la máquina objetivo (laboratorio o la computadora de a bordo) con los hilos reales | ms/frame por paso |
| E3.3 | Efecto en el tracking | Homo-Sort con la variante más barata cuyo error de E3.1 no supere el de la base + 0.5 px | HOTA/AssA no peores con IC; ms/frame |
| E3.4 | Telemetría | Pendiente de un vuelo propio con registro de vuelo (UAVDT no trae telemetría) | Error de G_telemetría contra la H de imagen; puntos perdidos por LK con y sin flujo inicial |

---

## 5. Afirmaciones que quedan como inferencia

- Que M3 (activación a 4 aciertos) y M4 (sin deduplicación) expliquen la mayor parte de la brecha de IDSW con BoT-SORT.
  Está en el código, pero su peso no está medido (E1.1).
- Que el estado `xywh` ayude más con vehículos que giran que con peatones.
- Que un ReID dé poco con vehículos de < 32 px.
- Que el residual > 3.5 apague las Propuestas sobre todo con ego alto (mecanismo claro en el código; frecuencia no
  medida, E2.1), y que la memoria de 0.5 s suprima la mayoría de los parpadeos cortos.
- La forma de "estela" de las cajas de propuesta y su efecto en HOTA.
- Que la detección guiada por el track sea la alternativa de mayor potencial.
- Las ganancias de L5, L7 y L9, y todo lo de la telemetría (§3.7) salvo la fórmula de la homografía. Tampoco se
  verificaron la frecuencia ni la sincronización de la telemetría DJI.
- El cálculo de la diferencia mínima detectable (§1.4): es la aproximación normal sobre los IC ya reportados, no un
  análisis de potencia formal.
- Las mediciones [Medido] de la Mac son de 3 secuencias de ajuste y un hilo: sirven para comparar pasos entre sí, no
  como tiempos absolutos del sistema real.

---

## 6. Fuentes

**Papers (primarias)**

- BoT-SORT: Aharon, Orfaig, Bobrovsky, arXiv 2206.14651 — https://arxiv.org/abs/2206.14651 · texto leído en
  https://ar5iv.labs.arxiv.org/html/2206.14651 (§3.1 Kalman, §3.2 CMC, §3.3 IoU-ReID, Tabla 1, §4.4)
- ByteTrack: arXiv 2110.06864 — https://arxiv.org/abs/2110.06864 · https://ar5iv.labs.arxiv.org/html/2110.06864 (§3,
  §4.1, §4.2, Tabla 1)
- UCMCTrack: arXiv 2312.08952 — https://arxiv.org/html/2312.08952 (§1, §3.1–3.4, §4, conclusión)
- OC-SORT: arXiv 2203.14360 — https://ar5iv.labs.arxiv.org/html/2203.14360 (§3.2, §4.1, §4.2, §5.1)
- Deep OC-SORT: arXiv 2302.11813 — https://ar5iv.labs.arxiv.org/html/2302.11813 (§3.2–3.4)
- Hybrid-SORT: arXiv 2308.00783 — https://ar5iv.labs.arxiv.org/html/2308.00783 · código https://github.com/ymzis69/HybridSORT
- StrongSORT: arXiv 2202.13514 — https://ar5iv.labs.arxiv.org/html/2202.13514 (§III-B, §IV, Tabla I)
- HomView-MOT: arXiv 2403.10830 — https://arxiv.org/abs/2403.10830 (solo resumen)
- DroneMOT: arXiv 2407.09051 — https://arxiv.org/abs/2407.09051 (solo resumen)
- AMOT: arXiv 2508.01730 — https://arxiv.org/abs/2508.01730 · código https://github.com/ydhcg-BoBo/AMOT

**Código oficial**

- BoT-SORT `gmc.py` — https://raw.githubusercontent.com/NirAharon/BoT-SORT/main/tracker/gmc.py
- BoT-SORT `bot_sort.py` — https://raw.githubusercontent.com/NirAharon/BoT-SORT/main/tracker/bot_sort.py
- BoT-SORT `kalman_filter.py` — https://raw.githubusercontent.com/NirAharon/BoT-SORT/main/tracker/kalman_filter.py
- ByteTrack `byte_tracker.py` — https://raw.githubusercontent.com/ifzhang/ByteTrack/main/yolox/tracker/byte_tracker.py
- UCMCTrack — https://github.com/corfyi/UCMCTrack
- UAVMOT — https://github.com/LiuShuaiyr/UAVMOT (solo en búsqueda; NO VERIFICADO)
- Ultralytics 8.4.192 (instalada localmente; la versión del benchmark): `trackers/bot_sort.py`,
  `trackers/byte_tracker.py`, `trackers/utils/gmc.py`, `trackers/utils/stracks.py`,
  `trackers/utils/kalman_filter.py`, `cfg/trackers/botsort.yaml` — https://github.com/ultralytics/ultralytics

**OpenCV** (leído en el código fuente de la documentación; docs.opencv.org respondió 403 al lector automático)

- `findHomography`, `estimateAffine2D`, `estimateAffinePartial2D`, `UsacParams` —
  https://raw.githubusercontent.com/opencv/opencv/4.x/modules/calib3d/include/opencv2/calib3d.hpp · página:
  https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html
- `calcOpticalFlowPyrLK`, `buildOpticalFlowPyramid`, `findTransformECC` —
  https://raw.githubusercontent.com/opencv/opencv/4.x/modules/video/include/opencv2/video/tracking.hpp · página:
  https://docs.opencv.org/4.x/dc/d6b/group__video__track.html
- Tutorial de homografía (H = R − t·nᵀ/d; G = K·H·K⁻¹; cámara que rota) —
  https://raw.githubusercontent.com/opencv/opencv/4.x/doc/tutorials/features2d/homography/homography.markdown ·
  página: https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html

**Repo**

- `VD - Trackers To Real Implementation/tracker_propio.py`, `comun.py`, `tracker_botsort.py`,
  `adaptador_ultralytics.py`
- `benchmark/DECISIONS.md` (D2, D4, D5, D6, D7, D10, D16, D35.7, D36–D39), `benchmark/v2.yaml`,
  `benchmark/requirements.txt`, `benchmark/correr.py`, `benchmark/ego.py`, `benchmark/cache/ego/`,
  `benchmark/runs/v2/*/*_tiempos.csv`, `benchmark/runs/v2/run.json`
- `docs/informe-benchmark.md`, `docs/resultados-v2.md`, `docs/diagnostico-propio-kf.md`, `docs/detector-v2.md`
