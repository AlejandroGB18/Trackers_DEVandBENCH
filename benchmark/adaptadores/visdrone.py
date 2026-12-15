"""
adaptadores/visdrone.py — VisDrone2019-MOT → formato del benchmark (D44.3, D44.4)
==================================================================================

Entrada (tal como se descomprime, bajo `<datos_raiz>/VisDrone/`):
    VisDrone2019-MOT-val/sequences/<seq>/0000001.jpg …
    VisDrone2019-MOT-val/annotations/<seq>.txt       frame,id,x,y,w,h,score,categoría,truncamiento,oclusión
    VisDrone2019-MOT-test-dev/…                      igual
    tomas_visdrone.yaml (junto a este archivo)       toma por secuencia, etiquetada a mano con el primer frame (D44.4)

Categorías del toolkit oficial (eval/getClassID.m): 0 ignored, 1 pedestrian, 2 people, 3 bicycle, 4 car, 5 van,
6 truck, 7 tricycle, 8 awning-tricycle, 9 bus, 10 motor, 11 others.

Salida:
    <datos_raiz>/VisDrone/gt_benchmark/<seq>/gt.txt  frame,id,x,y,w,h,considerar,clase,visibilidad (como UAVDT)
        car, van, truck, bus con score 1  → clase 1 `vehicle` (D7)
        región ignorada (0), others (11) y toda caja con score 0 → clase 0, id negativo (D8: ≥ 50 % del área)
        tricycle, awning-tricycle           → clase 2, distractor (`clases_distractoras: [2]`)
        pedestrian, people, bicycle, motor  → fuera del GT
    secuencias del manifiesto v4.yaml (val → split `ajuste`, test-dev → split `test`)

Decisiones:
- El toolkit evalúa cada categoría por separado y parte un track que cambia de categoría (eval/breakGts.m). Aquí car,
  van, truck y bus se fusionan (D7), así que un vehículo que pasa de car a van conserva su id. Es una diferencia de
  protocolo documentada.
- fps: VisDrone no lo publica por secuencia; se declara 30 (D44.3).
- Frames evaluados: 1 … número de imágenes de la secuencia.
- D44.12: las secuencias con menos de MIN_TRACKS tracks de vehículo no entran al manifiesto.
- D44.13: correcciones_visdrone.yaml (partir, aislar, unir, a_ignorada) se aplican a gt.txt y, con el mismo mapa,
  a moving.csv. Orden: primero `bench.py aplicar-revision`, después este conversor (es idempotente).

Uso:
    python -m adaptadores.visdrone                      # usa BENCH_DATOS o ../datos
    python -m adaptadores.visdrone --yaml v4.yaml       # además escribe las secuencias del manifiesto
    python -m adaptadores.visdrone --prueba             # auto-comprobación sin datos
"""
import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from adaptadores.uavdt import GRUPOS, HFOV, escribir_secuencias

SPLITS = {"VisDrone2019-MOT-val": "ajuste", "VisDrone2019-MOT-test-dev": "test"}
DIR_SALIDA = "gt_benchmark"
FPS = 30.0
VEHICULO = {4, 5, 6, 9}
IGNORADA = {0, 11}
DISTRACTOR = {7, 8}
TOMAS = Path(__file__).with_name("tomas_visdrone.yaml")
MIN_TRACKS = 5          # D44.12: menos tracks de vehículo en el GT → la secuencia se excluye


def convertir(anot):
    """DataFrame del GT de VisDrone (10 columnas) → DataFrame en el formato del benchmark."""
    a = anot.copy()
    a.columns = ["frame", "id", "x", "y", "w", "h", "score", "cat", "trunc", "ocl"]
    veh = a[a.cat.isin(VEHICULO) & (a.score == 1)]
    ign = a[a.cat.isin(IGNORADA) | (a.cat.isin(VEHICULO | DISTRACTOR) & (a.score == 0))]
    dis = a[a.cat.isin(DISTRACTOR) & (a.score == 1)]
    base = lambda d, clase, ids: pd.DataFrame(dict(frame=d.frame.astype(int), id=ids, x=d.x, y=d.y, w=d.w, h=d.h,
                                                   considerar=1, clase=clase, visibilidad=-1))
    out = pd.concat([base(veh, 1, veh.id.astype(int)),
                     base(ign, 0, -(np.arange(len(ign)) + 1)),          # cada región, su propio id negativo
                     base(dis, 2, dis.id.astype(int))])
    return out.sort_values(["frame", "clase", "id"], ascending=[True, False, True])


