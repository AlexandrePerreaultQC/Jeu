// Ce que la mer et les rivières partagent : hauteur du sol, facettes, écume, reflets, pluie.
// Réglages : src/view/water_settings.gd.

uniform sampler2D height_map : filter_nearest, repeat_disable;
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

// Trois houles croisées, en unités de « wave_height ».
float swell(vec2 p, float t) {
	return sin(dot(p, vec2(0.52, 0.31)) + t * 1.25) * 0.5
			+ sin(dot(p, vec2(-0.27, 0.71)) + t * 1.7) * 0.32
			+ sin(dot(p, vec2(0.93, -0.88)) + t * 2.3) * 0.18;
}

// La facette triangulaire sous le point q : pente de la houle (xy), hauteur moyenne (z),
// hasard (w) ; « centre » reçoit son milieu.
vec4 facet(vec2 q, float size, float t, out vec2 centre) {
	vec2 p = q / size;
	vec2 s = vec2(p.x - p.y * 0.57735, p.y * 1.1547);
	vec2 i = floor(s);
	vec2 f = s - i;
	float upper = step(1.0, f.x + f.y);
	vec2 a = i + vec2(upper);
	vec2 b = i + vec2(1.0 - upper, upper);
	vec2 c = i + vec2(upper, 1.0 - upper);
	a = vec2(a.x + a.y * 0.5, a.y * 0.866025) * size;
	b = vec2(b.x + b.y * 0.5, b.y * 0.866025) * size;
	c = vec2(c.x + c.y * 0.5, c.y * 0.866025) * size;
	float ha = swell(a, t);
	float hb = swell(b, t);
	float hc = swell(c, t);
	vec2 e1 = b - a;
	vec2 e2 = c - a;
	float area = e1.x * e2.y - e1.y * e2.x;
	vec2 slope = vec2((hb - ha) * e2.y - (hc - ha) * e1.y, (hc - ha) * e1.x - (hb - ha) * e2.x) / area;
	centre = (a + b + c) / 3.0;
	return vec4(slope, (ha + hb + hc) / 3.0, hash(i * 2.0 + vec2(upper, upper * 7.0)));
}

// Éclat d'écume : un hasard par petit triangle, qui change par moments.
float shard(vec2 q, float t) {
	vec2 p = q / foam_cell;
	vec2 s = vec2(p.x - p.y * 0.57735, p.y * 1.1547);
	vec2 i = floor(s);
	float upper = step(1.0, fract(s.x) + fract(s.y));
	float h = hash(i * 2.0 + vec2(upper, upper * 3.0));
	return abs(fract(h + t * 0.13) * 2.0 - 1.0);
}

// Cercle à six pans qui s'élargit dans une case : les rides d'une goutte.
float ripples(vec2 at, float t) {
	vec2 p = at / ripple_cell;
	vec2 cell = floor(p);
	float h = hash(cell);
	if (h > rain) {
		return 0.0;
	}
	float age = fract(t * 1.3 + h * 7.0);
	vec2 d = fract(p) - 0.5 - (vec2(hash(cell + 3.0), hash(cell + 9.0)) - 0.5) * 0.3;
	float r = max(abs(d.x) * 0.866 + abs(d.y) * 0.5, abs(d.y));
	return smoothstep(0.06, 0.02, abs(r - age * 0.34)) * (1.0 - age);
}

vec3 sky_colour(vec3 dir) {
	return mix(sky_horizon, sky_top, pow(clamp(dir.y, 0.0, 1.0), 0.52));
}

// Reflets : « seen » = vers l'œil, « n » = normale de la facette. Rend la part du ciel (w)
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
	star += pow(aligned, 90.0) * flat_view * low * glint_path * step(0.5, twinkle) * 2.0;
	return vec4(sky_colour(back) * share + glint_color * star * glint, share);
}
