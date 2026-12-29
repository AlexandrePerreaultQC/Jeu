shader_type spatial;
// Un arbre à l'horizon : sa silhouette peinte (alleger_nature.py, silhouette), tournée vers la caméra. INSTANCE_CUSTOM : sa teinte,
// et le numéro de sa silhouette, négatif (moins un) si elle se voit dans un miroir.
render_mode specular_disabled, diffuse_burley, world_vertex_coords;
#include "res://shaders/nature_common.gdshaderinc"

uniform sampler2DArray shapes : source_color, filter_linear_mipmap, repeat_disable;

void vertex() {
	vec3 at = MODEL_MATRIX[3].xyz;
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	float away = distance(eye, at);
	kept = vec2(1.0 - smoothstep(span.x, span.y, away), 2.0);
	hole = 1.0;
	dye = INSTANCE_CUSTOM.rgb;
	bool mirrored = INSTANCE_CUSTOM.a < 0.0;
	layer = mirrored ? int(0.5 - INSTANCE_CUSTOM.a) - 1 : int(INSTANCE_CUSTOM.a + 0.5);
	vec3 front = normalize(vec3(eye.x - at.x, 0.0, eye.z - at.z) + vec3(1e-5, 0.0, 0.0));
	vec3 right = vec3(front.z, 0.0, -front.x);
	float side = UV.x - 0.5;
	VERTEX = at;
	if (away > span.x) {
		VERTEX += (right * side + vec3(0.0, 1.0 - UV.y, 0.0)) * length(MODEL_MATRIX[1].xyz);
	}
	NORMAL = normalize(front * 0.6 + right * side * 1.7 + vec3(0.0, 0.55 + 0.6 * (0.5 - UV.y), 0.0)); // une masse ronde, éclairée d'en haut
	UV.x = mirrored ? 1.0 - UV.x : UV.x;
}

void fragment() {
	vec4 c = texture(shapes, vec3(UV, float(layer)));
	vec2 texel = max(abs(dFdx(UV)), abs(dFdy(UV))) * vec2(textureSize(shapes, 0).xy);
	if (gone(FRAGCOORD.xy) || c.a * (1.0 + 0.28 * max(0.0, log2(max(texel.x, texel.y)))) < 0.42) {
		discard;
	}
	vec3 color = c.rgb * dye;
	ALBEDO = mix(vec3(dot(color, vec3(0.3, 0.59, 0.11))), color, 0.80);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
