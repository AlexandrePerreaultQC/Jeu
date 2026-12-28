shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Ce qu'un pouvoir laisse au sol : l'onde qui s'éloigne, et la brûlure qui refroidit. UV va
// de 0 à 1 sur un carré de côté 2 × half_size (power_parts.gd, carpet()).
#include "res://shaders/power_common.gdshaderinc"

uniform float half_size = 4.0;
uniform float age = 0.0;
uniform float wave_span = 0.45;   // secondes que met l'onde à s'éteindre
uniform float wave_width = 0.5;
uniform float dust = 0.0;         // 0 : onde de lumière, 1 : onde de poussière
uniform vec3 dust_color : source_color = vec3(0.62, 0.58, 0.48);
uniform float scorch = 0.0;       // rayon de la brûlure ; 0 : aucune
uniform float scorch_span = 6.0;
uniform float seed = 0.0;

void fragment() {
	vec2 at = (UV * 2.0 - 1.0) * half_size;
	float r = length(at);
	// Presque un cercle : plus bosselée, l'onde aurait l'air d'une flaque.
	float ragged = lump(at * 0.09 + seed) - 0.45;
	float k = clamp(age / wave_span, 0.0, 1.0);
	float out_k = 1.0 - (1.0 - k) * (1.0 - k);
	float front = half_size * (0.92 + ragged * 0.05) * out_k;
	float wide = wave_width * (0.35 + out_k);
	// Un bord net devant, une traîne de brume derrière. En s'éloignant, le bord se défait en mèches.
	float behind = max(front - r, 0.0) / wide;
	float strands = smoothstep(0.34, 0.62, cloud(at * 0.13 + seed * 2.0) * 0.7 + lump(at * 0.30 - seed) * 0.3);
	float crest = 0.75 * mix(1.0, strands, smoothstep(0.10, 0.70, k));
	float mist = 0.45 * smoothstep(0.25, 0.75, lump(at * 0.11 - seed) + cloud(at * 0.07 + age * 0.2) * 0.4);
	float ring = smoothstep(wide * 0.18, 0.0, r - front) * (exp(-behind * 9.0) * crest + exp(-behind * 1.9) * mist);
	ring *= (1.0 - k) * (1.0 - k * k) * smoothstep(0.0, 0.25, r) * mix(0.35, 1.0, smoothstep(0.0, 0.18, k));
	ring *= mix(1.0, 0.35 + 1.1 * cloud(at * 0.11 + seed), dust);
	vec3 color = mix(heat(0.55 + 0.4 * (1.0 - k)), dust_color, dust) * ring;
	float cover = ring * mix(0.25, 0.85, dust);
	if (scorch > 0.0) {
		float crust = lump(at * 0.12 + seed) * 0.75 + textureLod(noise_map, at * 0.16 + seed, 1.5).r * 0.25;
		float edge = scorch * (0.85 + (crust - 0.45) * 1.5);
		float burnt = smoothstep(edge, edge * 0.35, r) * (1.0 - smoothstep(0.55, 1.0, age / scorch_span)) * smoothstep(0.02, 0.10, age);
		float hot = clamp(1.0 - age / (scorch_span * 0.42), 0.0, 1.0);
		float veins = smoothstep(0.09, 0.0, abs(textureLod(noise_map, at * 0.15 - seed, 1.5).r - 0.45)) * burnt * hot * smoothstep(edge, 0.0, r);
		color = color * (1.0 - burnt * 0.72) + vec3(0.018, 0.014, 0.012) * burnt * 0.72 + heat(0.30 + 0.45 * hot) * veins * hot;
		cover = max(cover, burnt * 0.72);
	}
	ALBEDO = color * power;
	ALPHA = cover * power;
}
