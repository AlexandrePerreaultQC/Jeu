shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, fog_disabled, shadows_disabled;
// Colonne de lumière d'une résurrection (ritual_view.gd) : pleine au cœur, sans bord net.
// UV.y du cylindre : 0 en haut, 1 en bas.

uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float edge = 2.0;    // plus grand : cœur plus mince
uniform float streaks = 0.5; // part des filets qui montent
uniform float height = 160.0;
uniform float foot = 3.0;    // mètres : en bas, la colonne se fond pour laisser voir
uniform float clock = 0.0;

varying float up;

void vertex() {
	up = VERTEX.y + height * 0.5;
}

void fragment() {
	float core = pow(clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), edge);
	float turn = UV.x * 6.2832;
	float lines = 0.5 + 0.5 * sin(turn * 7.0 + 1.7 * sin(up * 0.35 - clock * 2.6));
	lines *= 0.5 + 0.5 * sin(turn * 3.0 - up * 0.9 + clock * 5.0);
	ALBEDO = tint;
	ALPHA = power * core * mix(1.0, 0.45 + 1.1 * lines, streaks)
			* mix(0.22, 1.0, smoothstep(0.0, foot, up)) * smoothstep(0.0, 0.3, up)
			* (1.0 - smoothstep(0.55, 1.0, up / height));
}
