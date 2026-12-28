shader_type spatial;
// Les pièces d'un dragon (src/view/dragon_view.gd) : ici, comment chacune plie. Le cou et la queue se
// courbent sans cassure d'un tronçon à l'autre ; l'aile plie au coude, sa toile se gonfle et suit les
// doigts, qui se referment en éventail ; le pied plie à la cheville ; les flancs se gonflent. Mesures et
// réglages : src/view/dragon_limbs.gd. Peinture : body_paint.gdshaderinc.
render_mode diffuse_burley;
#include "res://shaders/body_paint.gdshaderinc"
const int CHAIN = 1;
const int WING = 2;
const int HAND = 3;
const int SHIN = 4;
const int TRUNK = 5;
const float GATHER = 0.45; // la toile des doigts refermés se ramasse vers le poignet (part)
uniform int piece = 0; // une des précédentes ; 0 : elle ne plie pas
uniform float side = 1.0; // -1 : miroir, à gauche
uniform vec3 joint = vec3(0.0); // bout du tronçon, poignet, cheville, ou milieu des côtes
uniform vec3 elbow = vec3(0.0);
uniform float blend = 0.3; // demi-largeur d'un pli (m)
instance uniform vec4 turn = vec4(0.0, 0.0, 0.0, 1.0); // rotation du tronçon, du coude ou de la cheville
instance uniform vec4 turn_next = vec4(0.0, 0.0, 0.0, 1.0); // … et du tronçon suivant
// Tronçon : part de son pli rendue au précédent, puis part prise au suivant. Aile et main : doigts refermés
// (part), repliés vers le coude (rad), toile gonflée vers le haut (m). Corps : flancs gonflés (part).
instance uniform vec4 loose = vec4(0.0);

// Tourne v, autour de l'axe debout, de a radians des z vers les -x.
vec3 spin(vec3 v, float a) {
	return vec3(v.x * cos(a) - v.z * sin(a), v.y, v.x * sin(a) + v.z * cos(a));
}

void vertex() {
	NOTE_REST
	VERTEX.x *= side; // tout se calcule à droite
	NORMAL.x *= side;
	if (piece == CHAIN) {
		float t = clamp(VERTEX.z / joint.z, 0.0, 1.0);
		float start = loose.x * (1.0 - smoothstep(0.0, blend, t));
		float end = loose.y * smoothstep(1.0 - blend, 1.0, t);
		VERTEX = joint + part_turn(VERTEX - joint, turn_next, end);
		NORMAL = part_turn(NORMAL, turn_next, end);
		vec4 back = vec4(-turn.xyz, turn.w);
		VERTEX = part_turn(VERTEX, back, start);
		NORMAL = part_turn(NORMAL, back, start);
	} else if (piece == HAND) {
		// Les doigts vont de 0 (dans l'axe du bras) à un quart de tour (vers l'arrière) ; le pouce, devant, ne bouge pas.
		float far = length(VERTEX.xz);
		float a = atan(VERTEX.z, VERTEX.x);
		float shut = (PI * 0.5 + loose.y - (PI * 0.5 - a) * (1.0 - loose.x) - a) * smoothstep(0.25, 0.9, far) * smoothstep(-0.7, -0.3, a);
		VERTEX = spin(VERTEX, shut);
		NORMAL = spin(NORMAL, shut);
		VERTEX.y += loose.z * far * far * 0.06;
	} else if (piece == WING) {
		float out_there = VERTEX.x;
		float bone = out_there < elbow.x ? elbow.z * out_there / elbow.x : mix(elbow.z, joint.z, (out_there - elbow.x) / (joint.x - elbow.x));
		float web = smoothstep(0.25, 0.9, VERTEX.z - bone) * smoothstep(0.0, 2.2, out_there); // la toile, loin de l'os et du flanc
		VERTEX.y += loose.z * web;
		// Son bord suit les doigts repliés en se resserrant, son attache au flanc reste.
		vec3 from = VERTEX - joint;
		float shut = loose.y * clamp(2.0 - atan(from.z, from.x) / (PI * 0.5), 0.0, 1.0) * web;
		VERTEX = joint + spin(from, shut) * (1.0 - GATHER * loose.x * web);
		float past = smoothstep(elbow.x - blend, elbow.x + blend, out_there);
		vec3 hinge = vec3(elbow.x, 0.0, 0.0);
		VERTEX = hinge + part_turn(VERTEX - hinge, turn, past);
		NORMAL = part_turn(NORMAL, turn, past);
	} else if (piece == SHIN) {
		float foot = 1.0 - smoothstep(joint.y - blend, joint.y + blend, VERTEX.y);
		VERTEX = joint + part_turn(VERTEX - joint, turn, foot);
		NORMAL = part_turn(NORMAL, turn, foot);
	} else if (piece == TRUNK) {
		float rib = 1.0 - smoothstep(0.0, 1.0, length((VERTEX.yz - joint.yz) / vec2(1.6, 1.9)));
		VERTEX.x *= 1.0 + loose.x * rib;
		VERTEX.y -= loose.x * rib * 0.6 * step(VERTEX.y, joint.y);
	}
	VERTEX.x *= side;
	NORMAL.x *= side;
}
