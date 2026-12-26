extends Node
## Pruebas automaticas sobre la escena REAL (no sustituye a probar con manos y auriculares).
##   --captura            capturas 1280x720 de primera persona en ../pruebas/capturas
##   --benchmark          mide FPS girando 360 y caminando (vsync desactivado)
##   --prueba=<politica>  mesa | giro_inmediato | giro_tarde | techo | nada | aleatorio | reinicio
##                        simula la mirada, comprueba que la secuencia llega a exploracion libre,
##                        que el libro no desaparece en vista y hace 3 recorridos de colision.

var lab: Node3D
var jugador: CharacterBody3D
var director: Node
var args := {}
var salida := ""
var t := 0.0
var resultado := {}
var _reiniciado := false
var _politica := ""
var _primer_sonido_t := -1.0
var _ultimo_sonido_pos := Vector3.ZERO
var _yaw_obj := 0.0
var _pitch_obj := 0.0
var _fase := "secuencia"
var _recorridos := []
var _rec_idx := 0
var _rec_t := 0.0
var _max_pos_err := 0.0
var _viol := []


func iniciar(p_lab, p_args):
	args = p_args
	salida = ProjectSettings.globalize_path("res://").path_join("../pruebas")
	DirAccess.make_dir_recursive_absolute(salida.path_join(str(args.get("dir", "capturas"))))
	DirAccess.make_dir_recursive_absolute(salida.path_join("logs"))
	_enlazar(p_lab)
	# sobrevivir a reload_current_scene
	call_deferred("_reparentar")
	if args.has("captura"):
		_capturas()
	elif args.has("benchmark"):
		_benchmark()
	elif args.has("prueba_controles"):
		_prueba_controles()
	elif args.has("prueba_audio"):
		_prueba_audio()
	elif args.has("prueba"):
		_politica = str(args["prueba"])
		Engine.time_scale = float(args.get("escala", "4"))
		jugador.control_externo = true
		resultado = {"politica": _politica, "eventos": [], "fallos": []}


func _reparentar():
	var raiz := get_tree().root
	if get_parent() != raiz:
		get_parent().remove_child(self)
		raiz.add_child(self)


func _enlazar(p_lab):
	lab = p_lab
	jugador = lab.get_node("Player")
	director = lab.get_node("Director")
	director.evento.connect(_on_evento)


func _on_evento(nombre, datos):
	if nombre == "sonido" and _primer_sonido_t < 0.0:
		_primer_sonido_t = t
	if nombre == "sonido":
		_ultimo_sonido_pos = datos["pos"]


# --- utilidades de mirada ----------------------------------------------------

func _mirar_a(p: Vector3, inmediato := false):
	var cam: Camera3D = jugador.camera
	var d: Vector3 = (p - cam.global_position).normalized()
	_yaw_obj = atan2(-d.x, -d.z)
	_pitch_obj = asin(clamp(d.y, -1.0, 1.0))
	if inmediato:
		jugador.fijar_mirada(_yaw_obj, _pitch_obj, true)


func _girar_hacia_objetivo(delta, grados_s := 200.0):
	var y: float = jugador._yaw_obj
	var p: float = jugador._pitch_obj
	var dy := wrapf(_yaw_obj - y, -PI, PI)
	var dp := _pitch_obj - p
	var paso: float = deg_to_rad(grados_s) * delta
	y += clamp(dy, -paso, paso)
	p += clamp(dp, -paso, paso)
	jugador.fijar_mirada(y, p, false)


# --- Capturas -----------------------------------------------------------------

func _shot(nombre: String):
	for i in 3:
		await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	var ruta := salida.path_join("%s/%s.png" % [str(args.get("dir", "capturas")), nombre])
	img.save_png(ruta)
	# fraccion de pixeles casi negros (luminancia < 0.06)
	var peq := img.duplicate()
	peq.resize(160, 90, Image.INTERPOLATE_BILINEAR)
	var oscuros := 0
	for yy in 90:
		for xx in 160:
			var c: Color = peq.get_pixel(xx, yy)
			if c.r * 0.3 + c.g * 0.59 + c.b * 0.11 < 0.06:
				oscuros += 1
	var frac := float(oscuros) / (160 * 90)
	print("CAPTURA %s %dx%d oscuro=%.0f%%" % [ruta, img.get_width(), img.get_height(), frac * 100])
	resultado[nombre] = snapped(frac, 0.01)


func _esperar(seg: float):
	await get_tree().create_timer(seg).timeout


