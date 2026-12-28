shader_type spatial;
// Tronc et tête des bêtes, qui plient d'un seul tenant : dos, queue et souffle ; encolure, nuque et
// oreilles ; et leurs pattes, cousues au tronc, aux genoux et aux chevilles. Le pli dépend de la place du point
// au repos, la maille n'a besoin d'aucun poids. Cotes et même calcul pour ce qui s'y accroche :
// src/view/beast_flex.gd. Peinture : body_paint.gdshaderinc.
render_mode diffuse_burley;
#include "res://shaders/body_paint.gdshaderinc"
uniform bool head_piece = false; // la tête et l'encolure ; sinon le tronc et la queue

// Tronc. back : hauteur de l'axe du dos, demi-longueur qui plie, milieu et demi-longueur des côtes.
uniform vec4 back = vec4(1.0);
uniform vec3 tail_at = vec3(0.0);
uniform vec3 tail_along = vec3(0.0); // de la racine au bout ; 0 : pas de queue
uniform vec4 rump = vec4(0.0, 0.0, 1.0, 0.03); // la queue est derrière ce plan : son écart à la racine, sa normale (y, z), son fondu
uniform bool hairy_tail = false; // elle est faite de crins : tous ceux de l'arrière, et ce qu'elle porte (vert du sommet)
const int TAIL_BONES = 3;
instance uniform vec4 spine = vec4(0.0); // dos rond (+), courbé vers la gauche (+), tordu, gonflé par le souffle
instance uniform vec4 tail = vec4(0.0); // racine : levée, vers la gauche ; bout : de même (rad)

// Encolure et tête, dans le repère de leur pièce.
uniform vec3 neck_at = vec3(0.0); // l'encolure plie autour de ce point ; son pied est l'origine
uniform vec3 nape_at = vec3(0.0); // la nuque
uniform vec4 nape_out = vec4(0.0, 0.0, -1.0, 0.05); // la tête est devant ce plan (sa normale), fondu en w
uniform vec2 neck_ease = vec2(0.0, 1.0); // où l'encolure commence et finit de plier, en part de sa longueur
uniform vec4 ear = vec4(0.0); // pied des oreilles (y, z), leur hauteur (0 : aucune), et leur écart du milieu
uniform bool coat_ears = false; // seule la robe se couche : ni le plumet, ni la corne, ni la têtière qui les entourent
instance uniform vec4 neck_turn = vec4(0.0, 0.0, 0.0, 1.0); // rotations (quaternions)
instance uniform vec4 nape_turn = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec2 stretch = vec2(0.0); // encolure allongée (part), oreilles couchées (rad)

// Patte, dans le repère de chaque pièce. joints : l'articulation d'avant (y, z) et celle d'après (y). across : vers où
// se mesure la hauteur au-dessus de chacune (y, z). folds : l'os d'avant tient la pièce à partir de la 2e hauteur
// et la lâche à la 1re ; l'os d'après l'emporte à la 3e, et plus du tout à la 4e.
uniform bool leg_piece = false;
instance uniform vec3 joints = vec3(0.0);
instance uniform vec4 across = vec4(1.0, 0.0, 1.0, 0.0);
instance uniform vec4 folds = vec4(1.0e3, 2.0e3, -2.0e3, -1.0e3);
instance uniform vec4 held = vec4(0.0, 0.0, 0.0, 1.0); // rotations (quaternions) : de l'os d'avant, de celui d'après
instance uniform vec4 next = vec4(0.0, 0.0, 0.0, 1.0);

vec3 spin(vec3 v, vec3 axis, float angle) {
	return mix(axis * dot(axis, v), v, cos(angle)) + cross(axis, v) * sin(angle);
}

