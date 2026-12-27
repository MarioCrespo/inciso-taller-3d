# Informe de pruebas: silla tipográfica (fase 1)

Fecha: 27/12/2026. Todos los resultados salen de ejecuciones reales del proyecto en Godot 4.3 en este PC.
No se ha estimado ni inventado nada. Las pruebas automáticas manejan la escena real (`scenes/silla.tscn`)
con entradas simuladas; no sustituyen a mirarla en persona.

## Máquina
- CPU: AMD Ryzen 7 5700U (16 hilos). GPU: AMD Radeon integrada (memoria compartida). RAM: 31,3 GB.
- Godot 4.3-stable (C:\Herramientas\Godot43) y Blender 5.3.1.
- Forward+: Vulkan 1.3.260. Compatibility: OpenGL 3.3 (controlador 23.19.18.01).
- Resolución 1280×720 en ventana. MSAA 3D 2×, sombras direccionales 8192 con calidad de sombra suave 5.

## Rendimiento (`--benchmark`)
Cada densidad se mide durante 20 s de vuelta de 360° acercándose de 2,4 m a 1,1 m, con vsync desactivado.

| Renderer | Densidad | Palabras | FPS medio | ms medio | FPS 1 % bajo (ms p99) | Llamadas de dibujo |
|---|---|---|---|---|---|---|
| Forward+ | baja (elegida) | 1069 | 145,9 | 6,86 | 107,5 (9,31) | 3 |
| Forward+ | media | 2637 | 117,5 | 8,51 | 75,4 (13,26) | 3 |
| Forward+ | alta | 5642 | 93,2 | 10,73 | 50,9 (19,64) | 3 |
| Compatibility | baja | 1069 | 204,3 | 4,89 | 131,7 (7,59) | 4 |
| Compatibility | media | 2637 | 153,0 | 6,53 | 84,5 (11,84) | 4 |
| Compatibility | alta | 5642 | 116,5 | 8,58 | 57,4 (17,43) | 4 |

Todos los casos superan el objetivo de 30 FPS. Datos en bruto:
- `logs/benchmark_forward_plus.json`
- `logs/benchmark_gl_compatibility.json`

**Diferencia con el encargo:** el encargo sugería unas 1500/4000/9000 instancias. Al hacer las letras lo
bastante grandes para leerse y lo bastante porosas para parecerse al boceto, salieron 1069/2637/5642.
Con 9000 o más instancias y letras de 1 cm, la silla parecía polvo (primera iteración, descartada).
Hay margen de sobra: unos 93 FPS con 5642 instancias.

## Controles (`--prueba_controles`, `logs/prueba_controles.json`)
- Ratón: 100 px giran 10,0°, lo que corresponde a la sensibilidad de 0,1°/px.
- W durante 4 s hacia la silla: el jugador avanza 1,97 m y se detiene en z = 0,53. El borde de la caja de colisión de la silla está en 0,23 y el radio de la cápsula es de unos 0,3, así que no la atraviesa.
- Flecha izquierda durante 1 s: 1,3 m de desplazamiento lateral.
- Esc: pausa, muestra el menú (`capturas/menu_pausa.png`) y libera el cursor. Un segundo Esc reanuda.
- Mando: **no comprobado**, porque no hay ninguno conectado (`mandos_conectados = 0`). El código reutiliza la lectura de sticks de Presencia: zona muerta de 0,18 y curva de respuesta.
- Movimiento libre desde el inicio. Sin cuerpo, manos ni linterna. Altura de los ojos: 1,6 m.
- No se ha probado con una persona jugando a mano.

## Evidencia visual
Forward+ y Compatibility (`capturas/forward_plus/`, `capturas/compatibility/`):
- 01 frontal a 3 m
- 02 tres cuartos
- 03 lateral
- 04 trasera
- 05 cercana del asiento
- 06 tres cuartos trasera a 1,6 m
- 07 a 4 m
- 08 vista baja (patas)

Comparativas (`comparativas/`), cada una con las mismas 3 cámaras (tres cuartos, lateral, cercana):
- **Técnicas**, `hoja_tecnicas_A_pluma_B_fuente_C_recorte.png`:
  - A: pluma procedural propia con tinta multiplicativa.
  - B: Dancing Script con tinta multiplicativa.
  - C: pluma con recorte alfa opaco.
- **Densidades**, `hoja_densidades_A_baja_D_media_E_alta.png`.
- Muestras de los atlas: `atlas_pluma_muestra.png` y `atlas_fuente_muestra.png`.

