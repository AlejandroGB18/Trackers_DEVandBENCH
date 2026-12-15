# La homografía en el sistema: qué hace hoy y qué se puede cambiar

Explicación para decidir la integración de la homografía antes de escribir código. Junta lo que ya se midió en
[`investigacion-homo-sort.md`](investigacion-homo-sort.md) §3 con una medición nueva de C8 (§3.1). No cambia código.

## En una página

| Opción | Qué cambia | Qué se gana | Veredicto |
|---|---|---|---|
| **O1 · C8: jacobiano local** | La velocidad y el tamaño del Kalman se transforman con la parte lineal de H en el centro del track, no en la esquina | **Nada medible**: < 0.65 px en 1 s de track perdido (p99), por debajo del ruido del Kalman (§3.1) | **Descartar** |
| **O2 · Una sola H** | BoT-SORT usa la H común en vez de su GMC; ByteTrack recibe compensación | Homo-Sort ya usa una sola H. Solo afecta a la comparación entre trackers | **Opcional**, como experimento de tesis |
| **O3 · H más barata** | Menos puntos, pirámide más corta, reutilizar puntos | La H es el **72 %** del tiempo: 13.3 de 18.5 ms. Variantes medidas de −35 % a −60 % | **Recomendada**: es el mayor ahorro para tiempo real |
| **O4 · H más robusta** | No buscar puntos sobre los vehículos; no caer a `H = I` cuando falla | Menos fallos con tráfico denso y ego alto, donde Homo-Sort pierde AssA (P1) | **Recomendada**, junto con O3 |
| **O5 · Telemetría del DJI** | Predecir H con la actitud y la posición del dron | Robustez y menor costo con giros rápidos | **Después**: necesita vuelos propios |

**Propuesta:** O3 + O4 en un solo paquete, medidos primero contra la H de referencia (sin tracking) y después en ajuste
con Homo-Sort. O2 solo si quieres el dato para la tesis. O1 y O5 quedan fuera por ahora.

---

## 1. Qué es H y quién la usa

**H** es una matriz 3×3 que dice cómo se movió la imagen del suelo entre el frame anterior y el actual. Un punto del
suelo que estaba en `p` aparece ahora en `H·p`. Si todo lo que se ve es suelo plano, H explica todo el movimiento que
causa el dron: paneo, giro, cambio de altura y perspectiva (8 grados de libertad).

Se estima en `comun.Estabilizador` (`VD/comun.py:144`), igual para los cuatro trackers:

```mermaid
flowchart LR
    F[frame anterior y actual<br/>gris a 960 px] --> P[buscar puntos<br/>rejilla 4×3, hasta 1 800]
    P --> L[seguirlos con flujo óptico<br/>LK 21×21, 3 niveles]
    L --> R[ajustar H con RANSAC<br/>umbral 1.5 px]
    R -->|≥ 30 inliers| OK[H, ok = True]
    R -->|< 30 inliers| NO[H = I, ok = False]
```

Costo medido en el laboratorio: **13.3 ms por frame**. El flujo óptico es ~65 % de eso, la búsqueda de puntos ~27 % y
el ajuste de la matriz ~5 % (investigación §3.5).

**Quién usa H y para qué:**

| Tracker | Predicción y asociación | Historial y decisor de movimiento (P2) | Además |
|---|---|---|---|
| **Homo-Sort** | Sí: estabiliza el Kalman **antes** de predecir | Sí | — |
| **UCMC** | Sí: compensación de cámara en el suelo | Sí | Calibra la cámara: pitch y altura salen de H |
| **BoT-SORT** | **No**: usa su propio GMC (similaridad, 4 grados de libertad, ~3.5 ms más) | Sí | — |
| **ByteTrack** | **No**: no compensa la cámara | Sí | — |

Todos pagan los 13.3 ms porque el decisor de movimiento, que es común, necesita H para llevar el historial de cada
track al frame actual. Sin eso, no se puede comparar P2 entre trackers en igualdad de condiciones.

**Cómo entra H en el Kalman de Homo-Sort** (`homo_sort.py`, `KalmanXYWH.estabilizar`):

