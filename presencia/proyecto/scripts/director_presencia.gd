extends Node
## Director de presencia de Inciso.
## Estados dirigidos por sonido y por la atencion del jugador (orientacion de la camara).
## - Nunca bloquea: cada estado tiene tiempo maximo y fallback.
## - Nunca muestra la criatura completa: solo patas (asomar) o seccion de cola (deslizar).
## - Nunca hace aparecer/desaparecer nada dentro del campo de vision (salvo el arrastre fisico).
## - Registra cada decision en `registro` (para pruebas automaticas y logs).

signal evento(nombre: String, datos: Dictionary)

enum E { INTRO, PATAS, PAPEL, LIBRO, COLA, CAPULLO, DESBLOQUEO, LIBRE }
const NOMBRES := ["INTRO", "PATAS", "PAPEL", "LIBRO", "COLA", "CAPULLO", "DESBLOQUEO", "LIBRE"]

@export var limite_total := 90.0          ## fallback: desbloqueo garantizado antes de esto
@export var semilla := 0                  ## 0 = aleatoria

var lab: Node3D
var jugador: CharacterBody3D
var cam: Camera3D
var foco: SpotLight3D
var libro: Node3D
var rastro_libro: Node3D
var cajon: Node3D
var capullo: Node3D
var patas: Node3D
var cola: Node3D
var sonidos := {}           # nombre -> AudioStream (o Array de variantes)
var emisores: Array[AudioStreamPlayer3D] = []
var m := {}                 # marcadores por nombre

var estado: E = E.INTRO
var t_estado := 0.0
var t_total := 0.0
var paso := 0               # subpaso dentro del estado
var registro: Array = []
var rng := RandomNumberGenerator.new()

# Estado de la escena
var libro_en_mesa := true
var capullo_visible := false
var desbloqueado := false
var _t_libro_fuera := 0.0
var _marcador_activo := ""
var _ventana_hasta := 0.0
var _mostrado := false
var _ultimo_ambiental := ""
var _proximo_ambiental := 0.0
var _anim_patas: AnimationPlayer
var _anim_cola: AnimationPlayer
var _anim_capullo: AnimationPlayer
var _proxima_gota := 0.0
var _gota_malla: MeshInstance3D
var _capullo_pendiente := false
var _mirado_capullo := 0.0


func configurar(p_lab: Node3D, p_jugador: CharacterBody3D) -> void:
	lab = p_lab
	jugador = p_jugador
	cam = jugador.camera
	foco = jugador.get_node("Foco")
	if semilla != 0:
		rng.seed = semilla
	else:
		rng.randomize()
	for n in lab.find_children("M_*", "", true, false):
		m[n.name] = n
	libro = lab.get_node("Libro")
	rastro_libro = lab.find_child("RastroLibro", true, false)
	cajon = lab.find_child("CajonMovil", true, false)
	capullo = lab.get_node("Capullo")
	patas = lab.get_node("Patas")
	cola = lab.get_node("Cola")
	_anim_patas = patas.find_child("AnimationPlayer", true, false)
	_anim_cola = cola.find_child("AnimationPlayer", true, false)
	_anim_capullo = capullo.find_child("AnimationPlayer", true, false)
	for a in [_anim_patas, _anim_cola]:
		if a:
			a.animation_finished.connect(_on_anim_fin.bind(a))
	patas.visible = false
	cola.visible = false
	capullo.visible = false
	if rastro_libro:
		rastro_libro.visible = false
	_crear_gota()
	_cargar_sonidos()
	for i in 6:
		var e := AudioStreamPlayer3D.new()
		e.name = "Emisor%d" % i
		e.bus = &"Efectos"
		e.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		e.unit_size = 2.2
		e.max_distance = 22.0
		e.attenuation_filter_cutoff_hz = 9000.0
		e.attenuation_filter_db = -12.0
		e.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
		lab.add_child(e)
		emisores.append(e)
	_log("inicio", {"semilla": rng.seed})


func _cargar_sonidos():
	var a := "res://assets/audio/"
	sonidos["patas"] = load(a + "patas.ogg")
	sonidos["madera"] = load(a + "madera.ogg")
	sonidos["papel"] = load(a + "papel.ogg")
	sonidos["succion"] = load(a + "succion.ogg")
	sonidos["roce"] = [load(a + "sintetizado/roce_cola.wav"), load(a + "sintetizado/roce_cola_corto.wav")]
	sonidos["gota"] = []
	for i in 4:
		sonidos["gota"].append(load(a + "sintetizado/gota_%d.wav" % i))
	sonidos["tubo"] = load(a + "sintetizado/crujido_tubo.wav")


