shader_type spatial;
// Corps, vêtements et armures peints (tools/blender). Le rouge du sommet dit la zone : les zones
// teintées sont grises dans l'image et prennent la couleur de la tenue. Réglages : body_parts.gd.
render_mode diffuse_burley;
uniform sampler2D skin : filter_linear_mipmap_anisotropic;
uniform vec3 tints[8];
uniform sampler2D motif : filter_nearest, repeat_disable; // motif de la tenue, sur le buste
uniform bool patterned = false;
const int TUNIC = 1;
const int TRIM = 2;
const int HOOD = 4;
const int METAL = 7;
const int GLOWING = 8; // yeux, orbes et malédictions : brillent dans le noir
// Le motif couvre le buste : demi-largeur, bas et haut, en mètres.
const vec3 MOTIF_AREA = vec3(0.30, 0.90, 1.46);
varying vec3 at;
varying flat int zone;
varying float chest;
void vertex() {
	at = VERTEX;
	zone = int(COLOR.r * 8.0 + 0.5);
	chest = COLOR.g;
}
void fragment() {
	vec3 color = texture(skin, UV).rgb;
	if (zone != 0 && zone < METAL) {
		vec3 tint = tints[zone];
		if (patterned && chest > 0.5 && (zone == TUNIC || zone == HOOD)) {
			vec2 p = vec2(at.x / MOTIF_AREA.x * sign(at.z), (at.y - MOTIF_AREA.y) / (MOTIF_AREA.z - MOTIF_AREA.y));
			tint = mix(tint, tints[TRIM], texture(motif, vec2(p.x * 0.5 + 0.5, 1.0 - p.y)).r);
		}
		// Teinture végétale : un peu rabattue, jamais fluo.
		tint = mix(vec3(dot(tint, vec3(0.3, 0.59, 0.11))), tint, 0.84);
		color *= 1.85 * tint;
	}
	if (!OUTPUT_IS_SRGB) {
		color = pow(max(color, vec3(0.0)), vec3(2.2));
	}
	ALBEDO = color;
	bool shiny = zone == METAL;
	ALBEDO *= shiny ? 1.25 : 1.0;
	EMISSION = zone == GLOWING ? color * 1.3 : vec3(0.0);
	METALLIC = shiny ? 0.2 : 0.0;
	ROUGHNESS = shiny ? 0.45 : 0.95;
	SPECULAR = shiny ? 0.6 : 0.15;
}
