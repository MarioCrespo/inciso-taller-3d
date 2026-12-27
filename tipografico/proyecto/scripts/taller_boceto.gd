extends "res://scripts/habitacion_boceto.gd"
## Taller IDÉNTICO al boceto 04 (referencias/04-taller-sin-imprenta), con el mismo relieve píxel a píxel que la
## habitación (herramientas/construir_taller_boceto.py). Desde el punto de vista del boceto se ve el boceto.
## Lo vivo, sin tocar el dibujo cuando está en reposo:
##   - el bicho solo se oye (director_bicho.gd + sonido_taller.gd): ronda a la espalda y en los costados, fuera del
##     encuadre; cuando algo roza la lámpara, esta se mece y su luz tiembla (oscurece el dibujo alrededor);
##   - las patas que asoman junto al armario (lo único que el boceto deja ver de él) se retiran tras el armario si
##     te adentras, y vuelven a asomar cuando regresas al punto del boceto.

var lampara: Node3D                       ## punto de la bombilla (el zumbido cuelga de aquí)
var director: Node
var balanceo_lampara := 0.0              ## el director lo sube cuando el bicho pasa cerca
var parpadeo := 0.0                     ## 0..1: caída momentánea de la luz
var _bal := 0.0
var _pivote_lampara: Node3D
var _patas: Node3D
var _patas_base := Vector3.ZERO
var retirada := 0.0                    ## 0 = asoman como en el boceto, 1 = escondidas tras el armario


func _init():
	ruta_guia = "res://assets/taller_boceto/guia.json"
	ruta_volumenes = "res://assets/taller_boceto/volumenes.glb"
	ruta_boceto = "res://assets/bocetos/04"
	script_sonido = "res://scripts/sonido_taller.gd"
	script_pruebas = "res://pruebas/pruebas_taller.gd"
	nombre_escena = "TALLER_BOCETO"
	avance_max = 1.4                     # todo está a más de 3 m: el relieve aguanta más paseo
	lateral_base = 0.35
	lateral_avance = 0.3
	giro_max = 14.0
	cabeceo_max = 10.0


func _capa_escritura() -> void:
	var b: Array = g["lampara"]["bombilla"]
	escultura.aire = {"n": 220, "centro": Vector3(0.2, 1.4, -3.2), "radio": Vector3(2.0, 1.0, 1.6)}
	escultura.oniricas = [
		{"g": "taller", "n": 10, "centro": Vector3(b[0], b[1] - 0.3, b[2]), "radio": Vector3(0.4, 0.3, 0.4), "alto": 0.04},
	]


func _extras() -> void:
	var lg: Dictionary = g["lampara"]
	var b: Array = lg["bombilla"]; var a: Array = lg["anclaje"]
	# la lámpara cuelga de su anclaje: el relieve se reengancha a un pivote para poder mecerse
	_pivote_lampara = Node3D.new()
	_pivote_lampara.name = "PivoteLampara"
	add_child(_pivote_lampara)
	_pivote_lampara.global_position = Vector3(a[0], a[1], a[2])
	if mallas_objeto.has("lampara"):
		var m: MeshInstance3D = mallas_objeto["lampara"]
		var t := m.global_transform
		m.get_parent().remove_child(m)
		_pivote_lampara.add_child(m)
		m.global_transform = t
	lampara = Node3D.new()
	lampara.name = "Lampara"
	_pivote_lampara.add_child(lampara)
	lampara.global_position = Vector3(b[0], b[1], b[2])
	for mo in materiales:
		mo.set_shader_parameter("luz_px", Vector3(lg["px"][0], lg["px"][1], 170.0))
	if mallas_objeto.has("bicho"):
		_patas = mallas_objeto["bicho"]
		_patas_base = _patas.position
	# el bicho ronda la sala dibujada y el espacio a tu espalda (fuera del encuadre)
	await get_tree().process_frame
	if director:
		var s: Dictionary = g["sala"]
		director.limites = AABB(Vector3(s["x0"] + 0.1, 0.0, s["z0"] + 0.1),
			Vector3(s["x1"] - s["x0"] - 0.2, s["alto"] - 0.1, s["z1"] - s["z0"] + 2.0))


func _process(delta):
	super._process(delta)
	if get_tree().paused:
		return
	# la lámpara se mece cuando algo la roza y vuelve al reposo (reposo = dibujo intacto)
	_bal += (balanceo_lampara - _bal) * (1.0 - exp(-delta / 0.6))
	balanceo_lampara = move_toward(balanceo_lampara, 0.0, delta * 0.01)
	if _pivote_lampara:
		var w := _t_anim * 2.1
		_pivote_lampara.rotation = Vector3(_bal * 0.6 * sin(w + 1.3), 0.0, _bal * sin(w))
	parpadeo = move_toward(parpadeo, 0.0, delta * 0.6)
	var caida := parpadeo * (0.6 + 0.4 * sin(_t_anim * 37.0) * sin(_t_anim * 11.0))
	for mo in materiales:
		mo.set_shader_parameter("caida_luz", maxf(caida, 0.0))
	# las patas: se retiran rápido si te adentras; asoman despacio cuando vuelves al punto del boceto
	if _patas and jugador.is_physics_processing():
		var fw := Vector3(-sin(_yaw_boceto), 0.0, -cos(_yaw_boceto))
		var dentro := (jugador.global_position - _inicio).dot(fw) > 0.25     # te adentras en el taller
		retirada = move_toward(retirada, 1.0 if dentro else 0.0, delta * (4.0 if dentro else 0.35))
		var r := smoothstep(0.0, 1.0, retirada)
		_patas.position = _patas_base + Vector3(0.45 * r, 0.0, -0.05 * r)
		_patas.visible = r < 0.98
