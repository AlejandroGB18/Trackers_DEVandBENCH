# Cambios de Homo-Sort v3 · C1 a C7

Implementación de los cambios propuestos en [`investigacion-homo-sort.md`](investigacion-homo-sort.md) §1.5. Todo está
en `VD - Trackers To Real Implementation/tracker_propio.py`. Cada cambio es **una opción de `ConfigPropio` que viene
apagada**: con los valores por defecto el tracker es A4 (D37) sin cambios. El experimento en ajuste está en
`benchmark/diagnostico_v3.yaml`.

## En una página

| # | Opción | Qué cambia | Por qué |
|---|---|---|---|
| C1 | `activar_hits: 2` | Un track nuevo queda protegido por el buffer de 1 s desde el 2.º acierto, no desde el 4.º. La salida sigue pidiendo 4 | Un vehículo chico que el detector pierde una vez en sus primeros frames hoy muere y renace con otro ID |
| C2 | `dedup_iou: 0.85` | Si un track con detección y uno perdido se encuentran encima del mismo vehículo, se borra el más joven | El defecto histórico de Homo-Sort eran duplicados sobre el mismo vehículo |
| C3 | `debil_solo_vivos: true` | La ronda de detecciones débiles solo se ofrece a tracks que se vieron en el frame anterior | Un track perdido cuya predicción derivó puede revivir pegándose a una detección débil del vecino |
| C4 | `congelar_tamano: true` | Mientras el track está perdido, el Kalman deja de extrapolar su tamaño | En 1 s sin detección, la caja predicha crece o encoge sola y deja de coincidir con el vehículo cuando reaparece |
| C5 | `kalman_xywh: true` | Kalman con estado (centro, ancho, alto), como BoT-SORT, en vez de (centro, aspecto, alto) | Desde arriba, un vehículo que gira cambia de aspecto (≈2 → ≈0.5); el modelo actual casi congela el aspecto |
| C6 | `nsa: true` | El ruido de la medida se multiplica por (1 − conf), con piso 0.05 | Una detección segura debe corregir más el estado que una dudosa; con umbrales de 0.05–0.20 hay muchas dudosas |
| C7 | `recuperacion_oc: true` | OCR y ORU de OC-SORT, en coordenadas estabilizadas con H | Tras un hueco del detector, la predicción del Kalman se va lejos del vehículo y el estado queda mal al reencontrarlo |

**Qué no se hizo:**
- **C8 (jacobiano local de H)** entra en la integración de la homografía, porque cambia cómo se aplica H.
- **C9 (ReID)** queda condicionado a los resultados de C1–C7 (decisión del 2026-12-02). Para compararlo de forma justa
  habría que correr BoT-SORT también con ReID.

## 1. El punto de partida

Con el mismo detector y casi el mismo DetA, Homo-Sort tiene **70 % más cambios de identidad que BoT-SORT** (IDSW 506
contra 298 en la v2) y AssA 1.1 puntos menor. La investigación encontró que en el benchmark BoT-SORT corre **sin ReID**,
así que la diferencia no viene de la apariencia. Viene de la **gestión de tracks** (cuándo nace, cuándo se protege,
cuándo se borra un track) y, en menor medida, del **modelo del Kalman**. Es la misma familia de problemas que en D36
dio la mejora más grande (H4: +4.3 AssA en ajuste).

Los siete cambios copian mecanismos **publicados** (Ultralytics 8.4.192, BoT-SORT, StrongSORT, OC-SORT) con sus
valores por defecto. No se ajusta ningún número con los datos (D16, D22).

## 2. Cada cambio: qué, por qué y cómo se comprobó

### C1 · Activar a los 2 aciertos, emitir a los 4

- **Antes:** un track nuevo es "tentativo" hasta 4 aciertos seguidos. Si el detector falla una sola vez en esos frames,
  el track muere. Cuando el vehículo vuelve a detectarse, nace otro track con otro ID.
