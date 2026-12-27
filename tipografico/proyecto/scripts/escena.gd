extends Node3D
## Escena de prueba de la silla tipográfica.
## - Construye la escultura, coloca al jugador mirando la silla y crea colisiones invisibles
##   (suelo, silla, límite circular amplio).
## - Variantes visuales (0 original, 1 caligráfica, 2 etérea, 3 evaporación, 4 reconstrucción lenta) y
##   paletas (sepia, negro, azul) intercambiables en caliente: nunca se toca la posición ni la mirada.
## - Controles libres por variante: densidad, tamaño, transparencia, velocidad de dispersión,
##   regeneración y desprendimiento. Se recuerdan en user:// y se pueden guardar como favoritos.
## Teclas: 0-4 variante · P paleta siguiente · F1/F2/F3 paleta directa · Tab panel de estética
##         F5 guardar favorito · F6 siguiente favorito · Esc pausa
## Argumentos tras `--`: --ventana --densidad=baja|media|alta --caligrafia=pluma|fuente --render=tinta|recorte
##   --variante=0..4 --paleta=0..2 --intensidad=1.0 --sin_memoria
##   y modos de prueba: --captura --comparativa --benchmark --clip --prueba_controles --variantes --dir=<carpeta>

signal estado_cambiado

@onready var jugador: CharacterBody3D = $Player
@onready var escultura: Node3D = $Escultura
@onready var menu: Control = $UI/MenuPausa
@onready var luz: DirectionalLight3D = $Sol
@onready var entorno: Environment = $WorldEnvironment.environment
@onready var mat_suelo: ShaderMaterial = ($Suelo as MeshInstance3D).mesh.surface_get_material(0)

const CENTRO_SILLA := Vector3(0.0, 0.48, 0.02)
const CONFIG := "user://tipografico_estetica.cfg"

var args := {}
var animacion_pausada := false
var velocidad_anim := 1.0
var cercania := 0.0
var _t_anim := 0.0
var _t_frag := 0.0
var info_escultura := {}
var ruta_config := CONFIG

var variante := 0
var paleta := 0
var ajustes: Array = []                 ## un diccionario de controles por variante
var favoritos: Array = []
var _fav_actual := -1
var _shader := {}                       ## uniforms vigentes (se reaplican tras reconstruir)
var _reconstruir_en := -1.0
var _guardar_en := -1.0
var ms_ultima_reconstruccion := 0
var prueba := false
var hud: Label
var rotulo: VBoxContainer               ## rótulo fijo arriba: estilo, paleta y teclas (H lo oculta)
var _rotulo_titulo: Label
var _rotulo_ayuda: Label
var rotulo_visible := true
var panel: Control
var _hud_t := 0.0

var intensidad: float:
	get: return float(ajustes[variante]["desprendimiento"])


