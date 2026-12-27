extends Node
## Pruebas del taller: capturas reales 1280x720 y prueba del bicho (nunca visible, siempre audible).
## Uso: godot --path proyecto res://scenes/taller.tscn -- --captura --dir=<carpeta> [--vistas=a,b] [--bicho --segundos=90]

const VISTAS := {
	"inicio": [Vector3(1.3, 0, 2.15), Vector3(-0.6, 1.2, -2.0)],
	"mesa": [Vector3(0.3, 0, 1.6), Vector3(-1.5, 0.9, 0.3)],
	"estantes": [Vector3(-0.6, 0, -0.2), Vector3(-3.0, 1.8, -1.6)],
	"lampara": [Vector3(0.6, 0, 1.4), Vector3(-1.1, 2.0, 0.15)],
	"ventana": [Vector3(0.2, 0, 0.8), Vector3(1.95, 2.2, -3.2)],
	"mujer": [Vector3(-0.2, 0, 0.3), Vector3(0.55, 1.4, -0.95)],
	"armario": [Vector3(0.4, 0, 0.6), Vector3(2.6, 1.0, -1.3)],
	"suelo_rastro": [Vector3(1.6, 0, 1.6), Vector3(0.6, 0.0, 0.2)],
}

var escena: Node
var dir := "user://capturas_taller"


func iniciar(e: Node, args: Dictionary) -> void:
	escena = e
	dir = args.get("dir", dir)
	DirAccess.make_dir_recursive_absolute(dir)
	escena.jugador.control_externo = true
	if args.has("bicho"):
		_bicho(float(args.get("segundos", 90.0)))
		return
	if args.has("paseo"):
		_paseo()
		return
	var nombres: Array = VISTAS.keys()
	if args.has("vistas"):
		nombres = String(args["vistas"]).split(",")
	_capturas(nombres, args)


func _capturas(nombres: Array, args: Dictionary = {}) -> void:
	var log := {"renderer": Utilidades.renderer(), "gpu": RenderingServer.get_video_adapter_name(), "escena": escena.escultura.info, "vistas": {}}
	for n in nombres:
		if n == "boceto":
			_camara_boceto(args)
		else:
			var v: Array = VISTAS[n]
			escena.jugador.global_position = v[0]
			escena.jugador.mirar_hacia(v[1])
		var t := 0.0
		var cuadros := 0
		var t0 := Time.get_ticks_usec()
		while t < 1.6:
			await get_tree().process_frame
			t += get_process_delta_time()
			cuadros += 1
		var fps := cuadros / ((Time.get_ticks_usec() - t0) / 1e6)
		var ruta: String = dir.path_join("taller_%s.png" % n)
		get_viewport().get_texture().get_image().save_png(ruta)
		log["vistas"][n] = {"fps": snappedf(fps, 0.1)}
		print("CAPTURA ", n, " fps=", snappedf(fps, 0.1))
	var f := FileAccess.open(dir.path_join("taller_%s.json" % Utilidades.renderer()), FileAccess.WRITE)
	f.store_string(JSON.stringify(log, " "))
	f.close()
	get_tree().quit()


## El jugador recorre el taller girando la cabeza al azar (a veces de golpe, hacia atrás) durante `segundos`.
## Se mide cada cuadro si el bicho cae dentro del cono de visión, la distancia, y se graba el audio real.
func _bicho(segundos: float) -> void:
	var rec := AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, rec)
	rec.set_recording_active(true)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var j = escena.jugador
	var t := 0.0
	var yaw := 0.0
	var yaw_obj := 0.0
	var cuadros := 0
	var en_cono := 0
	var max_seguidos := 0
	var seguidos := 0
	var dmin := 99.0
	var ruta := [Vector3(1.3, 0, 2.15), Vector3(0.2, 0, 1.2), Vector3(-0.3, 0, -1.6), Vector3(1.6, 0, -0.2), Vector3(1.0, 0, 1.8)]
	if escena.nombre_escena == "TALLER_BOCETO":      # zona de paseo del taller idéntico al boceto
		ruta = [Vector3(0, 0, 0), Vector3(0, 0, -0.8), Vector3(0.6, 0, -1.3), Vector3(-0.6, 0, -1.2), Vector3(0, 0, 0)]
	while t < segundos:
		await get_tree().process_frame
		var d := get_process_delta_time()
		t += d
		cuadros += 1
		if rng.randf() < d * 0.5:
			yaw_obj += rng.randf_range(-3.2, 3.2)            # giros bruscos, también de espaldas
		yaw = lerp_angle(yaw, yaw_obj, 1.0 - exp(-d * 4.0))
		var f := fmod(t / segundos * (ruta.size() - 1), float(ruta.size() - 1))
		var i := int(f)
		j.global_position = ruta[i].lerp(ruta[min(i + 1, ruta.size() - 1)], f - i)
		j.fijar_mirada(yaw, -0.05)
		var b = escena.director
		if b.en_vista(b.pos) and b.estado != "huir":
			en_cono += 1
			seguidos += 1
			max_seguidos = max(max_seguidos, seguidos)
		else:
			seguidos = 0
		dmin = min(dmin, b.pos.distance_to(j.global_position))
	rec.set_recording_active(false)
	rec.get_recording().save_to_wav(dir.path_join("audio_taller.wav"))
	var estados := {}
	for r in escena.director.registro:
		estados[r[1]] = estados.get(r[1], 0) + 1
	var res := {"sonidos": escena.director.sonidos, "sonidos_en_vista": escena.director.sonidos_en_vista, "veces_que_huyo_al_mirarlo": escena.director.visto, "segundos": segundos, "cuadros": cuadros, "cuadros_en_cono": en_cono, "max_cuadros_seguidos_en_cono": max_seguidos,
		"distancia_minima_m": snappedf(dmin, 0.01), "estados": estados, "registro": escena.director.registro}
	var fl := FileAccess.open(dir.path_join("prueba_bicho.json"), FileAccess.WRITE)
	fl.store_string(JSON.stringify(res, " "))
	fl.close()
	print("BICHO sonidos=", escena.director.sonidos, " en_vista=", escena.director.sonidos_en_vista, " cuadros=", cuadros, " en_cono=", en_cono, " max_seguidos=", max_seguidos, " dmin=", snappedf(dmin, 0.01), " estados=", estados)
	get_tree().quit()


