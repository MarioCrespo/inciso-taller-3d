# RESULTADOS DE PRUEBAS — Taller 3D de Inciso

Fecha: 26/12/2026 · Equipo: Windows 11 Pro, i5-12500H, Intel Iris Xe (sin GPU dedicada), 16 GB · Chrome (headless, ANGLE/D3D11 sobre la Iris Xe).

## 1. Prueba integrada automatizada — 23/23 superadas

Cómo reproducirla:
1. Arranca el servidor: `python trabajo/herramientas/servir.py`
2. Lanza la prueba: `node trabajo/herramientas/probar_web.mjs`

Salida: `evidencias/prueba_web/` (capturas numeradas y `resultados.json` con todos los detalles).

| # | Prueba | Resultado | Detalle medido |
|---|---|---|---|
| 1 | Carga de escena y personaje | OK | 1,9–3,6 s en local (lab.glb 9,2 MB + inciso.glb 3,6 MB) |
| 2 | WebGL activo | OK | ANGLE Intel Iris Xe D3D11 |
| 3 | Inciso trabaja al entrar | OK | estado `trabajando` a 1,94 m |
| 4 | Clips cargados | OK | idle, work, greet, point, explain |
| 5 | Avance con teclado (W) | OK | y 0 → 1,67 m en 1,4 s |
| 6 | Colisión con el banco | OK | empujando 4 s contra el banco: se desliza por el borde y no entra en la caja |
| 7 | Reacción al acercarse | OK | `alerta → saludo → atento` |
| 8 | Subtítulo de saludo | OK | línea literal de la v4.2 («Acércate. Déjame ese manuscrito…») |
| 9 | Mirada procedural | OK | peso de mirada 1,0 |
| 10 | Colisión trasera | OK | se detiene en la estantería pegada al muro trasero |
| 11 | Retoma el trabajo al alejarse | OK | vuelve a `trabajando` |
| 12 | Aviso de interacción | OK | «Pulsa E o Intro para trabajar con Inciso: "El cadáver ambiguo"» |
| 13 | Gesto de señalar | OK | clip `point` al pulsar E |
| 14 | Estación con la prueba original | OK | «PRUEBA 6 DE 12 · El cadáver ambiguo · ¿Cuántas apariciones de "banco"…» |
| 15 | Acción del juego en la estación | OK | botón `kwDemo` («Extraer las 6 concordancias»); la réplica de Inciso del juego aparece en los subtítulos 3D |
| 16 | Guardado del juego v4.2 | OK | `inciso-game-white-v4.idx = 5` |
| 17 | Retorno al taller | OK | controles reactivados |
| 18 | Rendimiento | OK | **≈55–56 FPS a 1600×900**, calidad alta, Iris Xe (headless; el navegador con ventana puede variar) |
| 19 | Controles táctiles visibles (412×915, móvil emulado) | OK | |
| 20 | Joystick táctil | OK* | y 0 → 1,68 m |
| 21 | Arrastre táctil para mirar | OK* | yaw −0,19 → 0,21 |
| 22 | Sin peticiones externas | OK | todas las peticiones van a 127.0.0.1 |
| 23 | Consola sin errores ni avisos | OK | |

\* Las pruebas 20 y 21 usan `TouchEvent` sintéticos: en Chrome headless, `Input.dispatchTouchEvent` no llegaba a la página. Verifican los manejadores táctiles reales del código, pero **no equivalen a probar en un Android físico**.

## 2. Comprobaciones visuales (inspeccionadas)

| Evidencia | Qué muestra | Valoración honesta |
|---|---|---|
| `comparacion_original_vs_camara_inicial.png`, `superposicion_original_camara_50.png` | canon frente a la vista de entrada en la web (1672×941) | Coinciden la composición, el banco, la caja de tipos, los frascos, el mortero, la prensa, el rodillo, la lámpara y el pasillo. Menos neblina y contraste que el canon; el lado izquierdo, más oscuro. Inciso aparece en pose de trabajo, no con el gesto del dibujo. |
| `perspectiva_lateral.png` | banco y prensa desde la izquierda | Legible y coherente; superficies laterales procedimentales, menos ricas que el dibujo. |
| `perspectiva_pasillo.png` | pasillo de archivadores | Atmósfera azul petróleo correcta. |
| `perspectiva_desde_pasillo.png` | Inciso y el banco desde detrás | **Defecto:** la parte de atrás de los libros y el disco del volante tienen una textura granulada procedimental poco convincente. |
| `perspectiva_zona_oculta*.png` | zona que el canon no muestra | Propuesta inventada (estantería de frascos, mesa auxiliar, pilas de papel), oscura pero legible. Detalle bajo y pilas de papel con ruido. **Provisional.** |
| `primer_plano_inciso.png` | Inciso mirando al visitante | Cara, gafas de latón luminosas, pelo, abrigo, mandil y guantes reconocibles. Barbilla y mejillas todavía algo «talladas», con un pliegue en la boca. **Provisional.** |
| `inciso_4vistas.png` | frente, perfil, espalda y 3/4 (Blender Cycles) | Silueta y rasgos fieles a la hoja multivista; la espalda se ha deducido de la hoja. |
| `inciso_poses.png` | idle, work, greet, point y explain | Sin superficies estiradas tras la limpieza de pesos por BVH. |
| `prueba_movimiento.gif`, `prueba_movimiento_secuencia.png` | recorrido: entrada → acercamiento → saludo → aviso → señalar → retorno | Fotogramas reales de la prueba automatizada (no es vídeo continuo). |
| `prueba_movil_emulada.png` | portada, joystick y mirada a 412×915 | Interfaz táctil y subtítulos legibles. **Solo emulado.** |

## 3. Errores encontrados en las pruebas y ya corregidos

1. **La capa de la estación tapaba la escena.** El `display:flex` de CSS anulaba el atributo `hidden`. Se ha añadido la regla `[hidden]{display:none!important}`.
2. **La cabeza giraba sin parar y la boca se abría de más.** Las rotaciones procedurales se acumulaban en huesos que los clips no animan. Ahora la pose base se restaura en cada fotograma.
3. **Barbilla en forma de «losa» vista desde abajo.** La silueta frontal de la cabeza incluía las solapas del abrigo. Se ha estrechado el casco hacia la barbilla y se ha aplicado un tono de sombra a las caras orientadas hacia abajo.
4. **Personaje gris y frío.** Ajuste de luces: luz clave cálida, hemisférica menos azul y gafas de latón (no metal azulado).
5. **Aviso de consola** por `THREE.Clock`, obsoleto en la versión 0.188. Sustituido por `performance.now()`.
6. **Encuadre en vertical (móvil).** El encuadre del canon no cabe; la vista inicial se orienta hacia Inciso.

## 4. No probado
- **Dispositivo Android real** (rendimiento, multitáctil real, voz). Solo emulación en Chrome.
- **Voz sintetizada.** El código usa los parámetros de la v4.2, pero en headless no hay salida de audio y no se ha escuchado.
- **Navegadores** distintos de Chrome (Firefox, Safari).
- **Captura del ratón** con pointer lock en un navegador con ventana. El arrastre y el teclado sí están probados.
- **Resolución completa de «El cadáver ambiguo»** dentro de la estación. Se ha probado la apertura y la primera acción, no el recorrido completo de la prueba.
