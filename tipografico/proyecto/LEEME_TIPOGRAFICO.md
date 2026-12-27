# Inciso · Silla tipográfica — demostración navegable

Una silla de escritorio hecha solo de palabras manuscritas en sepia, sobre un vacío marfil.
Fase 1: solo la silla. No incluye habitaciones, chica, puzles, monstruo ni sonido.

## Ejecutar
- Doble clic en `JUGAR_TIPOGRAFICO.bat` (usa `C:\Herramientas\Godot43\Godot_v4.3-stable_win64.exe`, Forward+).
  - `JUGAR_TIPOGRAFICO.bat ventana`: ventana de 1280×720.
  - `JUGAR_TIPOGRAFICO.bat compat`: renderer Compatibility (OpenGL 3.3).
- Desde el editor: abrir `proyecto/project.godot` en Godot 4.3. La escena principal es `scenes/silla.tscn`.

## Escenas idénticas a los bocetos (habitación 03 y taller 04)
- `JUGAR_HABITACION.bat`: la habitación de la mujer (boceto 03), exactamente como el dibujo; se avanza un poco por el umbral.
- `JUGAR_TALLER.bat`: el taller donde vive el bicho (boceto 04): solo se le oye; sus patas asoman como en el dibujo y se esconden si te adentras.
- Método, medidas y capturas: `../evidencias/identico/LEEME_IDENTICO.md`.
- Las escenas anteriores (`scenes/habitacion.tscn`, `scenes/taller.tscn`) se conservan sin cambios.

## Controles
| Acción | Teclado y ratón | Mando |
|---|---|---|
| Mirar | ratón (clic para capturar el cursor) | stick derecho |
| Andar | WASD o flechas | stick izquierdo |
| Pausa y ajustes, libera el cursor | Esc | Start/Back |
| Variante visual | 0 (original), 1, 2, 3, 4 | cruceta ← → |
| Paleta | P (siguiente), F1 / F2 / F3 (directa) | cruceta ↑ ↓ |
| Panel de estética (sin pausa) | Tab | — |
| Guardar favorito / siguiente favorito | F5 / F6 | — |
| Mostrar u ocultar el rótulo de arriba | H | — |

Se mueve libremente desde el principio. No hay cuerpo, manos ni linterna. La silla tiene una colisión
invisible y simple, y el recinto tiene un límite circular invisible de 9 m.

## Variantes y paletas
Arriba hay un rótulo fijo con la variante y la paleta activas y las teclas (H lo oculta; la preferencia se guarda).
Al cambiar de variante o de paleta no se reinicia nada y la cámara no se mueve. Abajo a la izquierda aparecen
solo avisos breves, como «Guardado» o el favorito cargado.

| Tecla | Variante | Qué hace |
|---|---|---|
| 0 | Prototipo original | La versión anterior, sin cambios. |
| 1 | Caligráfica | Líneas rectas y seguidas a lo largo de cada pieza, trazo más grueso, silueta reforzada (más tinta en las palabras vistas de canto), casi quieta. |
| 2 | Etérea | Capas abiertas y separadas, trazo fino y pálido (30 % de transparencia), respiración lenta de toda la silla, muchas letras en el aire. |
| 3 | En evaporación | La parte alta se deshace hacia arriba (la volatilidad crece con la altura) en una columna de letras que suben; la regeneración es lenta y la base permanece. |
| 4 | Reconstrucción lenta | Las palabras se disuelven en su sitio y vuelven desde lejos, frenando al llegar. Las letras sueltas del aire viajan hacia la silla y se posan. |

Paletas, combinables con cualquier variante (15 combinaciones; 12 con las cuatro variantes nuevas):
- **Sepia sobre marfil**
- **Negro sobre blanco**
- **Azul sobre blanco**

La paleta cambia el fondo, el suelo, la tinta, las juntas y el tono de la sombra.

### Panel de estética (Tab)
La silla sigue animándose mientras ajustas. El ratón queda libre y, mientras el panel está abierto,
la cámara no gira con él. Puedes seguir andando con WASD.

