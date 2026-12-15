# Decisiones del benchmark

Regla: estas decisiones se fijan **antes** de ver resultados con GT. Si una cambia después, se anota aquí con fecha y
motivo, y los resultados anteriores dejan de ser comparables con los nuevos.

## Fijadas (2026-11-17)

| # | Decisión | Valor | Por qué |
|---|---|---|---|
| D1 | Juez | Métricas de `trackeval==1.3.0` (HOTA, CLEAR, Identity, Count) con preprocesado propio | Implementación de referencia de HOTA; el fork de PyPI corrige `np.float`. BoxMOT ya no usa TrackEval y trata distinto las regiones ignoradas |
| D2 | Detecciones | Una caché por secuencia, umbral 0.05; entra al tracker lo ≥ `conf_entrada` = 0.10 | Mismas cajas para los 4; los trackers hacen una 2.ª ronda con débiles (`conf_low` 0.10) |
| D3 | ~~Detectores~~ | ~~`yolo11n-obb` / `yolo11n`, imgsz 1280~~ — **reemplazada por D20 (2026-11-23)** | Eran para VIGIA |
| D4 | Config de trackers | Los defaults de los `.py`, `use_proposals=False`, `min_hits=4`, `max_miss_sec=1.0` | Las propuestas sin clase serían FP en un benchmark de clases conocidas |
| D5 | Implementación de ByteTrack / BoT-SORT | Las de Ultralytics 8.4.x (vía `adaptador_ultralytics.py`) | Continuidad con v9–v14; las de BoxMOT tienen otros defaults y no son intercambiables |
| D6 | Política de salida | Solo tracks confirmados con detección en el frame (igual en los 4) | Emitir predicciones sin detección cambia DetA |
| D7 | Clase evaluada | `vehicle` (todas las de vehículo fusionadas); evaluación agnóstica de clase en las predicciones | Evita IDSW falsos por oscilación car↔truck |
| D8 | Regiones ignoradas | Se descarta la predicción con ≥ 50 % de su área dentro | Regla del toolkit oficial de VisDrone |
| D9 | Frames evaluados | Solo los anotados (`gt_frames`); en UAVDT son **todos** (D19) | CLEAR/Identity/HOTA emparejan por frame |
| D10 | H de referencia | SIFT a 1920 px, cajas enmascaradas, USAC_MAGSAC 1 px, ida-vuelta ≤ 1 px, ≥ 40 inliers | Independiente de `comun.Estabilizador` (LK+RANSAC a 960), para no heredar sus errores |
| D11 | Bins de ego-movimiento | `ego_px` (rejilla 3×3, px a 960) con mediana centrada de 0.5 s. ~~Umbrales fijos 0.5 / 3~~: **los cortes los fija D26** | La medida se mantiene; los umbrales de VIGIA no aplican a UAVDT |
| D12 | `moving` del GT | Ventana centrada 1 s, punto de apoyo (base en oblicuas, centro en cenitales); móvil si d ≥ 0.30·L y ≥ 3 px@960; quieto si d ≤ 0.10·L; resto dudoso; **revisión humana** de dudosos y cambios | Criterio semántico (≈1.35 m/s para 4.5 m), distinto del decisor para no premiar su configuración |
| D13 | Dudosos | Distractores en `moviles`/`estaticos`/`e2e_moviles`; fuera de la confusión del decisor | No castigar ni premiar lo ambiguo |
| D14 | Combinado | Suma de conteos (como TrackEval), solo split `test` | Promediar HOTA por secuencia pesa igual clips de 5 y de 80 objetos |
| D15 | Determinismo | `cv2.setRNGSeed(0)` antes de cada secuencia | El RANSAC del Estabilizador es aleatorio |
| D16 | Ajuste de hiperparámetros | Ninguno por ahora: se reportan defaults. Los ruidos del Kalman no se ajustan nunca con datos de evaluación | Regla ya vigente en el proyecto |

## D17 · Cámara de UCMC sin telemetría ("fuerza bruta") — fijada 2026-11-21

Contexto: el caso real tiene telemetría completa, pero los datasets públicos no. Por ahora no se usa el sintético
(SynDrone), así que la cámara de UCMC se busca en una rejilla (`bench.py barrer`). Detalle y fuentes en
[`docs/investigacion-ucmc-fuerza-bruta.md`](../docs/investigacion-ucmc-fuerza-bruta.md).

| # | Regla | Por qué |
|---|---|---|
| D17.1 | Se barren solo **pitch × altura**; el **hfov se fija por dataset** con la ficha (≈74° para DJI 24 mm eq. en 16:9) | En UCMC la altura es una escala global y hfov y pitch son casi colineales: 2 grados de libertad reales |
| D17.2 | La altura solo se mueve **dentro de la banda física del grupo** (p. ej. atributos de altitud de UAVDT) | Barrer la altura libremente = ajustar wx, wy, vmax y `a` de UCMC (choca con D16) |
| D17.3 | **Punto de apoyo fijado por grupo** (cenital = centro, oblicua = base), no por el pitch barrido | El modo "auto" cambia de punto a los 30°, en mitad de la rejilla |
| D17.4 | Versiones reportadas: `ucmc` (auto, en línea), `ucmc_grupo_train` (mejor de la rejilla en las secuencias de **ajuste** del grupo, aplicada a test), `ucmc_singt` (criterio sin GT) y `ucmc_oraculo_seq` (mejor por secuencia de test) | Separar "conocer la clase de vuelo" de "conocer la cámara perfecta" |
| D17.5 | `ucmc_oraculo_seq` (`uso_gt=test`) **no entra al ranking**: sale en `COMBINADO_COTA` y fuera de `comparaciones.csv` | Elegir con el GT de test es un oráculo (regla de MOTChallenge) |
| D17.6 | `ucmc_singt` solo entra al ranking si su Spearman con HOTA en ajuste es ≤ −0.6 (`validacion_singt.csv`). Automático: `seleccion.csv → valido`; si es falso, `en_ranking = false` y sale como `COMBINADO_NO_VALIDADO` | Un criterio sin GT no validado no debe decidir |
| D17.7 | Objetivo de la selección: HOTA combinado (suma de conteos), AssA como desempate; se reporta DetA y `n_fuera` | La cámara cambia qué detecciones caen sobre el horizonte |
| D17.8 | Los otros 3 trackers se quedan con defaults (D4/D16) | La búsqueda de UCMC es de **cámara** (lo que en producción da la telemetría), acotada por física y elegida en ajuste |

## v1 con UAVDT — fijadas 2026-11-23

Acordadas en el *grilling* del 2026-11-23. Plan de ejecución: [`docs/plan-benchmark-v1.md`](../docs/plan-benchmark-v1.md).
Vocabulario: [`GLOSSARY.md`](../GLOSSARY.md).

| # | Decisión | Valor | Por qué |
|---|---|---|---|
| D18 | Fuente de GT | Solo **UAVDT-MOT**: train oficial (30) = ajuste, test oficial (20) = test | Única fuente con vehículos, entorno urbano, DJI y atributos de altitud y vista ([ADR 0001](../docs/adr/0001-uavdt-unica-fuente-de-gt.md)) |
| D19 | Frames y cajas | Todos los frames; todas las cajas de vehículo (car, truck y bus → `vehicle`); solo se aplican las regiones ignoradas de UAVDT (D8), sin filtrar por oclusión ni por fuera de vista | UAVDT anota cada frame; filtrar por oclusión sería una elección más que justificar |
| D20 | Detector | Un solo **YOLOv8x del laboratorio (`yolo8x_best.pt`)**, entrenado en un subconjunto curado de VisDrone (~1700 imágenes; car, truck, van, bus y freight car → `vehicle`; imgsz 640), sin reentrenar; detecciones generadas una vez con umbral 0.05 y leídas desde archivo. Prueba en la Mac con `yolo8n_best.pt` (no reportable) | Sin fuga de datos, sin partir el train, ahorra ~medio día ([ADR 0002](../docs/adr/0002-detector-visdrone-sin-reentrenar.md)) |
| D21 | Umbrales del detector | `conf_high` en el punto de mejor F1 del detector y `conf_low` = el umbral más bajo con precisión ≥ 0.5 (no baja de 0.05, el de la caché), medidos en ajuste con `bench.py ajuste`; `conf_entrada` = `conf_low`; iguales para los 4 trackers | Los defaults venían de otra escala de confianza; se calibra el detector, no los trackers |
| D22 | Hiperparámetros | Defaults en los 4 trackers (D4, D16); solo la cámara de UCMC se elige en ajuste (D17) | La cámara es una entrada física (telemetría en producción), no un hiperparámetro de asociación |
| D23 | Ranking | Una entrada por tracker: propio_kf, ByteTrack, BoT-SORT y `ucmc_grupo_train`. `ucmc` automático = referencia (`en_ranking: false`); `ucmc_oraculo_seq` = cota. `ucmc_singt` fuera de la v1 | Dos versiones de UCMC en el ranking serían dos oportunidades de ganar |
| D24 | Grupos de vuelo | cenital (vista cenital), oblicua_baja (frontal o lateral con altitud de 10–30 m) y oblicua_alta (frontal o lateral, > 30 m), con la rejilla de cámara de UCMC dentro de esas bandas de altura | Cruzar altitud × vista deja celdas con 0–1 secuencias de ajuste |
| D25 | Exclusión | Un estrato (grupo de vuelo o iluminación) con DetA < 20 en ajuste sale completo del ranking, para los 4 trackers; se decide y se escribe antes de test | Si el detector falla, la asociación no es evaluable; decidir después sesgaría |
| D26 | Tramos de ego | Cortes en los percentiles 33 y 67 de `ego_px` en ajuste → bajo, medio y alto. Si el alto no cumple D28 en ajuste, se pasa a **dos tramos cortando en la mediana** (corregido 2026-11-25: "bajo < P33 contra alto ≥ P67" no agregaba datos al tramo alto). Se reportan los px por frame de cada corte; los cortes se congelan en `evaluacion.tramos_ego` | UAVDT no trae movimiento de cámara; P1 se mide sobre el ego que existe, sin sintético |
| D27 | Movimiento real | Etiqueta automática (D12), más revisión humana por track en test: dudosos, cambios de estado y el 10 % de los seguros. Los umbrales de D12 se pueden recalibrar con la revisión, antes de ver los trackers. Se reporta el acuerdo entre la etiqueta automática y la humana | Revisar frame por frame no cabe; se calibra la etiqueta, no el resultado |
| D28 | Estadística | Unidad = secuencia; bootstrap pareado con IC 95 %; "gana" solo si el IC excluye 0, si no es empate técnico; P1 = ΔAssA entre tramos, P2 = F1 del decisor; un tramo con < 2000 detecciones del GT o < 5 secuencias es solo indicativo | 20 secuencias de test; frames de un mismo video no son independientes |
| D29 | Ejecución | Desarrollo y prueba con una muestra aquí; ejecución completa en el laboratorio (Linux, conda), por etapas, congelando entre ajuste y test; test se corre una vez | Los modelos y datos viven en el laboratorio |
| D30 | Arquitectura | v1 enfocada: adaptador de UAVDT y lectura de detecciones externas como módulos separados; el núcleo no se toca para crecer | Horizonte de una semana; sin cerrar la puerta a VisDrone o a la v2 |
| D31 | Entregable | `docs/resultados-v1.md` con figuras PNG reproducibles desde `eval/` | Pasa casi directo a la tesis |

