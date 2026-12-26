# Inciso — Prototipo 01: «Presencia» · Entrega

Primera escena jugable: entras de noche en el laboratorio-imprenta de Inciso con un foco en la mano y descubres que algo vive allí, sin llegar a verlo entero. Está construida con **GOAT** (Player auténtico, adaptado con un script derivado), en **Godot 4.3** y con todos los modelos fabricados por script en **Blender 5.3.1**.

> Estado honesto: es una **primera escena jugable verificada por pruebas automáticas sobre la escena real**, no una demo final. Lo que se ha verificado y lo que no aparece en la sección «Verificación».

## Cómo jugar (Windows)

| Archivo | Para qué |
|---|---|
| `JUGAR.bat` | Juego en Forward+ (pantalla completa, como en GOAT). La primera vez importa los recursos (1-2 min). |
| `JUGAR_VENTANA.bat` | Lo mismo en ventana de 1280x720. |
| `JUGAR_COMPATIBILIDAD.bat` | Renderer OpenGL para equipos modestos: conserva el foco y las sombras, sin niebla volumétrica ni SSAO. |
| `PRUEBAS.bat` | Repite todas las pruebas automáticas y las capturas. |
| `CONSTRUIR_MODELOS.bat` | Vuelve a fabricar en Blender los .blend, las texturas, los GLB y los sonidos sintetizados. |

Los BAT buscan Godot en `C:\Herramientas\Godot43` y Blender en `C:\Program Files\Blender Foundation\Blender 5.3`. Si están en otra ruta, define `INCISO_GODOT_DIR` o `INCISO_BLENDER`.

No hay ejecutable `.exe` exportado. Para la versión web se instalaron solo las plantillas **web** oficiales de Godot 4.3 (SHA-512 verificado). Para exportar a Windows: en el editor, *Editor › Manage Export Templates › Download and Install*, y después *Project › Export*.

### Versión web (`web/`)
- **Exportación**: `bash herramientas/exportar_web.sh`. Exporta desde una copia del proyecto (`build_web/`, ignorada por git) en la que las texturas de los modelos se comprimen para GPU y se limitan a 1024 px. **El proyecto de escritorio no se modifica**: sigue con sus texturas de 2048 px. El paquete web ocupa 40 MB y el motor 35 MB.
- **Renderer**: Compatibility (WebGL 2), sin hilos, por lo que funciona en un alojamiento estático como GitHub Pages sin cabeceras especiales. No hay niebla volumétrica ni SSAO; el foco y las sombras se mantienen.
- **Controles**: hay que hacer clic en la página para capturar el ratón y activar el sonido, una exigencia de los navegadores. ESC suelta el ratón y abre la pausa; *Continuar* lo vuelve a capturar. Este cambio solo se activa en navegador (`OS.has_feature("web")`).
- **Prueba realizada**: `node herramientas/probar_web.mjs`, con Chrome sin ventana controlado por DevTools y la web servida en local. Carga en unos 3 s, el director recorre la secuencia completa, la W avanza tras el desbloqueo y el bucle de pintado va a unos 56-60 FPS. Capturas y consola en `pruebas/web/`. El Chrome automático no permite capturar el puntero, así que **la mirada con ratón en el navegador no se pudo probar de forma automática**.
- **Limitaciones**: es para ordenador con teclado y ratón. Los móviles no tienen controles táctiles y muchos no admiten la compresión de texturas usada (S3TC).

### Controles
- **Ratón**: mirar. **WASD / flechas**: andar (solo tras la introducción). **Mayús izq.**: agacharse (lo da GOAT).
- **Mando**: stick derecho para mirar y stick izquierdo para andar, con zona muerta radial, curva de respuesta y suavizado. **Start** pausa.
- **ESC**: pausa y libera el ratón. El menú permite ajustar la sensibilidad del ratón y del mando, el suavizado, la zona muerta, invertir el eje Y, la pantalla completa, reiniciar la escena y salir. La configuración se guarda en `user://inciso.cfg`.
- No hay HUD, retícula ni textos durante el juego. Se recomiendan auriculares.

