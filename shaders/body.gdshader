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
// Épaules, coudes et genoux souples (src/view/soft_joints.gd), avec les mêmes parts : la rotation
// (quaternion) de l'os d'avant, autour de l'origine de la pièce, et celle de l'os d'après, autour
// de joint_next_at. Par maille, pour que tout un personnage garde une seule matière.
instance uniform vec4 joint_held = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec4 joint_next = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_next_at = vec3(0.0);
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
	VERTEX = joint_next_at + part_turn(VERTEX - joint_next_at, joint_next, 1.0 - COLOR.a);
	NORMAL = part_turn(NORMAL, joint_next, 1.0 - COLOR.a);
	VERTEX = part_turn(VERTEX, joint_held, COLOR.b);
	NORMAL = part_turn(NORMAL, joint_held, COLOR.b);
}
