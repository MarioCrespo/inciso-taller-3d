extends Node3D
## Habitación de la mujer (referencia 03-mujer-habitacion), escrita con palabras.
## Monta la sala a partir de la guía de Blender: cáscara de papel (paredes, suelo, techo), luz de la ventana,
## sombras nítidas del enrejado, la escena escrita (escultura_escena), la silla de palabras original
## (escultura_silla, sin cambios) y al jugador en el umbral de la puerta.
## Argumentos tras `--`: --ventana --captura --dir=<carpeta> --sin_sonido

@onready var jugador: CharacterBody3D = $Player
@onready var menu: Control = $UI/MenuPausa

const SILLA_ESTILO := {"aire": 40, "aire_radio": 0.8, "fragmentos": 110, "halo": 6}

var escultura: Node3D                   ## escena escrita (lo usa el menú de pausa)
var silla: Node3D
var sol: DirectionalLight3D
var entorno: Environment
var mat_papel: ShaderMaterial
var g: Dictionary = {}
var args := {}
var animacion_pausada := false
var intensidad := 1.0
var _t_anim := 0.0
var _t_frag := 0.0
var prueba := false
var sonido: Node


var ruta_guia := "res://assets/habitacion/habitacion_guia.json"
var ruta_cascara := "res://assets/habitacion/habitacion_cascara.glb"
var script_sonido := "res://scripts/sonido_habitacion.gd"
var script_pruebas := "res://pruebas/pruebas_habitacion.gd"
var nombre_escena := "HABITACION"


func _ready():
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	prueba = args.has("captura") or args.has("benchmark")
	if args.has("ventana") or prueba:
		get_window().mode = Window.MODE_WINDOWED
		get_window().size = Vector2i(1280, 720)
		get_window().move_to_center()
	var t0 := Time.get_ticks_msec()
	_entorno()
	escultura = Node3D.new()
	escultura.name = "Escritura"
	escultura.set_script(load("res://scripts/escultura_escena.gd"))
	escultura.guia = ruta_guia
	add_child(escultura)
	g = JSON.parse_string(FileAccess.get_file_as_string(ruta_guia))
	_cascara()
	_luz()
	_sombras_enrejado()
	escultura.dir_luz = sol.global_transform.basis.z
	_configurar_escritura()
	escultura.construir()
	_extras()
	_colisiones()
	var ini: Array = g["inicio"]
	var mi: Array = g.get("mirar", [-1.0, 1.35, -1.3])
	jugador.global_position = Vector3(ini[0], ini[1], ini[2])
	jugador.mirar_hacia(Vector3(mi[0], mi[1], mi[2]))
	jugador.pausa_solicitada.connect(_alternar_pausa)
	menu.jugador = jugador
	menu.escena = self
	menu.continuar.connect(_alternar_pausa)
	menu.ajuste.connect(_ajuste)
	menu.hide()
	if not args.has("sin_sonido") and ResourceLoader.exists(script_sonido):
		sonido = Node3D.new()
		sonido.name = "Sonido"
		sonido.set_script(load(script_sonido))
		add_child(sonido)
		sonido.iniciar(self)
	print("%s_LISTA renderer=%s gpu=%s ms=%d" % [nombre_escena, Utilidades.renderer(), RenderingServer.get_video_adapter_name(),
		Time.get_ticks_msec() - t0])
	if prueba:
		var c = load(script_pruebas).new()
		c.name = "Pruebas"
		add_child(c)
		c.iniciar(self, args)


