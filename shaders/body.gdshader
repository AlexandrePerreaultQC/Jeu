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
const int CLOTH = 3;
const int HOOD = 4;
const int HAIR = 6;
const int METAL = 7;
const int GLOWING = 8; // yeux, orbes et malédictions : brillent dans le noir
// Le motif couvre le buste : demi-largeur, bas et haut, en mètres.
const vec3 MOTIF_AREA = vec3(0.30, 0.90, 1.46);
// Coude, genou et cheville des grandes silhouettes (src/view/hinges.gd) : le bleu du sommet dit
// de combien il suit « bend », 1 moins l'alpha de combien il suit « bend_end » (un maillage sans
// poids a un bleu 0 et un alpha 1 : rien ne bouge).
uniform float bend = 0.0;
uniform vec3 bend_at = vec3(0.0);
uniform float bend_end = 0.0;
uniform vec3 bend_end_at = vec3(0.0);
// Robe et crins déjà peints en couleur (montures, src/view/breed_looks.gd) : leur couleur moyenne.
// La teinture remplace cette couleur et garde les nuances ; les marques d'une autre couleur (liste
// blanche, peinture de guerre) restent, et la corne des sabots, plus basse que « hoof » dans la pièce
// du pied (zone CLOTH). 0 : l'image est grise, à teinter.
uniform vec3 robe_mean = vec3(0.0);
uniform vec3 crins_mean = vec3(0.0);
uniform float hoof = 0.0;
const vec3 LUMA = vec3(0.3, 0.59, 0.11);
// Épaules, coudes et genoux souples (src/view/soft_joints.gd), avec les mêmes parts : la rotation
// (quaternion) de l'os d'avant, autour de l'origine de la pièce, et celle de l'os d'après, autour
// de joint_next_at. Par maille, pour que tout un personnage garde une seule matière.
instance uniform vec4 joint_held = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec4 joint_next = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_next_at = vec3(0.0);
varying vec3 at;
varying flat int zone;
varying float chest;
// Rotation autour de l'axe des épaules, sur le plan (y, z).
mat2 turn(float angle) {
	return mat2(vec2(cos(angle), sin(angle)), vec2(-sin(angle), cos(angle)));
}
// Tourne v d'une part (0 à 1) de la rotation q.
vec3 part_turn(vec3 v, vec4 q, float part) {
	float s = length(q.xyz);
	if (s < 0.0001 || part <= 0.0) {
		return v;
	}
	float a = atan(s, q.w) * part;
	vec3 axis = q.xyz * (sin(a) / s);
	return v + 2.0 * cross(axis, cross(axis, v) + cos(a) * v);
}
void vertex() {
	at = VERTEX;
	zone = int(COLOR.r * 8.0 + 0.5);
	chest = COLOR.g;
	if (bend_end != 0.0) { // la cheville d'abord, puis le genou emporte le tout
		mat2 m = turn(bend_end * (1.0 - COLOR.a));
		VERTEX.yz = bend_end_at.yz + m * (VERTEX.yz - bend_end_at.yz);
		NORMAL.yz = m * NORMAL.yz;
	}
	if (bend != 0.0) {
		mat2 m = turn(bend * COLOR.b);
		VERTEX.yz = bend_at.yz + m * (VERTEX.yz - bend_at.yz);
		NORMAL.yz = m * NORMAL.yz;
	}
	VERTEX = joint_next_at + part_turn(VERTEX - joint_next_at, joint_next, 1.0 - COLOR.a);
	NORMAL = part_turn(NORMAL, joint_next, 1.0 - COLOR.a);
	VERTEX = part_turn(VERTEX, joint_held, COLOR.b);
	NORMAL = part_turn(NORMAL, joint_held, COLOR.b);
}
// Une robe peinte prend une autre couleur.
vec3 redye(vec3 color, vec3 mean, vec3 tint) {
	float light = dot(color, LUMA) / dot(mean, LUMA);
	float other = distance(color / (color.r + color.g + color.b + 0.02), mean / (mean.r + mean.g + mean.b + 0.02));
	float mark = max(smoothstep(0.13, 0.20, other) * smoothstep(0.45, 0.70, light), smoothstep(2.0, 2.6, light));
	return mix(tint * 0.88 * pow(light, 0.7), color, mark);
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
		tint = mix(vec3(dot(tint, LUMA)), tint, 0.84);
		vec3 mean = zone == TUNIC || zone == CLOTH ? robe_mean : zone == HAIR ? crins_mean : vec3(0.0);
		if (mean.g > 0.0) {
			float horn = zone == CLOTH ? 1.0 - smoothstep(hoof - 0.006, hoof, at.y + 0.1 * at.z) : 0.0;
			color = mix(redye(color, mean, tint), color, horn);
		} else {
			color *= 1.85 * tint;
		}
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