Clip: `clip/silla_tipografica_33s.mp4`. Son 495 fotogramas a 15 fps: 24 s con la cámara quieta y después
9 s acercándose y rodeando la silla. El reloj de la animación avanza 1/15 s por fotograma, así que el
movimiento va a velocidad real. Los fotogramas los renderiza el motor; no es una grabación de pantalla en tiempo real.

Guía de Blender: `capturas/blender_guia_*.png`.

## Criterios de PRUEBAS.md (mi valoración, pendiente de la tuya)
- **Se reconoce como silla de escritura a 3–4 m y se leen palabras de cerca: sí.**
  - A 3–4 m se lee como una silla fina dibujada (01, 07).
  - Desde 1–1,5 m se leen las palabras: «respaldo», «silla», «chair», «banco»… (05, 06).
- **Silueta hecha de letras, con aire entre ellas y bordes que se deshacen: sí.**
  - Hay huecos entre palabras y entre líneas.
  - Los extremos libres (postes traseros y copete) se deshacen en letras sueltas a sotavento.
  - No hay planos ni superficies sólidas.
  - El suelo es del mismo color que el fondo y no tiene horizonte.
- **Vistas frontal, lateral, trasera y cercana: sin texto invertido.**
  - Desde detrás, la UV se invierte, así que las palabras se leen al derecho.
  - Desde la última iteración, ninguna palabra en reposo queda cabeza abajo. Los fragmentos que flotan sí giran, así que pueden verse inclinados un momento.
  - El sombreado es multiplicativo, así que no hay errores de orden. Se ve a través de la silla hasta su cara opuesta, lo que se lee como la transparencia de un dibujo.
- **Flujo lento y sutil: sí, en el clip.**
  - Una minoría de palabras se suelta, deriva con el viento y se desvanece.
  - La silla se reconoce en todo momento y no vi saltos de reinicio.
  - Las letras sueltas en el aire son escasas. No creo que parezcan nieve, pero eso tienes que juzgarlo tú.
  - La subida de intensidad al acercarse es gradual por construcción (constante de tiempo de 1,3 s). Se ve durante el paseo del clip, pero no la he medido por separado.
- **Movimiento libre, colisiones, rodear 360°: comprobado automáticamente**, salvo el mando.
- **Evidencia y FPS: hecho** (ver arriba).
- **El proyecto arranca y el lanzador funciona: sí.**
  - `JUGAR_TIPOGRAFICO.bat` usa el Godot instalado. Se ejecutó y abrió la ventana «Inciso - Silla tipografica».
  - Los únicos errores que quedan en el log son los mensajes habituales de salida de Godot: *ObjectDB leaked* y *BUG: unreferenced static string* cuando el proceso se corta por timeout.
- **Git: commit solo en la rama local `inciso-tipografico`.**
  - `presencia/`, `version-2d/`, `main` y la exportación web de la raíz están intactos.
  - No se ha hecho push.

## Técnicas probadas y conclusiones
1. **Letras pequeñas (celda de 1 cm, unas 1800 instancias).** Parecía polvo o ruido gris, sin bucles legibles. Descartada.
2. **Letras medianas (altura x de unos 1,5 cm) en 3–5 líneas de escritura por pieza, con palabras muy juntas.** Elegida como «baja».
3. **Tinta: multiplicativa frente a recorte opaco.**
   - La multiplicativa da transparencia y acumulación donde se cruzan los trazos, como pluma sobre papel.
   - El recorte se ve más duro y granulado, y oculta la cara opuesta de la silla.
4. **Caligrafía: pluma propia frente a Dancing Script.**
   - La fuente se lee algo mejor y tiene un peso más uniforme, pero resulta más «tipográfica».
   - La pluma propia es más irregular y se acerca más al boceto. Es la opción por defecto; la fuente está disponible en el menú.
5. **Sombras.**
   - Los materiales unshaded no proyectan sombra en Godot 4.3. El alfa a nivel de trazo no daba ninguna sombra, porque un trazo es más fino que un texel del mapa de sombras.
   - Solución: una instancia aparte, solo de sombra, con la cobertura media de cada palabra (un mip grueso). El resultado es una sombra suave que muestra la estructura (patas, enrejado del asiento, husillos), parecida a la sombra gris de lápiz del boceto.
6. **Color.**
   - En Godot 4.3, el valor por defecto de un uniform marcado `source_color` no se linealiza. Ahora los colores se convierten a mano.
   - En Compatibility la salida se escribe directamente en sRGB (`OUTPUT_IS_SRGB`), así que ahí se omite la conversión.
   - Los dos renderers dan ahora el mismo color de papel.

