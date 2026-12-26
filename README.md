# Inciso · Presencia

**Jugar en el navegador:** https://mariocrespo.github.io/inciso-taller-3d/

Escena de terror en primera persona: entras de noche en el laboratorio-imprenta de Inciso con un foco y descubres que algo vive allí, sin llegar a verlo entero. Construida con [GOAT](https://github.com/miskatonicstudio/goat) (Godot Open Adventure Template, MIT) sobre Godot 4.3; modelos, texturas y animaciones fabricados por script en Blender.

- Haz clic en la página para capturar el ratón y activar el sonido. Se recomiendan auriculares.
- Al principio solo puedes mirar. Cuando termina la introducción (unos 45-65 s) puedes andar con WASD o las flechas.
- ESC: pausa (sensibilidad, pantalla completa, reiniciar).
- Para ordenador con teclado y ratón; no funciona en móviles.

La versión web usa el renderer Compatibility (WebGL 2) y texturas a 1024 px. La versión de escritorio (Forward+, texturas a 2048 px, mando) está en [`presencia/`](presencia/): empieza por [`presencia/ENTREGA.md`](presencia/ENTREGA.md) y ejecuta `presencia/JUGAR.bat` con Godot 4.3 instalado.

| Carpeta | Contenido |
|---|---|
| raíz (`index.*`) | versión web exportada (`presencia/herramientas/exportar_web.sh`) |
| `presencia/proyecto/` | proyecto Godot 4.3 (escena, scripts, addon GOAT, modelos GLB, audio) |
| `presencia/modelos/`, `presencia/herramientas/` | archivos .blend y scripts de Blender que los fabrican |
| `presencia/pruebas/` | pruebas automáticas, logs y capturas reales |
| `presencia/terceros/` | licencias y atribuciones (GOAT MIT, texturas CC0 de Poly Haven) |
| `version-2d/` | Taller de Textos 2D (juego de lingüística de corpus v4.2) |
