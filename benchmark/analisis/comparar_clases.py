"""
comparar_clases.py — ¿El id de clase significa lo mismo en dos detectores? (D38.1, para RT-DETRv2)

Empareja las detecciones de dos carpetas de detecciones (mismo formato de detectar_lab.py) frame a frame, con IoU ≥ 0.5
(húngaro) y confianza ≥ --conf en ambas. Imprime la matriz de confusión de ids. Si el orden coincide, la diagonal
domina: la regla es ≥ 70 % de los pares en la diagonal y que cada id de A tenga su máximo en el mismo id de B.

    python analisis/comparar_clases.py $BENCH_DATOS/detecciones/yolo8x $BENCH_DATOS/detecciones/rtdetr_640 --seq M0101
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

COLS = ["frame", "id", "x", "y", "w", "h", "conf", "cls", "a", "b"]


def iou(a, b):
    ax2, ay2, bx2, by2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3], b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    i = iw * ih
    return i / ((a[:, 2] * a[:, 3])[:, None] + (b[:, 2] * b[:, 3])[None] - i)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--seq", nargs="+", required=True)
    ap.add_argument("--conf", type=float, default=0.3)
    x = ap.parse_args()
    pares = []
    for s in x.seq:
        da = pd.read_csv(Path(x.a) / f"{s}.txt", header=None, names=COLS)
        db = pd.read_csv(Path(x.b) / f"{s}.txt", header=None, names=COLS)
        da, db = da[da.conf >= x.conf], db[db.conf >= x.conf]
        gb = dict(tuple(db.groupby("frame")))
        for f, fa in da.groupby("frame"):
            if f not in gb:
                continue
            fb = gb[f]
            m = iou(fa[["x", "y", "w", "h"]].values, fb[["x", "y", "w", "h"]].values)
            r, c = linear_sum_assignment(-m)
            for i, j in zip(r, c):
                if m[i, j] >= 0.5:
                    pares.append((int(fa.cls.iloc[i]), int(fb.cls.iloc[j])))
    if not pares:
        sys.exit("[clases] sin pares emparejados")
    p = pd.DataFrame(pares, columns=["A", "B"])
    t = pd.crosstab(p.A, p.B)
    print(f"[clases] {len(p)} pares (filas = {Path(x.a).name}, columnas = {Path(x.b).name})")
    print(t.to_string())
    diag = float((p.A == p.B).mean())
    maximos = {int(k): int(v.idxmax()) for k, v in t.iterrows()}
    ok = diag >= 0.70 and all(k == v for k, v in maximos.items())
    print(f"[clases] diagonal {diag:.0%}; máximo por fila {maximos}")
    print("[clases] OK: mismo orden de clases" if ok else "[clases] NO coincide el orden: revisar antes de seguir")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