# --- Utilidades de atencion -------------------------------------------------

func dir_mirada() -> Vector3:
	return -cam.global_transform.basis.z


func angulo_a(p: Vector3) -> float:
	return rad_to_deg(dir_mirada().angle_to(p - cam.global_position))


func ocluido(p: Vector3) -> bool:
	var origen := cam.global_position
	var d := p - origen
	if d.length() < 0.2:
		return false
	var fin := origen + d * (1.0 - 0.12 / d.length())
	var q := PhysicsRayQueryParameters3D.create(origen, fin)
	q.exclude = [jugador.get_rid()]
	var r := jugador.get_world_3d().direct_space_state.intersect_ray(q)
	return not r.is_empty()


func en_vista(p: Vector3, margen := 0.0) -> bool:
	## Dentro del frustum (con margen angular extra) y sin oclusion.
	if margen > 0.0:
		var vp := cam.get_viewport().get_visible_rect().size
		var aspecto: float = vp.x / max(vp.y, 1.0)
		# semiangulo diagonal del frustum (conservador) + margen
		var mitad := rad_to_deg(atan(sqrt(1.0 + aspecto * aspecto) * tan(deg_to_rad(cam.fov * 0.5)))) + margen
		if angulo_a(p) > mitad:
			return false
	elif not cam.is_position_in_frustum(p):
		return false
	return not ocluido(p)


func esfera_en_vista(c: Vector3, r: float) -> bool:
	## Visible si alguno de 7 puntos de la esfera envolvente esta en el frustum y sin ocluir.
	for o in [Vector3.ZERO, Vector3(r, 0, 0), Vector3(-r, 0, 0), Vector3(0, r, 0), Vector3(0, -r, 0), Vector3(0, 0, r), Vector3(0, 0, -r)]:
		var q: Vector3 = c + o
		if cam.is_position_in_frustum(q) and not ocluido(q):
			return true
	return false


func en_haz(p: Vector3) -> bool:
	if not foco or not foco.visible:
		return false
	var dl := p - foco.global_position
	if dl.length() > foco.spot_range:
		return false
	var ang := rad_to_deg((-foco.global_transform.basis.z).angle_to(dl))
	return ang < foco.spot_angle and not ocluido(p)


func punto_visible(nombre: String) -> Vector3:
	## Punto de prueba de un marcador desplazado hacia la sala (su +X local) y algo elevado.
	var n: Node3D = m[nombre]
	return n.global_position + n.global_transform.basis.x * 0.15 + Vector3.UP * 0.06


# --- Sonido espacial ----------------------------------------------------------

func sonar(nombre: String, pos: Vector3, vol_db := 0.0, tono := 1.0, mover_a = null, dur_mov := 1.5) -> AudioStreamPlayer3D:
	var s = sonidos.get(nombre)
	if s is Array:
		s = s[rng.randi() % s.size()]
	if s == null:
		return null
	var e: AudioStreamPlayer3D = null
	for x in emisores:
		if not x.playing:
			e = x
			break
	if e == null:
		e = emisores[0]
	e.stream = s
	e.global_position = pos
	e.volume_db = vol_db + rng.randf_range(-1.5, 1.5)
	e.pitch_scale = tono * rng.randf_range(0.93, 1.07)
	e.play()
	if mover_a != null:
		var tw := create_tween()
		tw.tween_property(e, "global_position", mover_a, dur_mov).set_trans(Tween.TRANS_SINE)
	_log("sonido", {"nombre": nombre, "pos": pos, "angulo_jugador": snapped(angulo_a(pos), 1)})
	return e


# --- Ciclo --------------------------------------------------------------------

