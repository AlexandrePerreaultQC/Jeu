shader_type spatial;
// Essai de style : les couleurs du jeu, avec un grain de planche, pierre, tuile ou enduit
// lu dans de petites images grises. Même code de matière que shaders/built.gdshader.
render_mode specular_disabled, diffuse_burley;
uniform sampler2D wood : filter_nearest_mipmap, repeat_enable;
uniform sampler2D stone : filter_nearest_mipmap, repeat_enable;
uniform sampler2D tiles : filter_nearest_mipmap, repeat_enable;
uniform sampler2D plaster : filter_nearest_mipmap, repeat_enable;
uniform sampler2D dirt : filter_nearest_mipmap, repeat_enable;
uniform vec3 mood = vec3(0.94, 0.88, 0.76);
varying vec3 world;
varying vec3 facing;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
void fragment() {
	vec3 color = COLOR.rgb;
	int kind = int(COLOR.a * 4.0 + 0.5);
	bool lying = abs(facing.y) > 0.92;
	vec2 along = lying ? vec2(1.0, 0.0) : normalize(vec2(-facing.z, facing.x));
	vec2 at = vec2(dot(world.xz, along), lying ? world.z : -world.y);
	float grain;
	if (kind == 3) {
		grain = texture(wood, at / 1.36).r;
	} else if (kind == 2) {
		grain = texture(stone, at / 4.2).r;
	} else if (kind == 1) {
		grain = texture(tiles, at * vec2(1.0, 1.35) / 3.2).r;
	} else if (kind == 0) {
		grain = texture(plaster, at / 2.6).r;
	} else {
		grain = texture(wood, at / 1.9).r * 0.7 + 0.16;
	}
	// Salissures : coulures et boue, qui cassent les grands aplats.
	float stain = texture(dirt, at / 7.0).r;
	color *= mood * (0.42 + 1.12 * grain) * mix(0.80, 1.14, stain);
	float grey = dot(color, vec3(0.3, 0.59, 0.11));
	color = mix(vec3(grey), color, 0.82);
	if (!OUTPUT_IS_SRGB) {
		color = pow(max(color, vec3(0.0)), vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
