shader_type spatial;
// Les flammes des torches, des âtres et des braseros : des langues mêlées de bruit, sur un pan tourné vers la caméra, de la
// taille de sa place (haut d'un mètre pour une échelle de 1). Le même feu que celui des lieux (site_fire.gdshader), en nombre.
// INSTANCE_CUSTOM : allumage, extinction, phase.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;

uniform float hour = 12.0; // heure « du soir » (light_plan.gd)
uniform float fade = 0.25;

varying vec2 at;
varying flat float phase;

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
	vec4 c = INSTANCE_CUSTOM;
	float power = smoothstep(c.x, c.x + fade, hour) * (1.0 - smoothstep(c.y, c.y + fade, hour));
	float size = length(MODEL_MATRIX[1].xyz) * power;
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - foot;
	vec3 right = normalize(cross(vec3(0, 1, 0), vec3(to.x, 0.0001, to.z)));
	phase = c.z;
	at = vec2(UV.x * 2.0 - 1.0, (1.0 - UV.y) * 1.3);
	VERTEX = foot + (right * at.x * 0.55 + vec3(0, at.y, 0)) * size + normalize(vec3(to.x, 0.0001, to.z)) * 0.12 * size;
}

void fragment() {
	float y = at.y;
	float n = noise(vec2(at.x * 2.4 + phase, y * 2.1 - TIME * 2.4)) * 0.62 + noise(vec2(at.x * 5.6 - phase, y * 4.6 - TIME * 4.1)) * 0.38;
	float x = at.x + (n - 0.5) * 0.85 * y;
	float tongues = 0.72 + 0.28 * sin(at.x * 7.0 + phase * 3.0 + n * 3.0);
	float wide = 0.80 * pow(max(1.0 - y / (1.12 * tongues), 0.0), 0.62) * smoothstep(-0.12, 0.16, y);
	float heat = clamp((wide - abs(x)) / max(wide, 0.05) * 1.15 + (n - 0.55) * 0.7, 0.0, 1.0) * step(0.001, wide);
	vec3 c = mix(vec3(0.85, 0.16, 0.02), vec3(1.0, 0.46, 0.06), smoothstep(0.05, 0.42, heat));
	c = mix(c, vec3(1.0, 0.86, 0.42), smoothstep(0.42, 0.95, heat));
	ALBEDO = c * 1.5;
	ALPHA = smoothstep(0.02, 0.26, heat) * 0.94;
}
