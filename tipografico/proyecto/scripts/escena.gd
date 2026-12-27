extends Node3D
## Escena de prueba de la silla tipográfica.
## - Construye la escultura, coloca al jugador mirando la silla a ~3,4 m y crea colisiones invisibles
##   (suelo, silla, límite circular amplio).
## - Suaviza la "cercanía" del jugador (1-2 s) y alimenta los shaders: tiempo propio (pausable),
##   intensidad y cercanía.
## Argumentos tras `--`: --ventana --densidad=baja|media|alta --caligrafia=pluma|fuente --render=tinta|recorte
##   --intensidad=1.0  y modos de prueba: --captura --benchmark --clip --prueba_controles --dir=<carpeta>

@onready var jugador: CharacterBody3D = $Player
@onready var escultura: Node3D = $Escultura
@onready var menu: Control = $UI/MenuPausa
@onready var luz: DirectionalLight3D = $Sol

const CENTRO_SILLA := Vector3(0.0, 0.48, 0.02)

var args := {}
var intensidad := 1.0
var animacion_pausada := false
var velocidad_anim := 1.0
var cercania := 0.0
var _t_anim := 0.0
var info_escultura := {}


func _ready():
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	var prueba := args.has("captura") or args.has("benchmark") or args.has("clip") or args.has("prueba_controles") \
			or args.has("comparativa")
	if args.has("ventana") or prueba:
		get_window().mode = Window.MODE_WINDOWED
		get_window().size = Vector2i(1280, 720)
		get_window().move_to_center()
	escultura.densidad = args.get("densidad", "baja")   # baja = versión artística preferida (porosa, palabras legibles)
	escultura.caligrafia = args.get("caligrafia", "pluma")
	escultura.render = args.get("render", "tinta")
	intensidad = float(args.get("intensidad", 1.0))
	luz.look_at_from_position(Vector3(-2.0, 3.5, -2.0), Vector3(-2.0, 3.5, -2.0) + Vector3(0.5, -0.72, 0.48))
	reconstruir()
	_colisiones()
	jugador.global_position = Vector3(0.45, 0.0, 2.45)
	jugador.mirar_hacia(CENTRO_SILLA + Vector3(0, 0.1, 0))
	jugador.pausa_solicitada.connect(_alternar_pausa)
	menu.jugador = jugador
	menu.escena = self
	menu.continuar.connect(_alternar_pausa)
	menu.ajuste.connect(_ajuste)
	menu.hide()
	print("TIPOGRAFICO_LISTO renderer=%s gpu=%s" % [Utilidades.renderer(),
		RenderingServer.get_video_adapter_name()])
	if prueba:
		var c = load("res://pruebas/controlador_pruebas.gd").new()
		c.name = "ControladorPruebas"
		add_child(c)
		c.iniciar(self, args)


func reconstruir():
	escultura.construir()
	info_escultura = escultura.info
	escultura.parametro("dir_luz", luz.global_transform.basis.z)   # hacia la luz
	_aplicar_parametros()


func _colisiones():
	var guia: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/silla/silla_guia.json"))
	var cuerpo := StaticBody3D.new()
	cuerpo.name = "Colisiones"
	add_child(cuerpo)
	var c: Dictionary = guia["colision"]
	var silla := CollisionShape3D.new()
	var caja := BoxShape3D.new()
	caja.size = Vector3(c["tamano"][0], c["tamano"][1], c["tamano"][2])
	silla.shape = caja
	silla.position = Vector3(c["centro"][0], c["centro"][1], c["centro"][2])
	cuerpo.add_child(silla)
	var suelo := CollisionShape3D.new()
	var sb := BoxShape3D.new()
	sb.size = Vector3(60, 1, 60)
	suelo.shape = sb
	suelo.position = Vector3(0, -0.5, 0)
	cuerpo.add_child(suelo)
	# límite amplio e invisible: 24 paredes formando un círculo de 9 m (el vacío sigue más allá)
	for i in 24:
		var ang := TAU * i / 24.0
		var pared := CollisionShape3D.new()
		var pb := BoxShape3D.new()
		pb.size = Vector3(2.5, 4, 0.3)
		pared.shape = pb
		pared.position = Vector3(sin(ang) * 9.0, 2.0, cos(ang) * 9.0)
		pared.rotation.y = ang
		cuerpo.add_child(pared)


func _process(delta):
	if get_tree().paused:
		return
	if not animacion_pausada:
		_t_anim += delta * velocidad_anim
	var d := Vector2(jugador.global_position.x - CENTRO_SILLA.x, jugador.global_position.z - CENTRO_SILLA.z).length()
	var objetivo := 1.0 - smoothstep(0.9, 2.3, d)
	cercania += (objetivo - cercania) * (1.0 - exp(-delta / 1.3))
	escultura.parametro("tiempo_anim", _t_anim)
	escultura.parametro("cercania", cercania)


func _aplicar_parametros():
	escultura.parametro("intensidad", intensidad)
	escultura.parametro("tiempo_anim", _t_anim)
	escultura.parametro("cercania", cercania)


func _ajuste(nombre: String, valor):
	match nombre:
		"intensidad":
			intensidad = valor
			escultura.parametro("intensidad", intensidad)
		"pausar_animacion":
			animacion_pausada = valor
		"densidad", "caligrafia", "render":
			escultura.set(nombre, valor)
			reconstruir()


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
