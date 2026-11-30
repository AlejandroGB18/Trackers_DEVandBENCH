"""
comparar_datasets.py — ¿Los detectores candidatos se entrenaron con las mismas imágenes? (D38.1)

Compara los conjuntos de nombres de imagen (sin carpeta) por split. Acepta datasets YOLO (dataset.yaml de Ultralytics)
y anotaciones COCO (.json, como las del RT-DETRv2).

    python analisis/comparar_datasets.py \
        --fuente yolo8x=/ruta/dataset.yaml --fuente yolo11x=/otra/dataset.yaml \
        --fuente rtdetr=train:/repo/Dataset/annotations/train.json,val:/repo/Dataset/annotations/val.json

Termina con código 0 solo si todas las fuentes tienen los mismos nombres de imagen en train y en val.
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def _imagenes_yolo(raiz, entrada):
    entradas = entrada if isinstance(entrada, list) else [entrada]
    nombres = set()
    for e in entradas:
        p = Path(e) if Path(e).is_absolute() else raiz / e
        if p.is_dir():
            nombres |= {f.name for f in p.rglob("*") if f.suffix.lower() in EXT}
        elif p.suffix == ".txt" and p.exists():
            nombres |= {Path(l.strip()).name for l in p.read_text().splitlines() if l.strip()}
        else:
            sys.exit(f"[datasets] no existe {p}")
    return nombres


def cargar_fuente(txt):
    nombre, valor = txt.split("=", 1)
    if valor.endswith((".yaml", ".yml")):
        d = yaml.safe_load(open(valor))
        raiz = Path(d.get("path") or Path(valor).parent)
        if not raiz.is_absolute():
            raiz = Path(valor).parent / raiz
        return nombre, {s: _imagenes_yolo(raiz, d[s]) for s in ("train", "val") if d.get(s)}, d.get("names")
    splits = {}
    for parte in valor.split(","):
        s, ruta = parte.split(":", 1)
        j = json.load(open(ruta))
        splits[s] = {Path(i["file_name"]).name for i in j["images"]}
        cats = [c["name"] for c in sorted(j.get("categories", []), key=lambda c: c["id"])]
    return nombre, splits, cats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuente", action="append", required=True, help="nombre=dataset.yaml o nombre=train:a.json,val:b.json")
    a = ap.parse_args()
    fuentes = [cargar_fuente(f) for f in a.fuente]
    for n, sp, cl in fuentes:
        print(f"[datasets] {n}: " + ", ".join(f"{s} {len(v)} imágenes" for s, v in sp.items()) + f"; clases {cl}")
    ref_n, ref, _ = fuentes[0]
    ok = True
    for n, sp, _ in fuentes[1:]:
        for s in ("train", "val"):
            a_, b_ = ref.get(s, set()), sp.get(s, set())
            igual = a_ == b_
            ok &= igual
            print(f"[datasets] {ref_n} vs {n} · {s}: {'IGUALES' if igual else 'DISTINTOS'} "
                  f"(comunes {len(a_ & b_)}, solo {ref_n} {len(a_ - b_)}, solo {n} {len(b_ - a_)})")
    print("[datasets] TODO OK: mismas imágenes" if ok else "[datasets] DIFERENCIAS: revisar antes de comparar (D38.1)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
