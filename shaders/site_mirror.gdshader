shader_type spatial;
// Reflet d'une lanterne dans l'eau, la nuit : une traînée de rides qui s'étire vers la caméra, là où un miroir la
// montrerait. Le nœud est à la place de la lanterne (site_view.gd).
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;
uniform vec3 tone : source_color;
uniform float force = 1.0;
varying vec2 at;
void vertex() {
	vec3 lamp = MODEL_MATRIX[3].xyz;
	vec2 way = CAMERA_POSITION_WORLD.xz - lamp.xz;
	float far = max(length(way), 0.1);
	way /= far;
	float eye = max(CAMERA_POSITION_WORLD.y, 0.3);
	float mid = far * lamp.y / (lamp.y + eye);
	float s = mix(mid * 0.45, mix(mid, far, 0.66), UV.y);
	float w = 0.20 + 0.021 * (far - s);
	vec2 p = lamp.xz + way * s + vec2(-way.y, way.x) * (UV.x * 2.0 - 1.0) * w;
	VERTEX = vec3(p.x, 0.05, p.y);
	at = vec2(UV.x * 2.0 - 1.0, s);
}
void fragment() {
	float y = at.y;
	float x = at.x + sin(y * 0.7 + TIME * 0.9) * 0.10 * (0.4 + UV.y);
	float bars = 0.5 + 0.5 * sin(y * 5.4 + sin(y * 0.9 + TIME * 0.6) * 1.6 + TIME * 1.8);
	float body = exp(-x * x * 20.0) * (0.34 + 0.40 * bars);
	float ripples = exp(-x * x * mix(26.0, 5.0, bars)) * smoothstep(0.25, 1.0, bars) * 0.85;
	float ends = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.38, 1.0, UV.y));
	ALBEDO = tone * vec3(1.25, 1.35, 1.2);
	ALPHA = clamp(max(body, ripples) * ends * force * 1.35, 0.0, 0.85);
}