## Capa onírica de la habitación: «silla» en muchas lenguas junto a la silla, sueño sobre la cabeza de la mujer...
func _configurar_escritura() -> void:
	var sp: Array = g["silla"]["pos"]
	var mp: Array = g["mujer"]["pos"]
	var silla_pos := Vector3(sp[0], sp[1], sp[2])
	var cabeza := Vector3(mp[0], 1.62, mp[2])
	escultura.aire = {"n": 1400, "centro": Vector3(-0.6, 1.3, -0.6), "radio": Vector3(1.9, 1.2, 2.2)}   # más letras en el haz de la ventana
	escultura.oniricas = [
		{"g": "silla_idiomas", "n": 46, "centro": silla_pos + Vector3(0, 1.0, 0), "radio": Vector3(0.45, 0.55, 0.45), "alto": 0.038},
		{"g": "sueno", "n": 24, "centro": cabeza + Vector3(0, 0.35, 0), "radio": Vector3(0.4, 0.3, 0.4), "alto": 0.034},
		{"g": "ventana", "n": 14, "centro": Vector3(-1.6, 1.9, -1.2), "radio": Vector3(0.3, 0.5, 0.6), "alto": 0.034},
		{"g": "cama", "n": 10, "centro": Vector3(1.4, 1.0, -1.5), "radio": Vector3(0.4, 0.3, 0.8), "alto": 0.034},
		{"g": "idiomas_silla", "n": 26, "centro": silla_pos + Vector3(0, 0.7, 0), "radio": Vector3(0.5, 0.5, 0.5), "alto": 0.036},
		{"g": "idiomas_sueno", "n": 12, "centro": cabeza + Vector3(0, 0.3, 0), "radio": Vector3(0.45, 0.3, 0.45), "alto": 0.036},
	]


## La silla de palabras original (escultura_silla, sin cambios) en su sitio de la habitación.
func _extras() -> void:
	var sp: Array = g["silla"]["pos"]
	silla = Node3D.new()
	silla.name = "Silla"
	silla.set_script(load("res://scripts/escultura_silla.gd"))
	silla.estilo = SILLA_ESTILO
	add_child(silla)
	silla.position = Vector3(sp[0], sp[1], sp[2])
	silla.rotation.y = float(g["silla"]["yaw"])
	silla.construir()
	silla.parametro("dir_luz", sol.global_transform.basis.z)

func _entorno():
	var we := WorldEnvironment.new()
	entorno = Environment.new()
	entorno.background_mode = Environment.BG_COLOR
	entorno.background_color = Color(0.953, 0.914, 0.851)
	entorno.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	entorno.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	entorno.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	if Utilidades.renderer() == "forward_plus" and args.has("niebla"):
		# rayos de luz de la ventana (solo Forward+): niebla volumétrica muy tenue, cálida
		entorno.volumetric_fog_enabled = true
		entorno.volumetric_fog_density = float(args.get("niebla", 0.02))
		entorno.volumetric_fog_albedo = Color(1.0, 0.95, 0.86)
		entorno.volumetric_fog_anisotropy = 0.45
		entorno.volumetric_fog_length = 10.0
		entorno.volumetric_fog_ambient_inject = 0.0
	we.environment = entorno
	add_child(we)
	RenderingServer.set_default_clear_color(entorno.background_color)


func _cascara():
	var esc: PackedScene = load(ruta_cascara)
	var n := esc.instantiate()
	n.name = "Cascara"
	add_child(n)
	mat_papel = ShaderMaterial.new()
	mat_papel.shader = load("res://shaders/suelo.gdshader")
	mat_papel.set_shader_parameter("fuerza_juntas", 0.0)
	mat_papel.set_shader_parameter("tono_sombra", Vector3(0.9, 0.85, 0.78))
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).material_override = mat_papel
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON


func _luz():
	sol = DirectionalLight3D.new()
	sol.name = "Sol"
	var d: Array = g["sol_hacia_luz"]
	var hacia := Vector3(d[0], d[1], d[2]).normalized()
	add_child(sol)
	sol.look_at_from_position(hacia * 6.0, Vector3.ZERO)
	sol.light_color = Color(1.0, 0.95, 0.86)
	# sin PCSS (angular 0) y mapa de 4096 con filtro suave bajo: mismo borde difuso por blur, mucho menos coste
	sol.light_angular_distance = 0.0
	sol.shadow_enabled = true
	sol.shadow_bias = 0.03
	sol.shadow_normal_bias = 0.6
	sol.shadow_blur = 2.2
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sol.directional_shadow_max_distance = 7.5
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	sol.light_volumetric_fog_energy = 1.4


