shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_disabled, diffuse_burley, fog_disabled, shadows_disabled;
// Poussière et fumée des pouvoirs : des bouffées au bord rongé, éclairées comme le reste du
// monde (sombres la nuit). « tint » : la couleur en naissant, « deep » : à la fin.
#include "res://shaders/power_swarm.gdshaderinc"

uniform float glow = 0.0; // sa propre lueur : la brume d'un autel
uniform vec3 ember : source_color = vec3(0.0); // chaude en naissant : la fumée d'une explosion

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = max(1.0 - dot(p, p), 0.0);
	float cover = smoothstep(0.15, 0.75, d * 1.25 - (1.0 - cloud(UV * 0.22 + spot)) * 0.75) * shine;
	NORMAL = normalize(vec3(vec2(-upward.y, upward.x) * p.x - upward * p.y, 0.8));
	ALBEDO = mix(tint, deep, smoothstep(0.0, 0.6, old));
	EMISSION = tint * glow + ember * pow(1.0 - old, 5.0) * (0.35 + d);
	ALPHA = cover;
	ROUGHNESS = 1.0;
}