CORRECCIONES = Path(__file__).with_name("correcciones_visdrone.yaml")
OFFSET_NUEVO = 100000           # ids nuevos de partir/aislar; los de VisDrone son < 1000


def corregir(out, c):
    """D44.13: aplica una entrada de correcciones_visdrone.yaml al GT convertido.
    Devuelve (GT corregido, mapa frame/id_viejo/id_nuevo de las filas de vehículo que cambiaron; id_nuevo NaN = ignorada)."""
    out = out.copy()
    veh = out.clase == 1
    cambios, nuevo = [], OFFSET_NUEVO

    def filas(track, sel, que):
        m = veh & (out.id == track) & sel
        if not m.any():
            raise ValueError(f"D44.13 {que}: el track {track} no tiene filas que cumplan la condición")
        return m

    for p in c.get("partir", []):
        nuevo += 1
        m = filas(p["track"], out.frame >= p["desde"], f"partir desde {p['desde']}")
        if m.sum() == (veh & (out.id == p["track"])).sum():
            raise ValueError(f"D44.13 partir: el track {p['track']} empieza en {p['desde']} o después; no hay qué partir")
        cambios.append(out[m].assign(id_nuevo=nuevo)); out.loc[m, "id"] = nuevo
    for p in c.get("aislar", []):
        nuevo += 1
        m = filas(p["track"], out.frame == p["frame"], f"aislar frame {p['frame']}")
        cambios.append(out[m].assign(id_nuevo=nuevo)); out.loc[m, "id"] = nuevo
    for p in c.get("unir", []):
        m = filas(p["track"], out.frame > 0, f"unir en {p['en']}")
        dest = veh & (out.id == p["en"])
        if not dest.any() or set(out.frame[m]) & set(out.frame[dest]):
            raise ValueError(f"D44.13 unir: el track {p['en']} no existe o comparte frames con {p['track']}")
        cambios.append(out[m].assign(id_nuevo=p["en"])); out.loc[m, "id"] = p["en"]
    for t in c.get("a_ignorada", []):
        m = filas(t, out.frame > 0, "a_ignorada")
        cambios.append(out[m].assign(id_nuevo=np.nan))
        out.loc[m, "clase"] = 0
        out.loc[m, "id"] = min(out.id.min(), 0) - np.arange(1, m.sum() + 1)      # cada caja, su propio id negativo
    mapa = pd.concat(cambios)[["frame", "id", "id_nuevo"]] if cambios else pd.DataFrame(columns=["frame", "id", "id_nuevo"])
    return out.sort_values(["frame", "clase", "id"], ascending=[True, False, True]), mapa


def remapear_moving(ruta, mapa):
    """Lleva moving.csv (ids originales) a los ids corregidos. Idempotente: solo toca filas con un id viejo del mapa."""
    m = pd.read_csv(ruta)
    k = m.merge(mapa.rename(columns={"id": "id_v"}), left_on=["frame", "id"], right_on=["frame", "id_v"], how="left")
    quitar = k.id_v.notna() & k.id_nuevo.isna()
    k.loc[k.id_nuevo.notna(), "id"] = k.id_nuevo[k.id_nuevo.notna()].astype(int)
    k[~quitar][m.columns].to_csv(ruta, index=False)
    return int((k.id_nuevo.notna()).sum()), int(quitar.sum())


def secuencias(raiz):
    """[(carpeta_split, split, secuencia)] de lo que haya descomprimido."""
    out = []
    for carpeta, split in SPLITS.items():
        d = Path(raiz) / carpeta / "annotations"
        out += [(carpeta, split, f.stem) for f in sorted(d.glob("*.txt"))] if d.exists() else []
    if not out:
        raise FileNotFoundError(f"No hay anotaciones de VisDrone-MOT en {raiz}")
    return out


