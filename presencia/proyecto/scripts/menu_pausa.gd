extends Control
## Menu de pausa minimo (solo aparece con ESC / Start). Sin textos durante el juego.

signal continuar

var jugador: Node
var _sliders := {}
var _inv: CheckBox
var _pc: CheckBox


func _ready():
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var fondo := ColorRect.new()
	fondo.color = Color(0, 0, 0, 0.72)
	fondo.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fondo)
	var caja := VBoxContainer.new()
	caja.set_anchors_preset(Control.PRESET_CENTER)
	caja.custom_minimum_size = Vector2(420, 0)
	caja.position = Vector2(-210, -200)
	caja.add_theme_constant_override("separation", 10)
	add_child(caja)
	var t := Label.new()
	t.text = "Pausa"
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 28)
	t.add_theme_color_override("font_color", Color(0.85, 0.75, 0.55))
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


func _input(event):
	if visible and (event.is_action_pressed("goat_dismiss") or event.is_action_pressed("inciso_pausa")):
		get_viewport().set_input_as_handled()
		continuar.emit()


func abrir():
	for prop in _sliders:
		_sliders[prop].set_value_no_signal(jugador.get(prop))
	_inv.set_pressed_no_signal(jugador.invertir_y)
	_pc.set_pressed_no_signal(get_window().mode != Window.MODE_WINDOWED)
	show()
	if _sliders.size() > 0:
		_sliders.values()[0].grab_focus()
