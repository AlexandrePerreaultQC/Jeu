shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Les ailes de lumière aux chevilles d'un sprinteur (bearer_view.gd). Maille :
// power_parts.gd, wing(). UV.x : du bord d'attaque (0) au bord de fuite (1) d'une plume ;
// UV.y : de la cheville (0) au bout (1) ; COLOR.r : la plume, de 0 à 1.
#include "res://shaders/power_common.gdshaderinc"

uniform float flap = 0.5; // amplitude du battement, en radians
uniform float beat = 17.0;
uniform float fold = 0.0;  // 0 : déployée, 1 : repliée

varying float feather;

void vertex() {
	feather = COLOR.r;
	float a = sin(clock * beat - UV.y * 1.1 - feather * 0.5) * flap * UV.y;
	float c = cos(a);
	float s = sin(a);
	// Elle bat autour de l'axe de la course (Z).
	VERTEX.xy = vec2(VERTEX.x * c - VERTEX.y * s, VERTEX.x * s + VERTEX.y * c);
	VERTEX *= mix(1.0, 0.15, fold);
}

void fragment() {
	float d = 1.0 - abs(UV.x * 2.0 - 1.0);
	float shape = smoothstep(0.0, 0.30, d - smoothstep(0.62, 1.0, UV.y) * 0.95);
	float quill = smoothstep(0.80, 1.0, d) * 0.22;
	float barbs = 0.90 + 0.10 * sin((UV.y * 34.0) + UV.x * 9.0);
	float cover = shape * mix(0.90, 0.45, UV.y) * barbs * power * (1.0 - fold);
	ALBEDO = heat(clamp(0.80 - UV.y * 0.42 + quill - feather * 0.12, 0.0, 1.0)) * cover;
	ALPHA = clamp(cover * 0.85, 0.0, 1.0);
}