## Congelado 1 — 2026-11-25

Con la corrida de ajuste del laboratorio (`runs/v1_ajuste`, código = `main` 909f53b, igual a 741a4f3 en `benchmark/`;
"+cambios" solo por `logs/` sin rastrear). Detector `yolo8x`, 30 secuencias, 23 829 frames, 422 911 cajas del GT.
Nada de test se ha mirado. Valores escritos en `secuencias.yaml`.

| # | Qué | Valor congelado | Evidencia (ajuste) |
|---|---|---|---|
| D32.1 | Umbrales (D21) | `conf_high` **0.20**, `conf_low` **0.05**, `conf_entrada` **0.05**, iguales para los 4 | F1 máximo 0.808 en 0.20 (P 0.87, R 0.76); en 0.05 la precisión es 0.78 ≥ 0.5, así que `conf_low` queda en el piso de la caché |
| D32.2 | Exclusión (D25) | **Ninguna**: entran los 3 grupos y las 3 iluminaciones | DetA global 54.0; cenital 71.0, oblicua_alta 46.0, oblicua_baja 41.8; día 58.7, noche 54.1, niebla 36.7 (todos ≥ 20) |
| D32.3 | Tramos de ego (D26) | **Tres**: bajo < 0.328 ≤ medio < 1.241 ≤ alto (px/frame a 960) | P33 0.328, P50 0.75, P67 1.241, P90 2.68, máx 17.6. Tramo alto: 7 729 frames, 97 165 cajas del GT, 22 secuencias (cumple D28). H no fiable en 408 frames (1.7 %) |
| D32.4 | Cámara de UCMC (D17) | Rejillas y regla de selección **sin cambios**. El valor de `ucmc_grupo_train` sale del `barrer` de todas las secuencias que se corre ya con estos umbrales (paso del README antes de `correr`), y solo usa filas de ajuste | El barrido del día 2 se corrió con los umbrales anteriores (0.35/0.10), no con los congelados. Selección provisional: cenital pitch 0 / 50 m (HOTA 74.4), oblicua_alta 40 / 60 m (54.6), oblicua_baja 65 / 30 m (48.8). **Definitiva (2026-11-27, barrido de las 50 con 0.20/0.05, antes de correr test):** cenital pitch **5° / 50 m** (HOTA de ajuste 73.5), oblicua_alta **40° / 80 m** (55.1), oblicua_baja **60° / 25 m** (48.7). Celdas vecinas de las provisionales y ninguna en el borde de su rejilla (se resuelve el borde de 30 m de oblicua_baja). `ucmc_singt` sigue no validado (rho −0.15) |
| D32.5 | `ucmc_singt` (D17.6, D23) | Fuera: **no validado** | Spearman medio con HOTA = −0.15 (hace falta ≤ −0.6) |

Observaciones (no cambian nada, van a limitaciones):
- Tres secuencias de ajuste tienen DetA < 20 por sí solas: M0207 (9.6; precisión 0.10, probablemente autos sin anotar
  en el GT), M0902 (7.6, noche) y M0501 (19.7, niebla). D25 excluye por estrato, no por secuencia, así que se quedan.
- Dos cámaras provisionales caían en el borde de su rejilla (cenital pitch 0; oblicua_baja 30 m, el tope de la banda); las definitivas (D32.4) ya no.

## D33 · Correcciones al GT oficial de UAVDT (test) — 2026-11-26

La revisión humana de `moving` encontró errores en el `_gt.txt` oficial, confirmados contra los archivos y las
imágenes. Se corrigen **antes de correr cualquier tracker en test**, mirando solo GT e imágenes, y por igual para los
cuatro. Detalle y motivo por secuencia en [`adaptadores/correcciones_uavdt.yaml`](adaptadores/correcciones_uavdt.yaml),
que aplica `python -m adaptadores.uavdt`.

| Error | Secuencias | Corrección |
|---|---|---|
| Frame con cajas desplazadas (copiadas de otro frame) | M0601 (320–322), M1101 (322) | M0601: se evalúa y se corre solo 1–319. M1101: el frame 322 sale de la evaluación (`gt_frames.excluir`) |
| Anotación incompleta al final | M0601 (323–372: 9 cajas por frame con muchos autos visibles) | Cubierto por el fin en 319 |
| Caja de vehículo sobre fondo | M0606 (68, 69, 71, 112), M0802 (23), M1007 (36), M1101 (7), M1401 (42, 66) | Pasan a región ignorada (clase 0, regla D8) |

Efecto: test pasa de 1227 a 1217 tracks evaluables. Ajuste no se tocó: el patrón de frames rotos no aparece ahí
(búsqueda en las 50 secuencias), y ~8 tracks de ajuste con caja > 4× la mediana quedan sin revisar; solo sirvieron
para umbrales (D32.1) y cámara (D32.4), donde su efecto es despreciable. Va a limitaciones, junto con autos
estacionados sin anotar.

## Congelado 2 — 2026-11-26

Revisión humana de `moving` en las 20 secuencias de test: 623 tracks decididos (533 dudosos, 14 con cambio de
estado y 76 seguros de muestra), en [`revision/decisiones/`](revision/decisiones/). `moving.csv` final = etiqueta
automática + decisión humana por track (`bench.py aplicar-revision`), con el GT ya corregido (D33).

| # | Qué | Valor congelado | Evidencia |
|---|---|---|---|
| D34.1 | Umbrales de `moving` (D12, D27) | **Se quedan** `rel_mov` 0.30 y `rel_est` 0.10 | Acuerdo automático-humano en los seguros de muestra: **76/76 (100 %)**. En la rejilla (`calibracion.csv`, 614 tracks casi todos dudosos) el mejor par es 0.25/0.05 con 0.796 contra 0.741 de los actuales, pero esos tracks ya llevan la etiqueta humana, así que cambiar los umbrales solo movería los seguros no revisados (donde el acuerdo es 100 %) y subiría los frames sin decidir de 36 % a 41 % |
| D34.2 | Decisión D ("No se puede") | El track queda en −1 (fuera de móviles y quietos). Los 9 de fondo además van a región ignorada (D33). Releídos por la persona: M0203 23 pasa a Q y M0802 23 a región ignorada, así que no queda ningún D sin resolver | Semántica de la página de revisión |
| D34.3 | Resultado | 1217 tracks: 1030 móviles y 187 quietos (mayoría por frames); frames: 82.3 % móvil, 16.2 % quieto, 1.4 % −1 | `moving.csv` de test |

Nota de proceso: la guía oral describió mal las teclas (A = "Propuesta OK", D = "No se puede"); la página mostraba los
nombres correctos y las decisiones se tomaron con ellos.

## D35 · v1.1: D7 aplicada también a la asociación — fijada 2026-11-27, antes de correrla

**Qué pasó.** D7 ("evaluación agnóstica de clase; evita IDSW falsos por oscilación car↔truck") se implementó solo en
la evaluación. Las detecciones llegaron a los trackers con las 5 clases del detector. ByteTrack, BoT-SORT y UCMC no
usan la clase para asociar; `propio_kf` sí (compuerta de clase), y cuando el detector oscila car ↔ van crea un segundo
track sobre el mismo vehículo. El error se encontró **después de ver test**, al diagnosticar el último lugar de
`propio_kf` ([`docs/diagnostico-propio-kf.md`](../docs/diagnostico-propio-kf.md)).

**Qué es la v1.1.** Una segunda y última corrida de test que corrige ese error de implementación. Se declara como
**desviación del protocolo** (D29: test una vez).

| # | Regla |
|---|---|
| D35.1 | **Único cambio:** la asociación de todos los trackers ignora la clase (`propio_kf`: `gate_clase: false`). Las detecciones conservan sus clases: el decisor de movimiento (P2) las sigue viendo igual que en la v1. Sin H2–H5 ni nada que salga de la ablación (eso es v2) |
| D35.2 | **Todo lo demás, igual que en la v1:** umbrales (D32.1), tramos (D32.3), cámaras (D32.4, misma `seleccion.csv`), GT (D33), `moving` (D34), métricas y bootstrap (D28) |
| D35.3 | **Comprobación antes de evaluar:** las salidas de ByteTrack, BoT-SORT, UCMC (las tres versiones) y de `propio_kf_v1` (la v1 corrida otra vez como referencia) tienen que ser idénticas byte a byte a las de `runs/v1` (`benchmark/analisis/comparar_runs.py`). Si alguna difiere, no se evalúa: se revisa antes |
| D35.4 | **Ranking de la v1.1:** `propio_kf` (corregido), ByteTrack, BoT-SORT y `ucmc_grupo_train`. `propio_kf_v1` va como referencia, fuera del ranking |
| D35.5 | **Reporte:** v1 y v1.1 lado a lado. Las conclusiones se basan en la v1.1, y se dice dónde cambian respecto a la v1 y por qué se corrió |
| D35.6 | La ablación de `propio_kf` (H2–H5) se corre **solo en ajuste** y no entra a test en la v1.1 |

### D35.7 · Filtro de paralaje: hallazgo que no se corrige en la v1.1

**Qué es.** El decisor de movimiento (P2, común a los cuatro trackers) apaga "se mueve" cuando el desplazamiento
estabilizado de un track es proporcional al flujo acumulado del suelo, P(t) ≈ k·C(t). Ese es el patrón de algo alto y
quieto (un poste) visto desde un dron que se traslada. Para no confundir un vehículo que avanza en la dirección del
flujo, las clases de `parallax_skip` quedan exentas. Se diseñó en la etapa VIGIA, con objetos sin clase y postes.

**El problema.** `parallax_skip` se escribió con los nombres de clase de los detectores de VIGIA ("car", "truck",
"bus", "motorcycle", "small vehicle", "large vehicle"). El detector de la v1 usa "car", "truck", "van", "bus" y
"freight car", así que **"van", "freight car" y los tracks sin clase ("?") pasan por el filtro**. Es un desajuste de
nombres, no una decisión.

**Cuánto pesó en la v1** (test; `benchmark/analisis/paralaje.py`):

| | BoT-SORT | `propio_kf` |
|---|---|---|
| Frames en que el filtro actuó sobre un vehículo del GT | 866 | 1 252 |
| …el vehículo sí se movía (el filtro se equivocó) | 96 % | 94 % |
| Frames móviles de van/freight car apagados | 18.5 % | 15.9 % |
| Frames móviles de car/truck/bus apagados | 0 % | 0 % |
| **Total de frames móviles apagados** | **0.65 %** | **0.85 %** |

