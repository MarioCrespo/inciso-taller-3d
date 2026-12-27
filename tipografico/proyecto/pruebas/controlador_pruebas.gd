extends Node
## Pruebas automáticas sobre la escena REAL (no sustituyen a mirarla con calma).
##   --captura            vistas 1280x720: frontal, 3/4, lateral, trasera, cercana, a 4 m
##   --comparativa        mismas 3 cámaras para varias técnicas/densidades
##   --clip               fotogramas a 15 fps: 24 s con cámara quieta + 9 s de recorrido
##   --benchmark          recorrido de 360° + acercamiento por cada densidad, vsync desactivado
##   --prueba_controles   ratón, teclado, ESC y colisión con la silla
##   --dir=<carpeta>      carpeta de salida (por defecto ../evidencias/...)

var esc: Node3D
var jug: CharacterBody3D
var args := {}
var raiz_ev := ""


func iniciar(p_esc: Node3D, p_args: Dictionary) -> void:
	esc = p_esc
	jug = esc.jugador
	args = p_args
	raiz_ev = ProjectSettings.globalize_path("res://").path_join("../evidencias").simplify_path()
	jug.control_externo = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await get_tree().process_frame
	if args.has("captura"):
		esc.escultura.exportar_registro(raiz_ev.path_join("logs/registro_palabras_%s_%s.tsv" % [Estilos.VARIANTES[esc.variante]["clave"], esc.escultura.densidad]))
		await _capturas(args.get("dir", raiz_ev.path_join("capturas")), "")
	elif args.has("comparativa"):
		await _comparativa()
	elif args.has("clip"):
		await _clip()
	elif args.has("benchmark"):
		await _benchmark()
	elif args.has("prueba_controles"):
		await _controles()
	elif args.has("variantes"):
		await _variantes()
	get_tree().quit()


func _poner(pos: Vector3, mirar: Vector3) -> void:
	jug.global_position = Vector3(pos.x, 0.0, pos.z)
	jug.camera.position.y = pos.y
	jug.altura_ojos = pos.y
	jug.mirar_hacia(mirar)


