extends "res://scripts/habitacion.gd"
## Habitación IDÉNTICA al boceto 03 (referencias/03-mujer-habitacion). Cada celda de 2x2 px del dibujo es un trozo
## de superficie 3D a la profundidad del objeto que el boceto pinta en ella (mujer, silla, escritorio, estante,
## cortina, cama, puerta, corrientes de letras), con la tinta del propio boceto (shaders/proyeccion_boceto.gdshader).
## Desde el punto de vista del boceto la imagen es la del boceto (medido: IoU de trazo 0,998 a 1672x941); al
## avanzar por el umbral los objetos se separan en profundidad y por detrás aparece la sala con el fondo
## reconstruido. El paseo y el giro se limitan a la zona donde el relieve se sostiene sin deformarse.
## Fuente: herramientas/construir_habitacion_boceto.py (Blender) a partir de los calcos de herramientas/boceto03/.
## Argumentos tras `--`: --ventana --captura --dir=<carpeta> --vistas=boceto,... --sin_sonido

var ruta_volumenes := "res://assets/habitacion_boceto/volumenes.glb"
var ruta_boceto := "res://assets/bocetos/03"      ## + .png, _profundidad.png, _fondo.png, _ids.png
const ALTURA_OJOS_NORMAL := 1.6

var mat_boceto: ShaderMaterial
var _cam_boceto: Dictionary
var _mezcla_vista := 0.0          ## 0 = vista del boceto, 1 = vista normal del jugador
var _inicio := Vector3.ZERO
var _mat_faldas: Array[ShaderMaterial] = []
var avance_max := 0.7              ## m hacia dentro desde el umbral (el relieve se sostiene sin deformarse)
var lateral_base := 0.1            ## m a cada lado en el umbral (las jambas están cerca)...
var lateral_avance := 0.45         ## ...y cuánto se abre por metro avanzado
var giro_max := 16.0               ## grados a cada lado de la mirada del boceto
var cabeceo_max := 11.0
var materiales: Array[ShaderMaterial] = []
var mallas_objeto := {}            ## nombre -> MeshInstance3D del relieve
var _yaw_boceto := 0.0


func _init():
	ruta_guia = "res://assets/habitacion_boceto/guia.json"
	nombre_escena = "HABITACION_BOCETO"


func _ready():
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	prueba = args.has("captura") or args.has("benchmark")
	if args.has("ventana") or prueba:
		get_window().mode = Window.MODE_WINDOWED
		get_window().size = Vector2i(1280, 720)
		if args.has("tam"):          # p. ej. --tam=1672x941: captura a la resolución del propio boceto
			var t := String(args["tam"]).split("x")
			get_window().size = Vector2i(int(t[0]), int(t[1]))
		get_window().move_to_center()
	g = JSON.parse_string(FileAccess.get_file_as_string(ruta_guia))
	_cam_boceto = g["camara_boceto"]
	_entorno()
	_volumenes()
	# letras que se desprenden y flotan (capa animada ligera sobre el dibujo)
	escultura = Node3D.new()
	escultura.name = "Escritura"
	escultura.set_script(load("res://scripts/escultura_escena.gd"))
	escultura.guia = ruta_guia
	add_child(escultura)
	_capa_escritura()
	escultura.construir()
	_colisiones()
	_extras()
	_inicio = Vector3(g["inicio"][0], 0.0, g["inicio"][2])
	jugador.global_position = _inicio
	_aplicar_vista(0.0)
	var m: Array = _cam_boceto["mirar"]; var p: Array = _cam_boceto["pos"]
	jugador.mirar_hacia(Vector3(m[0], m[1], m[2]))
	_yaw_boceto = jugador._yaw_obj
	jugador.pausa_solicitada.connect(_alternar_pausa)
	menu.jugador = jugador
	menu.escena = self
	menu.continuar.connect(_alternar_pausa)
	menu.ajuste.connect(_ajuste)
	menu.hide()
	if not args.has("sin_sonido") and ResourceLoader.exists(script_sonido):
		sonido = Node3D.new()
		sonido.name = "Sonido"
		sonido.set_script(load(script_sonido))
		add_child(sonido)
		sonido.iniciar(self)
	print(nombre_escena, " lista")
	if prueba and ResourceLoader.exists(script_pruebas):
		var c := Node.new()
		c.set_script(load(script_pruebas))
		c.name = "Pruebas"
		add_child(c)
		c.iniciar(self, args)


## Letras que flotan sobre el dibujo (capa animada ligera). Cada escena la ajusta.
func _capa_escritura() -> void:
	var mp: Array = g["mujer"]["pos"]
	escultura.aire = {"n": 260, "centro": Vector3(mp[0] - 0.4, 1.4, mp[2] + 0.3), "radio": Vector3(1.3, 0.9, 1.0)}
	escultura.oniricas = [
		{"g": "sueno", "n": 10, "centro": Vector3(mp[0], 1.95, mp[2]), "radio": Vector3(0.35, 0.25, 0.35), "alto": 0.034},
	]


func _extras() -> void:
	pass


