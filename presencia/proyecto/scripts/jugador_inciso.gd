extends "res://addons/goat/main_scenes/Player.gd"
## Adaptador de Inciso sobre el Player de GOAT (no modifica el addon).
## - Reutiliza CharacterBody3D, colisiones, camara y _set_y() de GOAT.
## - Desactiva reticula, inventario, interaccion, voz y subtitulos de GOAT.
## - Bloquea SOLO la traslacion durante la intro; la mirada queda libre.
## - Mirada con raton y stick derecho (zona muerta radial, curva y suavizado).
## - Movimiento WASD/flechas y stick izquierdo, con aceleracion suave.
## - Foco (SpotLight3D) que sigue a la camara con una inercia minima.

signal pausa_solicitada

const CONFIG := "user://inciso.cfg"

@export var velocidad_max := 1.9          ## m/s caminando (sala pequena, ritmo de terror)
@export var aceleracion := 7.0
@export var pitch_min := -78.0
@export var pitch_max := 80.0

var sensibilidad_raton := 0.11            ## grados por pixel
var sensibilidad_mando := 150.0           ## grados por segundo a fondo
var zona_muerta := 0.18
var suavizado := 22.0                     ## 0 = sin suavizado; mayor = mas directo
var invertir_y := false

var movimiento_bloqueado := true
var _factor_mov := 0.0                    ## rampa 0..1 al desbloquear
var _rampa_dur := 2.5
var _yaw_obj := 0.0
var _pitch_obj := 0.0
var _yaw := 0.0
var _pitch := 0.0
var _vel := Vector3.ZERO
var _bob := 0.0
var _cam_y0 := 1.7
var _dist_paso := 0.0
var control_externo := false              ## pruebas automaticas: no leer entradas

@onready var foco: SpotLight3D = get_node_or_null("Foco")
@onready var foco_halo: SpotLight3D = get_node_or_null("FocoHalo")
var foco_offset := Vector3(0.13, -0.14, 0.05)
var _foco_basis := Basis()
var pasos: Array[AudioStream] = []
@onready var audio_pasos: AudioStreamPlayer3D = get_node_or_null("Pasos")


func _ready():
	super._ready()
	# GOAT: fuera reticula, inventario, interaccion y subtitulos
	for n in ["Scope", "InventoryBar", "Inventory", "ContextInventory", "Subtitles", "Settings"]:
		var c = get_node_or_null(n)
		if c:
			c.hide()
			c.process_mode = Node.PROCESS_MODE_DISABLED
	ray_cast.enabled = false
	ray_cast.process_mode = Node.PROCESS_MODE_DISABLED
	camera.attributes = null          # sin DOF de inventario
	_cam_y0 = camera.position.y
	_yaw = camera.rotation.y; _yaw_obj = _yaw
	_pitch = camera.rotation.x; _pitch_obj = _pitch
	if foco:
		foco.top_level = true
		_foco_basis = camera.global_transform.basis
	if foco_halo:
		foco_halo.top_level = true
	cargar_config()
	for i in 4:
		var s = load("res://assets/audio/sintetizado/paso_%d.wav" % i)
		if s:
			pasos.append(s)


# --- GOAT: anular comportamientos que no queremos -------------------------

func update_scope_visibility():
	if scope:
		scope.visible = false


func _on_game_mode_changed(_new_game_mode):
	update_scope_visibility()
	ray_cast.enabled = false


func update_movement_direction():
	pass   # el movimiento se calcula en _physics_process (analogico y con rampa)


# --- Entrada ---------------------------------------------------------------

func _input(event):
	if control_externo:
		return
	if event.is_action_pressed("goat_dismiss") or event.is_action_pressed("inciso_pausa"):
		get_viewport().set_input_as_handled()
		pausa_solicitada.emit()
		return
	if get_tree().paused:
		return
	if event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		girar(event.relative.x * sensibilidad_raton, event.relative.y * sensibilidad_raton)


func girar(grados_x: float, grados_y: float) -> void:
	_yaw_obj -= deg_to_rad(grados_x)
	var sy := -1.0 if invertir_y else 1.0
	_pitch_obj = clamp(_pitch_obj - deg_to_rad(grados_y) * sy, deg_to_rad(pitch_min), deg_to_rad(pitch_max))


func fijar_mirada(yaw: float, pitch: float, inmediato := true) -> void:
	_yaw_obj = yaw; _pitch_obj = clamp(pitch, deg_to_rad(pitch_min), deg_to_rad(pitch_max))
	if inmediato:
		_yaw = _yaw_obj; _pitch = _pitch_obj
		camera.rotation = Vector3(_pitch, _yaw, 0)
		if foco:
			_foco_basis = camera.global_transform.basis


func _stick(eje_x: JoyAxis, eje_y: JoyAxis) -> Vector2:
	var v := Vector2.ZERO
	for d in Input.get_connected_joypads():
		var s := Vector2(Input.get_joy_axis(d, eje_x), Input.get_joy_axis(d, eje_y))
		if s.length() > v.length():
			v = s
	var l := v.length()
	if l < zona_muerta:
		return Vector2.ZERO
	var k := (l - zona_muerta) / (1.0 - zona_muerta)
	return v / l * pow(min(k, 1.0), 1.6)


