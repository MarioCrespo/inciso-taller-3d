extends Node3D
## Sonido del taller: aire de la sala, zumbido de la bombilla (posicional, en la lámpara) y el bicho
## (director_bicho.gd), que suena por un bus propio con reverberación de sala de piedra.

const DIR := "res://assets/sonido/"
var escena: Node
var director: Node3D
var registro: Array:
	get: return director.registro if director else []


func iniciar(e: Node) -> void:
	escena = e
	_bus("Bicho", 6.0, 0.45, 0.2, 9000.0)
	_bus("Taller", -2.0, 0.6, 0.18, 7000.0)
	var aire := AudioStreamPlayer.new()
	aire.stream = _bucle(load(DIR + "aire_sala.wav"))
	aire.volume_db = -22.0
	aire.bus = "Taller"
	add_child(aire)
	aire.play()
	var z := AudioStreamPlayer3D.new()
	z.stream = _bucle(load(DIR + "zumbido_lampara.wav"))
	z.volume_db = -26.0
	z.unit_size = 0.8
	z.max_distance = 8.0
	z.bus = "Taller"
	escena.lampara.add_child(z)
	z.play()
	director = Node3D.new()
	director.name = "Bicho"
	director.set_script(load("res://scripts/director_bicho.gd"))
	add_child(director)
	director.iniciar(escena)
	escena.director = director


func _bus(nombre: String, db: float, sala: float, humedo: float, corte: float) -> void:
	if AudioServer.get_bus_index(nombre) >= 0:
		return
	AudioServer.add_bus()
	var i := AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, nombre)
	AudioServer.set_bus_send(i, "Master")
	AudioServer.set_bus_volume_db(i, db)
	var lp := AudioEffectLowPassFilter.new()
	lp.cutoff_hz = corte
	AudioServer.add_bus_effect(i, lp)
	var rv := AudioEffectReverb.new()
	rv.room_size = sala
	rv.damping = 0.6
	rv.wet = humedo
	AudioServer.add_bus_effect(i, rv)


func _bucle(s: AudioStreamWAV) -> AudioStreamWAV:
	var c := s.duplicate() as AudioStreamWAV
	c.loop_mode = AudioStreamWAV.LOOP_FORWARD
	c.loop_begin = 0
	c.loop_end = c.data.size() / 2
	return c
