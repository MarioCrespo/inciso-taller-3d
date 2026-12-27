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
