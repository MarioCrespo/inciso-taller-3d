// Técnica principal: tinta multiplicativa sobre el papel.
// blend_mul: cada palabra oscurece lo que hay detrás (papel, otras letras) -> independiente del orden,
// sin artefactos de clasificación de transparencias y con acumulación natural donde se cruzan trazos.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never, world_vertex_coords, shadows_disabled, fog_disabled;

#include "res://shaders/palabras_comun.gdshaderinc"

void vertex() {
	vec2 l; vec4 ce; float ti;
	palabra_vertex(VERTEX, UV, MODEL_MATRIX, INSTANCE_CUSTOM, CAMERA_POSITION_WORLD, l, ce, ti);
	v_luv = l; v_celda = ce; v_tinta = ti;
	// sin tinta todos sus píxeles se descartarían: triángulo degenerado (mismo resultado, sin rasterizar)
	if (ti < 0.003) { VERTEX = vec3(0.0); }
}

void fragment() {
	float a = palabra_cobertura(FRONT_FACING, v_luv, v_celda) * v_tinta;
	if (a < 0.003) {
		discard;
	}
	ALBEDO = mix(vec3(1.0), OUTPUT_IS_SRGB ? tinta.rgb : lineal(tinta.rgb), clamp(a, 0.0, 1.0));
}
