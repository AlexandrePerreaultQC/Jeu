shader_type spatial;
// Pièces minces d'un lieu (toiles, cuirs, poissons, herbes) : vues des deux côtés, bords découpés.
render_mode cull_disabled;
#include "res://shaders/site_common.gdshaderinc"

void vertex() {
	layer = layer_of(COLOR.a);
	COLOR.r = tone_at(COLOR.r, UV2.x, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec4 m = matter[layer];
	vec4 w = weave[layer];
	vec2 uv = UV * w.xy;
	vec4 skin = texture(skins, vec3(uv, float(layer)));
	vec3 color = skin.rgb * tint_of(COLOR.rgb);
	if (m.w > 0.0) {
		NORMAL = relief(normalize(NORMAL), VERTEX, dFdx(uv), dFdy(uv), texture(reliefs, vec3(uv, float(layer))).xyz, m.w);
	}
	ALBEDO = color;
	BACKLIGHT = color * w.w;
	ROUGHNESS = m.x;
	METALLIC = m.y;
	SPECULAR = m.z;
	ALPHA = w.z > 0.0 ? skin.a : 1.0;
	ALPHA_SCISSOR_THRESHOLD = max(w.z, 0.01);
}