- **Ahora:** desde el 2.º acierto el track deja de ser tentativo. Entra en la ronda principal y, si se pierde, sobrevive
  1 s con su predicción, como cualquier track confirmado. **No se emite** hasta tener 4 aciertos (`min_hits`, D6), así
  que la política de salida común a los cuatro trackers no cambia.
- **Por qué:** es lo que hacen ByteTrack y BoT-SORT (`is_activated` al 2.º acierto). El detector recupera solo el 11 %
  de los vehículos < 16 px y el 74 % de los de 16–32 px (`detector-v2.md`). En test, el 75 % de los vehículos mide
  menos de 32 px. En esos vehículos, fallar una vez en los primeros 4 frames es lo normal, no la excepción.
- **Riesgo:** un falso positivo que aparece 2 veces seguidas queda vivo 1 s. No se emite si no llega a 4 aciertos, pero
  puede robar detecciones a un track real durante ese tiempo.
- **Prueba:** vehículo detectado, falla en el 3.er frame y sigue. A4 emite 2 IDs; con C1, 1 ID.

### C2 · Eliminar duplicados entre tracks activos y perdidos

- **Antes:** nada impide que un track perdido y otro activo queden uno encima del otro sobre el mismo vehículo. Cuando
  el perdido se recupera, el vehículo cambia de ID de ida y vuelta.
- **Ahora:** al final de cada frame, si un track con detección y uno perdido tienen IoU > 0.85, se borra el de vida más
  corta (último acierto − primero). En caso de empate se borra el activo. Es `remove_duplicate_stracks` de Ultralytics,
  con su umbral (distancia 0.15).
- **Por qué:** el diagnóstico de la v1 (`diagnostico-propio-kf.md` §1) encontró justamente duplicados encima del mismo
  vehículo. C1 los puede volver más frecuentes, porque más tracks sobreviven perdidos; C2 es su contrapeso natural.
- **Prueba:** un perdido viejo y uno activo nuevo en el mismo lugar → queda el viejo.

### C3 · La ronda débil solo para tracks vivos

- **Antes:** después de la ronda de detecciones fuertes, todos los tracks sin pareja, **incluidos los perdidos**,
  compiten por las detecciones débiles (conf 0.05–0.20).
- **Ahora:** solo compiten los que tuvieron detección en el frame anterior.
- **Por qué:** así lo hacen ByteTrack y BoT-SORT. La ronda débil sirve para no perder un vehículo que **sigue visible**
  cuando su confianza baja (oclusión parcial, desenfoque). Un track perdido tiene una predicción cada vez más incierta;
  dejarlo revivir con una detección débil, que muchas veces es de un vecino, cambia de vehículo sin que se note.
- **Riesgo:** un vehículo que reaparece con poca confianza tarda un frame más en reasociarse (necesita una fuerte o
  esperar a C7).
- **Prueba:** track confirmado, se pierde 1 frame y aparece una débil encima. A4 lo revive; con C3, no.

### C4 · Congelar el tamaño mientras el track está perdido

- **Antes:** sin detección, el Kalman sigue aplicando las cuatro velocidades, incluidas las de aspecto y alto.
- **Ahora:** si el track está perdido, esas velocidades se ponen en 0 antes de predecir. En el estado actual son la del
  aspecto y la del alto; con C5, las del ancho y el alto, igual que BoT-SORT.
- **Por qué:** la velocidad de tamaño viene del ruido de unos pocos frames. Extrapolada durante 30 frames, deforma la
  caja predicha y baja el IoU justo cuando el vehículo reaparece. ByteTrack congela el alto y BoT-SORT ancho y alto.
- **Prueba:** un vehículo que crecía 1 px/frame se pierde 5 frames: con C4 la caja predicha deja de crecer.

### C5 · Kalman con estado (x, y, w, h)

- **Antes:** estado (centro, aspecto, alto). El ruido del aspecto es fijo y muy chico (1e-2 en posición, 1e-5 en
  velocidad), así que el filtro casi no deja cambiar el aspecto.
