# Informe del benchmark · trackers MOT para dron con ego-movimiento

Informe integrado de las tres corridas sobre el test de UAVDT-MOT: v1, v1.1 y v2 (con su configuración secundaria a
1024). Explica qué mide cada métrica, cómo leer las figuras y qué concluye el benchmark. Los detalles de cada corrida
están en [`resultados-v1.md`](resultados-v1.md), [`resultados-v1_1.md`](resultados-v1_1.md) y
[`resultados-v2.md`](resultados-v2.md). Las decisiones están en [`DECISIONS.md`](../benchmark/DECISIONS.md).

Figuras: `python benchmark/analisis/figuras_informe.py`, a partir de los CSV versionados en `docs/resultados-*/`.

---

## Resumen en cinco puntos

1. **Los cuatro trackers quedan prácticamente empatados** cuando `propio_kf` usa su configuración corregida (v2): HOTA
   de 41.9 a 42.5. La única diferencia que se repite en todas las corridas es que BoT-SORT supera a ByteTrack, por
   menos de 1 punto.
2. **`propio_kf` empezó último por un problema de diseño que se encontró y se corrigió:** sus tracks tentativos le
   robaban detecciones a los establecidos. Corregido, sus cambios de identidad bajan de 1 894 a 506.
3. **El detector pesa mucho más que el tracker.** Pasar el mismo detector de 640 a 1024 sube unos 5 puntos de HOTA a
   todos; entre trackers, las diferencias son de ≤ 1 punto.
4. **P1 (ego-movimiento):** todos pierden 15 puntos de AssA cuando el dron se mueve mucho, y ninguno resiste de forma
   robusta mejor que los demás. La caída parece venir más del detector y del tipo de escena que del tracker
   (sección 4.6).
5. **P2 (¿qué se mueve de verdad?):** el tracker no cambia el resultado. Los cuatro dan F1 ≈ 83–84.

> **Ojo con la v2:** usa el test por tercera vez, y la corrección de `propio_kf` salió de un diagnóstico motivado por
> test. Sus números son **optimistas**. Los números limpios (test usado una vez, con la sola corrección de un error de
> implementación) son los de la v1.1.

---

## 1. Qué se midió

### Las preguntas

| | Pregunta | Cómo se responde |
|---|---|---|
| **Ranking** | ¿Qué tracker sigue mejor a los vehículos? | HOTA combinado de las 20 secuencias de test, con comparaciones pareadas |
| **P1** | ¿Qué tracker mantiene mejor la identidad cuando el dron se mueve? | Cuánto AssA pierde cada tracker entre los frames de poco ego-movimiento y los de mucho |
| **P2** | ¿Qué tan bien decide cada tracker qué vehículos se mueven de verdad, y no solo por el movimiento del dron? | Precisión, recall y F1 del decisor de movimiento contra etiquetas revisadas a mano |

### Datos, detector y trackers

| | |
|---|---|
| **Datos** | UAVDT-MOT: video de dron sobre tráfico urbano. 30 secuencias de **ajuste** (para calibrar y elegir) y 20 de **test** (para medir), con 1 217 vehículos y 337 601 cajas en test |
| **Detector** | YOLOv8x entrenado con un subconjunto curado de VisDrone, el mismo para los cuatro trackers. Oficial: imagen a 640 px de ancho. Secundaria: 1024 px, la resolución nativa |
| **`propio_kf`** | El tracker propio: Kalman de velocidad constante, estabilizado con la homografía del suelo. Esa homografía compensa el movimiento del dron |
| **ByteTrack** | Kalman más dos rondas de asociación (primero las detecciones fuertes, luego las débiles). Sin compensación de cámara |
| **BoT-SORT** | ByteTrack más su propia compensación de movimiento de cámara (GMC) |
| **UCMC** | Asocia en coordenadas del suelo usando un modelo de la cámara (inclinación y altura). La cámara se eligió por grupo de vuelo en ajuste |

