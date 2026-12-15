"""
tracker_propio.py — HISTÓRICO del tracker propio (v1 → v2/A4 → opciones de diagnóstico C1-C7). El "propio_kf" del benchmark
=====================================================================================================================

>>> Para usar el tracker, ver homo_sort.py (Homo-Sort v3, congelado en D42). <<<
Este archivo se conserva sin cambios de comportamiento para reproducir la v1, la v1.1, la v2 y los diagnósticos del
benchmark (`propio_kf` + `config` en los manifiestos). `ConfigPropio()` es la v1; `ConfigPropio(**HOMO_SORT_V3)` da
los mismos tracks que homo_sort.py.

Qué lo distingue de ByteTrack:
  ByteTrack predice dónde estará cada objeto con un Kalman de velocidad constante EN LA IMAGEN. Desde un dron eso falla:
  si la cámara gira o avanza, todo se desplaza en la imagen aunque esté quieto y la predicción apunta al lugar equivocado.
  Aquí, ANTES de predecir, el estado del Kalman de cada track se lleva al frame actual con la homografía H de la cámara
  (estabilización). El Kalman solo tiene que explicar el movimiento PROPIO del objeto.

Pipeline de un frame (TrackerPropio.actualizar):

    frame + detecciones
      1. Escala ............. frame original -> resolución de trabajo                          (comun.Escala)
      2. Estabilización ..... H = cómo se movió la cámara desde el frame anterior             (comun.Estabilizador)
      3. Entrada ............ detecciones a trabajo, sin cajas gigantes, + propuestas         (comun.EntradaDetecciones)
      4. Predicción ......... cada track: historial y Kalman al frame actual con H, y Kalman avanza un frame
      5. Asociación ......... IoU (cajas infladas) en dos rondas: detecciones fuertes, luego débiles
      6. Corrección ......... Kalman corrige con la detección; nacen tracks (solo fuertes); mueren los perdidos
      7. ¿Se mueve? ......... desplazamiento estabilizado en 1 s, rectitud, paralaje, histéresis (comun.DecisorMovimiento)
      8. Salida ............. tracks confirmados en píxeles originales                         (comun.TrackSalida)

Uso:
    from tracker_propio import TrackerPropio, ConfigPropio
    tracker = TrackerPropio(fps=30, nombres_clases=detector.names)   # sin cfg = la v1
    tracks = tracker.actualizar(frame_bgr, detecciones_Nx6)

Por qué IoU y no la MMD de UCMCTrack: se probó (v14 y v14b) y fragmentó más en 9 de 10 videos, incluso con la
compuerta inflada. Ver comparativa_trackers_v14.ipynb, PARTE 3.4.
"""
# ======================================================================
# IMPORTACIONES
# Qué hace : Carga las librerías y las piezas comunes
# ¿Se toca? : No
# ======================================================================
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from comun import (Config, Cronometro, DecisorMovimiento, EntradaDetecciones, Escala, Estabilizador, Track, a_salida,
                   ids_sin_paralaje, iou_pad, warp_pts)


