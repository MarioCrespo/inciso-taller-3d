extends Node3D
## Escribe una escena entera (habitación, taller) con palabras manuscritas a partir de la guía de LÍNEAS DE
## ESCRITURA exportada por Blender (herramientas/escritura3d.py).
## - Cada línea lleva su campo semántico (grupo del léxico), su alto de palabra, probabilidad de hueco y,
##   por punto, normal, tinta y volatilidad. Las palabras se suceden a lo largo de la línea como en un renglón.
## - Un MultiMesh por grupo de render (sala, cortina, mujer, pelo...) para poder animar cada grupo con sus
##   propios parámetros (balanceo de la cortina, del pelo y del vestido; respiración del cuerpo).
## - Fragmentos que emanan de los objetos, letras sueltas en el aire y una capa onírica de palabras
##   (silla en muchas lenguas, sueño, recuerdo...) que suben despacio, se mecen y se desvanecen.
## - Mismo shader y atlas en formato de la silla: misma tinta, mismo papel.

signal construida(info: Dictionary)

@export_file("*.json") var guia := "res://assets/habitacion/habitacion_guia.json"
@export var atlas_png := "res://assets/atlas/atlas_habitacion.png"
@export var atlas_json := "res://assets/atlas/atlas_habitacion.json"
@export var lexico := "res://assets/habitacion/lexicon_habitacion.json"
@export var atlas_idiomas_png := "res://assets/atlas/atlas_idiomas.png"
@export var atlas_idiomas_json := "res://assets/atlas/atlas_idiomas.json"
@export var semilla := 1913
## compatibilidad con el menú de pausa (opciones de la silla)
var densidad := "baja"
var caligrafia := "pluma"
var render := "tinta"

## parámetros por grupo de render: uniforms del shader + número de fragmentos que emanan
var grupos_render := {
	## jerarquía: siluetas firmes (realce de contorno) y profundidad (lo lejano se aclara)
	"sala": {"fragmentos": 260, "shader": {"realce_contorno": 0.45, "fundido_lejano_ini": 4.5, "fundido_lejano_fin": 11.0}},
	"cortina": {"fragmentos": 90, "shader": {"balanceo": 0.045, "balanceo_pivote": 2.66, "balanceo_largo": 2.5,
		"balanceo_dir": Vector3(1.0, 0.1, 0.35), "balanceo_frec": 0.5, "balanceo_k_xz": 0.6,
		"densidad_tinta": 0.58, "realce_contorno": 0.5, "rafaga_mezcla": 1.0, "rafaga_retraso": 0.0}},
	"cama": {"fragmentos": 30, "shader": {"realce_contorno": 0.5}},
	## la mujer respira (pecho) y su pelo y vestido se mecen como tela entera, despacio, como bajo el agua
	"mujer": {"fragmentos": 50, "shader": {"resp_pecho": 0.004, "densidad_tinta": 1.1}},
	"mujer_rasgos": {"fragmentos": 0, "shader": {"grosor": 0.08, "densidad_tinta": 1.15}},
	"mujer_vestido": {"fragmentos": 70, "shader": {"balanceo": 0.018, "balanceo_pivote": 1.0, "balanceo_largo": 0.95,
		"balanceo_dir": Vector3(1.0, 0.0, 0.4), "balanceo_frec": 0.42, "balanceo_k_xz": 0.15, "balanceo_k_y": 3.0,
		"resp_pecho": 0.004, "densidad_tinta": 0.92, "realce_contorno": 0.6, "rafaga_mezcla": 0.9, "rafaga_retraso": 0.6}},
	"mujer_pelo": {"fragmentos": 80, "shader": {"balanceo": 0.032, "balanceo_pivote": 1.5, "balanceo_largo": 0.5,
		"balanceo_dir": Vector3(0.9, 0.05, 0.5), "balanceo_frec": 0.45, "balanceo_k_xz": 0.15, "balanceo_k_y": 3.0,
		"resp_pecho": 0.004, "densidad_tinta": 0.9, "realce_contorno": 0.85, "grosor": 0.0,
		"rafaga_mezcla": 0.7, "rafaga_retraso": 0.8}},
}
var aire := {"n": 900, "centro": Vector3(0, 1.3, -0.3), "radio": Vector3(2.0, 1.3, 2.4)}
## capa onírica: [grupo del léxico, número, centro, radio]
var oniricas: Array = []
var dir_luz := Vector3(-0.72, 0.62, -0.30)
## las palabras pegadas a la cámara se desvanecen (m): evita pantallas llenas de letras gigantes
var fundido_cercano := 0.45