Todo lo que decide el resultado se fijó antes de correr test: umbrales del detector, tramos de ego, cámara de UCMC,
correcciones al GT y etiquetas de movimiento.

---

## 2. Las métricas, explicadas

### 2.1 Cómo se decide si un track "acierta"

En cada frame, las cajas del tracker se emparejan con las del GT (la anotación humana) según su **IoU**, la
intersección sobre la unión: 1 si las cajas coinciden exactamente, 0 si no se tocan. Una caja del tracker emparejada
con un vehículo real es un **TP** (verdadero positivo). Una caja sin vehículo es un **FP** (falso positivo). Un
vehículo sin caja es un **FN** (falso negativo).

### 2.2 HOTA y sus dos mitades

**HOTA** (*Higher Order Tracking Accuracy*) es la métrica principal. Responde a dos preguntas a la vez y las combina:

```text
HOTA = √( DetA × AssA )
```

| Métrica | Pregunta | Se calcula como | Lectura |
|---|---|---|---|
| **DetA** (exactitud de detección) | ¿Se encontraron los vehículos? | TP / (TP + FN + FP) | Depende casi solo del **detector** |
| **AssA** (exactitud de asociación) | ¿Cada vehículo conservó **una sola** identidad a lo largo del tiempo? | Para cada acierto, qué tanto coinciden la trayectoria del tracker y la del vehículo real, promediado | Depende sobre todo del **tracker** |

HOTA promedia sobre 19 umbrales de IoU (de 0.05 a 0.95), así que premia también que las cajas estén bien ubicadas.
Por ser una media geométrica, **no se puede compensar una mitad mala con la otra**: con DetA 33 y AssA 55, HOTA da 42.6.

Por qué importa esta separación aquí: permite ver **de dónde viene cada mejora**. En la figura 2, el cambio de tracker
mueve los puntos hacia arriba (AssA) y el de detector, hacia la derecha (DetA).

### 2.3 Otras métricas de identidad y de detección

| Métrica | Significado | Lectura |
|---|---|---|
| **IDF1** | F1 de identidades: qué fracción de las detecciones lleva la identidad correcta, después de asignar a cada vehículo real el track que más lo siguió | Más alto = identidades más estables. Complementa AssA |
| **IDSW** (*ID switches*) | Cuántas veces un vehículo cambia de identidad de un frame al siguiente | Más bajo = mejor. Es un conteo: depende de cuántos vehículos se detecten |
| **Frag** | Cuántas veces la trayectoria de un vehículo se interrumpe | Más bajo = mejor |
| **MOTA** | 1 − (FN + FP + IDSW) / número de vehículos del GT | Métrica clásica dominada por la detección; puede ser negativa |

### 2.4 P1: ego-movimiento

- **`ego_px`:** cuánto se movió la imagen entre dos frames por el movimiento del dron, en píxeles por frame (a 960 px
  de ancho). Se mide con la homografía del suelo.
- **Tramos:** los frames se dividen en **bajo** (< 0.33 px/frame), **medio** y **alto** (≥ 1.24 px/frame). Son los
  percentiles 33 y 67 de ajuste.
- **ΔAssA:** AssA en el tramo alto menos AssA en el bajo. Es negativo: todos pierden identidad con más movimiento. P1
  pregunta **quién pierde menos**, comparando el ΔAssA de dos trackers por secuencia (11 secuencias tienen ambos
  tramos).

### 2.5 P2: el decisor de movimiento

Cada tracker incluye el mismo **decisor** que marca cada track como "se mueve" o "quieto", descontando el movimiento
del dron. Se compara frame a frame contra etiquetas de movimiento revisadas a mano (623 tracks):

| Métrica | Significado |
|---|---|
| **Precisión** | De lo que el decisor marcó como "se mueve", cuánto se movía de verdad |
| **Recall** | De lo que se movía de verdad, cuánto marcó el decisor |
| **F1** | Media armónica de las dos |

