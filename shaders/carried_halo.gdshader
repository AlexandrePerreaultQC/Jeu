shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Lueur autour d'une lumière portée par une bête (breed_looks.gd) : un disque face à la caméra, qui
// ajoute de la lumière. Il est au milieu de la source : le corps de la bête en cache le bas.

uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float fade = 32.0; // au-delà, il s'éteint, sur le quart de cette distance (m)

varying float seen;

void vertex() {
	vec3 centre = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	seen = power * (1.0 - smoothstep(fade, fade * 1.25, length(centre)));
	POSITION = PROJECTION_MATRIX * vec4(centre + vec3(VERTEX.xy * length(MODEL_MATRIX[0].xyz), 0.0), 1.0);
}

void fragment() {
	float d = max(1.0 - length(UV * 2.0 - 1.0), 0.0);
	ALBEDO = tint;
	ALPHA = seen * d * d;
}
