shader_type spatial;
render_mode unshaded, shadows_disabled;
// Flamme facettée des torches et des braseros : elle danse, et disparaît une fois éteinte.
// INSTANCE_CUSTOM : allumage, extinction, phase, (libre).

uniform float hour = 12.0;
uniform float fade = 0.25;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float power = smoothstep(c.x, c.x + fade, hour) * (1.0 - smoothstep(c.y, c.y + fade, hour));
	float wave = sin(TIME * 11.0 + c.z) * 0.6 + sin(TIME * 27.0 + c.z * 1.7) * 0.4;
	VERTEX.x += VERTEX.y * 0.18 * sin(TIME * 7.0 + c.z);
	VERTEX.y *= 1.0 + 0.22 * wave;
	VERTEX *= power;
}

void fragment() {
	ALBEDO = COLOR.rgb;
}
