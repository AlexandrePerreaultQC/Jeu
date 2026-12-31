shader_type spatial;
// Ombre douce dans les creux et au pied des objets, d'après la profondeur de l'image.
render_mode unshaded, blend_mul, depth_draw_never, depth_test_disabled, fog_disabled, cull_disabled, shadows_disabled;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform float radius = 0.9;    // mètres
uniform float strength = 0.95;
uniform float far = 70.0;
uniform float threshold = 0.24;      // en dessous, la surface n'est pas un creux
uniform float grain_kept = 3.0;      // relief plus petit que tant de points de l'image : ignoré
uniform float threshold_far = 0.004; // de plus par mètre
uniform vec3 close = vec3(2.0, 8.0, 0.35); // de près (m), elle s'efface jusqu'à cette part : son grain, collé à l'image, glisserait sur les murs
const int TAPS = 16;
const float SPIN = 0.6;              // chaque point tourne ses essais d'au plus autant : plus fait du grain, zéro des bandes
void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
}
vec3 place(vec2 uv, mat4 back) {
	vec4 p = back * vec4(uv * 2.0 - 1.0, texture(depth_map, uv).r * 2.0 - 1.0, 1.0);
	return p.xyz / p.w;
}
void fragment() {
	float shade = 0.0;
	vec3 here = place(SCREEN_UV, INV_PROJECTION_MATRIX);
	float away = -here.z;
	if (away < far) {
		float zoom = abs(PROJECTION_MATRIX[1][1]); // négatif selon le sens de l'image
		vec2 px = 1.0 / VIEWPORT_SIZE;
		vec3 r = place(SCREEN_UV + vec2(px.x, 0.0), INV_PROJECTION_MATRIX) - here;
		vec3 l = here - place(SCREEN_UV - vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
		vec3 u = place(SCREEN_UV + vec2(0.0, px.y), INV_PROJECTION_MATRIX) - here;
		vec3 d = here - place(SCREEN_UV - vec2(0.0, px.y), INV_PROJECTION_MATRIX);
		// Sur l'arête de deux pentes, un seul côté suit une vraie face : on garde le plus clair,
		// sinon l'arête se noircit d'un trait.
		vec3 h = abs(r.z) < abs(l.z) ? r : l;
		vec3 w = abs(u.z) < abs(d.z) ? u : d;
		vec3 n = normalize(cross(h, w));
		vec3 m = normalize(cross(h == r ? l : r, w));
		vec3 o = normalize(cross(h, w == u ? d : u));
		float slack = threshold + away * threshold_far; // au loin, la profondeur est moins fine
		vec3 each = vec3(0.0);
		float grain = away * px.y * 2.0 / zoom * grain_kept; // taille d'un point, en mètres
		float wide = clamp(radius * zoom * 0.5 / away, 0.004, 0.16);
		float spin = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) * SPIN;
		for (int k = 0; k < TAPS; k++) {
			float q = (float(k) + 0.5) / float(TAPS);
			vec2 off = vec2(cos(spin + float(k) * 2.4), sin(spin + float(k) * 2.4)) * sqrt(q) * wide;
			off.x *= VIEWPORT_SIZE.y / VIEWPORT_SIZE.x;
			// Au centre d'un point de l'image : la profondeur n'est connue que là.
			vec2 spot = (floor(clamp(SCREEN_UV + off, vec2(0.001), vec2(0.999)) * VIEWPORT_SIZE) + 0.5) * px;
			vec3 v = place(spot, INV_PROJECTION_MATRIX) - here;
			float len = length(v);
			each += max((vec3(dot(v, n), dot(v, m), dot(v, o)) - grain) / max(len, 0.001) - slack, vec3(0.0)) * smoothstep(radius * 1.8, radius * 0.5, len);
		}
		shade = min(each.x, min(each.y, each.z)) * strength * 2.0 / float(TAPS) * (1.0 - smoothstep(far * 0.5, far, away))
				* mix(close.z, 1.0, smoothstep(close.x, close.y, away));
	}
	// Chaque point de l'image a tiré ses essais au hasard : la moyenne des quatre que la carte calcule ensemble efface la trame.
	vec2 side = mod(floor(FRAGCOORD.xy), 2.0) - 0.5;
	shade -= dFdx(shade) * side.x;
	shade -= dFdy(shade) * side.y;
	ALBEDO = mix(vec3(1.0), vec3(0.20, 0.20, 0.30), clamp(shade, 0.0, 0.85));
}
