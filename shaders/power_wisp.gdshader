shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Les lueurs qui tournent autour de qui porte un pouvoir (bearer_view.gd) : un point vif et
// sa traîne, tracée là où il vient de passer. Maille : power_parts.gd, ribbons(). COLOR.r :
// le numéro de la lueur, de 0 à 1.
#include "res://shaders/power_common.gdshaderinc"

uniform float radius = 0.5;
uniform float height = 1.0;
uniform float pace = 3.0;       // radians par seconde
uniform float bob = 0.1;        // va-et-vient de haut en bas
uniform float tilt = 0.3;       // orbite penchée
uniform float hop = 0.0;        // hauteur des bonds, si elle saute au lieu de glisser
uniform float size = 0.03;
uniform float tail = 0.3;       // secondes que dure la traîne
uniform vec3 drift = vec3(0.0); // vitesse du porteur : la traîne reste derrière lui

varying float side;
varying float along;
varying float shine;

vec3 orbit(float t, float k) {
	float a = t * pace + k * 6.2832;
	float up = height + sin(a * 1.7 + k * 9.0) * bob + sin(a + k * 3.0) * tilt * radius;
	up += hop * (abs(sin(a * 1.5)) - 0.4);
	float r = radius * (1.0 + 0.13 * sin(a * 0.61 + k * 5.0));
	return vec3(cos(a) * r, up, sin(a) * r);
}

void vertex() {
	side = UV.x * 2.0 - 1.0;
	along = UV.y; // moins que 0 : le bout arrondi, devant
	float ago = max(along, 0.0) * tail;
	float k = COLOR.r;
	vec4 at = MODELVIEW_MATRIX * vec4(orbit(clock - ago, k) - drift * ago, 1.0);
	vec4 old = MODELVIEW_MATRIX * vec4(orbit(clock - ago - 0.02, k) - drift * (ago + 0.02), 1.0);
	vec2 run = at.xy - old.xy;
	vec2 dir = run / max(length(run), 0.0001);
	float wide = size * 3.2 * mix(1.0, 0.22, max(along, 0.0));
	at.xy += vec2(-dir.y, dir.x) * side * wide + dir * (along < 0.0 ? wide : 0.0);
	shine = mix(0.72, 1.0, fract(k * 7.3 + 0.2)) * clear_view(-at.z);
	POSITION = PROJECTION_MATRIX * at;
}

void fragment() {
	float s = max(along, 0.0);
	float r = along < 0.0 ? length(vec2(side, along / 0.12)) : abs(side);
	float d = max(1.0 - r, 0.0);
	float head = smoothstep(0.35, 0.0, s);
	float line = smoothstep(0.48, 0.80, d) * mix(0.75, 1.0, head);
	float glow = d * d * mix(0.42, 0.75, head);
	float left = pow(1.0 - s, 1.5);
	float cover = clamp(line + glow, 0.0, 1.0) * left * shine * power;
	ALBEDO = heat(clamp(line * mix(0.45, 0.80, head) + 0.30 - s * 0.25, 0.0, 1.0)) * cover;
	ALPHA = cover * 0.78;
}
