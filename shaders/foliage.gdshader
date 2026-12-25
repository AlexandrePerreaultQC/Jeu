shader_type spatial;
// Arbres et petites herbes du sol : couleurs des sommets, balancés par le vent. Affichage
// seul : le pied ne bouge pas, les collisions non plus. Force : wind_settings.gd.
render_mode specular_disabled, diffuse_burley;

uniform float amplitude = 0.08;   // mètres, au plus haut (réglée selon la météo)
// Vrai : le poids du balancement est dans UV.x ; faux : il suit la hauteur (from, to).
uniform bool by_uv = false;
uniform float from_height = 1.5;
uniform float to_height = 6.0;
uniform vec2 direction = vec2(0.83, 0.56);
uniform float speed = 1.2;
// Arbres : se trouent en points entre la caméra et le joueur, jamais au-delà de lui (aucun
// adversaire caché n'apparaît). near_reach à 0 : rien ne se troue.
uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
uniform float near_reach = 0.0;    // mètres depuis la caméra, au plus
uniform float near_left = 0.15;    // part des points gardés tout près

// Herbe rase : elle rapetisse avec la distance et s'éteint à shrink_far mètres (0 : jamais).
uniform float shrink_far = 0.0;
uniform float lift = 0.0;          // éclaircie la nuit, comme le sol (ground.gdshader)

varying float shown;

float bayer(vec2 p) {
	vec2 a = floor(mod(p, 4.0));
	vec2 b = floor(mod(a, 2.0));
	vec2 c = floor(a * 0.5);
	float low = mod(b.x * 2.0 + b.y * 3.0, 4.0);
	float high = mod(c.x * 2.0 + c.y * 3.0, 4.0);
	return (low * 4.0 + high + 0.5) / 16.0;
}

void vertex() {
	if (shrink_far > 0.0) {
		float gap = distance(MAIN_CAM_INV_VIEW_MATRIX[3].xyz, (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
		VERTEX *= 1.0 - smoothstep(shrink_far * 0.55, shrink_far, gap);
	}
	float weight = by_uv ? UV.x : smoothstep(from_height, to_height, VERTEX.y);
	// Les arbres bougent d'un bloc ; les brins du sol chacun à son rythme.
	vec3 at = by_uv ? (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz : MODEL_MATRIX[3].xyz;
	float phase = at.x * 0.31 + at.z * 0.23;
	float gust = 0.65 + 0.35 * sin(TIME * 0.37 + at.x * 0.021 + at.z * 0.017);
	float swing = sin(TIME * speed + phase) + 0.3 * sin(TIME * speed * 2.3 + phase * 1.7);
	vec3 push = vec3(direction.x, 0.0, direction.y) * swing * amplitude * gust * weight;
	// Du monde au repère de l'objet (rotation et échelle).
	VERTEX += (push * mat3(MODEL_MATRIX)) / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz);
	shown = 1.0;
	if (near_reach > 0.0 && !IN_SHADOW_PASS) { // les ombres restent entières
		vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
		float limit = min(near_reach, distance(eye, viewer + vec3(0.0, 1.0, 0.0)));
		float far = distance(eye, (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
		shown = mix(near_left, 1.0, smoothstep(limit - 1.5, limit, far));
	}
	COLOR.rgb *= 1.0 + lift;
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = pow(COLOR.rgb, vec3(2.2));
	}
}

void fragment() {
	if (bayer(FRAGCOORD.xy) >= shown) {
		discard;
	}
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
