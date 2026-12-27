extends "res://scripts/habitacion.gd"
## Taller-laboratorio donde vive el bicho (referencia 04), escrito con palabras.
## Reutiliza el montaje de la habitación (cáscara de papel, sol por la ventana, escritura, pausa) y añade:
## la lámpara colgante encendida (luz cálida con sombras, se mece cuando el bicho pasa por encima), suelo de
## baldosas, la mujer en el centro (tecla M la muestra u oculta) y el bicho, que solo se oye (director_bicho.gd).

var lampara: OmniLight3D
var lampara_base := Vector3.ZERO
var mujer_visible := true
var director: Node
var balanceo_lampara := 0.006            ## m; el director lo aumenta cuando el bicho pasa cerca
var _bal_actual := 0.006
var parpadeo := 0.0                     ## 0..1: caída momentánea de la luz cuando el bicho roza la lámpara
var _col_mujer: CollisionShape3D


func _init():
	ruta_guia = "res://assets/taller/taller_guia.json"
	ruta_cascara = "res://assets/taller/taller_cascara.glb"
	script_sonido = "res://scripts/sonido_taller.gd"
	script_pruebas = "res://pruebas/pruebas_taller.gd"
	nombre_escena = "TALLER"


func _configurar_escritura() -> void:
	var mp: Array = g["mujer"]["pos"]
	var lp: Array = g["lampara"]
	lampara_base = Vector3(lp[0], lp[1], lp[2])
	var cabeza := Vector3(mp[0], 1.62, mp[2])
	escultura.grupos_render["sala"]["fragmentos"] = 380
	escultura.grupos_render["lampara"] = {"fragmentos": 0, "sin_sombra": true, "shader": {"balanceo": balanceo_lampara, "balanceo_pivote": 3.2,
		"balanceo_largo": 1.0, "balanceo_dir": Vector3(1.0, 0.0, 0.35), "balanceo_frec": 0.9,
		"balanceo_k_xz": 0.0, "balanceo_k_y": 0.0, "balanceo_peso": 1.0}}   # rígida: péndulo, no gelatina
	escultura.aire = {"n": 1400, "centro": Vector3(0, 1.1, -0.3), "radio": Vector3(2.9, 1.1, 2.9)}   # más denso cerca del suelo
	escultura.oniricas = [
		{"g": "taller", "n": 22, "centro": lampara_base + Vector3(0, -0.4, 0), "radio": Vector3(0.6, 0.4, 0.6), "alto": 0.036},
		{"g": "sueno", "n": 22, "centro": cabeza + Vector3(0, 0.35, 0), "radio": Vector3(0.4, 0.3, 0.4), "alto": 0.034},
		{"g": "silla_idiomas", "n": 24, "centro": Vector3(-0.95, 1.1, 1.3), "radio": Vector3(0.4, 0.4, 0.4), "alto": 0.036},
		{"g": "libro", "n": 12, "centro": Vector3(-1.25, 1.2, 0.45), "radio": Vector3(0.3, 0.3, 0.3), "alto": 0.032},
		{"g": "idiomas_silla", "n": 12, "centro": Vector3(-0.95, 1.15, 1.3), "radio": Vector3(0.45, 0.45, 0.45), "alto": 0.036},
		{"g": "idiomas_sueno", "n": 10, "centro": cabeza + Vector3(0, 0.4, 0), "radio": Vector3(0.45, 0.35, 0.45), "alto": 0.04},
	]


func _cascara():
	super._cascara()
	# baldosas trazadas a mano, como en el boceto (la cáscara es una sola malla: las juntas solo cuentan en el suelo)
	mat_papel.set_shader_parameter("fuerza_juntas", 0.3)
	mat_papel.set_shader_parameter("baldosa", 0.45)
	mat_papel.set_shader_parameter("radio_juntas", 6.0)
	mat_papel.set_shader_parameter("tono_sombra", Vector3(0.76, 0.7, 0.61))   # guarida: penumbra sepia, el sol y la lámpara contrastan


