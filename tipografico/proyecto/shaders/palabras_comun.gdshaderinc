// Código común de las palabras-instancia (MultiMesh). Incluido por los shaders de tinta, recorte y sombra.
//
// Malla: QuadMesh 1x1 centrado (plano XY, normal +Z). La transformación de cada instancia orienta X a lo largo
// de la línea de escritura (escala = ancho de la palabra), Y en la circunferencia (escala = alto) y Z hacia fuera.
//
// INSTANCE_CUSTOM:
//   r = índice de celda del atlas + fracción de ancho útil * 0,999
//   g = semilla 0..1 (fase, periodo, deriva)
//   b = volatilidad base 0..1  (+2 si es fragmento flotante permanente)
//   a = peso de tinta 0..1 (las zonas periféricas llevan menos tinta)

uniform sampler2D atlas : hint_default_black, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float columnas = 8.0;
uniform float filas = 32.0;
// Colores en sRGB SIN hint source_color: en Godot 4.3 el valor por defecto de un uniform source_color no se
// linealiza si el material no lo asigna; se convierte aquí explícitamente.
uniform vec4 tinta = vec4(0.32, 0.19, 0.09, 1.0);
vec3 lineal(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
uniform float densidad_tinta = 1.0;
uniform float grosor = 0.035;                // >0 engorda el trazo, <0 lo afina (unidades del campo)
uniform float suavidad_aa = 0.75;
uniform vec3 dir_luz = vec3(-0.45, 0.75, -0.48);
uniform float modelado_luz = 0.25;          // cuánto aclara la tinta en el lado iluminado
uniform vec3 viento = vec3(0.62, 0.5, -0.28);
uniform float intensidad = 1.0;             // control global del desprendimiento (0 = quieto)
uniform float cercania = 0.0;               // 0..1, suavizado en CPU (acercamiento del jugador)
uniform float ganancia_cercania = 1.6;
uniform float tiempo_anim = 0.0;            // reloj propio (se puede pausar)
uniform float periodo_min = 9.0;
uniform float periodo_max = 19.0;
uniform float oscilacion = 0.0016;          // m de microoscilación
uniform float fundido_lejano_ini = 7.0;
uniform float fundido_lejano_fin = 14.0;

varying vec2 v_luv;
varying vec4 v_celda;
varying float v_tinta;

float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }

vec3 rotar(vec3 v, vec3 eje, float a) {
	float c = cos(a), s = sin(a);
	return v * c + cross(eje, v) * s + eje * dot(eje, v) * (1.0 - c);
}