# ======================================================================
# PARTE 1 · ConfigPropio
# Qué hace : Parámetros propios de este tracker (los comunes están en comun.Config)
# ¿Se toca? : SÍ — [ASOCIACION PROPIO]. [KALMAN] no: son los de ByteTrack/BoT-SORT
# ======================================================================
@dataclass
class ConfigPropio(Config):
    # [ASOCIACION PROPIO] cómo se une una detección con un track
    match_iou: float = 0.20        # IoU mínimo (con cajas infladas) para asociar
    box_pad: float = 3.0           # px con que se inflan las cajas para el IoU (objetos pequeños)
    # [DIAGNOSTICO v1 → v2] diferencias con ByteTrack/BoT-SORT; los valores por defecto reproducen la v1
    gate_clase: bool = True        # True (v1): una detección de otra clase no continúa el track. ByteTrack/BoT-SORT: False
    match_iou_debil: float = -1.0  # IoU mínimo en la ronda débil; < 0 = el mismo match_iou (v1). ByteTrack: 0.5
    fuse_score: bool = False       # True: en la ronda fuerte se usa IoU × confianza (ByteTrack/BoT-SORT de Ultralytics)
    confirmar_aparte: bool = False # True: tracks sin confirmar fuera de la 1.ª ronda, solo con fuertes sobrantes y mueren
                                   # al primer fallo (ByteTrack). False (v1): compiten con los confirmados
    # [v3 · C1-C7] docs/cambios-homo-sort-v3.md. Los valores por defecto los apagan (= A4 de D37, byte a byte)
    activar_hits: int = 0          # C1: aciertos para salir de tentativo y quedar protegido por max_miss; 0 = min_hits.
                                   # Ultralytics: 2. La salida sigue exigiendo min_hits (D6)
    dedup_iou: float = 0.0         # C2: activo vs perdido con IoU > dedup_iou → se borra el más joven; 0 = apagado. UL: 0.85
    debil_solo_vivos: bool = False # C3: la ronda débil solo para tracks detectados en el frame anterior (UL)
    congelar_tamano: bool = False  # C4: velocidades de tamaño en 0 mientras el track está perdido (UL)
    kalman_xywh: bool = False      # C5: estado (x, y, w, h) con ruido ∝ w en x y ∝ h en y (BoT-SORT §3.1)
    nsa: bool = False              # C6: ruido de la medida × (1 − conf) (StrongSORT §III-B)
    recuperacion_oc: bool = False  # C7: OCR + ORU de OC-SORT (§3.2, §4.1-4.2), en coordenadas estabilizadas con H
    # [v3.5 · C10] D48: tentativos que toleran huecos (detecciones que parpadean). 0 = apagado (muere al primer fallo)
    gracia_tentativo: int = 0      # C10a: frames seguidos sin pareja que sobrevive un tentativo
    ventana_tentativo: int = 0     # C10b: un tentativo sobrevive sin pareja mientras tenga ≤ ventana frames de vida
    # [KALMAN] valores por defecto de ByteTrack/BoT-SORT. NO ajustarlos con los videos de evaluación
    kf_std_pos: float = 1 / 20     # ruido de posición, como fracción de la altura de la caja
    kf_std_vel: float = 1 / 160    # ruido de velocidad, como fracción de la altura de la caja


# Homo-Sort v3 (D42 = A4 de D37 + C2 + C5) expresado con las opciones de este archivo. Equivale a homo_sort.py
# (lo comprueba pruebas_benchmark.py::prueba_homo_sort_v3).
HOMO_SORT_V3 = dict(gate_clase=False, match_iou_debil=0.5, fuse_score=True, confirmar_aparte=True,
                    dedup_iou=0.85, kalman_xywh=True)

# Homo-Sort v3.5 (D49 = v3 + C10a2 de D48): un tentativo sobrevive hasta 2 frames sin pareja. Congelada como
# alternativa robusta al parpadeo del detector; la versión principal sigue siendo la v3 (homo_sort.py).
HOMO_SORT_V35 = dict(HOMO_SORT_V3, gracia_tentativo=2)


# ======================================================================
# PARTE 2 · KalmanXYAH
# Qué hace : Filtro de Kalman de velocidad constante sobre la caja, con la compensación de cámara (warp)
# ¿Se toca? : No
# ======================================================================
def caja_a_xyah(b):
    """[x1,y1,x2,y2] -> [centro x, centro y, ancho/alto, alto] (estado de ByteTrack)."""
    w, h = b[2] - b[0], max(b[3] - b[1], 1e-3)
    return np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, w / h, h], np.float64)


def xyah_a_caja(z):
    """[centro x, centro y, ancho/alto, alto] -> [x1,y1,x2,y2]."""
    h = max(z[3], 1e-3); w = z[2] * h
    return np.array([z[0] - w / 2, z[1] - h / 2, z[0] + w / 2, z[1] + h / 2], np.float32)


