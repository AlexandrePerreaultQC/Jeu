shader_type sky;
// Ciel du jour et de la nuit : dégradé, soleil ou lune, étoiles, nuages à facettes.

uniform vec3 top : source_color = vec3(0.30, 0.55, 0.86);
uniform vec3 horizon : source_color = vec3(0.74, 0.84, 0.91);
uniform vec3 disc_color : source_color = vec3(1.0, 0.95, 0.8);
uniform vec3 disc_dir = vec3(0.0, 1.0, 0.0);
uniform float disc_size = 0.03;
uniform float stars = 0.0;
uniform float cloud = 0.0;
uniform vec3 cloud_color : source_color = vec3(1.0);
uniform float drift = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void sky() {
	float up = clamp(EYEDIR.y, 0.0, 1.0);
	vec3 c = mix(horizon, top, pow(up, 0.55));
	float veil = 0.0;
	if (EYEDIR.y > 0.01) {
		vec2 p = EYEDIR.xz / (EYEDIR.y + 0.12) * 1.6 + vec2(drift, drift * 0.4);
		float n = noise(p) * 0.6 + noise(p * 2.3 + 7.0) * 0.3 + noise(p * 5.1) * 0.1;
		float edge = mix(0.80, 0.22, cloud);
		veil = smoothstep(edge, edge + 0.10, n) * smoothstep(0.01, 0.16, EYEDIR.y) * min(cloud * 4.0, 1.0);
		if (stars > 0.0) {
			// Une étoile au plus par case d'une grille posée sur la sphère.
			vec3 q = floor(EYEDIR * 140.0);
			float s = hash(q.xy + q.z * 17.3);
			vec3 in_cell = fract(EYEDIR * 140.0) - 0.5;
			c += vec3(0.9, 0.93, 1.0) * step(0.9965, s) * smoothstep(0.45, 0.1, length(in_cell))
					* stars * smoothstep(0.02, 0.25, EYEDIR.y);
		}
	}
	float near = distance(normalize(EYEDIR), normalize(disc_dir));
	c = mix(c, disc_color, smoothstep(disc_size, disc_size * 0.85, near));
	c += disc_color * 0.18 * pow(max(1.0 - near, 0.0), 6.0);
	COLOR = mix(c, cloud_color, veil * 0.85);
}
