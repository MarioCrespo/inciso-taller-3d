extends Node3D
## El bicho del taller: se mueve alrededor del jugador, se le oye, pero NUNCA entra en su campo de visión.
## No tiene geometría. Es una posición que recorre el suelo, los estantes, el techo o el hueco bajo la mesa
## y deja sonidos espaciales (AudioStreamPlayer3D mono) a su paso.
##
## Estados:
##   rondar   camina despacio a 3-5 m, siempre a la espalda o en los costados (fuera del cono de visión)
##   acecho   se queda quieto y callado unos segundos (el silencio también es él)
##   cruzar   carrera rápida detrás del jugador, de un lado a otro
##   arriba   sube y corre por las vigas del techo o el estante alto (golpe sordo, la lámpara se mece)
##   acercar  se acerca por detrás hasta ~1,6 m, sisea y huye
##   huir     si el jugador se gira hacia él, escapa en ráfaga hacia fuera del cono y calla
## Nada se repite igual: tono, intervalo, recorrido y estado varían; nunca dos acercamientos seguidos.

signal suceso(nombre: String, posicion: Vector3)

const DIR := "res://assets/sonido/"
const COS_VISTA := 0.35            ## ~69° desde el centro de la vista: más allá no se ve (FOV 52° vertical, 16:9)
var escena: Node
var pos := Vector3(2.4, 0.05, -2.6)
var estado := "acecho"
var _t_estado := 0.0
var _dur_estado := 6.0
var _objetivo := Vector3.ZERO
var _vel := 0.0
var _paso := 0.0
var _rng := RandomNumberGenerator.new()
var _ultimo_estado := ""
var registro: Array = []          ## [t, estado/suceso, posición, ángulo a la vista (grados)]
var visto := 0                    ## veces que estuvo dentro del cono (debe ser 0 salvo instantes de huida)
var _t := 0.0
var limites := AABB(Vector3(-2.8, 0.0, -3.0), Vector3(5.6, 3.15, 5.4))


func iniciar(e: Node) -> void:
	escena = e
	_rng.seed = 404
	_cambiar("acecho")


func _cam() -> Camera3D:
	return escena.jugador.camera


func angulo_vista(p: Vector3) -> float:
	var c := _cam()
	var d := (p - c.global_position).normalized()
	return rad_to_deg(acos(clampf(d.dot(-c.global_transform.basis.z), -1.0, 1.0)))


func en_vista(p: Vector3) -> bool:
	var c := _cam()
	var d := (p - c.global_position).normalized()
	return d.dot(-c.global_transform.basis.z) > COS_VISTA


## Punto a la espalda o en un costado del jugador, a distancia r, a la altura dada, dentro de la sala.
func _punto_oculto(r: float, altura: float) -> Vector3:
	var c := _cam()
	var fwd := -c.global_transform.basis.z
	fwd.y = 0
	fwd = fwd.normalized()
	for intento in 20:
		var ang := _rng.randf_range(110.0, 250.0)                    # detrás, con margen a los lados
		var d := fwd.rotated(Vector3.UP, deg_to_rad(ang))
		var p: Vector3 = escena.jugador.global_position + d * r
		p.y = altura
		p.x = clampf(p.x, limites.position.x, limites.end.x)
		p.z = clampf(p.z, limites.position.z, limites.end.z)
		if not en_vista(p):
			return p
	return escena.jugador.global_position - fwd * r + Vector3(0, altura, 0)


func _cambiar(e: String) -> void:
	_ultimo_estado = estado
	estado = e
	_t_estado = 0.0
	match e:
		"rondar":
			_dur_estado = _rng.randf_range(5.0, 11.0)
			_vel = _rng.randf_range(0.6, 1.1)
			_objetivo = _punto_oculto(_rng.randf_range(3.0, 4.8), 0.04)
		"acecho":
			_dur_estado = _rng.randf_range(6.0, 10.0)   # silencio total: se le espera sin oírlo
			_vel = 0.0
		"cruzar":
			_dur_estado = 1.6
			_vel = _rng.randf_range(2.8, 3.6)
			_objetivo = _punto_oculto(_rng.randf_range(2.2, 3.2), 0.04)
			_sonar("carrera.wav", pos, -8.0)
		"arriba":
			_dur_estado = _rng.randf_range(4.0, 7.0)
			_vel = _rng.randf_range(1.2, 2.0)
			pos.y = 3.05
			_objetivo = _punto_oculto(_rng.randf_range(1.5, 3.5), 3.05)
			_sonar("golpe.wav", pos, -12.0)
			escena.balanceo_lampara = 0.03
			escena.parpadeo = 0.15        # algo roza la lámpara: la luz tiembla
		"acercar":
			_dur_estado = 5.0
			_vel = 0.7
			_objetivo = _punto_oculto(1.6, 0.04)
		"huir":
			_dur_estado = 1.4
			_vel = 6.0
			_objetivo = _punto_oculto(_rng.randf_range(3.5, 5.0), 0.04)
			_sonar("carrera.wav", pos, -6.0)
	registro.append([snappedf(_t, 0.1), e, pos.snapped(Vector3.ONE * 0.01), snappedf(angulo_vista(pos), 1.0)])
	suceso.emit(e, pos)