## La escena
1. **Entrada** (fundido rápido): estás frente al banco, a oscuras. El foco revela un libro húmedo con un estudio anatómico y una roseta, tinta blanca que chorrea por el canto, tipos de plomo, frascos y herramientas. Puedes mirar 360°, pero aún no andar.
2. **Correteo detrás**: patitas que se desplazan por el suelo de un lado a otro de tu espalda, una pausa y el crujido de un cajón. El cajón del mueble bajo queda abierto 5 cm. Al girarte no hay nada.
3. **Papel rasgado junto a la prensa**: si llegas con la mirada durante la ventana, ves un fragmento de 4 patas quitinosas que se repliega en la ranura bajo la prensa (0.45-0.7 s). Si ya estabas mirando allí, el director elige otro marcador. En el suelo queda un jirón de papel.
4. **El libro**: desaparece solo cuando está fuera de tu campo de visión o tapado, y deja un rastro de tinta hacia el hueco tras el banco. Si te empeñas en mirarlo, a los 7 s suena algo en otra dirección; si aun así no apartas la vista, a los 15 s algo lo arrastra físicamente hacia ese hueco, sin que se vea la criatura.
5. **Roce bajo** junto a las tuberías del rincón: una sección de cola segmentada se escurre detrás del tubo si miras a tiempo.
6. **Succión y goteo arriba**: el capullo de fibras con el libro dentro aparece colgado de la tubería del techo, siempre fuera de tu vista. Late despacio y suelta gotas de tinta que caen y suenan donde impactan.
7. **Exploración libre**: el movimiento se desbloquea con una rampa de 2.5 s, sin carteles. Siguen sonidos espaciados (con al menos 14 s entre ellos y sin repetir el tipo anterior) y, de vez en cuando, patas o cola en la periferia.

Las pruebas dan entre 45 y 65 s hasta el desbloqueo según cómo mire el jugador. Hay un fallback global a 90 s, y ningún estado bloquea al jugador si no mira donde se espera.

## Arquitectura

```
herramientas/              scripts reproducibles (Blender + audio)
  construir_laboratorio.py   sala, mobiliario, colisiones, marcadores, libro, capullo, patas, cola
  inciso_materiales.py       recetas PBR envejecidas, horneadas a imagen (albedo, ORM, normal)
  inciso_util.py             bmesh, biseles, UV de caja en metros, exportación glTF
  sintetizar_audio.py        gotas, roce de cola, tono de sala, pasos, crujido de tubería
  render_vistas.py           vistas de comprobación en Blender (no son capturas de juego)
  descargar_texturas.sh      texturas CC0 de Poly Haven con manifiesto
  analizar_audio.py          análisis espectral de las muestras
modelos/                   .blend editables + texturas horneadas
fuentes/texturas/          originales CC0 + MANIFIESTO.md
proyecto/                  proyecto Godot 4.3
  scenes/laboratorio.tscn    escena principal (bootstrap.tscn se conserva como smoke test)
  scripts/jugador_inciso.gd  deriva de addons/goat/main_scenes/Player.gd (el addon no se ha tocado)
  scripts/director_presencia.gd  director independiente (estados, marcadores 3D, atención)
  scripts/laboratorio.gd     integración, audio ambiente, fundido, pausa
  scripts/menu_pausa.gd
  pruebas/controlador_pruebas.gd  capturas, benchmark, políticas de mirada, controles, audio
  assets/modelos/*.glb       exportados desde Blender (UV, materiales PBR, animaciones)
  assets/audio/              4 Foley provisionales + sintetizados
pruebas/                   logs, JSON de resultados, capturas y vistas de Blender
```