func _process(delta):
	if lab == null or get_tree().paused:
		return
	t_estado += delta
	t_total += delta
	match estado:
		E.INTRO: _intro()
		E.PATAS: _patas()
		E.PAPEL: _papel()
		E.LIBRO: _libro()
		E.COLA: _cola()
		E.CAPULLO: _capullo()
		E.DESBLOQUEO: _desbloqueo()
		E.LIBRE: _libre()
	if _capullo_pendiente:
		_intentar_mostrar_capullo()
	if capullo_visible:
		_gotear()
	# Fallback global: nunca quedarse bloqueado
	if not desbloqueado and t_total > limite_total and estado < E.DESBLOQUEO:
		_log("fallback_global", {"estado": NOMBRES[estado]})
		if estado <= E.LIBRO and libro_en_mesa:
			pass   # el libro solo desaparece fuera de vista; se reintenta en LIBRE
		_capullo_pendiente = not capullo_visible
		_cambiar(E.DESBLOQUEO)


func _cambiar(nuevo: E) -> void:
	_log("estado", {"de": NOMBRES[estado], "a": NOMBRES[nuevo]})
	estado = nuevo
	t_estado = 0.0
	paso = 0
	_mostrado = false


func _intro():
	if paso == 0:
		paso = 1
		_ventana_hasta = rng.randf_range(6.0, 8.0)
	elif t_estado > _ventana_hasta:
		_cambiar(E.PATAS)


func _patas():
	# Correteo detras, que se desplaza hacia el mueble bajo; pausa; crujido de cajon.
	if paso == 0:
		paso = 1
		var ini: Vector3 = m["M_SonidoDetras"].global_position
		var fin: Vector3 = m["M_CajonBajo"].global_position + Vector3(0.3, -0.6, 0.1)
		sonar("patas", ini, -2.0, 1.0, fin, 1.8)
	elif paso == 1 and t_estado > 2.6:
		paso = 2
		sonar("madera", m["M_CajonBajo"].global_position, 0.0, 1.0)
		if cajon:
			var tw := create_tween()
			var p0 := cajon.position
			tw.tween_property(cajon, "position", p0 + Vector3(0, 0, -0.035), 0.12).set_delay(0.5)
			tw.tween_property(cajon, "position", p0 + Vector3(0, 0, -0.05), 0.5).set_delay(0.9)
		_ventana_hasta = t_estado + 9.0
	elif paso == 2:
		if angulo_a(m["M_CajonBajo"].global_position) < 40.0:
			_log("giro_hacia_sonido", {"t": snapped(t_estado, 0.1)})
			paso = 3
			_ventana_hasta = max(t_estado + 1.6, 7.5)
		elif t_estado > _ventana_hasta:
			_log("sin_giro_timeout", {})
			_cambiar(E.PAPEL)
	elif paso == 3 and t_estado > _ventana_hasta:
		_cambiar(E.PAPEL)


func _elegir_marcador(candidatos: Array, evitar_centro := 25.0) -> String:
	## Prefiere marcadores fuera del centro de la mirada (para que el jugador gire hacia ellos).
	var buenos := []
	for c in candidatos:
		if not m.has(c):
			continue
		var a := angulo_a(punto_visible(c))
		if a > evitar_centro + 10.0:
			buenos.append(c)
	if buenos.is_empty():
		# todos estan en el centro: el mas periferico
		var mejor := ""
		var amax := -1.0
		for c in candidatos:
			var a := angulo_a(punto_visible(c))
			if a > amax:
				amax = a
				mejor = c
		return mejor
	return buenos[rng.randi() % buenos.size()]


func _papel():
	if paso == 0:
		paso = 1
		_marcador_activo = _elegir_marcador(["M_PatasPrensaA", "M_PatasPrensaB"])
		var central := angulo_a(punto_visible(_marcador_activo)) < 25.0
		if central:
			_marcador_activo = _elegir_marcador(["M_PatasPrensaA", "M_PatasPrensaB", "M_PatasCajonera", "M_PatasBanco"])
		sonar("papel", m[_marcador_activo].global_position + Vector3.UP * 0.1, -1.0)
		_trozo_papel(m[_marcador_activo])
		_ventana_hasta = t_estado + 5.0
		_log("ventana_patas", {"marcador": _marcador_activo, "angulo": snapped(angulo_a(punto_visible(_marcador_activo)), 1)})
	elif paso == 1:
		var p := punto_visible(_marcador_activo)
		var a := angulo_a(p)
		# entra por la periferia del campo: las patas ya estan saliendo cuando llega el haz
		if not _mostrado and a < 48.0 and en_vista(p) and t_estado > 0.4:
			_asomar_patas(_marcador_activo, rng.randf_range(0.9, 1.3))
			_mostrado = true
			paso = 2
			_ventana_hasta = max(t_estado + 2.0, 7.5)
		elif t_estado > _ventana_hasta:
			_log("patas_no_vistas", {})
			paso = 2
			_ventana_hasta = max(t_estado + 1.0, 7.0)
	elif paso == 2 and t_estado > _ventana_hasta:
		_cambiar(E.LIBRO)


