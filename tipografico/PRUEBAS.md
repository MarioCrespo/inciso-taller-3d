# Criterios de aceptación

La referencia visual obligatoria es 01-diptico-aprobado.webp. Chequea el resultado en el motor, no solo el render Blender.

- [ ] Se reconoce como una silla fina, de escritura, a 3–4 m y se ven pequeñas palabras manuscritas al aproximarse. No parece una silla convencional con una textura de texto.
- [ ] La silueta se construye con letras, hay aire entre ellas y los límites se rompen progresivamente en letras aisladas; sin paredes, marcos o superficies sólidas duras.
- [ ] Vista frontal, lateral, trasera y cercana: atraviesa la visual a través de los huecos; las palabras se disponen a lo largo del contorno con paralaje; no se revela un único plano. No hay fallo grueso de oclusión o texto invertido.
- [ ] Durante 20–30 s a cámara quieta se aprecia un flujo SUTIL, lento y continuo de letras que se separan, flotan y se desvanecen, sin confeti, nieve, salto de reinicio o desaparición total de la silla. Al acercarse, la intensidad sube sin brusquedad; al alejarse vuelve al reposo.
- [ ] Movimiento libre desde el inicio, ratón, WASD/flechas, Escape, colisiones y cámara de altura razonable; se puede rodear 360°. Si existe mando en la copia, comprobarlo. No manos ni cuerpo visibles.
- [ ] Evidencia real: capturas PNG desde los cuatro ángulos, clip de 20–30 s con cámara quieta y breve recorrido, comparativas de al menos dos tratamientos de densidad/caligráficos o técnicos, si es posible.
- [ ] Prueba de carga y FPS/frame time en el PC real durante recorrido, con hardware/renderer/resolución, densidad y ajustes registrados. Si no puede medirse alguna cosa, dejar constancia. Objetivo inicial 30 FPS sostenidos razonables, ajustable por hardware. No afirmarlo sin prueba.
- [ ] Proyecto abre y ejecuta localmente, sin errores críticos, y lanzador usa el ejecutable Godot realmente instalado. Archivos Blender y scripts reproducibles, licencia del atlas y dependencias, ajustes de movimiento/densidad documentados.
- [ ] Git: presencia/, version-2d/, main y exportación web previa intactos. Nada publicado sin autorización.
- [ ] No implementar la chica, las dos habitaciones, el monstruo ni ejercicios hasta que el usuario apruebe esta silla.

## Evaluación priorizada
Fidelidad estética > volumen real y movimiento natural > rendimiento > features. Si el resultado visual no se parece, ajustar el método de distribuir letras antes de ampliar el mundo. Si la técnica no alcanza el boceto, indicar con claridad qué aspecto falla y proponer la siguiente iteración. El objetivo no es que el código compile: es que el usuario sienta que ha entrado en una escultura de palabras.
