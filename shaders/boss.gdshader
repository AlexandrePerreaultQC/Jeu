shader_type spatial;
// Le buste d'un boss, d'une seule maille : il plie à la taille et à la nuque, respire, et ses étoffes
// traînent. Chaque sommet dit ce qu'il suit : bleu, de 0 (bassin) à 0,5 (poitrine) puis 1 (tête) ;
// alpha, 1 moins sa part d'étoffe (0 à la ceinture, 1 à l'ourlet). Où ça plie, et le même calcul pour
// les épaules et les lumières : src/view/boss_flex.gd. Peinture : body_paint.gdshaderinc.
render_mode diffuse_burley;
#include "res://shaders/body_paint.gdshaderinc"
uniform vec3 waist_at = vec3(0.0);
uniform vec3 neck_at = vec3(0.0);
uniform vec3 ribs = vec3(1.2, 0.3, 0.02); // milieu et demi-hauteur des côtes, ampleur du souffle
uniform float legs = 0.0; // part du pas que l'étoffe suit
const vec2 FLAT = vec2(0.16, 0.8); // couché : où est le sol derrière lui (m), part qui y retombe
instance uniform vec4 waist_turn = vec4(0.0, 0.0, 0.0, 1.0); // rotations (quaternions)
instance uniform vec4 neck_turn = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 chest_move = vec3(0.0); // poitrine levée (m), gonflée (part) ; étoffe à plat (1 sur le dos, -1 sur le ventre)
instance uniform vec4 cloth = vec4(0.0); // ourlet : de côté, en long (m) ; pied droit et pied gauche, en long (m)

void vertex() {
	NOTE_REST
	float trunk = min(COLOR.b * 2.0, 1.0);
	float head = max(COLOR.b * 2.0 - 1.0, 0.0);
	float hang = 1.0 - COLOR.a;
	float rib = (1.0 - smoothstep(0.0, 1.0, abs(VERTEX.y - ribs.x) / ribs.y)) * (1.0 - head);
	VERTEX.xz *= 1.0 + ribs.z * chest_move.y * rib * vec2(0.6, 1.0);
	if (hang > 0.0) {
		// Devant, l'étoffe est poussée par la jambe qui avance ; derrière, par celle qui recule.
		float stride = mix(cloth.w, cloth.z, smoothstep(-0.14, 0.14, VERTEX.x));
		float front = 1.0 - smoothstep(-0.10, 0.10, VERTEX.z);
		float pushed = mix(max(stride, 0.0), min(stride, 0.0), front) * legs * hang;
		vec2 swept = cloth.xy * hang * hang;
		VERTEX.xz += swept + vec2(0.0, pushed);
		VERTEX.y += (abs(pushed) + length(swept)) * 0.25 * hang; // tirée de côté, elle remonte
		VERTEX.z = mix(VERTEX.z, sign(chest_move.z) * FLAT.x, abs(chest_move.z) * FLAT.y * hang); // couché, elle s'étale au sol
	}
	VERTEX = neck_at + part_turn(VERTEX - neck_at, neck_turn, head);
	NORMAL = part_turn(NORMAL, neck_turn, head);
	VERTEX = waist_at + part_turn(VERTEX - waist_at, waist_turn, trunk);
	NORMAL = part_turn(NORMAL, waist_turn, trunk);
	VERTEX.y += chest_move.x * trunk;
}
