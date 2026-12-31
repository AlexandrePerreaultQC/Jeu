shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, specular_disabled;
// La terre brûlée sous le cratère (meteor_view.gd), posée à même le relief (ground_patch.gd) : une tache de suie, et des
// rayons de suie de longueurs inégales (assets/decor/images/meteorite_brulure.res). UV : les mètres autour du point d'impact.

#include "res://shaders/image_step.gdshaderinc"
uniform sampler2D rays : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
uniform float soot_radius = 12.0;   // m
uniform float rays_radius = 15.5;
uniform float around = 5.0;        // fois que l'image fait le tour
uniform vec3 soot : source_color = vec3(0.045, 0.038, 0.032);
uniform float strength = 0.9;

void fragment() {
	vec2 at = UV;
	float r = max(length(at), 0.05);
	float turn = atan(at.x, at.y);
	vec2 flat_ = vec2(at.y, -at.x) / (r * r); // comment l'angle change : pas de couture là où il saute
	vec2 dx = dFdx(at);
	vec2 dy = dFdy(at);
	float reach = rays_radius * (1.0 + 0.08 * sin(3.0 * turn + 1.0) + 0.06 * sin(5.0 * turn) + 0.03 * sin(11.0 * turn));
	vec2 spot = vec2(turn / TAU * around, 0.004 + 0.99 * r / reach);
	vec2 ux = vec2(dot(flat_, dx) / TAU * around, dot(at, dx) / (r * reach));
	vec2 uy = vec2(dot(flat_, dy) / TAU * around, dot(at, dy) / (r * reach));
	vec4 ray = texture(rays, spot);
	if (seam(spot, ux, uy)) {
		ray = textureLod(rays, spot, level_of(ux, uy, vec2(textureSize(rays, 0))));
	}
	ray.a *= step(spot.y, 0.99);
	float cloud = texture(noise_map, at * 0.06).r * 0.7 + texture(noise_map, at * 0.21).r * 0.3;
	float stain = 1.0 - smoothstep(0.55, 1.0, r / soot_radius + (cloud - 0.5) * 0.4);
	float kept = 1.0 - (1.0 - ray.a) * (1.0 - stain * 0.92);
	ALBEDO = mix(soot, ray.rgb, ray.a);
	ALPHA = kept * strength;
	ROUGHNESS = 1.0;
}
