"""
fuga_detector.py — ¿El detector vio frames de VisDrone-MOT al entrenarse? (D44.6)

Hash perceptual de 64 bits (DCT 32×32 → bloque 8×8 de baja frecuencia → bits sobre la mediana) de todas las imágenes
del dataset de entrenamiento del detector (train, val y test de su dataset.yaml) contra cada frame de val y test-dev.
Un frame coincide si su distancia de Hamming a alguna imagen de entrenamiento es ≤ --umbral (6, D44.6).

    python analisis/fuga_detector.py --dataset /ruta/dataset.yaml \
        --val /datos/VisDrone2019-MOT-val/sequences --test /datos/VisDrone2019-MOT-test-dev/sequences \
        --salida fuga_v4.csv
    python analisis/fuga_detector.py --prueba        # auto-comprobación sin datos

Regla D44.6: una secuencia de test-dev con ≥ 1 frame coincidente se excluye; con más de 4 excluidas, la v4 se detiene
(código de salida 1). val se reporta solo como dato.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

EXT = {".jpg", ".jpeg", ".png", ".bmp"}
MAX_EXCLUIDAS = 4


def phash(img_gris):
    """64 bits como uint64. `img_gris` en escala de grises, cualquier tamaño."""
    p = cv2.resize(img_gris, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    d = cv2.dct(p)[:8, :8].flatten()
    bits = d > np.median(d[1:])                     # el término DC no entra en la mediana
    return np.packbits(bits).view(">u8")[0]


def hash_archivo(ruta):
    img = cv2.imread(str(ruta), cv2.IMREAD_REDUCED_GRAYSCALE_4)   # reducir al leer: más rápido y el hash no cambia
    if img is None:
        raise IOError(f"[fuga] no se pudo leer {ruta}")
    return phash(img)


def distancia_minima(h, base):
    """Hamming mínima de un hash contra un arreglo de hashes."""
    x = np.bitwise_xor(base, np.uint64(h)).view(np.uint8)
    return int(np.unpackbits(x).reshape(len(base), 64).sum(1).min())


def imagenes_dataset(yaml_path):
    d = yaml.safe_load(open(yaml_path))
    raiz = Path(d.get("path") or Path(yaml_path).parent)
    if not raiz.is_absolute():
        raiz = Path(yaml_path).parent / raiz
    rutas = []
    for s in ("train", "val", "test"):
        for e in (d.get(s) or []) if isinstance(d.get(s), list) else ([d[s]] if d.get(s) else []):
            p = Path(e) if Path(e).is_absolute() else raiz / e
            if p.is_dir():
                rutas += [f for f in p.rglob("*") if f.suffix.lower() in EXT]
            elif p.suffix == ".txt" and p.exists():
                rutas += [Path(l.strip()) if Path(l.strip()).is_absolute() else raiz / l.strip()
                          for l in p.read_text().splitlines() if l.strip()]
            else:
                sys.exit(f"[fuga] no existe {p}")
    return sorted(set(rutas))


def revisar(carpeta, base, umbral, split):
    filas = []
    for seq in sorted(d for d in Path(carpeta).iterdir() if d.is_dir()):
        frames = sorted(f for f in seq.iterdir() if f.suffix.lower() in EXT)
        dists = [distancia_minima(hash_archivo(f), base) for f in frames]
        n = sum(x <= umbral for x in dists)
        filas.append(dict(split=split, secuencia=seq.name, frames=len(frames), coincidentes=n,
                          dist_min=min(dists) if dists else None))
        print(f"[fuga] {split} {seq.name}: {n}/{len(frames)} frames coinciden (distancia mínima {filas[-1]['dist_min']})")
    return filas


def prueba():
    rng = np.random.default_rng(0)
    a = cv2.GaussianBlur((rng.random((540, 960)) * 255).astype(np.uint8), (0, 0), 6)
    b = cv2.GaussianBlur((rng.random((540, 960)) * 255).astype(np.uint8), (0, 0), 6)
    a_chica = cv2.resize(a, (480, 270))
    _, jpg = cv2.imencode(".jpg", a_chica, [cv2.IMWRITE_JPEG_QUALITY, 60])
    a_copia = cv2.imdecode(jpg, cv2.IMREAD_GRAYSCALE)
    base = np.array([phash(a)], dtype=np.uint64)
    d_copia, d_otra = distancia_minima(phash(a_copia), base), distancia_minima(phash(b), base)
    assert d_copia <= 6, f"una copia reducida y recomprimida debe coincidir (distancia {d_copia})"
    assert d_otra > 6, f"otra imagen no debe coincidir (distancia {d_otra})"
    print(f"[fuga] prueba OK: copia a distancia {d_copia}, otra imagen a {d_otra}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", help="dataset.yaml con el que se entrenó el detector")
    ap.add_argument("--val", help="carpeta con una subcarpeta de frames por secuencia (val)")
    ap.add_argument("--test", help="lo mismo para test-dev")
    ap.add_argument("--umbral", type=int, default=6)
    ap.add_argument("--salida", default="fuga_v4.csv")
    ap.add_argument("--prueba", action="store_true")
    a = ap.parse_args()
    if a.prueba:
        return prueba()
    if not (a.dataset and a.test):
        ap.error("faltan --dataset y --test")
    rutas = imagenes_dataset(a.dataset)
    print(f"[fuga] {len(rutas)} imágenes de entrenamiento en {a.dataset}")
    base = np.array([hash_archivo(r) for r in rutas], dtype=np.uint64)
    filas = (revisar(a.val, base, a.umbral, "val") if a.val else []) + revisar(a.test, base, a.umbral, "test")
    import pandas as pd
    t = pd.DataFrame(filas)
    t.to_csv(a.salida, index=False)
    excl = t[(t.split == "test") & (t.coincidentes > 0)].secuencia.tolist()
    print(f"[fuga] test-dev: {len(excl)} secuencias a excluir {excl}")
    if len(excl) > MAX_EXCLUIDAS:
        print(f"[fuga] MÁS DE {MAX_EXCLUIDAS} EXCLUIDAS: la v4 se detiene y se reabre el detector (D44.6)")
        sys.exit(1)
    print("[fuga] D44.6 OK: se puede detectar")


if __name__ == "__main__":
    main()
