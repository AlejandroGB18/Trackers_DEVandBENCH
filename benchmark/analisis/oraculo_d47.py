"""
oraculo_d47.py — D47: techo con detector perfecto y curva HOTA contra recall (solo VisDrone val)

Para el detector real (run v4_val) y los detectores hechos con el GT (v4_val_gt25 … gt100, y gtm25 … gtm75 de D47.6): medias por tracker
(HOTA, DetA, AssA, LocA, DetRe, IDSW) y Homo-Sort contra BoT-SORT, ucmc_grupo_train y ByteTrack, pareado por secuencia
(bootstrap D28, protocolo `todos`).
Salida: runs/v4_val_gt100/reporte/d47_medias.csv y d47_pareadas.csv.  Uso (desde benchmark/): python analisis/oraculo_d47.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

RUNS = {"real (yolo8x)": "v4_val", "gt25": "v4_val_gt25", "gt50": "v4_val_gt50", "gt75": "v4_val_gt75",
        "gtm25": "v4_val_gtm25", "gtm50": "v4_val_gtm50", "gtm75": "v4_val_gtm75",      # D47.6: fallos persistentes
        "gt100": "v4_val_gt100"}
RIVALES = ["botsort", "ucmc_grupo_train", "bytetrack"]

if __name__ == "__main__":
    medias = []
    for nombre, r in RUNS.items():
        d = pd.read_csv(Path("runs") / r / "eval" / "metricas.csv")
        d = d[d.protocolo == "todos"]
        m = d.groupby("tracker")[["HOTA", "DetA", "AssA", "LocA", "DetRe", "IDF1"]].mean().join(d.groupby("tracker").IDSW.sum())
        medias.append(m.reset_index().assign(detector=nombre))
    medias = pd.concat(medias)
    man = cargar_manifiesto("diagnostico_v4_oraculo.yaml")
    trackers = ["homo_sort"] + RIVALES
    res = {(r, t): {} for r in RUNS.values() for t in trackers}
    for sec in (s for s in man.secuencias if s.split == "ajuste"):
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for r, t in res:
            data, _ = preparar(gt, leer_mot(Path("runs") / r / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(r, t)][sec.nombre] = evaluar_datos(data)
    filas = [dict(detector=n, A="homo_sort", B=b, **bootstrap_pareado(res[(r, "homo_sort")], res[(r, b)], m, n=2000))
             for n, r in RUNS.items() for b in RIVALES for m in ("HOTA", "AssA")]
    pares = pd.DataFrame(filas)
    out = Path("runs/v4_val_gt100/reporte")
    out.mkdir(parents=True, exist_ok=True)
    medias.round(3).to_csv(out / "d47_medias.csv", index=False)
    pares.to_csv(out / "d47_pareadas.csv", index=False)
    print(medias.pivot(index="tracker", columns="detector", values="HOTA")[list(RUNS)].round(2).to_string())
    print(medias[medias.tracker == "homo_sort"].round(2).to_string(index=False))
    print(pares.round(2).to_string(index=False))
