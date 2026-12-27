// Trazo continuo de plumilla (rasgos finos del rostro): cinta orientada a la superficie, tinta multiplicativa.
// COLOR.a = tinta del punto (afilada en los extremos); UV.x = recorrido, UV.y = través de la cinta.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never, fog_disabled, shadows_disabled;

uniform vec4 tinta = vec4(0.32, 0.19, 0.09, 1.0);
vec3 lineal(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
float h(float n) { return fract(sin(n * 91.7) * 43758.5453); }

void fragment() {
	float borde = 1.0 - smoothstep(0.55, 1.0, abs(UV.y * 2.0 - 1.0));
	// grano de pluma: presión irregular a lo largo del trazo
	float grano = 0.8 + 0.2 * sin(UV.x * 900.0 + h(floor(UV.x * 60.0)) * 6.0);
	float a = clamp(COLOR.a * borde * grano * 1.5, 0.0, 1.0);
	if (a < 0.01) { discard; }
	ALBEDO = mix(vec3(1.0), OUTPUT_IS_SRGB ? tinta.rgb : lineal(tinta.rgb), a);
}