func _libro():
	var p := libro.global_position + Vector3.UP * 0.05
	var visto := esfera_en_vista(p, 0.2)
	if paso == 0:
		paso = 1
		_t_libro_fuera = 0.0
	if paso == 1:
		if not visto:
			_t_libro_fuera += get_process_delta_time()
			if _t_libro_fuera > 0.35:
				_ocultar_libro_fuera_de_vista()
				paso = 3
				_ventana_hasta = t_estado + rng.randf_range(4.5, 6.0)
		else:
			_t_libro_fuera = 0.0
			if t_estado > 7.0 and t_estado - get_process_delta_time() <= 7.0:
				# insiste en mirar el libro: estimulo en otra direccion
				var opciones := ["M_Puerta", "M_CajonBajo", "M_PatasCajonera"]
				var mk := _elegir_marcador(opciones, 40.0)
				sonar("madera" if mk == "M_CajonBajo" else "patas", m[mk].global_position, 0.0)
				_log("distraccion_libro", {"marcador": mk})
			elif t_estado > 15.0:
				_arrastrar_libro()
				paso = 3
				_ventana_hasta = t_estado + 4.0
	elif paso == 3 and t_estado > _ventana_hasta:
		_cambiar(E.COLA)


func _cola():
	if paso == 0:
		paso = 1
		_marcador_activo = _elegir_marcador(["M_ColaTuboA", "M_ColaTuboB"])
		sonar("roce", m[_marcador_activo].global_position + Vector3.UP * 0.15, -1.0)
		_ventana_hasta = t_estado + 5.0
		_log("ventana_cola", {"marcador": _marcador_activo})
	elif paso == 1:
		var p := punto_visible(_marcador_activo)
		if not _mostrado and t_estado > 0.3 and angulo_a(p) < 50.0 and en_vista(p):
			_deslizar_cola(_marcador_activo, rng.randf_range(1.0, 1.3))
			_mostrado = true
			paso = 2
			_ventana_hasta = max(t_estado + 1.8, 7.0)
		elif t_estado > _ventana_hasta:
			_log("cola_no_vista", {})
			paso = 2
			_ventana_hasta = max(t_estado + 0.8, 6.5)
	elif paso == 2 and t_estado > _ventana_hasta:
		_cambiar(E.CAPULLO)


func _capullo():
	if paso == 0:
		paso = 1
		_capullo_pendiente = true
	elif paso == 1:
		if capullo_visible:
			paso = 2
			_ventana_hasta = t_estado + 10.0
			_mirado_capullo = 0.0
		elif t_estado > 12.0:
			_log("capullo_aplazado", {})
			_cambiar(E.DESBLOQUEO)
	elif paso == 2:
		if angulo_a(capullo.global_position + Vector3.DOWN * 0.35) < 28.0:
			_mirado_capullo += get_process_delta_time()
		if _mirado_capullo > 1.8 or t_estado > _ventana_hasta:
			_log("capullo_descubierto" if _mirado_capullo > 1.8 else "capullo_no_mirado", {})
			_cambiar(E.DESBLOQUEO)


func _intentar_mostrar_capullo():
	var p := capullo.global_position + Vector3.DOWN * 0.35
	if not esfera_en_vista(p, 0.45):
		capullo.visible = true
		capullo_visible = true
		_capullo_pendiente = false
		if _anim_capullo:
			var nombres := _anim_capullo.get_animation_list()
			if nombres.size() > 0:
				var an := _anim_capullo.get_animation(nombres[0])
				an.loop_mode = Animation.LOOP_LINEAR
				_anim_capullo.play(nombres[0])
		sonar("succion", m["M_Arriba"].global_position, 0.0)
		_proxima_gota = t_total + 1.2
		_log("capullo_aparece_fuera_de_vista", {"angulo": snapped(angulo_a(p), 1)})