### 2.6 ¿Diferencia real o empate? El bootstrap pareado

Con solo 20 secuencias, una diferencia de 0.5 puntos puede ser suerte. Para saberlo:

1. Se toman 20 secuencias al azar, con reemplazo, de las 20 de test.
2. Se calcula la diferencia de HOTA entre los dos trackers sobre esa muestra, **con las mismas secuencias para
   ambos** (pareado).
3. Se repite 2 000 veces y se toma el intervalo que contiene el 95 % central de las diferencias: el **IC 95 %**.

**Si el IC no incluye el 0, la diferencia es real. Si lo incluye, es un empate técnico.** En la figura 4, un punto
lleno es una diferencia real y uno hueco, un empate.

---

## 3. Las cuatro corridas

| Corrida | Qué cambió | Test usado | Estatus |
|---|---|---|---|
| **v1** | Primera corrida, con todo congelado de antemano | 1.ª vez | Registro |
| **v1.1** | `propio_kf` deja de usar la clase del vehículo para asociar (corrige un error de implementación) | 2.ª vez | **Números limpios** |
| **v2** | `propio_kf` con la configuración elegida en ajuste (tentativos aparte) y el filtro de paralaje apagado | 3.ª vez | Optimista |
| **v2 · 1024** | Lo mismo, con el detector a 1024 px | 3.ª vez | Optimista, análisis de sensibilidad |

En cada paso se verificó, archivo por archivo, que los trackers que no debían cambiar dieran exactamente las mismas
salidas que en la corrida anterior.

---

## 4. Resultados

### 4.1 Ranking a lo largo de las versiones

![HOTA por versión](informe/1_hota_versiones.png)

| tracker | v1 | v1.1 | v2 (640) | v2 · 1024 |
|---|---|---|---|---|
| BoT-SORT | **42.5** | **42.5** | **42.5** | 47.3 |
| UCMC (cámara por grupo) | 42.3 | 42.3 | 42.3 | 47.3 |
| ByteTrack | 41.9 | 41.9 | 41.9 | 46.2 |
| `propio_kf` | 40.3 | 40.7 | 42.4 | **47.6** |

- ByteTrack, BoT-SORT y UCMC no cambian entre v1, v1.1 y v2, porque sus salidas son idénticas.
- `propio_kf` sube 2.1 puntos en dos pasos y alcanza a los demás.
- A 1024, los cuatro suben a la vez.

### 4.2 De dónde viene cada mejora

![DetA contra AssA](informe/2_deta_assa.png)

Las curvas grises unen puntos con el mismo HOTA.

- **`propio_kf` se mueve casi en vertical** (v1 → v1.1 → v2): su AssA sube de 49.6 a 54.5 y su DetA no cambia (33.1 →
  33.2). La corrección fue de asociación, como se buscaba.
- **El detector a 1024 mueve a todos en diagonal hacia la derecha:** DetA sube de 32–34 a 39–40. Además sube algo el
  AssA, probablemente porque con más detecciones hay menos huecos en las trayectorias.

| tracker | DetA 640 | DetA 1024 | AssA 640 | AssA 1024 | IDF1 640 | IDF1 1024 |
|---|---|---|---|---|---|---|
| `propio_kf` | 33.2 | 39.8 | 54.5 | 57.6 | 55.6 | 64.0 |
| ByteTrack | 32.4 | 39.0 | 54.5 | 55.7 | 54.5 | 61.1 |
| BoT-SORT | 32.8 | 39.4 | 55.7 | 57.7 | 55.3 | 62.7 |
| UCMC | 33.7 | 39.7 | 53.6 | 57.3 | 55.1 | 62.9 |

### 4.3 Cambios de identidad

![IDSW](informe/3_idsw.png)

**El problema de `propio_kf` en la v1:** cuando el detector dudaba de la clase de un vehículo (car o van), nacía un
segundo track encima del mismo vehículo. Ese track nuevo ("tentativo") competía con el establecido y se turnaban la
identidad frame a frame:

![Cambio de clase en M0606](resultados-v1/ejemplos/cambio_clase_M0606.png)

*M0606, v1: `propio_kf` le da dos identidades (430 y 505) a la misma camioneta; BoT-SORT la mantiene como 2634.*

Quitar la dependencia de la clase (v1.1) solo bajó los cambios 12 %. El arreglo de fondo, elegido en ajuste, fue
hacer que los tracks tentativos no compitan con los establecidos y mueran al primer fallo, como en ByteTrack (v2).
Con eso, los cambios de identidad bajan de 1 665 a 506.

### 4.4 ¿Diferencias reales o empates?

![Comparaciones pareadas](informe/4_comparaciones.png)

| Comparación (HOTA) | v1.1 | v2 | v2 · 1024 |
|---|---|---|---|
| BoT-SORT − ByteTrack | **+0.7** [+0.3, +1.1] | **+0.7** [+0.3, +1.1] | **+1.1** [+0.6, +1.8] |
| `propio_kf` − BoT-SORT | **−1.8** [−3.4, −0.5] | −0.2 [−1.1, +0.7] | +0.3 [−0.6, +1.0] |
| `propio_kf` − UCMC | **−1.5** [−2.2, −1.0] | +0.1 [−0.7, +0.9] | +0.2 [−0.6, +1.2] |
| `propio_kf` − ByteTrack | −1.1 [−2.7, +0.2] | +0.5 [−0.5, +1.4] | **+1.4** [+0.2, +2.4] |
| BoT-SORT − UCMC | +0.3 [−0.8, +1.5] | +0.3 [−0.8, +1.5] | 0.0 [−1.4, +1.7] |

En negritas, las diferencias reales (IC sin 0).

- **El efecto del detector es real para los cuatro trackers** (+4.4 a +5.2), pero con IC muy anchos ([+0.5, +9.6]).
  Eso indica que depende mucho de la secuencia (sección 4.5).
- **La corrección de `propio_kf`, aislada** (mismo run, contra su versión v1.1): +1.6 HOTA [+0.7, +2.8], +4.0 AssA
  [+2.7, +5.2].

### 4.5 El detector a 1024 depende del tipo de toma

![1024 por grupo de vuelo](informe/5_grupos_1024.png)

| Grupo de vuelo | Secuencias | HOTA 640 | HOTA 1024 | Por qué |
|---|---|---|---|---|
| Cenital | 4 | 55.8–57.6 | 60.2–61.4 | Mejora moderada |
| Oblicua alta | 10 | 28.8–29.3 | 40.1–43.0 | **+12:** vehículos muy chicos, que a 640 casi no se ven |
| Oblicua baja | 6 | 42.5–43.5 | 36.2–37.6 | **−6:** vehículos grandes, que a 1024 salen más grandes que los del entrenamiento |

El mismo patrón apareció en ajuste. A 1024 el recall de vehículos < 16 px sube de 11 % a 42 %, y el de vehículos
≥ 64 px baja de 76 % a 59 % ([`detector-v2.md`](detector-v2.md)). **Para el sistema real, la resolución conviene
elegirla según la altura de vuelo.**

### 4.6 P1 · Ego-movimiento

![P1](informe/6_p1_ego.png)

Todos pierden unos 15 puntos de AssA entre el tramo bajo y el alto. La figura usa el AssA **combinado** de todos los
frames de cada tramo: en el tramo alto, `propio_kf` queda último (47.7) y BoT-SORT primero (50.2).

La comparación oficial de P1 es otra: compara por secuencia cuánto pierde cada tracker (ΔAssA pareado, 11 secuencias).
Con esa comparación, `propio_kf` pierde **menos** que ByteTrack (+1.8 [+0.6, +4.0]) y que BoT-SORT (+2.6 [+0.3, +6.2]).

