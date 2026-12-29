// La peinture des corps, vêtements, armures et bêtes (tools/blender) : body.gdshader et
// beast.gdshader plient la maille, chacun à sa façon, et la peignent ici. Le rouge du sommet dit la
// zone : les zones teintées sont grises dans l'image et prennent la couleur de la tenue. Réglages :
// body_parts.gd.
#include "res://shaders/part_turn.gdshaderinc"
uniform sampler2D skin : filter_linear_mipmap_anisotropic;
uniform vec3 tints[8];
uniform sampler2D motif : filter_linear, repeat_disable; // motif de la tenue, sur le buste
uniform bool patterned = false;
const int TUNIC = 1;
const int TRIM = 2;
const int CLOTH = 3;
const int HOOD = 4;
const int HAIR = 6;
const int METAL = 7;
const int GLOWING = 8; // yeux, orbes et malédictions : brillent dans le noir
// Le motif couvre le buste : demi-largeur, bas et haut, en mètres.
const vec3 MOTIF_AREA = vec3(0.30, 0.90, 1.46);
const float MOTIF_TOP = 1.488; // il monte tel quel jusqu'au pied du col, pas plus haut
// Blason d'un joueur, cousu sur l'habit ou peint sur le plastron et le sac (player_kit.gd, CRESTED). crest_way : -1 devant, 1 dans le
// dos, 0 sans blason ; crest_at : son milieu, puis sa demi-taille (m) ; crest_over : aussi sur ce qui n'est pas de l'étoffe teinte.
uniform sampler2D crest : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float crest_way = 0.0;
uniform vec4 crest_at = vec4(0.0, 0.0, 1.0, 1.0);
uniform bool crest_over = false;
const float CREST_GROUND = 0.30; // clarté moyenne du cuir et du métal : plus sombre, le blason y est dans l'ombre
const vec2 CREST_LIGHT = vec2(0.55, 1.35);
// Robe et crins déjà peints en couleur (montures, src/view/breed_looks.gd) : leur couleur moyenne.
// La teinture remplace cette couleur et garde les nuances ; les marques d'une autre couleur (liste
// blanche, peinture de guerre) restent, et la corne des sabots, plus basse que « hoof » dans la pièce
// du pied (zone CLOTH). 0 : l'image est grise, à teinter.
uniform vec3 robe_mean = vec3(0.0);
uniform vec3 crins_mean = vec3(0.0);
uniform float hoof = 0.0;
uniform float glow = 1.3; // éclat de ce qui brille dans le noir
uniform bool plain = false; // sans image : la maille porte ses couleurs dans ses sommets (src/view/sheep_mesh.gd)
const vec3 LUMA = vec3(0.3, 0.59, 0.11);
instance uniform float hurt = 0.0; // 1 : l'éclair rouge d'un coup reçu (src/view/flash.gd)
const vec4 HURT = vec4(1.0, 0.25, 0.2, 0.7);
varying vec3 at;
varying flat int zone;
varying float chest;
// À écrire en tête de vertex(), avant tout pli : la peinture suit la maille au repos.
#define NOTE_REST at = VERTEX; zone = plain ? 0 : int(COLOR.r * 8.0 + 0.5); chest = COLOR.g;
// Une robe peinte prend une autre couleur.
vec3 redye(vec3 color, vec3 mean, vec3 tint) {
	float light = dot(color, LUMA) / dot(mean, LUMA);
	float other = distance(color / (color.r + color.g + color.b + 0.02), mean / (mean.r + mean.g + mean.b + 0.02));
	float mark = max(smoothstep(0.13, 0.20, other) * smoothstep(0.45, 0.70, light), smoothstep(2.0, 2.6, light));
	return mix(tint * 0.88 * pow(light, 0.7), color, mark);
}
void fragment() {
	vec3 color = plain ? COLOR.rgb : texture(skin, UV).rgb;
	float bare = dot(color, LUMA); // clarté de l'image, avant la teinture
	if (zone != 0 && zone < METAL) {
		vec3 tint = tints[zone];
		if (patterned && chest > 0.5 && (zone == TUNIC || zone == HOOD)) {
			vec2 p = vec2(at.x / MOTIF_AREA.x * sign(at.z), (at.y - MOTIF_AREA.y) / (MOTIF_AREA.z - MOTIF_AREA.y));
			tint = mix(tint, tints[TRIM], texture(motif, vec2(p.x * 0.5 + 0.5, 1.0 - p.y)).r * step(at.y, MOTIF_TOP));
		}
		// Teinture végétale : un peu rabattue, jamais fluo.
		tint = mix(vec3(dot(tint, LUMA)), tint, 0.84);
		vec3 mean = zone == TUNIC || zone == CLOTH ? robe_mean : zone == HAIR ? crins_mean : vec3(0.0);
		if (mean.g > 0.0) {
			float horn = zone == CLOTH ? 1.0 - smoothstep(hoof - 0.006, hoof, at.y + 0.1 * at.z) : 0.0;
			color = mix(redye(color, mean, tint), color, horn);
		} else {
			color *= 1.85 * tint;
		}
	}
	if (crest_way != 0.0) {
		vec2 p = (at.xy - crest_at.xy) / crest_at.zw * vec2(crest_way, 1.0); // la droite de qui le regarde
		vec4 sewn = texture(crest, vec2(p.x, -p.y) * 0.5 + 0.5);
		bool cloth = zone == TUNIC || zone == TRIM;
		if (at.z * crest_way > 0.0 && max(abs(p.x), abs(p.y)) < 1.0 && (cloth || crest_over)) {
			float relief = cloth ? 1.85 * bare : bare / CREST_GROUND;
			color = mix(color, sewn.rgb * clamp(relief, CREST_LIGHT.x, CREST_LIGHT.y), sewn.a);
		}
	}
	if (!OUTPUT_IS_SRGB) {
		color = pow(max(color, vec3(0.0)), vec3(2.2));
	}
	ALBEDO = color;
	bool shiny = zone == METAL;
	ALBEDO *= shiny ? 1.25 : 1.0;
	EMISSION = zone == GLOWING ? color * glow : vec3(0.0);
	METALLIC = shiny ? 0.2 : 0.0;
	ROUGHNESS = shiny ? 0.45 : 0.95;
	SPECULAR = shiny ? 0.6 : 0.15;
	if (hurt > 0.0) {
		vec3 red = OUTPUT_IS_SRGB ? HURT.rgb : pow(HURT.rgb, vec3(2.2));
		ALBEDO *= 1.0 - HURT.a * hurt;
		EMISSION = mix(EMISSION, red, HURT.a * hurt);
		SPECULAR = 0.0;
	}
}
