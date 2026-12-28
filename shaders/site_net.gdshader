shader_type spatial;
// Filets d'un lieu : on voit au travers.
render_mode cull_disabled, depth_draw_never, shadows_disabled;
#include "res://shaders/site_common.gdshaderinc"

void vertex() {
	layer = layer_of(COLOR.a);
}

void fragment() {
	vec4 m = matter[layer];
	vec4 skin = texture(skins, vec3(UV * weave[layer].xy, float(layer)));
	ALBEDO = skin.rgb * tint_of(COLOR.rgb);
	ALPHA = skin.a;
	ROUGHNESS = m.x;
	SPECULAR = m.z;
}
