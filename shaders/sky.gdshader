shader_type sky;
// Ciel du jour et de la nuit : dégradé, lueur du côté de l'astre, soleil ou lune,
// étoiles, nuages peints en volutes. Sans TIME : le ciel n'est recalculé
// que lorsque ambience.gd change un réglage.

uniform vec3 aurora_low = vec3(0.10, 0.85, 0.55);  // bas du voile
uniform vec3 aurora_high = vec3(0.45, 0.25, 0.80); // haut du voile
uniform float aurora_height = 0.22;                // au-dessus de l'horizon
uniform float aurora_strength = 0.85;
uniform vec3 top : source_color = vec3(0.22, 0.47, 0.84);
uniform vec3 horizon : source_color = vec3(0.73, 0.85, 0.93);
uniform vec3 glow_color : source_color = vec3(1.0, 0.95, 0.85);
uniform float glow = 0.2;
uniform vec3 disc_color : source_color = vec3(1.0, 0.95, 0.8);
uniform vec3 disc_dir = vec3(0.0, 1.0, 0.0);
uniform float disc_size = 0.036;
uniform float moon = 0.0;
uniform float stars = 0.0;
uniform float cloud = 0.0;
uniform vec3 cloud_color : source_color = vec3(1.0);
uniform vec3 cloud_shade : source_color = vec3(0.75);
uniform float drift = 0.0;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float puff(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float heap(vec2 p) {
	p += (vec2(puff(p * 0.9 + 3.0), puff(p * 0.9 + 19.0)) - 0.5) * 0.7;
	return puff(p) * 0.52 + puff(p * 2.1 + 7.0) * 0.25 + puff(p * 4.3 + 1.0) * 0.13 + puff(p * 8.9) * 0.07 + puff(p * 17.0) * 0.03;
}

// Distance à un centre, mesurée comme pour un polygone à n côtés.
float polygon(vec2 p, float n) {
	float part = 6.28318 / n;
	return length(p) * cos(mod(atan(p.y, p.x), part) - part * 0.5) / cos(part * 0.5);
}

float star_layer(vec3 dir, float grid, float share) {
	vec3 q = floor(dir * grid);
	float s = hash(q.xy + q.z * 17.3);
	if (s < 1.0 - share) {
		return 0.0;
	}
	float twinkle = 0.75 + 0.25 * sin(drift * 250.0 + s * 4000.0);
	return smoothstep(0.42, 0.12, length(fract(dir * grid) - 0.5)) * twinkle
			* (0.45 + 0.55 * fract(s * 977.0));
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	float up = clamp(dir.y, 0.0, 1.0);
	vec3 c = mix(horizon, top, pow(up, 0.52));
	vec3 to_disc = normalize(disc_dir);
	float facing = max(dot(dir, to_disc), 0.0);
	float side = max(dot(normalize(dir.xz + vec2(0.00001)), normalize(to_disc.xz + vec2(0.00001))), 0.0);
	float low = 1.0 - up;
	low *= low * low;
	// Lueur de l'horizon du côté du soleil.
	c = mix(c, glow_color, clamp(glow * low * low * (0.25 + 0.75 * side * side * side), 0.0, 1.0));

	if (stars > 0.0 && dir.y > 0.02) {
		float high = smoothstep(0.02, 0.22, dir.y) * stars;
		float band = dot(dir, vec3(0.80, -0.36, 0.48));
		band = exp(-band * band * 22.0);
		c += vec3(0.20, 0.24, 0.38) * band * (0.35 + 0.65 * heap(dir.xz * 7.0 + dir.y * 3.0)) * 0.35 * high;
		c += vec3(0.9, 0.93, 1.0) * (star_layer(dir, 110.0, 0.006)
				+ star_layer(dir, 230.0, 0.006 + 0.02 * band) * 0.7) * high;
	}

	// Aurore boréale : un voile ondulant au-dessus de l'horizon, avec les étoiles.
	if (stars > 0.0 && dir.y > 0.03) {
		// Multiples entiers de l'angle et bruit lu sur le cercle : le voile se referme sans coupure.
		float x = atan(dir.x, dir.z);
		vec2 around = normalize(dir.xz + vec2(0.00001));
		float wave = aurora_height + 0.09 * sin(x * 4.0) + 0.05 * sin(x * 9.0 + 2.0);
		float h = dir.y - wave;
		float veil = smoothstep(-0.02, 0.015, h) * exp(-max(h, 0.0) * 7.0);
		float rays = 0.35 + 0.65 * heap(around * 10.5 + dir.y * 1.5);
		c += mix(aurora_low, aurora_high, smoothstep(0.02, 0.28, h)) * veil * rays * stars * aurora_strength;
	}
	// Halo puis disque, à pans comme le reste.
	float halo = facing * facing;
	halo *= halo;
	halo *= halo;
	c += disc_color * (0.10 * halo * halo + 0.32 * pow(facing, 300.0)) * (1.0 - 0.45 * moon);
	if (facing > 0.99) {
		vec3 right = normalize(cross(to_disc, vec3(0.0, 1.0, 0.001)));
		vec3 above = cross(right, to_disc);
		vec2 p = vec2(dot(dir, right), dot(dir, above)) / disc_size;
		float shape = smoothstep(1.04, 0.96, length(p));
		vec3 face = disc_color;
		if (moon > 0.5) {
			face *= 1.0 - 0.11 * step(polygon(p - vec2(-0.32, 0.22), 6.0), 0.30)
					- 0.09 * step(polygon(p - vec2(0.28, -0.30), 5.0), 0.24)
					- 0.07 * step(polygon(p - vec2(0.18, 0.45), 6.0), 0.15);
		}
		c = mix(c, face, shape);
	}

	if (dir.y > 0.01 && cloud > 0.001) {
		// Projection presque stéréographique : les amas gardent leur forme jusqu'à l'horizon,
		// juste un peu aplatis.
		vec2 p = dir.xz / (dir.y + 0.75) * 5.0 + vec2(drift, drift * 0.4);
		float n = heap(p);
		float edge = mix(0.80, 0.22, cloud);
		float veil = smoothstep(edge - 0.02, edge + 0.13, n) * smoothstep(0.02, 0.16, dir.y) * min(cloud * 4.0, 1.0);
		if (veil > 0.0) {
			// Le même amas un peu plus loin du soleil : le bord tourné vers lui est clair.
			float inner = heap(p + normalize(to_disc.xz + vec2(0.00001)) * 0.22);
			float dark = smoothstep(edge, edge + 0.22, inner) * 0.6
					+ smoothstep(edge + 0.08, edge + 0.32, n) * 0.4;
			vec3 tone = mix(cloud_color, cloud_shade, dark);
			tone = mix(tone, glow_color, clamp(glow * pow(facing, 5.0) * (1.0 - dark) * 0.6, 0.0, 1.0));
			// Vers l'horizon, les nuages se perdent dans la brume.
			// La lune perce les nuages de nuit.
			c = mix(c, mix(horizon, tone, smoothstep(0.02, 0.35, dir.y)),
					veil * (0.92 - 0.65 * moon * smoothstep(0.995, 0.9995, facing)));
		}
	}
	COLOR = c;
}
