# Guía del laboratorio · Elección del detector de la v2 (D38)

Solo ajuste; no toca test. Corre 3 modelos (yolo8x, yolo11x y RT-DETR) a imgsz 640 y 1024 sobre las 30 secuencias de
ajuste, y aplica la regla de elección fijada en [`DECISIONS.md`, D38](../benchmark/DECISIONS.md).

| Pasos | Qué | Tiempo |
|---|---|---|
| 1–4 | Ambiente, código, pesos y compuerta | ~15 min |
| 5 | Cadena desatendida: 6 detecciones → análisis | 1.5–4 h de GPU |
| 6–7 | Revisar y empaquetar | 10 min |

Si un paso no da el **✔ Esperado**, detente y pásame la salida.

## 1. Terminal y ambiente

```bash
conda activate bench-trackers
export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark
cd /home/udlap/Documents/Alex_y_sus_cosas/Trackers_DEVandBENCH
```

## 2. Código actualizado

```bash
git status --short
git pull origin main
cd benchmark
python pruebas_benchmark.py 2>&1 | tail -1
```

**✔ Esperado:** `git status` sin archivos con `M`, `pull` sin conflictos y `TODO OK`.
**Reglas de git:** no hagas `commit`, `push`, `reset` ni `stash pop`.

## 3. Pesos de los 3 modelos

Busca los tres archivos `.pt`: el yolo8x de la v1 (`yolo8x_best.pt`), el yolo11x y el RT-DETR.

```bash
find /home/udlap -name "*.pt" -size +20M 2>/dev/null | grep -iv "site-packages\|/\.cache/"
```

Pon sus rutas en tres variables. **Tú decides cuál es cuál; si hay dudas, pregunta a la persona.**

```bash
export P8=/ruta/a/yolo8x_best.pt
export P11=/ruta/a/yolo11x_best.pt
export PRT=/ruta/a/rtdetr_best.pt
python - <<'EOF'
import os, sys
sys.path.insert(0, ".")
from detectar_lab import cargar_modelo
for v in ("P8", "P11", "PRT"):
    m, arq = cargar_modelo(os.environ[v])
    ta = {k: v2 for k, v2 in ((getattr(m, "ckpt", None) or {}).get("train_args") or {}).items() if k in ("model", "data", "imgsz", "epochs")}
    print(v, arq, dict(m.names), ta)
EOF
```

**✔ Esperado:**
- P8 y P11 dicen `yolo`; PRT dice `rtdetr`.
- Los tres tienen exactamente las clases `car, truck, van, bus, freight car`.
- En `train_args`, `data` apunta al mismo dataset de VisDrone curado en los tres.

**✘ Si a algún modelo le faltan o le sobran clases, o si usa otro `data`:** detente y pásame la salida (D38.1).

## 4. Compuerta

```bash
python -c "import yaml;print(sorted(yaml.safe_load(open('diagnostico_detector.yaml'))['detectores']))"
ls $BENCH_DATOS/detecciones/
nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu --format=csv
```

**✔ Esperado:**
- La lista con `rtdetr_640`, `rtdetr_1024`, `yolo11x_640`, `yolo11x_1024`, `yolo8x_640`, `yolo8x_1024` (y `yolo8n`).
- En `detecciones/` **no** existen todavía las carpetas `*_640` ni `*_1024`. Si existen, detente y avísame.
- La GPU 0 libre: los ms/frame deciden en caso de empate, así que no corras nada más en paralelo.

## 5. Cadena desatendida

Corre las 6 detecciones, solo en las 30 secuencias de ajuste, y al final el análisis:

```bash
AJ="M0101 M0201 M0202 M0204 M0206 M0207 M0210 M0301 M0401 M0402 M0501 M0603 M0604 M0605 M0702 M0703 M0704 M0901 M0902 M1002 M1003 M1005 M1006 M1008 M1102 M1201 M1202 M1304 M1305 M1306"
F=$BENCH_DATOS/UAVDT/UAV-benchmark-M
D=$BENCH_DATOS/detecciones
nohup sh -c "\
python detectar_lab.py --frames $F --pesos $P8  --imgsz 640  --salida $D/yolo8x_640   --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P8  --imgsz 1024 --salida $D/yolo8x_1024  --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P11 --imgsz 640  --salida $D/yolo11x_640  --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P11 --imgsz 1024 --salida $D/yolo11x_1024 --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $PRT --imgsz 640  --salida $D/rtdetr_640   --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $PRT --imgsz 1024 --salida $D/rtdetr_1024  --dispositivo 0 --seq $AJ && \
python analisis/detectores.py" > logs/22_detector.log 2>&1 &
```

Para ver el avance (desde otra terminal, con el paso 1 y `cd benchmark`):

```bash
grep -c "ms/frame" logs/22_detector.log        # llega a 180 (6 × 30)
tail -2 logs/22_detector.log
pgrep -af "detectar_lab|detectores.py"         # si no imprime nada, terminó o se detuvo
```

- **✘ Si se corta a la mitad:** vuelve a lanzar el mismo bloque. Las secuencias ya hechas se omiten solas.
- **✘ Si `CUDA out of memory` a 1024:** detente y avísame. No bajes la resolución por tu cuenta.

## 6. Revisar

```bash
grep "^\[D38" logs/22_detector.log
grep -B12 "^Vehículos del GT" logs/22_detector.log
```

**✔ Esperado:**
- `[D38] control yolo8x_640: conf_high 0.2, DetA 54.0 → OK, reproduce D32.1/D32.2` (el DetA puede variar ±0.3).
- Una tabla de 6 filas y la línea `[D38.2] ELEGIDO para la v2: …`.

**✘ Si el control dice `NO reproduce D32`:** no elijas nada. Pásame la salida completa del paso 6.

## 7. Empaquetar y traer a la Mac

```bash
cd $BENCH_DATOS && tar czf ~/detector_v2.tgz detecciones/yolo8x_640 detecciones/yolo8x_1024 \
    detecciones/yolo11x_640 detecciones/yolo11x_1024 detecciones/rtdetr_640 detecciones/rtdetr_1024 && cd -
tar czf ~/detector_v2_runs.tgz runs/diag_detector logs/22_detector.log
ls -lh ~/detector_v2*.tgz
```

Deja los dos archivos en Descargas de la Mac.

## Si lo corre Claude Code en el laboratorio

```text
Ejecuta docs/guia-laboratorio-detector.md paso a paso, del 1 al 7, en esta máquina Linux.
Repo: /home/udlap/Documents/Alex_y_sus_cosas/Trackers_DEVandBENCH (los comandos van en benchmark/).
Reglas:
- Antes de cada comando: conda activate bench-trackers && export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark
- Paso 2: si docs/guia-laboratorio-detector.md no existe después del pull, detente y avísame (falta fusionar el PR).
- Paso 3: muéstrame los .pt que encuentres y pregúntame cuál es yolo8x, cuál yolo11x y cuál RT-DETR antes de seguir.
- Sigue la guía al pie de la letra. No cambies código ni manifiestos. No borres ni sobrescribas detecciones/yolo8x ni runs/.
- Git: solo status, fetch, log y pull. Nada de commit, push, reset ni stash pop.
- Nada con --split test ni sobre secuencias de test: solo las 30 de ajuste de la guía.
- Si un paso no da el "✔ Esperado", detente y muéstrame la salida.
- Paso 5: lanza la cadena con nohup tal cual y revisa el avance cada ~15 min hasta que termine.
- Al terminar, muéstrame la tabla final, la línea del control y la línea "[D38.2] ELEGIDO".
```
