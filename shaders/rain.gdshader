shader_type spatial;
// Pluie : des traits qui défilent dans une boîte centrée sur la caméra. VERTEX donne la
// place de chaque goutte dans la boîte (0 à 1), UV son coin, UV2.x son rang.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

const vec3 BOX = vec3(26.0, 16.0, 26.0);

uniform float strength = 0.0;
uniform vec3 tone : source_color = vec3(0.75, 0.82, 0.90);
uniform mat4 shelter[12]; // du monde vers une maison, à l'échelle : dedans = -1 à 1, y de 0 à 1

varying float fade;

void vertex() {
	vec3 fall = vec3(1.6, -17.0 - 3.0 * UV2.x, 0.8);
	vec3 p = fract(VERTEX + fall * TIME / BOX - CAMERA_POSITION_WORLD / BOX) - 0.5;
	fade = 1.0 - smoothstep(0.30, 0.5, max(abs(p.x), abs(p.z)));
	vec3 at = p * BOX + CAMERA_POSITION_WORLD;
	bool hidden = UV2.x > strength;
	for (int k = 0; k < 12; k++) {
		vec3 q = (shelter[k] * vec4(at, 1.0)).xyz;
		if (abs(q.x) < 1.0 && abs(q.z) < 1.0 && q.y > -1.0 && q.y < 1.0) {
			hidden = true;
		}
	}
	// Trop près de l'œil, un trait barrerait l'écran.
	fade *= smoothstep(1.2, 3.5, distance(at, CAMERA_POSITION_WORLD));
	vec3 along = normalize(fall);
	vec3 side = normalize(cross(along, at - CAMERA_POSITION_WORLD));
	at += along * UV.y * 0.55 + side * UV.x * 0.011;
	POSITION = hidden ? vec4(0.0, 0.0, 2.0, 1.0) : PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	ALBEDO = tone;
	ALPHA = 0.38 * fade;
}
