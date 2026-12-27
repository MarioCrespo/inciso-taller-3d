// Halo cálido de la bombilla encendida: disco aditivo que siempre mira a la cámara, borde muy suave.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform vec3 color = vec3(1.0, 0.86, 0.6);
uniform float intensidad = 0.32;
vec3 lineal(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

void vertex() {
	// billboard
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float a = exp(-r * r * 5.0) * 0.85 + exp(-r * r * 40.0) * 0.6;
	a *= 1.0 - smoothstep(0.85, 1.0, r);
	ALBEDO = (OUTPUT_IS_SRGB ? color : lineal(color)) * a * intensidad;
}