def convertir_secuencia(raiz, carpeta, seq, correccion=None):
    raiz = Path(raiz)
    anot = pd.read_csv(raiz / carpeta / "annotations" / f"{seq}.txt", header=None).iloc[:, :10]
    out = convertir(anot)
    destino = raiz / DIR_SALIDA / seq / "gt.txt"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if correccion:
        out, mapa = corregir(out, correccion)
        mov = destino.with_name("moving.csv")
        if mov.exists():
            n_r, n_q = remapear_moving(mov, mapa)
            print(f"[visdrone] {seq}: corrección D44.13 → moving.csv, {n_r} filas con id nuevo, {n_q} quitadas")
    out.to_csv(destino, header=False, index=False, float_format="%.2f")
    n_img = len([f for f in (raiz / carpeta / "sequences" / seq).iterdir() if f.suffix == ".jpg"])
    cat = anot.iloc[:, 7].value_counts().sort_index().to_dict()
    return dict(secuencia=seq, imagenes=n_img, ultimo_frame_gt=int(anot.iloc[:, 0].max()),
                cajas=int((out.clase == 1).sum()), tracks=int(out[out.clase == 1].id.nunique()),
                regiones=int((out.clase == 0).sum()), distractores=int((out.clase == 2).sum()),
                score0=int((anot.iloc[:, 6] == 0).sum()), **{f"cat{k}": v for k, v in cat.items()})


def entradas_manifiesto(resumen, tomas, detector, prefijo="VisDrone"):
    out = []
    for r in resumen:
        if r["tracks"] < MIN_TRACKS:
            print(f"[visdrone] {r['secuencia']}: {r['tracks']} tracks de vehículo < {MIN_TRACKS}, excluida (D44.12)")
            continue
        g = tomas.get(r["secuencia"])
        if g not in GRUPOS:
            raise ValueError(f"{r['secuencia']}: falta su toma en {TOMAS.name} (D44.4) o no es {sorted(GRUPOS)}")
        out.append(dict(
            nombre=r["secuencia"], video=f"{prefijo}/{r['carpeta']}/sequences/{r['secuencia']}", detector=detector,
            rango=[1, r["imagenes"]], fps=FPS, split=r["split"],
            toma="cenital" if g == "cenital" else "oblicua", grupo=g,
            ucmc=dict(hfov_deg=HFOV, pitch_respaldo_deg=0 if g == "cenital" else 45),
            camara_fuente="ficha", gt=f"{prefijo}/{DIR_SALIDA}/{r['secuencia']}/gt.txt",
            gt_frames=dict(inicio=1, fin=r["imagenes"], paso=1)))
    return out


SEL_UAVDT, MAN_UAVDT = "runs/v1_ajuste/barrido/seleccion.csv", "v3.yaml"
SEL_V4 = "runs/v4_seleccion/seleccion.csv"


def seleccion_por_grupo(entradas, sel_uavdt=SEL_UAVDT, man_uavdt=MAN_UAVDT, destino=SEL_V4):
    """D44.2/D44.4: cada secuencia de VisDrone toma la cámara `grupo_train` que UAVDT eligió para su grupo de vuelo."""
    s = pd.read_csv(sel_uavdt)
    s = s[s.version == "grupo_train"]
    grupo = {x["nombre"]: x["grupo"] for x in yaml.safe_load(open(man_uavdt))["secuencias"]}
    s = s.assign(grupo=s.secuencia.map(grupo))
    cols = ["pitch", "altura", "hfov", "punto", "aspecto"]
    if (s.groupby("grupo")[cols].nunique() > 1).any().any():
        raise ValueError(f"{sel_uavdt}: grupo_train no es una sola cámara por grupo")
    cam = s.drop_duplicates("grupo").set_index("grupo")
    filas = [dict(secuencia=e["nombre"], version="grupo_train", uso_gt="train", valido=True,
                  **{c: cam.loc[e["grupo"], c] for c in cols}, HOTA_barrido=np.nan) for e in entradas]
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas).to_csv(destino, index=False)
    return len(filas)


def preparar(raiz, verbose=True, correcciones=CORRECCIONES):
    corr = yaml.safe_load(Path(correcciones).read_text(encoding="utf-8")) if correcciones and Path(correcciones).exists() else {}
    seqs = secuencias(raiz)
    if set(corr) - {s for _, _, s in seqs}:
        raise ValueError(f"correcciones para secuencias que no existen: {sorted(set(corr) - {s for _, _, s in seqs})}")
    resumen = []
    for carpeta, split, seq in seqs:
        resumen.append(dict(convertir_secuencia(raiz, carpeta, seq, corr.get(seq)), carpeta=carpeta, split=split))
    r = pd.DataFrame(resumen).fillna(0)
    if verbose:
        cols = ["split", "secuencia", "imagenes", "ultimo_frame_gt", "cajas", "tracks", "regiones", "distractores",
                "score0"] + sorted((c for c in r if c.startswith("cat")), key=lambda c: int(c[3:]))
        print(r[cols].to_string(index=False))
        print(f"[visdrone] GT convertido → {Path(raiz) / DIR_SALIDA}")
    return resumen


