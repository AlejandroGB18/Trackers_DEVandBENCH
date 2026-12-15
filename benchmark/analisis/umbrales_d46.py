"""
umbrales_d46.py — Diagnóstico: ¿cambia la comparación de la v4 si se cambian los umbrales del detector? (solo VisDrone val)

Los umbrales de la v4 (conf_high 0.20, conf_low 0.05) se calibraron en UAVDT y se congelaron (D44.2). Aquí se comparan
los mismos 6 trackers de v4.yaml con otros valores de conf_high en las 6 secuencias de val (split ajuste):
  0.05 = recalibrado en val con la regla D21/D32.1 (`bench.py ajuste`), conf_low 0.05 → sin segunda ronda
  0.10, 0.30, 0.50 = rejilla de sensibilidad; 0.20 = oficial (run v4_val) y su repetición de control (v4_val_umbrales_020)
Cada run sale de su manifiesto `diagnostico_v4_umbrales*.yaml` (copia de v4.yaml; solo cambia conf_high).

Salida en runs/v4_val_umbrales/reporte/:
  d46_medias.csv     media por secuencia de HOTA/DetA/AssA/IDF1 y suma de IDSW, por tracker y umbral (protocolo todos)
  d46_pareadas.csv   bootstrap pareado por secuencia (D28, n = 2000) de Homo-Sort contra BoT-SORT, UCMC por grupo y
                     ByteTrack, en cada umbral; `delta` es sobre conteos combinados, como en D45
Uso (desde benchmark/): python analisis/umbrales_d46.py
NUNCA se corre sobre test (test-dev de VisDrone y test de UAVDT están cerrados: D39.7, D44.11).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

# conf_high → run (todas con conf_low = conf_entrada = 0.05)
RUNS = {"0.05 (recalibrado en val)": "v4_val_umbrales", "0.10": "v4_val_umbrales_010",
        "0.20 (oficial)": "v4_val", "0.20 (control)": "v4_val_umbrales_020",
        "0.30": "v4_val_umbrales_030", "0.50": "v4_val_umbrales_050"}
TRACKERS = ["homo_sort", "botsort", "ucmc_grupo_train", "bytetrack", "propio_kf_v2", "ucmc"]
PAREJAS = [("homo_sort", "botsort"), ("homo_sort", "ucmc_grupo_train"), ("homo_sort", "bytetrack")]
METRICAS = ("HOTA", "DetA", "AssA", "IDF1")

if __name__ == "__main__":
    man = cargar_manifiesto("diagnostico_v4_umbrales.yaml")      # solo para leer GT y secuencias de val
    secs = [s for s in man.secuencias if s.split == "ajuste"]
    assert len(secs) == 6 and all(s.split == "ajuste" for s in secs)

    medias = []
    for umbral, r in RUNS.items():
        m = pd.read_csv(Path("runs") / r / "eval" / "metricas.csv")
        m = m[(m.protocolo == "todos") & m.secuencia.isin([s.nombre for s in secs])]
        for t in TRACKERS:
            x = m[m.tracker == t]
            assert len(x) == 6, (r, t, len(x))
            medias.append(dict(conf_high=umbral, run=r, tracker=t, **{k: x[k].mean() for k in METRICAS},
                               IDSW=int(x.IDSW.sum()), DetRe=x.DetRe.mean(), DetPr=x.DetPr.mean()))
    medias = pd.DataFrame(medias)

    trackers = {t for p in PAREJAS for t in p}
    res = {(r, t): {} for r in RUNS.values() for t in trackers}
    for sec in secs:
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for r, t in res:
            data, _ = preparar(gt, leer_mot(Path("runs") / r / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(r, t)][sec.nombre] = evaluar_datos(data)
    filas = [dict(conf_high=u, run=r, A=a, B=b, **bootstrap_pareado(res[(r, a)], res[(r, b)], k, n=2000))
             for u, r in RUNS.items() for a, b in PAREJAS for k in METRICAS]
    par = pd.DataFrame(filas)

    out = Path("runs/v4_val_umbrales/reporte")
    out.mkdir(parents=True, exist_ok=True)
    medias.to_csv(out / "d46_medias.csv", index=False)
    par.to_csv(out / "d46_pareadas.csv", index=False)
    pd.set_option("display.width", 250)
    print(medias.drop(columns="run").round(2).to_string(index=False))
    print(par.drop(columns=["run", "n_secuencias"]).round(2).to_string(index=False))
