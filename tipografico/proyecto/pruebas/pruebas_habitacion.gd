extends Node
## Capturas reales (1280x720) de la habitación desde varios puntos de vista y medida de FPS.
## Uso: godot --path proyecto res://scenes/habitacion.tscn -- --captura --dir=<carpeta> [--vistas=a,b]

const VISTAS := {
	"umbral": [Vector3(0.25, 0, 2.9), Vector3(-1.0, 1.35, -1.3)],
	"entrando": [Vector3(0.3, 0, 1.7), Vector3(-0.4, 1.25, -1.2)],
	"mujer": [Vector3(-0.75, 0, 0.35), Vector3(0.15, 1.2, -1.05)],
	"rostro": [Vector3(-0.55, 0, -1.3), Vector3(0.12, 1.6, -1.04)],
	"rostro_cerca": [Vector3(-0.36, 0, -0.98), Vector3(0.1, 1.575, -1.035)],
	"ventana": [Vector3(0.6, 0, 0.2), Vector3(-2.0, 1.6, -1.2)],
	"mesa": [Vector3(-0.6, 0, 1.6), Vector3(-1.75, 0.95, 0.6)],
	"silla_suenos": [Vector3(0.0, 0, 0.9), Vector3(-1.08, 1.3, -0.32)],
	"cama": [Vector3(-0.3, 0, 0.6), Vector3(1.4, 0.6, -1.6)],
	"espalda": [Vector3(1.2, 0, -2.2), Vector3(0.0, 1.3, 0.8)],
}

var escena: Node
var dir := "user://capturas_habitacion"


func iniciar(e: Node, args: Dictionary) -> void:
	escena = e
	dir = args.get("dir", dir)
	DirAccess.make_dir_recursive_absolute(dir)
	escena.jugador.control_externo = true
	if args.has("audio"):
		grabar_audio(float(args.get("segundos", 45.0)))
		return
	var nombres: Array = VISTAS.keys()
	if args.has("vistas"):
		nombres = String(args["vistas"]).split(",")
	_correr(nombres, args)


func _correr(nombres: Array, args: Dictionary) -> void:
	var log := {"renderer": Utilidades.renderer(), "gpu": RenderingServer.get_video_adapter_name(),
		"escena": escena.escultura.info, "silla": escena.silla.info if escena.silla else {}, "vistas": {}}
	for n in nombres:
		if n == "boceto":
			_camara_boceto(args)
		else:
			var v: Array = VISTAS[n]
			escena.jugador.global_position = v[0]
			escena.jugador.mirar_hacia(v[1])
		# deja correr la animación y estabilizarse las sombras
		var t := 0.0
		var cuadros := 0
		var t_ini := Time.get_ticks_usec()
		while t < 1.6:
			await get_tree().process_frame
			t += get_process_delta_time()
			cuadros += 1
		var fps := cuadros / ((Time.get_ticks_usec() - t_ini) / 1e6)
		var img := get_viewport().get_texture().get_image()
		var ruta: String = dir.path_join("habitacion_%s.png" % n)
		img.save_png(ruta)
		log["vistas"][n] = {"fps": snappedf(fps, 0.1), "archivo": ruta}
		print("CAPTURA ", n, " fps=", snappedf(fps, 0.1))
	var f := FileAccess.open(dir.path_join("habitacion_%s.json" % Utilidades.renderer()), FileAccess.WRITE)
	f.store_string(JSON.stringify(log, " "))
	f.close()
	get_tree().quit()


## Prueba de sonido: graba la salida real del bus Master durante `segundos` mientras el jugador se acerca a la
## mujer y gira; guarda WAV + registro de sucesos. (No sustituye a escucharlo, pero mide nivel y espectro.)
func grabar_audio(segundos: float) -> void:
	var rec := AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, rec)
	rec.set_recording_active(true)
	var t := 0.0
	var j = escena.jugador
	while t < segundos:
		await get_tree().process_frame
		var d := get_process_delta_time()
		t += d
		var f := clampf(t / segundos, 0.0, 1.0)
		j.global_position = Vector3(0.25, 0, 2.6).lerp(Vector3(-0.4, 0, -0.6), f)
		j.mirar_hacia(Vector3(0.15 + sin(t * 0.3) * 2.0, 1.4, -1.05 + cos(t * 0.3) * 0.5))
	rec.set_recording_active(false)
	var w := rec.get_recording()
	w.save_to_wav(dir.path_join("audio_habitacion.wav"))
	var f := FileAccess.open(dir.path_join("audio_sucesos.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(escena.sonido.registro if escena.sonido else []))
	f.close()
	print("AUDIO_GRABADO ", segundos, " s sucesos=", escena.sonido.registro.size() if escena.sonido else 0)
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
