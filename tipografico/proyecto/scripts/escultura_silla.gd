extends Node3D
## Construye la silla de palabras a partir de la geometría guía exportada por Blender.
## - Cada pieza (pata, poste, husillo, travesaño...) se recorre con líneas de escritura tangentes a su
##   contorno, en leve espiral, con palabras de su campo semántico (lexicon_silla.json).
## - Varias capas finas dan volumen; los huecos entre palabras dan porosidad.
## - El asiento es un trenzado de líneas en dos direcciones.
## - Los extremos libres se disgregan en letras sueltas que se alejan con el viento.
## - Todo va en un único MultiMesh (1 lote de tinta + 1 lote de sombra); la animación vive en el shader.
## - Semilla determinista: misma densidad -> mismas palabras en las mismas posiciones.

signal construida(info: Dictionary)

const GUIA := "res://assets/silla/silla_guia.json"
const LEXICO := "res://assets/silla/lexicon_silla.json"
const ATLAS := {
	"pluma": ["res://assets/atlas/atlas_pluma.png", "res://assets/atlas/atlas_pluma.json"],
	"fuente": ["res://assets/atlas/atlas_fuente.png", "res://assets/atlas/atlas_fuente.json"],
}
## alto de celda (m; la altura x de la letra es ~alto/2,9), hueco, capas radiales [desplazamiento, prob., volatilidad],
## fragmentos que emanan, letras del halo por extremo libre y letras sueltas en el aire alrededor
const DENSIDADES := {
	"baja": {"alto": 0.045, "hueco": 0.1, "capas": [[0.0, 1.0, 0.0], [0.55, 0.75, 0.16]], "fragmentos": 200, "halo": 8, "aire": 260},
	"media": {"alto": 0.032, "hueco": 0.08, "capas": [[0.0, 1.0, 0.0], [0.5, 0.9, 0.14], [-0.3, 0.8, 0.06]], "fragmentos": 380, "halo": 12, "aire": 520},
	"alta": {"alto": 0.024, "hueco": 0.06, "capas": [[0.0, 1.0, 0.0], [0.45, 1.0, 0.12], [-0.3, 0.9, 0.06], [0.95, 0.6, 0.22]], "fragmentos": 700, "halo": 18, "aire": 900},
}
const SEMANTICA := {
	"patas": ["pata", "soporte", "apoyo", "pata", "soporte", "mueble"],
	"respaldo": ["respaldo", "apoyo", "espalda", "respaldo", "descansar", "apoyarse"],
	"asiento": ["asiento", "sentadero", "superficie", "sentarse", "asiento", "silla"],
	"travesaño": ["travesaño", "unión", "refuerzo", "unión", "travesaño", "levantarse"],
	"copete": ["silla", "chair", "chaise", "sedia", "Stuhl", "cadeira"],
	"halo": ["sillita", "sillería", "sillón", "butaca", "taburete", "banco", "descansar", "sentarse"],
}
const NEXOS := ["y", "la", "el", "una", "que", "en"]

@export var densidad := "baja"
@export var caligrafia := "pluma"
@export var render := "tinta"          ## tinta (multiplicativa) | recorte (opaca con recorte alfa)
@export var semilla := 1913
## Estilo de disposición de la variante activa (claves opcionales que sustituyen a las de DENSIDADES:
## hueco, capas, fragmentos, halo, aire, y además giro, inclinacion, aire_radio, alto_mult, viento).
var estilo: Dictionary = {}
var factor_densidad := 1.0          ## multiplica líneas de escritura, trenzado y letras sueltas
var factor_tamano := 1.0            ## multiplica el tamaño de las palabras

var mm: MultiMesh
var tinta_mi: MultiMeshInstance3D
var sombra_mi: MultiMeshInstance3D
var mat_tinta: ShaderMaterial
var mat_recorte: ShaderMaterial
var mat_sombra: ShaderMaterial
var registro: Array = []                ## [id, palabra, componente, pieza, posicion_base]
var info := {}