var materiales: Array[ShaderMaterial] = []
var materiales_trazo: Array[ShaderMaterial] = []
var instancias := {}                     ## rg -> MultiMeshInstance3D (tinta)
var info := {}
var datos_guia := {}

var _rng := RandomNumberGenerator.new()
var _atlas_idx := {}
var _grupos := {}
var _nexos: Array = []
var _frag_letras: Array = []
var _xf := {}                            ## rg -> Array[Transform3D]
var _cd := {}                            ## rg -> PackedColorArray
var _secuencia := {}
var _idiomas := {}                       ## grupo (silla, sueno) -> [[palabra, celda]] del atlas de otras escrituras
var _at_idiomas := {}


func construir() -> void:
	var t0 := Time.get_ticks_msec()
	_rng.seed = semilla
	datos_guia = JSON.parse_string(FileAccess.get_file_as_string(guia))
	var at: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(atlas_json))
	var lx: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(lexico))
	_atlas_idx = at["palabras"]
	_grupos = lx["grupos"]
	_nexos = lx["nexos"]
	_frag_letras = lx["fragmentos"]
	_idiomas.clear()
	if FileAccess.file_exists(atlas_idiomas_json):
		_at_idiomas = JSON.parse_string(FileAccess.get_file_as_string(atlas_idiomas_json))
		for w in _at_idiomas["palabras"]:
			for c in _at_idiomas["palabras"][w]:
				var gr: String = c["grupo"]
				if not _idiomas.has(gr):
					_idiomas[gr] = []
				_idiomas[gr].append([w, c])
	var t_json := Time.get_ticks_msec() - t0
	_xf.clear(); _cd.clear()
	var n_lineas := 0
	var trazos: Array = []
	for l in datos_guia["lineas"]:
		if l["g"] == "trazo":
			trazos.append(l)
			continue
		_linea(l)
		n_lineas += 1
	var n_estructura := {}
	for rg in _xf:
		n_estructura[rg] = _xf[rg].size()
	for rg in grupos_render:
		if _xf.has(rg):
			_fragmentos(rg, int(grupos_render[rg].get("fragmentos", 0)))
	_aire()
	for o in oniricas:
		_onirica(o)
	_crear_multimesh(at)
	_crear_trazos(trazos)
	var total := 0
	for rg in _xf:
		total += _xf[rg].size()
	info = {"instancias": total, "por_grupo": n_estructura, "lineas": n_lineas, "ms_json": t_json,
		"ms_construccion": Time.get_ticks_msec() - t0}
	print("ESCENA_ESCRITA ", JSON.stringify(info))
	construida.emit(info)


# ------------------------------------------------------------------ palabras
func _palabra(g: String) -> String:
	if _rng.randf() < 0.08 and g != "silla_idiomas" and g != "rasgo":
		return _nexos[_rng.randi() % _nexos.size()]
	var lista: Array = _grupos.get(g, _grupos["silla"])
	var k: int = _secuencia.get(g, _rng.randi() % lista.size())
	_secuencia[g] = k + 1
	if _rng.randf() < 0.3:
		k = _rng.randi() % lista.size()
	return lista[k % lista.size()]


func _celda(palabra: String) -> Dictionary:
	var vs: Array = _atlas_idx.get(palabra, _atlas_idx.get("silla"))
	return vs[_rng.randi() % vs.size()]


