# Guía del laboratorio · Ablación de Homo-Sort v3 (D40)

Solo ajuste. No toca test. Corre A4, los cambios C1-C7 uno por uno, los acumulados C1a2 … C1a7, BoT-SORT y ByteTrack
sobre las 30 secuencias de ajuste. Después aplica la regla fijada en [`DECISIONS.md`, D40](../benchmark/DECISIONS.md).

| Pasos | Qué | Tiempo |
|---|---|---|
| 1–3 | Ambiente, código y compuerta | ~10 min |
| 4 | Cadena desatendida: correr → control → análisis | 1.5–3 h (17 trackers) |
| 5–6 | Revisar, empaquetar | 5 min |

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
```

**✔ Esperado:** `git status` sin archivos con `M` y `pull` sin conflictos.
**Reglas de git:** no hagas `commit`, `push`, `reset` ni `stash pop`.

## 3. Compuerta

```bash
ls diagnostico_v3.yaml analisis/ablacion_v3.py
ls runs/diag_v2b/propio_A4_tentativos/*.txt | wc -l
python "../VD - Trackers To Real Implementation/tracker_propio.py" 2>&1 | tail -1
python bench.py correr --manifiesto diagnostico_v3.yaml --run x --split test 2>&1 | tail -1
```

**✔ Esperado:**
- Los dos archivos existen.
- `30`: la A4 de la visita anterior, contra la que se compara el control.
- `tracker_propio v3 OK | C1 … | C7 …`: la prueba propia del tracker, una por cada cambio.
- `error: un manifiesto de diagnóstico solo corre con --split ajuste`. Que falle aquí es lo correcto.

**✘ Si no da 30:** detente. Sin `runs/diag_v2b` no se puede hacer el control.

## 4. Cadena desatendida

```bash
nohup sh -c "\
python bench.py correr --split ajuste --manifiesto diagnostico_v3.yaml --run diag_v3 && \
python analisis/ablacion_v3.py runs/diag_v3 runs/diag_v2b" > logs/25_ablacion_v3.log 2>&1 &
```

El análisis hace primero el control (D40.0): si A4 no es idéntica a la de `diag_v2b`, se detiene sin analizar.

Para ver el avance (desde otra terminal, con el paso 1 y `cd benchmark`):

```bash
grep -c "^\[correr\] M" logs/25_ablacion_v3.log     # llega a 30
tail -3 logs/25_ablacion_v3.log
pgrep -af "bench.py|ablacion_v3.py"                 # si no imprime nada, terminó o se detuvo
```

## 5. Revisar

```bash
grep "\[control\]" logs/25_ablacion_v3.log
grep -v "^\[gt\]" logs/25_ablacion_v3.log | tail -36
```

**✔ Esperado:**
- `[control] propio_A4 idéntico a diag_v2b/propio_A4_tentativos: 30/30`.
- La tabla de desarrollo con 17 filas, la lista de candidatos con `válido=True/False`, `[D40] RESULTADO: …` y las 3
  líneas del objetivo `[D40.3]`.

**✘ Si el control da menos de 30/30:** no relances nada y pásame `grep -A3 control logs/25_ablacion_v3.log`.

## 6. Empaquetar y traer a la Mac

```bash
tar czf ~/ablacion_v3.tgz runs/diag_v3 logs/25_ablacion_v3.log
ls -lh ~/ablacion_v3.tgz
```

Déjalo en Descargas de la Mac.

## Si lo corre Claude Code en el laboratorio

```text
Ejecuta docs/guia-laboratorio-v3.md paso a paso, del 1 al 6, en esta máquina Linux.
Repo: /home/udlap/Documents/Alex_y_sus_cosas/Trackers_DEVandBENCH (los comandos van en benchmark/).
Reglas:
- Antes de cada comando: conda activate bench-trackers && export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark
- Paso 2: si docs/guia-laboratorio-v3.md no existe después del pull, detente y avísame (falta fusionar el PR).
- Sigue la guía al pie de la letra. No cambies código ni manifiestos, y no toques runs/diag_v2*, runs/v1* ni runs/v2*.
- No modifiques ningún ambiente de conda.
- Git: solo status, fetch, log y pull. Nada de commit, push, reset ni stash pop.
- Nunca corras nada con --split test, salvo la prueba del paso 3, que debe fallar.
- Si un paso no da el "✔ Esperado", detente y muéstrame la salida.
- Paso 4: lanza la cadena con nohup tal cual y revisa el avance cada ~15 min hasta que termine.
- Al terminar, muéstrame la tabla de desarrollo, las líneas [D40] y las de [D40.3].
```