func _ready():
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	prueba = args.has("captura") or args.has("benchmark") or args.has("clip") or args.has("prueba_controles") \
			or args.has("comparativa") or args.has("variantes")
	if args.has("ventana") or prueba:
		get_window().mode = Window.MODE_WINDOWED
		get_window().size = Vector2i(1280, 720)
		get_window().move_to_center()
	for v in Estilos.VARIANTES:
		ajustes.append((v["ajustes"] as Dictionary).duplicate())
	escultura.densidad = "baja"   # baja = versión artística preferida (porosa, palabras legibles)
	escultura.caligrafia = "pluma"
	escultura.render = "tinta"
	if not prueba and not args.has("sin_memoria"):
		_cargar_config()
	else:
		ruta_config = "user://tipografico_estetica_pruebas.cfg"
	escultura.densidad = args.get("densidad", escultura.densidad)
	escultura.caligrafia = args.get("caligrafia", escultura.caligrafia)
	escultura.render = args.get("render", escultura.render)
	variante = clampi(int(args.get("variante", variante)), 0, Estilos.VARIANTES.size() - 1)
	paleta = clampi(int(args.get("paleta", paleta)), 0, Estilos.PALETAS.size() - 1)
	if args.has("intensidad"):
		ajustes[variante]["desprendimiento"] = float(args["intensidad"])
	luz.look_at_from_position(Vector3(-2.0, 3.5, -2.0), Vector3(-2.0, 3.5, -2.0) + Vector3(0.5, -0.72, 0.48))
	_crear_ui()
	_aplicar_paleta()
	_preparar_variante()
	reconstruir()
	_actualizar_rotulo()
	_colisiones()
	jugador.global_position = Vector3(0.45, 0.0, 2.45)
	jugador.mirar_hacia(CENTRO_SILLA + Vector3(0, 0.1, 0))
	jugador.pausa_solicitada.connect(_alternar_pausa)
	menu.jugador = jugador
	menu.escena = self
	menu.continuar.connect(_alternar_pausa)
	menu.ajuste.connect(_ajuste)
	menu.hide()
	print("TIPOGRAFICO_LISTO renderer=%s gpu=%s variante=%d paleta=%d" % [Utilidades.renderer(),
		RenderingServer.get_video_adapter_name(), variante, paleta])
	if prueba:
		var c = load("res://pruebas/controlador_pruebas.gd").new()
		c.name = "ControladorPruebas"
		add_child(c)
		c.iniciar(self, args)


# ------------------------------------------------------------------ variantes, paletas y controles
func cambiar_variante(i: int) -> void:
	i = clampi(i, 0, Estilos.VARIANTES.size() - 1)
	if i == variante:
		_mostrar_hud()
		return
	variante = i
	_preparar_variante()
	reconstruir()
	_mostrar_hud()
	_cambio()


func cambiar_paleta(i: int) -> void:
	paleta = posmod(i, Estilos.PALETAS.size())
	_aplicar_paleta()
	_mostrar_hud()
	_cambio()


func ajustar(nombre: String, valor: float) -> void:
	ajustes[variante][nombre] = valor
	match nombre:
		"densidad":
			escultura.factor_densidad = valor
			_reconstruir_en = 0.3
		"tamano":
			escultura.factor_tamano = valor
			_reconstruir_en = 0.3
		_:
			_aplicar_controles_shader()
	_cambio()


func restablecer_variante() -> void:
	ajustes[variante] = (Estilos.VARIANTES[variante]["ajustes"] as Dictionary).duplicate()
	_preparar_variante()
	reconstruir()
	_cambio()


## Carga en la escultura la disposición, los factores y los uniforms de la variante activa (sin construir).
func _preparar_variante() -> void:
	var v: Dictionary = Estilos.VARIANTES[variante]
	escultura.estilo = v["disposicion"]
	escultura.factor_densidad = ajustes[variante]["densidad"]
	escultura.factor_tamano = ajustes[variante]["tamano"]
	var tinta_actual = _shader.get("tinta")
	_shader = Estilos.SHADER_BASE.duplicate()
	for k in v["shader"]:
		_shader[k] = v["shader"][k]
	_shader["viento"] = ((v["disposicion"] as Dictionary).get("viento", Vector3(0.62, 0.5, -0.28)) as Vector3).normalized()
	if tinta_actual != null:
		_shader["tinta"] = tinta_actual


func _aplicar_controles_shader() -> void:
	var a: Dictionary = ajustes[variante]
	_shader["opacidad"] = 1.0 - float(a["transparencia"])
	_shader["vel_dispersion"] = float(a["dispersion"])
	_shader["vel_regeneracion"] = float(a["regeneracion"])
	_shader["intensidad"] = float(a["desprendimiento"])
	for k in ["opacidad", "vel_dispersion", "vel_regeneracion", "intensidad"]:
		escultura.parametro(k, _shader[k])