func _desbloqueo():
	if paso == 0:
		paso = 1
		jugador.desbloquear_movimiento(2.5)
		desbloqueado = true
		_proximo_ambiental = t_total + rng.randf_range(10.0, 16.0)
		_log("movimiento_desbloqueado", {"t_total": snapped(t_total, 0.1)})
		_cambiar(E.LIBRE)


func _libre():
	# Reintentos pendientes del guion
	if libro_en_mesa:
		var p := libro.global_position + Vector3.UP * 0.05
		if not esfera_en_vista(p, 0.3) and (cam.global_position - p).length() > 1.2:
			_ocultar_libro_fuera_de_vista()
	if t_total < _proximo_ambiental:
		return
	_proximo_ambiental = t_total + rng.randf_range(14.0, 30.0)
	var tipos := ["patas", "madera", "papel", "roce", "tubo", "periferia_patas", "periferia_cola"]
	tipos.erase(_ultimo_ambiental)
	var tipo: String = tipos[rng.randi() % tipos.size()]
	_ultimo_ambiental = tipo
	match tipo:
		"periferia_patas", "periferia_cola":
			var lista := ["M_PatasPrensaA", "M_PatasPrensaB", "M_PatasCajonera", "M_PatasBanco"] if tipo == "periferia_patas" else ["M_ColaTuboA", "M_ColaTuboB"]
			var elegido := ""
			for c in lista:
				var pv := punto_visible(c)
				var a := angulo_a(pv)
				if a > 22.0 and a < 42.0 and en_vista(pv) and (pv - cam.global_position).length() < 6.0:
					elegido = c
					break
			if elegido == "":
				# nadie en la periferia: solo sonido desde detras
				_sonido_detras("patas" if tipo == "periferia_patas" else "roce")
			elif tipo == "periferia_patas":
				_asomar_patas(elegido, rng.randf_range(1.3, 1.7))
				sonar("patas", m[elegido].global_position, -8.0, 1.2)
			else:
				_deslizar_cola(elegido, rng.randf_range(1.3, 1.6))
				sonar("roce", m[elegido].global_position, -6.0)
		"madera":
			var mk := _elegir_marcador(["M_CajonBajo", "M_PatasCajonera", "M_Puerta"], 60.0)
			sonar("madera", m[mk].global_position + Vector3.UP * 0.5, -3.0, rng.randf_range(0.85, 1.1))
		"tubo":
			sonar("tubo", m["M_AmbienteTubos"].global_position + Vector3(0, 1.0, 0), -8.0, rng.randf_range(0.8, 1.2))
		_:
			_sonido_detras(tipo)


func _sonido_detras(nombre: String):
	var cands := []
	for k in m.keys():
		if k.begins_with("M_Patas") or k.begins_with("M_Cola") or k in ["M_SonidoDetras", "M_CajonBajo", "M_BajoBanco", "M_Puerta"]:
			if angulo_a(m[k].global_position) > 95.0:
				cands.append(k)
	if cands.is_empty():
		cands = ["M_SonidoDetras"]
	var k: String = cands[rng.randi() % cands.size()]
	var p: Vector3 = m[k].global_position + Vector3.UP * 0.1
	var lateral := cam.global_transform.basis.x * rng.randf_range(-1.0, 1.0)
	sonar(nombre, p, -4.0, rng.randf_range(0.85, 1.15), p + lateral, 1.4)


# --- Acciones fisicas ---------------------------------------------------------

func _asomar_patas(marcador: String, velocidad: float):
	if _anim_patas == null or _anim_patas.is_playing():
		return
	patas.global_transform = m[marcador].global_transform
	patas.visible = true
	var lista := _anim_patas.get_animation_list()
	_anim_patas.play(lista[0], -1, velocidad)
	_anim_patas.seek(0.0, true)
	_log("patas_asoman", {"marcador": marcador, "velocidad": snapped(velocidad, 0.01),
		"duracion_visible": snapped(0.62 / velocidad, 0.01), "en_haz": en_haz(punto_visible(marcador))})


func _deslizar_cola(marcador: String, velocidad: float):
	if _anim_cola == null or _anim_cola.is_playing():
		return
	cola.global_transform = m[marcador].global_transform
	cola.visible = true
	var lista := _anim_cola.get_animation_list()
	_anim_cola.play(lista[0], -1, velocidad)
	_anim_cola.seek(0.0, true)
	_log("cola_se_desliza", {"marcador": marcador, "velocidad": snapped(velocidad, 0.01),
		"en_haz": en_haz(punto_visible(marcador))})