var _rng := RandomNumberGenerator.new()
var _atlas_idx := {}
var _atlas_cols := 8.0
var _atlas_filas := 32.0
var _xf: Array[Transform3D] = []
var _cd: PackedColorArray = []
var _viento := Vector3(0.62, 0.5, -0.28).normalized()


func construir() -> void:
	var t0 := Time.get_ticks_msec()
	_rng.seed = semilla
	_xf.clear(); _cd.clear(); registro.clear()
	var guia: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GUIA))
	var at: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ATLAS[caligrafia][1]))
	_atlas_idx = at["palabras"]
	_atlas_cols = at["columnas"]; _atlas_filas = at["filas"]
	var d: Dictionary = (DENSIDADES[densidad] as Dictionary).duplicate(true)
	for k in estilo:
		d[k] = estilo[k]
	var fdn: float = clamp(factor_densidad, 0.2, 3.0)
	d["alto"] = float(d["alto"]) * float(d.get("alto_mult", 1.0)) * clamp(factor_tamano, 0.3, 3.0)
	d["fd"] = fdn
	if fdn < 1.0:
		d["hueco"] = clamp(float(d["hueco"]) + (1.0 - fdn) * 0.45, 0.0, 0.92)
	for k in ["fragmentos", "halo", "aire"]:
		d[k] = int(round(float(d[k]) * fdn))
	_viento = (d.get("viento", Vector3(0.62, 0.5, -0.28)) as Vector3).normalized()
	var n_por := {}
	for p in guia["piezas"]:
		var antes := _xf.size()
		_pieza(p, d)
		n_por[p["componente"]] = n_por.get(p["componente"], 0) + _xf.size() - antes
	var antes_asiento := _xf.size()
	_asiento(guia["asiento"], d)
	n_por["asiento_trenzado"] = _xf.size() - antes_asiento
	var antes_halo := _xf.size()
	for p in guia["piezas"]:
		_halo(p, d)
	n_por["halo"] = _xf.size() - antes_halo
	var n_estructura := _xf.size()
	_fragmentos(d)
	n_por["fragmentos"] = _xf.size() - n_estructura
	var antes_aire := _xf.size()
	_aire(d)
	n_por["aire"] = _xf.size() - antes_aire
	_crear_multimesh(at)
	info = {"densidad": densidad, "caligrafia": caligrafia, "render": render, "instancias": _xf.size(),
		"por_componente": n_por, "ms_construccion": Time.get_ticks_msec() - t0, "alto_palabra_m": d["alto"]}
	print("ESCULTURA ", JSON.stringify(info))
	construida.emit(info)


# ------------------------------------------------------------------ utilidades
func _palabra(lista: Array) -> String:
	if _rng.randf() < 0.1:
		return NEXOS[_rng.randi() % NEXOS.size()]
	return lista[_rng.randi() % lista.size()]


func _celda(palabra: String) -> Dictionary:
	var vs: Array = _atlas_idx.get(palabra, _atlas_idx.get("silla"))
	return vs[_rng.randi() % vs.size()]


func _anadir(pos: Vector3, eje_x: Vector3, normal: Vector3, alto: float, celda: Dictionary,
		vol: float, tinta: float, palabra: String, comp: String, pieza: String, fragmento := false) -> float:
	var ancho: float = alto * float(celda["aspecto"])
	var z := normal.normalized()
	var x := (eje_x - z * eje_x.dot(z)).normalized()
	var y := z.cross(x).normalized()
	if y.y < -0.2:                      # nunca cabeza abajo: se invierte el sentido de escritura
		x = -x
		y = -y
	var b := Basis(x * ancho, y * alto, z)
	_xf.append(Transform3D(b, pos))
	var r := float(celda["indice"]) + float(celda["fraccion"]) * 0.999
	_cd.append(Color(r, _rng.randf(), clamp(vol, 0.0, 1.0) + (2.0 if fragmento else 0.0), clamp(tinta, 0.0, 1.0)))
	registro.append([_xf.size() - 1, palabra, comp, pieza, pos])
	return ancho