func _sombras_enrejado():
	var mat := StandardMaterial3D.new()
	for s in g.get("sombras", []):
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		var t: Array = s["tam"]
		bm.size = Vector3(t[0], t[1], t[2])
		bm.material = mat
		mi.mesh = bm
		var c: Array = s["centro"]
		mi.position = Vector3(c[0], c[1], c[2])
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(mi)


func _colisiones():
	var cuerpo := StaticBody3D.new()
	cuerpo.name = "Colisiones"
	add_child(cuerpo)
	var sala: Dictionary = g["sala"]
	var x0: float = sala["x"][0]; var x1: float = sala["x"][1]
	var z0: float = sala["z"][0]; var z1: float = sala["z"][1]
	var px0: float = g["puerta"]["x0"]; var px1: float = g["puerta"]["x1"]
	var cajas := [
		[Vector3(0, -0.5, 0.6), Vector3(10, 1, 12)],                         # suelo
		[Vector3(x0 - 0.1, 1.4, (z0 + z1) / 2), Vector3(0.2, 2.8, z1 - z0)],   # izquierda
		[Vector3(x1 + 0.1, 1.4, (z0 + z1) / 2), Vector3(0.2, 2.8, z1 - z0)],   # derecha
		[Vector3(0, 1.4, z0 - 0.1), Vector3(x1 - x0, 2.8, 0.2)],               # fondo
		[Vector3((x0 + px0) / 2 - 0.05, 1.4, z1 + 0.05), Vector3(px0 - x0, 2.8, 0.3)],
		[Vector3((px1 + x1) / 2 + 0.05, 1.4, z1 + 0.05), Vector3(x1 - px1, 2.8, 0.3)],
		# pasillo: límites invisibles para no perderse en el vacío
		[Vector3(px0 - 0.6, 1.4, z1 + 1.5), Vector3(0.2, 2.8, 3.0)],
		[Vector3(px1 + 0.75, 1.4, z1 + 1.5), Vector3(0.2, 2.8, 3.0)],
		[Vector3(0.25, 1.4, z1 + 3.0), Vector3(2.0, 2.8, 0.2)],
		# muebles
		[Vector3(-1.7, 0.4, 0.6), Vector3(0.6, 0.8, 1.3)],                    # mesa
		[Vector3(1.42, 0.4, -1.5), Vector3(1.1, 0.8, 2.05)],                  # cama
		[Vector3(0.95, 1.0, 2.75), Vector3(0.25, 2.0, 1.0)],                  # hoja de la puerta
	]
	var sp: Array = g["silla"]["pos"]
	cajas.append([Vector3(sp[0], 0.45, sp[2]), Vector3(0.5, 0.9, 0.5)])
	var mp: Array = g["mujer"]["pos"]
	cajas.append([Vector3(mp[0], 0.85, mp[2]), Vector3(0.55, 1.7, 0.5)])
	for c in cajas:
		var cs := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = c[1]
		cs.shape = b
		cs.position = c[0]
		cuerpo.add_child(cs)


func avanzar_reloj(delta: float) -> void:
	if not animacion_pausada:
		_t_anim += delta
		_t_frag += delta
	for e in [escultura, silla]:
		if e == null:
			continue
		e.parametro("tiempo_anim", _t_anim)
		e.parametro("tiempo_frag", _t_frag)
		e.parametro("intensidad", intensidad)


func _process(delta):
	if get_tree().paused:
		return
	avanzar_reloj(delta)


func _ajuste(nombre: String, valor):
	match nombre:
		"intensidad":
			intensidad = valor
		"pausar_animacion":
			animacion_pausada = valor


func _alternar_pausa():
	var p := not get_tree().paused
	get_tree().paused = p
	if p:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		menu.abrir()
	else:
		menu.hide()
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		jugador.guardar_config()