En UAVDT el filtro no tiene nada que corregir: solo hay vehículos y las propuestas están apagadas. Por eso solo puede
restar recall en P2. El efecto es menor al 1 % y parecido en todos. A `propio_kf` le pega un poco más (≈ 0.2 puntos)
porque sus tracks duplicados quedan más seguido como "?". No cambia ninguna conclusión: P2 es un empate con IC de
±5 puntos.

**Decisión.** No se corrige en la v1.1 (D35.1: un solo cambio); se reporta como limitación. **v2:** todas las clases
del detector son vehículos, así que ninguna pasa por el filtro (tampoco "?"): en UAVDT queda apagado. Para el sistema
real, `parallax_skip` debe construirse desde las clases del detector y no escribirse a mano.

### D35.8 · Resultado de la v1.1 — 2026-11-27

Corrida en el laboratorio con `main` en `eecd6d0`. **D35.3 pasó:** los 6 que debían ser idénticos lo fueron (40/40
archivos cada uno); solo cambió `propio_kf`. `propio_kf`: HOTA 40.3 → 40.7 (+0.4 [−0.04, +0.92], empate), IDF1 +1.0
[+0.2, +2.0], IDSW 1 894 → 1 665. El ranking no cambia. El único veredicto que cambia es `propio_kf` contra ByteTrack
en HOTA e IDF1: pasa de perder a empatar. P1 y P2 se mantienen. Detalle: [`docs/resultados-v1_1.md`](../docs/resultados-v1_1.md).
**Las conclusiones del benchmark se toman de la v1.1.**

## D36 · Resultado de la ablación de `propio_kf` en ajuste — 2026-11-27 (resuelta en D36.2 y D37)

