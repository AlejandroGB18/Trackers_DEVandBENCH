"""
FUERA DE USO desde D38.7 (RT-DETR quedó fuera de la elección del detector de la v2). Se conserva para trabajo futuro.

detectar_rtdetrv2.py — Detecciones con RT-DETRv2 (repo de lyuwenyu, checkpoints .pth), mismo formato que detectar_lab.py
=========================================================================================================================

Los .pth del laboratorio NO son de Ultralytics: son RT-DETRv2 (github.com/lyuwenyu/RT-DETR, `rtdetrv2_pytorch`) y se
cargan con su código y su .yml. Este script es autónomo (no importa el resto del benchmark) para correr en el ambiente
conda `rtdetrv2`, que tiene torch pero no ultralytics. Escribe exactamente lo mismo que detectar_lab.py
(<seq>.txt, firma.json, tiempos.csv), así que el harness lo importa con `tipo: archivo` sin cambios (D38).

    conda activate rtdetrv2
    python detectar_rtdetrv2.py --repo /ruta/a/rtdetrv2_pytorch --config configs/rtdetrv2/xxx.yml \
        --pesos /ruta/a/rtdetr_large_regular.pth --nombres car truck van bus "freight car" \
        --frames /datos/UAVDT/UAV-benchmark-M --salida /datos/detecciones/rtdetr_640 --imgsz 640 --dispositivo cuda:0
    python detectar_rtdetrv2.py ... --comprobar      # solo carga el modelo y detecta 1 frame; no escribe nada

Preprocesado (el mismo con que se entrena e infiere RT-DETRv2): RGB, Resize a imgsz×imgsz SIN conservar proporción, a
[0, 1]. `--imgsz` cambia `eval_spatial_size` del encoder y del decoder para que las anclas y la codificación posicional
correspondan al tamaño de entrada. Las cajas salen en píxeles del frame original (el postprocesador escala con
orig_target_sizes). Se usan los pesos EMA si existen. Umbral 0.05 (D2), como los YOLO; RT-DETR no usa NMS.
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

EXT = (".jpg", ".jpeg", ".png", ".bmp")


def sha256(p, bloque=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(bloque), b""):
            h.update(b)
    return h.hexdigest()


def cargar(repo, config, pesos, imgsz, dispositivo):
    import torch
    import torch.nn as nn
    sys.path.insert(0, str(Path(repo).resolve()))
    from src.core import YAMLConfig

    cfg = YAMLConfig(str(Path(repo) / config) if not Path(config).is_absolute() else config, resume=pesos)
    cambiados = []
    for k in ("HybridEncoder", "RTDETRTransformerv2", "RTDETRTransformer"):
        if isinstance(cfg.yaml_cfg.get(k), dict) and "eval_spatial_size" in cfg.yaml_cfg[k]:
            cfg.yaml_cfg[k]["eval_spatial_size"] = [imgsz, imgsz]
            cambiados.append(k)
    if not cambiados:
        sys.exit("No encontré eval_spatial_size en HybridEncoder/RTDETRTransformerv2 del .yml: revisar el config.")
    ck = torch.load(pesos, map_location="cpu", weights_only=False)
    usa_ema = "ema" in ck and ck["ema"]
    estado = ck["ema"]["module"] if usa_ema else ck["model"]
    cfg.model.load_state_dict(estado)

    class Modelo(nn.Module):
        def __init__(self):
            super().__init__()
            self.model = cfg.model.deploy()
            self.post = cfg.postprocessor.deploy()

        def forward(self, x, tam):
            return self.post(self.model(x), tam)

    m = Modelo().to(dispositivo).eval()
    info = dict(ema=bool(usa_ema), last_epoch=ck.get("last_epoch"), fecha=str(ck.get("date")),
                eval_spatial_size_en=cambiados, num_classes=cfg.yaml_cfg.get("num_classes"),
                remap_mscoco_category=cfg.yaml_cfg.get("remap_mscoco_category"))
    return m, info


def frames_de(carpeta):
    return sorted(str(p) for p in Path(carpeta).iterdir() if p.suffix.lower() in EXT)


def detectar_seq(m, imgs, imgsz, conf, dispositivo, nombre):
    import torch
    import torchvision.transforms as T
    from PIL import Image
    tr = T.Compose([T.Resize((imgsz, imgsz)), T.ToTensor()])
    filas = []
    with torch.no_grad():
        for k, ruta in enumerate(imgs, start=1):          # frame base 1 = 1.ª imagen en orden alfabético
            im = Image.open(ruta).convert("RGB")
            w, h = im.size
            x = tr(im)[None].to(dispositivo)
            tam = torch.tensor([[w, h]], device=dispositivo)
            labels, boxes, scores = m(x, tam)
            labels, boxes, scores = labels[0].cpu().numpy(), boxes[0].cpu().numpy(), scores[0].cpu().numpy()
            for (x1, y1, x2, y2), c, s in zip(boxes, labels, scores):
                if s >= conf:
                    filas.append((k, x1, y1, x2, y2, float(s), int(c)))
            if k % 200 == 0:
                print(f"[rtdetrv2] {nombre}: frame {k}/{len(imgs)}")
    return filas


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", required=True, help="carpeta rtdetrv2_pytorch (la que contiene src/)")
    p.add_argument("--config", required=True, help=".yml del modelo (relativo al repo o absoluto)")
    p.add_argument("--pesos", required=True)
    p.add_argument("--nombres", nargs="+", required=True, help="nombre de cada clase, en el orden de sus labels")
    p.add_argument("--frames", required=True)
    p.add_argument("--salida", required=True)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--conf", type=float, default=0.05)
    p.add_argument("--dispositivo", default="cuda:0")
    p.add_argument("--seq", nargs="*", default=None)
    p.add_argument("--rehacer", action="store_true")
    p.add_argument("--comprobar", action="store_true", help="carga y detecta 1 frame; no escribe nada")
    a = p.parse_args()

    import torch
    import torchvision
    m, info = cargar(a.repo, a.config, a.pesos, a.imgsz, a.dispositivo)
    seqs = sorted(d for d in Path(a.frames).iterdir() if d.is_dir() and (not a.seq or d.name in a.seq))
    if not seqs:
        sys.exit(f"No hay carpetas de secuencias en {a.frames}")

    if a.comprobar:
        imgs = frames_de(seqs[0])[:1]
        f = detectar_seq(m, imgs, a.imgsz, a.conf, a.dispositivo, seqs[0].name)
        labels = sorted({r[6] for r in f})
        print(f"[rtdetrv2] comprobar: {info}")
        print(f"[rtdetrv2] {seqs[0].name} frame 1: {len(f)} cajas ≥ {a.conf}; labels {labels}; "
              f"conf máx {max((r[5] for r in f), default=0):.3f}")
        for r in sorted(f, key=lambda r: -r[5])[:5]:
            print(f"   label {r[6]} ({a.nombres[r[6]] if r[6] < len(a.nombres) else '¿?'}) conf {r[5]:.3f} "
                  f"caja {[round(v) for v in r[1:5]]}")
        if labels and max(labels) >= len(a.nombres):
            sys.exit(f"Hay labels ≥ {len(a.nombres)}: el orden/índice de --nombres no corresponde (¿categorías 1..5?)")
        return

    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    firma = dict(pesos=Path(a.pesos).name, arquitectura="rtdetrv2", pesos_sha256=sha256(a.pesos), imgsz=a.imgsz,
                 conf=a.conf, iou=None, nombres_clases={i: n for i, n in enumerate(a.nombres)},
                 config=str(a.config), preprocesado="Resize imgsz×imgsz sin conservar proporción, RGB, [0,1]",
                 train_args=info)
    fj = salida / "firma.json"
    if fj.exists():
        previa = json.load(open(fj))
        clave = ("pesos_sha256", "imgsz", "conf")
        if any(previa.get(k) != firma[k] for k in clave):
            sys.exit(f"{fj} es de otra configuración ({ {k: previa.get(k) for k in clave} }). Usa otra --salida.")
    with open(fj, "w") as fh:
        json.dump(dict(firma, dispositivo=a.dispositivo,
                       versiones=dict(python=platform.python_version(), torch=torch.__version__,
                                      torchvision=torchvision.__version__)), fh, indent=2, ensure_ascii=False)

    for d in seqs:
        out = salida / f"{d.name}.txt"
        if out.exists() and not a.rehacer:
            print(f"[rtdetrv2] {d.name}: ya existe, se omite")
            continue
        imgs = frames_de(d)
        t0 = time.time()
        filas = detectar_seq(m, imgs, a.imgsz, a.conf, a.dispositivo, d.name)
        tmp = out.with_suffix(".tmp")
        with open(tmp, "w") as fh:                       # mismo formato que escribir_detecciones_txt
            for f, x1, y1, x2, y2, c, k in filas:
                fh.write(f"{f},-1,{x1:.2f},{y1:.2f},{x2 - x1:.2f},{y2 - y1:.2f},{c:.4f},{k},-1,-1\n")
        tmp.replace(out)
        ms = 1000 * (time.time() - t0) / max(1, len(imgs))
        print(f"[rtdetrv2] {d.name}: {len(imgs)} frames, {len(filas)} cajas, {ms:.0f} ms/frame")
        tp = salida / "tiempos.csv"
        nuevo = not tp.exists()
        with open(tp, "a") as fh:
            if nuevo:
                fh.write("secuencia,frames,cajas,ms_frame,dispositivo\n")
            fh.write(f"{d.name},{len(imgs)},{len(filas)},{ms:.2f},{a.dispositivo}\n")


if __name__ == "__main__":
    main()
