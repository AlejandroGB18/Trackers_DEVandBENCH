"""
figuras_informe.py — Figuras de docs/informe-benchmark.md, a partir de los CSV ya versionados en docs/.

Uso (desde benchmark/):  python analisis/figuras_informe.py      → docs/informe/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np                # noqa: E402
import pandas as pd               # noqa: E402
import yaml                       # noqa: E402

D = Path(__file__).resolve().parents[2] / "docs"
OUT = D / "informe"
RUNS = {"v1": D / "resultados-v1", "v1.1": D / "resultados-v1_1", "v2": D / "resultados-v2/v2",
        "v2 · 1024": D / "resultados-v2/v2_det1024"}
TRK = ["propio_kf", "bytetrack", "botsort", "ucmc_grupo_train"]
NOMBRE = {"propio_kf": "propio_kf", "bytetrack": "ByteTrack", "botsort": "BoT-SORT", "ucmc_grupo_train": "UCMC"}
# Paleta categórica de referencia (dataviz), orden fijo; el marcador es la segunda codificación (no solo color).
COLOR = {"propio_kf": "#2a78d6", "bytetrack": "#eb6834", "botsort": "#1baf7a", "ucmc_grupo_train": "#eda100"}
MARCA = {"propio_kf": "o", "bytetrack": "s", "botsort": "D", "ucmc_grupo_train": "^"}
TINTA, TINTA2, REJILLA = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({"font.size": 10, "axes.edgecolor": REJILLA, "axes.labelcolor": TINTA2, "xtick.color": TINTA2,
                     "ytick.color": TINTA2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})


def separar(ys, minimo):
    """Posiciones de etiqueta con al menos `minimo` de separación vertical, conservando el orden."""
    orden = np.argsort(ys)
    pos = np.array(ys, float)[orden]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + minimo)
    out = np.empty_like(pos)
    out[orden] = pos
    return out


def etiquetas_derecha(ax, x, ys, textos, minimo, dx=0.08):
    for y, yl, t in zip(ys, separar(ys, minimo), textos):
        ax.annotate(t, (x, y), xytext=(x + dx, yl), va="center", fontsize=9, color=TINTA,
                    arrowprops=dict(arrowstyle="-", color=REJILLA, lw=0.8) if abs(yl - y) > minimo / 3 else None)


def combinado(run):
    m = pd.read_csv(RUNS[run] / "eval/metricas.csv")
    m = m[(m.protocolo == "todos") & m.secuencia.str.startswith("COMBINADO")]
    return m.set_index("tracker")


def guardar(fig, nombre):
    fig.savefig(OUT / nombre, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"[figuras] {OUT / nombre}")


def fig_hota_versiones():
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    xs = list(RUNS)
    for t in TRK:
        y = [combinado(r).loc[t, "HOTA"] for r in xs]
        ax.plot(range(len(xs)), y, color=COLOR[t], lw=2, marker=MARCA[t], ms=8, mec="#fcfcfb", mew=1.5)
    fin = [combinado(xs[-1]).loc[t, "HOTA"] for t in TRK]
    etiquetas_derecha(ax, len(xs) - 1, fin, [f"{NOMBRE[t]} {v:.1f}" for t, v in zip(TRK, fin)], 0.45, 0.12)
    ax.set_xticks(range(len(xs)), ["v1", "v1.1", "v2\n(640, oficial)", "v2 · 1024\n(secundaria)"])
    ax.axvspan(1.5, 3.5, color="#f0efec", zorder=0)
    ax.text(2.5, 39.3, "optimistas (test usado por 3.ª vez)", ha="center", color=TINTA2, fontsize=8.5)
    ax.set_ylabel("HOTA combinado (test, 20 secuencias)")
    ax.set_ylim(39, 49)
    ax.set_xlim(-0.2, 4.1)
    ax.set_title("HOTA por versión del benchmark", loc="left", color=TINTA, fontsize=11)
    guardar(fig, "1_hota_versiones.png")


def fig_deta_assa():
    fig, ax = plt.subplots(figsize=(7, 5))
    d, a = np.meshgrid(np.linspace(30, 42, 100), np.linspace(48, 60, 100))
    cs = ax.contour(d, a, np.sqrt(d * a), levels=[40, 42, 44, 46, 48], colors=REJILLA, linewidths=1)
    ax.clabel(cs, fmt="HOTA %d", fontsize=7.5, colors=TINTA2)
    for t in TRK:
        pts = np.array([[combinado(r).loc[t, "DetA"], combinado(r).loc[t, "AssA"]] for r in RUNS])
        ax.plot(pts[:, 0], pts[:, 1], color=COLOR[t], lw=1.5, alpha=0.8)
        ax.scatter(pts[:-1, 0], pts[:-1, 1], color=COLOR[t], marker=MARCA[t], s=50, edgecolor="#fcfcfb", zorder=3)
        ax.scatter(*pts[-1], color="#fcfcfb", edgecolor=COLOR[t], marker=MARCA[t], s=70, lw=2, zorder=3)
    fin = [combinado("v2 · 1024").loc[t, "AssA"] for t in TRK]
    etiquetas_derecha(ax, 40.3, fin, [NOMBRE[t] for t in TRK], 0.55, 0.3)
    ax.text(33.35, 51.6, "↑ cambio de tracker\n(propio_kf: v1 → v1.1 → v2)\nsube AssA", fontsize=8, color=TINTA2)
    ax.text(35.3, 49.6, "→ cambio de detector (640 → 1024):\nlas líneas diagonales; sube sobre todo DetA",
            fontsize=8, color=TINTA2)
    ax.set_xlabel("DetA: ¿qué tan bien se detecta?")
    ax.set_ylabel("AssA: ¿qué tan bien se mantiene la identidad?")
    ax.set_xlim(30, 43)
    ax.set_ylim(48, 60)
    ax.set_title("HOTA = √(DetA × AssA): de dónde viene cada mejora\n(puntos llenos: v1, v1.1, v2; hueco: v2 · 1024)",
                 loc="left", color=TINTA, fontsize=10.5)
    guardar(fig, "2_deta_assa.png")


def fig_idsw():
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    vers = ["v1", "v1.1", "v2"]
    w = 0.26
    for i, t in enumerate(TRK):
        for j, r in enumerate(vers):
            v = combinado(r).loc[t, "IDSW"]
            ax.barh(i + (j - 1) * w, v, height=w - 0.03, color=COLOR[t], alpha=[0.35, 0.6, 1][j], edgecolor="none")
            ax.text(v + 20, i + (j - 1) * w, f"{r}: {int(v):,}".replace(",", " "), va="center", fontsize=8,
                    color=TINTA2)
    ax.set_yticks(range(len(TRK)), [NOMBRE[t] for t in TRK])
    ax.invert_yaxis()
    ax.set_xlabel("Cambios de identidad (IDSW, test). Menos es mejor")
    ax.grid(axis="y", visible=False)
    ax.set_title("propio_kf: de 1 894 a 506 cambios de identidad", loc="left", color=TINTA, fontsize=11)
    guardar(fig, "3_idsw.png")


def fig_comparaciones():
    f = []
    for r, nombre in (("v1.1", "v1.1"), ("v2", "v2")):
        c = pd.read_csv(RUNS[r] / "eval/comparaciones.csv")
        c = c[c.metrica == "HOTA"]
        for _, x in c.iterrows():
            if "propio_kf" in (x.A, x.B) or {x.A, x.B} == {"bytetrack", "botsort"}:
                a, b, s = (x.A, x.B, 1) if x.A != "bytetrack" or x.B != "botsort" else (x.B, x.A, -1)
                f.append((f"{nombre}: {NOMBRE[a]} − {NOMBRE[b]}", s * x.delta,
                          *sorted((s * x.ic95_bajo, s * x.ic95_alto)), nombre))
    p = pd.read_csv(RUNS["v2"] / "reporte/v2_pareadas.csv")
    for _, x in p[p.metrica == "HOTA"].iterrows():
        t = x.A.split(" (")[0]
        lab = "v2: propio_kf corregido − su versión v1.1" if "D39.5" in x.comparacion else f"1024 − 640: {NOMBRE[t]}"
        f.append((lab, x.delta, x.ic95_bajo, x.ic95_alto, "1024" if "1024" in lab else "v2"))
    f = pd.DataFrame(f, columns=["etiqueta", "d", "lo", "hi", "grupo"])
    fig, ax = plt.subplots(figsize=(8, 0.36 * len(f) + 1))
    y = np.arange(len(f))[::-1]
    for yi, x in zip(y, f.itertuples()):
        sig = x.lo > 0 or x.hi < 0
        ax.plot([x.lo, x.hi], [yi, yi], color=TINTA2, lw=2, solid_capstyle="round")
        ax.scatter(x.d, yi, s=60, zorder=3, color=TINTA if sig else "#fcfcfb", edgecolor=TINTA, lw=1.5)
    ax.axvline(0, color=TINTA2, lw=1)
    ax.set_yticks(y, f.etiqueta, fontsize=8.5)
    ax.set_xlabel("Diferencia de HOTA con IC 95 % (bootstrap pareado por secuencia)")
    ax.grid(axis="y", visible=False)
    ax.set_title("¿Diferencia real o empate? Punto lleno = el IC no toca el 0 (diferencia real)", loc="left",
                 color=TINTA, fontsize=10.5)
    guardar(fig, "4_comparaciones.png")


def fig_grupos():
    man = yaml.safe_load(open(D.parent / "benchmark/secuencias.yaml"))
    grupo = {s["nombre"]: s["grupo"] for s in man["secuencias"] if s["split"] == "test"}
    orden = ["cenital", "oblicua_alta", "oblicua_baja"]
    titulo = {"cenital": "cenital (4)", "oblicua_alta": "oblicua alta (10)\nvehículos chicos",
              "oblicua_baja": "oblicua baja (6)\nvehículos grandes"}
    fig, axs = plt.subplots(1, 3, figsize=(9.5, 3.6), sharey=True)
    for ax, g in zip(axs, orden):
        for i, t in enumerate(TRK):
            v = []
            for r in ("v2", "v2 · 1024"):
                m = pd.read_csv(RUNS[r] / "eval/metricas.csv")
                m = m[(m.protocolo == "todos") & (m.tracker == t) & m.secuencia.map(grupo).eq(g)]
                v.append(m.HOTA.mean())
            ax.plot([i, i], v, color=COLOR[t], lw=2)
            ax.scatter(i, v[0], color=COLOR[t], marker=MARCA[t], s=55, zorder=3, edgecolor="#fcfcfb")
            ax.scatter(i, v[1], color="#fcfcfb", edgecolor=COLOR[t], marker=MARCA[t], s=65, lw=2, zorder=3)
        ax.set_xticks(range(len(TRK)), [NOMBRE[t] for t in TRK], rotation=30, fontsize=8)
        ax.set_title(titulo[g], fontsize=9.5, color=TINTA)
        ax.grid(axis="x", visible=False)
    axs[0].set_ylabel("HOTA (promedio por secuencia)")
    fig.suptitle("Detector a 1024 según la toma: lleno = 640, hueco = 1024", x=0.01, y=1.07, ha="left",
                 color=TINTA, fontsize=11)
    guardar(fig, "5_grupos_1024.png")


def fig_p1():
    t1 = pd.read_csv(RUNS["v2"] / "reporte/p1_tramos.csv")
    t1 = t1[t1.secuencia == "COMBINADO"] if "secuencia" in t1 else t1
    orden = ["bajo", "medio", "alto"]
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for t in TRK:
        y = [t1[(t1.tracker == t) & (t1.bin == b)].AssA.iloc[0] for b in orden]
        ax.plot(range(3), y, color=COLOR[t], lw=2, marker=MARCA[t], ms=8, mec="#fcfcfb", mew=1.5)
    fin = [t1[(t1.tracker == t) & (t1.bin == "alto")].AssA.iloc[0] for t in TRK]
    etiquetas_derecha(ax, 2, fin, [f"{NOMBRE[t]} {v:.1f}" for t, v in zip(TRK, fin)], 0.9, 0.12)
    ax.set_xticks(range(3), ["bajo\n< 0.33 px/frame", "medio", "alto\n≥ 1.24 px/frame"])
    ax.set_xlim(-0.2, 2.9)
    ax.set_ylabel("AssA combinado por tramo (v2, 640)")
    ax.set_xlabel("Movimiento propio del dron (ego)")
    ax.set_title("P1: todos pierden identidad cuando el dron se mueve más", loc="left", color=TINTA, fontsize=11)
    guardar(fig, "6_p1_ego.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_hota_versiones()
    fig_deta_assa()
    fig_idsw()
    fig_comparaciones()
    fig_grupos()
    fig_p1()
