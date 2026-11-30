"""
comparar_runs.py — Comprobaciones antes de evaluar: D35.3 (v1 → v1.1) y D39.3 (v1.1 → v2).

Compara byte a byte (sha256) las salidas por secuencia de dos runs. Los tiempos no se comparan (dependen de la máquina).
  v1.1 (D35.3): <seq>.txt (tracks) y <seq>_lateral.csv (decisor, P2) idénticos salvo propio_kf.
  v2   (D39.3): solo los <seq>.txt (el decisor cambia a propósito: filtro de paralaje apagado). Además, en la v2 la
                columna `paralaje` de todos los _lateral.csv tiene que ser 0.

Uso (desde benchmark/):
    python analisis/comparar_runs.py runs/v1 runs/v1_1
    python analisis/comparar_runs.py runs/v1_1 runs/v2 --v2
Termina con código 1 si alguna comprobación falla: en ese caso NO se evalúa.
"""
import hashlib
import sys
from pathlib import Path

# (etiqueta en la v1, etiqueta en la v1.1, ¿deben ser idénticas?)
PAREJAS = [
    ("bytetrack", "bytetrack", True),
    ("botsort", "botsort", True),
    ("ucmc_grupo_train", "ucmc_grupo_train", True),
    ("ucmc", "ucmc", True),
    ("ucmc_oraculo_seq", "ucmc_oraculo_seq", True),
    ("propio_kf", "propio_kf_v1", True),       # la v1 corrida otra vez
    ("propio_kf", "propio_kf", False),         # la corrección: debe cambiar
]

# v1.1 → v2 (D39.3): solo .txt
PAREJAS_V2 = [
    ("bytetrack", "bytetrack", True),
    ("botsort", "botsort", True),
    ("ucmc_grupo_train", "ucmc_grupo_train", True),
    ("ucmc", "ucmc", True),
    ("ucmc_oraculo_seq", "ucmc_oraculo_seq", True),
    ("propio_kf", "propio_kf_v1_1", True),     # la v1.1 corrida otra vez
    ("propio_kf", "propio_kf", False),         # D37: debe cambiar
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def comparar(run_a, run_b, parejas=None, sufijos=(".txt", "_lateral.csv"), nombres=("v1", "v1.1")):
    run_a, run_b = Path(run_a), Path(run_b)
    malas = []
    for ea, eb, iguales in parejas or PAREJAS:
        da, db = run_a / ea, run_b / eb
        if not da.exists() or not db.exists():
            print(f"  FALTA  {da if not da.exists() else db}")
            malas.append(eb)
            continue
        archivos = sorted(p.name for p in da.iterdir() if p.name.endswith(sufijos))
        dif = [n for n in archivos if not (db / n).exists() or sha(da / n) != sha(db / n)]
        ok = (not dif) if iguales else bool(dif)
        estado = "OK " if ok else "MAL"
        esperado = "idénticas" if iguales else "distintas"
        print(f"  {estado} {ea:>17} ({nombres[0]}) vs {eb:<17} ({nombres[1]}): {len(archivos) - len(dif)}/{len(archivos)} archivos "
              f"iguales; se esperaban {esperado}" + (f"; difieren: {dif[:6]}" if dif and iguales else ""))
        if not ok:
            malas.append(eb)
    return malas


def paralaje_apagado(run_b):
    """D39.3: con parallax_filter false, ningún track puede quedar marcado como paralaje."""
    import pandas as pd
    malas = []
    for d in sorted(p for p in Path(run_b).iterdir() if p.is_dir() and p.name not in ("eval", "reporte")):
        n = sum(int(pd.read_csv(f).paralaje.sum()) for f in d.glob("*_lateral.csv"))
        print(f"  {'OK ' if n == 0 else 'MAL'} {d.name:>17}: {n} frames marcados como paralaje (deben ser 0)")
        if n:
            malas.append(d.name)
    return malas


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--v2" in sys.argv:
        a, b = args[:2] if len(args) >= 2 else ("runs/v1_1", "runs/v2")
        print(f"[comparar_runs] {a} contra {b} (D39.3: solo tracks; el decisor cambia a propósito)")
        malas = comparar(a, b, PAREJAS_V2, (".txt",), ("v1.1", "v2")) + paralaje_apagado(b)
        if malas:
            print(f"[comparar_runs] NO EVALUAR: {malas} no cumplen D39.3. Pásame esta salida.")
            sys.exit(1)
        print("[comparar_runs] TODO OK: solo cambió propio_kf y el paralaje está apagado (D39.3). Se puede evaluar.")
        sys.exit(0)
    a, b = (args[:2] if len(args) >= 2 else ("runs/v1", "runs/v1_1"))
    print(f"[comparar_runs] {a} contra {b}")
    malas = comparar(a, b)
    if malas:
        print(f"[comparar_runs] NO EVALUAR: {malas} no cumplen D35.3. Pásame esta salida.")
        sys.exit(1)
    print("[comparar_runs] TODO OK: solo cambió propio_kf (D35.3). Se puede evaluar.")
