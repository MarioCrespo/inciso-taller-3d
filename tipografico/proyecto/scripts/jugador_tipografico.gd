extends "res://addons/goat/main_scenes/Player.gd"
## Copia reducida del adaptador de Inciso · Presencia sobre el Player de GOAT (el addon no se modifica).
## - Reutiliza CharacterBody3D, colisiones, cámara y _set_y() de GOAT.
## - Sin retícula, inventario, interacción, voz ni subtítulos; sin foco, cuerpo ni sonido de pasos.
## - Movimiento libre desde el inicio: ratón + WASD/flechas, stick izquierdo/derecho del mando.
## - ESC / Start: pausa y libera el cursor.

signal pausa_solicitada

const CONFIG := "user://tipografico.cfg"

@export var velocidad_max := 1.35         ## m/s: paseo lento alrededor de la escultura
@export var aceleracion := 6.0
@export var pitch_min := -80.0
@export var pitch_max := 75.0
@export var altura_ojos := 1.6

var sensibilidad_raton := 0.1             ## grados por píxel
var sensibilidad_mando := 120.0           ## grados por segundo a fondo
var zona_muerta := 0.18
var suavizado := 18.0                     ## 0 = sin suavizado
var invertir_y := false

var _yaw_obj := 0.0
var _pitch_obj := 0.0
var _yaw := 0.0
var _pitch := 0.0
var _vel := Vector3.ZERO
var _bob := 0.0
var control_externo := false              ## pruebas automáticas: no leer entradas
var entrada_externa := Vector2.ZERO
var captura_bloqueada := false            ## panel de estética abierto: el clic no recaptura el ratón


func _ready():
	super._ready()
	for n in ["Scope", "InventoryBar", "Inventory", "ContextInventory", "Subtitles", "Settings"]:
		var c = get_node_or_null(n)
		if c:
			c.hide()
			c.process_mode = Node.PROCESS_MODE_DISABLED
	ray_cast.enabled = false
	ray_cast.process_mode = Node.PROCESS_MODE_DISABLED
	camera.attributes = null
	camera.position.y = altura_ojos
	camera.fov = 52.0
	camera.near = 0.03
	_yaw = camera.rotation.y; _yaw_obj = _yaw
	_pitch = camera.rotation.x; _pitch_obj = _pitch
	cargar_config()


func update_scope_visibility():
	if scope:
		scope.visible = false


func _on_game_mode_changed(_new_game_mode):
	update_scope_visibility()
	ray_cast.enabled = false


func update_movement_direction():
	pass


func _input(event):
	if control_externo:
		return
	if event.is_action_pressed("goat_dismiss") or event.is_action_pressed("inciso_pausa"):
		get_viewport().set_input_as_handled()
		pausa_solicitada.emit()
		return
	if get_tree().paused:
		return
	if event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED \
			and not captura_bloqueada:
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


func mirar_hacia(p: Vector3) -> void:
	var d: Vector3 = p - camera.global_position
	fijar_mirada(atan2(-d.x, -d.z), atan2(d.y, Vector2(d.x, d.z).length()))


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
	var v := Vector2(_vel.x, _vel.z).length()
	_bob += delta * v * 4.6
	camera.position.y = altura_ojos + sin(_bob) * 0.006 * clamp(v / velocidad_max, 0.0, 1.0)


func _physics_process(delta):
	if get_tree().paused:
		return
	var entrada := Vector2.ZERO
	if control_externo:
		entrada = entrada_externa
	else:
		entrada = Input.get_vector("goat_move_player_left", "goat_move_player_right",
				"goat_move_player_backward", "goat_move_player_forward")
		var st := _stick(JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y)
		if st.length() > entrada.length():
			entrada = Vector2(st.x, -st.y)
	if entrada.length() > 1.0:
		entrada = entrada.normalized()
	var cb: Basis = camera.global_transform.basis
	var fwd: Vector3 = -cb.z; fwd.y = 0; fwd = fwd.normalized()
	var der: Vector3 = cb.x; der.y = 0; der = der.normalized()
	var objetivo: Vector3 = (fwd * entrada.y + der * entrada.x) * velocidad_max
	_vel = _vel.lerp(objetivo, 1.0 - exp(-aceleracion * delta))
	if _vel.length() > 0.005:
		velocity = Vector3(_vel.x, 0, _vel.z)
		up_direction = Vector3.UP
		var antes := global_position
		move_and_slide()
		_set_y()
		var recorrido := (global_position - antes).length()
		_vel = Vector3(velocity.x, 0, velocity.z) if recorrido > 0.0001 else _vel * 0.5


func esta_moviendose() -> bool:
	return _vel.length() > 0.05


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
