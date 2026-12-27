// Suelo marfil casi desmaterializado: del mismo color que el vacío; solo se percibe por las sombras
// suaves de las letras y por unas juntas de baldosa apenas trazadas que se disuelven con la distancia.
// El color de papel se aplica en ALBEDO (conversión sRGB correcta); light() solo devuelve un factor
// 1 (iluminado) .. tono_sombra (en sombra), sin depender de la energía de la luz.
shader_type spatial;
render_mode specular_disabled, ambient_light_disabled, fog_disabled;

uniform vec3 papel = vec3(0.953, 0.914, 0.851);
uniform vec3 tinta = vec3(0.45, 0.33, 0.22);
uniform vec3 tono_sombra = vec3(0.80, 0.73, 0.66);   // factor lineal (multiplica al papel)
uniform float fuerza_sombra = 1.0;
uniform float baldosa = 0.5;
uniform float fuerza_juntas = 0.12;
uniform float radio_juntas = 4.0;
uniform vec3 centro = vec3(0.0);
uniform float aporte_local = 0.35;          // peso de las luces no direccionales (lámpara del taller)

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

varying vec3 v_mundo;
vec3 lineal(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

void vertex() {
	v_mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = v_mundo.xz;
	vec2 g = abs(fract(p / baldosa + 0.5) - 0.5) * baldosa;      // distancia a la junta (m)
	float px = fwidth(p.x) + fwidth(p.y);
	float linea = 1.0 - smoothstep(0.0, 0.0011 + px * 0.45, min(g.x, g.y));
	// juntas discontinuas, como trazadas a mano: tramos y temblor
	float trazo = smoothstep(0.42, 0.8, ruido(p * 5.0 + ruido(p * 31.0) * 0.6)) * smoothstep(0.15, 0.6, ruido(p * 1.7 + 7.0));
	float r = length(p - centro.xz);
	float lejos = 1.0 - smoothstep(radio_juntas * 0.3, radio_juntas, r);
	// a distancia de la cámara también se apagan (sin línea de horizonte)
	float dcam = length(v_mundo - CAMERA_POSITION_WORLD);
	lejos *= 1.0 - smoothstep(3.0, 7.0, dcam);
	float marca = linea * trazo * lejos * fuerza_juntas / (1.0 + px * 60.0);
	vec3 col = mix(papel, tinta, marca);
	ALBEDO = OUTPUT_IS_SRGB ? col : lineal(col);   // Compatibility escribe directamente en sRGB
}

void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		float s = mix(1.0, ATTENUATION, fuerza_sombra);
		DIFFUSE_LIGHT += mix(tono_sombra, vec3(1.0), s);
	} else {
		// luces locales (lámpara): solo aclaran y calientan alrededor, con su caída y su sombra
		DIFFUSE_LIGHT += LIGHT_COLOR / PI * ATTENUATION * clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * aporte_local;
	}
}