- **Player de GOAT**: se instancia `res://addons/goat/main_scenes/Player.tscn` con el script `jugador_inciso.gd`, que hereda de `Player.gd`. Se reutilizan el CharacterBody3D, las colisiones, la cámara, `_set_y()` y el agachado. Se desactivan la retícula, el inventario, la interacción (RayCast), los subtítulos y los ajustes de GOAT. La traslación se bloquea durante la intro y la mirada queda libre.
- **Foco**: SpotLight3D sin linterna visible, con una inercia mínima respecto a la cámara. Haz de 36°, atenuación angular de 0.38 (bordes suaves), sombra real con PCF suave y caída con la distancia. Un segundo foco ancho y tenue, sin sombra, simula el derrame. El ambiente es casi negro y azul petróleo; el haz, ámbar sucio. La niebla volumétrica es muy ligera (solo en Forward+). La lámpara del taller está apagada (emisión de 0.015).
- **Director de presencia**: máquina de estados INTRO → PATAS → PAPEL → LIBRO → COLA → CAPULLO → DESBLOQUEO → LIBRE. Usa marcadores 3D exportados como empties desde Blender (`M_*`). La atención se mide con el ángulo entre la dirección de la cámara y el objetivo (producto escalar), el frustum real, una esfera envolvente y un raycast de oclusión contra las colisiones. Cada estado tiene tiempo mínimo, tiempo máximo y fallback. Todas las decisiones quedan registradas en el log (`DIRECTOR t=...`).
- **Criatura**: nunca se ve completa. Solo hay dos rigs locales animados por keyframes en Blender: `patas.glb` («asomar», 0.6 s; 4 patas de 3 segmentos con espinas y borde de caparazón, escala fija de 1.7) y `cola.glb` («deslizar», 0.8 s; 10 segmentos y garfio). Proyectan sombra con el foco y fuera del haz no se ven.
- **Sonido**: todo es AudioStreamPlayer3D mono colocado en el mundo (detrás, a los lados, junto a la prensa, bajo el banco, arriba en el capullo y en el suelo donde cae cada gota). El correteo se mueve durante la reproducción. Los buses son `Efectos` (reverb leve) y `Ambiente` (tono de sala en dos emisores 3D), con un limitador duro en Master a −1.5 dB. No hay música ni voz.
- **Colisiones**: cajas `-colonly` exportadas desde Blender (paredes, banco, prensa, volante, cajoneras, estantería, rincón y tuberías).

## Verificación (lo que se ejecutó realmente en este PC)

Máquina: AMD Ryzen 7 5700U (16 hilos) con gráfica integrada Radeon (Vega), 32 GB de RAM, Windows 11, driver AMD 31.0.21918.1004. Godot 4.3-stable oficial y Blender 5.3.1.

**Importante sobre el render**: durante esta sesión estabas fuera. Vulkan no pudo crear la *swapchain* de la ventana (`swap_chain_resize ... ERR_CANT_CREATE`), probablemente porque la pantalla estaba apagada o en reposo. OpenGL sí presentaba. Las capturas y los FPS de Forward+ se obtuvieron leyendo el render del viewport de Godot fuera de pantalla: son imágenes reales del motor, pero **no se han visto presentadas en un monitor**. Compruébalo con `JUGAR.bat`. Si ves esos errores con la pantalla encendida, usa `JUGAR_COMPATIBILIDAD.bat` y avísame.

| Prueba | Resultado |
|---|---|
| Import y smoke test base de GOAT | OK (`INCISO_GOAT_BASE_OK`, `pruebas/logs/01_import.log`, `02_smoke.log`) |
| Construcción en Blender | OK, ~10 s, 58k caras, 22 materiales y 5 GLB (`03_blender_construccion.log`) |
| Errores de script de Godot | Ninguno en import ni en ejecución (`04_import_escena.log`) |
| Secuencia completa con 7 políticas (tiempo x4) | Las 7 terminan ok=true. Desbloqueo: aleatorio 44.9 s, giro inmediato 50.3, techo 51.9, giro tarde 56.8, reinicio 57.6 (contado tras recargar), mesa 65.2 y nada 65.5 (con el libro arrastrado mientras se le miraba). El capullo queda visible al final en todas |
| Libro nunca oculto estando a la vista | Comprobado en las 7 políticas (cada ocultación registra `estaba_en_vista: false`; con la mirada fija en él se arrastra físicamente) |
| Reinicio de escena a mitad de secuencia | OK: el director vuelve a INTRO y llega a LIBRE |
| 3 recorridos de colisión tras el desbloqueo | Hacia el banco 0.3 m (se para en él), hacia la prensa 1.3 m (se para), hacia los tubos y la puerta 4.9 m. 0 violaciones de límites o de mobiliario |
| Ratón | 100 px = 11.0° (sensibilidad 0.11); con sensibilidad x2 = 22.0°. Inclinación limitada a −78°/+80° |
| Teclado | W bloqueado en la intro: 0.000 m. Tras el desbloqueo, S 1.5 s = 2.13 m y flecha izquierda 1.0 s = 1.70 m |
| ESC | Pausa, ratón visible y menú; el segundo ESC reanuda y vuelve a capturar el ratón |
| UI de GOAT | Retícula, inventario, subtítulos y RayCast de interacción desactivados |
| Mando | **No verificado**: no hay ningún mando conectado (0 dispositivos) y Godot no enruta ejes simulados. El código está, pero falta probarlo con un mando real |
| Audio espacial (medidores L/R del bus, no a oído) | Fuente a la derecha: L 0.025 / R 0.144. Girado 180°: L 0.148 / R 0.025. Delante a 2 m: 0.076; a 4.5 m: 0.042 |
| FPS Forward+ 1280x720, vsync desactivado, girando 360° y andando | Media de 79.5 FPS, 1 % bajo 62.5 (12.6 ms), 32 draw calls, 163k primitivas y 801 MB de VRAM. Render fuera de pantalla, sin presentación (ver nota). Una pasada anterior dio 92.7 FPS: hay variación entre ejecuciones |
| FPS Compatibility 1280x720 | Media de 371 FPS, 1 % bajo 300, 392 MB de VRAM |
| Capturas 1280x720 | `pruebas/capturas/` (Forward+) y `pruebas/capturas_compatibility/`. Entre el 72 % y el 92 % de la imagen queda casi a oscuras (luminancia < 0.06) |