## Marco de transporte paralelo a lo largo de la polilínea de la pieza.
func _marcos(pts: Array) -> Array:
	var n := pts.size()
	var P: Array[Vector3] = []
	for v in pts:
		P.append(Vector3(v[0], v[1], v[2]))
	var T: Array[Vector3] = []
	for i in n:
		var a: Vector3 = P[max(i - 1, 0)]
		var b: Vector3 = P[min(i + 1, n - 1)]
		T.append((b - a).normalized())
	var ref := Vector3.UP if abs(T[0].dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
	var N: Array[Vector3] = [(ref - T[0] * ref.dot(T[0])).normalized()]
	for i in range(1, n):
		var nn: Vector3 = N[i - 1] - T[i] * N[i - 1].dot(T[i])
		N.append(nn.normalized())
	var S := [0.0]
	for i in range(1, n):
		S.append(S[i - 1] + P[i].distance_to(P[i - 1]))
	return [P, T, N, S]


func _en(m: Array, s: float) -> Array:
	var P: Array = m[0]; var T: Array = m[1]; var N: Array = m[2]; var S: Array = m[3]
	var i := clampi(int(s / max(S[S.size() - 1], 1e-6) * (S.size() - 1)), 0, S.size() - 2)
	while i < S.size() - 2 and S[i + 1] < s:
		i += 1
	while i > 0 and S[i] > s:
		i -= 1
	var f: float = clamp((s - S[i]) / max(S[i + 1] - S[i], 1e-6), 0.0, 1.0)
	var t: Vector3 = (T[i] as Vector3).lerp(T[i + 1], f).normalized()
	var nn: Vector3 = (N[i] as Vector3).lerp(N[i + 1], f)
	nn = (nn - t * nn.dot(t)).normalized()
	return [(P[i] as Vector3).lerp(P[i + 1], f), t, nn, t.cross(nn)]


# ------------------------------------------------------------------ piezas tubulares
func _pieza(p: Dictionary, d: Dictionary) -> void:
	var m := _marcos(p["puntos"])
	var L: float = p["longitud"]
	var radios: Array = p["radios"]
	var comp: String = p["componente"]
	var nombre: String = p["nombre"]
	var lista: Array = SEMANTICA["copete" if nombre == "copete" else comp]
	var alto_base: float = d["alto"]
	var r_med := 0.0
	for r in radios:
		r_med += r
	r_med /= radios.size()
	# líneas de escritura alrededor de la pieza: separación ~2,4 alturas x
	var fdn: float = d["fd"]
	var k := clampi(int(round(TAU * r_med / (alto_base * 0.42) * minf(fdn, 1.6))), 2 if fdn < 0.7 else 3, 18)
	var giro_max: float = d.get("giro", 5.0)
	var incl: float = d.get("inclinacion", 0.3)
	var libres: Array = p["extremos_libres"]
	var capas: Array = d["capas"]                   # [desplazamiento radial, probabilidad, volatilidad extra]
	for capa in capas:
		for j in k:
			var theta0 := TAU * (j + _rng.randf_range(-0.3, 0.3)) / k + (PI / k if capa[0] != 0.0 else 0.0)
			var giro := _rng.randf_range(-giro_max, giro_max)   # rad/m: espiral suave, como un zarcillo
			var s := _rng.randf_range(0.0, alto_base * 2.0)
			var secuencia := _rng.randi() % lista.size()
			while s < L:
				var palabra: String
				if _rng.randf() < 0.1:
					palabra = NEXOS[_rng.randi() % NEXOS.size()]
				else:
					palabra = lista[secuencia % lista.size()]
					secuencia += 1
				var alto := alto_base * _rng.randf_range(0.82, 1.15) * (0.8 if r_med < 0.008 else 1.0)
				var celda := _celda(palabra)
				var ancho: float = alto * float(celda["aspecto"])
				var hueco: bool = _rng.randf() < float(d["hueco"]) or _rng.randf() > capa[1]
				var sc := s + ancho * 0.5
				if sc + ancho * 0.45 > L:
					break
				if not hueco:
					var fr := _en(m, sc)
					var ri: float = radios[clampi(int(sc / L * (radios.size() - 1)), 0, radios.size() - 1)]
					var th := theta0 + giro * sc
					var radial: Vector3 = (fr[2] as Vector3) * cos(th) + (fr[3] as Vector3) * sin(th)
					var circ: Vector3 = -(fr[2] as Vector3) * sin(th) + (fr[3] as Vector3) * cos(th)
					var dir_linea: Vector3 = ((fr[1] as Vector3) + circ * giro * ri).normalized()
					# periferia: cerca de los extremos libres la pieza se abre en letras sueltas
					var e := 0.0
					if libres[0]:
						e = max(e, 1.0 - smoothstep(0.0, 0.15, sc))
					if libres[1]:
						e = max(e, 1.0 - smoothstep(0.0, 0.15, L - sc))
					var pos0: Vector3 = fr[0]
					if pos0.y < 0.06:
						e *= 0.5                                  # los pies se apoyan: se deshacen menos
					var dr: float = capa[0] + _rng.randf_range(-0.12, 0.14) + e * _rng.randf_range(0.6, 3.2)
					var pos: Vector3 = pos0 + radial * ri * (1.0 + dr) + _viento * e * e * _rng.randf_range(0.0, 0.05)
					# pequeña inclinación fuera del plano tangente y giro sobre la normal: paralaje real
					var normal := radial.rotated(dir_linea, _rng.randf_range(-incl, incl))
					var ex := dir_linea.rotated(normal.normalized(), _rng.randf_range(-incl, incl) / 3.0 + e * _rng.randf_range(-0.8, 0.8))
					var vol: float = 0.04 + 0.1 * pow(_rng.randf(), 3.0) + float(capa[2]) + e * 0.55
					if _rng.randf() < 0.06:
						vol += _rng.randf_range(0.3, 0.6)          # minoría que se separa claramente
					var tinta := _rng.randf_range(0.78, 1.0) * (1.0 - 0.55 * e) * (0.8 if capa[0] != 0.0 else 1.0)
					_anadir(pos, ex, normal, alto, celda, vol, tinta, palabra, comp, nombre)
				s += ancho + alto * _rng.randf_range(0.03, 0.22)


# ------------------------------------------------------------------ asiento trenzado
func _asiento(a: Dictionary, d: Dictionary) -> void:
	var E: Array[Vector3] = []
	for v in a["esquinas"]:
		E.append(Vector3(v[0], v[1], v[2]))
	var conc: float = a["concavidad"]
	var alto_base: float = d["alto"]
	var lista: Array = SEMANTICA["asiento"]
	var sep: float = alto_base * 0.5 / clampf(float(d["fd"]), 0.4, 2.5)
	for familia in 2:
		# familia 0: líneas de izquierda a derecha (v constante); familia 1: de delante atrás (u constante)
		var lado := E[0].distance_to(E[3]) if familia == 0 else E[0].distance_to(E[1])
		var nl := int(lado / sep)
		for li in nl:
			var q := (li + 0.5 + _rng.randf_range(-0.15, 0.15)) / nl
			var largo := E[0].distance_to(E[1]) if familia == 0 else E[0].distance_to(E[3])
			var s := _rng.randf_range(0.0, alto_base * 1.5)
			var n_pal := 0
			while s < largo:
				var palabra := _palabra(lista)
				var alto := alto_base * _rng.randf_range(0.85, 1.12)
				var celda := _celda(palabra)
				var ancho: float = alto * float(celda["aspecto"])
				var c := s + ancho * 0.5
				if c + ancho * 0.45 > largo:
					break
				if _rng.randf() > d["hueco"] * 0.8:
					var w := c / largo
					var u := w if familia == 0 else q
					var v := q if familia == 0 else w
					var pos := _bilineal(E, u, v)
					pos.y -= conc * sin(PI * u) * sin(PI * v)
					pos.y += (0.0018 if (n_pal + li + familia) % 2 == 0 else -0.0012)   # por encima / por debajo
					var p2 := _bilineal(E, u + (0.01 if familia == 0 else 0.0), v + (0.01 if familia == 1 else 0.0))
					var dir := (p2 - _bilineal(E, u, v)).normalized()
					# borde del asiento: más abierto
					var borde: float = 1.0 - smoothstep(0.0, 0.12, min(min(u, 1.0 - u), min(v, 1.0 - v)))
					var normal := Vector3.UP.rotated(dir, _rng.randf_range(-0.12, 0.12))
					var ex := dir.rotated(normal, _rng.randf_range(-0.07, 0.07))
					var vol := 0.04 + 0.08 * pow(_rng.randf(), 3.0) + borde * 0.12
					_anadir(pos, ex, normal, alto, celda, vol, _rng.randf_range(0.7, 0.95), palabra, "asiento", "asiento_trenzado")
					n_pal += 1
				s += ancho + alto * _rng.randf_range(0.1, 0.5)


func _bilineal(E: Array[Vector3], u: float, v: float) -> Vector3:
	return (E[0].lerp(E[1], u)).lerp(E[3].lerp(E[2], u), v)


# ------------------------------------------------------------------ disgregación en los extremos altos
func _halo(p: Dictionary, d: Dictionary) -> void:
	var libres: Array = p["extremos_libres"]
	var pts: Array = p["puntos"]
	for lado in 2:
		if not libres[lado]:
			continue
		var v: Array = pts[0] if lado == 0 else pts[pts.size() - 1]
		var extremo := Vector3(v[0], v[1], v[2])
		if extremo.y < 0.3:
			continue
		var n: int = d["halo"]
		for i in n:
			var dist := -log(1.0 - _rng.randf() * 0.95) * 0.11
			var lateral := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * (0.02 + dist * 0.45)
			var pos := extremo + _viento * dist + lateral
			var palabra: String = SEMANTICA["halo"][_rng.randi() % SEMANTICA["halo"].size()] if _rng.randf() < 0.5 else _fragmento_letra()
			var celda := _celda(palabra)
			var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.4, 1), _rng.randf_range(-1, 1)).normalized()
			var ex := normal.cross(Vector3.UP).normalized().rotated(normal, _rng.randf_range(-1.2, 1.2))
			var alto: float = d["alto"] * _rng.randf_range(0.55, 0.85)
			var tinta: float = 0.85 * exp(-dist / 0.22)
			_anadir(pos, ex, normal, alto, celda, 0.5, tinta, palabra, "halo", p["nombre"])


