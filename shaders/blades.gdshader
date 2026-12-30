shader_type spatial;
// Vrais brins fins, sans image découpée : la couleur du sol au pied, plus claire au bout,
// éclairés comme le sol. Le pré ondule d'un seul tenant sous le vent.
// Dessinés après les ombres des creux (blend_mix et ALPHA) : elles noirciraient des brins si fins.
render_mode blend_mix, depth_draw_always, cull_disabled, specular_disabled, diffuse_burley;
#include "res://shaders/meadow.gdshaderinc"
#include "res://shaders/scorched.gdshaderinc"
uniform float reach = 38.0;
uniform float lift = 0.0;          // éclairci la nuit, comme le sol
uniform float wind = 0.3;          // de 0 (calme) à 1 (grand vent)
uniform float wet = 0.0;           // assombri sous la pluie, comme le sol
uniform vec3 tip = vec3(1.34, 1.30, 1.18);
varying vec3 tone;
varying float high;
void vertex() {
	high = 1.0 - UV.y;
	vec3 root = (MODEL_MATRIX * vec4(VERTEX.x, 0.0, VERTEX.z, 1.0)).xyz;
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	// Hautes herbes par nappes, rien sur la terre nue, fondu au loin.
	float tall = mix(0.55, 1.65, smoothstep(0.35, 0.75, noise(root.xz * 0.16 + 40.0)));
	tall *= 1.0 - smoothstep(0.15, 0.7, bare_ground(root.xz));
	tall *= 1.0 - burnt(root.xz);
	float gone = smoothstep(reach * 0.45, reach, distance(eye, root) * (0.85 + 0.3 * hash(floor(root.xz * 9.0))));
	VERTEX.y = VERTEX.y * tall * (1.0 - gone);
	float gust = noise(root.xz * 0.13 - TIME * vec2(0.55, 0.35) * (0.6 + wind));
	float swing = (gust - 0.35) * mix(0.35, 1.2, wind) + 0.06 * sin(TIME * 2.6 + root.x * 1.9 + root.z * 1.3);
	vec3 push = (inverse(MODEL_MATRIX) * vec4(0.85, 0.0, 0.52, 0.0)).xyz;
	VERTEX += push * swing * VERTEX.y * high;
	NORMAL = normalize((inverse(MODEL_MATRIX) * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	tone = meadow(COLOR.rgb * (1.0 + lift), root.xz);
	tone *= mix(vec3(0.86), mix(tip, vec3(1.0), gone), high * high * 0.75 + high * 0.25);
	tone *= 0.90 + 0.20 * gust; // la rafale couche les brins et les éclaircit
}
void fragment() {
	vec3 c = clamp(tone, vec3(0.0), vec3(1.0)); // au bord d'un brin, la valeur interpolée peut déborder
	c *= mix(vec3(1.0), vec3(0.70, 0.73, 0.78), wet);
	ALBEDO = OUTPUT_IS_SRGB ? c : pow(c, vec3(2.2));
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	BACKLIGHT = vec3(0.08, 0.10, 0.04) * high;
	ALPHA = 1.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
