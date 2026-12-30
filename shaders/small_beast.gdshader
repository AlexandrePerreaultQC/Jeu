shader_type spatial;
// Les petites bêtes (src/view/small_beasts.gd) : une bête entière en une seule maille, dont chaque partie tourne autour de
// son articulation. Vert du sommet : sa partie ; bleu : de combien il suit le pli de cette partie. Ce que fait chaque bête à cet
// instant : quatre nombres (INSTANCE_CUSTOM), que « gain » et « soft_gain » changent en angles. Peinture : body_paint.gdshaderinc.
// Les deux côtés des faces : une forme allégée s'entrouvre sous l'aile, et l'on y voit l'intérieur plutôt que le pré.
render_mode diffuse_burley, cull_disabled;
#include "res://shaders/body_paint.gdshaderinc"
const int PARTS = 8;
uniform vec3 joint_at[PARTS];
uniform vec3 joint_axis[PARTS];
uniform vec4 gain[PARTS];
uniform vec3 soft_at[PARTS];
uniform vec3 soft_axis[PARTS];
uniform vec4 soft_gain[PARTS];
uniform float held[PARTS]; // 1 : cette partie suit le corps (la partie 0) ; 0 : elle reste au sol

void turn(inout vec3 p, inout vec3 n, vec3 pivot, vec3 axis, float angle) {
	float c = cos(angle);
	float s = sin(angle);
	vec3 v = p - pivot;
	p = pivot + mix(axis * dot(axis, v), v, c) + cross(axis, v) * s;
	n = mix(axis * dot(axis, n), n, c) + cross(axis, n) * s;
}

void vertex() {
	NOTE_REST
	int part = int(COLOR.g * float(PARTS) + 0.5);
	vec4 act = INSTANCE_CUSTOM;
	turn(VERTEX, NORMAL, soft_at[part], soft_axis[part], dot(soft_gain[part], act) * COLOR.b);
	turn(VERTEX, NORMAL, joint_at[part], joint_axis[part], dot(gain[part], act));
	if (part > 0 && held[part] > 0.5) {
		turn(VERTEX, NORMAL, joint_at[0], joint_axis[0], dot(gain[0], act));
	}
}
