GOAT (Godot Open Adventure Template) — Miskatonic Studio, MIT. Fuente: https://github.com/miskatonicstudio/goat ; snapshot 6c0d0905f8ff3eab06f6dff9a185544d5eef4c44 (hash presente en el ZIP de upstream). Se distribuye su addon, default_bus_layout y configuración adaptada; no se incluyen los modelos de su demo. Licencias de plugins embebidos se conservan dentro del addon. La licencia íntegra de GOAT está al lado. El addon NO se ha modificado: Inciso usa un script derivado (`proyecto/scripts/jugador_inciso.gd`).

Referencias Inciso: imágenes propias del proyecto de Mario Crespo generadas/seleccionadas en conversación, sin elementos de otros videojuegos. Foley generado para este proyecto, recorte provisional en cuatro partes, sin música solicitada.

## Texturas fotográficas (CC0 1.0, Poly Haven — https://polyhaven.com/license)
Descargadas el 2026-12-26 con `herramientas/descargar_texturas.sh` (manifiesto en `fuentes/texturas/polyhaven/MANIFIESTO.md`). Se procesan (oscurecido, óxido, grasa, humedad) y se hornean en `modelos/texturas/`, que se empaquetan en los GLB.
- `large_grey_tiles` — Rob Tuytel, publicado 2019-06-12 — https://polyhaven.com/a/large_grey_tiles (suelo)
- `rough_plaster_brick` — Rob Tuytel, 2018-06-18 — https://polyhaven.com/a/rough_plaster_brick (paredes)
- `wood_table_large` — Dimitrios Savva, 2026-08-11 — https://polyhaven.com/a/wood_table_large (banco, techo)
- `wood_cabinet_worn_long` — Dimitrios Savva, Rico Cilliers, 2022-04-05 — https://polyhaven.com/a/wood_cabinet_worn_long (muebles)
- `rusty_metal_02` — Rob Tuytel, 2018-11-13 — https://polyhaven.com/a/rusty_metal_02 (máscara de óxido de la prensa)
- `rust_coarse_01` — Dimitrios Savva, Rico Cilliers, 2021-11-30 — https://polyhaven.com/a/rust_coarse_01 (tuberías, óxido)
- `metal_plate` — Rob Tuytel, 2018-06-20 — https://polyhaven.com/a/metal_plate (descargada, no usada en la versión actual)
- `leather_red_02` — Rob Tuytel, 2020-06-18 — https://polyhaven.com/a/leather_red_02 (normal/rugosidad del cuero; color propio)

## Texturas procedurales propias
Páginas del libro (escritura ilegible por trazos, estudio anatómico y roseta), papel, latón, rodillo, quitina, capullo, tipos de plomo, cerámica: generadas por `herramientas/inciso_materiales.py`. Creación propia del proyecto.

## Modelos 3D
Todos los modelos (sala, banco, prensa, cajoneras, tuberías, frascos, tipos, lámpara, libro, capullo, patas, cola) son originales, generados por `herramientas/construir_laboratorio.py` en Blender. Ningún modelo de terceros ni de videojuegos existentes. No se usó `lab_anterior_no_final.glb` (no estaba en esta variante).

## Audio
- `proyecto/assets/audio/{patas,madera,papel,succion}.ogg`: Foley provisional incluido en el kit (ver arriba). Analizado espectralmente (no escuchado por un humano en esta sesión): mono 48 kHz; perfiles coherentes con su nombre.
- `proyecto/assets/audio/sintetizado/*.wav`: gotas, roce de cola, tono de sala, pasos y crujido de tubería, sintetizados por `herramientas/sintetizar_audio.py`. Creación propia; el proyecto puede tratarlos como CC0.
- Sin música ni voz.