- **Ahora:** clase `KalmanXYWH` con el estado de BoT-SORT. El ruido de x y de w es proporcional al ancho, y el de y y h
  al alto, con los mismos pesos (1/20 y 1/160) que `KalmanFilterXYWH` de Ultralytics. La estabilización con H escala
  ancho, alto y sus velocidades.
- **Por qué:** el paper de BoT-SORT (§3.1) lo justifica con +0.24 HOTA en MOT17, con peatones que casi siempre están
  verticales. Visto desde arriba, un vehículo que gira pasa de aspecto ≈2 a ≈0.5, y un modelo que casi congela el
  aspecto tarda en seguirlo. Que aquí ayude más que en MOT17 es una inferencia: hay que medirlo.
- **Prueba:** la estabilización con un zoom ×2 duplica centro, ancho y alto.

### C6 · NSA: la confianza ajusta el ruido de la medida

- **Antes:** todas las detecciones corrigen el Kalman con el mismo ruido.
- **Ahora:** el ruido de la medida se multiplica por `max(1 − conf, 0.05)`.
- **Por qué:** StrongSORT (§III-B) reporta +0.4 HOTA en MOT17. El piso de 0.05 es el que trae Ultralytics en su
  Kalman (`project`), aunque sus trackers no lo activan. Sin piso, una detección de conf ≈ 1 tendría ruido ≈ 0 y el
  filtro copiaría la caja tal cual. Con umbrales de 0.05–0.20, Homo-Sort recibe muchas detecciones dudosas: que corrijan
  menos debería estabilizar la caja predicha.
- **Prueba:** con conf 0.95 la corrección se acerca más a la medida que sin NSA.

### C7 · Recuperación de OC-SORT (OCR + ORU) con H

- **Antes:** un track perdido solo se busca con su caja predicha. Si el vehículo frenó, giró o el detector lo perdió
  mucho tiempo, la predicción se va lejos y el vehículo reaparece con otro ID. Si se recupera, el Kalman conserva la
  velocidad que acumuló a ciegas.
- **Ahora:**
  - **OCR:** después de las rondas fuerte y débil, los tracks sin pareja se comparan con las detecciones fuertes
    sobrantes usando su **última observación**, no la predicción.
  - **ORU:** al reencontrar un track tras `n` frames, se rehace el Kalman desde el estado del último acierto, sobre una
    trayectoria virtual lineal entre la última observación y la nueva.
  - Para que esto funcione con el dron en movimiento, la última observación y el estado guardado se llevan con H a
    cada frame nuevo (todo en coordenadas estabilizadas).
- **Por qué:** OC-SORT (§3.2) muestra que sin observaciones la incertidumbre del Kalman crece con el cuadrado del
  tiempo, y que la estimación más confiable de dónde está el objeto es su última observación. Con ego alto el detector
  pierde más vehículos (DetA −13 puntos, informe §4.6): ahí hay más huecos que cubrir.
- **Aproximación:** ORU aplica primero todas las H acumuladas y después el recorrido virtual, no intercaladas frame a
  frame. El error es de segundo orden con H casi constante; con zoom o giro fuerte durante el hueco crece.
- **Prueba:** vehículo a 4 px/frame que el detector pierde 20 frames y reaparece donde se detuvo. La predicción se fue
  80 px adelante. A4 emite 2 IDs; con C7, 1 ID, y la velocidad del Kalman queda cerca de 0, la real.

## 3. Comprobaciones hechas

| Comprobación | Resultado |
|---|---|
| `python tracker_propio.py`: pruebas de siempre + una por cambio (`selftest_v3`) | OK |
| `python pruebas.py` (VD) y `python pruebas_benchmark.py` | TODO OK |
| A4 con el código nuevo y opciones apagadas contra A4 con el código de `main`, en M0101 (Mac) | **Idénticos** (mismo sha1) |
| Las 16 variantes de `diagnostico_v3.yaml` corren en M0101 | Sí, sin errores |