func _anadir(rg: String, pos: Vector3, eje_x: Vector3, normal: Vector3, alto: float, celda: Dictionary,
		vol: float, tinta: float, fragmento := false) -> float:
	var ancho: float = alto * float(celda["aspecto"])
	var z := normal.normalized()
	var x := (eje_x - z * eje_x.dot(z)).normalized()
	if x.length() < 0.5:
		x = z.cross(Vector3.UP).normalized() if abs(z.y) < 0.95 else Vector3.RIGHT
	var y := z.cross(x).normalized()
	if y.y < -0.2:                      # nunca cabeza abajo
		x = -x
		y = -y
	if not _xf.has(rg):
		_xf[rg] = [] as Array[Transform3D]
		_cd[rg] = PackedColorArray()
	_xf[rg].append(Transform3D(Basis(x * ancho, y * alto, z), pos))
	var r := float(celda["indice"]) + float(celda["fraccion"]) * 0.999
	_cd[rg].append(Color(r, _rng.randf(), clamp(vol, 0.0, 1.0) + (2.0 if fragmento else 0.0), clamp(tinta, 0.0, 1.0)))
	return ancho


## Recorre la línea colocando palabras de su campo semántico, con huecos, leve giro e inclinación.
func _linea(l: Dictionary) -> void:
	var P: Array = l["p"]
	var N: Array = l["n"]
	var T: Array = l["t"]
	var W: Array = l["v"]
	var n := P.size()
	if n < 2:
		return
	# longitud real (los puntos están a paso constante salvo el último tramo)
	var S := PackedFloat32Array()
	S.resize(n)
	S[0] = 0.0
	for i in range(1, n):
		var a: Array = P[i - 1]; var b: Array = P[i]
		S[i] = S[i - 1] + Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).length()
	var L := S[n - 1]
	var g: String = l["g"]
	var rg: String = l["rg"]
	var alto_base: float = l["a"]
	var hueco: float = l["h"]
	var s := _rng.randf_range(0.0, alto_base * 2.0)
	var i := 0
	while s < L:
		var palabra := _palabra(g)
		var alto := alto_base * _rng.randf_range(0.92, 1.07)
		var celda := _celda(palabra)
		var ancho: float = alto * float(celda["aspecto"])
		var sc := s + ancho * 0.5
		if sc + ancho * 0.45 > L:
			break
		if _rng.randf() >= hueco:
			while i < n - 2 and S[i + 1] < sc:
				i += 1
			var f: float = clamp((sc - S[i]) / max(S[i + 1] - S[i], 1e-6), 0.0, 1.0)
			var a: Array = P[i]; var b: Array = P[i + 1]
			var pa := Vector3(a[0], a[1], a[2]); var pb := Vector3(b[0], b[1], b[2])
			var na: Array = N[i]; var nb: Array = N[i + 1]
			var nor := Vector3(na[0], na[1], na[2]).lerp(Vector3(nb[0], nb[1], nb[2]), f).normalized()
			# tangente promediada a lo ancho de la palabra (sigue la curva sin quebrarse)
			var j0 := i; var j1 := i + 1
			while j0 > 0 and S[j0] > sc - ancho * 0.4:
				j0 -= 1
			while j1 < n - 1 and S[j1] < sc + ancho * 0.4:
				j1 += 1
			var q0: Array = P[j0]; var q1: Array = P[j1]
			var tan := Vector3(q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2]).normalized()
			if tan.length() < 0.5 or nor.length() < 0.5:
				s += ancho + alto * 0.1
				continue
			var pos := pa.lerp(pb, f)
			var tinta: float = lerp(float(T[i]), float(T[i + 1]), f) * _rng.randf_range(0.8, 1.0)
			var vol: float = lerp(float(W[i]), float(W[i + 1]), f) + 0.08 * pow(_rng.randf(), 3.0)
			if _rng.randf() < 0.05:
				vol += _rng.randf_range(0.25, 0.5)
			var incl := 0.13
			var normal := nor.rotated(tan, _rng.randf_range(-incl, incl))
			var ex := tan.rotated(normal.normalized(), _rng.randf_range(-incl, incl) / 3.0)
			pos += nor * alto * _rng.randf_range(-0.05, 0.12)
			_anadir(rg, pos, ex, normal, alto, celda, vol, tinta)
		s += ancho + alto * _rng.randf_range(0.03, 0.22)


