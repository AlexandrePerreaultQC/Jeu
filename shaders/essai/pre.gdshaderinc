// Couleur large des prés : la même pour le sol et pour les brins, qui s'y fondent au pied.
uniform sampler2D earth_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mood = vec3(0.84, 0.86, 0.84);

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float wide_tone(vec2 p) {
	return noise(p * 0.055) * 0.6 + noise(p * 0.23) * 0.4;
}

// Terre nue qui affleure : 0 pré, 1 terre.
float bare_ground(vec2 p) {
	return smoothstep(0.66, 0.76, noise(p * 0.21 + 11.0) * 0.72 + noise(p * 1.3) * 0.28);
}

vec3 meadow(vec3 base, vec2 p) {
	float wide = wide_tone(p);
	base *= mix(vec3(1.0), vec3(1.20, 1.05, 0.86), smoothstep(0.42, 0.72, wide) * 0.8);
	base = mix(base, base * vec3(0.72, 0.92, 0.86), smoothstep(0.46, 0.25, wide) * 0.7);
	base = mix(vec3(dot(base, vec3(0.3, 0.59, 0.11))), base, 0.74); // vert de sauge, jamais fluo
	return base * mood * mix(0.88, 1.08, wide);
}
