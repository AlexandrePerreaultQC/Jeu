shader_type spatial;
// Pièces pleines d'un lieu (bois, pierre, os, fer, verre) : vues d'un seul côté.
#include "res://shaders/site_common.gdshaderinc"

void vertex() {
	layer = layer_of(COLOR.a);
	COLOR.r = tone_at(COLOR.r, UV2.x, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec4 m = matter[layer];
	vec4 s = shine[layer];
	vec2 uv = UV * weave[layer].xy;
	vec3 color = texture(skins, vec3(uv, float(layer))).rgb * tint_of(COLOR.rgb);
	if (m.w > 0.0) {
		NORMAL = relief(normalize(NORMAL), VERTEX, uv, texture(reliefs, vec3(uv, float(layer))).xyz, m.w);
	}
	if (s.y > 0.0) {
		float light = dot(color, vec3(0.3, 0.6, 0.1));
		color = mix(color, vec3(0.42, 0.52, 0.58) * (0.35 + 0.75 * light), s.z * (1.0 - night));
		float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
		EMISSION = color * (mix(s.x, s.y, night) + s.w * edge);
		color *= 0.55;
	}
	ALBEDO = color;
	ROUGHNESS = m.x;
	METALLIC = m.y;
	SPECULAR = m.z;
}
