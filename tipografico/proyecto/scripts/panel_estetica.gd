extends PanelContainer
## Panel de estética (Tab). No pausa: la silla sigue animándose mientras se ajusta.
## Variante y paleta, los seis controles libres de la variante activa, y favoritos.

var escena: Node
var _variante: OptionButton
var _paleta: OptionButton
var _favs: OptionButton
var _sliders := {}
var _valores := {}
var _sincronizando := false

const CONTROLES := [
	["densidad", "Densidad de palabras", 0.3, 2.5, 0.05],
	["tamano", "Tamaño de las palabras", 0.5, 2.0, 0.05],
	["transparencia", "Transparencia", 0.0, 0.9, 0.01],
	["dispersion", "Velocidad de dispersión", 0.0, 3.0, 0.05],
	["regeneracion", "Velocidad de regeneración", 0.1, 3.0, 0.05],
	["desprendimiento", "Cantidad de desprendimiento", 0.0, 2.0, 0.05],
]


func _ready():
	anchor_left = 1.0; anchor_right = 1.0; anchor_top = 0.0; anchor_bottom = 1.0
	offset_left = -350; offset_right = -14; offset_top = 14; offset_bottom = -14
	mouse_filter = Control.MOUSE_FILTER_STOP
	var estilo := StyleBoxFlat.new()
	estilo.bg_color = Color(0.16, 0.13, 0.11, 0.72)
	estilo.set_corner_radius_all(6)
	estilo.content_margin_left = 14; estilo.content_margin_right = 14
	estilo.content_margin_top = 10; estilo.content_margin_bottom = 10
	add_theme_stylebox_override("panel", estilo)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var caja := VBoxContainer.new()
	caja.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	caja.add_theme_constant_override("separation", 5)
	scroll.add_child(caja)
	var t := Label.new()
	t.text = "Estética de la silla"
	t.add_theme_font_size_override("font_size", 20)
	caja.add_child(t)
	_variante = _opcion(caja, "Variante (0–4)", Estilos.VARIANTES.map(func(v): return v["tecla"] + " · " + v["nombre"]))
	_variante.item_selected.connect(func(i): if not _sincronizando: escena.cambiar_variante(i))
	_paleta = _opcion(caja, "Paleta (P, F1–F3)", Estilos.PALETAS.map(func(p): return p["nombre"]))
	_paleta.item_selected.connect(func(i): if not _sincronizando: escena.cambiar_paleta(i))
	caja.add_child(HSeparator.new())
	for c in CONTROLES:
		var h := HBoxContainer.new()
		var l := Label.new(); l.text = c[1]; l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var v := Label.new(); v.custom_minimum_size = Vector2(44, 0); v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		h.add_child(l); h.add_child(v)
		caja.add_child(h)
		var s := HSlider.new()
		s.min_value = c[2]; s.max_value = c[3]; s.step = c[4]
		s.focus_mode = Control.FOCUS_NONE
		var nombre: String = c[0]
		s.value_changed.connect(func(x):
			_valores[nombre].text = "%.2f" % x
			if not _sincronizando:
				escena.ajustar(nombre, x))
		caja.add_child(s)
		_sliders[nombre] = s
		_valores[nombre] = v
	var r := _boton(caja, "Restablecer esta variante")
	r.pressed.connect(func(): escena.restablecer_variante())
	caja.add_child(HSeparator.new())
	var g := _boton(caja, "Guardar como favorito (F5)")
	g.pressed.connect(func(): escena.guardar_favorito())
	_favs = OptionButton.new()
	_favs.focus_mode = Control.FOCUS_NONE
	_favs.fit_to_longest_item = false
	_favs.clip_text = true
	caja.add_child(_favs)
	var hb := HBoxContainer.new()
	var cargar := Button.new(); cargar.text = "Cargar"; cargar.focus_mode = Control.FOCUS_NONE
	cargar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cargar.pressed.connect(func(): if _favs.selected >= 0: escena.cargar_favorito(_favs.selected))
	var borrar := Button.new(); borrar.text = "Borrar"; borrar.focus_mode = Control.FOCUS_NONE
	borrar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	borrar.pressed.connect(func(): if _favs.selected >= 0: escena.borrar_favorito(_favs.selected))
	hb.add_child(cargar); hb.add_child(borrar)
	caja.add_child(hb)
	var ayuda := Label.new()
	ayuda.text = "Tab cierra · 0–4 variante · P paleta · F6 siguiente favorito"
	ayuda.add_theme_font_size_override("font_size", 12)
	ayuda.autowrap_mode = TextServer.AUTOWRAP_WORD
	caja.add_child(ayuda)
	escena.estado_cambiado.connect(func(): if visible: sincronizar())


func _opcion(caja: Control, texto: String, items: Array) -> OptionButton:
	var l := Label.new(); l.text = texto
	caja.add_child(l)
	var o := OptionButton.new()
	o.focus_mode = Control.FOCUS_NONE
	for it in items:
		o.add_item(it)
	caja.add_child(o)
	return o


func _boton(caja: Control, texto: String) -> Button:
	var b := Button.new()
	b.text = texto
	b.focus_mode = Control.FOCUS_NONE
	caja.add_child(b)
	return b


func sincronizar() -> void:
	_sincronizando = true
	_variante.select(escena.variante)
	_paleta.select(escena.paleta)
	var a: Dictionary = escena.ajustes[escena.variante]
	for n in _sliders:
		_sliders[n].value = a[n]
		_valores[n].text = "%.2f" % float(a[n])
	_favs.clear()
	for f in escena.favoritos:
		_favs.add_item(str(f["nombre"]))
	if _favs.item_count > 0:
		_favs.select(clampi(escena._fav_actual, 0, _favs.item_count - 1))
	_sincronizando = false
