// Comment plient un corps, ses vêtements et ses armures. body.gdshader les peint ; power_ghost.gdshader pose dessus un voile de lumière, qui
// doit plier pareil : les réglages par maille ont donc le même numéro dans les deux (instance_index ; 0 : hurt, body_paint.gdshaderinc).
#include "res://shaders/part_turn.gdshaderinc"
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
instance uniform vec4 joint_held : instance_index(1) = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_held_at : instance_index(2) = vec3(0.0);
instance uniform vec4 joint_next : instance_index(3) = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec3 joint_next_at : instance_index(4) = vec3(0.0);
// Ce qui pend sous la ceinture (jupe, robe, pans de manteau ; soft_joints.gd, hang) : le bleu du sommet dit
// alors de combien il pend (m), 1 moins l'alpha s'il est devant (0) ou derrière (1). Chaque jambe pousse son
// côté. Par panneau : x, angle du tissu jusqu'au pli et y, après lui (rad, vers le dehors) ; z, longueur
// jusqu'au pli (m). Un sommet qui ne pend pas (bleu nul) est à la taille : 1 moins l'alpha dit alors de combien
// le bassin le tient encore, ce que l'on retrouve par la hauteur pour ceux qui pendent. hang_top : hauteur sous laquelle les sommets pendent ou plient ainsi (aucun, sauf
// bustes ; bien au-dessus du corps pour une jupe, que porte le bassin).
instance uniform float hang_top : instance_index(5) = -100.0;
instance uniform vec3 hang_front_right : instance_index(6) = vec3(0.0);
instance uniform vec3 hang_back_right : instance_index(7) = vec3(0.0);
instance uniform vec3 hang_front_left : instance_index(8) = vec3(0.0);
instance uniform vec3 hang_back_left : instance_index(9) = vec3(0.0);
instance uniform vec4 hang_sides : instance_index(10) = vec4(0.0); // sinus de l'écart vers le côté, au-dessus et au-dessous du pli : gauche, puis droite
instance uniform float hang_flat : instance_index(11) = 0.0; // couché sur le côté : quelle part de l'étoffe qui dépasse des jambes retombe dessus
instance uniform vec4 hang_thigh_left : instance_index(12) = vec4(0.0); // le sens de la cuisse, vue du bassin, et jusqu'où elle écarte le tissu (m) : rien si elle pend
instance uniform vec4 hang_thigh_right : instance_index(13) = vec4(0.0);
instance uniform vec4 waist_turn : instance_index(14) = vec4(0.0, 0.0, 0.0, 1.0); // de l'os qui porte la pièce à l'autre : du buste au bassin, ou l'inverse
// Ce qui rentre sous une armure, une pèlerine ou la tige d'une botte (player_kit.gd, UNDER) : x, de combien vers l'axe de la pièce (m) ;
// y et z, entre quelles hauteurs ; w, de combien le col s'abaisse (m).
instance uniform vec4 tight : instance_index(15) = vec4(0.0);
const vec2 COLLAR = vec2(1.42, 1.46);
const float SLOPE = 2.2; // l'étoffe rentre, puis ressort, sur une hauteur de tant de fois ce dont elle rentre : une bordure y garde sa place
const float THIN = 3.0; // … et garde au moins les deux tiers de son épaisseur
const vec2 SHOULDER = vec2(0.305, 1.375); // une emmanchure ne rentre pas : la manche y est cousue (body_parts.gd)
const vec2 ARMHOLE = vec2(0.13, 0.20); // à cette distance de l'épaule (de, à)
const vec3 WAIST = vec3(0.0, 0.93, 0.0); // où tournent le buste et le bassin (body_parts.gd)
const vec2 BEND = vec2(0.82, 1.07); // entre quelles hauteurs on passe du bassin à la poitrine (WAIST, soft_joints.gd)
const float TOP = 0.90; // d'où pend l'étoffe (SKIRT.top, soft_joints.gd)
const float SKIRT = 5.0; // une pièce qui pend jusqu'au-dessus de cette hauteur est une jupe : le bassin la porte
const float HALF = 0.12; // demi-largeur où le tissu passe d'une jambe à l'autre (m)
const vec2 SIDE = vec2(0.09, 0.10); // où l'étoffe passe du devant au derrière : à la ceinture, et par mètre plus bas (SKIRT.back, soft_joints.gd)
const float HEM = 0.004; // plus près que ça de la ceinture, rien ne pend (HEM, soft_joints.gd)
const float LEG = 0.19; // du milieu du corps au dehors d'une jambe (m)
const vec3 HIP = vec3(0.115, 0.82, 0.0); // d'où part une cuisse, et sa longueur (body_parts.gd)
const float THIGH = 0.41;
const float SEWN = 0.06; // plus près que ça de la ceinture (m), le tissu y est cousu : une cuisse l'écarte de moins en moins
const float PRESS = 0.85; // … et de cette part au plus : deux tissus qu'elle pousse gardent ainsi leur ordre
const float LEAD = 0.11; // la jambe qui pousse le plus écarte ce passage d'autant (m)
const vec2 ROUND = vec2(0.05, 0.04); // arrondi du tissu à la ceinture et au pli (m)
const float STIFF = 0.5; // le vert d'un long objet raide, comme un fourreau (STIFF_MARK, soft_joints.gd)
// De combien se déplace un point du tissu : x, sa place d'un côté à l'autre ; fall, de combien il pend ; supple :
// 1, ou 0 pour ce qui ne plie pas au genou.
vec3 sway(float x, float fall, float back, float supple) {
	vec2 lead = clamp(4.0 * vec2(hang_front_left.x - hang_front_right.x, hang_back_left.x - hang_back_right.x), -1.0, 1.0);
	float edge = LEAD * mix(lead.x, lead.y, back);
	float right = smoothstep(edge - HALF, edge + HALF, x);
	vec3 front = mix(hang_front_left, hang_front_right, right);
	vec3 behind = mix(hang_back_left, hang_back_right, right);
	vec3 way = mix(front, vec3(-behind.xy, behind.z), back);
	vec2 slope = mix(hang_sides.xy, hang_sides.zw, smoothstep(-HALF, HALF, x));
	vec2 rise = sqrt(1.0 - slope * slope); // un tissu écarté monte avec la jambe, il ne s'étire pas
	float knee = way.z / rise.x; // longueur du tissu jusqu'au pli
	float high = fall * fall / (fall + ROUND.x);
	float past = fall - knee;
	float low = supple * 0.5 * (past + sqrt(past * past + ROUND.y * ROUND.y) - sqrt(knee * knee + ROUND.y * ROUND.y) + knee);
	vec2 before = vec2(1.0 - rise.x * cos(way.x), -rise.x * sin(way.x));
	vec2 after = vec2(1.0 - rise.y * cos(way.y), -rise.y * sin(way.y));
	float spare = max(abs(x) - LEG, 0.0) * sign(x); // ce qui dépasse des jambes retombe dessus
	return vec3(high * slope.x + low * (slope.y - slope.x) - hang_flat * spare, high * before + low * (after - before));
}
// De combien une cuisse levée écarte un point du tissu qui passerait dedans.
vec3 pushed(vec3 place, vec4 thigh, float side) {
	vec3 from = place - vec3(HIP.x * side, HIP.yz);
	vec3 off = from - thigh.xyz * clamp(dot(from, thigh.xyz), 0.0, THIGH);
	float far = length(off);
	return off / max(far, 0.001) * max(thigh.w - far, 0.0) * PRESS;
}
// Redresse la normale d'un point du tissu, d'après trois autres points tout proches. Aucun calcul de la
// place n'y sert : le moteur dessine d'abord la seule profondeur, sans normale, et un calcul partagé y
// tomberait à peine à côté (le tissu se couvrirait de points de la couleur du ciel).
vec3 swayed(float at_x, vec3 normal, float fall, float back, float supple) {
	const float NEAR = 0.01;
	vec3 low = sway(at_x + 0.1 * NEAR, fall - NEAR, back + 0.01, supple);
	vec3 right = sway(at_x + NEAR, fall + 0.5 * NEAR, back + 0.01, supple) - low;
	vec3 left = sway(at_x - NEAR, fall + 0.4 * NEAR, back + 0.01, supple) - low;
	vec3 x = vec3(1.0, 0.0, 0.0) + (1.4 * right - 1.5 * left) / (2.91 * NEAR);
	vec3 y = vec3(0.0, 1.0, 0.0) - (1.1 * right + 0.9 * left) / (2.91 * NEAR);
	const vec3 Z = vec3(0.0, 0.0, 1.0);
	return normalize(normal.x * cross(y, Z) + normal.y * cross(Z, x) + normal.z * cross(x, y));
}
// De combien un sommet pend, et devant ou derrière. La couleur ne garde ses parts qu'au 255e près, soit 4 mm
// d'étoffe : deux tissus posés l'un sur l'autre s'y croisaient. Une étoffe retrouve ici les siennes, exactes, à sa
// place ; un morceau dur garde celles de son milieu, qui en sont plus loin.
vec2 hung(vec3 rest, vec2 kept) {
	float fall = TOP - rest.y;
	float side = SIDE.x + SIDE.y * fall;
	vec2 exact = vec2(fall, smoothstep(-side, side, rest.z));
	vec2 off = abs(exact - kept);
	return fall > HEM && max(off.x, off.y) < 0.004 ? exact : kept;
}

