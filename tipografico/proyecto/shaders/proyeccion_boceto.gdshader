// Tinta del boceto proyectada sobre los volúmenes 3D desde la cámara calibrada del boceto (casco visual).
// - Relieves (id_objeto > 0): superficie píxel a píxel de cada objeto a su profundidad; lleva el boceto tal cual.
//   Las «faldas» (saltos de profundidad dentro de un objeto) solo se ven en el punto exacto del boceto.
// - La sala (id 0: paredes, suelo, techo) lleva el boceto donde el boceto la ve y, donde el boceto pinta un objeto
//   delante, el fondo reconstruido (papel y luz sin el objeto).
// - Fuera del encuadre del boceto: papel.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;

uniform sampler2D boceto : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D fondo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D profundidad : filter_nearest, repeat_disable;
uniform sampler2D ids : filter_nearest, repeat_disable;
uniform mat4 vista_boceto;                  // mundo -> cámara del boceto
uniform vec4 intrinsecos;                   // focal (px), cx, cy, profundidad máxima codificada (m)
uniform vec2 tam_boceto = vec2(1672.0, 941.0);
uniform int id_objeto = 0;
uniform bool falda = false;             // saltos de profundidad dentro de un objeto
uniform float ver_faldas = 1.0;         // 1 solo en el punto exacto del boceto
uniform vec3 papel = vec3(0.937, 0.875, 0.816);   // pared iluminada medida en el boceto (239, 223, 208)
uniform float tolerancia = 0.03;
uniform vec3 luz_px = vec3(0.0, 0.0, 1.0);   // bombilla en el boceto: x, y, radio (px)
uniform float caida_luz = 0.0;              // 0..1: la luz tiembla (solo el taller)
uniform float fundido_borde = 90.0;   // px fuera del encuadre hasta el papel

varying vec3 v_mundo;

vec3 lineal(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

void vertex() {
	v_mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c = (vista_boceto * vec4(v_mundo, 1.0)).xyz;
	float z = -c.z;
	vec3 color = lineal(papel);
	if (z > 0.02) {
		vec2 px = vec2(intrinsecos.y + intrinsecos.x * c.x / z, intrinsecos.z - intrinsecos.x * c.y / z);
		// fuera del encuadre, el dibujo se deshace en papel: se prolonga el borde y se funde (dentro, intacto)
		vec2 pxc = clamp(px, vec2(0.5), tam_boceto - vec2(0.5));
		float fuera = length(px - pxc);
		float f = 1.0 - smoothstep(0.0, fundido_borde, fuera);
		vec2 uv = pxc / tam_boceto;
		vec2 idm = texture(ids, uv).rg;
		int delante = int(floor(idm.g * 255.0 + 0.5));
		if (id_objeto == 0) {
			vec2 rg = texture(profundidad, uv).rg;
			float d = (floor(rg.r * 255.0 + 0.5) * 256.0 + floor(rg.g * 255.0 + 0.5)) / 65535.0 * intrinsecos.w;
			bool la_ve = delante == 0 && abs(z - d) < tolerancia + 0.012 * z;
			vec3 c0 = (la_ve || fuera > 0.0) ? texture(boceto, uv).rgb : texture(fondo, uv).rgb;
			if (fuera > 0.0) {
				c0 = mix(texture(fondo, uv).rgb, c0, 0.35);
			}
			color = mix(color, c0, f);
		} else {
			// relieve: cada celda cubre exactamente sus píxeles del boceto
			if (falda && ver_faldas < 0.5) {
				discard;
			}
			color = mix(color, texture(boceto, uv).rgb, f);
		}
	}
	if (caida_luz > 0.0) {
		vec3 cc = (vista_boceto * vec4(v_mundo, 1.0)).xyz;
		vec2 pl = vec2(intrinsecos.y + intrinsecos.x * cc.x / max(-cc.z, 0.02), intrinsecos.z - intrinsecos.x * cc.y / max(-cc.z, 0.02));
		float gl = exp(-dot(pl - luz_px.xy, pl - luz_px.xy) / (luz_px.z * luz_px.z));
		color *= 1.0 - caida_luz * (0.25 + 0.45 * gl);
	}
	ALBEDO = color;
}
