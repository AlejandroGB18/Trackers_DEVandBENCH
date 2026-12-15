"""
v4.py — Hipótesis principal y comparaciones de la v4 fijadas en D44.10 (bootstrap por secuencia, D28; protocolo `todos`).

  Principal (D44.10): homo_sort contra BoT-SORT en HOTA y AssA, yolo8x a 640. CONFIRMA si los dos IC 95 % excluyen
  el 0 a favor de homo_sort; si alguno incluye el 0, NO CONFIRMA.
  Secundarias: homo_sort contra ByteTrack, ucmc_grupo_train y propio_kf_v2 (v2 → v3); las mismas a 1024; y cada
  tracker del ranking a 1024 contra 640.
Salida: runs/<run>/reporte/v4_pareadas.csv y v4_veredicto.txt.

    python analisis/v4.py                                   # test-dev: runs v4 y v4_det1024
    python analisis/v4.py --split ajuste --run v4_val --run1024 v4_val_det1024   # ensayo en val (D44.8)
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

METRICAS = ("HOTA", "DetA", "AssA", "IDF1")
RANKING = ["homo_sort", "bytetrack", "botsort", "ucmc_grupo_train"]


def parejas(r640, r1024):
    p = [("PRINCIPAL (D44.10)", (r640, "homo_sort"), (r640, "botsort"))]
    p += [(f"secundaria ({r})", (r, "homo_sort"), (r, t)) for r in (r640, r1024)
          for t in ("bytetrack", "ucmc_grupo_train", "propio_kf_v2")]
    p += [(f"secundaria ({r1024})", (r1024, "homo_sort"), (r1024, "botsort"))]
    p += [("detector 1024", (r1024, t), (r640, t)) for t in RANKING]
    return p


def veredicto(t):
    pr = t[(t.comparacion == "PRINCIPAL (D44.10)") & t.metrica.isin(["HOTA", "AssA"])].set_index("metrica")
    ok = all(pr.loc[m, "ic95_bajo"] > 0 for m in ("HOTA", "AssA"))
    lineas = [f"{m}: Δ {pr.loc[m, 'delta']:+.2f} [{pr.loc[m, 'ic95_bajo']:+.2f}, {pr.loc[m, 'ic95_alto']:+.2f}], "
              f"gana en {int(pr.loc[m, 'gana_en'])}/{int(pr.loc[m, 'n_secuencias'])}" for m in ("HOTA", "AssA")]
    return ("CONFIRMA" if ok else "NO CONFIRMA"), lineas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="test")
    ap.add_argument("--run", default="v4")
    ap.add_argument("--run1024", default="v4_det1024")
    a = ap.parse_args()
    man = cargar_manifiesto("v4.yaml")
    pa = parejas(a.run, a.run1024)
    claves = {k for _, x, y in pa for k in (x, y)}
    res = {k: {} for k in claves}
    for sec in (s for s in man.secuencias if s.split == a.split):
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for run, t in claves:
            data, _ = preparar(gt, leer_mot(Path("runs") / run / t / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[(run, t)][sec.nombre] = evaluar_datos(data)
    filas = [dict(comparacion=q, A=f"{x[1]} ({x[0]})", B=f"{y[1]} ({y[0]})", **bootstrap_pareado(res[x], res[y], m, n=2000))
             for q, x, y in pa for m in METRICAS]
    t = pd.DataFrame(filas)
    out = Path("runs") / a.run / "reporte"
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "v4_pareadas.csv", index=False)
    v, lineas = veredicto(t)
    texto = f"Hipótesis principal D44.10 (homo_sort contra BoT-SORT, {a.run}, split {a.split}): {v}\n" + "\n".join(lineas)
    (out / "v4_veredicto.txt").write_text(texto + "\n", encoding="utf-8")
    print(t.round(2).to_string(index=False))
    print("\n" + texto)