Cada variante guarda sus propios valores:

| Control | Rango | Efecto |
|---|---|---|
| Densidad de palabras | 0,3–2,5 | Número de líneas de escritura por pieza, trenzado del asiento y letras sueltas. Por debajo de 1 abre más huecos. Reconstruye en unos 30–40 ms. |
| Tamaño de las palabras | 0,5–2,0 | Tamaño de la letra. También reconstruye. |
| Transparencia | 0–0,9 | Aclara la tinta. |
| Velocidad de dispersión | 0–3 | Rapidez con que las palabras se separan y se alejan, y velocidad de los fragmentos en el aire. |
| Velocidad de regeneración | 0,1–3 | Rapidez con que vuelven a su sitio. |
| Cantidad de desprendimiento | 0–2 | Cuántas palabras participan y cuánto se alejan. Es el mismo control que «Desprendimiento de letras» del menú de pausa. |

Botones del panel:
- **Restablecer esta variante**: vuelve a sus valores iniciales.
- **Guardar como favorito** (F5): guarda variante, paleta, los seis controles, densidad base, caligrafía y técnica.
- **Cargar** / **Borrar**: actúan sobre el favorito elegido en la lista. F6 recorre los favoritos.

Todo se guarda en `user://tipografico_estetica.cfg` (en Windows, `%APPDATA%\Godot\app_userdata\Inciso - Silla tipografica\`).
Al volver a abrir la demo, recupera la última combinación y los ajustes de cada variante.
Con `--sin_memoria` arranca desde los valores iniciales.

Nota: mover los controles de velocidad mientras miras puede hacer que algunas palabras salten de fase
durante ese instante. El ciclo depende de la duración; no es un fallo de la silla.

## Ajustes (menú de pausa)
- Sensibilidad del ratón y del mando, suavizado, zona muerta, invertir el eje Y y pantalla completa.
  Se guardan en `user://tipografico.cfg`.
- **Desprendimiento de letras** (0–2): intensidad de la animación de la variante activa. 0 deja solo la estructura con una microoscilación.
- **Animación en pausa**: congela el reloj de la animación.
- **Densidad**:
  - `baja`: ≈1070 palabras. Es la versión artística elegida: porosa y con palabras legibles de cerca.
  - `media`: ≈2640 palabras, más parecida a un lápiz.
  - `alta`: ≈5640 palabras.
- **Caligrafía**:
  - `pluma`: cursiva procedural propia.
  - `fuente`: Dancing Script, con licencia OFL.
- **Técnica de tinta**:
  - `tinta`: multiplicativa, transparente, sin problemas de orden.
  - `recorte`: opaca con recorte alfa.

Argumentos de línea de comandos (van después de `--`):
- `--densidad=baja|media|alta`
- `--caligrafia=pluma|fuente`
- `--render=tinta|recorte`
- `--intensidad=1.0`
- `--variante=0..4`, `--paleta=0..2`, `--sin_memoria`
- `--ventana`

## Cómo está hecho
1. **Guía en Blender** (`herramientas/construir_silla.py`, que genera `herramientas/fuente_blender/silla.blend`):
   - Curvas de cada pieza: patas, postes del respaldo, 5 husillos, copete, travesaños y bastidor del asiento.
   - Se muestrean cada 8 mm.
   - Salida: `assets/silla/silla_guia.json` (puntos, radios, extremos libres y caja de colisión) y una malla guía invisible, `silla_guia.glb`.
2. **Atlas de palabras**, celdas de 512×128 con mipmaps:
   - R = campo de distancia con signo del trazo.
   - G = cobertura.
   - `herramientas/generar_atlas.py` genera `atlas_pluma`: cursiva propia, trazos Catmull-Rom con enlaces, presión e inclinación, 3 variantes por palabra.
   - `herramientas/generar_atlas_fuente.py` genera `atlas_fuente`: contornos reales de Dancing Script convertidos a campo de distancia.
3. **Escultura** (`scripts/escultura_silla.gd`):
   - Cada pieza se recorre con líneas de escritura en suave espiral, tangentes al contorno.
   - Hay varias capas radiales y huecos entre palabras.
   - Las palabras salen del campo semántico de la pieza (`lexicon_silla.json`), con algún nexo ocasional.
   - El asiento es un trenzado en dos direcciones.
   - Los extremos libres se deshacen en letras sueltas.
   - Fragmentos que emanan y letras sueltas en el aire, a sotavento.
   - Semilla fija 1913: la misma densidad da las mismas palabras en el mismo sitio. La correspondencia id→palabra se guarda en `evidencias/logs/registro_palabras_<densidad>.tsv`.
4. **Render**:
   - Un único `MultiMesh` (quad común con `INSTANCE_CUSTOM`: celda, semilla, volatilidad y peso de tinta).
   - Dos instancias del mismo MultiMesh:
     - `Tinta`: shader `palabras_tinta`, sin iluminar, con `blend_mul`; la tinta oscurece el papel.
     - `Sombra`: shader `palabras_sombra`, solo sombras, con la cobertura media de cada palabra.
   - Total: 3–4 llamadas de dibujo.
   - Desde detrás, la UV se invierte: la palabra nunca se ve en espejo.
5. **Animación en el vertex shader**:
   - Microoscilación de milímetros.
   - Una minoría de palabras sigue ciclos de 9–19 s: adherida → se separa y deriva con el viento perdiendo tinta → ausente → reaparece en su sitio.
   - Al acercarse (menos de 2,3 m), la intensidad sube suavemente, con una constante de tiempo de 1,3 s.
6. **Suelo**: del mismo color que el fondo, sin horizonte. Solo se ven la sombra difusa de la escritura y unas juntas discontinuas que se apagan con la distancia.

## Ajuste fino
- Variantes y paletas: `scripts/estilos.gd` (disposición, uniforms y valores iniciales de cada variante; colores sRGB de cada paleta).
- Colores y tinta: uniforms de `shaders/palabras_comun.gdshaderinc` (`tinta`, `grosor`, `modelado_luz`, `periodo_min/max`, `oscilacion`) y de `shaders/suelo.gdshader`.
- Densidad y tamaño de letra: tabla `DENSIDADES` de `scripts/escultura_silla.gd`. `alto` es la altura de la celda; la altura x de la letra es ≈ alto/2,9.
- Luz y sombra: nodo `Sol` en `scenes/silla.tscn` (`shadow_blur`) y su dirección en `scripts/escena.gd`.

## Regenerar recursos
```
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python-exit-code 1 --python tipografico/herramientas/construir_silla.py
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas.py
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas_fuente.py
```

## Pruebas automáticas (escena real, ventana de 1280×720)
```
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --captura           (8 vistas, en evidencias/capturas)
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --comparativa       (5 variantes × 3 cámaras)
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --clip --dir=<carpeta>   (495 fotogramas a 15 fps)
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --benchmark         (añadir --rendering-method gl_compatibility para Compatibility)
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --prueba_controles
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --variantes          (teclas, cámara fija, 15 combinaciones, tiras temporales, favoritos, FPS)
Godot_v4.3-stable_win64_console.exe --path tipografico/proyecto -- --clip --variante=3 --quieto=14 --recorrido=6 --dir=<carpeta>
```
Para montar el clip: `herramientas/montar_clip.py`. Para las hojas de contacto: `herramientas/hoja_comparativa.py`.

## Licencias
- GOAT (Miskatonic Studio), MIT: `terceros/GOAT-LICENSE.txt`. Se reutiliza su Player sin modificar el addon.
- Dancing Script (Pablo Impallari / The Dancing Script Project Authors), SIL OFL 1.1: `terceros/DancingScript-OFL.txt`. Solo se usa en la variante comparativa `fuente`.
- Cursiva `pluma`, scripts, shaders y modelos: creados para Inciso.