Resultados en [`docs/diagnostico-propio-kf.md`, §6](../docs/diagnostico-propio-kf.md#6-resultado-de-la-ablación-en-ajuste).
Con el criterio fijado antes de correr (mayor AssA en ajuste, HOTA no menor que la v1 con IC, menos cambios si
empatan), gana `propio_A4_tentativos` (H1+H2+H3+H4): HOTA +2.5 [+1.6, +3.4], AssA +4.3, IDSW −84 %, empate con
BoT-SORT en ajuste.

**Pendiente:** H3 sola empeora (A3: −1.8 HOTA), y la ablación acumulativa no probó H1+H2+H4 sin H3. Hay que decidir si
se congela A4 tal cual o si antes se corren, solo en ajuste, las variantes sin H3.

### D36.1 · Ablación complementaria sin H3 — fijada 2026-11-27, antes de correrla

Se decidió probar sin H3 antes de congelar. Manifiesto `benchmark/diagnostico_v2b.yaml`, **solo ajuste**, run
`diag_v2b`, mismas secuencias, umbrales y detecciones que `diag_v2`.

| Variante | Cambios | Papel |
|---|---|---|
| `propio_A4_tentativos` | H1+H2+H3+H4 | Control repetido: debe salir idéntico byte a byte a `runs/diag_v2`. Candidato |
| `propio_A6_sin_fusion` | H1+H2+H4 | Candidato |
| `propio_A7_clase_tentativos` | H1+H4 | Candidato |
| `propio_A8_solo_tentativos` | H4 (con compuerta de clase) | Solo informativo: no es candidato porque H1 es obligatoria (D7, D35) |

**Regla de elección de la v2** (implementada en `benchmark/analisis/ablacion.py`):

1. Entre los candidatos, el de mayor AssA combinado en ajuste es el "mejor".
2. Un candidato es válido si su AssA no es significativamente peor que el del mejor (el IC 95 % pareado de la
   diferencia incluye 0 o es positivo) y si su HOTA no es significativamente peor que el de `propio_v1`.
3. De los válidos, se elige el de menos cambios. Si dos tienen los mismos cambios, gana el de mayor AssA.

El elegido se congela como la configuración de `propio_kf` para la v2 (siguiente decisión). No se evalúa en el test de
UAVDT.

### D36.2 · Resultado de la ablación complementaria — 2026-11-30

Control: A4 idéntica a `runs/diag_v2` (30/30); la re-evaluación en la Mac coincide. AssA en ajuste: A4 68.0, A6
(sin H3) 67.1, A7 (H1+H4) 66.9, A8 (solo H4) 65.9. A6 y A7 quedan significativamente por debajo de A4: ΔAssA −0.9
[−1.5, −0.2] y −1.0 [−1.8, −0.2]. Con la regla D36.1 se elige A4. H3 empeora sin H4 y mejora con H4 (interacción).
Detalle: [`docs/diagnostico-propio-kf.md`, §7](../docs/diagnostico-propio-kf.md).

## D37 · `propio_kf` de la v2 (congelado 3) — 2026-11-30

`propio_kf` en la v2 usa la configuración de `propio_A4_tentativos`, elegida solo en ajuste (D35.6, D36.1):

```yaml
- {nombre: propio_kf, config: {gate_clase: false, match_iou_debil: 0.5, fuse_score: true, confirmar_aparte: true}}
```

Lo demás queda con los valores por defecto de la v1 (`box_pad` 3, `match_iou` 0.20, Kalman y homografía sin cambios).
En ajuste empata con BoT-SORT: HOTA 60.7 contra 61.1, Δ −0.4 [−1.0, +0.3].

**Cómo se evalúa.** El test de UAVDT ya se usó dos veces (v1 y v1.1), así que no hay un número de test limpio para esta
configuración. Una medición limpia necesita otro conjunto (por ejemplo VisDrone-MOT), junto con el cambio de
detector de la v2. Si se mide en el test de UAVDT, se reporta como optimista y fuera del protocolo.

## D38 · Detector de la v2 — fijada 2026-11-30, antes de correrla

**Por qué.** En la v1 el detector fue el cuello de botella: DetA de 34 en test contra 47 en ajuste, con vehículos de
test más chicos ([`docs/resultados-v1.md`, §6](../docs/resultados-v1.md)). Además, UAVDT mide 1024×540 y la v1 detectó
a imgsz 640: cada frame se reducía al 62 % antes de detectar.

| # | Regla |
|---|---|
| D38.1 | **Candidatos:** 3 modelos entrenados con el mismo subconjunto curado de VisDrone (yolo8x, que es el de la v1; yolo11x; RT-DETR, que resultó ser RT-DETRv2-L, ver D38.6), cada uno a imgsz 640 y 1024. Son 6 en total. Los 3 tienen que traer las 5 clases de vehículo de la v1 (car, truck, van, bus, freight car); si a uno le falta alguna, se detiene y se revisa |
| D38.2 | **Elección, solo en ajuste (30 secuencias) y sin tracker** (`benchmark/analisis/detectores.py`). Cada candidato calibra sus umbrales igual que D32.1 (conf_high = mejor F1; conf_low = el umbral más bajo con precisión ≥ 0.5). Se mide DetA combinado con su conf_high. El de mayor DetA es el "mejor". De los que no son significativamente peores que él (el IC 95 % pareado por secuencia de ΔDetA incluye 0), gana el más rápido (mediana de ms/frame en ajuste, misma máquina) |
| D38.3 | **Control:** yolo8x_640 tiene que reproducir D32.1/D32.2 (conf_high 0.20 y DetA 54.0 ± 0.3; el margen es por el no determinismo de la GPU al volver a detectar). Si no, no se elige nada hasta revisar |
| D38.4 | Se reporta también el recall por tamaño del vehículo (√área < 16, 16–32, 32–64, ≥ 64 px). Es descriptivo y no decide |
| D38.5 | **Dónde se mide la v2:** en el test de UAVDT, como **tercera corrida, declarada optimista**. Ya se usó dos veces (v1 y v1.1) y la configuración de `propio_kf` (D37) salió de un diagnóstico motivado por test. VisDrone-MOT como test limpio queda como trabajo futuro |

### D38.6 · Enmienda: el RT-DETR es RT-DETRv2 (.pth) — 2026-11-30, antes de detectar

En el laboratorio no hay un RT-DETR de Ultralytics. Lo que hay son checkpoints de RT-DETRv2 (repo de lyuwenyu,
`rtdetrv2_pytorch`): `rtdetr_large_regular.pth` (HGNetv2-L, last_epoch 56) y `rtdetr_small.pth` (PResNet-18). Son el
mismo detector con otra implementación y se cargan con su propio código; renombrarlos a .pt no sirve.

| # | Regla |
|---|---|
| D38.6a | El candidato RT-DETR es **RT-DETRv2-L** (`rtdetr_large_regular.pth`), el de tamaño comparable a los "x". Corre con `benchmark/detectar_rtdetrv2.py` en el ambiente `rtdetrv2` y escribe el mismo formato (`.txt`, `firma.json`, `tiempos.csv`). El small queda fuera de D38 |
| D38.6b | **imgsz** para RT-DETRv2 = lado del cuadrado al que se redimensiona sin conservar proporción, que es su preprocesado de entrenamiento. Con 1024, `eval_spatial_size` del encoder y del decoder se ajusta a 1024. Así se mantiene el ancho nativo, igual que los YOLO a 1024 |
| D38.6c | **Mismos datos (D38.1), comprobado antes de detectar.** Hay que verificar que el `data` de yolo11x es el mismo dataset que el de yolo8x (rutas distintas), que el dataset COCO del RT-DETRv2 tiene las mismas imágenes y que sus categorías corresponden a car, truck, van, bus y freight car en ese orden de label. Se comprueba con `benchmark/analisis/comparar_datasets.py` (mismos nombres de imagen en train y val) y, después de detectar, con `analisis/comparar_clases.py` (matriz de ids contra yolo8x). Si algo no se puede confirmar, se detiene y decide una persona; no se asume |
| D38.6d | **Sin fuga:** ningún conjunto de entrenamiento puede contener frames de UAVDT. Si alguno los tiene, ese modelo queda fuera |
| D38.6e | **ms/frame:** RT-DETRv2 se mide con otro código de lectura y preprocesado (PIL contra cv2/Ultralytics), en la misma GPU. El desempate por velocidad entre familias es aproximado y así se reporta |

### D38.7 · Enmienda: RT-DETR fuera — 2026-11-30, antes de detectar

Cargar RT-DETRv2 en el laboratorio dio problemas, y se decidió no seguir. **Candidatos finales: yolo8x y yolo11x, a
imgsz 640 y 1024 (4).** La regla de elección (D38.2), el control (D38.3) y las comprobaciones de datos y de fuga
(D38.6c y D38.6d) siguen igual. D38.6a, D38.6b y D38.6e quedan sin efecto. `detectar_rtdetrv2.py` se conserva, fuera de
uso, para trabajo futuro. Consecuencia: la comparación ya no incluye una arquitectura distinta de YOLO. Se reporta como
limitación.

### D38.8 · Resultado y detector de la v2 — 2026-11-30

Detalle: [`docs/detector-v2.md`](../docs/detector-v2.md). El control pasó: yolo8x_640 da conf_high 0.20 y DetA 54.0.
DetA en ajuste: yolo8x_1024 54.5, yolo11x_1024 54.1, yolo8x_640 54.0, yolo11x_640 49.5 (este último,
significativamente peor). Con la regla D38.2, el más rápido entre los no peores es **yolo8x_640: el detector oficial de
la v2 es el mismo de la v1.** Por lo tanto, D32.1 (umbrales), D32.3 (tramos) y D32.4 (cámara de UCMC) no cambian.

**Configuración secundaria, declarada antes de test:** yolo8x a imgsz 1024. Motivo: en ajuste sube el recall de
vehículos < 16 px de 11 % a 42 %, y test tiene el doble de esos vehículos que ajuste (21 % contra 10 %, contando solo
tamaños de las cajas del GT). Reglas:
- Corre en el test de la v2 con los mismos trackers, fuera del ranking, y se reporta aparte como análisis de
  sensibilidad. Las conclusiones oficiales salen de yolo8x_640.
- Umbrales: los que calibró en ajuste (conf_high 0.20, conf_low 0.05), que coinciden con D32.1.
- La cámara de UCMC (D32.4) y el ego (los mismos tramos y la misma caché) se reutilizan. Así, la única diferencia con
  la configuración oficial es el detector.

## D39 · v2 en test — fijada 2026-11-30, antes de correrla

Tercera y **última** corrida sobre el test de UAVDT, **declarada optimista** (D38.5): la configuración de `propio_kf`
salió de un diagnóstico motivado por test. Manifiesto: `benchmark/v2.yaml`.

| # | Regla |
|---|---|
| D39.1 | **Cambios respecto a la v1.1, y solo estos:** (1) `propio_kf` con la configuración congelada en ajuste (D37 = A4); (2) `parallax_filter: false` para los 4 trackers (D35.7). En UAVDT todas las clases del detector son vehículos y el filtro solo podía restar recall en P2 |
| D39.2 | **Igual que la v1.1:** detector oficial yolo8x a 640, con las mismas detecciones de la v1 (`detecciones/yolo8x`, D38.8). También quedan iguales los umbrales (D32.1), los tramos (D32.3), la cámara de UCMC (D32.4), el GT (D33), `moving` (D34), las métricas y el bootstrap (D28) |
| D39.3 | **Comprobación antes de evaluar** (`analisis/comparar_runs.py runs/v1_1 runs/v2 --v2`). Los tracks (`.txt`) de ByteTrack, BoT-SORT, las 3 versiones de UCMC y `propio_kf_v1_1` (la v1.1 corrida otra vez) tienen que ser idénticos byte a byte a los de `runs/v1_1`, y los de `propio_kf` distintos. En la v2, ningún `_lateral.csv` puede tener frames marcados como paralaje. Si algo falla, no se evalúa |
| D39.4 | **Ranking:** `propio_kf` (A4), ByteTrack, BoT-SORT y `ucmc_grupo_train`. Fuera del ranking: `propio_kf_v1_1` y `ucmc` como referencias, y `ucmc_oraculo_seq` como cota |
| D39.5 | **Reporte:** v1.1 y v2 lado a lado, con las conclusiones de la v2 marcadas como optimistas. El efecto del filtro de paralaje se separa del cambio de tracker. En ByteTrack, BoT-SORT y UCMC los tracks son idénticos, así que toda diferencia de P2 contra la v1.1 es el filtro. En `propio_kf`, el filtro se mide con `propio_kf_v1_1` (v2) contra `propio_kf` (v1.1), y el tracker con `propio_kf` contra `propio_kf_v1_1` dentro de la v2 |
| D39.6 | **Configuración secundaria (D38.8):** el mismo manifiesto con `--detector yolo8x_1024`, en el run `v2_det1024`. Las detecciones de test a 1024 se generan en esta visita. Para cada tracker se compara contra la oficial con bootstrap pareado (HOTA, DetA, AssA, IDF1), solo como análisis de sensibilidad: no cambia el ranking ni las conclusiones oficiales |
| D39.7 | Después de la v2 **no se vuelve a evaluar nada en el test de UAVDT**. Cualquier cambio posterior necesita otro conjunto de test (por ejemplo VisDrone-MOT) |

### D39.8 · Resultado de la v2 — 2026-11-30

Corrida con `main` en `9ed8386`. **D39.3 pasó:** tracks idénticos a la v1.1 en los 6 que debían serlo (20/20), solo
cambió `propio_kf` y no hay frames marcados como paralaje. `propio_kf`: HOTA 40.7 → 42.4 (+1.6 [+0.7, +2.8] contra
`propio_kf_v1_1`), AssA +4.0 e IDSW 1 665 → 506. Empata con BoT-SORT, UCMC y ByteTrack. BoT-SORT sigue ganándole a
ByteTrack. P2: el filtro apagado sube el recall entre 0.5 y 1.0 puntos, y los cuatro siguen empatados.
Secundaria a 1024: +4.4 a +5.2 de HOTA para todos (IC que excluye 0). Sube en las tomas altas y baja en las oblicuas
bajas. Detalle: [`docs/resultados-v2.md`](../docs/resultados-v2.md). El test de UAVDT queda cerrado (D39.7).

## D40 · Ablación de Homo-Sort v3 (C1-C7) — fijada 2026-12-03, antes de correrla

Cambios y su porqué: [`docs/cambios-homo-sort-v3.md`](../docs/cambios-homo-sort-v3.md). Manifiesto
`benchmark/diagnostico_v3.yaml`, **solo ajuste**, run `diag_v3`, mismas secuencias, umbrales y detecciones que
`diag_v2b`. Análisis: `benchmark/analisis/ablacion_v3.py`. Guía: [`docs/guia-laboratorio-v3.md`](../docs/guia-laboratorio-v3.md).

| # | Regla |
|---|---|
| D40.0 | **Control:** `propio_A4` tiene que salir idéntico byte a byte a `runs/diag_v2b/propio_A4_tentativos` (30/30). Si no, no se analiza |
| D40.1 | **Partición fija.** El ajuste ya se usó en D32, D36, D37 y D38. Para no sobreajustar, se parte en 20 secuencias de desarrollo y 10 de validación. La partición se sorteó antes de correr, con semilla 40, tomando un tercio de cada grupo de vuelo. **Validación:** M0201, M0206, M0207, M0401, M0402 (oblicua alta), M0202, M0204, M1005 (oblicua baja), M0603, M0703 (cenital). El resto es desarrollo. Se elige mirando solo desarrollo |
| D40.2 | **Regla de elección, en desarrollo.** Los candidatos son A4 (0 cambios), C1 (1) y los acumulados C1a2 … C1a7 (2 a 7). El "mejor" es el de mayor AssA combinado. Un candidato es válido si su AssA no es significativamente peor que el del mejor y su HOTA no es significativamente peor que el de A4 (IC 95 % pareado, D28). De los válidos gana el de menos cambios, y si empatan, el de mayor AssA. **Confirmación en validación:** el elegido tiene que tener ΔAssA ≥ 0 contra A4, y su HOTA no puede ser significativamente peor que el de A4. Si no confirma, Homo-Sort se queda en A4 |
| D40.3 | **Objetivo declarado:** IDSW por debajo de BoT-SORT y AssA ≥ BoT-SORT en ajuste. Se reporta, pero no decide. Ganar en HOTA no es el objetivo, porque con 30 secuencias no se distinguen diferencias menores de ~0.9 |
| D40.4 | Las variantes C1 … C7 por separado son **informativas**: explican qué aporta cada cambio, pero no son candidatas salvo C1. Nada se evalúa en el test de UAVDT (D39.7). C8 (H en vez de GMC) y C9 (ReID) quedan fuera |

### D40.5 · Resultado de la ablación v3 — 2026-12-04 (corrida en la Mac, run `diag_v3_mac`)

**Control:** A4 da las mismas métricas que `diag_v2b` (HOTA 58.90, AssA 65.62 e IDSW 403 en desarrollo), pero no es
idéntica byte a byte: 2 de 30 archivos iguales. En los demás, unas pocas cajas cambian en el segundo decimal (redondeo de
plataforma Mac contra Linux). D40.0 no se cumple en sentido estricto. Se acepta porque las métricas coinciden.

**Con la regla D40 se queda A4.** C1 abre la cadena acumulada y empeora (ΔHOTA −0.79 [−1.27, −0.20], IDSW 403 → 1 033),
así que ningún acumulado queda significativamente por encima de A4. El mejor AssA, C1a5, no basta: A4 sigue siendo válido
con 0 cambios.

Los cambios por separado contra A4, en desarrollo (ΔHOTA con IC, IDSW): **C2 +0.47 [+0.18, +0.73] con IDSW 138**,
**C5 +0.61 [+0.27, +0.92]** y **C6 +0.34 [+0.13, +0.54]** mejoran. C4 y C7 son neutros. C1 y C3 (−0.78 [−1.50, −0.25])
empeoran. Los tres positivos también mejoran en validación. Detalle: `runs/diag_v3_mac/eval/ablacion_v3.csv`.

## D41 · Combinación de C2, C5 y C6 — fijada 2026-12-04, antes de correrla

D40 no probó la combinación de los cambios que mejoran solos. Elegirla ahora es una decisión tomada después de ver los
resultados, así que se fija antes de correr y se declara la fuga.

| # | Regla |
|---|---|
| D41.1 | **Qué se prueba.** Los cambios con ΔHOTA significativamente positivo en **desarrollo** en D40.5 (C2, C5 y C6), acumulados en el orden de su ΔAssA en desarrollo: `propio_A4_C2_dedup` (1 cambio), `propio_A4_C25` (2) y `propio_A4_C256` (3). Manifiesto `benchmark/diagnostico_v3b.yaml`, run `diag_v3b_mac`, en la Mac, solo ajuste |
| D41.2 | **Control:** `propio_A4` y `propio_A4_C2_dedup` tienen que salir idénticos byte a byte a `runs/diag_v3_mac` (misma máquina) |
| D41.3 | **Regla de elección: la misma de D40.2**, con la misma partición. Se elige en desarrollo entre A4, C2, C25 y C256, y la validación confirma. Análisis: `python analisis/ablacion_v3.py runs/diag_v3b_mac runs/diag_v3_mac --d41` |
| D41.4 | **Fuga declarada:** la selección de C2, C5 y C6 usó solo desarrollo, pero los cambios sueltos ya se vieron en validación (D40.5). Por eso la confirmación en validación es más débil que en D40, y el resultado se reporta como optimista. Una confirmación limpia necesita otro conjunto de datos (por ejemplo VisDrone-MOT) |
| D41.5 | El objetivo D40.3 (IDSW < BoT-SORT y AssA ≥ BoT-SORT) se reporta igual y no decide |

### D41.6 · Resultado — 2026-12-04 (run `diag_v3b_mac`)

Control D41.2: A4 y C2 idénticos a `diag_v3_mac` (30/30 cada uno). **Se elige `propio_A4_C25` (A4 + C2 + C5): dedup de
duplicados y Kalman xywh.** C6 no agrega nada encima: ΔAssA contra C25 de −0.00 [−0.03, +0.02], y gana C25 por tener
menos cambios.

| | ΔHOTA contra A4 | ΔAssA contra A4 | IDSW (A4 → C25) |
|---|---|---|---|
| Desarrollo (20) | +1.21 [+0.91, +1.48], gana en 20/20 | +1.78 [+1.25, +2.28] | 403 → 127 |
| Validación (10) | +0.84 [+0.23, +2.05] | +1.14 [+0.26, +2.92] → **confirma** | 74 → 20 |
| Las 30 | +1.10 [+0.74, +1.47] | +1.60 [+0.98, +2.27] | 477 → 147 |

**Objetivo D40.3 cumplido en las tres particiones.** Contra BoT-SORT en las 30: IDSW 147 contra 366, y AssA 69.57
contra 68.47 (ΔAssA +1.10 [+0.28, +2.46]). HOTA 61.74 contra 61.05; esta diferencia no se probó con bootstrap. En
validación, el AssA empata con BoT-SORT (+0.08 [−0.29, +1.01]). Resultado **optimista** por la fuga de D41.4, y medido
solo en ajuste y en la Mac. Falta confirmarlo en datos nuevos (D39.7).

## D42 · Homo-Sort v3 (congelado 4) — 2026-12-04

Homo-Sort (`propio_kf`) queda congelado en la configuración que eligió D41: **A4 (D37) + C2 + C5**.

```yaml
- homo_sort          # equivale a: {nombre: propio_kf, config: {gate_clase: false, match_iou_debil: 0.5, fuse_score: true, confirmar_aparte: true, dedup_iou: 0.85, kalman_xywh: true}}
```

- **Archivo propio:** `VD - Trackers To Real Implementation/homo_sort.py` (`TrackerHomoSort`, `ConfigHomoSort`) contiene solo la v3, sin opciones de diagnóstico. El notebook `Tracker Notebooks/tiempo_real_homo_sort.ipynb` lleva el mismo código, y `demo_tiempo_real.ipynb` y `pruebas.py` lo usan.
- **Histórico:** `tracker_propio.py` (v1 → v2/A4 → C1-C7) y `Historial de desarrollo de trackers/tiempo_real_propio.ipynb` quedan sin cambios de comportamiento. `ConfigPropio()` sigue siendo la v1, y `HOMO_SORT_V3` expresa la v3 con sus opciones.
- **Benchmark:** tracker nuevo `homo_sort` en `correr.py`. `propio_kf` queda para reproducir `v1`, `v1_1`, `v2` y los diagnósticos byte a byte. Un manifiesto futuro usa `- homo_sort`, sin `config`.
- **Comprobación:**
  - `homo_sort` sobre las 30 secuencias de ajuste da tracks idénticos byte a byte a `runs/diag_v3b_mac/propio_A4_C25` (Mac).
  - `pruebas_benchmark.py::prueba_homo_sort_v3` exige que `HOMO_SORT_V3` sea la configuración de `propio_A4_C25` y que `homo_sort.py` dé los mismos tracks que `tracker_propio` con `HOMO_SORT_V3`.
- **Las demás opciones de v3 (C1, C3, C4, C6, C7) quedan en `tracker_propio.py`, apagadas.** Sirven para diagnósticos futuros.
- **Cómo se evalúa:** no hay número limpio. Ajuste se usó para elegir, y el test de UAVDT está cerrado (D39.7). La primera medición limpia de la v3 tiene que hacerse en otro conjunto (por ejemplo VisDrone-MOT), junto con BoT-SORT, ByteTrack y UCMC con la misma política.

## D43 · v3 en test de UAVDT, declarada sesgada — fijada 2026-12-11, antes de correrla

**Excepción a D39.7, decidida por el usuario.** No hay acceso al laboratorio ni a VisDrone-MOT, y se quiere un número
de Homo-Sort v3 comparable con la v2. Se mide en el mismo test de UAVDT, sabiendo que no es una medición limpia.
VisDrone-MOT queda para la v4, en el laboratorio. Manifiesto: `benchmark/v3.yaml`.

| # | Regla |
|---|---|
| D43.1 | **Cuarta corrida sobre el test de UAVDT, declarada sesgada.** El test ya se vio en v1, v1.1 y v2, y la línea de cambios que llevó a la v3 empezó con un diagnóstico motivado por test (D36). Ningún resultado de la v3 sirve para decir que Homo-Sort es mejor que otro tracker: solo puede mostrar si la ventaja vista en ajuste (D41.6) también aparece aquí. La afirmación limpia queda para la v4 |
| D43.2 | **Cambios respecto a la v2, y solo estos:** `homo_sort` (D42) entra al ranking en lugar de `propio_kf` (A4). **Igual que la v2:** las mismas detecciones (las de `runs/v2` y `runs/v2_det1024`, traídas del laboratorio; los 40 `.txt` de test coinciden por sha256 con los `run.json` de la v2), umbrales (D32.1), tramos (D32.3), cámara de UCMC (D32.4), GT (D33), `moving` (D34), filtro de paralaje apagado (D39.1), métricas y bootstrap (D28) |
| D43.3 | **Corre en la Mac, con todos los trackers otra vez.** Mac y Linux no dan tracks idénticos byte a byte (D40.5), así que no se mezclan salidas de las dos máquinas. **Control:** ByteTrack, BoT-SORT, las 3 versiones de UCMC y `propio_kf_v2` (A4 otra vez) tienen que dar las mismas métricas combinadas que en `runs/v2`: diferencia ≤ 0.05 en HOTA, DetA, AssA e IDF1. Si alguno falla, no se analiza hasta revisar |
| D43.4 | **Ranking:** `homo_sort`, ByteTrack, BoT-SORT y `ucmc_grupo_train`. Fuera del ranking: `propio_kf_v2` y `ucmc` como referencias, y `ucmc_oraculo_seq` como cota |
| D43.5 | **Comparaciones pareadas (bootstrap por secuencia, protocolo `todos`):** `homo_sort` contra `propio_kf_v2` (lo que cambió de v2 a v3) y contra BoT-SORT (el mejor de la v2 en HOTA). P1 y P2 igual que en la v2 |
| D43.6 | **Configuración secundaria:** el mismo manifiesto con `--detector yolo8x_1024`, en el run `v3_det1024`, con el mismo control contra `runs/v2_det1024`. Solo análisis de sensibilidad |
| D43.7 | **Reporte:** `docs/resultados-v3.md`, con v2 y v3 lado a lado y la etiqueta **sesgado** en cada tabla de test. Después de la v3 el test de UAVDT vuelve a quedar cerrado |

### D43.8 · Resultado de la v3 — 2026-12-11 (Mac, runs `v3` y `v3_det1024`)

**D43.3 pasó:** los 6 trackers que no cambian repiten las métricas combinadas de la v2 (diferencia máxima 0.001, a 640
y a 1024). Homo-Sort v3: HOTA 43.41, AssA 56.47, IDF1 56.94, IDSW 130. Contra la v2 (A4): HOTA +1.03 [+0.49, +1.89],
AssA +1.93 [+0.76, +3.83], IDSW 506 → 130. **Contra BoT-SORT gana en HOTA (+0.87 [+0.36, +1.42]), AssA (+0.81
[+0.13, +1.70]) e IDF1 (+1.64 [+0.91, +2.38])**; a 1024, HOTA +1.32 [+0.45, +2.16]. P1: el que menos AssA pierde con ego
alto (−4.0), con diferencia confirmada solo contra BoT-SORT. P2 sin cambios. Resultado **sesgado** (D43.1): confirma
en el test ya visto la ventaja de ajuste, pero la afirmación limpia queda para la v4 (VisDrone-MOT). El test de UAVDT
vuelve a quedar cerrado. `reporte.py` ahora incluye `homo_sort` en el ranking. Detalle:
[`docs/resultados-v3.md`](../docs/resultados-v3.md).

## D44 · v4 en VisDrone2019-MOT, el primer test limpio de Homo-Sort v3 — fijada 2026-12-11, antes de descargar el test

**Por qué.** El test de UAVDT está cerrado (D39.7) y la v3 sobre él es sesgada (D43.1). La v4 mide, en datos que nadie
ha visto, si lo elegido en UAVDT se transfiere. Todo se fija antes de descargar test-dev. Guía de la visita al
laboratorio: [`docs/guia-laboratorio-v4.md`](../docs/guia-laboratorio-v4.md). Manifiesto: `benchmark/v4.yaml`
(lo genera el conversor, D44.3).

| # | Regla |
|---|---|
| D44.1 | **Splits.** **test-dev (17 secuencias) es el test**: se corre una sola vez y no se mira ningún resultado suyo antes de la corrida oficial. **val (7) es el ajuste**, solo para comprobar la tubería y medir el DetA del detector; no decide nada. train no se usa. Si el número de secuencias de test-dev no es 17 al descargar, se anota el número real y sigue |
| D44.2 | **Todo congelado desde UAVDT:** Homo-Sort v3 (D42), los demás trackers con sus defaults (D22), detector yolo8x_640 (D38.8), umbrales conf_high 0.20 y conf_low 0.05 (D32.1), `config_comun` de la v3, tramos de ego (D32.3), selección de cámara de UCMC por grupo (D32.4), criterio de `moving` (D34), métricas y bootstrap (D28). Nada se recalibra en VisDrone |
| D44.3 | **Conversor** `benchmark/adaptadores/visdrone.py` → `gt_benchmark/<seq>/gt.txt` y las secuencias de `v4.yaml`. Clases de VisDrone (verificar los ids en el toolkit oficial al descargar): **evaluado `vehicle`** = car (4), van (5), truck (6), bus (9), fusionados (D7); **ignoradas por área** (clase 0 del harness, D8) = región ignorada (0), others (11) y toda caja del GT con score = 0 (verificar el significado del campo en el toolkit); **distractores** = tricycle (7) y awning-tricycle (8); **fuera del GT** = pedestrian (1), people (2), bicycle (3), motor (10). fps: el de la documentación oficial; si no lo da, 30 y se anota. **Comprobación, solo en val:** cajas por clase antes y después de convertir, y 3 frames dibujados con el GT |
| D44.4 | **Toma por secuencia** (cenital, oblicua alta u oblicua baja), etiquetada a mano mirando **solo el primer frame**, para las 24 secuencias de val y test-dev, antes de que existan detecciones. `ucmc_grupo_train` reutiliza la selección de cámara de UAVDT para ese grupo |
| D44.5 | **`moving` para P2** con el flujo de UAVDT (`bench.py moving` + revisión a mano, D34), en test-dev, antes de que existan salidas de trackers. Solo usa el GT |
| D44.6 | **Fuga del detector.** En el laboratorio, antes de detectar: hash perceptual de 64 bits de las imágenes de entrenamiento de `yolo8x_best.pt` contra todos los frames de val y test-dev. Coincidencia = distancia de Hamming ≤ 6. Una secuencia de test-dev con al menos un frame coincidente **se excluye**. Si se excluyen más de 4 de 17, la v4 se detiene y se reabre la decisión del detector. Los frames coincidentes de val se reportan solo como dato. Script: `benchmark/analisis/fuga_detector.py` (con `--prueba` como auto-comprobación) |
| D44.7 | **Dónde corre.** Mac: descarga, conversor, toma y `moving`. Laboratorio, una visita: fuga (D44.6) y detecciones a 640 y 1024 (`detectar_lab.py`, mismos pesos, mismo sha256). Mac: trackers, evaluación y análisis (D43.3 mostró que la Mac reproduce las métricas del laboratorio; los 4 trackers corren en la misma máquina) |
| D44.8 | **Orden:** (1) D44 escrita; (2) GT preparado (D44.3–D44.5); (3) laboratorio: fuga y luego detecciones; (4) ensayo completo en val, que permite ver números pero no decidir; (5) test-dev, una vez. Un error de tubería encontrado en val se arregla y se anota como enmienda D44.x, sin tocar ninguna perilla de los trackers |
| D44.9 | **Ranking:** `homo_sort`, ByteTrack, BoT-SORT y `ucmc_grupo_train`. Fuera del ranking: `propio_kf_v2` (A4) y `ucmc` como referencias, y `ucmc_oraculo_seq` como cota |
| D44.10 | **Hipótesis principal, declarada:** Homo-Sort v3 contra BoT-SORT en HOTA y en AssA, IC 95 % pareado por secuencia, yolo8x_640, protocolo `todos`. **Confirma** si los dos intervalos excluyen el 0 a favor de Homo-Sort; si alguno incluye el 0, no confirma. **Secundarias** (no cambian la conclusión principal): contra ByteTrack y UCMC, P1, P2 y la configuración a 1024 (`v4_det1024`, fuera del ranking, como en D38.8) |
| D44.11 | **Reporte:** `docs/resultados-v4.md`, con v3 (UAVDT, sesgada) y v4 (VisDrone, limpia) lado a lado. Después de la v4, test-dev de VisDrone queda cerrado igual que el test de UAVDT |

### D44.12 · Enmienda: secuencias casi sin vehículos — 2026-12-11, con el GT convertido y antes de detectar

Al convertir (D44.3) aparecieron secuencias de peatones sin vehículos, un caso que D44 no previó. Sin vehículos, HOTA no
está definido, y con un solo track no hay asociación que medir. **Regla:** se excluye toda secuencia con **menos de 5
tracks de vehículo en el GT convertido**. Solo usa el GT; no existen detecciones ni salidas de trackers. La siguiente
secuencia más chica tiene 23 tracks, así que el corte no deja casos en la frontera.

| Secuencia | Split | Tracks de vehículo | Escena (primer frame) |
|---|---|---|---|
| `uav0000086_00000_v` | val | 0 | cancha de básquet |
| `uav0000088_00290_v` | test-dev | 0 | cancha de básquet |
| `uav0000073_00600_v` | test-dev | 1 | calle peatonal |
| `uav0000073_04464_v` | test-dev | 1 | calle peatonal |

Quedan **6 secuencias en val y 14 en test-dev**.

### D44.13 · Enmienda: revisión de `moving` hecha y correcciones al GT oficial de VisDrone — 2026-12-15, antes de detectar

**Revisión (D44.5):** 737 de 908 tracks de vehículo de test-dev revisados a mano, 737 decididos (2 como indecidibles,
que resultaron ser las personas de abajo). Decisiones en `benchmark/revision/decisiones_visdrone/`; `moving.csv`
generado con `bench.py aplicar-revision`. La calibración que calcula es solo informativa: el criterio de D34 sigue
congelado (D44.2).

**Correcciones al GT, como D33 en UAVDT.** La revisión encontró errores de asociación en el GT oficial. Se corrigen
antes de que existan detecciones, mirando solo frames y GT. Archivo: `benchmark/adaptadores/correcciones_visdrone.yaml`;
las aplica `adaptadores/visdrone.py` al escribir `gt.txt` y lleva `moving.csv` a los ids nuevos con el mismo mapa.

| Operación | Qué hace | Casos |
|---|---|---|
| `partir` | desde un frame, el track lleva un id nuevo: otro vehículo con el mismo id | `0000009` t51 (f153), `0000077` t84 (f322), `0000119` t20 (f41: los frames 1–40 son de otro objeto), `0000249_00001` t97 (f322), `0000297_02761` t113 (f373), `0000306` t99 (f334), `0000355` t25 (f322) |
| `aislar` | una sola caja es de otro objeto y pasa a un id nuevo | `0000009` t52 (f86), t53 (f86), t54 (f87); `0000077` t57 (f725), t22 (f254); `0000120` t135 (f238), t145 (f275), t147 (f805) |
| `unir` | dos ids son el mismo vehículo | `0000297_00000` t58 → t51 |
| `a_ignorada` | no es un vehículo: pasa a región ignorada | `0000249_02688` t66 y t88 (personas) |

`0000306` t99 se reportó en f420, pero el track tiene un hueco de f100 a f334 y en f334 la cámara ya está en otra parte
de la calle: se parte en f334, donde reaparece. **Orden obligatorio:** primero `aplicar-revision` (ids originales),
después el conversor. Correr el conversor otra vez no cambia nada (comprobado: `gt.txt` y `moving.csv` idénticos).
Comprobación: en las 14 secuencias, cada caja de vehículo del GT corregido tiene su `moving` y viceversa, sin duplicados.

### D44.14 · Resultado de la etapa del laboratorio — 2026-12-15

Descarga, fuga y detecciones en el laboratorio con el prompt de `docs/guia-laboratorio-v4.md`. Frames completos (7
secuencias y 2 846 frames en val, 17 y 6 635 en test-dev) y pesos con el sha256 esperado.

- **Fuga (D44.6): ninguna.** El `dataset.yaml` del detector estaba en la ruta de su firma y tiene **17 990 imágenes**
  (el ADR 0002 hablaba de ~1 700; el número real es este). Ningún frame de val ni de test-dev coincide: la distancia de
  Hamming mínima es 10 (umbral 6), en val `uav0000182` y en test-dev `uav0000120` y `uav0000370`. No se excluye nada;
  test-dev queda en 14 secuencias (D44.12). Detalle: `fuga_v4.csv` en `datos/detecciones_visdrone/`.
- **Detecciones:** yolo8x a 640 y a 1024, conf 0.05, iou 0.7, en las 24 secuencias. Paquete
  `det_visdrone_v4.tgz` (sha256 `9d16a0f3…5b37e`) verificado en la Mac archivo por archivo (53/53) e importado para las
  20 secuencias de `v4.yaml`.

### D44.15 · Enmienda: cámaras de UCMC en VisDrone — 2026-12-15, encontrada en el ensayo en val (D44.8)

El ensayo en val falló al arrancar: `ucmc_grupo_train` busca su cámara en `runs/v1_ajuste/barrido/seleccion.csv` por
nombre de secuencia, y ahí solo están las de UAVDT. Error de tubería, sin ningún resultado visto. Se arregla así, sin
tocar ningún tracker:

- **`ucmc_grupo_train`:** en UAVDT, `grupo_train` es una sola cámara por grupo (cenital: pitch 5°, 50 m; oblicua alta:
  40°, 80 m; oblicua baja: 60°, 25 m; hfov 74°). Cada secuencia de VisDrone toma la de su grupo (D44.4), que es lo que
  pedían D44.2 y D44.4. `adaptadores/visdrone.py` la escribe en `runs/v4_seleccion/seleccion.csv` y comprueba que en
  UAVDT haya una sola cámara por grupo.
- **`ucmc_oraculo_seq` sale de la v4.** Elige la mejor cámara de cada secuencia con su propio GT; en VisDrone haría
  falta un barrido de cámara contra el GT de test-dev que D44 no planeó. Era solo una cota fuera del ranking (D44.9);
  no cambia la hipótesis principal ni el ranking.

### D44.16 · Ensayo en val terminado y análisis fijado — 2026-12-15, antes de correr test-dev

Con D44.15, el ensayo corre completo a 640 (`runs/v4_val`) y a 1024 (`runs/v4_val_det1024`): 6 trackers × 6
secuencias × 4 protocolos, sin errores. En ajuste el harness no calcula filas combinadas, bins ni P2 (D14), así que el
reporte no se genera ahí; en test sí. **El análisis de la hipótesis principal queda fijado en código antes de test-dev:**
`benchmark/analisis/v4.py` (veredicto CONFIRMA / NO CONFIRMA de D44.10, más las secundarias), ensayado en val. Los
números de val no deciden nada (D44.1).

### D44.17 · Resultado de la v4 — 2026-12-15 (Mac, runs `v4` y `v4_det1024`, corrida única de test-dev)

**La hipótesis principal (D44.10) CONFIRMA:** Homo-Sort v3 contra BoT-SORT, HOTA **+1.76 [+1.10, +2.30]** (12/14) y
AssA **+3.30 [+2.18, +4.34]** (14/14). Homo-Sort v3: HOTA 34.43, AssA 48.93, IDF1 43.37, IDSW 193 (BoT-SORT 32.67,
45.63, 40.31, 307). Secundarias: contra UCMC por grupo el HOTA empata (+0.53 [−0.43, +1.29]) con AssA +3.75 [+2.04,
+5.59] y DetA −1.26 [−1.95, −0.64]; contra ByteTrack +7.26 [+4.94, +10.27]; contra la v2 (A4) +1.23 [+0.93, +1.62],
14/14. A 1024: contra BoT-SORT +2.56 [+1.62, +3.72]; el detector a 1024 no mejora a ningún tracker en VisDrone (ΔHOTA
entre −0.5 y −2.5, ningún IC excluye 0). P1: sin diferencias confirmadas entre trackers (9 videos). P2: F1 75–81, IC
traslapados. Es la primera afirmación limpia del benchmark: **Homo-Sort v3 supera a BoT-SORT en datos que no se usaron
para nada**. Test-dev de VisDrone queda cerrado (D44.11). Detalle: [`docs/resultados-v4.md`](../docs/resultados-v4.md). El límite de D44.6 (la v4 se detiene si la fuga excluye más de 4) se
mantiene en números absolutos, contado sobre las 14. Las excluidas no entran a `v4.yaml`; `adaptadores/visdrone.py` las
filtra con `MIN_TRACKS = 5`.

## D45 · Diagnóstico: ¿la ventaja de Homo-Sort viene de los duplicados del detector? — fijada 2026-12-15, antes de correrlo

**Por qué.** `docs/investigacion-v4-lectura-detector.md` encontró que el NMS del detector es por clase: el mismo auto
sale como `car` y como `truck`, y el 14.5 % de las detecciones de test-dev tiene una gemela con IoU > 0.7. El dedup de
Homo-Sort v3 (C2) borra tracks duplicados; si parte de su ventaja sobre BoT-SORT (D44.17) es limpiar ese defecto del
detector y no tracking, la ventaja debería achicarse con detecciones sin duplicados.

| # | Regla |
|---|---|
| D45.1 | **Solo VisDrone val** (las 6 secuencias de ajuste de `v4.yaml`). Test-dev está cerrado (D44.11). Es un diagnóstico: no cambia el detector oficial ni el resultado de la v4 |
| D45.2 | **Detecciones sin duplicados:** las mismas de `detecciones_visdrone/yolo8x`, con un NMS sin clase añadido (greedy por confianza, IoU 0.7, el mismo umbral del detector), en `detecciones_visdrone/yolo8x_agn` (`analisis/nms_agnostico.py`). Como el NMS por clase ya quitó lo que la misma clase cubre, aplicarlo después equivale a NMS sin clase desde el principio |
| D45.3 | **Corrida:** los mismos 6 trackers de `v4.yaml` y la misma configuración, run `v4_val_agn`, contra `v4_val` (ya corrido en D44.16) |
| D45.4 | **Lectura:** se compara ΔHOTA y ΔAssA (Homo-Sort − BoT-SORT, pareado por secuencia) con y sin duplicados. Con 6 secuencias los IC son anchos: se lee el **cambio del delta**, no la significancia. Si el delta de HOTA baja más de la mitad, la conclusión de D44.17 queda en duda y hay que revisar la v4 con este NMS; si baja menos, se anota como matiz |

### D45.5 · Resultado — 2026-12-15 (Mac, runs `v4_val` y `v4_val_agn`, `analisis/nms_d45.py`)

El NMS sin clase quita entre 0.4 % y 24.6 % de las detecciones por secuencia de val.

| Homo-Sort v3 contra… | ΔHOTA original → sin duplicados | ΔAssA original → sin duplicados |
|---|---|---|
| BoT-SORT | +1.45 [+0.55, +2.88] → **+1.41 [+0.40, +3.01]** | +3.87 → +3.69 |
| v2 (A4, sin dedup) | +2.21 [+0.96, +3.20] → +1.46 [+0.29, +2.75] | +4.51 → +1.97 [−0.42, +3.21] |

- **La ventaja sobre BoT-SORT casi no cambia** (−3 % del delta de HOTA): por la regla D45.4 es un matiz, y la
  conclusión de D44.17 se sostiene. Homo-Sort v3 y BoT-SORT dan prácticamente lo mismo con y sin duplicados (35.21 →
  35.18 y 33.48 → 33.36 de HOTA medio): los dos ya los manejaban.
- **Los que sí sufrían los duplicados** son los trackers sin dedup: la v2 (A4) sube de 33.18 a 33.87 de HOTA (AssA
  51.9 → 55.5, IDSW 88 → 24) y UCMC por grupo de 34.84 a **36.13** (AssA 49.1 → 53.2). Con detecciones sin
  duplicados, UCMC queda por encima de Homo-Sort en val (36.13 contra 35.18). Así que parte de la mejora de la v3 sobre
  la v2 era limpiar duplicados del detector (C2), y el empate de HOTA con UCMC en la v4 probablemente esconde una
  desventaja que los duplicados le causaban a UCMC.
- **Consecuencia:** usar NMS sin clase en el detector oficial es una mejora de la tubería para la siguiente versión
  (v5), no un cambio a la v4. Con 6 secuencias los IC son anchos: es un diagnóstico, no una conclusión.

## D46 · Diagnóstico: ¿los umbrales de confianza de UAVDT afectaron la v4? — 2026-12-15 (solo val)

Detalle y regla de lectura (escrita en el documento antes de correr): [`docs/investigacion-umbrales-v4.md`](../docs/investigacion-umbrales-v4.md).
Script `analisis/umbrales_d46.py`; manifiestos `diagnostico_v4_umbrales*.yaml` (copias de `v4.yaml` que solo cambian
`conf_high`); runs `v4_val_umbrales*`. La repetición con 0.20 reproduce `v4_val` byte a byte.

- **Recalibrado en val con la regla D21/D32.1:** `conf_high` = `conf_low` = 0.05. El máximo de F1 cae en el piso de la
  caché, así que la regla queda en un punto degenerado y **desaparece la segunda ronda de asociación**.
- **Homo-Sort − BoT-SORT (ΔHOTA, val):** 0.05 → **+0.33** [+0.02, +0.57]; 0.10 → +1.28; 0.20 (oficial) → +1.45;
  0.30 → +1.19; 0.50 → +1.25. ΔAssA positivo con IC > 0 en todos los puntos. El signo no cambia nunca.
- **Veredicto por la regla:** con los umbrales recalibrados la ventaja en HOTA cae a menos de la mitad, así que la
  conclusión de D44.17 queda **condicionada a asociar en dos rondas** (`conf_high` > `conf_low`); con dos rondas
  (0.10–0.50) se mantiene entre el 82 y el 100 % de la oficial.
- **Mecanismo (código):** Homo-Sort, BoT-SORT y ByteTrack solo aceptan una pareja en la primera ronda si
  IoU × confianza ≥ 0.2; UCMC no usa la confianza para asociar, y bajar `conf_high` lo favorece: contra UCMC por
  grupo el ΔHOTA pasa de +0.58 (0.20) a −1.48 (0.05). Contra ByteTrack la ventaja es robusta (+3.9 a +5.3).
- Ningún umbral sube el HOTA de Homo-Sort por encima del oficial: los umbrales no explican el HOTA bajo de la v4.
  Para una v5, la regla D21 debe exigir `conf_high` > `conf_low` o calibrar de otra forma.

## D47 · Diagnóstico: detector perfecto y detector simulado — fijada 2026-12-15, antes de correrlo (solo val)

**Pregunta.** ¿Cuánto HOTA se puede ganar con un mejor detector, y Homo-Sort sigue ganando cuando la detección es buena?

| # | Regla |
|---|---|
| D47.1 | **Solo VisDrone val** (6 secuencias de ajuste de `v4.yaml`), mismos trackers y configuración de la v4. Manifiesto `diagnostico_v4_oraculo.yaml`; detecciones generadas por `analisis/detector_oraculo.py` |
| D47.2 | **Detector perfecto (`gt100`):** cada caja de vehículo del GT corregido es una detección con confianza 1.0. Sin regiones ignoradas ni distractores |
| D47.3 | **Detector simulado (`gt75`, `gt50`, `gt25`):** del mismo GT se conserva al azar el 75, 50 o 25 % de las cajas (independiente por caja, semilla 0), con el centro desplazado y el tamaño escalado con ruido normal de σ = 5 % del lado. Confianza 1.0. No imita falsos positivos: mide solo cuánto pesa el recall |
| D47.4 | **Lectura:** (a) el techo es el HOTA de cada tracker con `gt100`; (b) la curva HOTA contra recall de `gt25`→`gt100` dice cuánto rinde cada punto de recall; (c) se compara Homo-Sort − BoT-SORT en cada nivel. Si con `gt100` o `gt75` la ventaja cambia de signo, la conclusión de la v4 vale solo para detectores débiles. Con 6 secuencias se lee la dirección, no la significancia |

### D47.5 · Resultado — 2026-12-15 (Mac, runs `v4_val_gt25` … `v4_val_gt100`, `analisis/oraculo_d47.py`)

| HOTA medio en val | real (yolo8x) | gt25 | gt50 | gt75 | gt100 |
|---|---|---|---|---|---|
| Homo-Sort v3 | 35.21 | 8.99 | 34.11 | 59.36 | **95.36** |
| BoT-SORT | 33.48 | 16.11 | 39.35 | 61.40 | 94.41 |
| UCMC por grupo | 34.84 | 12.48 | 36.19 | 56.99 | 92.57 |
| ByteTrack | 29.06 | 11.97 | 31.50 | 52.22 | 83.62 |

- **Techo:** con detección perfecta Homo-Sort llega a 95.4 de HOTA (LocA 97.5) y sigue ganando a BoT-SORT (+0.96
  [+0.57, +1.51], 6/6), a UCMC (+2.63) y a ByteTrack (+9.78). Casi toda la distancia hasta 100 es del detector.
- **Por la letra de D47.4 la regla se dispara:** con `gt75` Homo-Sort pierde contra BoT-SORT (−1.99 [−4.17, −0.07]),
  y también con `gt50` (−5.03) y `gt25` (−6.53).
- **Pero el detector simulado no se parece al real en lo que importa.** Los fallos del detector real son persistentes:
  P(detectado en t | detectado en t−1) = **0.92** con recall 0.27; en la simulación son independientes por frame (0.25
  en `gt25`, 0.51 en `gt50`). Con detecciones que parpadean, Homo-Sort saca muy poco de lo que recibe (DetRe 6.8 con
  `gt25` contra 16.4 de BoT-SORT) y la v2 (A4) se comporta igual (8.77 de HOTA), así que viene del diseño previo a la
  v3 (confirmación de tracks), no de C2/C5 — hipótesis no medida.
- **Lectura:** la conclusión de D44.17 se sostiene con el detector real y con el perfecto; no se sostiene con
  detecciones que parpadean al azar. **Homo-Sort es más frágil que BoT-SORT ante el parpadeo**, y eso importa si un
  detector futuro es más inestable frame a frame. Para cerrar la duda falta simular fallos persistentes (caída de
  Markov con P(d|d) ≈ 0.92 y el recall de cada nivel) antes de dar por buena la curva.

### D47.6 · Detector simulado con fallos persistentes — fijada 2026-12-15, antes de correrlo (solo val)

| # | Regla |
|---|---|
| D47.6.1 | **Fallos persistentes (`gtm75`, `gtm50`, `gtm25`):** para cada track del GT, una cadena de Markov de dos estados (detectado / perdido) a lo largo de sus frames, con P(detectado en t \| detectado en t−1) = **0.92** (lo medido en el detector real, D47.5) y P(detectado \| perdido) elegida para que el recall estacionario sea 75, 50 o 25 %. Primer frame: detectado con probabilidad igual al recall. Mismo ruido de caja (σ = 5 %), confianza 1.0, semilla 0, sin falsos positivos |
| D47.6.2 | **Comprobación antes de correr:** en las cajas generadas, el recall y P(d\|d) tienen que quedar a ±0.03 de lo pedido |
| D47.6.3 | **Lectura (la misma de D47.4):** si con `gtm75` la ventaja de Homo-Sort sobre BoT-SORT cambia de signo, su ventaja depende de detectores débiles; si no, la pérdida de D47.5 se atribuye al parpadeo y no a la cantidad de detección. Se lee la dirección, no la significancia |

### D47.7 · Resultado — 2026-12-15 (Mac, runs `v4_val_gtm25` … `gtm75`, `analisis/oraculo_d47.py`)

Comprobación D47.6.2 pasada: recall 0.772 / 0.518 / 0.264 y P(d\|d) 0.923 / 0.920 / 0.922.

| HOTA medio en val | gtm25 | gtm50 | gtm75 | gt100 |
|---|---|---|---|---|
| Homo-Sort v3 | 21.08 | 38.84 | 63.73 | 95.36 |
| BoT-SORT | 20.22 | 38.71 | 63.11 | 94.41 |
| UCMC por grupo | 18.94 | 36.13 | 58.07 | 92.57 |
| ByteTrack | 18.43 | 32.62 | 52.23 | 83.62 |

- **Con fallos persistentes Homo-Sort no pierde contra BoT-SORT en ningún nivel:** ΔHOTA +0.68 (gtm25), +0.22
  (gtm50), +0.55 (gtm75), con IC que incluyen 0; con `gt100`, +0.96 [+0.57, +1.51]. Contra UCMC y ByteTrack gana en
  todos los niveles con IC > 0.
- **Veredicto por D47.6.3:** el signo no cambia con `gtm75`, así que la derrota de D47.5 se atribuye al **parpadeo**,
  no a la cantidad de detección. La ventaja de Homo-Sort no depende de tener un detector débil; sobre BoT-SORT se
  achica a un empate cuando la detección mejora de forma realista, y vuelve a ser clara con detección perfecta.
- **Curva HOTA contra recall (fallos persistentes):** ~21 → ~39 → ~64 → ~95 para recall 25 → 50 → 75 → 100 %. El
  detector real da 35 de HOTA con recall 27 %: sus fallos se concentran en casos difíciles (vehículos chicos y
  secuencias enteras), no se reparten parejo como en la simulación, así que la curva sirve como orden de magnitud.
- **Consecuencia para el detector:** cada 25 puntos de recall (con fallos persistentes) valen del orden de +20 a +30
  de HOTA, mucho más que cualquier cambio de tracker medido. Entrenar el detector es la palanca principal.

## D48 · Homo-Sort v3.5: tentativos que toleran huecos — fijada 2026-12-15, antes de correrla

**Por qué (D47.5, D47.7).** Con detecciones que parpadean, Homo-Sort casi no confirma tracks: un tentativo necesita
`min_hits` = 4 detecciones y **muere al primer frame sin pareja** (`homo_sort.py` l. 218). Con parpadeo al 25 %, 4
seguidas salen ~0.25³ ≈ 1.6 % de las veces; BoT-SORT confirma con 2 seguidas. Confirmar antes (C1, `activar_hits` 2)
ya se probó en D40 y empeoró (ΔHOTA −0.79, IDSW 403 → 1 033): se mantiene la exigencia de 4 detecciones y solo se
toleran huecos.

| # | Regla |
|---|---|
| D48.1 | **Candidatos, sobre `HOMO_SORT_V3`:** `v3` (control); **C10a1** `gracia_tentativo=1` (un tentativo sobrevive 1 frame sin pareja); **C10a2** `gracia_tentativo=2`; **C10b** `ventana_tentativo=6` (un tentativo sobrevive sin pareja mientras tenga ≤ 6 frames de vida; si no llegó a 4 detecciones, muere). Las detecciones no se reinician al fallar, así que "4 detecciones" pasa a poder ser con huecos. Opciones nuevas en `tracker_propio.py`, apagadas por defecto; `homo_sort.py` no se toca hasta elegir |
| D48.2 | **Control:** `propio_kf` con `HOMO_SORT_V3` tiene que dar tracks idénticos byte a byte a `homo_sort` en todas las corridas de esta ablación. Si no, no se analiza |
| D48.3 | **Datos (todos de desarrollo; ningún test):** (a) ajuste de UAVDT, 30 secuencias con la partición de D40.1 (20 desarrollo, 10 validación), detector real yolo8x_640; (b) val de VisDrone (6), con el detector real y con los simulados de D47: `gt25` y `gt50` (parpadeo) y `gtm50` (fallos persistentes) |
| D48.4 | **Regla de elección (desarrollo de UAVDT + val de VisDrone), ΔHOTA contra `v3`, IC 95 % pareado (D28):** un candidato es **válido** si (i) en desarrollo de UAVDT y (ii) en val de VisDrone con el detector real **no es significativamente peor** (IC superior ≥ 0), (iii) en `gtm50` tampoco, y (iv) **mejora con parpadeo**: ΔHOTA > 0 con IC inferior > 0 en `gt50`. Entre los válidos gana el de mayor ΔHOTA en `gt50`; si dos quedan a menos de 0.3, el más simple (C10a1 < C10a2 < C10b). Si ninguno es válido, Homo-Sort se queda en la v3 |
| D48.5 | **Confirmación:** en validación de UAVDT (las 10 de D40.1) el elegido no puede ser significativamente peor que `v3` en HOTA. Si confirma, se congela como **Homo-Sort v3.5** en otra decisión (D49), igual que D42 |
| D48.6 | **Alcance:** es desarrollo. Un número limpio de la v3.5 necesita un test nuevo (por ejemplo VisDrone-MOT train partido por video, con la revisión de fuga de D44.6); los dos tests usados están cerrados |

### D48.7 · Resultado — 2026-12-15 (Mac, runs `diag_v35_uavdt` y `diag_v35_vis_*`, `analisis/v35_d48.py`)

**Control D48.2 pasado:** `propio_v3` = `homo_sort` byte a byte en las 6 corridas (20 + 10 + 4 × 6 secuencias).

| ΔHOTA contra la v3 | UAVDT desarrollo | UAVDT validación | VisDrone real | VisDrone `gtm50` | VisDrone `gt50` | VisDrone `gt25` |
|---|---|---|---|---|---|---|
| C10a1 (gracia 1) | −0.01 | −0.01 | +0.16 | +0.03 | +4.49 | +4.37 |
| **C10a2 (gracia 2)** | **−0.00 [−0.07, +0.10]** | **+0.03 [−0.04, +0.23]** | **+0.32 [+0.01, +0.71]** | +0.05 | **+5.33 [+3.87, +6.88]** | +5.95 |
| C10b (ventana 6) | +0.00 | +0.02 | +0.20 | +0.05 | +5.04 | +5.83 |
| *Referencia:* BoT-SORT | −0.98 | +0.01 | −1.45 | −0.22 | +5.03 | +6.53 |

- **Los tres candidatos son válidos; por D48.4 gana C10a2** (mayor ΔHOTA en `gt50`; C10b queda a 0.29 pero es menos
  simple). **D48.5 confirma** en validación de UAVDT (+0.03 [−0.04, +0.23]).
- **Lo que gana:** con parpadeo, Homo-Sort pasa de perder contra BoT-SORT a igualarlo o superarlo (`gt50`: 39.68 contra
  39.35); con el detector real y con fallos persistentes no cambia casi nada (UAVDT ±0.1, VisDrone +0.3).
- **Lo que cuesta (no lo mide la regla, que es en HOTA):** con el detector real de VisDrone el **AssA baja −1.15
  [−2.46, −0.33]** y suben las cajas de salida (FP 1 316 → 1 440); en UAVDT los cambios de etiqueta suben 147 → 162
  (AssA −0.07, sin diferencia significativa). C10a2 cambia un poco de asociación por detección: confirma más tracks,
  algunos falsos o partidos.
- **Pendiente de decidir (D49):** congelar C10a2 como Homo-Sort v3.5 según D48.5, sabiendo el costo en AssA. Sin test
  limpio nuevo, la v3.5 no tiene número reportable (D48.6).

## D49 · Homo-Sort v3.5 congelada como alternativa; la v3 sigue siendo la principal — 2026-12-15

Decisión del usuario tras D48.7: **se congela C10a2 como Homo-Sort v3.5, pero el trabajo sigue sobre la v3**, que es
más estable en asociación con el detector actual (con la v3.5, el AssA en VisDrone real baja −1.15 y los IDSW de UAVDT
suben 147 → 162).

- **v3.5 = v3 + `gracia_tentativo` 2** (un tentativo sobrevive hasta 2 frames sin pareja). Queda como la constante
  `HOMO_SORT_V35` en `tracker_propio.py`; en un manifiesto: `{nombre: propio_kf, config: <HOMO_SORT_V35>}`.
  `pruebas_benchmark.py::prueba_homo_sort_v35` exige que sea exactamente `propio_v3_C10a2` de D48 y que solo difiera
  de la v3 en esa opción.
- **No cambia:** `homo_sort.py`, los notebooks y el tracker `homo_sort` del benchmark siguen siendo la v3 (D42). La
  prueba de D42 sigue pasando: el código nuevo de C10, apagado, deja la v3 idéntica.
- **Cuándo retomarla:** si un detector futuro resulta inestable frame a frame (parpadeo), la v3.5 es la candidata a
  reemplazar a la v3. Necesitaría un test limpio nuevo para reportarla (D48.6).

## Abiertas (decidir antes de anotar / reportar)

| # | Pregunta | Opciones |
|---|---|---|
| A1 | ~~¿Qué clips/tramos anotar?~~ **Obsoleta (D18): no se anota, se usa UAVDT** | Propuesta del informe: vigia_4 (rápido), tramo de vigia_1 (suave), tramo de vigia_9 o 10 (oblicuo), vigia_5 (estacionario) |
| A2 | ¿Ajustar hiperparámetros? **v1: no (D22)**; abierta para después | (a) solo defaults; (b) mismo presupuesto (p. ej. 100 pruebas Optuna) para los 4 en VisDrone/UAVDT `val` o en clips VIGIA reservados que no se reportan |
| A3 | ~~¿Agregar VisDrone-MOT / UAVDT?~~ **Resuelta: UAVDT (D18); VisDrone después de la v1** | Necesitan un conversor a este formato de GT (clases 0/11 → ignoradas) y un detector entrenado en VisDrone |
| A4 | Incertidumbre con pocos clips | Bootstrap por bloques temporales (5–10 s) dentro de cada clip (pendiente de implementar) |
| A5 | Tamaño de objeto | Estratificar por área de caja (<16², 16–32², 32–64², >64² px) — pendiente |
| A6 | Baselines extra | OC-SORT / BoostTrack de BoxMOT o Roboflow `trackers`, etiquetados como baselines y con la misma política de salida |
| A7 | hfov por dron | Hoy 82° por defecto en `CamaraUCMC`, probablemente el FOV **diagonal** de la ficha DJI; el horizontal en 16:9 sería ~70–74°. El barrido usa 74° (D17.1) y desde 2026-11-23 `secuencias.yaml` también (`ucmc.hfov_deg: 74`), para que `ucmc` y `ucmc_grupo_train` solo difieran en la cámara elegida; falta decidir si se corrige el default del `.py` |
| A8 | ~~fps real de VIGIA~~ **Obsoleta: UAVDT es 30 fps** | Se toma el del archivo; confirmar que no hay frames duplicados/variables |