def prueba():
    #           frame id  x  y  w  h score cat trunc ocl
    filas = [[1, 1, 0, 0, 10, 10, 1, 4, 0, 0],      # car        → vehículo
             [1, 2, 0, 0, 10, 10, 1, 9, 0, 0],      # bus        → vehículo
             [1, 3, 0, 0, 10, 10, 0, 5, 0, 0],      # van con score 0 → ignorada
             [1, 0, 0, 0, 50, 50, 0, 0, 0, 0],      # región ignorada
             [1, 4, 0, 0, 10, 10, 1, 11, 0, 0],     # others     → ignorada
             [1, 5, 0, 0, 10, 10, 1, 7, 0, 0],      # tricycle   → distractor
             [1, 6, 0, 0, 10, 10, 1, 1, 0, 0],      # pedestrian → fuera
             [1, 7, 0, 0, 10, 10, 1, 10, 0, 0]]     # motor      → fuera
    o = convertir(pd.DataFrame(filas))
    assert sorted(o[o.clase == 1].id) == [1, 2], o
    assert len(o[o.clase == 0]) == 3 and (o[o.clase == 0].id < 0).all() and o[o.clase == 0].id.is_unique, o
    assert list(o[o.clase == 2].id) == [5], o
    assert len(o) == 6, o
    print("[visdrone] prueba OK: 2 vehículos, 3 ignoradas, 1 distractor, 2 fuera")
    # D44.13: track 1 en frames 1-6, track 2 en 1-3, track 3 en 5-6, track 4 en 1-2
    g = pd.DataFrame([[f, t, 0, 0, 10, 10, 1, 1, -1] for t, fs in ((1, range(1, 7)), (2, range(1, 4)), (3, (5, 6)),
                                                                   (4, (1, 2))) for f in fs])
    g.columns = ["frame", "id", "x", "y", "w", "h", "considerar", "clase", "visibilidad"]
    c, mapa = corregir(g, dict(partir=[dict(track=1, desde=4)], aislar=[dict(track=2, frame=1)],
                               unir=[dict(track=3, en=2)], a_ignorada=[4]))
    v = c[c.clase == 1]
    assert sorted(v[v.id == 1].frame) == [1, 2, 3] and sorted(v[v.id == OFFSET_NUEVO + 1].frame) == [4, 5, 6], c
    assert sorted(v[v.id == OFFSET_NUEVO + 2].frame) == [1] and sorted(v[v.id == 2].frame) == [2, 3, 5, 6], c
    assert (c[c.clase == 0].id < 0).all() and len(c[c.clase == 0]) == 2 and 4 not in set(v.id), c
    assert len(mapa) == 3 + 1 + 2 + 2, mapa
    for malo in (dict(partir=[dict(track=1, desde=1)]), dict(unir=[dict(track=3, en=1)]), dict(aislar=[dict(track=9, frame=1)])):
        try:
            corregir(g, malo)
            raise AssertionError(f"debió fallar: {malo}")
        except ValueError:
            pass
    print("[visdrone] prueba OK: partir, aislar, unir y a_ignorada; los casos inválidos se rechazan")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    base = Path(__file__).resolve().parents[1]
    p.add_argument("--raiz", default=None, help="carpeta VisDrone (por defecto $BENCH_DATOS/VisDrone o ../datos/VisDrone)")
    p.add_argument("--yaml", default=None, help="si se da, escribe ahí las secuencias (necesita tomas_visdrone.yaml)")
    p.add_argument("--detector", default="yolo8x")
    p.add_argument("--prueba", action="store_true")
    a = p.parse_args()
    if a.prueba:
        return prueba()
    raiz = Path(a.raiz) if a.raiz else Path(os.environ.get("BENCH_DATOS", base.parent / "datos")) / "VisDrone"
    resumen = preparar(raiz)
    if a.yaml:
        tomas = yaml.safe_load(TOMAS.read_text(encoding="utf-8")) if TOMAS.exists() else {}
        entradas = entradas_manifiesto(resumen, tomas, a.detector)
        n = escribir_secuencias(a.yaml, entradas)
        print(f"[visdrone] {n} secuencias → {a.yaml}")
        print(f"[visdrone] cámara de UCMC por grupo para {seleccion_por_grupo(entradas)} secuencias → {SEL_V4}")


if __name__ == "__main__":
    main()
