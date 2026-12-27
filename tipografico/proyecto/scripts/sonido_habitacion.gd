extends Node3D
## Sonido onírico y tenue de la habitación (sintetizado: herramientas/sintetizar_sonidos.py).
## - Bus «Onirico» con reverberación amplia y suave, y un filtro paso bajo: todo suena lejano, como en sueños.
## - Fondo de aire (no posicional, muy bajo) y viento en la cortina (posicional, en la ventana).
## - Sucesos espaciados al azar, nunca idénticos (tono y posición varían): campanillas de cristal en lo alto,
##   un eco invertido de cristal muy de vez en cuando, roce de páginas en la mesa, la respiración leve de la
##   mujer (solo si te acercas) y el susurro de letras que se desprenden.

const DIR := "res://assets/sonido/"
var escena: Node
var _rng := RandomNumberGenerator.new()
var _espera := 4.0
var _viento: AudioStreamPlayer3D
var _t := 0.0
var _ultimo := ""
var registro: Array = []          ## [tiempo, suceso, posición] (pruebas)


func iniciar(e: Node) -> void:
	escena = e
	_rng.seed = 1913
	_crear_bus()
	var aire := AudioStreamPlayer.new()
	aire.stream = _bucle(load(DIR + "aire_sala.wav"))
	aire.volume_db = -24.0
	aire.bus = "Onirico"
	add_child(aire)
	aire.play()
	_viento = _fuente(Vector3(-1.75, 1.7, -1.55), "viento_cortina.wav", -11.0, true)
	_viento.play()


func _crear_bus() -> void:
	if AudioServer.get_bus_index("Onirico") >= 0:
		return
	AudioServer.add_bus()
	var i := AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, "Onirico")
	AudioServer.set_bus_send(i, "Master")
	AudioServer.set_bus_volume_db(i, 3.0)
	var lp := AudioEffectLowPassFilter.new()
	lp.cutoff_hz = 6500.0
	AudioServer.add_bus_effect(i, lp)
	var rv := AudioEffectReverb.new()
	rv.room_size = 0.82
	rv.damping = 0.55
	rv.spread = 0.9
	rv.wet = 0.33
	rv.dry = 0.8
	rv.predelay_msec = 40.0
	AudioServer.add_bus_effect(i, rv)


func _bucle(s: AudioStreamWAV) -> AudioStreamWAV:
	var c := s.duplicate() as AudioStreamWAV
	c.loop_mode = AudioStreamWAV.LOOP_FORWARD
	c.loop_begin = 0
	c.loop_end = c.data.size() / 2
	return c


func _fuente(pos: Vector3, archivo: String, db: float, bucle := false) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	var s: AudioStreamWAV = load(DIR + archivo)
	p.stream = _bucle(s) if bucle else s
	p.volume_db = db
	p.unit_size = 1.6
	p.max_distance = 14.0
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.bus = "Onirico"
	p.position = pos
	add_child(p)
	return p


func _suceso() -> void:
	var cam: Vector3 = escena.jugador.global_position
	var mujer: Array = escena.g["mujer"]["pos"]
	var cabeza := Vector3(mujer[0], 1.55, mujer[2])
	var opciones := ["cristal", "cristal", "papel", "tinta", "eco"]
	if cam.distance_to(cabeza) < 3.5:
		opciones += ["respiro", "respiro"]
	var s: String = opciones[_rng.randi() % opciones.size()]
	if s == _ultimo and _rng.randf() < 0.7:
		s = opciones[_rng.randi() % opciones.size()]
	_ultimo = s
	var pos := Vector3.ZERO
	var archivo := ""
	var db := -16.0
	match s:
		"cristal":
			var lugares := [Vector3(-1.9, 2.5, -1.2), Vector3(-1.85, 1.95, 0.5), Vector3(1.8, 2.6, -2.4), Vector3(0.0, 2.75, 0.0),
				cam + Vector3(_rng.randf_range(-1.5, 1.5), 1.2, _rng.randf_range(1.0, 2.0))]
			pos = lugares[_rng.randi() % lugares.size()]
			archivo = "cristal_%d.wav" % (1 + _rng.randi() % 3)
			db = -19.0
		"eco":
			pos = cam + Vector3(_rng.randf_range(-2, 2), 0.8, _rng.randf_range(-2, 2))
			archivo = "cristal_eco.wav"
			db = -21.0
		"papel":
			pos = Vector3(-1.66, 0.82, 0.42)
			archivo = "papel_%d.wav" % (1 + _rng.randi() % 2)
			db = -17.0
		"respiro":
			pos = cabeza
			archivo = "respiro.wav"
			db = -20.0
		"tinta":
			var sp: Array = escena.g["silla"]["pos"]
			pos = [Vector3(sp[0], 0.9, sp[2]), cabeza + Vector3(0, -0.4, 0), Vector3(-1.7, 1.2, -1.4)][_rng.randi() % 3]
			archivo = "tinta.wav"
			db = -18.0
	var p := _fuente(pos, archivo, db)
	p.pitch_scale = _rng.randf_range(0.88, 1.12)
	p.finished.connect(p.queue_free)
	p.play()
	registro.append([snappedf(_t, 0.1), s, pos])


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	_t += delta
	# el viento respira: volumen que sube y baja muy despacio
	_viento.volume_db = -12.5 + 3.5 * sin(_t * 0.23) * sin(_t * 0.071 + 1.3)
	_espera -= delta
	if _espera <= 0.0:
		_suceso()
		_espera = _rng.randf_range(5.5, 14.0)
