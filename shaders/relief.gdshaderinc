// Le relief d'une image, pour une maille sans tangentes : dans le repère que donnent les bords du point à l'écran.
// ux, uy : de combien le point d'image change d'un point de l'écran à l'autre.
vec3 relief(vec3 normal, vec3 at, vec2 ux, vec2 uy, vec3 texel, float force) {
	vec3 n = texel * 2.0 - 1.0;
	vec3 dx = dFdx(at);
	vec3 dy = dFdy(at);
	vec3 a = cross(dy, normal);
	vec3 b = cross(normal, dx);
	vec3 t = a * ux.x + b * uy.x;
	vec3 v = a * ux.y + b * uy.y;
	float big = max(dot(t, t), dot(v, v));
	if (big < 1e-20) {
		return normal;
	}
	float k = inversesqrt(big);
	return normalize(normal * max(n.z, 0.2) + (t * n.x - v * n.y) * k * force);
}