func _aplicar_paleta() -> void:
	var p: Dictionary = Estilos.PALETAS[paleta]
	var papel: Vector3 = p["papel"]
	entorno.background_color = Color(papel.x, papel.y, papel.z)
	RenderingServer.set_default_clear_color(Color(papel.x, papel.y, papel.z))
	mat_suelo.set_shader_parameter("papel", papel)
	mat_suelo.set_shader_parameter("tinta", p["juntas"])
	mat_suelo.set_shader_parameter("tono_sombra", p["sombra"])
	var t: Vector3 = p["tinta"]
	_shader["tinta"] = Vector4(t.x, t.y, t.z, 1.0)
	escultura.parametro("tinta", _shader["tinta"])


func reconstruir():
	var t0 := Time.get_ticks_msec()
	escultura.construir()
	info_escultura = escultura.info.duplicate()
	info_escultura["variante"] = Estilos.VARIANTES[variante]["clave"]
	escultura.parametro("dir_luz", luz.global_transform.basis.z)   # hacia la luz
	if not _shader.has("tinta"):
		var t: Vector3 = Estilos.PALETAS[paleta]["tinta"]
		_shader["tinta"] = Vector4(t.x, t.y, t.z, 1.0)
	for k in _shader:
		escultura.parametro(k, _shader[k])
	_aplicar_controles_shader()
	escultura.parametro("tiempo_anim", _t_anim)
	escultura.parametro("tiempo_frag", _t_frag)
	escultura.parametro("cercania", cercania)
	ms_ultima_reconstruccion = Time.get_ticks_msec() - t0
	_reconstruir_en = -1.0


func descripcion() -> String:
	return "%s · %s — %s" % [Estilos.VARIANTES[variante]["tecla"], Estilos.VARIANTES[variante]["nombre"],
		Estilos.PALETAS[paleta]["nombre"]]


# ------------------------------------------------------------------ favoritos y memoria
func estado() -> Dictionary:
	return {"variante": variante, "paleta": paleta, "ajustes": (ajustes[variante] as Dictionary).duplicate(),
		"densidad": escultura.densidad, "caligrafia": escultura.caligrafia, "render": escultura.render}


func aplicar_estado(e: Dictionary) -> void:
	variante = clampi(int(e.get("variante", 0)), 0, Estilos.VARIANTES.size() - 1)
	paleta = clampi(int(e.get("paleta", 0)), 0, Estilos.PALETAS.size() - 1)
	var a: Dictionary = (Estilos.VARIANTES[variante]["ajustes"] as Dictionary).duplicate()
	var guardados: Dictionary = e.get("ajustes", {})
	for k in guardados:
		a[k] = float(guardados[k])
	ajustes[variante] = a
	escultura.densidad = e.get("densidad", escultura.densidad)
	escultura.caligrafia = e.get("caligrafia", escultura.caligrafia)
	escultura.render = e.get("render", escultura.render)
	_aplicar_paleta()
	_preparar_variante()
	reconstruir()
	_mostrar_hud()
	_cambio()


func guardar_favorito() -> String:
	var e := estado()
	e["nombre"] = "%d. %s · %s" % [favoritos.size() + 1, Estilos.VARIANTES[variante]["nombre"], Estilos.PALETAS[paleta]["nombre"]]
	favoritos.append(e)
	_fav_actual = favoritos.size() - 1
	guardar_config()
	_mostrar_hud("Guardado: " + e["nombre"])
	estado_cambiado.emit()
	return e["nombre"]


func cargar_favorito(i: int) -> void:
	if favoritos.is_empty():
		_mostrar_hud("No hay favoritos guardados (F5 guarda el actual)")
		return
	_fav_actual = posmod(i, favoritos.size())
	aplicar_estado(favoritos[_fav_actual])
	_mostrar_hud("Favorito " + str(favoritos[_fav_actual]["nombre"]))


func borrar_favorito(i: int) -> void:
	if i >= 0 and i < favoritos.size():
		favoritos.remove_at(i)
		_fav_actual = -1
		guardar_config()
		estado_cambiado.emit()


func _cambio() -> void:
	_guardar_en = 1.0
	estado_cambiado.emit()


