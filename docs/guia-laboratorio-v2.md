# Guía del laboratorio · v2 en test (D39)

Tercera y última corrida sobre el test de UAVDT. Cambios respecto a la v1.1, y solo estos ([`DECISIONS.md`,
D39](../benchmark/DECISIONS.md)):

1. `propio_kf` con la configuración elegida en ajuste (D37).
2. Filtro de paralaje apagado para los 4 trackers (D35.7).

Además se corre la configuración secundaria con yolo8x a 1024 (D38.8).

| Pasos | Qué | Tiempo |
|---|---|---|
| 1–3 | Ambiente, código y compuerta | ~15 min |
| 4 | Detecciones de test a 1024 (GPU) | 20–40 min |
| 5 | Cadena desatendida: v2 → comprobación → evaluación → reporte → secundaria | 3–6 h |
| 6–7 | Revisar y empaquetar | 10 min |

Si un paso no da el **✔ Esperado**, detente y pásame la salida.

## 0. Antes de empezar

- [ ] La máquina **no se suspende** (Configuración → Energía → suspensión automática: Nunca).
- [ ] La máquina está libre unas 6 h: los ms/frame se miden.
- [ ] Hay al menos 5 GB libres: `df -h ~`.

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

## 3. Compuerta

```bash
grep -n "parallax_filter\|confirmar_aparte\|propio_kf_v1_1\|yolo8x_1024:" v2.yaml
for t in bytetrack botsort ucmc_grupo_train ucmc ucmc_oraculo_seq propio_kf; do echo "$t $(ls runs/v1_1/$t/*.txt | wc -l)"; done
ls $BENCH_DATOS/detecciones/yolo8x/*.txt | wc -l
ls $BENCH_DATOS/detecciones/yolo8x_1024/*.txt | wc -l
ls runs/v2 runs/v2_det1024 2>&1 | head -2
nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu --format=csv
```

**✔ Esperado:**
- 4 líneas de `v2.yaml`: `parallax_filter: false`, la de `propio_kf` con `confirmar_aparte: true`, la de
  `propio_kf_v1_1` y el perfil `yolo8x_1024:`.
- `20` para cada uno de los 6 trackers de `runs/v1_1`. Es la referencia de la comprobación D39.3.
- `50` detecciones de `yolo8x` (las de la v1).
- `30` de `yolo8x_1024` (las de ajuste de la visita anterior).
- `runs/v2` y `runs/v2_det1024` **no existen** (`No such file or directory`).
- La GPU 0 libre.

**✘ Si `runs/v1_1` no tiene 20 por tracker, o si `runs/v2` ya existe:** detente y avísame.

## 4. Detecciones de test a 1024 (configuración secundaria)

Mismo modelo y la misma carpeta que en ajuste; `detectar_lab.py` agrega las 20 secuencias de test:

```bash
export P8=/ruta/a/pesos_DETECTOR/yolo8x_best.pt
TE="M0203 M0205 M0208 M0209 M0403 M0601 M0602 M0606 M0701 M0801 M0802 M1001 M1004 M1007 M1009 M1101 M1301 M1302 M1303 M1401"
python detectar_lab.py --frames $BENCH_DATOS/UAVDT/UAV-benchmark-M --pesos $P8 --imgsz 1024 \
    --salida $BENCH_DATOS/detecciones/yolo8x_1024 --dispositivo 0 --seq $TE 2>&1 | tee logs/23_detectar_1024_test.log
ls $BENCH_DATOS/detecciones/yolo8x_1024/*.txt | wc -l
python bench.py detectar --split test --manifiesto v2.yaml --detector yolo8x_1024 2>&1 | tail -2
```

**✔ Esperado:** 20 líneas `ms/frame`, luego `50` y la importación de las 20 sin errores.
**✘ Si dice `firma.json es de otra configuración`:** los pesos no son los de ajuste. Detente y avísame.

## 5. Cadena desatendida

```bash
nohup sh -c "\
python bench.py correr  --manifiesto v2.yaml --split test --run v2 && \
python analisis/comparar_runs.py runs/v1_1 runs/v2 --v2 && \
python bench.py evaluar --manifiesto v2.yaml --split test --run v2 && \
python bench.py reporte --manifiesto v2.yaml --run v2 && \
python bench.py correr  --manifiesto v2.yaml --split test --detector yolo8x_1024 --run v2_det1024 && \
python bench.py evaluar --manifiesto v2.yaml --split test --detector yolo8x_1024 --run v2_det1024 && \
python bench.py reporte --manifiesto v2.yaml --detector yolo8x_1024 --run v2_det1024" > logs/24_v2.log 2>&1 &
```

Puedes cerrar la terminal. Para ver el avance, desde otra (con el paso 1 y `cd benchmark`):

```bash
grep -c "^\[correr\] M" logs/24_v2.log     # 20 al terminar la v2 y 40 al terminar la secundaria
tail -3 logs/24_v2.log
pgrep -af "bench.py|comparar_runs"         # si no imprime nada, terminó o se detuvo
```

## 6. Revisar

```bash
grep -A16 "comparar_runs\]" logs/24_v2.log | head -18
grep "\[reporte\]" logs/24_v2.log
```

**✔ Esperado:**
- 7 líneas `OK` de tracks: 6 "se esperaban idénticas" y 1 "se esperaban distintas" (`propio_kf`).
- 7 líneas `OK … 0 frames marcados como paralaje`.
- `[comparar_runs] TODO OK: solo cambió propio_kf y el paralaje está apagado (D39.3). Se puede evaluar.`
- Dos líneas `[reporte] → …`: una de `runs/v2` y otra de `runs/v2_det1024`.

**✘ Si aparece `MAL` o `NO EVALUAR`:** la cadena se detuvo **antes** de evaluar, como debe ser. No relances ni borres
nada. Pásame `grep -A16 comparar_runs logs/24_v2.log`.
**✘ Si se detuvo en otra etapa:** pásame `tail -40 logs/24_v2.log`.

## 7. Empaquetar y traer a la Mac

```bash
tar czf ~/v2.tgz runs/v2 runs/v2_det1024 logs/23_detectar_1024_test.log logs/24_v2.log
ls -lh ~/v2.tgz
```

Déjalo en Descargas de la Mac. Después puedes devolver la suspensión automática a como estaba.

## Si lo corre Claude Code en el laboratorio

```text
Ejecuta docs/guia-laboratorio-v2.md paso a paso, del 0 al 7, en esta máquina Linux.
Repo: /home/udlap/Documents/Alex_y_sus_cosas/Trackers_DEVandBENCH (los comandos van en benchmark/).
Reglas:
- Antes de cada comando: conda activate bench-trackers && export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark
- Paso 2: si benchmark/v2.yaml no existe después del pull, detente y avísame (falta fusionar el PR).
- Paso 4: P8 es pesos_DETECTOR/yolo8x_best.pt, el mismo de la visita anterior.
- Sigue la guía al pie de la letra. No cambies código ni manifiestos. No borres ni sobrescribas runs/v1*, runs/diag* ni detecciones/yolo8x.
- Git: solo status, fetch, log y pull. Nada de commit, push, reset ni stash pop.
- Si un paso no da el "✔ Esperado", detente y muéstrame la salida.
- Paso 5: lanza la cadena con nohup tal cual y revisa el avance cada ~15 min hasta que termine.
- Paso 6: si comparar_runs no da TODO OK, NO relances nada: muéstrame la salida y detente.
- Al terminar, muéstrame la tabla de ranking de runs/v2/reporte/resultados.md y la de runs/v2_det1024.
```
