"""
nms_agnostico.py — NMS sin clase sobre detecciones ya guardadas (D45)

El detector aplica NMS por clase: un mismo auto puede salir como `car` y como `truck`. Este script aplica, encima,
un NMS greedy sin clase (por confianza, IoU > --iou se suprime) y escribe otra carpeta de detecciones con el mismo
formato y la firma original más el campo `nms_agnostico`.

    python analisis/nms_agnostico.py --entrada ../datos/detecciones_visdrone/yolo8x \
        --salida ../datos/detecciones_visdrone/yolo8x_agn --seq uav0000117_02622_v ...
    python analisis/nms_agnostico.py --prueba
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from detecciones import escribir_detecciones_txt, leer_detecciones_txt   # noqa: E402


def nms(dets, iou_umbral):
    """dets: float[N,6] x1,y1,x2,y2,conf,clase (como leer_detecciones_txt) → índices que sobreviven, por confianza."""
    orden = np.argsort(-dets[:, 4], kind="stable")
    x1, y1, x2, y2 = dets[:, 0], dets[:, 1], dets[:, 2], dets[:, 3]
    area = (x2 - x1) * (y2 - y1)
    quedan = []
    while len(orden):
        i, orden = orden[0], orden[1:]
        quedan.append(i)
        w = np.clip(np.minimum(x2[i], x2[orden]) - np.maximum(x1[i], x1[orden]), 0, None)
        h = np.clip(np.minimum(y2[i], y2[orden]) - np.maximum(y1[i], y1[orden]), 0, None)
        inter = w * h
        orden = orden[inter / (area[i] + area[orden] - inter) <= iou_umbral]
    return np.array(quedan, dtype=int)


def procesar(entrada, salida, seqs, iou):
    entrada, salida = Path(entrada), Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    firma = json.load(open(entrada / "firma.json"))
    json.dump(dict(firma, nms_agnostico=dict(iou=iou, origen=str(entrada.name))), open(salida / "firma.json", "w"), indent=1)
    for s in seqs:
        frame, dets = leer_detecciones_txt(entrada / f"{s}.txt")
        keep = np.concatenate([np.flatnonzero(frame == f)[nms(dets[frame == f], iou)] for f in np.unique(frame)])
        keep.sort()
        escribir_detecciones_txt(salida / f"{s}.txt", frame[keep], dets[keep])
        print(f"[nms_agnostico] {s}: {len(dets)} → {len(keep)} cajas ({100 * (1 - len(keep) / len(dets)):.1f} % quitadas)")


def prueba():
    d = np.array([[0, 0, 10, 10, .9, 0],          # car (x1, y1, x2, y2)
                  [0, 0, 10, 10.5, .8, 1],        # el mismo auto como truck → se quita
                  [50, 50, 60, 60, .7, 0],        # otro auto
                  [.5, .5, 10.5, 10.5, .3, 2],    # gemela de baja confianza (IoU 0.82) → se quita
                  [1, 1, 11, 11, .2, 0]],         # IoU 0.68 con el primero → se queda
                 dtype=np.float32)
    k = nms(d, 0.7)
    assert list(k) == [0, 2, 4], k
    print("[nms_agnostico] prueba OK: quedan 3 de 5")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--entrada"); p.add_argument("--salida"); p.add_argument("--seq", nargs="*", default=[])
    p.add_argument("--iou", type=float, default=0.7); p.add_argument("--prueba", action="store_true")
    a = p.parse_args()
    prueba() if a.prueba else procesar(a.entrada, a.salida, a.seq, a.iou)