func guardar_config() -> void:
	var cf := ConfigFile.new()
	cf.set_value("ultimo", "estado", estado())
	cf.set_value("ultimo", "ajustes_por_variante", ajustes)
	cf.set_value("favoritos", "lista", favoritos)
	cf.set_value("interfaz", "rotulo_visible", rotulo_visible)
	cf.save(ruta_config)


func _cargar_config() -> void:
	var cf := ConfigFile.new()
	if cf.load(ruta_config) != OK:
		return
	var por_var: Array = cf.get_value("ultimo", "ajustes_por_variante", [])
	for i in mini(por_var.size(), ajustes.size()):
		for k in por_var[i]:
			ajustes[i][k] = float(por_var[i][k])
	var e: Dictionary = cf.get_value("ultimo", "estado", {})
	variante = clampi(int(e.get("variante", 0)), 0, Estilos.VARIANTES.size() - 1)
	paleta = clampi(int(e.get("paleta", 0)), 0, Estilos.PALETAS.size() - 1)
	escultura.densidad = e.get("densidad", escultura.densidad)
	escultura.caligrafia = e.get("caligrafia", escultura.caligrafia)
	escultura.render = e.get("render", escultura.render)
	favoritos = cf.get_value("favoritos", "lista", [])
	rotulo_visible = cf.get_value("interfaz", "rotulo_visible", true)


# ------------------------------------------------------------------ interfaz
func _crear_ui() -> void:
	hud = Label.new()
	hud.anchor_top = 1.0; hud.anchor_bottom = 1.0
	hud.offset_top = -52; hud.offset_left = 24
	hud.add_theme_font_size_override("font_size", 18)
	hud.add_theme_color_override("font_outline_color", Color(1, 1, 1, 0.7))
	hud.add_theme_constant_override("outline_size", 4)
	hud.modulate.a = 0.0
	$UI.add_child(hud)
	rotulo = VBoxContainer.new()
	rotulo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	rotulo.anchor_left = 0.0; rotulo.anchor_right = 1.0
	rotulo.offset_left = 0; offset_right_cero(rotulo)
	rotulo.offset_top = 12
	rotulo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rotulo.add_theme_constant_override("separation", 2)
	_rotulo_titulo = Label.new()
	_rotulo_titulo.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_rotulo_titulo.add_theme_font_size_override("font_size", 22)
	_rotulo_ayuda = Label.new()
	_rotulo_ayuda.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_rotulo_ayuda.add_theme_font_size_override("font_size", 14)
	_rotulo_ayuda.text = "Estilo: 0 original · 1 caligráfica · 2 etérea · 3 evaporación · 4 reconstrucción     Color: P (o F1 F2 F3)     Tab ajustes · F5 guardar · F6 favoritos · H ocultar"
	for l in [_rotulo_titulo, _rotulo_ayuda]:
		l.add_theme_color_override("font_outline_color", Color(1, 1, 1, 0.85))
		l.add_theme_constant_override("outline_size", 5)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		rotulo.add_child(l)
	$UI.add_child(rotulo)
	panel = preload("res://scripts/panel_estetica.gd").new()
	panel.escena = self
	$UI.add_child(panel)
	panel.hide()


func offset_right_cero(c: Control) -> void:
	c.offset_right = 0


func _actualizar_rotulo() -> void:
	if rotulo == null:
		return
	rotulo.visible = rotulo_visible and (not prueba or args.has("con_rotulo")) and not get_tree().paused
	_rotulo_titulo.text = "%s   ·   %s" % [Estilos.VARIANTES[variante]["nombre"], Estilos.PALETAS[paleta]["nombre"]]
	var t: Vector3 = Estilos.PALETAS[paleta]["tinta"]
	_rotulo_titulo.add_theme_color_override("font_color", Color(t.x, t.y, t.z))
	_rotulo_ayuda.add_theme_color_override("font_color", Color(t.x, t.y, t.z, 0.8))


