shader_type spatial;
// Feuillage peint des buissons (les herbes hautes et les champs : bush.gdshader) : se troue tout près de la caméra et autour du joueur caché,
// pour que lui voie encore. Trame de points : ni tri ni transparence à calculer.
render_mode cull_disabled, specular_disabled, diffuse_burley;
#include "res://shaders/leaf_card.gdshaderinc"

uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
// Balancement, en mètres par mètre de hauteur (surface_settings.gd, selon la météo).
uniform float sway_amount = 0.03;
uniform float solid = 0.0; // 1 : le cœur plein, où l'image ne découpe rien

varying float shown;

void vertex() {
	depth_in = depth_at(VERTEX);
	NORMAL = soft_normal(VERTEX, NORMAL);
	vec3 centre = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	// Léger balancement, nul au pied : la touffe penche d'un bloc et cache autant.
	float phase = TIME * 1.3 + centre.x * 0.7 + centre.z * 0.5;
	float reach = sway_amount * max(VERTEX.y, 0.0);
	VERTEX.x += sin(phase + VERTEX.z * 0.6) * reach;
	VERTEX.z += sin(phase * 0.8 + VERTEX.x * 0.6) * reach * 0.6;
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float inside = 1.0 - smoothstep(1.4, 2.4, distance(centre.xz, viewer.xz) / size);
	inside *= 1.0 - smoothstep(2.0, 4.0, abs(centre.y - viewer.y));
	float close = smoothstep(0.8, 3.0, distance(at, CAMERA_POSITION_WORLD));
	shown = min(mix(1.0, 0.5, inside), close);
}

void fragment() {
	vec4 c = card(UV);
	if (c.a + solid < 0.42 || bayer(FRAGCOORD.xy) >= shown) {
		discard;
	}
	c.rgb *= mix(1.0, mix(0.45, 1.0, clamp(c.a, 0.0, 1.0)), solid); // entre les feuilles du cœur, l'ombre
	ALBEDO = painted(c.rgb, COLOR.rgb, depth_in);
	BACKLIGHT = through * c.rgb * 2.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
