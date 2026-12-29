shader_type spatial;
// Feux d'un lieu : des langues mêlées de bruit et quelques étincelles, chacun sur un pan tourné vers la caméra.
// INSTANCE_CUSTOM : taille (1 : 2,4 m), graine (aucun ne bouge comme son voisin), 1 pour un feu bleu.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;
#include "res://shaders/site_wake.gdshaderinc"
varying flat float seed;
varying flat float cold;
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
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float size = INSTANCE_CUSTOM.x * clamp(woken(o), 0.0, 1.25); // il naît petit et meurt petit
	seed = INSTANCE_CUSTOM.y;
	cold = INSTANCE_CUSTOM.z;
	vec3 to = CAMERA_POSITION_WORLD - o;
	vec3 right = normalize(cross(vec3(0, 1, 0), vec3(to.x, 0, to.z)));
	at = vec2(UV.x * 2.0 - 1.0, (1.0 - UV.y) * 2.4);
	VERTEX = o + (right * at.x * 0.55 + vec3(0, at.y, 0)) * size + normalize(vec3(to.x, 0, to.z)) * 0.12 * size;
}
void fragment() {
	float y = at.y;
	float n = noise(vec2(at.x * 2.4 + seed, y * 2.1 - TIME * 2.4)) * 0.62 + noise(vec2(at.x * 5.6 - seed, y * 4.6 - TIME * 4.1)) * 0.38;
	float x = at.x + (n - 0.5) * 0.85 * y;
	float tongues = 0.72 + 0.28 * sin(at.x * 7.0 + seed * 3.0 + n * 3.0);
	float wide = 0.80 * pow(max(1.0 - y / (1.12 * tongues), 0.0), 0.62) * smoothstep(-0.12, 0.16, y);
	float heat = clamp((wide - abs(x)) / max(wide, 0.05) * 1.15 + (n - 0.55) * 0.7, 0.0, 1.0) * step(0.001, wide);
	vec3 c = mix(vec3(0.85, 0.16, 0.02), vec3(1.0, 0.46, 0.06), smoothstep(0.05, 0.42, heat));
	c = mix(c, vec3(1.0, 0.86, 0.42), smoothstep(0.42, 0.95, heat));
	c = mix(c, vec3(c.b * 0.9 + 0.05, c.g * 0.95 + 0.10, c.r), cold);
	float a = smoothstep(0.02, 0.26, heat);
	vec2 g = vec2(at.x * 7.0 + sin(y * 3.0 + seed) * 0.7, y * 6.0 - TIME * 1.6);
	vec2 cell = floor(g);
	vec2 dot_at = fract(g) - vec2(0.25 + 0.5 * hash(cell + 3.1), 0.25 + 0.5 * hash(cell + 7.7));
	float spark = step(0.86, hash(cell + seed)) * smoothstep(0.10, 0.02, length(dot_at)) * smoothstep(0.3, 0.8, y) * (1.0 - smoothstep(1.2, 2.3, y)) * (1.0 - smoothstep(0.5, 0.95, abs(at.x)));
	ALBEDO = mix(c * 1.5, mix(vec3(1.6, 0.85, 0.30), vec3(0.4, 1.1, 1.6), cold), step(a, spark));
	ALPHA = max(a * 0.94, spark);
}
