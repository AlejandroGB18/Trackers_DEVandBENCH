"""
detectores.py — Elección del detector de la v2 (D38). SOLO AJUSTE; no mira test.

Para cada candidato de `diagnostico_detector.yaml`:
  1. Importa sus detecciones (`tipo: archivo`, de detectar_lab.py) y las filtra a las 5 clases de vehículo.
  2. Calibra sus umbrales en ajuste con el mismo método que D32.1 (`ajuste.det_eval`): conf_high = mejor F1.
  3. Mide DetA combinado (detector solo, sin tracker) con su conf_high, y el recall por tamaño de vehículo.
Luego aplica la regla D38.2: el de mayor DetA es el "mejor"; de los que no son significativamente peores que él
(IC 95 % pareado por secuencia de ΔDetA incluye 0), gana el más rápido (mediana de ms/frame en ajuste).

Uso (desde benchmark/, con BENCH_DATOS):
    python analisis/detectores.py                                  # los 4 candidatos
    python analisis/detectores.py --detectores yolo8n --seq M0101  # prueba en la Mac
Salida: runs/diag_detector/{detectores.csv, <detector>/det_curva.csv, det_deta.csv, propuesta.json}
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ajuste import det_eval                                                    # noqa: E402
from comunes import DIR_RUNS, cargar_manifiesto, guardar_json, leer_gt          # noqa: E402
from detecciones import CacheDetecciones, cachear                              # noqa: E402
from estadistica import bootstrap_pareado                                      # noqa: E402
from evaluar import _xyxy, frac_dentro, iou                                    # noqa: E402
from gt import frames_anotados                                                 # noqa: E402

CANDIDATOS = ["yolo8x_640", "yolo8x_1024", "yolo11x_640", "yolo11x_1024"]          # D38.7: sin RT-DETR
CONTROL = "yolo8x_640"                       # el de la v1: debe reproducir D32.1 (conf_high 0.20, DetA 54.0)
TAMANOS = [(0, 16, "<16"), (16, 32, "16-32"), (32, 64, "32-64"), (64, 1e9, ">=64")]   # sqrt(área) del GT, px


def recall_por_tamano(gt, cache, frames, cfg, conf):
    """TP y GT por tamaño del vehículo del GT, a un umbral (IoU ≥ 0.5, húngaro, mismas reglas que det_eval)."""
    evaluadas, ignoradas = set(cfg.get("clases_evaluadas", [1])), set(cfg.get("clases_ignoradas", [0]))
    umbral_area = float(cfg.get("umbral_area_ignorada", 0.5))
    tp, n = np.zeros(len(TAMANOS), int), np.zeros(len(TAMANOS), int)
    gt_f = dict(tuple(gt.groupby("frame")))
    for f in frames:
        g = gt_f.get(int(f))
        if g is None:
            continue
        reg = _xyxy(g[g.clase.isin(ignoradas)])
        g = g[g.clase.isin(evaluadas) & (g.considerar != 0)]
        if len(g) == 0:
            continue
        lado = np.sqrt(g.w.to_numpy() * g.h.to_numpy())
        b = np.searchsorted([t[1] for t in TAMANOS], lado, side="right")
        np.add.at(n, b, 1)
        d = cache.por_frame(f, conf)
        if len(d) and len(reg):
            d = d[frac_dentro(d[:, :4], reg).max(1) < umbral_area]
        if len(d) == 0:
            continue
        s = iou(_xyxy(g), d[:, :4])
        r, c = linear_sum_assignment(-s)
        ok = r[s[r, c] >= 0.5]
        np.add.at(tp, b[ok], 1)
    return tp, n


def ms_frame(perfil):
    p = Path(perfil["carpeta"]) / "tiempos.csv"
    return float(pd.read_csv(p).ms_frame.median()) if p.exists() else np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifiesto", default="diagnostico_detector.yaml")
    ap.add_argument("--detectores", nargs="*", default=CANDIDATOS)
    ap.add_argument("--seq", nargs="*", default=None)
    ap.add_argument("--run", default="diag_detector")
    a = ap.parse_args()
    man = cargar_manifiesto(a.manifiesto)
    secs = [s for s in man.secuencias if s.split == "ajuste" and s.gt and (not a.seq or s.nombre in a.seq)]
    out = DIR_RUNS / a.run
    filas, res = [], {}
    for det in a.detectores:
        perfil = man.detectores[det]
        caches = {}
        for s in secs:
            caches[s.nombre] = CacheDetecciones(cachear(s, det, perfil))
        curva, deta, prop, res[det] = det_eval(secs, caches, man.evaluacion, frames_anotados, con_res=True)
        (out / det).mkdir(parents=True, exist_ok=True)
        curva.round(4).to_csv(out / det / "det_curva.csv", index=False)
        deta.round(2).to_csv(out / det / "det_deta.csv", index=False)
        guardar_json(out / det / "propuesta.json", prop)
        tp, n = np.zeros(len(TAMANOS), int), np.zeros(len(TAMANOS), int)
        for s in secs:
            gt = leer_gt(s.gt)
            t, m = recall_por_tamano(gt, caches[s.nombre], frames_anotados(s, gt), man.evaluacion, prop["conf_high"])
            tp, n = tp + t, n + m
        g = deta[deta.secuencia == "COMBINADO_global"].iloc[0]
        f = dict(detector=det, conf_high=prop["conf_high"], conf_low=prop["conf_low"], F1=prop["f1_en_conf_high"],
                 DetA=g.DetA, DetRe=g.DetRe, DetPr=g.DetPr, ms_frame=ms_frame(perfil))
        for (_, _, nom), x, y in zip(TAMANOS, tp, n):
            f[f"recall_{nom}"] = 100 * x / max(y, 1)
            f[f"gt_{nom}"] = int(y)
        filas.append(f)
        print(f"[detectores] {det}: conf_high {prop['conf_high']}, DetA {g.DetA:.1f}")
    t = pd.DataFrame(filas)

    mejor = t.loc[t.DetA.idxmax(), "detector"]
    for col, ref in (("vs_mejor", mejor), ("vs_control", CONTROL if CONTROL in res else None)):
        for i, det in enumerate(t.detector):
            if ref is None or det == ref or len(secs) < 2:
                continue
            b = bootstrap_pareado(res[det], res[ref], "DetA", n=2000)
            t.loc[i, f"dDetA_{col}"] = b["delta"]
            t.loc[i, f"ic_{col}"] = f"[{b['ic95_bajo']:+.2f}, {b['ic95_alto']:+.2f}]"
            t.loc[i, f"ic_alto_{col}"] = b["ic95_alto"]
    t.to_csv(out / "detectores.csv", index=False)
    pd.set_option("display.width", 250)
    print(t.drop(columns=[c for c in t.columns if c.startswith(("gt_", "ic_alto"))]).round(2).to_string(index=False))
    print("\nVehículos del GT por tamaño en ajuste:", {k: int(t[k].iloc[0]) for k in t.columns if k.startswith("gt_")})

    if CONTROL in res:
        c = t[t.detector == CONTROL].iloc[0]
        ok = c.conf_high == 0.20 and abs(c.DetA - 54.0) <= 0.3
        print(f"[D38] control {CONTROL}: conf_high {c.conf_high}, DetA {c.DetA:.1f} → "
              f"{'OK, reproduce D32.1/D32.2' if ok else 'NO reproduce D32 (revisar antes de elegir)'}")
    validos = t[(t.detector == mejor) | (t.get("ic_alto_vs_mejor", pd.Series(dtype=float)) >= 0)]
    elegido = validos.sort_values(["ms_frame", "DetA"], ascending=[True, False]).iloc[0].detector
    print(f"[D38.2] mejor DetA: {mejor}; no peores que él: {list(validos.detector)}")
    print(f"[D38.2] ELEGIDO para la v2: {elegido}")


if __name__ == "__main__":
    main()
