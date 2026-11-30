# Guía del laboratorio · Elección del detector de la v2 (D38)

Solo ajuste; no toca test. Corre 2 modelos (yolo8x y yolo11x) a imgsz 640 y 1024 sobre las 30 secuencias de ajuste, y
aplica la regla de elección fijada en [`DECISIONS.md`, D38](../benchmark/DECISIONS.md). RT-DETR quedó fuera (D38.7).

| Pasos | Qué | Tiempo |
|---|---|---|
| 1–4 | Ambiente, código, pesos y compuerta | ~15 min |
| 5 | Cadena desatendida: 4 detecciones → análisis | 1–3 h de GPU |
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

## 3. Pesos de los 2 modelos

```bash
export PD=/ruta/a/pesos_DETECTOR                     # la carpeta con yolo8x_best.pt y yolo11x_best.pt
export P8=$PD/yolo8x_best.pt
export P11=$PD/yolo11x_best.pt
ls -l $P8 $P11
```

**✔ Esperado:** los 2 existen.

### 3a. ¿Mismos datos y sin UAVDT? (D38.1, D38.6c y D38.6d)

Los dos `dataset.yaml` están en rutas distintas. Hay que confirmar que son el mismo dataset:

```bash
python - <<'EOF'
import os, sys, yaml
sys.path.insert(0, ".")
from detectar_lab import cargar_modelo
for v in ("P8", "P11"):
    m, arq = cargar_modelo(os.environ[v])
    d = m.ckpt["train_args"]["data"]
    print(v, arq, dict(m.names), d)
    print("   ", yaml.safe_load(open(d)) if os.path.exists(d) else "NO EXISTE el dataset.yaml")
EOF
python analisis/comparar_datasets.py \
    --fuente yolo8x=<data de P8> \
    --fuente yolo11x=<data de P11>
# fuga: nombres de imagen con pinta de UAVDT (Mxxxx) en las carpetas de los dos datasets
grep -rlE "M[0-9]{4}" <carpetas de imágenes de los dos datasets> | head
```

**✔ Esperado:**
- Ambos `yolo`, con exactamente las clases `car, truck, van, bus, freight car`.
- `[datasets] TODO OK: mismas imágenes` (train y val iguales).
- `grep` no encuentra nada de UAVDT.

**✘ Si algo no coincide o no se puede confirmar:** detente y muéstrale la salida a la persona. Ella decide (D38.6c).
No sigas por tu cuenta.

## 4. Compuerta

```bash
python -c "import yaml;print(sorted(yaml.safe_load(open('diagnostico_detector.yaml'))['detectores']))"
ls $BENCH_DATOS/detecciones/
nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu --format=csv
```

**✔ Esperado:**
- La lista con `yolo11x_1024`, `yolo11x_640`, `yolo8x_1024`, `yolo8x_640` (y `yolo8n`).
- Si ya existen carpetas `yolo*_640` o `yolo*_1024` de un intento anterior, no las borres: `detectar_lab.py` continúa
  donde se quedó y se detiene solo si la configuración no coincide. Las carpetas `rtdetr_*`, si existen, no se usan.
- La GPU 0 libre: los ms/frame deciden en caso de empate, así que no corras nada más en paralelo.

## 5. Cadena desatendida

Corre las 4 detecciones, solo en las 30 secuencias de ajuste, y al final el análisis:

```bash
AJ="M0101 M0201 M0202 M0204 M0206 M0207 M0210 M0301 M0401 M0402 M0501 M0603 M0604 M0605 M0702 M0703 M0704 M0901 M0902 M1002 M1003 M1005 M1006 M1008 M1102 M1201 M1202 M1304 M1305 M1306"
F=$BENCH_DATOS/UAVDT/UAV-benchmark-M
D=$BENCH_DATOS/detecciones
nohup sh -c "\
python detectar_lab.py --frames $F --pesos $P8  --imgsz 640  --salida $D/yolo8x_640   --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P8  --imgsz 1024 --salida $D/yolo8x_1024  --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P11 --imgsz 640  --salida $D/yolo11x_640  --dispositivo 0 --seq $AJ && \
python detectar_lab.py --frames $F --pesos $P11 --imgsz 1024 --salida $D/yolo11x_1024 --dispositivo 0 --seq $AJ && \
python analisis/detectores.py" > logs/22_detector.log 2>&1 &
```

Para ver el avance (desde otra terminal, con el paso 1 y `cd benchmark`):

```bash
grep -c "ms/frame" logs/22_detector.log        # llega a 120 (4 × 30)
tail -2 logs/22_detector.log
pgrep -af "detectar_lab|detectores.py"         # si no imprime nada, terminó o se detuvo
```

- **✘ Si se corta a la mitad:** vuelve a lanzar el mismo bloque. Las secuencias ya hechas se omiten solas.
- **✘ Si `CUDA out of memory` a 1024:** detente y avísame. No bajes la resolución por tu cuenta.

## 6. Revisar

```bash
grep "^\[D38" logs/22_detector.log
grep -B8 "^Vehículos del GT" logs/22_detector.log
```

**✔ Esperado:**
- `[D38] control yolo8x_640: conf_high 0.2, DetA 54.0 → OK, reproduce D32.1/D32.2` (el DetA puede variar ±0.3).
- Una tabla de 4 filas y la línea `[D38.2] ELEGIDO para la v2: …`.

**✘ Si el control dice `NO reproduce D32`:** no elijas nada. Pásame la salida completa del paso 6.

## 7. Empaquetar y traer a la Mac

```bash
cd $BENCH_DATOS && tar czf ~/detector_v2.tgz detecciones/yolo8x_640 detecciones/yolo8x_1024 \
    detecciones/yolo11x_640 detecciones/yolo11x_1024 && cd -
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
- Paso 2: si la guía no dice "RT-DETR quedó fuera (D38.7)" después del pull, detente y avísame (falta fusionar el PR).
- Paso 3: PD es la carpeta pesos_DETECTOR que ya encontraste. Paso 3a: muéstrame la salida y espera mi OK antes del 4.
- RT-DETR no se usa: no corras detectar_rtdetrv2.py ni toques el ambiente rtdetrv2.
- Sigue la guía al pie de la letra. No cambies código ni manifiestos. No borres ni sobrescribas detecciones/yolo8x ni runs/.
- Git: solo status, fetch, log y pull. Nada de commit, push, reset ni stash pop.
- Nada con --split test ni sobre secuencias de test: solo las 30 de ajuste de la guía.
- Si un paso no da el "✔ Esperado", detente y muéstrame la salida.
- Paso 5: lanza la cadena con nohup tal cual y revisa el avance cada ~15 min hasta que termine.
- Al terminar, muéstrame la tabla final, la línea del control y la línea "[D38.2] ELEGIDO".
```
