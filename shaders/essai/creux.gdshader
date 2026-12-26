shader_type spatial;
// Ombre douce dans les creux et au pied des objets, d'après la profondeur de l'image.
render_mode unshaded, blend_mul, depth_draw_never, depth_test_disabled, fog_disabled, cull_disabled, shadows_disabled;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform float radius = 0.9;    // mètres
uniform float strength = 0.95;
uniform float far = 70.0;
const int TAPS = 14;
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
		vec2 px = 1.0 / VIEWPORT_SIZE;
		vec3 r = place(SCREEN_UV + vec2(px.x, 0.0), INV_PROJECTION_MATRIX) - here;
		vec3 l = here - place(SCREEN_UV - vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
		vec3 u = place(SCREEN_UV + vec2(0.0, px.y), INV_PROJECTION_MATRIX) - here;
		vec3 d = here - place(SCREEN_UV - vec2(0.0, px.y), INV_PROJECTION_MATRIX);
		vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
		float wide = clamp(radius * PROJECTION_MATRIX[1][1] * 0.5 / away, 0.004, 0.16);
		float spin = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) * 6.28318;
		for (int k = 0; k < TAPS; k++) {
			float q = (float(k) + 0.5) / float(TAPS);
			vec2 off = vec2(cos(spin + float(k) * 2.4), sin(spin + float(k) * 2.4)) * sqrt(q) * wide;
			off.x *= VIEWPORT_SIZE.y / VIEWPORT_SIZE.x;
			vec3 v = place(clamp(SCREEN_UV + off, vec2(0.001), vec2(0.999)), INV_PROJECTION_MATRIX) - here;
			float len = length(v);
			shade += max(dot(v, n) / max(len, 0.001) - 0.24, 0.0) * smoothstep(radius * 1.8, radius * 0.5, len);
		}
		shade *= strength * 2.0 / float(TAPS) * (1.0 - smoothstep(far * 0.5, far, away));
	}
	ALBEDO = mix(vec3(1.0), vec3(0.20, 0.20, 0.30), clamp(shade, 0.0, 0.85));
}