Las dos lecturas no coinciden porque miden cosas distintas. La pareada pesa igual cada secuencia; la combinada pesa más
las secuencias con más vehículos y no compara dentro de la misma secuencia. **Conclusión de P1:** ningún tracker resiste
de forma robusta mejor el ego alto. Lo que favorece a `propio_kf` depende de cómo se mire, y además salen 6
comparaciones sin corrección con solo 11 secuencias.

#### Observaciones: ¿qué es lo que realmente se pierde con el ego-motion?

Si se separa HOTA en sus dos mitades por tramo (v2, 640, todos los frames de cada tramo juntos), el panorama cambia:

| | ego bajo | medio | alto | Caída bajo → alto |
|---|---|---|---|---|
| **DetA** (detector) | 43.0–43.8 | 34.2–36.4 | 29.6–30.1 | **−13 puntos** |
| **AssA** (tracker) | 62.7–65.5 | 48.5–49.7 | 47.7–50.2 | −15, pero casi toda entre bajo y medio |
| **Cambios de identidad por cada 1000 vehículos** | 0.8–2.4 | 1.1–2.0 | 1.2–1.8 | casi sin cambio |

1. **El que más sufre con el ego es el detector.** DetA baja 13 puntos, igual en los cuatro trackers porque comparten
   detecciones. Una explicación posible es el desenfoque por movimiento, que no se ha verificado.
2. **El tracker casi no comete más errores de identidad con más movimiento:** los cambios de identidad por cada 1000
   vehículos son prácticamente los mismos en los tres tramos.
3. **El AssA cae entre bajo y medio y luego se queda plano.** Si el movimiento fuera la causa, debería seguir cayendo
   en el tramo alto. Esto sugiere que los tramos **mezclan escenas distintas**: el tramo bajo reúne muchas tomas casi
   estáticas, con otra altura, densidad y tamaño de vehículos. P1, como está planteada, mide una correlación entre ego
   y desempeño, y **no aísla el efecto del ego**.

En resumen: **el problema del ego-motion parece estar más en la detección y en el tipo de escena que en la asociación
del tracker.** Es una hipótesis a confirmar (sección 8).

### 4.7 P2 · Decisor de movimiento

| tracker | precisión | recall v1.1 | recall v2 | F1 v2 [IC 95 %] |
|---|---|---|---|---|
| `propio_kf` | 99.3 | 72.3 | 72.8 | 84.0 [78.0, 89.7] |
| ByteTrack | 99.3 | 71.1 | 71.6 | 83.2 [77.3, 88.8] |
| BoT-SORT | 99.3 | 71.3 | 71.8 | 83.4 [77.5, 88.9] |
| UCMC | 99.2 | 72.0 | 73.0 | 84.1 [78.3, 89.5] |

- **Precisión casi perfecta, recall de 72 %:** cuando el decisor dice "se mueve", acierta. Pero se le escapa un
  vehículo de cada cuatro. En parte es porque el decisor necesita observar una ventana de tiempo antes de
  encender (latencia mediana de 0.6 a 0.8 s).
- **El filtro de paralaje** se diseñó para objetos altos y quietos (postes), y en UAVDT solo se equivocaba. Apagarlo en
  la v2 subió el recall entre 0.5 y 1.0 puntos en todos.
- **Los IC se traslapan por completo:** el tracker no cambia la capacidad de decidir qué se mueve.

---

## 5. Ranking de trackers

**Criterios, en orden:** (1) HOTA y AssA con el detector oficial; (2) si gana comparaciones con IC que excluye 0, y si
lo repite en todas las corridas; (3) qué tan limpia es la medición, es decir, si su configuración se eligió después
de ver test; (4) costo y requisitos para el sistema real.