## Qué falta para llegar a la referencia 01 (siguiente iteración)
- En el boceto, cada pieza es una **cadena continua de bucles** que define el contorno. Aquí, de lejos, las piezas se leen más como un rayado a lápiz. Siguiente paso: palabras encadenadas a lo largo de la línea con trazos enlazados, más densas y oscuras en la silueta y más claras en el centro.
- El boceto tiene manchas de luz cálida (de la ventana) en el suelo. Aquí la luz es uniforme, solo con sombra.
- Las letras sueltas se agrupan algo encima del copete. Repartirlas más a lo largo de la diagonal se acercaría más al boceto.
- El trenzado del asiento sigue siendo denso de cerca. Podría abrirse hacia el centro.
- El giro de los fragmentos que flotan puede dejar algunos inclinados o de canto. No están en espejo, pero conviene revisarlo en movimiento.
- Quedan por comprobar el mando y una partida a mano con una persona.

---

# Iteración 2: variantes visuales y paletas (27/12/2026)

## Qué se añadió
- **Cuatro variantes**, además del prototipo original sin cambios:
  - Tecla 0: prototipo original.
  - Tecla 1: caligráfica.
  - Tecla 2: etérea.
  - Tecla 3: en evaporación.
  - Tecla 4: reconstrucción lenta.
- **Tres paletas**, independientes de las variantes: sepia sobre marfil, negro sobre blanco y azul sobre blanco. Se cambian con P o con F1, F2 y F3.
- **Panel de estética** (Tab), que no pausa la escena. Tiene seis controles por variante: densidad, tamaño, transparencia, velocidad de dispersión, velocidad de regeneración y cantidad de desprendimiento.
- **Favoritos**: F5 guarda el estado actual y F6 recorre los guardados. También se guardan automáticamente la última combinación y los ajustes de cada variante.
- Detalle de cada variante en `proyecto/LEEME_TIPOGRAFICO.md`. Las definiciones están en `proyecto/scripts/estilos.gd`.
- Con los valores por defecto, el original se mantiene idéntico: 1069 palabras con la misma semilla, y el mismo ciclo.

## Prueba automática (`--variantes`): `logs/prueba_variantes_forward_plus.json` y `logs/prueba_variantes_gl_compatibility.json`
- **Teclas simuladas** 1, 2, 3, 4, 0, P, F3 y F1:
  - Cada tecla deja la variante o la paleta esperada.
  - **La transformación de la cámara queda idéntica** tras cada cambio.
  - La escena no se reinicia. La reconstrucción tarda 23–40 ms, un pequeño tirón al pulsar.
- **15 combinaciones** capturadas desde la misma cámara, con la cámara intacta en todas: `variantes/v*_*.png` y la hoja `variantes/hoja_variantes_x_paletas.png`.
- **Tiras temporales** (0, 4 y 8 s) de cada variante: `variantes/tira_*` y `variantes/hoja_tiras_temporales.png`.
- **Controles libres**:
  - Densidad ×2: de 1069 a más de 2000 palabras.
  - Tamaño ×1,6: el alto de celda pasa de 0,045 a 0,072 m.
  - Transparencia 0,5: el shader recibe una opacidad de 0,5.
- **Favoritos**: se guardó etérea, azul, con transparencia 0,33. Después se cambió a otra combinación y F6 la recuperó exactamente. Queda escrita en el archivo de configuración.
- **Panel** abierto sin pausar la escena: `variantes/panel_estetica.png`.
- **FPS** con 12 s de órbita a 1,9 m por variante, en 1280×720, en este PC:

| Variante | Palabras | Forward+ medio / 1 % bajo | Compatibility medio / 1 % bajo |
|---|---|---|---|
| original | 1069 | 158,3 / 124,4 | 215,5 / 158,1 |
| caligráfica | 579 | 168,9 / 134,2 | 242,3 / 161,2 |
| etérea | 1569 | 154,2 / 119,2 | 223,1 / 158,3 |
| evaporación | 1372 | 155,6 / 121,2 | 220,0 / 150,0 |
| reconstrucción | 1161 | 156,4 / 119,8 | 221,3 / 155,8 |

- **Clips de 20 s** por variante (14 s quieto y 6 s de paseo, sepia): `clip/variante_1.mp4` … `clip/variante_4.mp4`. Revisé fotogramas sueltos, sobre todo de la evaporación, que se ve como una columna de palabras que asciende desde el respaldo. No he visto los vídeos enteros.

## Pendiente o sin verificar
- El ratón real sobre el panel y la cruceta del mando no se han probado a mano. El panel se probó llamando a su código, y los botones del mando no se han probado porque no hay ninguno conectado.
- Mover los deslizadores de velocidad cambia la duración del ciclo. Mientras se arrastra, algunas palabras pueden saltar de fase.
- La caligráfica tiene menos palabras (579) porque sus líneas son rectas y las letras algo mayores. Con su control de densidad se puede subir.