func _textura(ruta: String, mip: bool) -> ImageTexture:
	# sin compresión ni reimportación: los valores de profundidad van codificados en R,G y deben llegar exactos
	var img := Image.load_from_file(ProjectSettings.globalize_path(ruta))
	if mip:
		img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _volumenes():
	var esc: PackedScene = load(ruta_volumenes)
	var n := esc.instantiate()
	n.name = "Volumenes"
	add_child(n)
	mat_boceto = ShaderMaterial.new()
	mat_boceto.shader = load("res://shaders/proyeccion_boceto.gdshader")
	mat_boceto.set_shader_parameter("boceto", _textura(ruta_boceto + ".png", true))
	mat_boceto.set_shader_parameter("profundidad", _textura(ruta_boceto + "_profundidad.png", false))
	mat_boceto.set_shader_parameter("fondo", _textura(ruta_boceto + "_fondo.png", true))
	mat_boceto.set_shader_parameter("ids", _textura(ruta_boceto + "_ids.png", false))
	var b: Dictionary = g["boceto"]
	var p: Array = _cam_boceto["pos"]; var m: Array = _cam_boceto["mirar"]
	var t := Transform3D(Basis(), Vector3(p[0], p[1], p[2])).looking_at(Vector3(m[0], m[1], m[2]), Vector3.UP)
	mat_boceto.set_shader_parameter("vista_boceto", Projection(t.affine_inverse()))
	mat_boceto.set_shader_parameter("intrinsecos", Vector4(b["focal"], b["cx"], b["cy"], b["profundidad_max"]))
	mat_boceto.set_shader_parameter("tam_boceto", Vector2(b["ancho"], b["alto"]))
	# una malla por objeto (obj_<id>_<nombre>): mismo material con su identidad
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var partes := String(mi.name).split("_")
		var id := int(partes[1]) if partes.size() > 1 else 0
		var mo := mat_boceto.duplicate() as ShaderMaterial
		mo.set_shader_parameter("id_objeto", id)
		if partes[0] == "falda":
			mo.set_shader_parameter("falda", true)
			_mat_faldas.append(mo)
		(mi as MeshInstance3D).material_override = mo
		materiales.append(mo)
		if partes[0] == "rel" and partes.size() > 2:
			mallas_objeto[String(mi.name).substr(partes[0].length() + partes[1].length() + 2)] = mi
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Cámara del jugador: siempre la del boceto (altura, FOV y desplazamiento de lente).
func _aplicar_vista(f: float) -> void:
	var cam: Camera3D = jugador.camera
	var fov: float = lerpf(float(_cam_boceto["fov"]), 52.0, f)
	var shift: float = lerpf(float(_cam_boceto["shift_y"]), 0.0, f)
	jugador.altura_ojos = lerpf(float(_cam_boceto["pos"][1]), ALTURA_OJOS_NORMAL, f)
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	var alto := 2.0 * cam.near * tan(deg_to_rad(fov) * 0.5)
	cam.size = alto
	cam.frustum_offset = Vector2(0.0, shift * alto)
	cam.position.y = jugador.altura_ojos


func _process(delta):
	if get_tree().paused:
		return
	avanzar_reloj(delta)
	if not prueba:
		_aplicar_vista(0.0)
	var cam_pos: Vector3 = get_viewport().get_camera_3d().global_position
	var pb: Array = _cam_boceto["pos"]
	var en_punto: bool = cam_pos.distance_to(Vector3(pb[0], pb[1], pb[2])) < 0.015
	for mo in _mat_faldas:
		mo.set_shader_parameter("ver_faldas", 1.0 if en_punto else 0.0)
	if not jugador.is_physics_processing():     # capturas con cámara fija
		return
	# la mirada gira libremente alrededor del ojo (la imagen sigue siendo la del boceto), dentro del encuadre
	jugador._yaw_obj = _yaw_boceto + clampf(wrapf(jugador._yaw_obj - _yaw_boceto, -PI, PI), -deg_to_rad(giro_max), deg_to_rad(giro_max))
	jugador._pitch_obj = clampf(jugador._pitch_obj, -deg_to_rad(cabeceo_max), deg_to_rad(cabeceo_max))


func _physics_process(_delta):
	if not jugador.is_physics_processing():
		return
	# zona de paseo: un trapecio desde el umbral hacia dentro, a lo largo de la mirada del boceto
	var fw := Vector3(-sin(_yaw_boceto), 0.0, -cos(_yaw_boceto))
	var de := Vector3(-fw.z, 0.0, fw.x)
	var d := jugador.global_position - _inicio
	var a := clampf(d.dot(fw), 0.0, avance_max)
	var l := clampf(d.dot(de), -lateral_base - lateral_avance * a, lateral_base + lateral_avance * a)
	var p := _inicio + fw * a + de * l
	jugador.global_position.x = p.x
	jugador.global_position.z = p.z


func _colisiones():
	var cuerpo := StaticBody3D.new()
	cuerpo.name = "Colisiones"
	add_child(cuerpo)
	for c in g["colisiones"]:
		var cs := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = Vector3(c["tam"][0], c["tam"][1], c["tam"][2])
		cs.shape = b
		cs.position = Vector3(c["centro"][0], c["centro"][1], c["centro"][2])
		cs.rotation.y = c["yaw"]
		cuerpo.add_child(cs)
	# detrás del umbral: límites invisibles
	var s: Dictionary = g["sala"]
	for c in [[Vector3(0.6, 1.4, s["z1"] + 1.6), Vector3(4.0, 2.8, 0.2)]]:
		var cs := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = c[1]
		cs.shape = b
		cs.position = c[0]
		cuerpo.add_child(cs)
