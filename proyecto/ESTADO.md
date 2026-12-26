# ESTADO — Profesor Inciso 3D (vertical slice)

Inicio de sesión: 26/12/2026. Este documento se actualiza al final de cada fase.

## Fase (a) — Inventario y capacidades: COMPLETADA

### Entorno comprobado (comandos reales, 26/12/2026)
| Elemento | Resultado |
| --- | --- |
| Sistema | Windows 11 Pro 10.0.26300 |
| CPU | Intel Core i5-12500H (12 núcleos / 16 hilos) |
| RAM | 16 GB |
| GPU | Intel Iris Xe Graphics (integrada, ~2 GB compartidos). **Sin NVIDIA / sin CUDA** (`nvidia-smi` no existe) |
| Disco C: libre | ≈152 GB |
| Blender | 5.3.0 en `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (no está en PATH; no es necesario) |
| uv | instalado (WinGet) |
| Claude Code | instalado (`C:\Users\mario\.local\bin\claude.exe`) |
| Git | instalado (el kit no es un repositorio git; no se inicializa ni se hace push) |
| Node / npm | v24.20.0 / 11.19.0 |
| Python | 3.10 con Pillow 12.3 y NumPy 2.2 |
| ffmpeg | instalado |
| Navegadores | Chrome y Edge instalados |
| Integridad del kit | `herramientas/verificar_kit.py` → OK, 77 archivos |

### MCP for Blender
- `claude mcp list` no muestra ningún servidor de Blender y esta sesión no expone herramientas `get_addon_status` / `get_scene_info`. **No conectado.**
- Decisión: según `docs/01_INSTALACION_WINDOWS.md §4`, se usa **Blender CLI + scripts bpy** reproducibles (`trabajo/escena/scripts/`). Todos los renders se generan y se inspeccionan visualmente. No es imprescindible conectar el MCP para continuar. Si se desea en el futuro: `uvx mcp-for-blender==2.7.0 install-addon`, luego en Claude Code `/plugin install mcp-for-blender --marketplace ahujasid/mcp-for-blender` y pulsar «Connect to Claude» en Blender (pestaña N).

### Herramientas generativas 3D
- TRELLIS.2 exige Linux + NVIDIA ≥24 GB VRAM → **inviable** en este equipo. No se descarga ningún modelo.
- Ruta elegida: modelado procedimental en Blender guiado por las referencias, **proyección de texturas** de las ilustraciones sobre geometría real y horneado (bake) en CPU con Cycles. Personaje reconstruido a partir de siluetas de la hoja multivista (casco visual) + proyección multivista + piezas modeladas (gafas, manos, pelo) y rig propio.

### Inventario visual (inspeccionado con visión)
- **Canon** (`referencias/01_canon_web/00_taller_inciso_original.webp`, 1672×941): Inciso diminuto de pie sobre una caja de tipos encima del banco; lámpara industrial con jaula sobre él; gran prensa a la derecha (volante de hierro, rodillo rojo, peine de tipos dorado, platina); pila de tres libros enormes; frasco ámbar; tipos sueltos; mortero; frasco de tinta roja en primer término; letras «e a n» que gotean tinta blanca; al fondo pasillo azul con archivadores altos, tuberías y cordeles con papeles; mitad izquierda en sombra.
- **Hojas de poses originales** (18 PNG): reacciones (señalar, manos juntas, sostener tipo, aplaudir), enseñanza (dedo índice arriba, señalar, brazos abiertos), corte, prensa, cosido, frascos. Usadas para inspirar gestos `greet`, `point`, `work`, `explain`.
- **Tráiler** (8 s): lupa sobre el manuscrito, cuchilla, salpicadura de tinta blanca, rasgado de páginas, manos juntas. Referencia de comportamiento.
- **Propuestas provisionales** (`03_propuestas_modelado/`): hoja multivista (frente/perfil/espalda/3/4), Inciso aislado con alfa y taller sin Inciso. Se usan como entrada de modelado; prevalece el canon.

### Juego base v4.2 (solo lectura)
- `index.html` + `assets/game.js` (IIFE, 841 líneas) + `three.min.js` (r1xx, 2021, global).
- Doce pruebas (`titles`); «El cadáver ambiguo» es el índice 5 (`kwGuideDraw`, acciones `kwDemo/kwExpand/kwClass/kwNext/kwOwn/kwSearch/kwWindow`).
- Persistencia local: `localStorage['inciso-game-white-v4'] = {text, sample, idx, solved, marks}` y botón `resumeGame`.
- Copia de trabajo sin cambios en `trabajo/web/version-2d/`.

## Fase (b) — Blockout y comparación: COMPLETADA
- `escena/scripts/blockout.py` → superposición con el canon (`escena/render/blk_overlay.png`): libros, caja de tipos, frasco, mortero, frasco rojo, rodillo y lámpara alineados. El blockout no es la entrega.

## Fase (c) — Taller refinado: COMPLETADA (con zonas provisionales)
- Geometría detallada anclada por píxel (`build_lab.py`): banco con tablones, faldones y cajas; caja de tipos con cajetines; libros con nervios; prensa con bastidores, columnas, peine de latón, rodillo y volante; lámpara con jaula; pasillo de archivadores; tuberías; cordeles con papeles; sala completa con zona oculta propuesta.
- Horneado híbrido proyección + procedimental (`bake_lab.py`) → `web/assets/lab.glb` (9,2 MB). Colisiones → `lab_meta.json` (47 cajas orientadas).
- Pendiente:
  - partes traseras con textura granulada (lomo trasero de los libros, disco del volante, pilas de papel);
  - la zona oculta tiene poco detalle;
  - menos neblina volumétrica que el canon.

## Fase (d) — Personaje, rig y animaciones: COMPLETADA (calidad provisional)
- Malla de cuerpo entero (≈33,7 k caras) generada por casco visual de la hoja multivista original. Textura proyectada desde cuatro vistas con visibilidad BVH. Gafas de latón con lentes emisivas, 260 mechones de pelo blanco y cuchilla.
- Rig de 40 huesos, con mandíbula y dedos. Clips: idle (respiración y micromovimientos), work, greet, point y explain.
- Evidencias: `evidencias/inciso_4vistas.png`, `evidencias/inciso_poses.png`, `evidencias/primer_plano_inciso.png`.
- Pendiente:
  - barbilla y mejillas aún «talladas» y pliegue en la boca;
  - la manga y el guante se ven algo rígidos;
  - no hay expresiones faciales: solo la mandíbula.

## Fase (e) — Navegación y estación integrada: COMPLETADA
- `web/`: Three.js 0.188.0 local, primera persona (WASD, flechas, ratón con pointer lock o arrastre, joystick y arrastre táctil), colisiones OBB.
- Inciso vivo:
  - máquina de estados trabajando → alerta → saludo → atento → explica → retoma;
  - giro de cuerpo, mirada procedural, mandíbula al hablar y pulso de las gafas.
- Estación «El cadáver ambiguo»:
  - el juego v4.2 intacto se abre en un iframe y se navega con sus propios botones;
  - las réplicas del juego aparecen en los subtítulos 3D;
  - el estado se guarda en el juego.
- Subtítulos siempre; voz optativa con los parámetros de la v4.2. Versión 2D accesible desde la portada y desde la barra.

## Fase (f) — Optimización y pruebas: COMPLETADA EN ESCRITORIO / MÓVIL SOLO EMULADO
- Prueba automatizada: 23/23 (`RESULTADOS_PRUEBAS.md`). ≈55 FPS a 1600×900 en la Iris Xe (headless).
- Calidad en tres niveles (pixel ratio); móvil en «media» por defecto, sin antialiasing.
- No probado: Android físico, audio de voz, Firefox/Safari.

## Qué es real y qué es provisional (resumen honesto)
- **Real:**
  - navegación 3D completa (no es 2.5D ni 360°);
  - personaje independiente con malla, rig y animaciones;
  - integración con la prueba auténtica de la v4.2;
  - todo local.
- **Fiel al canon:** solo lo que se ve desde la cámara original, que viene de la ilustración proyectada. Al alejarse de esa vista, las superficies son procedimentales armonizadas.
- **Inventado (propuesta):**
  - lo que hay detrás de la cámara;
  - el lado izquierdo en sombra;
  - el fondo del pasillo;
  - la trasera de la prensa;
  - la espalda del personaje (deducida de la hoja).
- **Provisional:**
  - acabado facial del personaje;
  - partes traseras con textura granulada;
  - detalle de la zona oculta.
- La escala física es una hipótesis de diseño: el banco a 1 m.

## Siguientes pasos recomendados
1. Probar en un Android real. Requiere servir en la red local (`0.0.0.0`), y esa decisión le corresponde al usuario.
2. Retocar la cara: escultura de mejillas y barbilla en Blender, o mapa de normales desde la ilustración.
3. Rehornear las partes traseras con materiales de madera, papel y hierro más limpios (sin ruido) y añadir detalle a la zona oculta.
4. Añadir la neblina volumétrica del pasillo y la pose de «brazo extendido» del canon como estado de bienvenida.
5. Repetir el patrón de la estación para el resto de pruebas, sin modificarlas.