void palabra_vertex(inout vec3 vertex, vec2 uv, mat4 model, vec4 c, vec3 cam, out vec2 o_luv, out vec4 o_celda, out float o_tinta) {
	float idx = floor(c.r);
	float frac = clamp(fract(c.r) / 0.999, 0.05, 1.0);
	vec2 celda = vec2(mod(idx, columnas), floor(idx / columnas));
	o_celda = vec4(celda / vec2(columnas, filas), vec2(frac / columnas, 1.0 / filas));
	o_luv = uv;

	float semilla = c.g;
	bool fragmento = c.b > 1.5;
	float vol = fragmento ? 1.0 : c.b;
	vec3 base = (model * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 normal = normalize(model[2].xyz);
	vec3 rel = vertex - base;

	float t = tiempo_anim;
	// microoscilación: milímetros, fases no sincronizadas
	vec3 desp = normal * oscilacion * sin(t * (0.55 + 0.5 * h1(semilla + 3.1)) + semilla * 61.0);
	desp += normalize(viento) * oscilacion * 0.6 * sin(t * (0.37 + 0.3 * h1(semilla + 7.7)) + semilla * 23.0);

	float alfa = 1.0;
	float periodo = mix(periodo_min, periodo_max, h1(semilla + 1.3));
	float ph = fract(t / periodo + h1(semilla + 9.9));
	float distancia = mix(0.22, 0.85, h1(semilla + 4.4));
	vec3 v = normalize(viento + vec3(h1(semilla + 5.0) - 0.5, h1(semilla + 6.0) - 0.4, h1(semilla + 8.0) - 0.5) * 0.7);
	vec3 eje_giro = normalize(vec3(h1(semilla + 11.0) - 0.5, h1(semilla + 12.0) - 0.5, h1(semilla + 13.0) - 0.5));
	float giro_max = (h1(semilla + 14.0) - 0.5) * 3.2;

	if (fragmento) {
		// fragmento que emana de la escultura y se pierde en el aire
		float u = ph;
		float e = u * u * (3.0 - 2.0 * u) * 0.35 + u * 0.65;
		float d = mix(0.5, 1.5, h1(semilla + 4.4));
		vec3 ruido = vec3(sin(u * 6.2831 * 1.3 + semilla * 40.0), sin(u * 6.2831 * 0.9 + semilla * 17.0),
				sin(u * 6.2831 * 1.1 + semilla * 29.0)) * 0.07 * u;
		desp += v * d * e + ruido;
		rel = rotar(rel, eje_giro, giro_max * u);
		alfa = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.45, 1.0, u));
	} else {
		float vef = clamp(vol * intensidad * (1.0 + cercania * ganancia_cercania), 0.0, 1.0);
		if (vef > 0.001) {
			// ciclo: adherida -> se separa y deriva perdiendo tinta -> ausente -> reaparece en su sitio
			const float A = 0.46;
			const float B = 0.80;
			const float C = 0.87;
			if (ph >= A && ph < B) {
				float u = (ph - A) / (B - A);
				float e = u * u * (3.0 - 2.0 * u);
				vec3 ruido = vec3(sin(u * 5.0 + semilla * 40.0), sin(u * 4.1 + semilla * 17.0), sin(u * 3.3 + semilla * 29.0)) * 0.05 * u;
				desp += (v * distancia * e + ruido) * vef;
				rel = rotar(rel, eje_giro, giro_max * e * vef);
				alfa = 1.0 - smoothstep(0.25, 1.0, u) * vef;
			} else if (ph >= B && ph < C) {
				alfa = 1.0 - vef;
			} else if (ph >= C) {
				alfa = 1.0 - vef * (1.0 - smoothstep(C, 1.0, ph));
			}
		}
	}
	vertex = base + rel + desp;

	// tinta: peso base, modelado suave por la luz (lado en sombra algo más denso), fundido lejano
	float luz = abs(dot(normal, normalize(dir_luz)));
	float lado = dot(normal, normalize(dir_luz)) > 0.0 ? 1.0 : 0.0;
	float mod_luz = 1.0 - modelado_luz * luz * lado;
	float dcam = length(base - cam);
	float lejos = 1.0 - smoothstep(fundido_lejano_ini, fundido_lejano_fin, dcam);
	o_tinta = c.a * alfa * mod_luz * lejos * densidad_tinta;
}

float palabra_cobertura(bool frente, vec2 p_luv, vec4 p_celda) {
	vec2 luv = p_luv;
	if (!frente) {
		luv.x = 1.0 - luv.x;   // vista desde detrás: la palabra se lee al derecho, no en espejo
	}
	vec2 uv = p_celda.xy + clamp(luv, vec2(0.002), vec2(0.998)) * p_celda.zw;
	vec2 m = texture(atlas, uv).rg;
	float w = max(fwidth(m.r) * suavidad_aa, 1e-4);
	float a = smoothstep(0.5 - w, 0.5 + w, m.r + grosor);
	// muy lejos (trazo menor que un píxel): cobertura media de los mipmaps, como un lápiz que se aclara
	float lejos = smoothstep(0.05, 0.2, w);
	a = mix(a, clamp(m.g * 2.4, 0.0, 1.0), lejos);
	return a;
}
