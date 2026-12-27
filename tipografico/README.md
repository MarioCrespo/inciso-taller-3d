# Inciso · Taller de palabras (experimento visual)

Proyecto independiente basado en la versión jugable de Inciso · Presencia (GOAT/Godot). La estética aprobada se ha desarrollado con Mario Crespo. No reemplaza ni modifica la escena de terror existente.

## Referencia prioritaria
![Díptico aprobado: habitación etérea y taller sin imprenta ni libros colgantes](referencias/01-diptico-aprobado.webp)

Las formas surgen de caligrafía finísima, irregular y entrelazada, tinta sepia oscura sobre marfil. Son volúmenes porosos; las letras se separan suavemente hasta que el mundo desaparece en el vacío. No hay un plano sólido cubierto de letras. No hay marco externo duro.

![Estudio anterior: referencia secundaria de ligereza y profundidad](referencias/02-estudio-anterior.webp)

La segunda imagen documenta la evolución del diseño. NO copiar su imprenta, los libros suspendidos ni los marcos oscuros; fueron rechazados. El díptico aprobado prevalece. Son imágenes de concepto, no renders del motor ni mallas 3D. Las copias WebP conservan la resolución para consulta local; los originales PNG permanecen en la Biblioteca del autor.

## Primer entregable
Una silla de escritura, construida visualmente con palabras, en una escena de prueba con suelo marfil casi desmaterializado. El usuario puede caminar libremente alrededor, acercarse, alejarse y ver cómo algunas letras se desprenden, flotan, se desvanecen y reconstruyen lentamente la forma.

Todavía NO hacer la chica, las dos habitaciones completas, puzles, estadísticas, monstruo ni efectos sonoros. La prueba debe resolver el acabado de un objeto antes de multiplicar el contenido.

## Cómo empezar con Claude Code
Abre Claude en la raíz del clon de esta rama. Lee **tipografico/CLAUDE.md** (mandato completo), **tipografico/PRUEBAS.md** y las dos imágenes. Utiliza **presencia/proyecto/** como referencia técnica y copia reutilizable del controlador de GOAT. Crea el nuevo proyecto en **tipografico/proyecto/** sin alterar presencia/, la web pública ni version-2d/.

El ordenador del usuario ya tiene Godot 4.3 Standard, Blender 5.3.1 y Claude Code. No depende de una GPU externa ni de APIs comerciales.

Un éxito es una demostración que conserve la sutileza del dibujo también al rodear la silla, no una captura bonita desde una sola cámara.