**No comprobado:**
- No se evaluó contra el GT. Las variantes solo se corrieron para ver que funcionan.
- En la Mac, A4 (con el código nuevo y con el de `main`) no coincide byte a byte con `runs/diag_v2b` del laboratorio:
  las detecciones y el flujo óptico de la Mac no son los del laboratorio. El control repetido del laboratorio decide.

## 4. Experimento propuesto (solo ajuste)

`benchmark/diagnostico_v3.yaml`, run `diag_v3`, mismas 30 secuencias de ajuste y umbrales que `diag_v2b`:

| Grupo | Variantes | Para qué |
|---|---|---|
| Control | `propio_A4` | Debe salir idéntico byte a byte a `runs/diag_v2b/propio_A4_tentativos` |
| Uno por uno | `propio_A4_C1_…` a `propio_A4_C7_…` | Efecto aislado de cada cambio |
| Acumulados | `propio_A4_C1a2` … `propio_A4_C1a7` | En el orden de la investigación; D36 mostró que los cambios interactúan |
| Referencias | `botsort`, `bytetrack` | La brecha que se quiere cerrar |

**Regla de elección: fijada como D40 antes de correr** ([`DECISIONS.md`](../benchmark/DECISIONS.md)). En resumen:

1. Partición fija de 20 secuencias de desarrollo y 10 de validación, estratificada por grupo de vuelo (semilla 40). Se
   elige mirando solo desarrollo y validación confirma; si no confirma, se queda A4.
2. Candidatos: A4, C1 y los acumulados. El mejor es el de mayor AssA. Son válidos los que no quedan significativamente
   por debajo de él en AssA ni por debajo de A4 en HOTA (IC pareado). De los válidos gana el de menos cambios.
3. Objetivo declarado, que se reporta pero no decide: IDSW por debajo de BoT-SORT y AssA ≥ BoT-SORT en ajuste.

Análisis: `benchmark/analisis/ablacion_v3.py`. Guía: [`guia-laboratorio-v3.md`](guia-laboratorio-v3.md).

## 5. Resultado (ajuste, corrido en la Mac)

Detalle y reglas: [`DECISIONS.md`](../benchmark/DECISIONS.md), D40.5, D41 y D41.6.

**D40, cadena C1 → C7: se queda A4.** C1 abre la cadena y empeora, así que ningún acumulado supera a A4 con significancia.

Por separado, en desarrollo (ΔHOTA contra A4, con IC 95 %):

| Mejoran | Neutros | Empeoran |
|---|---|---|
| C2 +0.47 (IDSW 403 → 138) · C5 +0.61 · C6 +0.34 | C4 −0.03 · C7 −0.08 | C1 −0.79 (IDSW → 1 033) · C3 −0.78 |

**D41, combinación de C2, C5 y C6: se elige A4 + C2 + C5** (`dedup_iou: 0.85`, `kalman_xywh: true`). C6 no agrega nada
encima.

| | ΔHOTA contra A4 | ΔAssA contra A4 | IDSW |
|---|---|---|---|
| Desarrollo | +1.21 [+0.91, +1.48] (20/20) | +1.78 [+1.25, +2.28] | 403 → 127 |
| Validación | +0.84 [+0.23, +2.05] | +1.14 [+0.26, +2.92] | 74 → 20 |

**Contra BoT-SORT, en las 30 secuencias:** IDSW 147 contra 366, y AssA 69.57 contra 68.47 (+1.10 [+0.28, +2.46]).

**Por qué funcionan C2 y C5, y por qué fallan C1 y C3 (hipótesis, no comprobadas track por track):**
- C2 ataca justo el defecto histórico: los duplicados que terminaban en cambios de identidad.
- C5 sigue el cambio de tamaño y de aspecto de los vehículos vistos desde el dron.
- C1 activa más tracks basura, que después compiten con los buenos (los IDs emitidos suben de 1 230 a 1 584).
- C3 deja sin rescate a tracks perdidos que sí eran correctos.

Es una medición **optimista**: C2, C5 y C6 se eligieron después de ver los cambios sueltos (D41.4), y todo es ajuste. La
confirmación limpia necesita datos nuevos.
