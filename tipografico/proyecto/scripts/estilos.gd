class_name Estilos
## Variantes visuales de la silla y paletas cromáticas (independientes entre sí: 5 × 3 combinaciones,
## 4 variantes nuevas + el prototipo original).
##
## Cada variante tiene:
##   disposicion: claves que sustituyen a las de la densidad base al construir (escultura_silla.gd)
##   shader:      uniforms de palabras_comun.gdshaderinc
##   ajustes:     valores iniciales de los controles libres (densidad, tamaño, transparencia,
##                velocidad de dispersión, regeneración, desprendimiento)

const NOMBRES_AJUSTES := ["densidad", "tamano", "transparencia", "dispersion", "regeneracion", "desprendimiento"]

const VARIANTES := [
	{
		"clave": "original", "nombre": "Prototipo original", "tecla": "0",
		"disposicion": {},
		"shader": {},
		"ajustes": {"densidad": 1.0, "tamano": 1.0, "transparencia": 0.0, "dispersion": 1.0, "regeneracion": 1.0, "desprendimiento": 1.0},
	},
	{
		# trazo seguro y continuo: líneas rectas a lo largo de cada pieza, silueta reforzada, casi quieta
		"clave": "caligrafica", "nombre": "Caligráfica", "tecla": "1",
		"disposicion": {"giro": 1.2, "inclinacion": 0.08, "hueco": 0.05,
			"capas": [[0.0, 1.0, 0.0], [0.4, 0.55, 0.04]], "fragmentos": 45, "halo": 3, "aire": 60, "alto_mult": 1.12},
		"shader": {"grosor": 0.07, "oscilacion": 0.0008, "realce_contorno": 1.1, "modelado_luz": 0.15,
			"periodo_min": 14.0, "periodo_max": 26.0},
		"ajustes": {"densidad": 1.0, "tamano": 1.0, "transparencia": 0.0, "dispersion": 0.7, "regeneracion": 1.2, "desprendimiento": 0.3},
	},
	{
		# niebla de escritura: capas abiertas, trazo fino y pálido, respiración lenta, muchas letras en el aire
		"clave": "eterea", "nombre": "Etérea", "tecla": "2",
		"disposicion": {"giro": 6.0, "inclinacion": 0.5, "hueco": 0.32,
			"capas": [[0.0, 0.85, 0.06], [0.9, 0.55, 0.22], [1.9, 0.32, 0.4]],
			"fragmentos": 260, "halo": 14, "aire": 650, "aire_radio": 2.8, "alto_mult": 0.85},
		"shader": {"grosor": -0.015, "oscilacion": 0.004, "respiracion": 0.006, "distancia_deriva": 1.4,
			"periodo_min": 14.0, "periodo_max": 26.0, "fracciones": Vector4(0.5, 0.3, 0.05, 0.15)},
		"ajustes": {"densidad": 1.0, "tamano": 1.0, "transparencia": 0.3, "dispersion": 0.6, "regeneracion": 1.0, "desprendimiento": 0.8},
	},
	{
		# la parte alta se evapora: las palabras suben y tardan en volver; la base permanece
		"clave": "evaporacion", "nombre": "En evaporación", "tecla": "3",
		"disposicion": {"capas": [[0.0, 1.0, 0.0], [0.55, 0.7, 0.2]], "fragmentos": 420, "halo": 10, "aire": 380,
			"aire_subida": true, "viento": Vector3(0.12, 1.0, 0.06)},
		"shader": {"evaporacion": 1.4, "distancia_deriva": 1.8, "periodo_min": 8.0, "periodo_max": 16.0,
			"fracciones": Vector4(0.35, 0.4, 0.15, 0.10)},
		"ajustes": {"densidad": 1.0, "tamano": 1.0, "transparencia": 0.0, "dispersion": 1.2, "regeneracion": 0.35, "desprendimiento": 1.3},
	},
	{
		# reconstrucción lenta: las palabras se disuelven en su sitio y regresan desde lejos, frenando al llegar
		"clave": "reconstruccion", "nombre": "Reconstrucción lenta", "tecla": "4",
		"disposicion": {"capas": [[0.0, 1.0, 0.0], [0.55, 0.75, 0.16]], "fragmentos": 260, "halo": 6, "aire": 300},
		"shader": {"modo_ciclo": 1, "distancia_deriva": 1.6, "periodo_min": 12.0, "periodo_max": 24.0,
			"fracciones": Vector4(0.40, 0.12, 0.12, 0.36)},
		"ajustes": {"densidad": 1.0, "tamano": 1.0, "transparencia": 0.0, "dispersion": 1.0, "regeneracion": 0.6, "desprendimiento": 1.2},
	},
]

## Valores por defecto de los uniforms que las variantes pueden cambiar (para volver al original).
const SHADER_BASE := {
	"grosor": 0.035, "oscilacion": 0.0016, "realce_contorno": 0.0, "modelado_luz": 0.25, "respiracion": 0.0,
	"distancia_deriva": 1.0, "evaporacion": 0.0, "modo_ciclo": 0, "periodo_min": 9.0, "periodo_max": 19.0,
	"fracciones": Vector4(0.46, 0.34, 0.07, 0.13),
}

## Colores en sRGB. papel = fondo y suelo; tinta = palabras; juntas = trazos del suelo;
## sombra = factor que multiplica al papel en la sombra.
const PALETAS := [
	{"clave": "sepia", "nombre": "Sepia sobre marfil",
		"papel": Vector3(0.953, 0.914, 0.851), "tinta": Vector3(0.32, 0.19, 0.09),
		"juntas": Vector3(0.45, 0.33, 0.22), "sombra": Vector3(0.80, 0.73, 0.66)},
	{"clave": "negro", "nombre": "Negro sobre blanco",
		"papel": Vector3(0.975, 0.973, 0.965), "tinta": Vector3(0.05, 0.05, 0.055),
		"juntas": Vector3(0.38, 0.38, 0.38), "sombra": Vector3(0.80, 0.80, 0.81)},
	{"clave": "azul", "nombre": "Azul sobre blanco",
		"papel": Vector3(0.958, 0.966, 0.976), "tinta": Vector3(0.09, 0.19, 0.42),
		"juntas": Vector3(0.42, 0.50, 0.62), "sombra": Vector3(0.80, 0.84, 0.91)},
]
