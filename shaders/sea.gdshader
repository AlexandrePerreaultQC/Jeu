shader_type spatial;
render_mode cull_back, specular_schlick_ggx;

// Mer : couleur et transparence selon la profondeur lue dans la carte des hauteurs.
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform float half_size = 1024.0;
uniform vec3 shallow : source_color = vec3(0.30, 0.74, 0.72);
uniform vec3 deep : source_color = vec3(0.07, 0.27, 0.45);

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = ((world.xz + vec2(half_size)) / (2.0 * half_size) * 512.0 + 0.5) / 513.0;
	float ground = -16.0;
	if (uv.x > 0.0 && uv.x < 1.0 && uv.y > 0.0 && uv.y < 1.0) {
		ground = texture(height_map, uv).r;
	}
	float depth = clamp(-ground / 10.0, 0.0, 1.0);
	float wave = sin(world.x * 0.11 + TIME * 0.9 + sin(world.z * 0.07)) * sin(world.z * 0.13 - TIME * 0.7);
	float foam = smoothstep(0.55, 0.05, -ground + 0.12 * sin(TIME * 1.3 + world.x * 0.2 + world.z * 0.17));
	ALBEDO = mix(mix(shallow, deep, depth) * (1.0 + 0.06 * wave), vec3(0.92, 0.95, 0.93), foam * 0.7);
	ALPHA = mix(0.55, 0.97, depth);
	ROUGHNESS = 0.45;
	SPECULAR = 0.25;
}
