#ifndef PART_TURN
#define PART_TURN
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
#endif