func _fragmento_letra() -> String:
	var f := ["e", "l", "c", "o", "s", "a", "ll", "ee", "ce"]
	return f[_rng.randi() % f.size()]


# ------------------------------------------------------------------ letras que emanan y se pierden
func _fragmentos(d: Dictionary) -> void:
	var n: int = d["fragmentos"]
	var total := _xf.size()
	for i in n:
		# nacen sobre la propia escultura, preferentemente arriba y en la periferia
		var j := _rng.randi() % total
		if _rng.randf() < 0.5:                       # ligera preferencia por la mitad alta
			var k := _rng.randi() % total
			if _xf[k].origin.y > _xf[j].origin.y:
				j = k
		var pos := _xf[j].origin + Vector3(_rng.randf_range(-0.02, 0.02), _rng.randf_range(0, 0.03), _rng.randf_range(-0.02, 0.02))
		var palabra := _fragmento_letra() if _rng.randf() < 0.7 else _palabra(SEMANTICA["halo"])
		var celda := _celda(palabra)
		var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)).normalized()
		var ex := normal.cross(Vector3.UP).normalized()
		if ex.length() < 0.1:
			ex = Vector3.RIGHT
		var alto: float = d["alto"] * _rng.randf_range(0.6, 0.95)
		_anadir(pos, ex, normal, alto, celda, 1.0, _rng.randf_range(0.5, 0.8), palabra, "fragmento", "aire", true)


