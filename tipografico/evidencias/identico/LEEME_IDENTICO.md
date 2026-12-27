# Escenas idénticas a los bocetos 03 y 04 (28/12/2026)

## Cómo se consigue
No se redibuja el boceto: el propio dibujo se convierte en 3D.
- Cada celda de 2×2 px del boceto pasa a ser un trozo de superficie a la profundidad del objeto que el dibujo pinta en ella.
- La profundidad sale de volúmenes anclados a los píxeles: en 03, la mujer, la cortina, la puerta y la sala; en 03 y 04, planos verticales por las patas de los muebles y paredes de la sala.
- La silueta de cada objeto está ceñida a su trazo. Entre los barrotes de la silla se ve la pared, no un panel.
- Desde el punto de vista del boceto, cada celda cubre exactamente sus píxeles, así que la imagen ES el boceto.
- Al avanzar, los objetos se separan en profundidad. Por detrás aparece la sala con el fondo reconstruido: papel y luz del propio boceto sin el objeto.
- El paseo y el giro se limitan a la zona donde el relieve no se deforma:
  - habitación: 0,7 m hacia dentro y ±16°;
  - taller: 1,4 m hacia dentro y ±14°.
- Fuera del encuadre, el dibujo se deshace en papel.

Fuentes:
- `herramientas/construir_habitacion_boceto.py`
- `herramientas/construir_taller_boceto.py` (Blender, reproducibles)
- `proyecto/shaders/proyeccion_boceto.gdshader`
- `proyecto/scripts/habitacion_boceto.gd`
- `proyecto/scripts/taller_boceto.gd`

## Medidas (captura real de Godot desde la cámara del boceto, a la resolución del boceto)
Medidas con `herramientas/comparar_boceto.py`. El IoU de trazo compara los mapas de tinta.

| Escena | IoU de trazo | Correlación de trazo | Correlación de tono |
|---|---|---|---|
| Habitación 03 (1672×941) | 0,998 | 0,9999 | 1,000 |
| Taller 04 (1086×724) | 0,995 | 0,9998 | 1,000 |

- La diferencia restante son las letras animadas que flotan en el aire.
- A 1280×720 el reescalado de la ventana baja el IoU a ≈0,90 en la habitación; la correlación sigue en 0,995.
- Superposiciones: `habitacion_03_nativa_superpuesta.png` y `taller_04_nativa_superpuesta.png` (boceto en rojo, captura en azul). También `*_lado.png`.

## Vistas en movimiento (capturas reales, 1280×720)
- `habitacion_paseo_A..D.png`
- `taller_paseo_E..G.png`

## Prueba de paseo con entrada simulada (`--paseo`, taller)
Archivo: `paseo_taller_boceto.json`.
- Avance máximo: 1,42 m.
- Lateral: ±0,79 m.
- Giro limitado a 14°.
- Las patas del bicho se retiran al adentrarse y vuelven a asomar al regresar al umbral.

## Bicho (40 s, giros bruscos de 360°)
Archivo: `taller_prueba_bicho.json`.
- 126 sonidos espaciales.
- Dentro del cono de visión: 4 cuadros sueltos de 2394, nunca 2 seguidos.
- No tiene geometría: solo suena.

## Qué no se ha verificado
- Escucha real del audio: no puedo oírlo. El WAV de la prueba está en el scratchpad de la sesión.
- Mando físico.
- Ratón y teclado con una persona: solo con entrada simulada.
