extends Node3D
## Escena principal: integra sala (GLB de Blender), Player de GOAT con adaptador,
## foco, audio ambiente espacial, director de presencia, fundido y menu de pausa.
## Argumentos de usuario (tras `--`): --ventana, --captura, --benchmark, --prueba=<politica>

@onready var jugador: CharacterBody3D = $Player
@onready var director: Node = $Director
@onready var fundido: ColorRect = $UI/Fundido
@onready var menu: Control = $UI/MenuPausa

var args := {}


func _ready():
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	var modo_prueba := args.has("captura") or args.has("benchmark") or args.has("prueba") \
			or args.has("prueba_controles") or args.has("prueba_audio")
	if args.has("ventana") or modo_prueba:
		get_window().mode = Window.MODE_WINDOWED
		get_window().size = Vector2i(1280, 720)
		get_window().move_to_center()
	_preparar_materiales()
	# Jugador en el marcador de inicio, mirando al banco (Godot -Z = norte en Blender)
	var inicio: Node3D = find_child("M_JugadorInicio", true, false)
	if inicio:
		jugador.global_position = Vector3(inicio.global_position.x, 0.0, inicio.global_position.z)
	jugador.fijar_mirada(0.0, deg_to_rad(-40.0))
	_audio_ambiente()
	director.configurar(self, jugador)
	jugador.pausa_solicitada.connect(_alternar_pausa)
	menu.jugador = jugador
	menu.continuar.connect(_alternar_pausa)
	menu.hide()
	fundido.color = Color(0, 0, 0, 1)
	var tw := create_tween()
	tw.tween_interval(0.3)
	tw.tween_property(fundido, "color:a", 0.0, 1.4).set_trans(Tween.TRANS_SINE)
	print("INCISO_LAB_LISTO renderer=%s gpu=%s" % [
		ProjectSettings.get_setting("rendering/renderer/rendering_method"),
		RenderingServer.get_video_adapter_name()])
	if modo_prueba and get_tree().root.has_node("ControladorPruebas"):
		pass   # tras un reinicio de escena el controlador existente se vuelve a enlazar
	elif modo_prueba:
		var ctrl = load("res://pruebas/controlador_pruebas.gd").new()
		ctrl.name = "ControladorPruebas"
		add_child(ctrl)
		ctrl.iniciar(self, args)


func _preparar_materiales():
	## Ajustes finos sobre materiales importados del glTF.
	for mi in find_children("*", "MeshInstance3D", true, false):
		var malla: Mesh = mi.mesh
		if malla == null:
			continue
		for i in malla.get_surface_count():
			var mat := malla.surface_get_material(i) as StandardMaterial3D
			if mat == null:
				continue
			var n := mat.resource_name
			if n.begins_with("tinta_blanca_humeda"):
				mat.roughness = 0.06
				mat.clearcoat_enabled = true
				mat.clearcoat = 0.8
				mat.clearcoat_roughness = 0.05
			elif n.begins_with("vidrio") or n.begins_with("membrana"):
				mat.cull_mode = BaseMaterial3D.CULL_DISABLED
				mat.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
			elif n.begins_with("bombilla"):
				mat.emission_energy_multiplier = 0.02


func _audio_ambiente():
	var tono: AudioStream = load("res://assets/audio/sintetizado/ambiente_sala.wav")
	if tono is AudioStreamWAV:
		tono.loop_mode = AudioStreamWAV.LOOP_FORWARD
		tono.loop_begin = 0
		tono.loop_end = tono.data.size() / 2
	for nombre in ["M_AmbienteTubos", "M_AmbientePrensa"]:
		var mk: Node3D = find_child(nombre, true, false)
		if mk == null:
			continue
		var p := AudioStreamPlayer3D.new()
		p.name = "Ambiente_" + nombre
		p.stream = tono
		p.bus = &"Ambiente"
		p.unit_size = 3.0
		p.volume_db = -14.0
		p.attenuation_filter_cutoff_hz = 20000
		add_child(p)
		p.global_position = mk.global_position
		p.play(randf() * 10.0)


var _web := OS.has_feature("web")
var _raton_capturado := false


func _process(_delta):
	## Solo en navegador: ESC libera el puntero sin llegar a Godot; al perder la captura se abre la pausa.
	if not _web or get_tree().paused:
		return
	var capturado := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if _raton_capturado and not capturado:
		_alternar_pausa()
	_raton_capturado = capturado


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