# ------------------------------------------------------------------ letras sueltas en el aire
## Campo escaso de bucles y letras sueltas alrededor de la silla, más denso cerca de ella y a sotavento,
## en tinta pálida. Derivan lentamente (ciclo de fragmento) y nunca forman una nube uniforme.
func _aire(d: Dictionary) -> void:
	var n: int = d["aire"]
	var lateral := _viento.cross(Vector3.UP).normalized()
	for i in n:
		var a := _rng.randf()
		var dist := 0.12 + pow(a, 1.6) * float(d.get("aire_radio", 2.2))
		var ang := _rng.randf() * TAU
		var pos := Vector3(cos(ang) * dist, 0.0, sin(ang) * dist * 0.8)
		pos += Vector3(_viento.x, 0, _viento.z) * dist * 0.5                  # deriva hacia sotavento
		pos.y = clamp(0.5 + _rng.randfn(0.35, 0.45) + pos.dot(_viento) * 0.25, 0.04, 2.3)
		if d.get("aire_subida", false):
			# columna que asciende desde la silla: más letras arriba y más cerca del eje
			pos = Vector3(pos.x * 0.45, 0.35 + pow(_rng.randf(), 0.8) * 2.1, pos.z * 0.45)
		pos += Vector3(0.0, 0.0, 0.02)
		var palabra := _fragmento_letra() if _rng.randf() < 0.85 else _palabra(SEMANTICA["halo"])
		var celda := _celda(palabra)
		var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.5, 0.5), _rng.randf_range(-1, 1)).normalized()
		var ex := (_viento + lateral * _rng.randf_range(-0.6, 0.6) + Vector3(0, _rng.randf_range(-0.3, 0.3), 0)).normalized()
		var alto: float = d["alto"] * _rng.randf_range(0.5, 0.85)
		var tinta := _rng.randf_range(0.28, 0.6) * (1.0 - 0.45 * smoothstep(0.6, 2.4, dist))
		_anadir(pos, ex, normal, alto, celda, 1.0, tinta, palabra, "aire", "aire", true)


