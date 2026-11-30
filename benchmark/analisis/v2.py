"""
v2.py — Comparaciones pareadas de la v2 fijadas en D39.5 y D39.6 (bootstrap por secuencia, D28; protocolo `todos`).

  1. Cambio de tracker (D39.5): propio_kf contra propio_kf_v1_1, dentro de runs/v2.
  2. Detector a 1024 (D39.6): cada tracker del ranking en runs/v2_det1024 contra runs/v2.
Salida: runs/v2/reporte/v2_pareadas.csv.  Uso (desde benchmark/): python analisis/v2.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

RANKING = ["propio_kf", "bytetrack", "botsort", "ucmc_grupo_train"]
PAREJAS = [("tracker (D39.5)", ("v2", "propio_kf"), ("v2", "propio_kf_v1_1"))] + \
          [("detector 1024 (D39.6)", ("v2_det1024", t), ("v2", t)) for t in RANKING]

if __name__ == "__main__":
    man = cargar_manifiesto("v2.yaml")
    claves = {c for _, a, b in PAREJAS for c in (a, b)}
    res = {c: {} for c in claves}
    for sec in (s for s in man.secuencias if s.split == "test"):
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for run, t in claves:
            data, _ = preparar(gt, leer_mot(Path("runs") / run / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(run, t)][sec.nombre] = evaluar_datos(data)
    filas = []
    for que, a, b in PAREJAS:
        for m in ("HOTA", "DetA", "AssA", "IDF1"):
            r = bootstrap_pareado(res[a], res[b], m, n=2000)
            filas.append(dict(comparacion=que, A=f"{a[1]} ({a[0]})", B=f"{b[1]} ({b[0]})", **r))
    t = pd.DataFrame(filas)
    t.to_csv("runs/v2/reporte/v2_pareadas.csv", index=False)
    print(t.round(2).to_string(index=False))
