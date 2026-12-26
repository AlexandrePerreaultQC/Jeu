// Ce que la mer et les rivières partagent : hauteur du sol, vagues, écume, reflets, pluie.
// Réglages : src/view/water_settings.gd.

uniform sampler2D height_map : filter_nearest, repeat_disable;
// Bruit doux de 32 cases (assets/decor/bruit), comme pour le sol.
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform float half_size = 1024.0;
uniform float grid_cell = 4.0;
uniform bool detail = true;

uniform vec3 foam_color : source_color = vec3(0.93, 0.97, 0.97);
uniform float foam_cell = 0.85;
uniform vec3 foam_night : source_color = vec3(0.72, 0.70, 0.64);
uniform float rain_ripple = 0.55;
uniform float night = 0.0;
uniform float detail_near = 70.0;
uniform float detail_far = 420.0;
uniform float glint_sharp = 140.0;
uniform float glint_power = 1.3;
uniform float glint_path = 0.8;
uniform float reflect_min = 0.04;
uniform float reflect_max = 0.62;
uniform float ripple_cell = 1.1;
uniform float ripple_range = 45.0;

// Donnés à chaque changement de ciel (water_view.set_sky).
uniform vec3 sky_horizon : source_color = vec3(0.73, 0.85, 0.93);
uniform vec3 sky_top : source_color = vec3(0.22, 0.47, 0.84);
uniform vec3 glint_color : source_color = vec3(1.0, 0.93, 0.79);
uniform vec3 glint_dir = vec3(0.0, 1.0, 0.0);
uniform float glint = 1.0;
uniform float rain = 0.0;

varying vec3 world;

// Hauteur du sol : les mêmes triangles que le relief affiché (diagonale 10-01).
float ground_at(vec2 at) {
	vec2 f = (at + half_size) / grid_cell;
	float last = 2.0 * half_size / grid_cell;
	if (f.x < 0.0 || f.y < 0.0 || f.x >= last || f.y >= last) {
		return -16.0;
	}
	ivec2 i = ivec2(f);
	vec2 t = f - vec2(i);
	if (t.x + t.y <= 1.0) {
		float h = texelFetch(height_map, i, 0).r;
		return h + (texelFetch(height_map, i + ivec2(1, 0), 0).r - h) * t.x
				+ (texelFetch(height_map, i + ivec2(0, 1), 0).r - h) * t.y;
	}
	float h = texelFetch(height_map, i + ivec2(1, 1), 0).r;
	return h + (texelFetch(height_map, i + ivec2(0, 1), 0).r - h) * (1.0 - t.x)
			+ (texelFetch(height_map, i + ivec2(1, 0), 0).r - h) * (1.0 - t.y);
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	return texture(noise_map, p / 32.0).r;
}

// Deux trains de vagues qui se croisent, en cases de bruit : hauteur de 0 à 1.
float waves_height(vec2 p, float t) {
	return noise(p + vec2(0.31, 0.22) * t) * 0.6
			+ noise(vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 2.1 - vec2(0.42, -0.17) * t) * 0.4;
}

// Pente (xy) et hauteur (z) des vagues sous le point p.
vec3 waves(vec2 p, float t) {
	const float STEP = 0.22;
	float h = waves_height(p, t);
	return vec3(waves_height(p + vec2(STEP, 0.0), t) - h, waves_height(p + vec2(0.0, STEP), t) - h, h * STEP) / STEP;
}

// Dentelle d'écume, de 0 (eau) à 1 (blanc) : des veines qui se font et se défont.
float lace(vec2 q, float t) {
	vec2 p = q / foam_cell;
	float drift = noise(p * 0.6 + vec2(t * 0.11, -t * 0.07));
	float veins = 1.0 - abs(noise(p + drift * 2.2 + vec2(0.0, t * 0.09)) * 2.0 - 1.0);
	return clamp(veins * 0.65 + noise(p * 2.7 - t * 0.13) * 0.35, 0.0, 1.0);
}

// Cercle qui s'élargit dans une case : les rides d'une goutte.
float ripples(vec2 at, float t) {
	vec2 p = at / ripple_cell;
	vec2 cell = floor(p);
	float h = hash(cell);
	if (h > rain) {
		return 0.0;
	}
	float age = fract(t * 1.3 + h * 7.0);
	vec2 d = fract(p) - 0.5 - (vec2(hash(cell + 3.0), hash(cell + 9.0)) - 0.5) * 0.3;
	float r = length(d);
	return smoothstep(0.06, 0.02, abs(r - age * 0.34)) * (1.0 - age);
}

vec3 sky_colour(vec3 dir) {
	return mix(sky_horizon, sky_top, pow(clamp(dir.y, 0.0, 1.0), 0.52));
}

// Reflets : « seen » = vers l'œil, « n » = normale de la vague. Rend la part du ciel (w)
// et la lumière à ajouter (xyz), éclat de l'astre compris.
vec4 mirror(vec3 seen, vec3 n, float twinkle) {
	float grazing = pow(1.0 - clamp(dot(n, seen), 0.0, 1.0), 4.0);
	float share = mix(reflect_min, reflect_max, grazing);
	vec3 back = reflect(-seen, n);
	back.y = abs(back.y);
	float toward = max(dot(back, normalize(glint_dir)), 0.0);
	float star = pow(toward, glint_sharp) * glint_power + pow(toward, 18.0) * 0.05;
	if (!detail) {
		return vec4(sky_colour(back) * share + glint_color * star * glint, share);
	}
	// Vu de la rive, l'astre bas trace une colonne d'éclats jusqu'à l'horizon.
	vec2 heading = normalize(back.xz + vec2(0.00001));
	float aligned = max(dot(heading, normalize(glint_dir.xz + vec2(0.00001))), 0.0);
	float flat_view = 1.0 - clamp(seen.y * 2.5, 0.0, 1.0);
	float low = 1.0 - smoothstep(0.55, 0.95, normalize(glint_dir).y);
	star += pow(aligned, 90.0) * flat_view * low * glint_path * smoothstep(0.45, 0.7, twinkle) * 2.0;
	return vec4(sky_colour(back) * share + glint_color * star * glint, share);
}
