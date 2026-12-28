shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
// L'emblème d'un pouvoir au-dessus de son autel (altar_view.gd) : la même forme que son icône,
// en relief (power_parts.gd, emblem()). COLOR.r : la teinte de la facette, COLOR.g : 1 sur la
// tranche ; UV : de -1 à 1 sur la face. Il se défait en brume plutôt que de disparaître.
#include "res://shaders/power_common.gdshaderinc"

uniform float formed = 1.0; // 0 : défait, 1 : entier

void fragment() {
	float grain = textureLod(noise_map, UV * 0.23 + 0.5, 1.0).r * 0.75 + UV.y * -0.10 + 0.12;
	float left = formed * 1.12 - grain;
	if (left < 0.0) {
		discard;
	}
	float tone = COLOR.r * 1.6;
	float rim = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	// Un reflet qui passe de temps en temps.
	float sheen = smoothstep(0.14, 0.0, abs(fract(clock * 0.22) * 6.0 - 2.0 - UV.x - UV.y * 0.5));
	float k = (tone - 0.60) * 0.55 + 0.22 + UV.y * 0.10 + sheen * 0.35 - COLOR.g * 0.22;
	k += smoothstep(0.10, 0.0, left) * step(formed, 0.999);
	ALBEDO = heat(clamp(k, 0.0, 1.0)) * mix(0.35, 1.0, step(0.05, tone));
}