```text
estado del track en el frame anterior:  centro c, tamaño (w, h), velocidades
                      │
                      ▼   estabilizar con H
centro      c' = H·c                       (homografía exacta)
velocidad   v' = A·v                       A = parte lineal de H
tamaño      (w, h)' = s·(w, h),  s = √|det A|   (zoom o cambio de altura)
covarianza  P' = J·P·Jᵀ
                      │
                      ▼   predecir (movimiento del vehículo, ya sin cámara)
                      │
                      ▼   asociar con IoU contra las detecciones
```

## 2. Las opciones, una por una

### O1 · C8: jacobiano local de H

**Qué es.** Hoy, `A = H[:2,:2] / H[2,2]` es la parte lineal de H **en la esquina superior izquierda** de la imagen
(el origen). Con perspectiva, esa parte lineal cambia según dónde estés en la imagen: lo lejano se encoge más que lo
cercano. C8 la calcularía **en el centro de cada track**:

```text
J(p) = (H[:2,:2] − u·H[2,:2]) / w      con  w = H[2,:]·[p,1]  y  u = H·p
```

Solo afecta a la velocidad y al tamaño, porque el centro ya se transforma con la H exacta.

**Cuánto pesa** (medido aquí, §3.1): el error en la velocidad es ≤ 0.02 px por frame (p99). Si un track se predice
1 s sin detección, ese error se acumula hasta 0.25–0.65 px (p99, según el grupo de vuelo). El tamaño cambia menos de
1 %. El ruido de posición del Kalman es ~1 px para un vehículo de 20 px.

**Veredicto:** el efecto queda por debajo del ruido. Son 5 líneas, pero no se espera ninguna señal en HOTA ni AssA, y
probarlo gastaría otra vez el ajuste. Descartar.

### O2 · Una sola H para todo el sistema

**Qué es.** Hoy BoT-SORT calcula dos estimaciones del movimiento de cámara: la H común (para el decisor) y su GMC
(para su Kalman). La idea es dejar solo la H.

**Lo que hay que separar:**

- **En el sistema real ya está resuelto.** El sistema real usa Homo-Sort, y Homo-Sort ya usa una sola H para el Kalman,
  el historial y el decisor. No hay nada que ahorrar.
- **En el benchmark es una pregunta de comparación**, no de Homo-Sort:
  - *BoT-SORT con la H común:* ahorra ~3.5 ms, pero deja de ser el BoT-SORT publicado. Frame a frame, H y similaridad
    difieren < 1 px en UAVDT (investigación §3.4), así que no se espera cambio de exactitud.
  - *ByteTrack con compensación:* es el único tracker sin compensación de cámara. Con compensación y Kalman xywh,
    queda casi igual que BoT-SORT sin ReID. Ya sabemos que BoT-SORT le gana a ByteTrack en todas las corridas.

**Veredicto:** no mejora Homo-Sort. Vale la pena solo si quieres una variante "ByteTrack + H" en la tesis para mostrar
cuánto aporta compensar la cámara. Lo que sí conviene, y cuesta poco, es reportar el tiempo del tracker separado del
tiempo de la H común.

### O3 · H más barata

**Por qué importa.** De los 18.5 ms por frame de Homo-Sort, 13.3 son la H. El tracking en sí es ~1 ms. Si el sistema
real va en una computadora a bordo más lenta que el laboratorio, este es el cuello de botella después del detector.

**Variantes ya medidas en la Mac** (investigación §3.5; Δ = diferencia contra la H base, **no** contra la verdad):

| Variante | Ahorro | Δ mediano (px) |
|---|---|---|
| L1 · 40 puntos por celda en vez de 150 | −50 % | 0.13–0.25 |
| L4 · Pirámide más corta (15×15, 2 niveles) | −35 % | 0.08–0.26 |
| L1 + L4 | −60 % | 0.14–0.32 |
| L2 · Reutilizar los puntos del frame anterior | −45 % en oblicua alta, 0 % en baja | ≤ 0.12 |
| L3 · H a 480 px en vez de 960 | −60 % | sin medir |

**Lo que falta saber:** si son igual de **exactas** contra la H de referencia (SIFT a 1920 px, D10), sobre todo con ego
alto, y cuántas veces fallan (`ok = False`). Si una variante falla más, el ahorro se paga en tracking.

### O4 · H más robusta

**Dos debilidades del `Estabilizador` actual:**

