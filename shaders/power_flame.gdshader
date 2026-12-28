shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, fog_disabled, shadows_disabled;
// Boule de feu (fire_view.gd) et foyer d'un autel (altar_view.gd) : des coques de flammes emboîtées, rondes devant,
// effilées derrière. Maille : power_parts.gd, comet(). COLOR.r : la coque, 0 dehors, 1 au
// cœur ; UV.x : le tour ; UV.y : de l'avant (0) au bout de la queue (1).
#include "res://shaders/power_common.gdshaderinc"

uniform float tail = 1.0;   // longueur de la queue, en part de celle de la maille
uniform float wild = 1.0;   // agitation des flammes
uniform float seed = 0.0;

varying float shell;
varying float far; // de loin, les flammes se fondent au lieu de grésiller

void vertex() {
	shell = COLOR.r;
	float back = UV.y;
	VERTEX.z *= VERTEX.z > 0.0 ? tail : 1.0;
	float lick = tongues(vec2(UV.x * 2.0 + seed, back * 0.7), vec2(clock * 0.21, -clock * 1.9), 2.0) - 0.45;
	VERTEX += NORMAL * lick * wild * mix(0.10, 0.34, back) * (1.0 - shell * 0.6);
	float sway = clock * 13.0 + back * 5.0 + seed * 9.0;
	VERTEX.xy += vec2(sin(sway), cos(sway * 0.83)) * 0.10 * wild * back * back;
	far = clamp(-(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z * 0.12, 0.0, 2.5);
}

void fragment() {
	float back = UV.y;
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float fire = tongues(vec2(UV.x * 2.0 + seed, back * 0.55), vec2(-clock * 0.12, -clock * 1.5), 1.5 + far);
	// Mangée par le bruit sur ses bords et de plus en plus vers la queue.
	float left = facing * 1.15 + shell * 0.35 - back * mix(1.05, 0.8, shell) - (1.0 - fire) * mix(0.55, 0.3, shell);
	float body = smoothstep(0.0, 0.34, left);
	float k = clamp(shell * 0.42 + facing * 0.30 + (fire - 0.5) * 0.55 + 0.12 - back * 0.55, 0.0, 1.0);
	float cover = body * power * mix(0.70, 1.0, shell);
	ALBEDO = heat(k) * cover;
	ALPHA = cover * 0.92;
}
