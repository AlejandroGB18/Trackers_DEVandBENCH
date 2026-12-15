"""
nms_d45.py — D45: ¿cambia la ventaja de Homo-Sort cuando el detector no tiene duplicados? (solo VisDrone val)

Compara, pareado por secuencia (bootstrap D28, protocolo `todos`), Homo-Sort contra BoT-SORT y contra la v2 (A4) con
las detecciones originales (run v4_val) y con NMS sin clase (run v4_val_agn).
Salida: runs/v4_val_agn/reporte/d45.csv.  Uso (desde benchmark/): python analisis/nms_d45.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

RUNS = {"original": "v4_val", "sin duplicados": "v4_val_agn"}
PAREJAS = [("homo_sort", "botsort"), ("homo_sort", "propio_kf_v2"), ("propio_kf_v2", "botsort")]

if __name__ == "__main__":
    man = cargar_manifiesto("diagnostico_v4_nms.yaml")
    trackers = {t for p in PAREJAS for t in p}
    res = {(r, t): {} for r in RUNS.values() for t in trackers}
    for sec in (s for s in man.secuencias if s.split == "ajuste"):
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for r, t in res:
            data, _ = preparar(gt, leer_mot(Path("runs") / r / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(r, t)][sec.nombre] = evaluar_datos(data)
    filas = [dict(detecciones=nombre, A=a, B=b, **bootstrap_pareado(res[(r, a)], res[(r, b)], m, n=2000))
             for nombre, r in RUNS.items() for a, b in PAREJAS for m in ("HOTA", "DetA", "AssA", "IDF1")]
    t = pd.DataFrame(filas)
    out = Path("runs/v4_val_agn/reporte")
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "d45.csv", index=False)
    print(t.round(2).to_string(index=False))