class KalmanXYAH:
    """Estado (x, y, a, h, vx, vy, va, vh): centro, aspecto, alto y sus velocidades (px/frame).
    Mismo modelo y ruidos que ByteTrack/BoT-SORT; lo único nuevo es `estabilizar`."""
    a_z, a_caja = staticmethod(caja_a_xyah), staticmethod(xyah_a_caja)
    escalados = (3, 7)                                       # componentes que escalan con el zoom: h y vh

    def __init__(self, std_pos=1 / 20, std_vel=1 / 160):
        self.F = np.eye(8); self.F[:4, 4:] = np.eye(4)      # transición: posición += velocidad (1 frame)
        self.Hm = np.eye(4, 8)                               # se observa (x, y, a, h), no la velocidad
        self.wp, self.wv = std_pos, std_vel

    def _ruido(self, mean):
        """(σ posición, σ velocidad) de cada componente. ByteTrack: ∝ h, y el aspecto con valores fijos."""
        h = mean[3]
        return np.array([self.wp * h, self.wp * h, 1e-2, self.wp * h]), np.array([self.wv * h, self.wv * h, 1e-5, self.wv * h])

    def _ruido_medida(self, mean):
        h = mean[3]
        return np.array([self.wp * h, self.wp * h, 1e-1, self.wp * h])

    def iniciar(self, z):
        """Estado inicial a partir de la primera detección: velocidad 0 con mucha incertidumbre."""
        h = z[3]
        std = [2 * self.wp * h, 2 * self.wp * h, 1e-2, 2 * self.wp * h,
               10 * self.wv * h, 10 * self.wv * h, 1e-5, 10 * self.wv * h]
        return np.r_[z, np.zeros(4)], np.diag(np.square(std))

    @classmethod
    def estabilizar(cls, mean, cov, H):
        """Lleva el estado al frame actual con la homografía H (compensación de cámara).
        Centro: H completa. Velocidad y covarianza: parte lineal A. Tamaño: escala sqrt(|det A|). Aspecto: igual."""
        A = H[:2, :2] / H[2, 2]                              # parte lineal (local) de H
        s = float(np.sqrt(abs(np.linalg.det(A))))            # cambio de escala (zoom / cambio de altura)
        J = np.eye(8)
        J[0:2, 0:2] = A; J[4:6, 4:6] = A                     # posición y velocidad
        for k in cls.escalados:
            J[k, k] = s                                      # tamaño y su velocidad
        m = J @ mean
        m[:2] = warp_pts(H, mean[:2])[0]                     # el centro, con la homografía exacta
        return m, J @ cov @ J.T

    def predecir(self, mean, cov):
        """Avanza un frame (movimiento PROPIO del objeto). El ruido escala con el tamaño de la caja (como ByteTrack)."""
        std = np.r_[self._ruido(mean)]
        return self.F @ mean, self.F @ cov @ self.F.T + np.diag(np.square(std))

    def corregir(self, mean, cov, z, conf=None):
        """Corrige el estado con una detección z. conf (C6, NSA): el ruido de la medida se multiplica por (1 − conf)."""
        R = np.diag(np.square(self._ruido_medida(mean)))     # ruido de la medida
        if conf is not None:
            R = R * max(1.0 - conf, 0.05)                    # StrongSORT §III-B; piso 0.05 como Ultralytics (project)
        S = self.Hm @ cov @ self.Hm.T + R                    # covarianza de la innovación
        K = cov @ self.Hm.T @ np.linalg.inv(S)               # ganancia de Kalman
        return mean + K @ (z - self.Hm @ mean), cov - K @ S @ K.T


def caja_a_xywh(b):
    """[x1,y1,x2,y2] -> [centro x, centro y, ancho, alto] (estado de BoT-SORT)."""
    return np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, max(b[2] - b[0], 1e-3), max(b[3] - b[1], 1e-3)], np.float64)


def xywh_a_caja(z):
    w, h = max(z[2], 1e-3), max(z[3], 1e-3)
    return np.array([z[0] - w / 2, z[1] - h / 2, z[0] + w / 2, z[1] + h / 2], np.float32)


