shader_type spatial;
// Fumée d'un foyer : un seul pan tourné vers la caméra, qui s'élargit, plie au vent et s'efface.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, world_vertex_coords;
uniform float base = 0.9;
uniform float high = 7.5;
uniform float seed = 0.0;
uniform float night = 0.0;
varying float lean;
varying vec2 at;
float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.1 + 3.7) * 0.28 + noise(p * 4.3 + 9.1) * 0.15 + noise(p * 8.7 + 1.3) * 0.07;
}
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - o;
	vec3 right = normalize(cross(vec3(0, 1, 0), vec3(to.x, 0, to.z)));
	at = vec2((UV.x - 0.5) * high * 1.3, (1.0 - UV.y) * high);
	VERTEX = o + right * at.x + vec3(0, 1, 0) * at.y;
	lean = dot(right, vec3(0.62, 0, -0.78));
}
void fragment() {
	float y = at.y;
	float h = y / high;
	float r = base * 0.42 + 0.15 * y;
	float x = at.x - lean * (0.10 * y + 0.036 * y * y) - sin(y * 0.8 + seed) * 0.05 * y;
	vec2 q = vec2(x, y * 0.72 - TIME * 0.7) / (0.30 + 0.085 * y) + seed * 7.3;
	float n = fbm(q + fbm(q * 0.6 + 4.0) * 1.4);
	float body = smoothstep(1.0, 0.05, abs(x) / r + (n - 0.42) * 1.9);
	vec3 day = mix(vec3(0.46, 0.51, 0.56), vec3(0.90, 0.92, 0.93), smoothstep(0.25, 0.72, n + 0.25 * x / r));
	vec3 dark = mix(vec3(0.07, 0.10, 0.16), vec3(0.16, 0.22, 0.31), n);
	dark += vec3(1.0, 0.45, 0.12) * exp(-y / (base * 1.7)) * 1.1;
	ALBEDO = mix(day, dark, night);
	ALPHA = clamp(body * pow(1.0 - h, 1.15) * smoothstep(0.0, 0.05, h + 0.02) * 0.82, 0.0, 1.0);
}