# ------------------------------------------------------------------ letras que emanan de los objetos
func _fragmentos(rg: String, n: int) -> void:
	var xs: Array = _xf[rg]
	var total := xs.size()
	if total == 0:
		return
	for k in n:
		var j := _rng.randi() % total
		var t: Transform3D = xs[j]
		var pos := t.origin + Vector3(_rng.randf_range(-0.02, 0.02), _rng.randf_range(0, 0.03), _rng.randf_range(-0.02, 0.02))
		var palabra: String = _frag_letras[_rng.randi() % _frag_letras.size()] if _rng.randf() < 0.75 else _palabra("sueno")
		var celda := _celda(palabra)
		var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)).normalized()
		var ex := normal.cross(Vector3.UP).normalized()
		var alto: float = t.basis.y.length() * _rng.randf_range(0.6, 0.95)
		_anadir(rg, pos, ex, normal, alto, celda, 1.0, _rng.randf_range(0.45, 0.75), true)


# ------------------------------------------------------------------ letras sueltas en el aire de la sala
func _aire() -> void:
	var c: Vector3 = aire["centro"]
	var r: Vector3 = aire["radio"]
	for k in int(aire["n"]):
		var p := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1))
		if p.length() > 1.0:
			p = p.normalized() * _rng.randf()
		var pos := c + p * r
		pos.y = clamp(pos.y, 0.1, 2.6)
		var palabra: String = _frag_letras[_rng.randi() % _frag_letras.size()] if _rng.randf() < 0.85 else _palabra("sueno")
		var celda := _celda(palabra)
		var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.5, 0.5), _rng.randf_range(-1, 1)).normalized()
		var ex := Vector3(0.62, 0.5, -0.28).normalized().rotated(Vector3.UP, _rng.randf_range(-0.7, 0.7))
		_anadir("aire", pos, ex, normal, 0.03 * _rng.randf_range(0.5, 0.85), celda, 1.0, _rng.randf_range(0.22, 0.5), true)


## Capa onírica: palabras enteras (silla en muchas lenguas, sueño...) que nacen junto a un objeto, suben
## despacio meciéndose y se desvanecen (ciclo de fragmento del shader, en el grupo de render "onirica").
func _onirica(o: Dictionary) -> void:
	var c: Vector3 = o["centro"]
	var r: Vector3 = o.get("radio", Vector3(0.4, 0.3, 0.4))
	for k in int(o["n"]):
		var pos := c + Vector3(_rng.randf_range(-1, 1) * r.x, _rng.randf_range(-1, 1) * r.y, _rng.randf_range(-1, 1) * r.z)
		var g: String = o["g"]
		var rg := "onirica"
		var celda: Dictionary
		if g.begins_with("idiomas_"):
			var lista: Array = _idiomas.get(g.trim_prefix("idiomas_"), [])
			if lista.is_empty():
				continue
			celda = lista[_rng.randi() % lista.size()][1]
			rg = "idiomas"
		else:
			celda = _celda(_palabra(g))
		var normal := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.2, 0.2), _rng.randf_range(-1, 1)).normalized()
		var ex := normal.cross(Vector3.UP).normalized()
		var escala := 0.6 if rg == "idiomas" else 1.0
		_anadir(rg, pos, ex, normal, float(o.get("alto", 0.04)) * escala * _rng.randf_range(0.85, 1.15), celda, 1.0,
			_rng.randf_range(0.35, 0.6), true)