class KalmanXYWH(KalmanXYAH):
    """C5. Estado (x, y, w, h, vx, vy, vw, vh) de BoT-SORT: el ruido de x y de w escala con w, el de y y h con h.
    Ruidos por defecto de Ultralytics (KalmanFilterXYWH); no se ajustan (D16)."""
    a_z, a_caja = staticmethod(caja_a_xywh), staticmethod(xywh_a_caja)
    escalados = (2, 3, 6, 7)

    def _ruido(self, mean):
        w, h = mean[2], mean[3]
        return self.wp * np.array([w, h, w, h]), self.wv * np.array([w, h, w, h])

    def _ruido_medida(self, mean):
        return self._ruido(mean)[0]

    def iniciar(self, z):
        m = np.r_[z, np.zeros(4)]
        sp, sv = self._ruido(m)
        return m, np.diag(np.square(np.r_[2 * sp, 10 * sv]))


# ======================================================================
# PARTE 3 · TrackerPropio
# Qué hace : El pipeline completo de un frame (pasos 1-8 del encabezado), en una sola clase
# ¿Se toca? : No (parámetros en ConfigPropio)
# ======================================================================
class TrackerPropio:
    nombre = "propio_kf"

    def __init__(self, fps, cfg=None, nombres_clases=None):
        self.cfg = cfg or ConfigPropio()
        self.fps = float(fps)
        self.nombres_clases = dict(nombres_clases or {})
        c = self.cfg
        # piezas del pipeline
        self.escala = None                                   # se crea con el primer frame (paso 1)
        self.estabilizador = Estabilizador(c)                # paso 2
        self.entrada = EntradaDetecciones(c, fps)            # paso 3
        self.kalman = (KalmanXYWH if c.kalman_xywh else KalmanXYAH)(c.kf_std_pos, c.kf_std_vel)  # pasos 4 y 6 (C5)
        self.decisor = DecisorMovimiento(c, fps, ids_sin_paralaje(self.nombres_clases, c))   # paso 7
        # estado
        self.tracks, self.nid, self.frame = [], 1, 0
        self.max_miss = max(2, int(round(c.max_miss_sec * fps)))     # frames sin detección antes de borrar un track
        self.maxlen = int(round(c.window_sec * fps)) + 1             # largo del historial (ventana de movimiento)
        self.cron = Cronometro()
        self.H, self.H_ok = np.eye(3), True                  # última H (diagnóstico)

    @property
    def tiempos_ms(self):
        return self.cron.ms

    @property
    def ids_emitidos(self):
        """IDs creados en total (incluye los que nunca se confirmaron)."""
        return self.nid - 1

    def actualizar(self, frame_bgr, detecciones):
        """frame_bgr: frame ORIGINAL. detecciones: Nx6 [x1,y1,x2,y2,conf,clase] en píxeles del frame original.
        Devuelve la lista de TrackSalida confirmados en este frame."""
        self.cron.inicio()
        # 1. Escala
        if self.escala is None:
            self.escala = Escala(self.cfg, frame_bgr.shape)
        _, gray = self.escala.frame(frame_bgr)
        self.cron.marca("escala")
        # 2. Estabilización
        H, ok = self.estabilizador.paso(gray)
        self.H, self.H_ok = H, ok
        self.cron.marca("estabilizacion")
        # 3. Entrada
        dets = self.entrada.preparar(detecciones, self.escala, gray, H, ok)
        self.cron.marca("entrada")
        # 4-6. Tracking
        confirmados = self.seguir(dets, H, ok)
        self.cron.marca("tracking")
        # 7. ¿Se mueve?
        self.decisor.actualizar(confirmados, ok)
        self.cron.marca("movimiento")
        # 8. Salida
        self.frame += 1
        return a_salida(confirmados, self.escala, self.nombres_clases)

    def seguir(self, dets, H, H_ok):
        """Pasos 4-6 sobre detecciones ya en píxeles de trabajo. Devuelve los Track confirmados de este frame."""
        c = self.cfg
        self._predecir(H, H_ok)                                          # 4
        fuertes = dets[dets[:, 4] >= c.conf_high] if len(dets) else dets
        debiles = dets[(dets[:, 4] >= c.conf_low) & (dets[:, 4] < c.conf_high)] if len(dets) else dets
        activar = c.activar_hits or c.min_hits                          # C1: cuándo deja de ser tentativo
        if c.confirmar_aparte:                                           # ByteTrack: los no confirmados van aparte
            ronda1 = [t for t in self.tracks if t.hits >= activar]
            tentativos = [t for t in self.tracks if t.hits < activar]
        else:                                                            # v1: todos compiten juntos
            ronda1, tentativos = self.tracks, []
        pares, sin_det, det_libres = self._asociar(ronda1, fuertes, fusion=c.fuse_score)   # 5a. ronda fuerte
        for i, j in pares:
            self._corregir(ronda1[i], fuertes[j])                        # 6
        resto = [ronda1[i] for i in sin_det]
        if c.debil_solo_vivos:                                           # C3: un perdido no revive con una débil
            resto = [t for t in resto if t.miss == 0]
        umbral_debil = c.match_iou_debil if c.match_iou_debil >= 0 else c.match_iou
        pares2, _, _ = self._asociar(resto, debiles, umbral=umbral_debil)  # 5b. ronda débil (solo tracks sin pareja)
        for i, j in pares2:
            self._corregir(resto[i], debiles[j])
        con_det = {ronda1[i].id for i, _ in pares} | {resto[i].id for i, _ in pares2}
        if c.recuperacion_oc:                                            # C7 (OCR): sin pareja → su última observación
            sueltos = [t for t in ronda1 if t.id not in con_det]
            libres = fuertes[det_libres] if len(det_libres) else fuertes[:0]
            pares_oc, _, libres_oc = self._asociar(sueltos, libres, cajas=[t.obs for t in sueltos])
            for i, j in pares_oc:
                self._corregir(sueltos[i], libres[j])
            con_det |= {sueltos[i].id for i, _ in pares_oc}
            det_libres = [det_libres[j] for j in libres_oc]
        if tentativos:                                                   # 5c. no confirmados con las fuertes sobrantes
            libres = fuertes[det_libres] if len(det_libres) else fuertes[:0]
            pares3, _, libres3 = self._asociar(tentativos, libres, umbral=0.3, fusion=c.fuse_score)
            for i, j in pares3:
                self._corregir(tentativos[i], libres[j])
            con_det |= {tentativos[i].id for i, _ in pares3}
            det_libres = [det_libres[j] for j in libres3]
            sin_pareja = [t for t in tentativos if t.id not in con_det]
            if c.ventana_tentativo:                                      # C10b: muere al pasar la ventana de vida
                muertos = {t.id for t in sin_pareja if self.frame - t.first + 1 > c.ventana_tentativo}
            else:                                                        # C10a: muere al pasar la gracia (0 = ya)
                muertos = {t.id for t in sin_pareja if t.miss + 1 > c.gracia_tentativo}
        else:
            muertos = set()
        for t in self.tracks:
            if t.id not in con_det:
                t.miss += 1                                              # sigue vivo con su predicción hasta max_miss
        for j in det_libres:
            self.tracks.append(self._nuevo(fuertes[j]))                  # nacen solo con detecciones fuertes
        self.tracks = [t for t in self.tracks if t.miss <= self.max_miss and t.id not in muertos]   # mueren los perdidos
        if c.dedup_iou > 0:
            self._deduplicar()                                           # C2
        return [t for t in self.tracks if t.hits >= c.min_hits and t.miss == 0]

    def _deduplicar(self):
        """C2 (remove_duplicate_stracks de Ultralytics): un track con detección en este frame y uno perdido con IoU >
        dedup_iou son el mismo vehículo; se borra el de menos vida (last − first). Empate: se borra el activo."""
        activos = [t for t in self.tracks if t.miss == 0]
        perdidos = [t for t in self.tracks if t.miss > 0]
        if not activos or not perdidos:
            return
        iou = iou_pad(np.array([t.box for t in activos]), np.array([t.box for t in perdidos]), 0.0)
        borrar = set()
        for p, q in zip(*np.where(iou > self.cfg.dedup_iou)):
            a, b = activos[p], perdidos[q]
            borrar.add(b.id if a.last - a.first > b.last - b.first else a.id)
        self.tracks = [t for t in self.tracks if t.id not in borrar]

    # ---- paso 4 -------------------------------------------------------
    def _predecir(self, H, H_ok):
        """Cada track: historial al frame actual (para el paso 7), Kalman al frame actual con H (ESTABILIZACIÓN) y
        Kalman un frame hacia adelante (movimiento propio). La asociación usa la caja PREDICHA."""
        c = self.cfg
        for t in self.tracks:
            t.warp(H, H_ok)
            m, P = self.kalman.estabilizar(*t.kf, H)
            if c.congelar_tamano and t.miss > 0:                         # C4: perdido → el tamaño no se extrapola
                m = m.copy(); m[6:8] = 0
            t.kf = self.kalman.predecir(m, P)
            t.box = self.kalman.a_caja(t.kf[0][:4])
            if c.recuperacion_oc:                                        # C7: la última observación y su estado viajan con H
                t.obs = warp_pts(H, [t.obs[:2], t.obs[2:]]).reshape(-1)
                t.kf_obs = self.kalman.estabilizar(*t.kf_obs, H)

    # ---- paso 5 -------------------------------------------------------
    def _asociar(self, tracks, dets, umbral=None, fusion=False, cajas=None):
        """IoU (cajas infladas box_pad) + asignación óptima (húngaro). Solo valen parejas con IoU >= umbral (por defecto
        match_iou) y, si gate_clase, clase compatible. fusion: IoU × confianza (fuse_score de Ultralytics).
        cajas: las del lado de los tracks (por defecto la predicha; C7 usa la última observación).
        Devuelve (pares (i track, j det), tracks sin pareja, detecciones sin pareja)."""
        umbral = self.cfg.match_iou if umbral is None else umbral
        if not tracks or len(dets) == 0:
            return [], list(range(len(tracks))), list(range(len(dets)))
        iou = iou_pad(np.array(cajas if cajas is not None else [t.box for t in tracks]), dets[:, :4], self.cfg.box_pad)
        if fusion:
            iou = iou * dets[None, :, 4]
        if self.cfg.gate_clase:
            for i, t in enumerate(tracks):
                for j in range(len(dets)):
                    if not (t.cls < 0 or dets[j, 5] < 0 or t.cls == int(dets[j, 5])):
                        iou[i, j] = 0                                    # un "car" no se une con un "truck"
        r, cc = linear_sum_assignment(1 - iou)
        pares = [(i, j) for i, j in zip(r, cc) if iou[i, j] >= umbral]
        mi = {i for i, _ in pares}; mj = {j for _, j in pares}
        return pares, [i for i in range(len(tracks)) if i not in mi], [j for j in range(len(dets)) if j not in mj]

    # ---- paso 6 -------------------------------------------------------
    def _corregir(self, t, det):
        """Kalman corrige con la detección; el track guarda la caja FILTRADA (como Ultralytics) y la clase/conf de la detección."""
        c, kf = self.cfg, self.kalman
        conf = float(det[4]) if c.nsa else None                          # C6
        z = kf.a_z(det[:4])
        if c.recuperacion_oc and t.miss > 0:                             # C7 (ORU): vuelve tras `miss` frames sin verlo
            m, P = t.kf_obs                                              # estado al último acierto, ya en este frame
            z0, n = kf.a_z(t.obs), t.miss + 1
            for k in range(1, n):                                        # trayectoria virtual lineal entre z0 y z
                m, P = kf.corregir(*kf.predecir(m, P), z0 + (z - z0) * k / n)
            t.kf = kf.predecir(m, P)
        t.kf = kf.corregir(*t.kf, z, conf)
        f = det.astype(np.float32).copy()
        f[:4] = kf.a_caja(t.kf[0][:4])
        t.update(f, self.frame)
        if c.recuperacion_oc:
            t.obs, t.kf_obs = det[:4].astype(np.float64).copy(), t.kf

    def _nuevo(self, det):
        c = self.cfg
        t = Track(self.nid, det, self.frame, self.maxlen, c.cls_min_conf, c.cls_min_hits)
        t.kf = self.kalman.iniciar(self.kalman.a_z(det[:4]))
        if c.recuperacion_oc:
            t.obs, t.kf_obs = det[:4].astype(np.float64).copy(), t.kf
        self.nid += 1
        return t


