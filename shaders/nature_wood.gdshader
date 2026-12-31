shader_type spatial;
// Le bois, la mousse et la pierre de près : chacun son image et son relief ; un rocher a la sienne propre, faite d'un seul tenant.
// Une bande de mousse a ses bords rongés dans son image.
#include "res://shaders/nature_common.gdshaderinc"
#include "res://shaders/nature_vertex.gdshaderinc"
#include "res://shaders/relief.gdshaderinc"

uniform sampler2DArray solids : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray reliefs : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 matter[24];              // rugosité, métal, reflet, relief
uniform vec4 shine[24];               // éclat de jour, éclat de nuit, froideur de jour, liseré
uniform int own[24];                  // la planche d'un rocher, sinon -1
uniform int fine = 0;                 // la matière dont un rocher prend le grain
uniform float fine_scale = 9.0;       // ce grain, tant de fois dans sa planche

void fragment() {
	bool lost = gone(FRAGCOORD.xy); // jeté seulement à la fin : voir nature_leaf.gdshader
	vec4 m = matter[layer];
	vec4 s = shine[layer];
	vec2 uv = UV;
	int skin = layer;
	vec3 color = dye;
	if (own[layer] >= 0) {
		uv *= fine_scale;
		skin = fine;
		color *= texture(leaves, vec3(UV, float(own[layer]))).rgb;
	} else {
		vec4 texel = texture(solids, vec3(uv, float(skin)));
		lost = lost || texel.a < 0.42;
		color *= texel.rgb;
	}
	if (m.w > 0.0) {
		NORMAL = relief(normalize(NORMAL), VERTEX, dFdx(uv), dFdy(uv), texture(reliefs, vec3(uv, float(skin))).xyz, m.w);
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
	if (lost) {
		discard;
	}
}
