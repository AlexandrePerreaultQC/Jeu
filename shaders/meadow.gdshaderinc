// Couleur large des prés : la même pour le sol et pour les brins, qui s'y fondent au pied.
uniform vec3 mood = vec3(0.84, 0.86, 0.84);

// Bruit doux de 32 cases, lu dans une image (assets/decor/bruit) : bien moins cher qu'un calcul.
uniform sampler2D noise_map : filter_linear, repeat_enable;

float noise(vec2 p) {
	return textureLod(noise_map, p / 32.0, 0.0).r;
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float wide_tone(vec2 p) {
	return noise(p * 0.055) * 0.6 + noise(p * 0.23) * 0.4;
}

// Terre nue qui affleure : 0 pré, 1 terre.
float bare_ground(vec2 p) {
	return smoothstep(0.70, 0.79, noise(p * 0.21 + 11.0) * 0.72 + noise(p * 1.3) * 0.28);
}

vec3 meadow(vec3 base, vec2 p) {
	float wide = wide_tone(p);
	base *= mix(vec3(1.0), vec3(1.20, 1.05, 0.86), smoothstep(0.42, 0.72, wide) * 0.8);
	base = mix(base, base * vec3(0.72, 0.92, 0.86), smoothstep(0.46, 0.25, wide) * 0.7);
	base = mix(vec3(dot(base, vec3(0.3, 0.59, 0.11))), base, 0.74); // vert de sauge, jamais fluo
	return base * mood * mix(0.88, 1.08, wide);
}