# ======================================================================
# PARTE 4 · Prueba
# Qué hace : Comprueba la estabilización del Kalman y que un objeto quieto con el dron en paneo conserve su ID
# ¿Se toca? : No — se ejecuta con  python tracker_propio.py
# ======================================================================
def selftest():
    kf = KalmanXYAH()
    m, P = kf.iniciar(np.array([100.0, 50.0, 0.5, 20.0]))
    m[4:6] = [3.0, 0.0]                                                  # el objeto avanza 3 px/frame en x
    mt, _ = KalmanXYAH.estabilizar(m, P, np.array([[1, 0, 10], [0, 1, -5], [0, 0, 1]], np.float64))
    assert np.allclose(mt[:2], [110, 45]) and np.allclose(mt[4:6], [3, 0]), "traslación"
    mz, _ = KalmanXYAH.estabilizar(m, P, np.diag([2.0, 2.0, 1.0]))
    assert np.allclose(mz[:4], [200, 100, 0.5, 40]) and np.allclose(mz[4:6], [6, 0]), "zoom"
    trk = TrackerPropio(30.0, ConfigPropio(use_proposals=False))
    for f in range(60):                                                  # objeto QUIETO en el suelo, paneo de 14 px/frame
        x = 200 + 14 * f
        d = np.array([[x, 100, x + 12, 112, 0.9, 0]], np.float32)
        Hf = np.array([[1, 0, 14 if f else 0], [0, 1, 0], [0, 0, 1]], np.float64)
        out = trk.seguir(d, Hf, True); trk.frame += 1
    assert trk.ids_emitidos == 1 and len(out) == 1, trk.ids_emitidos
    for gate, ids in ((True, 2), (False, 1)):                            # el detector duda car/van en el mismo auto
        trk = TrackerPropio(30.0, ConfigPropio(use_proposals=False, gate_clase=gate))
        for f in range(40):
            d = np.array([[100 + f, 100, 130 + f, 120, 0.9, 0 if f < 20 or f % 2 else 2]], np.float32)
            trk.seguir(d, np.eye(3), True); trk.frame += 1
        assert trk.ids_emitidos == ids, (gate, trk.ids_emitidos)
    print("tracker_propio OK | estabilización del Kalman (traslación y zoom) | objeto quieto, paneo de 14 px/frame -> 1 ID"
          " | car/van alternado: 2 IDs con gate_clase (v1), 1 sin él")
    selftest_v3()


