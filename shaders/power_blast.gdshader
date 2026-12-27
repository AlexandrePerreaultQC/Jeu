shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, fog_disabled, shadows_disabled;
// L'explosion d'une boule de feu (burst_view.gd) : une grappe de bulles qui gonflent d'un coup,
// passent du blanc au rouge puis à la suie, et s'effilochent. INSTANCE_CUSTOM : direction,
// hauteur, retard et taille, de 0 à 1.
#include "res://shaders/power_common.gdshaderinc"

uniform float age = 0.0;
uniform float span = 0.7;
uniform float reach = 3.0;
uniform float rise = 1.2;
uniform vec3 soot : source_color = vec3(0.09, 0.075, 0.07);

varying float old;
varying vec3 dir;
varying float mine;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	old = clamp((age - c.z * 0.10) / span, 0.0, 1.0);
	float grown = 1.0 - pow(1.0 - old, 5.0);
	float a = c.x * 6.2832;
	vec3 way = normalize(vec3(cos(a), mix(0.0, 1.3, c.y), sin(a)));
	dir = VERTEX;
	mine = c.w * 3.7 + c.x;
	float bump = lump(VERTEX.xy * 0.19 + mine) + lump(VERTEX.zy * 0.23 - mine) - 0.9;
	bump += (textureLod(noise_map, VERTEX.xz * 0.24 + VERTEX.y * 0.21 + mine, 3.0).r - 0.5) * 0.65 * (1.0 - old);
	float radius = reach * mix(0.34, 0.60, c.w) * grown;
	vec3 at = way * reach * mix(0.25, 0.62, fract(c.w * 5.1)) * grown + vec3(0.0, rise * old * old, 0.0);
	VERTEX = at + VERTEX * radius * (1.0 + bump * 0.8);
}

void fragment() {
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 d = normalize(dir);
	float fire = tongues(d.xy * 0.17 + mine, vec2(0.0, -age * 0.30), 2.2) * 0.5 + tongues(d.zy * 0.19 - mine, vec2(age * 0.12, -age * 0.26), 2.2) * 0.5;
	float burnt = old * 1.30 + (0.5 - fire) * 1.25 + (1.0 - facing) * 0.30;
	vec3 color = heat(clamp(0.98 - burnt * 0.85, 0.0, 1.0));
	color = mix(color, soot, smoothstep(0.62, 1.10, burnt) * 0.9);
	// Le bord s'effiloche dès le début, tout le reste à la fin, de plus en plus flou.
	float rim = 1.0 - facing;
	float left = 1.28 - old * 1.25 - (1.0 - fire) * mix(0.35, 0.70, old) - mix(rim * rim * 1.25, rim * 1.05, smoothstep(0.1, 0.5, old));
	float cover = smoothstep(0.0, mix(0.22, 0.60, old), left) * (1.0 - smoothstep(0.55, 1.0, old)) * power;
	ALBEDO = color * cover;
	ALPHA = cover * mix(0.85, 1.0, smoothstep(0.4, 0.9, burnt));
}
