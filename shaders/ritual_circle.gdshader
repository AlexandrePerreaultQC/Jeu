shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Le cercle au sol d'une résurrection (ritual_view.gd) : il se trace pendant le rituel, puis
// une onde en part. Le motif est à nous : des flammes d'âme autour d'une couronne de points.

uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float drawn = 1.0;  // part du tour déjà tracée
uniform float radius = 2.3; // mètres
uniform float half_size = 9.0;
uniform float wave = -1.0;  // mètres parcourus par l'onde ; négatif : aucune
uniform float reach = 8.0;  // où l'onde s'éteint
uniform float clock = 0.0;

float line(float d, float width) {
	return smoothstep(width, 0.0, abs(d));
}

void fragment() {
	vec2 at = (UV * 2.0 - 1.0) * half_size;
	float r = length(at);
	float turn = atan(at.y, at.x);
	float part = fract(turn / 6.2832 + 0.25);
	float traced = smoothstep(part - 0.02, part + 0.02, drawn * 1.04);
	float marks = line(r - radius, 0.07) + 0.7 * line(r - radius * 0.82, 0.035);
	// Douze flammes entre les deux cercles, qui tournent lentement.
	float cell = (fract((turn + clock * 0.12) / 6.2832 * 12.0) - 0.5) * 2.0;
	float tall = (r / radius - 0.84) / 0.13;
	float flame = 0.55 * sin(clamp(tall, 0.0, 1.0) * 3.1416) * (1.0 - 0.4 * tall);
	marks += smoothstep(0.12, 0.0, abs(cell) - flame) * step(0.0, tall) * step(tall, 1.0);
	// Au milieu, une étoile à six branches qui tourne dans l'autre sens.
	float star = radius * (0.42 + 0.2 * cos(6.0 * (turn - clock * 0.2)));
	marks += 0.8 * line(r - star, 0.05);
	float glow = 0.35 * exp(-r * r / (radius * radius) * 1.6);
	float ring = wave < 0.0 ? 0.0 : line(r - wave, 0.25 + wave * 0.12) * (1.0 - smoothstep(0.3, 1.0, wave / reach));
	ALBEDO = tint;
	ALPHA = clamp(power * (marks * traced + glow) + ring, 0.0, 1.0);
}
