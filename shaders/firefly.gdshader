shader_type spatial;
// Lucioles du marais : de petits points clairs qui errent et clignotent. Affichage seul.
render_mode unshaded, shadows_disabled;

uniform vec3 glow : source_color = vec3(0.75, 1.0, 0.55);

varying float lit;

void vertex() {
	float phase = INSTANCE_CUSTOM.x * 6.2831;
	float speed = 0.25 + INSTANCE_CUSTOM.y * 0.35;
	VERTEX += vec3(sin(TIME * speed + phase), 0.5 * sin(TIME * speed * 1.7 + phase * 2.0),
			cos(TIME * speed * 0.8 + phase)) * 0.9;
	lit = 0.55 + 0.45 * sin(TIME * (1.3 + INSTANCE_CUSTOM.y) + phase * 3.0);
}

void fragment() {
	ALBEDO = glow * (0.45 + 0.75 * lit);
}
