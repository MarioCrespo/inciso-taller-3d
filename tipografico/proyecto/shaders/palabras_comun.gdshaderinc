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
uniform float fundido_cercano_fin = 0.0;   // >0: las palabras pegadas a la cámara se desvanecen (0 = apagado)

// --- estilo (variantes visuales; los valores por defecto reproducen el prototipo original) ---
uniform float opacidad = 1.0;               // 1 - transparencia
uniform int modo_ciclo = 0;                 // 0 = dispersión (se va y reaparece), 1 = reconstrucción (vuelve desde lejos)
uniform vec4 fracciones = vec4(0.46, 0.34, 0.07, 0.13);   // adherida, dispersión, ausente, regeneración (del periodo)
uniform float vel_dispersion = 1.0;         // >1: se separan y alejan más deprisa
uniform float vel_regeneracion = 1.0;       // >1: vuelven antes a su sitio
uniform float distancia_deriva = 1.0;       // escala del recorrido de las palabras sueltas
uniform float evaporacion = 0.0;            // volatilidad añadida que crece con la altura
uniform float respiracion = 0.0;            // m: vaivén lento y amplio de toda la escultura
uniform float realce_contorno = 0.0;        // tinta extra en la silueta (palabras vistas de canto)
uniform float tiempo_frag = 0.0;            // reloj de los fragmentos (avanza con vel_dispersion, en CPU)
// --- balanceo (cortinas, pelo y vestido de la habitación; 0 = sin efecto, la silla no lo usa) ---
uniform float balanceo = 0.0;              // m de vaivén en el extremo libre
uniform float balanceo_pivote = 1.0;       // altura (mundo) por encima de la cual no hay vaivén
uniform float balanceo_largo = 1.0;        // distancia bajo el pivote a la que el vaivén es completo
uniform vec3 balanceo_dir = vec3(1.0, 0.0, 0.0);
uniform float balanceo_frec = 0.6;
uniform float balanceo_k_xz = 1.7;         // desfase horizontal: bajo = la tela se mueve entera, sin cizalla
uniform float balanceo_k_y = 2.3;          // desfase vertical: la onda baja con retraso
uniform float balanceo_peso = 1.5;         // exponente del peso (1 = rígido, como un péndulo)
// --- respiración de pecho (mujer): se hincha a lo largo de la normal alrededor de resp_centro ---
uniform float resp_pecho = 0.0;            // m
uniform float resp_centro = 1.3;
uniform float resp_alto = 0.25;
uniform float resp_frec = 1.3;             // rad/s (~4,8 s por ciclo)
// --- ráfaga común que entra por la ventana: la cortina primero, el pelo y el vestido después ---
uniform float rafaga_mezcla = 0.0;
uniform float rafaga_retraso = 0.0;
float rafaga(float t) {
	float r = (0.5 + 0.5 * sin(t * 0.19)) * (0.6 + 0.4 * sin(t * 0.071 + 1.3));
	return 0.3 + 0.7 * smoothstep(0.15, 0.85, r);
}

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
	// respiración: onda lenta que recorre la silla de abajo arriba
	desp += normal * respiracion * sin(t * 0.42 - base.y * 4.0 + h1(semilla + 2.2) * 0.8);
	if (resp_pecho > 0.0) {
		float wr = 1.0 - smoothstep(0.0, resp_alto, abs(base.y - resp_centro));
		float ciclo = 0.5 + 0.5 * sin(t * resp_frec);
		desp += normal * resp_pecho * wr * ciclo;
		desp.y += resp_pecho * 0.5 * wr * ciclo;
	}
	if (balanceo > 0.0) {
		float wb = pow(clamp((balanceo_pivote - base.y) / balanceo_largo, 0.0, 1.0), balanceo_peso);
		wb *= mix(1.0, rafaga(t - rafaga_retraso), rafaga_mezcla);
		float fb = t * balanceo_frec + base.y * balanceo_k_y + dot(base.xz, vec2(1.7, 1.1)) * (balanceo_k_xz / 1.7);
		vec3 bd = normalize(balanceo_dir);
		vec3 perp = normalize(cross(bd, vec3(0.0, 1.0, 0.0)) + vec3(0.0001));
		desp += balanceo_dir * balanceo * wb * (sin(fb) + 0.35 * sin(fb * 2.3 + 1.7));
		desp += perp * balanceo * wb * 0.3 * sin(fb + 1.6);
	}

	float alfa = 1.0;
	float periodo = mix(periodo_min, periodo_max, h1(semilla + 1.3));
	float distancia = mix(0.22, 0.85, h1(semilla + 4.4)) * distancia_deriva;
	vec3 v = normalize(viento + vec3(h1(semilla + 5.0) - 0.5, h1(semilla + 6.0) - 0.4, h1(semilla + 8.0) - 0.5) * 0.7);
	vec3 eje_giro = normalize(vec3(h1(semilla + 11.0) - 0.5, h1(semilla + 12.0) - 0.5, h1(semilla + 13.0) - 0.5));
	float giro_max = (h1(semilla + 14.0) - 0.5) * 3.2;

	if (fragmento) {
		// fragmento que emana de la escultura y se pierde en el aire (en reconstrucción: llega y se posa)
		float ph = fract(tiempo_frag / periodo + h1(semilla + 9.9));
		float u = modo_ciclo == 1 ? 1.0 - ph : ph;
		float e = u * u * (3.0 - 2.0 * u) * 0.35 + u * 0.65;
		float d = mix(0.5, 1.5, h1(semilla + 4.4)) * distancia_deriva;
		vec3 ruido = vec3(sin(u * 6.2831 * 1.3 + semilla * 40.0), sin(u * 6.2831 * 0.9 + semilla * 17.0),
				sin(u * 6.2831 * 1.1 + semilla * 29.0)) * 0.07 * u;
		desp += v * d * e + ruido;
		rel = rotar(rel, eje_giro, giro_max * u);
		alfa = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.45, 1.0, u));
	} else {
		float evap = evaporacion * smoothstep(0.2, 1.05, base.y) * (0.5 + h1(semilla + 21.0));
		float vef = clamp(vol * intensidad * (1.0 + cercania * ganancia_cercania) + evap * intensidad, 0.0, 1.0);
		if (vef > 0.001) {
			// duraciones en segundos: adherida, dispersión, ausente, regeneración
			float fa = fracciones.x * periodo;
			float fd = fracciones.y * periodo / max(vel_dispersion, 0.05);
			float fu = fracciones.z * periodo;
			float fr = fracciones.w * periodo / max(vel_regeneracion, 0.05);
			float T = fa + fd + fu + fr;
			float tt = fract(t / T + h1(semilla + 9.9)) * T;
			if (modo_ciclo == 0) {
				// adherida -> se separa y deriva perdiendo tinta -> ausente -> reaparece en su sitio
				if (tt >= fa && tt < fa + fd) {
					float u = (tt - fa) / fd;
					float e = u * u * (3.0 - 2.0 * u);
					vec3 ruido = vec3(sin(u * 5.0 + semilla * 40.0), sin(u * 4.1 + semilla * 17.0), sin(u * 3.3 + semilla * 29.0)) * 0.05 * u;
					desp += (v * distancia * e + ruido) * vef;
					rel = rotar(rel, eje_giro, giro_max * e * vef);
					alfa = 1.0 - smoothstep(0.25, 1.0, u) * vef;
				} else if (tt >= fa + fd && tt < fa + fd + fu) {
					alfa = 1.0 - vef;
				} else if (tt >= fa + fd + fu) {
					float u = (tt - fa - fd - fu) / fr;
					alfa = 1.0 - vef * (1.0 - smoothstep(0.0, 1.0, u));
				}
			} else {
				// reconstrucción: se disuelve en su sitio -> ausente -> reaparece lejos y vuelve despacio
				if (tt >= fa && tt < fa + fd) {
					float u = (tt - fa) / fd;
					desp += v * 0.03 * u * vef;
					alfa = 1.0 - smoothstep(0.0, 1.0, u) * vef;
				} else if (tt >= fa + fd && tt < fa + fd + fu) {
					alfa = 1.0 - vef;
				} else if (tt >= fa + fd + fu) {
					float u = (tt - fa - fd - fu) / fr;
					float e = 1.0 - pow(1.0 - u, 3.0);          // llega frenando
					float k = 1.0 - e;
					vec3 ruido = vec3(sin(u * 4.0 + semilla * 40.0), sin(u * 3.1 + semilla * 17.0), sin(u * 3.7 + semilla * 29.0)) * 0.06 * k;
					desp += (v * distancia * 1.6 * k + ruido) * vef;
					rel = rotar(rel, eje_giro, giro_max * k * vef);
					alfa = 1.0 - vef * (1.0 - smoothstep(0.0, 0.35, u));
				}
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
#ifndef PASADA_SOMBRA
	if (fundido_cercano_fin > 0.0) { lejos *= smoothstep(fundido_cercano_fin * 0.27, fundido_cercano_fin, dcam); }
#endif
	float canto = 1.0 - abs(dot(normal, (cam - base) / max(dcam, 1e-4)));
	float realce = 1.0 + realce_contorno * canto * canto;
	o_tinta = c.a * alfa * mod_luz * lejos * densidad_tinta * opacidad * realce;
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
