shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Le voile d'aurore au-dessus d'un autel éveillé (altar_view.gd) : on le voit de loin, il
// s'ouvre quand on approche. Maille : power_parts.gd, curtains(). COLOR.r : le numéro du
// rideau ; UV : le long, puis de bas (0) en haut (1).
#include "res://shaders/power_common.gdshaderinc"

uniform vec3 high : source_color = vec3(0.45, 0.30, 0.85); // sa couleur tout en haut
uniform vec2 open_near = vec2(3.0, 9.0);  // invisible en deçà (m)
uniform vec2 full_far = vec2(12.0, 70.0); // léger au pied de l'autel, plein au-delà (m)
uniform float light_near = 0.30;          // ce qu'il en reste de près
uniform vec2 fade_far = vec2(320.0, 900.0);
uniform float sway = 1.0;

varying float seen;
varying float curtain;
varying float blur;

void vertex() {
	curtain = COLOR.r;
	float up = UV.y;
	vec2 drift = vec2(lump(vec2(UV.x * 0.35 + curtain * 0.7, clock * 0.017 + up * 0.10)),
			lump(vec2(UV.x * 0.35 + curtain * 0.7 + 0.5, clock * 0.021 + up * 0.10))) - 0.45;
	VERTEX.xz += drift * sway * mix(0.5, 9.0, up);
	float depth = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
	seen = smoothstep(open_near.x, open_near.y, depth) * mix(light_near, 1.0, smoothstep(full_far.x, full_far.y, depth)) * mix(1.0, 0.25, smoothstep(fade_far.x, fade_far.y, depth));
	blur = clamp(log2(max(depth, 1.0) / 30.0), 0.0, 5.0);
}

void fragment() {
	float up = UV.y;
	float fold = textureLod(noise_map, vec2(UV.x * 0.42 + up * 0.05 + curtain * 0.37 + clock * 0.012, curtain * 0.61 + clock * 0.009), blur + 2.2).r;
	float thread = textureLod(noise_map, vec2(UV.x * 1.7 - clock * 0.02, up * 0.12 + curtain + clock * 0.03), blur + 1.8).r;
	float veil = smoothstep(0.28, 0.90, fold * 0.72 + thread * 0.38);
	float tall = smoothstep(0.0, 0.11, up) * pow(1.0 - up, 1.7) * (0.45 + 1.1 * exp(-up * 5.0));
	float side = smoothstep(0.0, 0.22, UV.x) * smoothstep(1.0, 0.78, UV.x);
	float cover = veil * tall * side * seen * power;
	vec3 color = mix(mix(core, tint, smoothstep(0.0, 0.06, up)), high, smoothstep(0.10, 0.70, up));
	ALBEDO = color * cover * 1.15;
	ALPHA = clamp(cover * 0.72, 0.0, 1.0);
}