void wag(inout vec3 p, inout vec3 n, float own) {
	float along = dot(p - tail_at, tail_along) / dot(tail_along, tail_along);
	vec3 side = normalize(cross(tail_along, vec3(1.0, 0.0, 0.0)));
	for (int k = TAIL_BONES - 1; k >= 0; k--) { // du bout vers la racine
		float from = float(k) / float(TAIL_BONES);
		float part = own * smoothstep(from - 0.10, from + 0.16, along);
		vec2 turned = -mix(tail.xy, tail.zw, float(k) / float(TAIL_BONES - 1)) * part;
		vec3 joint = tail_at + tail_along * from;
		p = joint + spin(spin(p - joint, side, turned.y), vec3(1.0, 0.0, 0.0), turned.x);
		n = spin(spin(n, side, turned.y), vec3(1.0, 0.0, 0.0), turned.x);
	}
}

void bend_back(inout vec3 p, inout vec3 n) {
	if (tail_along != vec3(0.0)) {
		float own = smoothstep(0.0, rump.w, dot(p.yz - tail_at.yz, rump.yz) - rump.x);
		if (hairy_tail) { // les mèches de dessous naissent un peu devant la racine
			own = zone == HAIR || chest > 0.5 ? step(tail_at.z - 0.15, p.z) : 0.0;
		}
		if (own > 0.0) {
			wag(p, n, own);
		}
	}
	float rib = 1.0 - smoothstep(0.2, 1.0, abs(p.z - back.z) / back.w);
	p.x *= 1.0 + spine.w * rib;
	p.y += (p.y - back.x) * spine.w * rib * (p.y < back.x ? 0.7 : 0.15);
	float u = clamp(p.z, -back.y, back.y);
	float k = u / back.y;
	float sag = 0.5 * u * k;
	vec3 local = p - vec3(0.0, back.x, u);
	vec3 x = vec3(1.0, 0.0, 0.0);
	vec3 y = vec3(0.0, 1.0, 0.0);
	vec3 z = vec3(0.0, 0.0, 1.0);
	p = vec3(-spine.y * sag, back.x - spine.x * sag, u)
			+ spin(spin(spin(local, z, spine.z * k), x, spine.x * k), y, -spine.y * k);
	n = spin(spin(spin(n, z, spine.z * k), x, spine.x * k), y, -spine.y * k);
}

void bend_neck(inout vec3 p, inout vec3 n) {
	float up = dot(p, nape_at) / dot(nape_at, nape_at);
	float head = smoothstep(-nape_out.w, nape_out.w, dot(p - nape_at, nape_out.xyz));
	if (ear.z > 0.0 && abs(p.x) > ear.w && (!coat_ears || zone == TUNIC)) {
		float tip = smoothstep(0.0, 0.3, (p.y - ear.x) / ear.z);
		vec3 foot = vec3(p.x, ear.xy);
		p = foot + spin(p - foot, vec3(1.0, 0.0, 0.0), stretch.y * tip);
		n = spin(n, vec3(1.0, 0.0, 0.0), stretch.y * tip);
	}
	p = nape_at + part_turn(p - nape_at, nape_turn, head) + nape_at * stretch.x * clamp(up, 0.0, 1.0);
	float part = smoothstep(neck_ease.x, neck_ease.y, up);
	p = neck_at + part_turn(p - neck_at, neck_turn, part);
	n = part_turn(part_turn(n, nape_turn, head), neck_turn, part);
}

void bend_leg(inout vec3 p, inout vec3 n) {
	vec3 top = vec3(0.0, joints.xy);
	vec3 low = vec3(0.0, joints.z, 0.0);
	float before = smoothstep(folds.x, folds.y, dot(p.yz - top.yz, across.xy));
	float after = 1.0 - smoothstep(folds.z, folds.w, dot(p.yz - low.yz, across.zw));
	p = low + part_turn(p - low, next, after);
	p = top + part_turn(p - top, held, before);
	n = part_turn(part_turn(n, next, after), held, before);
}

void vertex() {
	NOTE_REST
	if (head_piece) {
		bend_neck(VERTEX, NORMAL);
	} else if (leg_piece) {
		bend_leg(VERTEX, NORMAL);
	} else {
		bend_back(VERTEX, NORMAL);
	}
}