# ------------------------------------------------------------------ MultiMesh y materiales
func _crear_multimesh(at: Dictionary) -> void:
	for c in get_children():
		c.queue_free()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	mm = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = false
	mm.mesh = quad
	mm.instance_count = _xf.size()
	for i in _xf.size():
		mm.set_instance_transform(i, _xf[i])
		mm.set_instance_custom_data(i, _cd[i])
	var tex: Texture2D = load(ATLAS[caligrafia][0])
	mat_tinta = ShaderMaterial.new()
	mat_tinta.shader = load("res://shaders/palabras_tinta.gdshader")
	mat_recorte = ShaderMaterial.new()
	mat_recorte.shader = load("res://shaders/palabras_recorte.gdshader")
	mat_sombra = ShaderMaterial.new()
	mat_sombra.shader = load("res://shaders/palabras_sombra.gdshader")
	for m in [mat_tinta, mat_recorte, mat_sombra]:
		m.set_shader_parameter("atlas", tex)
		m.set_shader_parameter("columnas", float(at["columnas"]))
		m.set_shader_parameter("filas", float(at["filas"]))
		m.set_shader_parameter("viento", _viento)
	var aabb := AABB(Vector3(-2.0, -0.2, -2.0), Vector3(4.0, 3.2, 4.0))   # margen para las letras que se alejan
	tinta_mi = MultiMeshInstance3D.new()
	tinta_mi.name = "Tinta"
	tinta_mi.multimesh = mm
	tinta_mi.custom_aabb = aabb
	sombra_mi = MultiMeshInstance3D.new()
	sombra_mi.name = "Sombra"
	sombra_mi.multimesh = mm
	sombra_mi.custom_aabb = aabb
	sombra_mi.material_override = mat_sombra
	sombra_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	# los materiales "unshaded" no entran en la pasada de sombras de Godot 4.3: la sombra la emite
	# siempre la instancia Sombra (material iluminado, invisible), con las dos técnicas
	tinta_mi.material_override = mat_recorte if render == "recorte" else mat_tinta
	tinta_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(tinta_mi)
	add_child(sombra_mi)


func parametro(nombre: String, valor) -> void:
	for m in [mat_tinta, mat_recorte, mat_sombra]:
		if m:
			m.set_shader_parameter(nombre, valor)


func exportar_registro(ruta: String) -> void:
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	f.store_line("id\tpalabra\tcomponente\tpieza\tx\ty\tz")
	for r in registro:
		var p: Vector3 = r[4]
		f.store_line("%d\t%s\t%s\t%s\t%.4f\t%.4f\t%.4f" % [r[0], r[1], r[2], r[3], p.x, p.y, p.z])
