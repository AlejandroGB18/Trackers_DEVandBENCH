# Guía de la visita al laboratorio para la v4 (VisDrone2019-MOT)

Reglas de la v4: [`DECISIONS.md`, D44](../benchmark/DECISIONS.md). Esta visita hace **solo** dos cosas (D44.7): la
comprobación de fuga del detector (D44.6) y las detecciones de val y test-dev a 640 y 1024. Los trackers, la evaluación
y el análisis corren después en la Mac.

## Antes de ir (en la Mac)

1. D44 en `main` (PR fusionado), para que el laboratorio pueda hacer `git pull`.
2. VisDrone2019-MOT **val** y **test-dev** descargados y descomprimidos. Llevar al laboratorio (USB o Drive) solo las
   carpetas de frames: `VisDrone2019-MOT-val/sequences/` y `VisDrone2019-MOT-test-dev/sequences/`, unos 3.6 GB.
3. El GT preparado en la Mac (D44.3–D44.5) **no** viaja: el laboratorio no necesita el GT.

## Reglas en el laboratorio

- `conda activate bench-trackers` y `export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark`.
- En git solo `status`, `fetch`, `log` y `pull`. Nada de commit, push, reset ni stash.
- No modificar ni instalar nada en ningún entorno de conda.
- No sobrescribir las detecciones de UAVDT: las de VisDrone van en `$BENCH_DATOS/detecciones_visdrone/`.

## Pasos

| # | Qué | Comando (desde `benchmark/`) | Si falla |
|---|---|---|---|
| 1 | Actualizar | `git pull` y confirmar que `DECISIONS.md` tiene D44 | No seguir |
| 2 | Pesos correctos | `sha256sum yolo8x_best.pt` = `bb32e761d0e57c6fff1dded779b00eb1d45cd24eb09c90d685fe088c081778d9` | No seguir |
| 3 | Auto-comprobación | `python analisis/fuga_detector.py --prueba` | No seguir |
| 4 | **Fuga (D44.6)** | `python analisis/fuga_detector.py --dataset <dataset.yaml del detector> --val <val>/sequences --test <test-dev>/sequences --salida $BENCH_DATOS/detecciones_visdrone/fuga_v4.csv` | Código 1 (más de 4 secuencias de test-dev excluidas): **detenerse**, no detectar y avisar |
| 5 | Detectar a 640 | `python detectar_lab.py --frames <val>/sequences --pesos <yolo8x_best.pt> --salida $BENCH_DATOS/detecciones_visdrone/yolo8x --dispositivo 0`, y lo mismo con `<test-dev>/sequences` | Revisar el log; no cambiar umbrales |
| 6 | Detectar a 1024 | Lo mismo con `--imgsz 1024` y `--salida $BENCH_DATOS/detecciones_visdrone/yolo8x_1024` | Igual |
| 7 | Empaquetar | `tar czf ~/det_visdrone_v4.tgz` con `fuga_v4.csv`, las dos carpetas de detecciones (incluido `firma.json` y `tiempos.csv`) y un `sha256sum` de cada archivo | — |

El `dataset.yaml` del detector, según la firma de `yolo8x_best.pt`, es
`/home/udlap/Documents/Bruno_y_sus_cosas/Datasets/Vigia_rgb_original_COCOAndYoloFixed/dataset.yaml`. Si no está ahí,
buscarlo y anotar la ruta real.

Las secuencias de test-dev que el paso 4 marque como excluidas **sí se detectan** (el paso 5 corre sobre todas). La
exclusión se aplica en la Mac, al armar `v4.yaml`, y queda escrita en `fuga_v4.csv`.

## Prompt para el Claude Code del laboratorio

```text
Necesito preparar la v4 del benchmark: comprobar fuga del detector y generar detecciones de VisDrone2019-MOT.
Sigue docs/guia-laboratorio-v4.md del repositorio, pasos 1 a 7, en orden.

Reglas:
- conda activate bench-trackers; export BENCH_DATOS=/home/udlap/Documents/Alex_y_sus_cosas/data_benchmark
- En git solo status, fetch, log y pull. Nada de commit, push, reset, stash ni cambios de rama.
- No instales nada ni modifiques ningún entorno de conda.
- No modifiques ni borres archivos existentes; todo lo nuevo va en $BENCH_DATOS/detecciones_visdrone/ y en ~/det_visdrone_v4.tgz.
- No subas ni envíes nada a servicios externos.

Los frames de VisDrone están en <RUTA DONDE LOS COPIÉ>: VisDrone2019-MOT-val/sequences y VisDrone2019-MOT-test-dev/sequences.
Si algún paso de la guía dice "no seguir" o "detenerse", detente y explícame qué pasó.
Al final dime: el resultado de la fuga (cuántas secuencias de test-dev se excluyen y cuáles), las cajas y ms/frame por
secuencia de cada detección, y la ruta, tamaño y sha256 de ~/det_visdrone_v4.tgz.
```