func _esperar(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _guardar(ruta: String) -> Dictionary:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(ruta.get_base_dir())
	img.save_png(ruta)
	# métrica sencilla: fracción de píxeles con tinta visible (para detectar escenas vacías o saturadas)
	var peq := img.duplicate() as Image
	peq.resize(320, 180)
	var tinta := 0
	for y in 180:
		for x in 320:
			if peq.get_pixel(x, y).get_luminance() < 0.72:
				tinta += 1
	return {"archivo": ruta.get_file(), "fraccion_tinta": snapped(tinta / 57600.0, 0.0001)}


const VISTAS := [
	["01_frontal_3m", Vector3(0.0, 1.6, 3.0), Vector3(0.0, 0.5, 0.0)],
	["02_tres_cuartos", Vector3(1.9, 1.55, 2.1), Vector3(0.0, 0.5, 0.0)],
	["03_lateral", Vector3(2.7, 1.45, 0.05), Vector3(0.0, 0.5, 0.0)],
	["04_trasera", Vector3(-0.5, 1.55, -2.7), Vector3(0.0, 0.52, 0.0)],
	["05_cercana_asiento", Vector3(0.45, 1.25, 0.95), Vector3(0.0, 0.45, 0.0)],
	["06_cercana_respaldo", Vector3(-0.95, 1.3, -1.15), Vector3(0.0, 0.62, 0.0)],
	["07_lejos_4m", Vector3(-1.5, 1.6, 3.8), Vector3(0.0, 0.5, 0.0)],
	["08_baja_patas", Vector3(1.0, 0.55, 1.1), Vector3(0.0, 0.25, 0.0)],
]


func _capturas(dir: String, prefijo: String, vistas := VISTAS) -> Array:
	var res := []
	for v in vistas:
		_poner(v[1], v[2])
		await _esperar(20)
		var r := await _guardar(dir.path_join(prefijo + v[0] + ".png"))
		r["vista"] = v[0]
		res.append(r)
		print("CAPTURA ", JSON.stringify(r))
	_json(dir.path_join(prefijo + "capturas.json"), {"escultura": esc.info_escultura, "vistas": res,
		"renderer": Utilidades.renderer(), "gpu": RenderingServer.get_video_adapter_name()})
	return res


func _comparativa() -> void:
	var dir: String = args.get("dir", raiz_ev.path_join("comparativas"))
	var vistas := [VISTAS[1], VISTAS[2], VISTAS[4]]
	var variantes := [
		["A_pluma_tinta_baja", "pluma", "tinta", "baja"],          # versión elegida
		["B_fuente_tinta_baja", "fuente", "tinta", "baja"],
		["C_pluma_recorte_baja", "pluma", "recorte", "baja"],
		["D_pluma_tinta_media", "pluma", "tinta", "media"],
		["E_pluma_tinta_alta", "pluma", "tinta", "alta"],
	]
	var todo := {}
	for v in variantes:
		if v[1] == "fuente" and not FileAccess.file_exists("res://assets/atlas/atlas_fuente.json"):
			continue
		esc.escultura.caligrafia = v[1]
		esc.escultura.render = v[2]
		esc.escultura.densidad = v[3]
		esc.reconstruir()
		await _esperar(5)
		todo[v[0]] = {"escultura": esc.escultura.info, "vistas": await _capturas(dir, v[0] + "__", vistas)}
	_json(dir.path_join("comparativa.json"), todo)


func _clip() -> void:
	var dir: String = args.get("dir", raiz_ev.path_join("clip/fotogramas"))
	DirAccess.make_dir_recursive_absolute(dir)
	Engine.max_fps = 0
	var fps := 15.0
	var quieto := float(args.get("quieto", 24.0))
	var recorrido := float(args.get("recorrido", 9.0))
	_poner(Vector3(0.9, 1.5, 1.9), Vector3(0.0, 0.55, 0.0))
	await _esperar(10)
	var n := int((quieto + recorrido) * fps)
	esc.set_process(false)        # reloj controlado: 1/15 s de animación por fotograma
	for i in n:
		var t := i / fps
		esc.avanzar_reloj(1.0 / fps)   # también la cercanía, como en el juego
		if t > quieto:
			var u := (t - quieto) / recorrido
			var ang: float = lerp(0.44, 0.44 + 1.6, u * u * (3.0 - 2.0 * u))
			var r: float = lerp(2.1, 1.25, u)
			_poner(Vector3(sin(ang) * r, 1.5 - u * 0.15, cos(ang) * r), Vector3(0.0, 0.5, 0.0))
		await _esperar(2)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join("f_%04d.png" % i))
	_json(dir.path_join("../clip.json"), {"fotogramas": n, "fps": fps, "quieto_s": quieto, "recorrido_s": recorrido,
		"escultura": esc.info_escultura})
	print("CLIP_OK fotogramas=%d" % n)