Las 4 capturas pedidas son `01_libro_en_mesa`, `02_patas_bajo_prensa` (más `02b_patas_cerca`), `03_cola_tuberia` y `04_capullo_techo`. Hay vistas extra: prensa, volante, cajonera, detrás, suelo, lámpara apagada y banco sin libro.

### Comparación con la referencia 02 y correcciones hechas
1. Primera pasada: el haz era un disco duro y el 95-100 % de la imagen quedaba negra. Corregido con una atenuación angular de 0.38, un foco de derrame y ambiente petróleo a 0.1.
2. Las patas eran diminutas y la cola apenas asomaba: se aumentó la escala de las patas, se adelantó la cola y se aclaró la quitina para que el haz dibuje su forma.
3. El libro se veía liso por dos motivos. Un fallo de Blender 5.x (`uv.verify()` crea una capa «Float2» y al unir objetos se perdían las UV) y unos trazos demasiado finos para 1 m de distancia. Corregidas ambas cosas: ahora se leen el estudio anatómico y la roseta.
4. La tinta parecía cinta blanca brillante: ahora es más oscura y brillante solo por el clearcoat, y los rastros son discontinuos, con goterones.
5. El óxido de la prensa era de alto contraste («camuflaje»): se suavizó la máscara, aunque sigue mejorable.

## Lo que queda por mejorar (honesto)
- **Verlo en pantalla y con auriculares**. Nadie ha jugado aún con las manos ni escuchado la mezcla. Hay que ajustar volúmenes y la sensación de susto.
- **Mando**: probarlo con un mando físico.
- **Patas desde el punto de inicio**: a 1.8 m y bajo la prensa se ven pequeñas y oscuras. Puede que convenga acercar el marcador o que el haz las pille de lleno más a menudo; en las pruebas lo hizo en 2 de 3 apariciones.
- **Óxido y tinta**: la textura de la prensa aún tiene manchas demasiado gráficas; la tinta podría tener un shader propio (subsurface, normal de gota) en lugar de un material liso.
- **Capullo**: se sobreexpone cuando el foco lo ilumina de cerca. Faltan translucidez real y fibras más finas.
- **Pared sur**: en `08_detras_cajon_tubos` se ve una banda horizontal más clara hacia los 2 m que no he llegado a diagnosticar.
- **Foley provisional**: las 4 muestras se analizaron espectralmente (correteo con muchos transitorios agudos, papel con textura continua, madera con crujidos dispersos, succión con graves y medios), pero no se han escuchado. Los sonidos sintetizados son funcionales, no de estudio.
- **Exportar el .exe** cuando estén instaladas las plantillas.
- El aviso de cierre «ObjectDB instances leaked / resources still in use» viene de los autoloads de GOAT al salir y ya aparecía en el smoke test base.

## Licencias
Ver `terceros/ATRIBUCIONES.md`: GOAT (MIT, sin modificar), texturas de Poly Haven (CC0), y modelos, texturas procedurales y sonidos sintetizados propios. No se usa arte ni niveles de ningún videojuego.
