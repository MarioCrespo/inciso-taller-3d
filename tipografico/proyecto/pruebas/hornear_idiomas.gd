extends Node
## Hornea las palabras no latinas a máscaras PNG (512x128, blanco sobre negro, línea base en la fila 82 como el
## atlas de la pluma) usando el motor de texto de Godot (HarfBuzz: árabe enlazado, devanagari, tamil...).
## Las fuentes se leen del disco local (Noto, OFL 1.1); no se copian al proyecto.
## Uso: godot --path proyecto res://pruebas/hornear_idiomas.tscn -- --dir=<carpeta de salida>

const W := 512
const H := 128
const BASE := 82.0

func _ready():
	var args := {}
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else true
	var dir: String = args.get("dir", "user://mascaras_idiomas")
	DirAccess.make_dir_recursive_absolute(dir)
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/idiomas/palabras_idiomas.json"))
	var vp := SubViewport.new()
	vp.size = Vector2i(W, H)
	vp.transparent_bg = false
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var fondo := ColorRect.new()
	fondo.color = Color.BLACK
	fondo.size = Vector2(W, H)
	vp.add_child(fondo)
	var indice := []
	var fuentes := {}
	for i in d["palabras"].size():
		var p: Array = d["palabras"][i]
		var texto: String = p[0]
		var ruta: String = String(d["fuentes_dir"]).path_join(p[2])
		if not fuentes.has(ruta):
			var f := FontFile.new()
			var err := f.load_dynamic_font(ruta)
			if err != OK:
				push_error("No se puede cargar " + ruta)
				continue
			f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
			fuentes[ruta] = f
		var fuente: FontFile = fuentes[ruta]
		# tamaño: el cuerpo de la escritura ~ la altura x de la pluma (38 px); ideogramas algo mayores
		var cjk: bool = String(p[2]).begins_with("NotoSerifCJK")
		var tam := 62 if cjk else 76
		var ancho := fuente.get_string_size(texto, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
		if ancho > W - 24:
			tam = int(tam * (W - 24) / ancho)
			ancho = fuente.get_string_size(texto, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
		var lbl := Label.new()
		lbl.text = texto
		lbl.add_theme_font_override("font", fuente)
		lbl.add_theme_font_size_override("font_size", tam)
		lbl.add_theme_color_override("font_color", Color.WHITE)
		var asc := fuente.get_ascent(tam)
		lbl.position = Vector2(12, BASE - asc)
		vp.add_child(lbl)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img := vp.get_texture().get_image()
		var nombre := "idioma_%02d.png" % i
		img.save_png(dir.path_join(nombre))
		indice.append({"archivo": nombre, "palabra": texto, "lengua": p[1], "grupo": p[3], "ancho_px": ceil(ancho) + 24})
		lbl.queue_free()
		await get_tree().process_frame
	var f2 := FileAccess.open(dir.path_join("indice.json"), FileAccess.WRITE)
	f2.store_string(JSON.stringify(indice, " "))
	f2.close()
	print("HORNEADO ", indice.size(), " palabras en ", dir)
	get_tree().quit()