// Déplace ce qui pend, ou ce qui plie à la taille.
void hang(inout vec3 place, inout vec3 normal, float fall, float back, float supple) {
	float held = fall > 0.0 ? 1.0 - smoothstep(BEND.x, BEND.y, TOP - fall) : back; // par le bassin
	float other = hang_top > SKIRT ? 1.0 - held : held; // par l'os qui ne porte pas la pièce
	normal = part_turn(fall > 0.0 ? swayed(place.x, normal, fall, back, supple) : normal, waist_turn, other);
	place += sway(place.x, fall, back, supple);
	place += (pushed(place, hang_thigh_left, -1.0) + pushed(place, hang_thigh_right, 1.0)) * smoothstep(0.0, SEWN, fall) * supple;
	place = WAIST + part_turn(place - WAIST, waist_turn, other);
}
// Rotation autour de l'axe des épaules, sur le plan (y, z).
mat2 turn(float angle) {
	return mat2(vec2(cos(angle), sin(angle)), vec2(-sin(angle), cos(angle)));
}
// Plie un sommet au repos ; parts : la couleur du sommet.
void bend_body(inout vec3 place, inout vec3 normal, vec4 parts) {
	vec3 rest = place;
	if (tight.x != 0.0) {
		float slope = SLOPE * tight.x;
		float in_by = tight.x * smoothstep(tight.y, tight.y + slope, rest.y) * (1.0 - smoothstep(tight.z - slope, tight.z, rest.y))
				* smoothstep(ARMHOLE.x, ARMHOLE.y, distance(vec2(abs(rest.x), rest.y), SHOULDER));
		place.xz *= 1.0 - in_by / max(length(place.xz), THIN * in_by + 0.0001);
	}
	if (tight.w != 0.0) {
		place.y -= tight.w * smoothstep(COLLAR.x, COLLAR.y, rest.y);
	}
	if (bend_end != 0.0) { // la cheville d'abord, puis le genou emporte le tout
		mat2 m = turn(bend_end * (1.0 - parts.a));
		place.yz = bend_end_at.yz + m * (place.yz - bend_end_at.yz);
		normal.yz = m * normal.yz;
	}
	if (bend != 0.0) {
		mat2 m = turn(bend * parts.b);
		place.yz = bend_at.yz + m * (place.yz - bend_at.yz);
		normal.yz = m * normal.yz;
	}
	if (rest.y < hang_top) {
		vec2 fall = hung(rest, vec2(parts.b, 1.0 - parts.a));
		hang(place, normal, fall.x, fall.y, step(0.1, abs(parts.g - STIFF)));
	} else {
		place = joint_next_at + part_turn(place - joint_next_at, joint_next, 1.0 - parts.a);
		normal = part_turn(normal, joint_next, 1.0 - parts.a);
		place = joint_held_at + part_turn(place - joint_held_at, joint_held, parts.b);
		normal = part_turn(normal, joint_held, parts.b);
	}
}