func _benchmark() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var res := {}
	for dens in ["baja", "media", "alta"]:
		esc.escultura.densidad = dens
		esc.reconstruir()
		await _esperar(30)
		var tiempos := PackedFloat32Array()
		var t := 0.0
		var dur := 20.0
		var ultimo := Time.get_ticks_usec()
		while t < dur:
			var u := t / dur
			var ang := u * TAU
			var r := 2.4 - 1.3 * sin(u * PI)
			_poner(Vector3(sin(ang) * r, 1.55, cos(ang) * r), Vector3(0.0, 0.5, 0.0))
			await get_tree().process_frame
			var ahora := Time.get_ticks_usec()
			var dt := (ahora - ultimo) / 1e6
			ultimo = ahora
			t += dt
			tiempos.append(dt)
		var orden := tiempos.duplicate()
		orden.sort()
		var media := 0.0
		for x in tiempos:
			media += x
		media /= tiempos.size()
		var p99 := orden[int(orden.size() * 0.99)]
		res[dens] = {"instancias": esc.escultura.info["instancias"], "fotogramas": tiempos.size(),
			"fps_medio": snapped(1.0 / media, 0.1), "ms_medio": snapped(media * 1000.0, 0.01),
			"ms_p99": snapped(p99 * 1000.0, 0.01), "fps_1pc_bajo": snapped(1.0 / p99, 0.1),
			"draw_calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			"primitivas": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			"vram_mb": snapped(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 1)}
		print("BENCH ", dens, " ", JSON.stringify(res[dens]))
	res["maquina"] = {"cpu": OS.get_processor_name(), "nucleos": OS.get_processor_count(),
		"gpu": RenderingServer.get_video_adapter_name(), "driver": RenderingServer.get_video_adapter_api_version(),
		"renderer": Utilidades.renderer(), "resolucion": str(get_viewport().get_visible_rect().size),
		"msaa_3d": ProjectSettings.get_setting("rendering/anti_aliasing/quality/msaa_3d")}
	_json(raiz_ev.path_join("logs/benchmark_%s.json" % Utilidades.renderer()), res)


func _controles() -> void:
	var r := {}
	var fallos := []
	_poner(Vector3(0.0, 1.6, 2.5), Vector3(0.0, 0.5, 0.0))
	await _esperar(5)
	jug.control_externo = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	await _esperar(3)
	# ratón: 100 px a la derecha
	var yaw0: float = jug._yaw_obj
	var mm := InputEventMouseMotion.new()
	mm.relative = Vector2(100, 0)
	Input.parse_input_event(mm)
	await _esperar(5)
	r["raton_100px_grados"] = snapped(rad_to_deg(yaw0 - jug._yaw_obj), 0.1)
	if abs(r["raton_100px_grados"] - 100 * jug.sensibilidad_raton) > 0.5:
		fallos.append("raton")
	jug.fijar_mirada(0.0, deg_to_rad(-15))
	# teclado: W 1,5 s hacia la silla -> debe detenerse en su colisión
	var p0 := jug.global_position
	Input.action_press("goat_move_player_forward")
	await get_tree().create_timer(4.0).timeout
	Input.action_release("goat_move_player_forward")
	await _esperar(20)
	r["W_avance_m"] = snapped(p0.distance_to(jug.global_position), 0.01)
	r["W_posicion_final_z"] = snapped(jug.global_position.z, 0.01)
	var guia: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/silla/silla_guia.json"))
	var borde_frontal: float = guia["colision"]["centro"][2] + guia["colision"]["tamano"][2] / 2.0
	r["borde_frontal_colision_z"] = snapped(borde_frontal, 0.01)
	if jug.global_position.z < borde_frontal:
		fallos.append("atraviesa_silla")
	if r["W_avance_m"] < 1.0:
		fallos.append("no_avanza")
	# flechas: izquierda 1 s
	var p1 := jug.global_position
	Input.action_press("goat_move_player_left")
	await get_tree().create_timer(1.0).timeout
	Input.action_release("goat_move_player_left")
	await _esperar(20)
	r["izquierda_dx_m"] = snapped(jug.global_position.x - p1.x, 0.01)
	if r["izquierda_dx_m"] > -0.5:
		fallos.append("izquierda")
	# ESC
	var ev := InputEventAction.new()
	ev.action = "goat_dismiss"; ev.pressed = true
	Input.parse_input_event(ev)
	await _esperar(5)
	r["esc_pausa"] = get_tree().paused
	r["esc_menu_visible"] = esc.menu.visible
	r["esc_raton_libre"] = Input.mouse_mode == Input.MOUSE_MODE_VISIBLE
	await _guardar(raiz_ev.path_join("capturas/menu_pausa.png"))
	var ev2 := InputEventAction.new()
	ev2.action = "goat_dismiss"; ev2.pressed = true
	Input.parse_input_event(ev2)
	await _esperar(5)
	r["esc2_reanuda"] = not get_tree().paused
	if not (r["esc_pausa"] and r["esc_menu_visible"] and r["esc2_reanuda"]):
		fallos.append("esc")
	r["mandos_conectados"] = Input.get_connected_joypads().size()
	r["fallos"] = fallos
	r["ok"] = fallos.is_empty()
	print("CONTROLES ", JSON.stringify(r))
	_json(raiz_ev.path_join("logs/prueba_controles.json"), r)


## Variantes × paletas: cambio por teclas simuladas sin mover la cámara, capturas de las 15 combinaciones,
## tiras temporales (0, 4 y 8 s) por variante, FPS por variante y guardado/carga de favoritos.
func _tecla(codigo: Key) -> void:
	for pulsada in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = codigo
		ev.keycode = codigo
		ev.pressed = pulsada
		Input.parse_input_event(ev)
		await get_tree().process_frame
	await _esperar(3)


func _variantes() -> void:
	var dir: String = args.get("dir", raiz_ev.path_join("variantes"))
	DirAccess.make_dir_recursive_absolute(dir)
	var r := {"combinaciones": [], "teclas": {}, "fallos": []}
	_poner(Vector3(1.25, 1.5, 1.75), Vector3(0.0, 0.52, 0.0))
	await _esperar(10)
	var t_ref: Transform3D = jug.camera.global_transform
	# 1) teclas: 1..4, 0, P, F2 -> variante/paleta esperadas y cámara intacta
	for paso in [[KEY_1, 1, 0], [KEY_2, 2, 0], [KEY_3, 3, 0], [KEY_4, 4, 0], [KEY_0, 0, 0], [KEY_P, 0, 1], [KEY_F3, 0, 2], [KEY_F1, 0, 0]]:
		await _tecla(paso[0])
		var ok: bool = esc.variante == paso[1] and esc.paleta == paso[2]
		var cam_ok: bool = jug.camera.global_transform.is_equal_approx(t_ref)
		r["teclas"][OS.get_keycode_string(paso[0])] = {"variante": esc.variante, "paleta": esc.paleta, "ok": ok,
			"camara_intacta": cam_ok, "ms_reconstruccion": esc.ms_ultima_reconstruccion}
		if not ok or not cam_ok:
			r["fallos"].append("tecla_" + OS.get_keycode_string(paso[0]))
	# 2) las 15 combinaciones desde la misma cámara (el reloj avanza 6 s entre cambios, a paso fijo)
	esc.set_process(false)
	for v in Estilos.VARIANTES.size():
		for p in Estilos.PALETAS.size():
			esc.cambiar_variante(v)
			esc.cambiar_paleta(p)
			for i in 90:
				esc.avanzar_reloj(1.0 / 15.0)
			await _esperar(4)
			var nombre := "v%d_%s__p%d_%s" % [v, Estilos.VARIANTES[v]["clave"], p, Estilos.PALETAS[p]["clave"]]
			var g := await _guardar(dir.path_join(nombre + ".png"))
			g["instancias"] = esc.escultura.info["instancias"]
			g["camara_intacta"] = jug.camera.global_transform.is_equal_approx(t_ref)
			r["combinaciones"].append(g)
			if not g["camara_intacta"]:
				r["fallos"].append("camara_" + nombre)
	# 3) tiras temporales en sepia (t, t+4 s, t+8 s) para ver el movimiento de cada variante
	esc.cambiar_paleta(0)
	for v in Estilos.VARIANTES.size():
		esc.cambiar_variante(v)
		for k in 3:
			await _esperar(3)
			await _guardar(dir.path_join("tira_v%d_%s__t%02d.png" % [v, Estilos.VARIANTES[v]["clave"], k * 4]))
			for i in 60:
				esc.avanzar_reloj(1.0 / 15.0)
	# 4) controles libres: cada uno cambia lo que debe
	esc.cambiar_variante(0)
	var antes: int = esc.escultura.info["instancias"]
	esc.ajustar("densidad", 2.0)
	esc.reconstruir()
	r["densidad_x2_instancias"] = [antes, esc.escultura.info["instancias"]]
	esc.ajustar("densidad", 1.0)
	esc.ajustar("tamano", 1.6)
	esc.reconstruir()
	r["tamano_x1_6_alto_m"] = esc.escultura.info["alto_palabra_m"]
	esc.ajustar("tamano", 1.0)
	esc.ajustar("transparencia", 0.5)
	r["transparencia_0_5_opacidad"] = esc.escultura.mat_tinta.get_shader_parameter("opacidad")
	esc.ajustar("transparencia", 0.0)
	esc.reconstruir()
	# 5) favoritos: guardar (F5), cambiar y recuperar (F6)
	esc.favoritos.clear()
	esc.cambiar_variante(2); esc.cambiar_paleta(2)
	esc.ajustar("transparencia", 0.33)
	await _tecla(KEY_F5)
	esc.cambiar_variante(1); esc.cambiar_paleta(1)
	await _tecla(KEY_F6)
	r["favorito_recuperado"] = {"variante": esc.variante, "paleta": esc.paleta,
		"transparencia": esc.ajustes[esc.variante]["transparencia"], "lista": esc.favoritos.size()}
	if not (esc.variante == 2 and esc.paleta == 2 and is_equal_approx(esc.ajustes[2]["transparencia"], 0.33)):
		r["fallos"].append("favoritos")
	var cf := ConfigFile.new()
	r["favorito_en_disco"] = cf.load(esc.ruta_config) == OK and (cf.get_value("favoritos", "lista", []) as Array).size() == 1
	# panel de estética abierto (sin pausa)
	esc.alternar_panel()
	await _esperar(6)
	await _guardar(dir.path_join("panel_estetica.png"))
	r["panel_sin_pausa"] = esc.panel.visible and not get_tree().paused
	esc.alternar_panel()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	# 6) FPS por variante (12 s de órbita cada una, vsync desactivado, paleta sepia)
	esc.set_process(true)
	esc.cambiar_paleta(0)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	r["fps"] = {}
	for v in Estilos.VARIANTES.size():
		esc.cambiar_variante(v)
		await _esperar(20)
		var tiempos := PackedFloat32Array()
		var t := 0.0
		var ultimo := Time.get_ticks_usec()
		while t < 12.0:
			var ang := t / 12.0 * TAU
			_poner(Vector3(sin(ang) * 1.9, 1.55, cos(ang) * 1.9), Vector3(0.0, 0.5, 0.0))
			await get_tree().process_frame
			var ahora := Time.get_ticks_usec()
			var dt := (ahora - ultimo) / 1e6
			ultimo = ahora
			t += dt
			tiempos.append(dt)
		var orden := tiempos.duplicate(); orden.sort()
		var media := 0.0
		for x in tiempos:
			media += x
		media /= tiempos.size()
		r["fps"][Estilos.VARIANTES[v]["clave"]] = {"instancias": esc.escultura.info["instancias"],
			"fps_medio": snapped(1.0 / media, 0.1), "fps_1pc_bajo": snapped(1.0 / orden[int(orden.size() * 0.99)], 0.1),
			"ms_reconstruccion": esc.ms_ultima_reconstruccion}
	r["renderer"] = Utilidades.renderer()
	r["gpu"] = RenderingServer.get_video_adapter_name()
	r["ok"] = (r["fallos"] as Array).is_empty()
	print("VARIANTES ", JSON.stringify({"ok": r["ok"], "fallos": r["fallos"], "fps": r["fps"]}))
	_json(raiz_ev.path_join("logs/prueba_variantes_%s.json" % Utilidades.renderer()), r)


func _json(ruta: String, datos) -> void:
	DirAccess.make_dir_recursive_absolute(ruta.get_base_dir())
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	f.store_string(JSON.stringify(datos, "  "))
