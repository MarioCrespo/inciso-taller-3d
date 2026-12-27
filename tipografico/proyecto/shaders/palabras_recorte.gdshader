// Técnica alternativa (comparativa): tinta opaca con recorte alfa y antialias por cobertura (MSAA).
// Escribe profundidad: las letras de delante ocultan a las de detrás (más "sólido", menos dibujo).
// Con cast_shadow = SHADOWS_ONLY se usa también como emisor de sombras de la técnica multiplicativa.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque, world_vertex_coords, fog_disabled;

#include "res://shaders/palabras_comun.gdshaderinc"

uniform float umbral = 0.45;

void vertex() {
	vec2 l; vec4 ce; float ti;
	palabra_vertex(VERTEX, UV, MODEL_MATRIX, INSTANCE_CUSTOM, CAMERA_POSITION_WORLD, l, ce, ti);
	v_luv = l; v_celda = ce; v_tinta = ti;
}

void fragment() {
	float a = palabra_cobertura(FRONT_FACING, v_luv, v_celda);
	ALBEDO = OUTPUT_IS_SRGB ? tinta.rgb : lineal(tinta.rgb);
	ALPHA = a * clamp(v_tinta * 1.4, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = umbral;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = v_luv * vec2(512.0, 128.0);
}
