shader_type spatial;
render_mode cull_disabled, specular_disabled, depth_draw_never, shadows_disabled;

// Écume d'une pile de pont : un contour agité et deux traînes vers l'aval.
// UV : (travers, aval) en mètres depuis le milieu de la pile ; UV2 : sa demi-taille.
uniform vec3 foam_color : source_color = vec3(0.93, 0.97, 0.97);
uniform float foam_cell = 0.55;
uniform float flow_speed = 1.7;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec2 q = vec2(UV.x, UV.y - TIME * flow_speed) / foam_cell;
	vec2 s = vec2(q.x - q.y * 0.57735, q.y * 1.1547);
	float upper = step(1.0, fract(s.x) + fract(s.y));
	float bits = hash(floor(s) * 2.0 + vec2(upper, upper * 3.0));
	vec2 off = abs(UV) - UV2;
	float rim = length(max(off, 0.0));
	float foam = step(rim, 0.14 + bits * 0.26);
	// Traînes : elles partent du bout aval, s'écartent et s'effacent.
	float behind = UV.y - UV2.y;
	if (behind > 0.0) {
		float spread = UV2.x + 0.1 + behind * 0.24;
		float trail = step(abs(abs(UV.x) - spread), 0.22) * step(behind / 4.5, bits * 1.1);
		float churn = step(abs(UV.x), spread * 0.7) * step(0.62 + behind * 0.12, bits);
		foam = max(foam, max(trail, churn));
	}
	if (foam < 0.5) {
		discard;
	}
	ALBEDO = foam_color;
	ALPHA = 0.85 * (1.0 - smoothstep(2.0, 4.5, behind));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
