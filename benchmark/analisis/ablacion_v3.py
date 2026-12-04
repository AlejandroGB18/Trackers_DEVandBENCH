"""
ablacion_v3.py — Resultado de la ablación de Homo-Sort v3 (C1-C7) en ajuste, con la regla D40.

1. Control: si se da el run de referencia, `propio_A4` tiene que ser idéntico byte a byte (sha256) a
   `propio_A4_tentativos` de ese run. Si no, se detiene (código 1).
2. Desarrollo (20 secuencias): cada variante contra A4 (ΔHOTA, ΔAssA, IC pareado D28) y la regla D40 sobre los
   candidatos acumulados.
3. Validación (10 secuencias, fijadas en D40): el elegido contra A4. Confirma o vuelve a A4.
4. Objetivo declarado (D40.3): IDSW < BoT-SORT y AssA ≥ BoT-SORT, en desarrollo, validación y las 30.
Protocolo `todos` (en ajuste no hay moving revisado).

Uso (desde benchmark/):
    python analisis/ablacion_v3.py runs/diag_v3 runs/diag_v2b
    python analisis/ablacion_v3.py runs/diag_v3b runs/diag_v3_mac --d41      # combinación D41 (C2, C5, C6)
Salida: runs/diag_v3/eval/ablacion_v3.csv (todas las variantes, por partición).
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comunes import cargar_manifiesto, leer_gt, leer_mot          # noqa: E402
from estadistica import bootstrap_pareado                          # noqa: E402
from evaluar import combinar, evaluar_datos, preparar, resumen     # noqa: E402
from gt import frames_anotados                                     # noqa: E402

A4 = "propio_A4"
# D40.1: validación fijada antes de correr (semilla 40, 1/3 de cada grupo de vuelo). El resto es desarrollo.
VALIDACION = {"M0201", "M0202", "M0204", "M0206", "M0207", "M0401", "M0402", "M0603", "M0703", "M1005"}
# D40.2: candidatos (acumulados en el orden de la investigación) y cuántos cambios tiene cada uno sobre A4
CANDIDATOS = {A4: 0, "propio_A4_C1_activar2": 1, **{f"propio_A4_C1a{k}": k for k in range(2, 8)}}
# D41: C2, C5 y C6 acumulados en el orden de su ΔAssA en desarrollo (D40.5)
REGLA = "D40"
CANDIDATOS_D41 = {A4: 0, "propio_A4_C2_dedup": 1, "propio_A4_C25": 2, "propio_A4_C256": 3}
METRICAS = ("HOTA", "DetA", "AssA", "IDF1", "IDSW", "IDs")


def ic(b):
    return f"{b['delta']:+.2f} [{b['ic95_bajo']:+.2f}, {b['ic95_alto']:+.2f}]"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def control(run, ref, seqs, ets):
    """Las etiquetas propio_ que también están en ref deben ser idénticas; si no hay ninguna, A4 contra
    propio_A4_tentativos (diag_v2b)."""
    pares = [(e, e) for e in ets if e.startswith("propio_") and (ref / e).is_dir()] or [(A4, "propio_A4_tentativos")]
    ok = True
    for e, r in pares:
        malos = [s for s in seqs if sha(run / e / f"{s}.txt") != sha(ref / r / f"{s}.txt")]
        print(f"[control] {e} idéntico a {ref.name}/{r}: {len(seqs) - len(malos)}/{len(seqs)}")
        ok &= not malos
    return ok


def elegir(dev):
    """Regla D40.2 sobre desarrollo. Devuelve (elegido, líneas de texto)."""
    cand = [c for c in CANDIDATOS if c in dev]  # CANDIDATOS lo cambia --d41
    assa = {c: resumen(combinar(dev[c]))["AssA"] for c in cand}
    mejor = max(cand, key=assa.get)
    txt, validos = [f"[{REGLA}] mejor AssA en desarrollo: {mejor} ({assa[mejor]:.2f})"], []
    for c in cand:
        a = bootstrap_pareado(dev[c], dev[mejor], "AssA", n=2000) if c != mejor else None
        h = bootstrap_pareado(dev[c], dev[A4], "HOTA", n=2000) if c != A4 else None
        ok_a = a is None or a["ic95_alto"] >= 0      # no significativamente peor que el mejor
        ok_h = h is None or h["ic95_alto"] >= 0      # HOTA no significativamente bajo A4
        txt.append(f"  {c:24s} cambios={CANDIDATOS[c]}  AssA={assa[c]:.2f}  ΔAssA vs mejor={'—' if a is None else ic(a)}"
                   f"  ΔHOTA vs A4={'—' if h is None else ic(h)}  válido={ok_a and ok_h}")
        if ok_a and ok_h:
            validos.append(c)
    elegido = min(validos, key=lambda c: (CANDIDATOS[c], -assa[c]))
    return elegido, txt + [f"[{REGLA}] ELEGIDO en desarrollo: {elegido}"]


def confirma(val, elegido):
    """D40.2: en validación, ΔAssA ≥ 0 contra A4 y HOTA no significativamente bajo A4."""
    if elegido == A4:
        return True, f"[{REGLA}] el elegido es A4: no hay nada que confirmar"
    a = bootstrap_pareado(val[elegido], val[A4], "AssA", n=2000)
    h = bootstrap_pareado(val[elegido], val[A4], "HOTA", n=2000)
    ok = a["delta"] >= 0 and h["ic95_alto"] >= 0
    return ok, f"[{REGLA}] validación {elegido} vs A4: ΔAssA={ic(a)}  ΔHOTA={ic(h)}  → {'CONFIRMA' if ok else 'NO confirma: queda A4'}"


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--d41"]
    if "--d41" in sys.argv:
        CANDIDATOS, REGLA = CANDIDATOS_D41, "D41"
    run = Path(args[0] if args else "runs/diag_v3")
    meta = json.load(open(run / "run.json"))
    seqs = sorted(meta["secuencias"])
    if len(seqs) != 30 or not VALIDACION <= set(seqs):
        sys.exit(f"Se esperaban las 30 secuencias de ajuste con las 10 de validación de D40; hay {len(seqs)}")
    ets = [t["etiqueta"] for t in meta["trackers"]]
    if len(args) > 1 and not control(run, Path(args[1]), seqs, ets):
        sys.exit(1)
    man = cargar_manifiesto("diagnostico_v3.yaml")
    res = {e: {} for e in ets}
    for sec in (s for s in man.secuencias if s.nombre in seqs):
        gt = leer_gt(sec.gt)
        frames = frames_anotados(sec, gt)
        for e in ets:
            data, _ = preparar(gt, leer_mot(run / e / f"{sec.nombre}.txt"), frames, man.evaluacion, "todos")
            res[e][sec.nombre] = evaluar_datos(data)
    part = {"desarrollo": {e: {s: r for s, r in d.items() if s not in VALIDACION} for e, d in res.items()},
            "validacion": {e: {s: r for s, r in d.items() if s in VALIDACION} for e, d in res.items()},
            "todas": res}

    filas = []
    for p, d in part.items():
        for e in ets:
            r = resumen(combinar(d[e]))
            f = dict(particion=p, tracker=e, **{k: r[k] for k in METRICAS})
            if e.startswith("propio_") and e != A4:
                for m in ("HOTA", "AssA"):
                    b = bootstrap_pareado(d[e], d[A4], m, n=2000)
                    f[f"d{m}_vs_A4"], f[f"d{m}_vs_A4_ic"], f[f"{m}_gana_en"] = b["delta"], ic(b), b["gana_en"]
            filas.append(f)
    t = pd.DataFrame(filas)
    (run / "eval").mkdir(exist_ok=True)
    t.to_csv(run / "eval" / "ablacion_v3.csv", index=False)
    pd.set_option("display.width", 250)
    print(t[t.particion == "desarrollo"].drop(columns="particion").round(2).to_string(index=False))

    print()
    elegido, txt = elegir(part["desarrollo"])
    print("\n".join(txt))
    ok, linea = confirma(part["validacion"], elegido)
    print(linea)
    final = elegido if ok else A4
    print(f"[{REGLA}] RESULTADO: {final}")

    print("\n[D40.3] objetivo (IDSW < BoT-SORT y AssA ≥ BoT-SORT):")
    for p, d in part.items():
        rf, rb = resumen(combinar(d[final])), resumen(combinar(d["botsort"]))
        b = bootstrap_pareado(d[final], d["botsort"], "AssA", n=2000)
        print(f"  {p:10s} IDSW {rf['IDSW']:.0f} vs {rb['IDSW']:.0f}  AssA {rf['AssA']:.2f} vs {rb['AssA']:.2f}"
              f"  ΔAssA={ic(b)}  → {'cumple' if rf['IDSW'] < rb['IDSW'] and rf['AssA'] >= rb['AssA'] else 'no cumple'}")