| # | Tracker | HOTA v1.1 (limpio) | HOTA v2 | AssA v2 | IDSW v2 | HOTA 1024 | ms/frame | Veredicto |
|---|---|---|---|---|---|---|---|---|
| **1** | **BoT-SORT** | **42.5** | **42.5** | **55.7** | **298** | 47.3 | 21.9 | El más seguro |
| 2 | UCMC (cámara por grupo) | 42.3 | 42.3 | 53.6 | 614 | 47.3 | 18.7 | Empate técnico con los demás |
| 3 | `propio_kf` (v2) | 40.7 ¹ | 42.4 ² | 54.5 | 506 | **47.6** | 18.5 | Competitivo; medición optimista |
| 4 | ByteTrack | 41.9 | 41.9 | 54.5 | 342 | 46.2 | 18.5 | Pierde siempre contra BoT-SORT |

¹ Configuración anterior (v1.1). ² Configuración corregida, medida en la 3.ª corrida: optimista.

**Lectura:** el 1.º lugar se sostiene con evidencia. Del 2.º al 4.º hay un **empate técnico** en HOTA, y el orden es
indicativo: sigue la v2, desempata con la limpieza de la medición y pone al final a ByteTrack porque es el único que
pierde una comparación en todas las corridas.

### 1. BoT-SORT

**A favor**
- Primero en la medición limpia (v1.1) y en la v2, con HOTA 42.5.
- Mejor AssA (55.7) y menos cambios de identidad (298): es el que mejor mantiene la identidad.
- Es el único que gana una comparación de forma consistente: a ByteTrack en v1, v1.1, v2 y a 1024.
- No necesita conocer la cámara: compensa el movimiento estimándolo de la propia imagen (GMC).
- Nunca se tocó después de ver test: su resultado es limpio en las tres corridas.

**En contra**
- Es el más lento: 21.9 ms por frame, contra unos 18.5 de los demás (+18 %).
- Su compensación depende de la imagen. En escenas con poca textura o mucho desenfoque podría fallar, y no puede
  aprovechar la telemetría del dron.
- No supera a UCMC ni a `propio_kf` en HOTA: les gana por 0.3 puntos o menos, sin diferencia real.

### 2. UCMC (cámara elegida por grupo de vuelo)

**A favor**
- Empate técnico con BoT-SORT en HOTA (42.3).
- El DetA más alto (33.7): mantiene vivos más tracks.
- El F1 más alto en P2 (84.1), aunque empatado.
- Asocia en coordenadas del suelo. Es la idea que mejor encaja con un dron con telemetría (altura e inclinación reales
  del gimbal).

**En contra**
- Necesita la cámara (inclinación y altura). Aquí se eligió con un barrido en ajuste, y la calibración automática dio
  lo mismo (42.6). En UAVDT, conocer la cámara apenas ayudó.
- El doble de cambios de identidad que BoT-SORT (614) y más fragmentación (3 952 interrupciones).
- BoT-SORT le gana en AssA (+2.0, diferencia real).

### 3. `propio_kf` (configuración corregida, D37)

**A favor**
- Corregido, empata con todos en HOTA (42.4), AssA e IDF1.
- Con el detector a 1024 obtiene el HOTA más alto (47.6) y le gana a ByteTrack con diferencia real.
- Es código propio: se puede modificar, auditar y conectar a la telemetría del dron, que es el caso de uso de la tesis.
- Rápido: 18.5 ms por frame.
- Estabiliza el Kalman con la homografía del suelo. En la comparación pareada de P1 pierde menos AssA con ego alto,
  aunque la evidencia es frágil.

**En contra**
- **Su número de la v2 es optimista:** la corrección se buscó después de ver test. En la medición limpia (v1.1) quedó
  último, con 40.7.
- Todavía tiene más cambios de identidad que BoT-SORT y ByteTrack (506, contra 298 y 342) y más fragmentación (3 634).
- En el AssA combinado del tramo de ego alto queda último (47.7).
- Su versión final no se ha medido en datos nuevos.

### 4. ByteTrack

**A favor**
- El más simple: no compensa el movimiento de cámara ni necesita conocerla.
- Rápido (18.5 ms) y con pocos cambios de identidad (342).
- Resultado limpio en las tres corridas.

