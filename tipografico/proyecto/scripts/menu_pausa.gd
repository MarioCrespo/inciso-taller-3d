extends Control
## Menú de pausa (ESC / Start). Controles de cámara copiados de Presencia y ajustes de la escultura:
## intensidad del desprendimiento, pausa de la animación, densidad, caligrafía y técnica de render.

signal continuar
signal ajuste(nombre: String, valor)

var jugador: Node
var escena: Node
var _sliders := {}
var _inv: CheckBox
var _pc: CheckBox
var _anim: CheckBox
var _int: HSlider
var _opciones := {}


func _ready():
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var fondo := ColorRect.new()
	fondo.color = Color(0.22, 0.16, 0.11, 0.55)
	fondo.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fondo)
	var caja := VBoxContainer.new()
	caja.set_anchors_preset(Control.PRESET_CENTER)
	caja.custom_minimum_size = Vector2(440, 0)
	caja.position = Vector2(-220, -330)
	caja.add_theme_constant_override("separation", 6)
	add_child(caja)
	var t := Label.new()
	t.text = "Pausa"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 26)
	t.add_theme_color_override("font_color", Color(0.98, 0.93, 0.84))
	caja.add_child(t)
	_slider(caja, "Sensibilidad del ratón", "sensibilidad_raton", 0.02, 0.4, 0.01)
	_slider(caja, "Sensibilidad del mando", "sensibilidad_mando", 40.0, 320.0, 5.0)
	_slider(caja, "Suavizado de cámara (0 = desactivado)", "suavizado", 0.0, 40.0, 1.0)
	_slider(caja, "Zona muerta del stick", "zona_muerta", 0.05, 0.4, 0.01)
	_inv = CheckBox.new(); _inv.text = "Invertir eje vertical"
	_inv.toggled.connect(func(v): jugador.invertir_y = v)
	caja.add_child(_inv)
	_pc = CheckBox.new(); _pc.text = "Pantalla completa"
	_pc.toggled.connect(func(v):
		get_window().mode = Window.MODE_EXCLUSIVE_FULLSCREEN if v else Window.MODE_WINDOWED)
	caja.add_child(_pc)
	var l := Label.new(); l.text = "Desprendimiento de letras"
	caja.add_child(l)
	_int = HSlider.new(); _int.min_value = 0.0; _int.max_value = 2.0; _int.step = 0.05
	_int.value_changed.connect(func(v): ajuste.emit("intensidad", v))
	caja.add_child(_int)
	_anim = CheckBox.new(); _anim.text = "Animación en pausa"
	_anim.toggled.connect(func(v): ajuste.emit("pausar_animacion", v))
	caja.add_child(_anim)
	_opcion(caja, "Densidad", "densidad", ["baja", "media", "alta"])
	_opcion(caja, "Caligrafía", "caligrafia", ["pluma", "fuente"])
	_opcion(caja, "Técnica de tinta", "render", ["tinta", "recorte"])
	for par in [["Continuar", func(): continuar.emit()],
			["Reiniciar escena", func():
				get_tree().paused = false
				get_tree().reload_current_scene()],
			["Salir", func(): get_tree().quit()]]:
		var b := Button.new()
		b.text = par[0]
		b.pressed.connect(par[1])
		caja.add_child(b)


func _slider(caja: Control, texto: String, prop: String, mn: float, mx: float, paso: float):
	var l := Label.new()
	l.text = texto
	caja.add_child(l)
	var s := HSlider.new()
	s.min_value = mn; s.max_value = mx; s.step = paso
	s.value_changed.connect(func(v): jugador.set(prop, v))
	caja.add_child(s)
	_sliders[prop] = s


func _opcion(caja: Control, texto: String, nombre: String, valores: Array):
	var h := HBoxContainer.new()
	var l := Label.new(); l.text = texto; l.custom_minimum_size = Vector2(150, 0)
	h.add_child(l)
	var o := OptionButton.new()
	for v in valores:
		o.add_item(v)
	o.item_selected.connect(func(i): ajuste.emit(nombre, valores[i]))
	o.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(o)
	caja.add_child(h)
	_opciones[nombre] = [o, valores]


func _input(event):
	if visible and (event.is_action_pressed("goat_dismiss") or event.is_action_pressed("inciso_pausa")):
		get_viewport().set_input_as_handled()
		continuar.emit()


func abrir():
	for prop in _sliders:
		_sliders[prop].set_value_no_signal(jugador.get(prop))
	_inv.set_pressed_no_signal(jugador.invertir_y)
	_pc.set_pressed_no_signal(get_window().mode != Window.MODE_WINDOWED)
	_int.set_value_no_signal(escena.intensidad)
	_anim.set_pressed_no_signal(escena.animacion_pausada)
	for nombre in _opciones:
		var o: OptionButton = _opciones[nombre][0]
		o.select(_opciones[nombre][1].find(escena.escultura.get(nombre)))
	show()
	if _sliders.size() > 0:
		_sliders.values()[0].grab_focus()