func _capturas():
	director.set_process(false)
	jugador.control_externo = true
	jugador.suavizado = 0.0
	await _esperar(2.2)
	var m = director.m
	# 1. Libro en la mesa (posicion y mirada iniciales)
	_mirar_a(lab.get_node("Libro").global_position, true)
	await _esperar(0.6)
	await _shot("01_libro_en_mesa")
	# 1b. detalle del libro (camara acercada solo para documentar la textura)
	var pl := jugador.global_position
	jugador.global_position = Vector3(0.0, 0, -1.25)
	_mirar_a(lab.get_node("Libro").global_position, true)
	await _esperar(0.4)
	await _shot("01b_libro_detalle")
	jugador.global_position = pl
	# 2. Patas en el borde bajo la prensa (vistas desde el punto de inicio, como en juego)
	var pa: Node3D = m["M_PatasPrensaA"]
	var patas: Node3D = lab.get_node("Patas")
	patas.global_transform = pa.global_transform
	patas.visible = true
	var ap: AnimationPlayer = patas.find_child("AnimationPlayer", true, false)
	ap.play(ap.get_animation_list()[0]); ap.seek(0.3, true); ap.pause()
	_mirar_a(director.punto_visible("M_PatasPrensaA") + Vector3(0.0, 0.05, 0.0), true)
	await _esperar(0.6)
	await _shot("02_patas_bajo_prensa")
	# 2b. mas cerca (tras desbloquear movimiento)
	var p0 := jugador.global_position
	jugador.global_position = Vector3(0.55, 0, -0.35)
	_mirar_a(director.punto_visible("M_PatasPrensaA"), true)
	await _esperar(0.6)
	await _shot("02b_patas_cerca")
	patas.visible = false
	jugador.global_position = p0
	# 3. Cola cerca de la tuberia
	var ca: Node3D = m["M_ColaTuboA"]
	var cola: Node3D = lab.get_node("Cola")
	cola.global_transform = ca.global_transform
	cola.visible = true
	var ac: AnimationPlayer = cola.find_child("AnimationPlayer", true, false)
	ac.play(ac.get_animation_list()[0]); ac.seek(0.2, true); ac.pause()
	jugador.global_position = Vector3(-1.2, 0, 0.9)
	_mirar_a(ca.global_position + ca.global_transform.basis.x * 0.25 + Vector3(0, 0.15, 0), true)
	await _esperar(0.6)
	await _shot("03_cola_tuberia")
	cola.visible = false
	jugador.global_position = p0
	# 4. Capullo en el techo
	var cap: Node3D = lab.get_node("Capullo")
	cap.visible = true
	var acap: AnimationPlayer = cap.find_child("AnimationPlayer", true, false)
	if acap:
		acap.play(acap.get_animation_list()[0])
	_mirar_a(cap.global_position + Vector3(0, -0.33, 0), true)
	await _esperar(0.8)
	await _shot("04_capullo_techo")
	# Vistas adicionales para comparar con la referencia 01/02
	var vistas := [
		["05_prensa_rodillo", Vector3(0, 0, -0.75), Vector3(1.9, 1.4, -0.6)],
		["06_volante", Vector3(0, 0, -0.75), Vector3(2.2, 1.0, 0.8)],
		["07_cajonera_alta", Vector3(0, 0, -0.75), Vector3(-2.5, 1.2, -0.4)],
		["08_detras_cajon_tubos", Vector3(0, 0, -0.75), Vector3(-1.2, 0.7, 2.2)],
		["09_suelo_rastro", Vector3(0, 0, -0.75), Vector3(1.2, 0.0, -0.2)],
		["10_lampara_apagada", Vector3(0, 0, -0.75), Vector3(0.35, 2.0, -2.0)],
		["11_banco_sin_libro", Vector3(0, 0, -0.75), Vector3(0.0, 0.94, -1.95)],
	]
	for v in vistas:
		if v[0] == "11_banco_sin_libro":
			lab.get_node("Libro").visible = false
			var rl = lab.find_child("RastroLibro", true, false)
			if rl:
				rl.visible = true
		jugador.global_position = v[1]
		_mirar_a(v[2], true)
		await _esperar(0.5)
		await _shot(v[0])
	# Haz sin volumetria/halo para documentar la diferencia
	_guardar_json("capturas_oscuridad.json", resultado)
	print("CAPTURAS_OK")
	get_tree().quit(0)


# --- Benchmark ----------------------------------------------------------------

