class_name Utilidades
## Godot 4.3 no expone el método de render actual: se deduce del dispositivo de render.

static func renderer() -> String:
	if RenderingServer.get_rendering_device() == null:
		return "gl_compatibility"
	return str(ProjectSettings.get_setting_with_override("rendering/renderer/rendering_method"))
