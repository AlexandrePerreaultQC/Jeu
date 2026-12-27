shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Étincelles et braises des pouvoirs : un point vif et son halo.
#include "res://shaders/power_swarm.gdshaderinc"

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = max(1.0 - dot(p, p), 0.0);
	float cover = (d * d * 0.55 + smoothstep(0.72, 1.0, d) * 1.2) * shine;
	ALBEDO = heat(clamp(d * 0.80 - old * 0.50, 0.12, 1.0)) * cover;
	ALPHA = clamp(cover * 0.7, 0.0, 1.0);
}