func _benchmark():
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	director.set_process(true)
	jugador.control_externo = true
	jugador.suavizado = 0.0
	await _esperar(2.0)
	var muestras := []
	var dur := 12.0
	var tt := 0.0
	while tt < dur:
		var dt := get_process_delta_time()
		tt += dt
		jugador.fijar_mirada(tt / dur * TAU, deg_to_rad(-20.0 + 25.0 * sin(tt)), true)
		muestras.append(dt)
		await get_tree().process_frame
	jugador.desbloquear_movimiento(0.1)
	jugador.entrada_externa = Vector2(0, 1)
	tt = 0.0
	while tt < 5.0:
		var dt := get_process_delta_time()
		tt += dt
		jugador.fijar_mirada(PI * 0.75 + tt * 0.3, -0.2, true)
		muestras.append(dt)
		await get_tree().process_frame
	jugador.entrada_externa = Vector2.ZERO
	muestras.sort()
	var suma := 0.0
	for s in muestras:
		suma += s
	var media := suma / muestras.size()
	var p99: float = muestras[int(muestras.size() * 0.99) - 1]
	var r := {
		"gpu": RenderingServer.get_video_adapter_name(),
		"gpu_fabricante": RenderingServer.get_video_adapter_vendor(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"cpu": OS.get_processor_name(),
		"nucleos": OS.get_processor_count(),
		"renderer": "gl_compatibility" if RenderingServer.get_rendering_device() == null else "forward_plus",
		"resolucion": str(get_viewport().get_visible_rect().size),
		"frames": muestras.size(),
		"fps_medio": snapped(1.0 / media, 0.1),
		"fps_p1_bajo": snapped(1.0 / p99, 0.1),
		"ms_medio": snapped(media * 1000.0, 0.01),
		"draw_calls_ultimo_frame": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"primitivas_ultimo_frame": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"vram_mb": snapped(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 1),
	}
	print("BENCHMARK ", JSON.stringify(r))
	_guardar_json("benchmark_%s.json" % str(r["renderer"]), r)
	get_tree().quit(0)


# --- Politicas de prueba de la secuencia ---------------------------------------

func _process(delta):
	if _politica == "" or lab == null or not is_instance_valid(lab):
		return
	t += delta
	if _fase == "secuencia":
		_aplicar_politica(delta)
		_vigilar()
		if _politica == "reinicio" and not _reiniciado and t > 20.0:
			_reiniciado = true
			resultado["reinicio_en"] = snapped(t, 0.1)
			print("PRUEBA reinicio de escena en t=%.1f" % t)
			get_tree().reload_current_scene()
			lab = null
			call_deferred("_tras_reinicio")
			return
		if director.desbloqueado and director.estado == director.E.LIBRE and director.t_estado > 3.0:
			resultado["desbloqueo_t"] = director.t_total
			_iniciar_recorridos()
		elif director.t_total > 110.0:
			resultado["fallos"].append("no se alcanzo exploracion libre en 110 s")
			_terminar()
	elif _fase == "recorridos":
		_recorrer(delta)


func _tras_reinicio():
	await get_tree().process_frame
	await get_tree().process_frame
	var nuevo = get_tree().current_scene
	_enlazar(nuevo)
	jugador.control_externo = true
	t = 0.0
	_primer_sonido_t = -1.0
	resultado["tras_reinicio_estado"] = director.NOMBRES[director.estado]


func _aplicar_politica(delta):
	var cam: Camera3D = jugador.camera
	var libro_p: Vector3 = lab.get_node("Libro").global_position
	match _politica:
		"mesa":
			_mirar_a(libro_p)
			if lab.get_node("Libro").visible == false:
				_mirar_a(Vector3(0, 0.94, -1.95))
		"giro_inmediato", "reinicio":
			if _primer_sonido_t >= 0.0:
				_mirar_a(_ultimo_sonido_pos)
			else:
				_mirar_a(libro_p)
		"giro_tarde":
			if _primer_sonido_t >= 0.0 and t - _primer_sonido_t > 4.0:
				_mirar_a(_ultimo_sonido_pos)
		"techo":
			_mirar_a(cam.global_position + Vector3(0.3, 2.0, 0.4))
		"nada":
			return
		"aleatorio":
			if randf() < delta * 0.7:
				_yaw_obj = randf_range(-PI, PI)
				_pitch_obj = randf_range(-0.8, 0.9)
	_girar_hacia_objetivo(delta, 220.0)


func _vigilar():
	# El libro nunca debe desaparecer (visible->oculto) mientras esta en vista, salvo arrastre.
	for r in director.registro:
		if r.get("_visto_por_prueba", false):
			continue
		r["_visto_por_prueba"] = true
		resultado["eventos"].append("%.1f %s %s" % [r["t"], r["estado"], r["evento"]])
		if r["evento"] == "libro_oculto_fuera_de_vista" and r["datos"].get("estaba_en_vista", false):
			resultado["fallos"].append("libro oculto estando en vista (t=%.1f)" % r["t"])


func _iniciar_recorridos():
	_fase = "recorridos"
	jugador.control_externo = true
	# tres recorridos: (yaw objetivo, segundos andando)
	_recorridos = [
		{"nombre": "hacia_banco", "yaw": 0.0, "seg": 4.0},
		{"nombre": "hacia_prensa", "yaw": -PI / 2, "seg": 5.0},
		{"nombre": "hacia_tubos_y_puerta", "yaw": PI * 0.8, "seg": 7.0},
	]
	_rec_idx = 0
	_rec_t = 0.0
	resultado["recorridos"] = []
	resultado["pos_inicio_recorridos"] = str(jugador.global_position)


func _recorrer(delta):
	if _rec_idx >= _recorridos.size():
		jugador.entrada_externa = Vector2.ZERO
		_terminar()
		return
	var r = _recorridos[_rec_idx]
	if _rec_t == 0.0:
		r["desde"] = jugador.global_position
		jugador.fijar_mirada(r["yaw"], 0.0, true)
	_rec_t += delta
	jugador.entrada_externa = Vector2(0, 1)
	var p := jugador.global_position
	# limites de sala (paredes interiores a +-3.0 x, +-2.6 z) menos radio 0.3
	if abs(p.x) > 2.75 or abs(p.z) > 2.35 or abs(p.y) > 0.01:
		_viol.append("%s fuera de limites %s" % [r["nombre"], str(p)])
	# dentro de mobiliario (AABB en coordenadas Godot)
	var muebles := {
		"banco": AABB(Vector3(-1.32, 0, -2.6), Vector3(2.64, 1, 1.0)),
		"prensa": AABB(Vector3(1.62, 0, -1.65), Vector3(1.4, 2.2, 2.0)),
		"cajonera": AABB(Vector3(-3.0, 0, -1.35), Vector3(0.52, 2.1, 1.85)),
		"cajonera_baja": AABB(Vector3(-1.52, 0, 2.12), Vector3(1.34, 1, 0.5)),
	}
	for k in muebles:
		if muebles[k].has_point(Vector3(p.x, 0.5, p.z)):
			_viol.append("%s dentro de %s %s" % [r["nombre"], k, str(p)])
	if _rec_t > r["seg"]:
		jugador.entrada_externa = Vector2.ZERO
		r["hasta"] = jugador.global_position
		r["distancia"] = snapped((r["hasta"] - r["desde"]).length(), 0.01)
		resultado["recorridos"].append({"nombre": r["nombre"], "desde": str(r["desde"]), "hasta": str(r["hasta"]), "distancia": r["distancia"]})
		_rec_idx += 1
		_rec_t = 0.0


func _terminar():
	_politica = ""
	Engine.time_scale = 1.0
	resultado["violaciones_colision"] = _viol.slice(0, 10)
	if _viol.size() > 0:
		resultado["fallos"].append("%d violaciones de colision/limites" % _viol.size())
	var anduvo := false
	for r in resultado.get("recorridos", []):
		if r["distancia"] > 0.5:
			anduvo = true
	if not anduvo:
		resultado["fallos"].append("el jugador no llego a desplazarse tras el desbloqueo")
	resultado["libro_en_mesa_al_final"] = director.libro_en_mesa
	resultado["capullo_visible_al_final"] = director.capullo_visible
	resultado["ok"] = resultado["fallos"].is_empty()
	_guardar_json("prueba_%s.json" % resultado["politica"], resultado)
	print("PRUEBA_RESULTADO %s ok=%s fallos=%s" % [resultado["politica"], resultado["ok"], str(resultado["fallos"])])
	get_tree().quit(0 if resultado["ok"] else 2)


func _guardar_json(nombre, datos):
	var f := FileAccess.open(salida.path_join("logs/" + nombre), FileAccess.WRITE)
	f.store_string(JSON.stringify(datos, "  "))
	f.close()


# --- Controles (eventos de entrada inyectados en el bucle real de Godot) ------

func _tecla(k: Key, pulsada: bool):
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = pulsada
	Input.parse_input_event(e)


func _prueba_controles():
	director.set_process(false)
	jugador.control_externo = false
	jugador.suavizado = 0.0
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var r := {"fallos": []}
	await _esperar(1.5)
	# a) raton: 100 px a la derecha -> yaw baja sensibilidad*100 grados
	var y0: float = jugador._yaw
	var mm := InputEventMouseMotion.new()
	mm.relative = Vector2(100, 0)
	Input.parse_input_event(mm)
	await _esperar(0.2)
	var giro := rad_to_deg(y0 - jugador._yaw)
	r["raton_100px_grados"] = snapped(giro, 0.01)
	r["raton_modo_capturado"] = Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if abs(giro - 100 * jugador.sensibilidad_raton) > 0.5:
		r["fallos"].append("giro de raton inesperado: %s" % giro)
	# b) sensibilidad configurable: doble sensibilidad -> doble giro
	var s0: float = jugador.sensibilidad_raton
	jugador.sensibilidad_raton = s0 * 2.0
	y0 = jugador._yaw
	Input.parse_input_event(mm)
	await _esperar(0.2)
	r["raton_100px_sensibilidad_x2_grados"] = snapped(rad_to_deg(y0 - jugador._yaw), 0.01)
	jugador.sensibilidad_raton = s0
	# c) limite de inclinacion
	var abajo := InputEventMouseMotion.new()
	abajo.relative = Vector2(0, 5000)
	Input.parse_input_event(abajo)
	await _esperar(0.2)
	r["pitch_tras_tirar_abajo"] = snapped(rad_to_deg(jugador._pitch), 0.1)
	var arriba := InputEventMouseMotion.new()
	arriba.relative = Vector2(0, -9000)
	Input.parse_input_event(arriba)
	await _esperar(0.2)
	r["pitch_tras_tirar_arriba"] = snapped(rad_to_deg(jugador._pitch), 0.1)
	jugador.fijar_mirada(0.0, 0.0, true)
	# d) traslacion bloqueada durante la intro (la mirada si funciona)
	var p0 := jugador.global_position
	_tecla(KEY_W, true)
	await _esperar(1.0)
	_tecla(KEY_W, false)
	r["W_bloqueado_desplazamiento_m"] = snapped((jugador.global_position - p0).length(), 0.001)
	if r["W_bloqueado_desplazamiento_m"] > 0.01:
		r["fallos"].append("se movio estando bloqueado")
	# e) desbloqueo con rampa suave: S (atras) 1.5 s, luego flechas
	jugador.desbloquear_movimiento(0.5)
	p0 = jugador.global_position
	_tecla(KEY_S, true)
	await _esperar(1.5)
	_tecla(KEY_S, false)
	r["S_desbloqueado_desplazamiento_m"] = snapped((jugador.global_position - p0).length(), 0.01)
	if r["S_desbloqueado_desplazamiento_m"] < 0.5:
		r["fallos"].append("no se mueve tras desbloquear")
	p0 = jugador.global_position
	_tecla(KEY_LEFT, true)
	await _esperar(1.0)
	_tecla(KEY_LEFT, false)
	r["flecha_izq_desplazamiento_m"] = snapped((jugador.global_position - p0).length(), 0.01)
	r["flecha_izq_hacia_x_negativa"] = jugador.global_position.x < p0.x
	# f) mando: eje derecho X simulado (si Godot lo enruta sin dispositivo fisico)
	var joys := Input.get_connected_joypads()
	r["mandos_conectados"] = joys.size()
	var jm := InputEventJoypadMotion.new()
	jm.device = 0
	jm.axis = JOY_AXIS_RIGHT_X
	jm.axis_value = 1.0
	y0 = jugador._yaw
	Input.parse_input_event(jm)
	await _esperar(0.5)
	jm.axis_value = 0.0
	Input.parse_input_event(jm)
	r["mando_stick_derecho_giro_grados"] = snapped(rad_to_deg(y0 - jugador._yaw), 0.1)
	# g) ESC: pausa y libera el raton; ESC otra vez: reanuda y captura
	_tecla(KEY_ESCAPE, true); _tecla(KEY_ESCAPE, false)
	await get_tree().create_timer(0.3, true).timeout
	r["esc_pausado"] = get_tree().paused
	r["esc_raton_visible"] = Input.mouse_mode == Input.MOUSE_MODE_VISIBLE
	r["esc_menu_visible"] = lab.get_node("UI/MenuPausa").visible
	_tecla(KEY_ESCAPE, true); _tecla(KEY_ESCAPE, false)
	await get_tree().create_timer(0.3, true).timeout
	r["esc2_reanudado"] = not get_tree().paused
	r["esc2_raton_capturado"] = Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if not (r["esc_pausado"] and r["esc_menu_visible"] and r["esc2_reanudado"]):
		r["fallos"].append("pausa con ESC no funciona")
	# h) UI de GOAT oculta
	for n in ["Scope", "InventoryBar", "Subtitles", "Inventory"]:
		var c = jugador.get_node_or_null(n)
		r["goat_%s_visible" % n] = c.visible if c else null
	r["goat_raycast_interaccion"] = jugador.ray_cast.enabled
	r["ok"] = r["fallos"].is_empty()
	print("CONTROLES ", JSON.stringify(r))
	_guardar_json("prueba_controles.json", r)
	get_tree().quit(0 if r["ok"] else 2)


# --- Audio espacial: medidores L/R del bus Efectos -----------------------------

func _medir(bus: int, seg: float) -> Vector2:
	var l := 0.0
	var rr := 0.0
	var n := 0
	var tt := 0.0
	while tt < seg:
		await get_tree().process_frame
		tt += get_process_delta_time()
		l += db_to_linear(AudioServer.get_bus_peak_volume_left_db(bus, 0))
		rr += db_to_linear(AudioServer.get_bus_peak_volume_right_db(bus, 0))
		n += 1
	return Vector2(l / n, rr / n)


func _prueba_audio():
	director.set_process(false)
	jugador.control_externo = true
	for x in lab.get_children():
		if x is AudioStreamPlayer3D:
			x.stop()   # silenciar ambiente para medir aislado
	var bus := AudioServer.get_bus_index("Efectos")
	var r := {"dispositivo": AudioServer.output_device, "mezcla_hz": AudioServer.get_mix_rate()}
	var e := AudioStreamPlayer3D.new()
	e.bus = &"Efectos"
	e.unit_size = 2.2
	var st: AudioStreamWAV = load("res://assets/audio/sintetizado/ambiente_sala.wav").duplicate()
	st.loop_mode = AudioStreamWAV.LOOP_FORWARD
	st.loop_end = st.data.size() / 2
	e.stream = st
	e.volume_db = 6.0
	lab.add_child(e)
	await _esperar(1.0)
	jugador.fijar_mirada(0.0, 0.0, true)
	var cam: Camera3D = jugador.camera
	# fuente a 2 m a la DERECHA de la camara
	e.global_position = cam.global_position + cam.global_transform.basis.x * 2.0
	e.play()
	await _esperar(0.5)
	var a := await _medir(bus, 1.5)
	r["fuente_derecha_L_R"] = [snapped(a.x, 0.0001), snapped(a.y, 0.0001)]
	# girar 180 grados: la misma fuente queda a la izquierda
	jugador.fijar_mirada(PI, 0.0, true)
	await _esperar(0.4)
	var b := await _medir(bus, 1.5)
	r["girado_180_L_R"] = [snapped(b.x, 0.0001), snapped(b.y, 0.0001)]
	# delante a 2 m vs delante a 7 m (atenuacion por distancia)
	jugador.fijar_mirada(0.0, 0.0, true)
	e.global_position = cam.global_position - cam.global_transform.basis.z * 2.0
	await _esperar(0.4)
	var c := await _medir(bus, 1.5)
	e.global_position = cam.global_position - cam.global_transform.basis.z * 4.5 + Vector3(0, 0, 0)
	await _esperar(0.4)
	var d := await _medir(bus, 1.5)
	r["delante_2m_L_R"] = [snapped(c.x, 0.0001), snapped(c.y, 0.0001)]
	r["delante_4_5m_L_R"] = [snapped(d.x, 0.0001), snapped(d.y, 0.0001)]
	r["derecha_predomina_R"] = a.y > a.x * 1.3
	r["tras_giro_predomina_L"] = b.x > b.y * 1.3
	r["atenua_con_distancia"] = (d.x + d.y) < (c.x + c.y) * 0.8
	r["hay_senal"] = (a.x + a.y) > 0.0005
	r["ok"] = r["hay_senal"] and r["derecha_predomina_R"] and r["tras_giro_predomina_L"] and r["atenua_con_distancia"]
	print("AUDIO ", JSON.stringify(r))
	_guardar_json("prueba_audio_espacial.json", r)
	get_tree().quit(0 if r["ok"] else 2)
