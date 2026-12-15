"""
v35_d48.py — Regla de elección y confirmación de Homo-Sort v3.5 (D48). Solo datos de desarrollo.

  Control D48.2: propio_v3 idéntico byte a byte a homo_sort en todas las corridas.
  D48.4: ΔHOTA de cada candidato contra propio_v3 (bootstrap pareado D28, protocolo `todos`) en desarrollo de UAVDT,
         val de VisDrone con el detector real, `gtm50` y `gt50`; válido si no es peor (IC superior ≥ 0) en los tres
         primeros y mejora en `gt50` (IC inferior > 0). Gana el de mayor ΔHOTA en gt50; a menos de 0.3, el más simple.
  D48.5: el elegido no puede ser significativamente peor que propio_v3 en validación de UAVDT (D40.1).
Salida: runs/diag_v35_uavdt/reporte/d48.csv y d48_veredicto.txt.  Uso (desde benchmark/): python analisis/v35_d48.py
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import evaluar_datos, preparar                        # noqa: E402
from gt import frames_anotados                                     # noqa: E402

VALIDACION = {"M0201", "M0202", "M0204", "M0206", "M0207", "M0401", "M0402", "M0603", "M0703", "M1005"}   # D40.1
CANDIDATOS = ["propio_v3_C10a1", "propio_v3_C10a2", "propio_v3_C10b"]                 # en orden de simplicidad
BASE = "propio_v3"
CONJUNTOS = {   # nombre: (manifiesto, run, filtro de secuencias)
    "UAVDT desarrollo": ("diagnostico_v35.yaml", "diag_v35_uavdt", lambda s: s not in VALIDACION),
    "UAVDT validación": ("diagnostico_v35.yaml", "diag_v35_uavdt", lambda s: s in VALIDACION),
    "VisDrone real": ("diagnostico_v35_visdrone.yaml", "diag_v35_vis_yolo8x", lambda s: True),
    "VisDrone gtm50": ("diagnostico_v35_visdrone.yaml", "diag_v35_vis_gtm50", lambda s: True),
    "VisDrone gt50": ("diagnostico_v35_visdrone.yaml", "diag_v35_vis_gt50", lambda s: True),
    "VisDrone gt25": ("diagnostico_v35_visdrone.yaml", "diag_v35_vis_gt25", lambda s: True),
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def evaluar(man_ruta, run, filtro):
    man = cargar_manifiesto(man_ruta)
    res = {e: {} for e in [BASE] + CANDIDATOS + ["homo_sort", "botsort"]}
    malos = []
    for sec in (s for s in man.secuencias if s.split == "ajuste" and filtro(s.nombre)):
        if sha(Path("runs") / run / BASE / f"{sec.nombre}.txt") != sha(Path("runs") / run / "homo_sort" / f"{sec.nombre}.txt"):
            malos.append(sec.nombre)
        gt = leer_gt(sec.gt)
        fr = frames_anotados(sec, gt)
        for e in res:
            data, _ = preparar(gt, leer_mot(Path("runs") / run / e / f"{sec.nombre}.txt"), fr, man.evaluacion, "todos")
            res[e][sec.nombre] = evaluar_datos(data)
    return res, malos


if __name__ == "__main__":
    filas, control = [], []
    for nombre, (m, run, f) in CONJUNTOS.items():
        res, malos = evaluar(m, run, f)
        control.append((nombre, len(res[BASE]), malos))
        for e in CANDIDATOS + ["botsort"]:
            for met in ("HOTA", "AssA", "DetA"):
                filas.append(dict(conjunto=nombre, A=e, B=BASE, **bootstrap_pareado(res[e], res[BASE], met, n=2000)))
    t = pd.DataFrame(filas)
    out = Path("runs/diag_v35_uavdt/reporte")
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "d48.csv", index=False)
    lineas = [f"Control D48.2 · {n}: propio_v3 = homo_sort en {k - len(mal)}/{k}" + (f" (DISTINTOS: {mal})" if mal else "")
              for n, k, mal in control]
    if any(mal for _, _, mal in control):
        lineas.append("CONTROL FALLA: no se aplica la regla (D48.2)")
    else:
        h = t[t.metrica == "HOTA"].set_index(["conjunto", "A"])
        validos = []
        for c in CANDIDATOS:
            r = lambda conj: h.loc[(conj, c)]
            ok = all(r(x).ic95_alto >= 0 for x in ("UAVDT desarrollo", "VisDrone real", "VisDrone gtm50")) \
                and r("VisDrone gt50").ic95_bajo > 0
            lineas.append(f"{c}: " + ", ".join(f"{x} {r(x).delta:+.2f} [{r(x).ic95_bajo:+.2f}, {r(x).ic95_alto:+.2f}]"
                                                for x in CONJUNTOS) + f" → {'VÁLIDO' if ok else 'no válido'}")
            if ok:
                validos.append((c, r("VisDrone gt50").delta))
        if not validos:
            lineas.append("Ningún candidato válido: Homo-Sort se queda en la v3 (D48.4)")
        else:
            mejor = max(d for _, d in validos)
            elegido = next(c for c, d in validos if mejor - d < 0.3)         # el más simple a menos de 0.3 del mejor
            v = h.loc[("UAVDT validación", elegido)]
            conf = v.ic95_alto >= 0
            lineas.append(f"Elegido (D48.4): {elegido}. Confirmación D48.5 en validación de UAVDT: ΔHOTA {v.delta:+.2f} "
                          f"[{v.ic95_bajo:+.2f}, {v.ic95_alto:+.2f}] → {'CONFIRMA' if conf else 'NO CONFIRMA: se queda la v3'}")
    texto = "\n".join(lineas)
    (out / "d48_veredicto.txt").write_text(texto + "\n", encoding="utf-8")
    print(t[t.metrica == "HOTA"].round(2).to_string(index=False))
    print("\n" + texto)