**En contra**
- Pierde contra BoT-SORT en todas las corridas (−0.7 HOTA en v1.1 y v2; −1.1 a 1024).
- Es el que menos aprovecha el mejor detector: a 1024 queda último (46.2) y pierde contra `propio_kf`.
- Sin compensación de movimiento, a 1024 es el que más AssA pierde con ego alto.

### Recomendación

- **Para usar hoy: BoT-SORT.** Es el más estable, con resultados limpios, y no necesita conocer la cámara.
- **Para desarrollar en la tesis: `propio_kf`.** Ya está a la par, es controlable y es el candidato natural para
  integrar telemetría. Falta confirmarlo con datos nuevos.
- **En cualquier caso, la mejora grande está en el detector**, no en el tracker (sección 4.5).

---

## 6. Conclusiones

1. **Con el mismo detector, los cuatro trackers rinden casi igual** (HOTA 41.9–42.5). BoT-SORT es el único que gana una
   comparación de forma consistente, a ByteTrack y por menos de 1 punto.
2. **`propio_kf` es competitivo una vez corregido.** Su desventaja inicial venía de cómo manejaba los tracks
   tentativos, no de su idea central (Kalman estabilizado con la homografía).
3. **La mejora más grande está en el detector:** la resolución sola vale unos 5 puntos de HOTA, y depende de la altura
   de vuelo.
4. **P1 y P2 no separan a los trackers** con 20 secuencias.

## 7. Limitaciones

- **Test usado tres veces.** La v1.1 es la medición limpia; la v2 es optimista. Medir la configuración final de forma
  limpia necesita otro conjunto de test (por ejemplo VisDrone-MOT).
- **20 secuencias de test, y solo 11 para P1:** los IC son anchos y las diferencias pequeñas no se pueden distinguir.
- **Un solo detector**, entrenado en otro dominio (VisDrone). La comparación con RT-DETR no se pudo hacer.
- **Resolución única para todo el video:** no se probó elegirla por altura de vuelo.
- **Parámetros por defecto** en los cuatro trackers: no se ajustaron hiperparámetros, salvo la cámara de UCMC y la
  ablación de `propio_kf` en ajuste.

## 8. Trabajo futuro

### Ego-motion (la prioridad)

Las observaciones de la sección 4.6 indican que P1, como está, no aísla el efecto del ego. De más barato a más caro:

1. **Separar el ego de la escena, sin correr nada nuevo.** Comparar tramos dentro de la misma secuencia y del mismo
   grupo de vuelo, y controlar por tamaño de vehículo y densidad. Por ejemplo, con un modelo por secuencia en lugar de
   tramos combinados. Es solo análisis sobre las salidas que ya existen.
2. **Revisar si el detector falla por desenfoque de movimiento** en los frames de ego alto: recall del detector por
   tramo y por tamaño, y revisión visual de algunos frames. Si es así, la solución está en el detector (entrenar con
   desenfoque o subir la resolución), no en el tracker.
3. **Compensar el movimiento con la telemetría del dron** (IMU, gimbal, altura) en lugar de estimarlo con la imagen.
   Es el caso de uso de la tesis, pero UAVDT no trae telemetría: hace falta otro conjunto de datos.
4. **Medir en otro conjunto de test** (por ejemplo VisDrone-MOT), con más secuencias y sin el problema de haber usado
   el test tres veces.

### Otros

- **Resolución según la altura de vuelo:** 1024 para tomas altas y 640 para bajas (sección 4.5), elegida en ajuste.
- **Validar `propio_kf` corregido en datos nuevos** antes de afirmar que está a la par de BoT-SORT.
- **Más detectores:** RT-DETR quedó fuera por problemas de carga, y un detector entrenado en UAVDT o con desenfoque
  podría cambiar el panorama.
- **Ajuste de hiperparámetros con el mismo presupuesto para los cuatro trackers**, en ajuste.