func _process(delta):
	if get_tree().paused:
		return
	if not control_externo:
		var r := _stick(JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y)
		if r != Vector2.ZERO:
			girar(r.x * sensibilidad_mando * delta, r.y * sensibilidad_mando * delta)
	if suavizado <= 0.0:
		_yaw = _yaw_obj; _pitch = _pitch_obj
	else:
		var a := 1.0 - exp(-suavizado * delta)
		_yaw = lerp(_yaw, _yaw_obj, a)
		_pitch = lerp(_pitch, _pitch_obj, a)
	camera.rotation = Vector3(_pitch, _yaw, 0)
	# Balanceo de cabeza minimo al caminar
	var v := Vector2(_vel.x, _vel.z).length()
	_bob += delta * v * 5.2
	camera.position.y = _cam_y0 + sin(_bob) * 0.012 * clamp(v / velocidad_max, 0.0, 1.0)
	_actualizar_foco(delta)


func _actualizar_foco(delta):
	if not foco:
		return
	var cb: Basis = camera.global_transform.basis
	_foco_basis = _foco_basis.slerp(cb, 1.0 - exp(-14.0 * delta)).orthonormalized()
	var pos: Vector3 = camera.global_position + cb * foco_offset
	# el haz converge hacia el centro de la mirada a ~2.2 m
	var objetivo: Vector3 = camera.global_position - cb.z * 2.2
	var b := _foco_basis
	var dir_foco: Vector3 = (objetivo - pos).normalized().slerp(-b.z, 0.5).normalized()
	var up := b.y
	foco.global_transform = Transform3D(Basis.looking_at(dir_foco, up), pos)
	if foco_halo:
		foco_halo.global_transform = foco.global_transform


func _physics_process(delta):
	if get_tree().paused:
		return
	if not movimiento_bloqueado and _factor_mov < 1.0:
		_factor_mov = min(1.0, _factor_mov + delta / _rampa_dur)
	var entrada := Vector2.ZERO
	if not control_externo and not movimiento_bloqueado:
		entrada = Input.get_vector("goat_move_player_left", "goat_move_player_right",
				"goat_move_player_backward", "goat_move_player_forward")
		var st := _stick(JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y)
		if st.length() > entrada.length():
			entrada = Vector2(st.x, -st.y)
	elif control_externo and not movimiento_bloqueado:
		entrada = entrada_externa
	if entrada.length() > 1.0:
		entrada = entrada.normalized()
	var cb: Basis = camera.global_transform.basis
	var fwd: Vector3 = -cb.z; fwd.y = 0; fwd = fwd.normalized()
	var der: Vector3 = cb.x; der.y = 0; der = der.normalized()
	var objetivo: Vector3 = (fwd * entrada.y + der * entrada.x) * velocidad_max * _factor_mov
	_vel = _vel.lerp(objetivo, 1.0 - exp(-aceleracion * delta))
	if _vel.length() > 0.01:
		velocity = Vector3(_vel.x, 0, _vel.z)
		up_direction = Vector3.UP
		var antes := global_position
		move_and_slide()
		_set_y()
		var recorrido := (global_position - antes).length()
		_vel = Vector3(velocity.x, 0, velocity.z) if recorrido > 0.0001 else _vel * 0.5
		_dist_paso += recorrido
		if _dist_paso > 0.72:
			_dist_paso = 0.0
			_sonar_paso()


var entrada_externa := Vector2.ZERO


func _sonar_paso():
	if audio_pasos and pasos.size() > 0:
		audio_pasos.stream = pasos[randi() % pasos.size()]
		audio_pasos.pitch_scale = randf_range(0.9, 1.08)
		audio_pasos.volume_db = randf_range(-20.0, -16.0)
		audio_pasos.play()


func desbloquear_movimiento(duracion := 2.5) -> void:
	_rampa_dur = max(0.1, duracion)
	movimiento_bloqueado = false


func esta_moviendose() -> bool:
	return _vel.length() > 0.05


# --- Configuracion persistente ---------------------------------------------

func cargar_config():
	var cf := ConfigFile.new()
	if cf.load(CONFIG) == OK:
		sensibilidad_raton = cf.get_value("controles", "sensibilidad_raton", sensibilidad_raton)
		sensibilidad_mando = cf.get_value("controles", "sensibilidad_mando", sensibilidad_mando)
		suavizado = cf.get_value("controles", "suavizado", suavizado)
		invertir_y = cf.get_value("controles", "invertir_y", invertir_y)
		zona_muerta = cf.get_value("controles", "zona_muerta", zona_muerta)


func guardar_config():
	var cf := ConfigFile.new()
	cf.set_value("controles", "sensibilidad_raton", sensibilidad_raton)
	cf.set_value("controles", "sensibilidad_mando", sensibilidad_mando)
	cf.set_value("controles", "suavizado", suavizado)
	cf.set_value("controles", "invertir_y", invertir_y)
	cf.set_value("controles", "zona_muerta", zona_muerta)
	cf.save(CONFIG)
