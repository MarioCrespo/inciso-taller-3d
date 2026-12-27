// Emisor de sombras de las palabras (cast_shadow = SHADOWS_ONLY).
// En el mapa de sombras un trazo de pluma ocupa menos de un texel: se usa la cobertura media de la
// palabra (mip del canal G) con un umbral bajo. La sombra resultante es una franja de escritura difusa,
// como el gris de lápiz de las sombras del boceto.
shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, world_vertex_coords, fog_disabled, specular_disabled;

#define PASADA_SOMBRA
#include "res://shaders/palabras_comun.gdshaderinc"

uniform float umbral_sombra = 0.06;

void vertex() {
	vec2 l; vec4 ce; float ti;
	// en la pasada de sombras la "cámara" es la de la luz, lejana: se evita el fundido por distancia
	palabra_vertex(VERTEX, UV, MODEL_MATRIX, INSTANCE_CUSTOM, vec3(0.0, 1.0, 0.0), l, ce, ti);
	v_luv = l; v_celda = ce; v_tinta = ti;
	// sin tinta suficiente nunca supera el umbral: triángulo degenerado, no se rasteriza (mismo resultado, menos coste)
	if (ti * 1.3 < umbral_sombra) { VERTEX = vec3(0.0); }
}

void fragment() {
	vec2 uv = v_celda.xy + clamp(v_luv, vec2(0.002), vec2(0.998)) * v_celda.zw;
	float cob = textureLod(atlas, uv, 7.0).g;
	ALBEDO = vec3(0.0);
	ALPHA = cob * clamp(v_tinta * 1.3, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = umbral_sombra;
}
