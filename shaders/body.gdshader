shader_type spatial;
// Corps, vêtements et armures peints : comment ils plient. La peinture est dans body_paint.gdshaderinc.
render_mode diffuse_burley;
#include "res://shaders/body_paint.gdshaderinc"
// Coude, genou et cheville des grandes silhouettes (src/view/hinges.gd) : le bleu du sommet dit
// de combien il suit « bend », 1 moins l'alpha de combien il suit « bend_end » (un maillage sans
// poids a un bleu 0 et un alpha 1 : rien ne bouge).
uniform float bend = 0.0;
uniform vec3 bend_at = vec3(0.0);
uniform float bend_end = 0.0;
uniform vec3 bend_end_at = vec3(0.0);
// Articulations souples (src/view/soft_joints.gd), avec les mêmes parts : la rotation (quaternion)
// de l'os d'avant, autour de joint_held_at (l'origine de la pièce pour un membre), et celle de l'os
// d'après, autour de joint_next_at. Par maille : tout un personnage garde une seule matière.
instance uniform vec4 joint_held = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_held_at = vec3(0.0);
instance uniform vec4 joint_next = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_next_at = vec3(0.0);
// Ce qui pend sous la ceinture (jupe, robe, pans de manteau ; soft_joints.gd, hang) : le bleu du sommet dit
// alors de combien il pend (m), 1 moins l'alpha s'il est devant (0) ou derrière (1). Chaque jambe pousse son
// côté. Par panneau : x, angle du tissu jusqu'au pli et y, après lui (rad, vers le dehors) ; z, longueur
// jusqu'au pli (m). hang_top : hauteur sous laquelle les sommets pendent (aucun, sauf jupes et manteaux).
instance uniform float hang_top = -100.0;
instance uniform vec3 hang_front_right = vec3(0.0);
instance uniform vec3 hang_back_right = vec3(0.0);
instance uniform vec3 hang_front_left = vec3(0.0);
instance uniform vec3 hang_back_left = vec3(0.0);
instance uniform vec4 hang_sides = vec4(0.0); // pentes vers le côté, au-dessus et au-dessous du pli : gauche, puis droite
instance uniform vec4 hang_turn = vec4(0.0, 0.0, 0.0, 1.0); // du buste au bassin : les pans d'un manteau suivent le bassin
const vec3 WAIST = vec3(0.0, 0.93, 0.0); // où tournent le buste et le bassin (body_parts.gd)
const float SETTLE = 0.25; // sous la ceinture, longueur sur laquelle un manteau passe du buste au bassin (m)
const float HALF = 0.12; // demi-largeur où le tissu passe d'une jambe à l'autre (m)
const float LEAD = 0.06; // la jambe qui pousse le plus écarte ce passage d'autant (m)
const vec2 ROUND = vec2(0.05, 0.04); // arrondi du tissu à la ceinture et au pli (m)
// De combien se déplace un point du tissu : x, sa place d'un côté à l'autre ; fall, de combien il pend.
vec3 sway(float x, float fall, float back) {
	vec2 lead = clamp(4.0 * vec2(hang_front_left.x - hang_front_right.x, hang_back_left.x - hang_back_right.x), -1.0, 1.0);
	float edge = LEAD * mix(lead.x, lead.y, back);
	float right = smoothstep(edge - HALF, edge + HALF, x);
	vec3 front = mix(hang_front_left, hang_front_right, right);
	vec3 behind = mix(hang_back_left, hang_back_right, right);
	vec3 way = mix(front, vec3(-behind.xy, behind.z), back);
	vec2 slope = mix(hang_sides.xy, hang_sides.zw, smoothstep(-HALF, HALF, x));
	float high = fall * fall / (fall + ROUND.x);
	float past = fall - way.z;
	float low = 0.5 * (past + sqrt(past * past + ROUND.y * ROUND.y) - sqrt(way.z * way.z + ROUND.y * ROUND.y) + way.z);
	vec2 before = vec2(1.0 - cos(way.x), -sin(way.x));
	vec2 after = vec2(1.0 - cos(way.y), -sin(way.y));
	return vec3(high * slope.x + low * (slope.y - slope.x), high * before + low * (after - before));
}
// Déplace le tissu et redresse sa normale, d'après trois autres points tout proches. Aucun calcul de la
// place ne sert à la normale : le moteur dessine d'abord la seule profondeur, sans normale, et un calcul
// partagé y tomberait à peine à côté (le tissu se couvrirait de points de la couleur du ciel).
void hang(inout vec3 place, inout vec3 normal, float fall, float back) {
	const float NEAR = 0.01;
	vec3 low = sway(place.x + 0.1 * NEAR, fall - NEAR, back + 0.01);
	vec3 right = sway(place.x + NEAR, fall + 0.5 * NEAR, back + 0.01) - low;
	vec3 left = sway(place.x - NEAR, fall + 0.4 * NEAR, back + 0.01) - low;
	vec3 x = vec3(1.0, 0.0, 0.0) + (1.4 * right - 1.5 * left) / (2.91 * NEAR);
	vec3 y = vec3(0.0, 1.0, 0.0) - (1.1 * right + 0.9 * left) / (2.91 * NEAR);
	const vec3 Z = vec3(0.0, 0.0, 1.0);
	normal = normalize(normal.x * cross(y, Z) + normal.y * cross(Z, x) + normal.z * cross(x, y));
	normal = part_turn(normal, hang_turn, smoothstep(0.0, SETTLE, fall + NEAR));
	place = WAIST + part_turn(place + sway(place.x, fall, back) - WAIST, hang_turn, smoothstep(0.0, SETTLE, fall));
}
// Rotation autour de l'axe des épaules, sur le plan (y, z).
mat2 turn(float angle) {
	return mat2(vec2(cos(angle), sin(angle)), vec2(-sin(angle), cos(angle)));
}
void vertex() {
	NOTE_REST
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
	if (VERTEX.y < hang_top) {
		hang(VERTEX, NORMAL, COLOR.b, 1.0 - COLOR.a);
	} else {
		VERTEX = joint_next_at + part_turn(VERTEX - joint_next_at, joint_next, 1.0 - COLOR.a);
		NORMAL = part_turn(NORMAL, joint_next, 1.0 - COLOR.a);
		VERTEX = joint_held_at + part_turn(VERTEX - joint_held_at, joint_held, COLOR.b);
		NORMAL = part_turn(NORMAL, joint_held, COLOR.b);
	}
}
