"""
v3.py — Control y comparaciones pareadas de la v3 fijados en D43 (bootstrap por secuencia, D28; protocolo `todos`).

  1. Control (D43.3 y D43.6): los trackers que no cambian, corridos otra vez en la Mac, tienen que dar las mismas
     métricas combinadas que la v2 del laboratorio (diferencia ≤ 0.05 en HOTA, DetA, AssA e IDF1).
  2. Pareadas (D43.5): homo_sort contra propio_kf_v2 (v2 → v3) y contra BoT-SORT, a 640 y a 1024.
  3. Detector a 1024 (D43.6): cada tracker del ranking en runs/v3_det1024 contra runs/v3.
Salidas: runs/v3/reporte/v3_control.csv y v3_pareadas.csv.  Uso (desde benchmark/): python analisis/v3.py
Termina con código 1 si el control falla, sin calcular las pareadas.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

TOL = 0.05
METRICAS = ("HOTA", "DetA", "AssA", "IDF1")
# (tracker en la v3, tracker en la v2): los que no cambian de v2 a v3
CONTROL = [(t, t) for t in ("bytetrack", "botsort", "ucmc_grupo_train", "ucmc", "ucmc_oraculo_seq")] + \
          [("propio_kf_v2", "propio_kf")]
RANKING = ["homo_sort", "bytetrack", "botsort", "ucmc_grupo_train"]
PAREJAS = [(f"v2 → v3 ({r})", (r, "homo_sort"), (r, "propio_kf_v2")) for r in ("v3", "v3_det1024")] + \
          [(f"contra BoT-SORT ({r})", (r, "homo_sort"), (r, "botsort")) for r in ("v3", "v3_det1024")] + \
          [("detector 1024 (D43.6)", ("v3_det1024", t), ("v3", t)) for t in RANKING]


def combinado(run):
    d = pd.read_csv(Path("runs") / run / "eval" / "metricas.csv")
    d = d[(d.protocolo == "todos") & d.secuencia.str.startswith("COMBINADO")]
    return d.set_index("tracker")


def control():
    filas = []
    for r3, r2 in (("v3", "v2"), ("v3_det1024", "v2_det1024")):
        a, b = combinado(r3), combinado(r2)
        for t3, t2 in CONTROL:
            for m in METRICAS:
                dif = a.loc[t3, m] - b.loc[t2, m]
                filas.append(dict(run=r3, tracker=t3, contra=f"{t2} ({r2})", metrica=m,
                                  v3=a.loc[t3, m], v2=b.loc[t2, m], dif=dif, ok=abs(dif) <= TOL))
    return pd.DataFrame(filas)


if __name__ == "__main__":
    out = Path("runs/v3/reporte")
    out.mkdir(parents=True, exist_ok=True)
    c = control()
    c.to_csv(out / "v3_control.csv", index=False)
    print(c.groupby(["run", "tracker"]).dif.apply(lambda s: s.abs().max()).round(3).to_string())
    if not c.ok.all():
        print("\n[v3] CONTROL D43.3 FALLA:\n" + c[~c.ok].round(3).to_string(index=False))
        sys.exit(1)
    print("[v3] control D43.3 OK: todos dentro de ±0.05")

    man = cargar_manifiesto("v3.yaml")
    claves = {k for _, a, b in PAREJAS for k in (a, b)}
    res = {k: {} for k in claves}
    for sec in (s for s in man.secuencias if s.split == "test"):
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for run, t in claves:
            data, _ = preparar(gt, leer_mot(Path("runs") / run / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(run, t)][sec.nombre] = evaluar_datos(data)
    filas = []
    for que, a, b in PAREJAS:
        for m in METRICAS:
            r = bootstrap_pareado(res[a], res[b], m, n=2000)
            filas.append(dict(comparacion=que, A=f"{a[1]} ({a[0]})", B=f"{b[1]} ({b[0]})", **r))
    t = pd.DataFrame(filas)
    t.to_csv(out / "v3_pareadas.csv", index=False)
    print(t.round(2).to_string(index=False))