# ------------------------------------------------------------------ MultiMesh y materiales
func _crear_multimesh(at: Dictionary) -> void:
	for c in get_children():
		c.queue_free()
	materiales.clear()
	instancias.clear()
	var tex: Texture2D = load(atlas_png)
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	var corriente := Vector3(-dir_luz.x, 0.0, -dir_luz.z).normalized() * 0.7 + Vector3(0, 0.6, 0)
	var cfg_extra := {
		"aire": {"shader": {"periodo_min": 14.0, "periodo_max": 30.0, "distancia_deriva": 0.9, "viento": corriente}},
		"onirica": {"shader": {"periodo_min": 22.0, "periodo_max": 38.0, "distancia_deriva": 1.3,
			"viento": corriente, "oscilacion": 0.004}},
		"idiomas": {"shader": {"periodo_min": 22.0, "periodo_max": 38.0, "distancia_deriva": 1.3, "viento": corriente,
			"oscilacion": 0.004, "grosor": 0.0, "opacidad": 0.62}},
	}
	for rg in _xf:
		var xs: Array = _xf[rg]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = quad
		mm.instance_count = xs.size()
		var cd: PackedColorArray = _cd[rg]
		for k in xs.size():
			mm.set_instance_transform(k, xs[k])
			mm.set_instance_custom_data(k, cd[k])
		var cfg: Dictionary = grupos_render.get(rg, cfg_extra.get(rg, {}))
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/palabras_tinta.gdshader")
		var ms := ShaderMaterial.new()
		ms.shader = load("res://shaders/palabras_sombra.gdshader")
		var at_rg: Dictionary = _at_idiomas if rg == "idiomas" else at
		var tex_rg: Texture2D = load(atlas_idiomas_png) if rg == "idiomas" else tex
		for m in [mt, ms]:
			m.set_shader_parameter("atlas", tex_rg)
			m.set_shader_parameter("columnas", float(at_rg["columnas"]))
			m.set_shader_parameter("filas", float(at_rg["filas"]))
			m.set_shader_parameter("dir_luz", dir_luz)
			m.set_shader_parameter("fundido_cercano_fin", fundido_cercano)
			var sh: Dictionary = cfg.get("shader", {})
			for k in sh:
				m.set_shader_parameter(k, sh[k])
			materiales.append(m)
		var aabb := mm.get_aabb().grow(1.2)
		var tinta := MultiMeshInstance3D.new()
		tinta.name = "Tinta_" + rg
		tinta.multimesh = mm
		tinta.material_override = mt
		tinta.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		tinta.custom_aabb = aabb
		add_child(tinta)
		instancias[rg] = tinta
		if rg != "aire" and rg != "onirica" and rg != "idiomas" and not cfg.get("sin_sombra", false):
			var sombra := MultiMeshInstance3D.new()
			sombra.name = "Sombra_" + rg
			sombra.multimesh = mm
			sombra.material_override = ms
			sombra.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			sombra.custom_aabb = aabb
			add_child(sombra)


func parametro(nombre: String, valor) -> void:
	for m in materiales:
		m.set_shader_parameter(nombre, valor)


## Trazos continuos de plumilla (rasgos del rostro): cintas finas orientadas según la normal de la superficie,
## afiladas en los extremos, en tinta multiplicativa. Un único ArrayMesh.
func _crear_trazos(trazos: Array) -> void:
	if trazos.is_empty():
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for l in trazos:
		var P: Array = l["p"]; var N: Array = l["n"]; var T: Array = l["t"]
		var n := P.size()
		var ancho: float = l["a"]
		var recorrido := 0.0
		var prev_a := Vector3.ZERO; var prev_b := Vector3.ZERO; var prev_c := 0.0; var prev_u := 0.0
		for i in n:
			var p := Vector3(P[i][0], P[i][1], P[i][2])
			var nn := Vector3(N[i][0], N[i][1], N[i][2]).normalized()
			var q0: Array = P[max(i - 1, 0)]; var q1: Array = P[min(i + 1, n - 1)]
			var tan := Vector3(q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2]).normalized()
			var lado := tan.cross(nn).normalized()
			var f := float(i) / float(n - 1)
			var afilado := sin(PI * clamp(f, 0.0, 1.0)) * 0.7 + 0.3
			var w := ancho * (0.55 + 0.45 * afilado)
			var a := p + lado * w + nn * 0.0006
			var b := p - lado * w + nn * 0.0006
			if i > 0:
				recorrido += p.distance_to(Vector3(P[i - 1][0], P[i - 1][1], P[i - 1][2]))
			var c := float(T[i]) * (0.35 + 0.65 * afilado)
			if i > 0:
				for v in [[prev_a, prev_u, 0.0, prev_c], [prev_b, prev_u, 1.0, prev_c], [a, recorrido, 0.0, c],
						[prev_b, prev_u, 1.0, prev_c], [b, recorrido, 1.0, c], [a, recorrido, 0.0, c]]:
					st.set_color(Color(1, 1, 1, v[3]))
					st.set_uv(Vector2(v[1], v[2]))
					st.add_vertex(v[0])
			prev_a = a; prev_b = b; prev_c = c; prev_u = recorrido
	var mi := MeshInstance3D.new()
	mi.name = "Trazos"
	mi.mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/trazo_pluma.gdshader")
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	materiales_trazo.append(m)