func _on_anim_fin(_n, a: AnimationPlayer):
	if a == _anim_patas:
		patas.visible = false
	elif a == _anim_cola:
		cola.visible = false


func _ocultar_libro_fuera_de_vista():
	if not libro_en_mesa:
		return
	var p := libro.global_position
	var visto := esfera_en_vista(p + Vector3.UP * 0.05, 0.2)
	libro.visible = false
	libro_en_mesa = false
	if rastro_libro:
		rastro_libro.visible = true
	sonar("papel", m["M_BajoBanco"].global_position, -7.0, 0.8)
	_log("libro_oculto_fuera_de_vista", {"estaba_en_vista": visto, "angulo": snapped(angulo_a(p), 1)})


func _arrastrar_libro():
	## El jugador no deja de mirarlo: algo tira de el hacia el hueco tras el banco.
	if not libro_en_mesa:
		return
	libro_en_mesa = false
	sonar("papel", libro.global_position, 2.0, 1.15)
	sonar("patas", m["M_BajoBanco"].global_position, -6.0, 1.2)
	var tw := create_tween()
	var p0 := libro.position
	tw.tween_property(libro, "position", p0 + Vector3(0.02, 0.0, -0.06), 0.18).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(libro, "position", p0 + Vector3(0.12, 0.0, -0.5), 0.32).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(libro, "rotation", libro.rotation + Vector3(0.0, 0.6, 0.0), 0.32)
	tw.tween_property(libro, "position", p0 + Vector3(0.14, -0.8, -0.56), 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		libro.visible = false
		if rastro_libro:
			rastro_libro.visible = true)
	_log("libro_arrastrado_a_la_vista", {"t": snapped(t_estado, 0.1)})


func _trozo_papel(marcador: Node3D):
	## Deja un jiron de papel en el suelo junto a la ranura (huella causal del rasgado).
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(0.09, 0.06)
	mi.mesh = pm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.55, 0.48, 0.34)
	mat.roughness = 0.8
	mi.material_override = mat
	lab.add_child(mi)
	mi.global_position = marcador.global_position + marcador.global_transform.basis.x * rng.randf_range(0.12, 0.25) + Vector3(0, 0.003, rng.randf_range(-0.1, 0.1))
	mi.rotation.y = rng.randf_range(0, TAU)


func _crear_gota():
	_gota_malla = MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.006; sm.height = 0.02
	sm.radial_segments = 8; sm.rings = 4
	_gota_malla.mesh = sm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.8, 0.78, 0.68)
	mat.roughness = 0.05
	_gota_malla.material_override = mat
	_gota_malla.visible = false
	lab.add_child(_gota_malla)


func _gotear():
	if t_total < _proxima_gota:
		return
	_proxima_gota = t_total + rng.randf_range(1.4, 3.8)
	var ini := capullo.global_position + Vector3(rng.randf_range(-0.04, 0.04), -0.6, rng.randf_range(-0.04, 0.04))
	var fin := Vector3(ini.x, 0.005, ini.z)
	_gota_malla.global_position = ini
	_gota_malla.visible = true
	var caida := sqrt(2.0 * (ini.y - fin.y) / 9.8)
	var tw := create_tween()
	tw.tween_property(_gota_malla, "global_position", fin, caida).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		_gota_malla.visible = false
		sonar_silencioso("gota", fin, -10.0))


func sonar_silencioso(nombre: String, pos: Vector3, vol: float):
	## Igual que sonar() pero sin registrar (las gotas son continuas).
	var s = sonidos.get(nombre)
	if s is Array:
		s = s[rng.randi() % s.size()]
	for x in emisores:
		if not x.playing:
			x.stream = s
			x.global_position = pos
			x.volume_db = vol + rng.randf_range(-3, 1)
			x.pitch_scale = rng.randf_range(0.85, 1.2)
			x.play()
			return


func _log(nombre: String, datos: Dictionary):
	var r := {"t": snapped(t_total, 0.01), "estado": NOMBRES[estado], "evento": nombre, "datos": datos}
	registro.append(r)
	evento.emit(nombre, datos)
	print("DIRECTOR t=%.2f [%s] %s %s" % [t_total, NOMBRES[estado], nombre, str(datos)])
