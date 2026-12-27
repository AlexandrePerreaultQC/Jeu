shader_type spatial;
// Arbres, palmiers et rochers peints : feuillage en cartes découpées dans une image, éclairé
// comme une masse ; tronc et pierre pleins (puff à 0). Vent et trouée devant la caméra : comme
// foliage.gdshader. Réglages : decor.gd.
render_mode cull_disabled, specular_disabled, diffuse_burley;
#include "res://shaders/leaf_card.gdshaderinc"

uniform float amplitude = 0.08;   // mètres, au plus haut (selon la météo)
uniform float from_height = 1.5;
uniform float to_height = 6.0;
uniform vec2 direction = vec2(0.83, 0.56);
uniform float speed = 1.2;
uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
uniform float near_reach = 0.0;    // mètres depuis la caméra, au plus
uniform float near_left = 0.15;    // part des points gardés tout près (tronc)
uniform float branches = 2.6;      // mètres : au-dessus, le bois est une branche

varying float shown;

void vertex() {
	depth_in = depth_at(VERTEX);
	NORMAL = soft_normal(VERTEX, NORMAL);
	vec3 at = MODEL_MATRIX[3].xyz;
	float phase = at.x * 0.31 + at.z * 0.23;
	float gust = 0.65 + 0.35 * sin(TIME * 0.37 + at.x * 0.021 + at.z * 0.017);
	float swing = sin(TIME * speed + phase) + 0.3 * sin(TIME * speed * 2.3 + phase * 1.7);
	// Les branches frémissent chacune à son rythme, le tronc penche d'un bloc.
	float flutter = puff * 0.35 * sin(TIME * 2.7 + dot(VERTEX, vec3(2.1, 1.3, 1.7)));
	vec3 push = vec3(direction.x, 0.0, direction.y) * (swing * gust + flutter) * amplitude * smoothstep(from_height, to_height, VERTEX.y);
	VERTEX += (push * mat3(MODEL_MATRIX)) / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz);
	shown = 1.0;
	if (near_reach > 0.0 && !IN_SHADOW_PASS) { // les ombres restent entières
		vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
		float limit = min(near_reach, distance(eye, viewer + vec3(0.0, 1.0, 0.0)));
		// Feuilles et branches s'effacent tout à fait ; le bas du tronc reste deviné.
		shown = mix(puff > 0.0 || VERTEX.y > branches ? 0.0 : near_left, 1.0, smoothstep(limit - 1.5, limit, distance(eye, (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz)));
	}
}

// Bord de la trouée : grain fin et irrégulier plutôt qu'une trame qui dessine des carreaux.
float grain(vec2 pixel) {
	return fract(52.9829189 * fract(dot(floor(pixel), vec2(0.06711056, 0.00583715))));
}

void fragment() {
	vec4 c = card(UV);
	if (c.a < 0.42 || (shown < 1.0 && grain(FRAGCOORD.xy) >= shown)) {
		discard;
	}
	ALBEDO = painted(c.rgb, COLOR.rgb, depth_in);
	BACKLIGHT = through * c.rgb * 2.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
