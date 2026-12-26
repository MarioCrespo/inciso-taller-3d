# Taller de Textos · El taller de Inciso en 3D (vertical slice)

Recorrido en primera persona por el taller del Profesor Inciso, reconstruido en 3D a partir de la ilustración original. Inciso está vivo: trabaja, se da cuenta de que llegas, se gira, te mira, te saluda y te habla. Desde ahí abre la prueba **«El cadáver ambiguo»** del juego v4.2 auténtico.

## Arrancar (Windows, sin instalar nada más)

```powershell
cd <carpeta del kit>
python trabajo\herramientas\servir.py
```

Abre **http://127.0.0.1:8642/** en Chrome o Edge. El servidor escucha solo en `127.0.0.1` (no es accesible desde la red) y se detiene con `Ctrl+C`. Puedes pasar otro puerto: `python trabajo\herramientas\servir.py 9000`.

Hace falta un servidor HTTP porque los módulos ES y los GLB no cargan desde `file://`. Las dependencias ya están en `trabajo/web/vendor/` (Three.js 0.188.0 fijado), así que no hace falta npm ni conexión a Internet.

**En un móvil Android de la misma red** tendrías que servir en `0.0.0.0`. No está activado por defecto, por prudencia: es una decisión tuya.

Parámetros de la URL: `?auto` entra directamente, sin portada; `?fps` muestra el contador de FPS.

## Controles
| | Escritorio | Móvil |
|---|---|---|
| Caminar | WASD / flechas ↑↓ | joystick (abajo a la izquierda) |
| Mirar | ratón: clic para capturarlo, `Esc` para soltarlo; también arrastrando | arrastrar en la mitad derecha |
| Girar | flechas ← → | — |
| Hablar con Inciso | `E` o `Intro` cuando aparece el aviso | botón ✋ |
| Volver de la estación | «Volver al taller» o `Esc` | «Volver al taller» |

Barra superior:
- Voz (optativa): voz del navegador, subtítulos siempre.
- Calidad: alta, media o baja.
- Reducir movimiento.
- Vista original: la cámara del dibujo.
- Versión 2D: el juego v4.2 completo, con sus doce pruebas.

## Estructura
```
trabajo/
  web/                 sitio jugable (index.html, src/, assets/*.glb, vendor/three, version-2d/ = v4.2 intacta)
  escena/              .blend, scripts bpy reproducibles, texturas horneadas, renders de control
    scripts/build_lab.py      taller (geometría anclada al canon + colisiones → lab_meta.json)
    scripts/bake_lab.py       horneado híbrido proyección + procedimental → web/assets/lab.glb
    scripts/build_inciso.py   personaje: casco visual, manos, gafas, pelo, rig, pesos, textura
    scripts/anim_inciso.py    clips idle/work/greet/point/explain → web/assets/inciso.glb
    scripts/render_inciso.py  vistas frente/perfil/espalda/3/4 y poses
  herramientas/        servir.py, probar_web.mjs (prueba integrada), captura.mjs, superponer.py…
  evidencias/          capturas y renders de comprobación
  ESTADO.md  DECISIONES.md  RESULTADOS_PRUEBAS.md
```

## Reconstruir los assets (opcional)
```bash
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
cd trabajo
"$B" -b -P escena/scripts/build_lab.py                                   # taller + colisiones
"$B" -b escena/inciso_lab.blend -P escena/scripts/bake_lab.py            # horneado (≈25 min en CPU)
"$B" -b -P escena/scripts/build_inciso.py                                # personaje (≈8 min)
"$B" -b escena/inciso_character.blend -P escena/scripts/anim_inciso.py   # animaciones + GLB
cp escena/lab_meta.json web/assets/
```

## Prueba automatizada
Con el servidor en marcha:

```bash
node trabajo/herramientas/probar_web.mjs
```

Usa Chrome sin interfaz mediante el protocolo DevTools, sin dependencias. Las capturas y `resultados.json` se guardan en `trabajo/evidencias/prueba_web/`.

## Privacidad
Todo el procesamiento lingüístico ocurre en el navegador, en el juego v4.2 original. La prueba automatizada comprueba que no hay peticiones a servidores externos.