func _extras() -> void:
	lampara = OmniLight3D.new()
	lampara.name = "Lampara"
	lampara.light_color = Color(1.0, 0.86, 0.62)
	# halo ámbar más intenso cerca y rincones en sombra sepia (donde se esconde lo que se oye)
	lampara.light_energy = 1.3
	lampara.omni_range = 4.3
	lampara.omni_attenuation = 1.8
	lampara.shadow_enabled = true
	lampara.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID
	lampara.shadow_blur = 1.5
	lampara.light_volumetric_fog_energy = 2.0
	lampara.position = lampara_base + Vector3(0, -0.08, 0)
	add_child(lampara)
	# halo de la bombilla: disco aditivo muy suave (la luz encendida del boceto)
	var halo := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.9, 0.9)
	halo.mesh = q
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/halo_lampara.gdshader")
	halo.material_override = m
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	halo.name = "Halo"
	lampara.add_child(halo)
	# la bombilla: un punto ámbar sin sombra, el foco de luz del boceto
	var bombilla := MeshInstance3D.new()
	var esf := SphereMesh.new()
	esf.radius = 0.025
	esf.height = 0.05
	bombilla.mesh = esf
	var mb := StandardMaterial3D.new()
	mb.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mb.albedo_color = Color(1.0, 0.9, 0.68)
	bombilla.material_override = mb
	bombilla.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bombilla.name = "Bombilla"
	lampara.add_child(bombilla)
	if args.has("sin_mujer"):
		alternar_mujer()


func _colisiones():
	var cuerpo := StaticBody3D.new()
	cuerpo.name = "Colisiones"
	add_child(cuerpo)
	var sala: Dictionary = g["sala"]
	var x0: float = sala["x"][0]; var x1: float = sala["x"][1]
	var z0: float = sala["z"][0]; var z1: float = sala["z"][1]
	var cajas := [
		[Vector3(0, -0.5, 0), Vector3(10, 1, 10)],
		[Vector3(x0 - 0.1, 1.6, (z0 + z1) / 2), Vector3(0.2, 3.2, z1 - z0)],
		[Vector3(x1 + 0.1, 1.6, (z0 + z1) / 2), Vector3(0.2, 3.2, z1 - z0)],
		[Vector3(0, 1.6, z0 - 0.1), Vector3(x1 - x0, 3.2, 0.2)],
		[Vector3(0, 1.6, z1 + 0.1), Vector3(x1 - x0, 3.2, 0.2)],
	]
	for o in g["obstaculos"]:
		cajas.append([Vector3(o[0][0], o[0][1], o[0][2]), Vector3(o[1][0], o[1][1], o[1][2])])
	for c in cajas:
		var cs := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = c[1]
		cs.shape = b
		cs.position = c[0]
		cuerpo.add_child(cs)
	var mp: Array = g["mujer"]["pos"]
	_col_mujer = CollisionShape3D.new()
	var bm := BoxShape3D.new()
	bm.size = Vector3(0.55, 1.7, 0.5)
	_col_mujer.shape = bm
	_col_mujer.position = Vector3(mp[0], 0.85, mp[2])
	cuerpo.add_child(_col_mujer)


func alternar_mujer() -> void:
	mujer_visible = not mujer_visible
	for rg in escultura.instancias:
		if String(rg).begins_with("mujer"):
			escultura.instancias[rg].visible = mujer_visible
	for n in escultura.get_children():
		if n.name.begins_with("Sombra_mujer") or n.name == "Trazos":
			n.visible = mujer_visible
	if _col_mujer:
		_col_mujer.disabled = not mujer_visible


func _unhandled_input(event):
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_M:
		alternar_mujer()


func _process(delta):
	super._process(delta)
	if get_tree().paused:
		return
	# la lámpara se mece con el mismo vaivén que sus palabras (fórmula del shader) y la luz la sigue
	_bal_actual += (balanceo_lampara - _bal_actual) * (1.0 - exp(-delta / 1.5))
	balanceo_lampara = move_toward(balanceo_lampara, 0.006, delta * 0.004)
	for rg in ["lampara"]:
		if escultura.instancias.has(rg):
			(escultura.instancias[rg].material_override as ShaderMaterial).set_shader_parameter("balanceo", _bal_actual)
	# misma fórmula que el shader con la lámpara rígida (k_xz = k_y = 0, peso lineal)
	var b := lampara_base + Vector3(0, -0.08, 0)
	var w := clampf((3.2 - b.y) / 1.0, 0.0, 1.0)
	var fb := _t_anim * 0.9
	var bd := Vector3(1.0, 0.0, 0.35)
	var perp := bd.normalized().cross(Vector3.UP).normalized()
	lampara.position = b + bd * _bal_actual * w * (sin(fb) + 0.35 * sin(fb * 2.3 + 1.7)) + perp * _bal_actual * w * 0.3 * sin(fb + 1.6)
	parpadeo = move_toward(parpadeo, 0.0, delta * 0.6)
	lampara.light_energy = (1.3 - 1.3 * parpadeo) + 0.04 * sin(_t_anim * 13.0) * sin(_t_anim * 3.1)
