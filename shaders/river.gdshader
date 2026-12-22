shader_type spatial;
render_mode cull_disabled;

// Rivière : opaque pour éviter les superpositions visibles dans les virages.
uniform vec3 water : source_color = vec3(0.16, 0.45, 0.60);

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float wave = sin(world.x * 0.45 + TIME * 1.6) * sin(world.z * 0.39 + TIME * 1.1);
	ALBEDO = water * (1.0 + 0.09 * wave);
	ROUGHNESS = 0.35;
	SPECULAR = 0.3;
}