func _mostrar_hud(texto := "") -> void:
	_actualizar_rotulo()
	if hud == null or (texto == "" and rotulo.visible):
		return                       # el rótulo de arriba ya lo dice; abajo solo avisos (guardado, favoritos)
	hud.text = texto if texto != "" else descripcion()
	var t: Vector3 = Estilos.PALETAS[paleta]["tinta"]
	hud.add_theme_color_override("font_color", Color(t.x, t.y, t.z))
	_hud_t = 2.6


func alternar_panel() -> void:
	if get_tree().paused:
		return
	panel.visible = not panel.visible
	jugador.captura_bloqueada = panel.visible
	if panel.visible:
		panel.sincronizar()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _input(event):
	if get_tree().paused or (prueba and not args.has("variantes")):
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		var num := -1
		if k >= KEY_0 and k <= KEY_4:
			num = k - KEY_0
		elif k >= KEY_KP_0 and k <= KEY_KP_4:
			num = k - KEY_KP_0
		if num >= 0:
			cambiar_variante(num)
		elif k == KEY_P:
			cambiar_paleta(paleta + 1)
		elif k >= KEY_F1 and k <= KEY_F3:
			cambiar_paleta(k - KEY_F1)
		elif k == KEY_TAB:
			alternar_panel()
		elif k == KEY_F5:
			guardar_favorito()
		elif k == KEY_F6:
			cargar_favorito(_fav_actual + 1)
		elif k == KEY_H:
			rotulo_visible = not rotulo_visible
			_actualizar_rotulo()
			_cambio()
		else:
			return
		get_viewport().set_input_as_handled()
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_DPAD_RIGHT: cambiar_variante(posmod(variante + 1, Estilos.VARIANTES.size()))
			JOY_BUTTON_DPAD_LEFT: cambiar_variante(posmod(variante - 1, Estilos.VARIANTES.size()))
			JOY_BUTTON_DPAD_UP: cambiar_paleta(paleta + 1)
			JOY_BUTTON_DPAD_DOWN: cambiar_paleta(paleta - 1)


# ------------------------------------------------------------------ mundo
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


## Avanza los relojes de la animación (también lo usan las pruebas con paso fijo).
func avanzar_reloj(delta: float) -> void:
	if not animacion_pausada:
		_t_anim += delta * velocidad_anim
		_t_frag += delta * velocidad_anim * float(ajustes[variante]["dispersion"])
	var d := Vector2(jugador.global_position.x - CENTRO_SILLA.x, jugador.global_position.z - CENTRO_SILLA.z).length()
	var objetivo := 1.0 - smoothstep(0.9, 2.3, d)
	cercania += (objetivo - cercania) * (1.0 - exp(-delta / 1.3))
	escultura.parametro("tiempo_anim", _t_anim)
	escultura.parametro("tiempo_frag", _t_frag)
	escultura.parametro("cercania", cercania)


func _process(delta):
	if _hud_t > 0.0:
		_hud_t -= delta
		hud.modulate.a = clamp(_hud_t / 0.8, 0.0, 1.0)
	if _guardar_en > 0.0:
		_guardar_en -= delta
		if _guardar_en <= 0.0:
			guardar_config()
	if get_tree().paused:
		return
	if _reconstruir_en > 0.0:
		_reconstruir_en -= delta
		if _reconstruir_en <= 0.0:
			reconstruir()
	avanzar_reloj(delta)


func _ajuste(nombre: String, valor):
	match nombre:
		"intensidad":
			ajustar("desprendimiento", valor)
		"pausar_animacion":
			animacion_pausada = valor
		"densidad", "caligrafia", "render":
			escultura.set(nombre, valor)
			reconstruir()
			_cambio()


func _alternar_pausa():
	var p := not get_tree().paused
	if p and panel.visible:
		panel.hide()
		jugador.captura_bloqueada = false
	get_tree().paused = p
	_actualizar_rotulo()
	if p:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		menu.abrir()
	else:
		menu.hide()
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		jugador.guardar_config()
		guardar_config()
