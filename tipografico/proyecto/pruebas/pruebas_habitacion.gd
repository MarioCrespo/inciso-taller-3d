extends Node
## Capturas reales (1280x720) de la habitación desde varios puntos de vista y medida de FPS.
## Uso: godot --path proyecto res://scenes/habitacion.tscn -- --captura --dir=<carpeta> [--vistas=a,b]

const VISTAS := {
	"umbral": [Vector3(0.25, 0, 2.62), Vector3(-1.0, 1.35, -1.3)],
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
		"escena": escena.escultura.info, "silla": escena.silla.info, "vistas": {}}
	for n in nombres:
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
