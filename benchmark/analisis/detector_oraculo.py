"""
detector_oraculo.py — Detecciones hechas con el GT: detector perfecto y detectores simulados (D47, solo val)

Para cada secuencia toma las cajas de vehículo (clase 1) del gt.txt corregido y escribe detecciones en el formato de
detectar_lab.py (confianza 1.0, clase 0 = car), en <salida>/gt100, gt75, gt50 y gt25:
    gt100  todas las cajas, exactas
    gtNN   se conserva el NN % de las cajas al azar (por caja, semilla 0) y se les añade ruido normal al centro y al
           tamaño con σ = 5 % del lado

    python analisis/detector_oraculo.py --salida ../datos/detecciones_visdrone --seq uav0000117_02622_v ...
    python analisis/detector_oraculo.py --prueba
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import leer_gt                                          # noqa: E402
from detecciones import escribir_detecciones_txt                     # noqa: E402

NIVELES = {"gt100": 1.0, "gt75": 0.75, "gt50": 0.50, "gt25": 0.25}
MARKOV = {"gtm75": 0.75, "gtm50": 0.50, "gtm25": 0.25}      # D47.6: fallos persistentes
PDD = 0.92                                                  # P(detectado | detectado en t-1), medido en el detector real
SIGMA = 0.05
NOMBRES = {"0": "car", "1": "truck", "2": "van", "3": "bus", "4": "freight car"}


def mascara_markov(ids, frames, recall, pdd, rng):
    """D47.6: por track, cadena detectado/perdido con P(d|d)=pdd y recall estacionario `recall` (filas en cualquier orden)."""
    pdm = recall * (1 - pdd) / (1 - recall)                # P(d|perdido) para que el estacionario sea `recall`
    keep = np.zeros(len(ids), bool)
    orden = np.lexsort((frames, ids))
    prev_id, estado = None, False
    for i in orden:
        if ids[i] != prev_id:
            estado, prev_id = rng.random() < recall, ids[i]
        else:
            estado = rng.random() < (pdd if estado else pdm)
        keep[i] = estado
    return keep


def degradar(xywh, conservar, sigma, rng, keep=None):
    """xywh float[N,4] → (máscara de cajas conservadas, cajas x1,y1,x2,y2 con ruido). conservar=1 y sigma=0: exactas.
    `keep` dado (D47.6) reemplaza al sorteo independiente por caja."""
    if keep is None:
        keep = rng.random(len(xywh)) < conservar if conservar < 1 else np.ones(len(xywh), bool)
    b = xywh[keep].astype(float).copy()
    if sigma > 0 and len(b):
        w, h = b[:, 2].copy(), b[:, 3].copy()
        cx = b[:, 0] + w / 2 + rng.normal(0, sigma, len(b)) * w
        cy = b[:, 1] + h / 2 + rng.normal(0, sigma, len(b)) * h
        w, h = w * np.exp(rng.normal(0, sigma, len(b))), h * np.exp(rng.normal(0, sigma, len(b)))
        b = np.stack([cx - w / 2, cy - h / 2, w, h], 1)
    return keep, np.stack([b[:, 0], b[:, 1], b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]], 1)


def generar(raiz_gt, salida, seqs, markov=False):
    for nivel, frac in (MARKOV if markov else NIVELES).items():
        d = Path(salida) / nivel
        d.mkdir(parents=True, exist_ok=True)
        json.dump(dict(pesos="GT (D47)", arquitectura="oraculo", imgsz=0, conf=1.0, iou=0, nombres_clases=NOMBRES,
                       conservar=frac, sigma=0 if frac == 1 else SIGMA, semilla=0, **({"markov_pdd": PDD} if markov else {})),
                  open(d / "firma.json", "w"), indent=1)
        for s in seqs:
            g = leer_gt(Path(raiz_gt) / s / "gt.txt")
            g = g[(g.clase == 1) & (g.considerar != 0)]
            rng = np.random.default_rng(0)
            km = mascara_markov(g.id.to_numpy(), g.frame.to_numpy(), frac, PDD, rng) if markov else None
            keep, xyxy = degradar(g[["x", "y", "w", "h"]].to_numpy(), frac, 0 if frac == 1 else SIGMA, rng, km)
            dets = np.column_stack([xyxy, np.ones(len(xyxy)), np.zeros(len(xyxy))]).astype(np.float32)
            escribir_detecciones_txt(d / f"{s}.txt", g.frame.to_numpy()[keep], dets)
            print(f"[oraculo] {nivel} {s}: {keep.sum()}/{len(g)} cajas")


def prueba():
    rng = np.random.default_rng(0)
    xywh = np.tile([[10, 20, 40, 30]], (4000, 1))
    k, b = degradar(xywh, 1.0, 0, rng)
    assert k.all() and np.allclose(b[0], [10, 20, 50, 50]), b[0]
    k, b = degradar(xywh, 0.5, 0.05, rng)
    assert 0.45 < k.mean() < 0.55, k.mean()
    cx = (b[:, 0] + b[:, 2]) / 2
    assert abs(cx.mean() - 30) < 0.2 and 1.6 < cx.std() < 2.4, (cx.mean(), cx.std())     # σ ≈ 0.05 · 40 = 2
    ids, frames = np.repeat(np.arange(200), 300), np.tile(np.arange(300), 200)
    k = mascara_markov(ids, frames, 0.25, PDD, rng)
    m = k.reshape(200, 300)
    pdd = (m[:, 1:] & m[:, :-1]).sum() / m[:, :-1].sum()
    assert abs(k.mean() - 0.25) < 0.03 and abs(pdd - PDD) < 0.03, (k.mean(), pdd)
    print(f"[oraculo] prueba OK: exactas sin ruido; 50 % conservadas con σ ≈ 5 % del lado; Markov recall {k.mean():.2f}, P(d|d) {pdd:.2f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gt", default="../datos/VisDrone/gt_benchmark")
    p.add_argument("--salida"); p.add_argument("--seq", nargs="*", default=[]); p.add_argument("--prueba", action="store_true")
    p.add_argument("--markov", action="store_true", help="D47.6: niveles gtm75/50/25 con fallos persistentes")
    a = p.parse_args()
    prueba() if a.prueba else generar(a.gt, a.salida, a.seq, a.markov)