def selftest_v3():
    """Una prueba por cambio C1-C7: cada opción hace lo que dice y, apagada, el caso se comporta como A4."""
    A4 = dict(use_proposals=False, gate_clase=False, match_iou_debil=0.5, fuse_score=True, confirmar_aparte=True)
    caja = lambda x, conf=0.9: np.array([[x, 100, x + 30, 120, conf, 0]], np.float32)
    vacio = np.zeros((0, 6), np.float32)

    def correr(cfg, dets):
        trk = TrackerPropio(30.0, ConfigPropio(**A4, **cfg))
        for d in dets:
            trk.seguir(d, np.eye(3), True); trk.frame += 1
        return trk

    # C1: el detector falla en el 3.er frame de un vehículo nuevo. A4 lo mata (tentativo) y renace con otro ID
    dets = [caja(100), caja(101), vacio] + [caja(103 + f) for f in range(10)]
    assert correr({}, dets).ids_emitidos == 2 and correr({"activar_hits": 2}, dets).ids_emitidos == 1, "C1"
    # C10 (D48): el mismo hueco. Con gracia 1 o ventana 6 el tentativo sobrevive y confirma con 4 detecciones (1 ID);
    # con dos huecos seguidos, gracia 1 no alcanza pero gracia 2 sí; un tentativo con huecos largos muere al pasar la ventana
    assert correr({"gracia_tentativo": 1}, dets).ids_emitidos == 1, "C10a"
    assert correr({"ventana_tentativo": 6}, dets).ids_emitidos == 1, "C10b"
    dets2 = [caja(100), caja(101), vacio, vacio] + [caja(104 + f) for f in range(10)]
    assert correr({"gracia_tentativo": 1}, dets2).ids_emitidos == 2 and correr({"gracia_tentativo": 2}, dets2).ids_emitidos == 1, "C10a2"
    dets3 = [caja(100), vacio, vacio, caja(103), vacio, vacio, caja(106), vacio, caja(108)] + [caja(109 + f) for f in range(5)]
    assert correr({"ventana_tentativo": 6}, dets3).ids_emitidos > 1, "C10b ventana"
    # C2: un perdido viejo y un activo nuevo encima del mismo vehículo → queda el viejo
    trk = TrackerPropio(30.0, ConfigPropio(**A4, dedup_iou=0.85))
    viejo, nuevo = trk._nuevo(caja(100)[0]), trk._nuevo(caja(101)[0])
    viejo.first, viejo.last, viejo.miss, nuevo.first, nuevo.last = 0, 20, 3, 22, 22
    trk.tracks = [viejo, nuevo]; trk._deduplicar()
    assert [t.id for t in trk.tracks] == [viejo.id], "C2"
    # C3: confirmado, se pierde 1 frame y aparece una detección débil encima. A4 lo revive; C3 no
    dets = [caja(100) for _ in range(6)] + [vacio, caja(100, 0.2)]
    assert correr({}, dets).tracks[0].miss == 0 and correr({"debil_solo_vivos": True}, dets).tracks[0].miss == 2, "C3"
    # C4: un vehículo que crecía 1 px/frame se pierde: con C4 la caja predicha deja de crecer
    dets = [np.array([[100, 100, 130 + f, 120 + f, 0.9, 0]], np.float32) for f in range(10)] + [vacio] * 5
    alto = lambda t: t.box[3] - t.box[1]
    assert alto(correr({"congelar_tamano": True}, dets).tracks[0]) < alto(correr({}, dets).tracks[0]) - 2, "C4"
    # C5: estado xywh; estabilizar escala ancho, alto y sus velocidades
    kf = KalmanXYWH()
    m, P = kf.iniciar(caja_a_xywh([90, 40, 110, 60]))
    mz, _ = KalmanXYWH.estabilizar(m, P, np.diag([2.0, 2.0, 1.0]))
    assert np.allclose(mz[:4], [200, 100, 40, 40]), "C5"
    # C6: con NSA, una detección de conf 0.95 pesa más que sin NSA
    kf = KalmanXYAH()
    m, P = kf.iniciar(np.array([100.0, 100, 1.5, 20]))
    z = np.array([110.0, 100, 1.5, 20])
    assert kf.corregir(m, P, z, 0.95)[0][0] > kf.corregir(m, P, z)[0][0], "C6"
    # C7: el vehículo avanza 4 px/frame, el detector lo pierde 20 frames y reaparece donde se detuvo. La predicción
    # se fue 80 px adelante; con OCR se reasocia por la última observación y conserva el ID
    dets = [caja(100 + 4 * f) for f in range(10)] + [vacio] * 20 + [caja(136) for _ in range(5)]
    assert correr({}, dets).ids_emitidos == 2 and correr({"recuperacion_oc": True}, dets).ids_emitidos == 1, "C7"
    trk = correr({"recuperacion_oc": True}, dets)
    assert abs(trk.tracks[0].kf[0][4]) < 1.0, "C7 ORU: la velocidad se corrige al reencontrarlo"
    print("tracker_propio v3 OK | C1 renacimiento evitado | C2 duplicado borrado | C3 perdido no revive con débil"
          " | C4 tamaño congelado | C5 xywh | C6 NSA | C7 OCR conserva el ID y ORU corrige la velocidad")


if __name__ == "__main__":
    selftest()