## Vista «boceto»: la cámara calibrada del boceto de referencia (posición, punto al que mira, FOV vertical y
## desplazamiento de lente), leída de la guía (camara_boceto) o de --camara=x,y,z,tx,ty,tz,fov[,shift_y].
## Se fija la Camera3D directamente (altura exacta, sin la cápsula del jugador).
func _camara_boceto(args: Dictionary) -> void:
	var cam := get_viewport().get_camera_3d()
	var c: Dictionary = escena.g.get("camara_boceto", {})
	var pos := Vector3.ZERO; var mira := Vector3.FORWARD; var fov := 52.0; var shift := 0.0
	if c.size() > 0:
		pos = Vector3(c["pos"][0], c["pos"][1], c["pos"][2])
		mira = Vector3(c["mirar"][0], c["mirar"][1], c["mirar"][2])
		fov = float(c.get("fov", 52.0)); shift = float(c.get("shift_y", 0.0))
	if args.has("camara"):
		var v := String(args["camara"]).split(",")
		pos = Vector3(float(v[0]), float(v[1]), float(v[2]))
		mira = Vector3(float(v[3]), float(v[4]), float(v[5]))
		fov = float(v[6])
		if v.size() > 7:
			shift = float(v[7])
	escena.jugador.control_externo = true
	escena.jugador.set_physics_process(false)
	escena.jugador.set_process(false)          # si no, reescribe la rotación y la altura de la cámara cada fotograma
	escena.jugador.global_position = Vector3(pos.x, -50.0, pos.z)
	cam.top_level = true
	cam.global_transform = Transform3D(Basis(), pos).looking_at(mira, Vector3.UP)
	cam.fov = fov
	cam.h_offset = 0.0
	cam.v_offset = 0.0
	if shift != 0.0:
		cam.projection = Camera3D.PROJECTION_FRUSTUM
		var alto := 2.0 * cam.near * tan(deg_to_rad(fov) * 0.5)
		cam.size = alto
		cam.frustum_offset = Vector2(0.0, shift * alto)


## Paseo con entrada simulada (como teclado/mando): avanza, se desvía a los lados, gira a tope y vuelve.
## Comprueba que el jugador no sale de la zona del relieve y que las patas del bicho se esconden y reaparecen.
func _paseo() -> void:
	var j = escena.jugador
	var tramos := [["adelante", Vector2(0, 1), 0.0, 3.0], ["derecha", Vector2(1, 0), 0.0, 2.0],
		["izquierda", Vector2(-1, 0), 0.0, 3.0], ["giro", Vector2(0, 0), 90.0, 1.5], ["atras", Vector2(0, -1), 0.0, 4.0],
		["quieto", Vector2.ZERO, 0.0, 6.0]]
	var log := {"tramos": []}
	for tr in tramos:
		j.entrada_externa = tr[1]
		if tr[2] != 0.0:
			j.girar(tr[2] / j.sensibilidad_raton * 0.1 * 10.0, 0.0)
		var t := 0.0
		while t < tr[3]:
			await get_tree().physics_frame
			t += get_physics_process_delta_time()
		var d: Vector3 = j.global_position - escena._inicio
		var fila := {"tramo": tr[0], "pos": [snappedf(j.global_position.x, 0.01), snappedf(j.global_position.z, 0.01)],
			"distancia_inicio": snappedf(d.length(), 0.01),
			"giro_respecto_boceto": snappedf(rad_to_deg(wrapf(j._yaw_obj - escena._yaw_boceto, -PI, PI)), 0.1),
			"patas_retirada": snappedf(escena.retirada, 0.01) if "retirada" in escena else -1.0}
		log["tramos"].append(fila)
		print("PASEO ", fila)
	j.entrada_externa = Vector2.ZERO
	var f := FileAccess.open(dir.path_join("paseo_%s.json" % escena.nombre_escena.to_lower()), FileAccess.WRITE)
	f.store_string(JSON.stringify(log, "  "))
	f.close()
	get_tree().quit()