1. **Busca puntos también sobre los vehículos.** Con tráfico denso, los vehículos que se mueven pueden sesgar H. La H de
   referencia (D10) y el GMC de BoT-SORT con ORB o SIFT sí excluyen las detecciones. Es una máscara en
   `goodFeaturesToTrack`. Las detecciones llegan en el mismo frame; hoy `Estabilizador.paso` solo recibe la imagen,
   así que habría que pasárselas.
2. **Si falla, usa `H = I`**, como si la cámara no se hubiera movido. Con ego alto (desenfoque, giro rápido), justo
   cuando más se necesita la compensación, el Kalman pierde la referencia. Una alternativa sencilla es repetir la última
   H válida durante unos frames, porque el movimiento del dron es continuo.

**Por qué podría ayudar:** el indicio de P1 dice que Homo-Sort pierde menos AssA que los demás con ego alto, gracias a
la compensación. Si H falla menos en ese régimen, ese margen debería crecer. **No está medido** cuántos frames fallan
hoy en ajuste; es lo primero que habría que contar.

### O5 · Telemetría del DJI

Con la actitud del gimbal, la posición y la altura del dron, H se puede **predecir** (`H ≈ K·(R − t·nᵀ/d)·K⁻¹`) en vez de
buscarla en la imagen, o se puede usar esa predicción para que el flujo óptico necesite menos niveles. Detalle en la
investigación §3.7. UAVDT no trae telemetría, así que no se puede probar hasta tener vuelos propios con registro.

## 3. Cómo se probaría O3 + O4 (si lo eliges)

| Paso | Qué | Dónde | Costo |
|---|---|---|---|
| 1 | Contar los fallos de H hoy (`ok = False`) por grupo de vuelo y tramo de ego | Mac, 30 secuencias de ajuste | ~10 min |
| 2 | Para cada variante (base, L1, L1+L4, L2, máscara, repetir la última H): error contra la H de referencia D10, % de fallos y ms | Mac, sin tracking | ~30 min |
| 3 | Fijar la regla antes de correr (como D40/D41): la variante más barata cuyo error no supere al de la base + 0.5 px y que no falle más | `DECISIONS.md` | — |
| 4 | Homo-Sort con la variante elegida contra Homo-Sort base, en ajuste: HOTA y AssA no peores (IC pareado) y ms por frame | Mac, ~35 min | — |

El paso 2 no usa GT de tracking, así que no gasta el ajuste. Solo el paso 4 lo usa, una vez.

**Un detalle importante para el benchmark:** la H es común a los cuatro trackers. Si cambia en `comun.Estabilizador`,
cambia para todos, y la v1, la v1.1 y la v2 dejan de reproducirse byte a byte. Habría que agregarla como opción de
`Config`, apagada por defecto, igual que se hizo con C1-C7.

## 3.1 Medición de C8 (nueva)

Con las H de referencia de D10 (`benchmark/cache/ego/*.csv`, 30 secuencias de ajuste, solo frames con `H_ok`), en una
rejilla de 17×9 puntos sobre la imagen de 1024×540, se comparó la parte lineal en el origen (`A`) con el jacobiano local
`J(p)`. Para la velocidad se tomó un vehículo a (2, 1) px por frame (~2.2 px/frame); el error escala linealmente con la
velocidad. Se reporta el peor punto de la rejilla en cada frame y, como "1 s", la suma de 30 frames seguidos (un track
perdido predicho durante `max_miss_sec`).

| Grupo | Error en velocidad, mediana (px/frame) | p99 (px/frame) | Acumulado en 1 s, p99 (px) | Error de escala, p99 |
|---|---|---|---|---|
| Cenital | 0.002 | 0.014 | 0.25 | 0.6 % |
| Oblicua alta | 0.010 | 0.024 | 0.64 | 0.9 % |
| Oblicua baja | 0.003 | 0.020 | 0.50 | 0.9 % |

Mediana por secuencia dentro de cada grupo. Peor secuencia: 0.12 px/frame (p99) y 2.3 px acumulados en 1 s. El script
fue desechable: para repetirlo, para cada H calcular `J(p) = (H[:2,:2] − u·H[2,:2]) / w` en la rejilla y compararla con
`H[:2,:2] / H[2,2]`.