func _siguiente() -> void:
	var opciones := ["rondar", "rondar", "acecho", "cruzar", "arriba", "acercar"]
	if _ultimo_estado == "acercar" or estado == "acercar":
		opciones.erase("acercar")
	var e: String = opciones[_rng.randi() % opciones.size()]
	if e == estado and _rng.randf() < 0.8:
		e = "acecho" if estado != "acecho" else "rondar"
	if estado == "arriba" and e != "arriba":
		pos.y = 0.04
		_sonar("golpe.wav", pos, -14.0)        # baja
	# a veces, al cambiar de idea, roza un papel del suelo: algo pasa por ahí y nunca se ve
	if _rng.randf() < 0.15 and not en_vista(pos):
		_sonar("papel_%d.wav" % (1 + _rng.randi() % 2), Vector3(pos.x, 0.02, pos.z), -22.0, 0.8)
	_cambiar(e)


var sonidos := 0
var sonidos_en_vista := 0              ## sonidos emitidos dentro del cono (salvo la ráfaga inicial de la huida)


func _sonar(archivo: String, p: Vector3, db: float, tono := 1.0) -> void:
	sonidos += 1
	if en_vista(p) and not (estado == "huir" and _t_estado < 0.05):
		sonidos_en_vista += 1
	var a := AudioStreamPlayer3D.new()
	a.stream = load(DIR + archivo)
	a.volume_db = db
	a.unit_size = 1.4
	a.max_distance = 16.0
	a.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	a.pitch_scale = tono * _rng.randf_range(0.9, 1.1)
	a.bus = "Bicho"
	a.top_level = true
	add_child(a)
	a.global_position = p
	a.finished.connect(a.queue_free)
	a.play()


func _process(delta: float) -> void:
	if get_tree().paused or escena == null:
		return
	_t += delta
	_t_estado += delta
	# si el jugador se gira hacia él, huye (y nunca se queda en el cono)
	if en_vista(pos) and estado != "huir":
		visto += 1
		_cambiar("huir")
	if _vel > 0.0:
		var d := _objetivo - pos
		d.y = 0.0 if estado != "arriba" else d.y
		var paso := minf(d.length(), _vel * delta)
		if d.length() > 0.05:
			var nueva := pos + d.normalized() * paso
			# si el camino atraviesa el campo de visión, rodea por detrás
			if en_vista(nueva) and estado != "huir":
				_objetivo = _punto_oculto(_rng.randf_range(3.0, 4.5), pos.y)
			else:
				pos = nueva
			_paso += paso
			var zancada := 0.045 if estado in ["cruzar", "huir"] else 0.09
			if _paso > zancada and estado not in ["cruzar", "huir"]:
				_paso = 0.0
				var db := -15.0 if estado == "acercar" else -18.0
				_sonar("pata_%d.wav" % (1 + _rng.randi() % 6), pos + Vector3(_rng.randf_range(-0.08, 0.08), 0, _rng.randf_range(-0.08, 0.08)), db)
				if _rng.randf() < 0.025:
					_sonar("arrastre.wav", pos, -17.0)
		elif estado == "rondar":
			_objetivo = _punto_oculto(_rng.randf_range(3.0, 4.8), pos.y)
	if estado == "acercar" and pos.distance_to(escena.jugador.global_position) < 1.9 and _t_estado > 1.0:
		_sonar("siseo.wav", pos + Vector3(0, 0.15, 0), -13.0)
		_cambiar("huir")
		return
	if estado == "arriba" and _rng.randf() < delta * 0.25:
		escena.balanceo_lampara = 0.035
	# nunca encima del jugador: guarda 1,2 m en horizontal
	var rel: Vector3 = pos - escena.jugador.global_position
	rel.y = 0.0
	if rel.length() < 1.2:
		var dir: Vector3 = rel.normalized() if rel.length() > 0.01 else Vector3(1, 0, 0)
		var y := pos.y
		pos = escena.jugador.global_position + dir * 1.2
		pos.y = y
	if _t_estado > _dur_estado:
		_siguiente()
	global_position = pos
