shader_type spatial;
render_mode cull_disabled, specular_disabled, depth_draw_never, shadows_disabled;

// Écume d'une pile de pont : un contour agité et deux traînes vers l'aval.
// UV : (travers, aval) en mètres depuis le milieu de la pile ; UV2 : sa demi-taille.
uniform vec3 foam_color : source_color = vec3(0.93, 0.97, 0.97);
uniform float foam_cell = 0.35;
uniform float flow_speed = 1.7;
uniform vec3 foam_night : source_color = vec3(0.72, 0.70, 0.64);
uniform float night = 0.0;
uniform float rim_width = 0.14;
uniform float rim_ragged = 0.26;
uniform float trail_length = 4.5;
uniform float trail_start = 0.1;
uniform float trail_spread = 0.24;
uniform float trail_width = 0.22;
uniform float churn_level = 0.62;
uniform float churn_fade = 0.12;
uniform float opacity = 0.85;
uniform float fade_start = 2.0;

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
	float foam = step(rim, rim_width + bits * rim_ragged);
	// Traînes : elles partent du bout aval, s'écartent et s'effacent.
	float behind = UV.y - UV2.y;
	if (behind > 0.0) {
		float spread = UV2.x + trail_start + behind * trail_spread;
		float trail = step(abs(abs(UV.x) - spread), trail_width) * step(behind / trail_length, bits * 1.1);
		float churn = step(abs(UV.x), spread * 0.7) * step(churn_level + behind * churn_fade, bits);
		foam = max(foam, max(trail, churn));
	}
	if (foam < 0.5) {
		discard;
	}
	ALBEDO = mix(foam_color, foam_night, night);
	ALPHA = opacity * (1.0 - smoothstep(fade_start, trail_length, behind));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
