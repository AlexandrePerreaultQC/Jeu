shader_type spatial;
// Mur de brume : bancs violets qui roulent, denses au sol, fondus vers le haut.
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;

uniform vec3 low_color : source_color = vec3(0.38, 0.20, 0.58);
uniform vec3 high_color : source_color = vec3(0.80, 0.72, 0.92);
uniform float bottom = -20.0;
uniform float top = 180.0;
uniform float sea_level = 0.0;

varying vec3 world;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// La mer n'écrit pas la profondeur : le pied du mur, sous l'eau, se dessinait par-dessus elle et la cachait jusqu'à
	// 40 m du rivage. Le navire semblait alors flotter en l'air.
	bool drowned = world.y < sea_level && CAMERA_POSITION_WORLD.y > sea_level;
	// Longueur le long du mur, pour des motifs de taille constante quel que soit le rayon.
	float along = atan(world.z, world.x) * max(length(world.xz), 1.0);
	float n = noise(vec2(along / 38.0 + TIME * 0.12, world.y / 22.0 - TIME * 0.25));
	n += 0.5 * noise(vec2(along / 13.0 - TIME * 0.2, world.y / 9.0 - TIME * 0.35));
	n /= 1.5;
	// Traînées verticales : elles donnent au mur son relief, même à distance.
	float streak = smoothstep(0.55, 0.8, noise(vec2(along / 5.0 + TIME * 0.3, world.y / 60.0 - TIME * 0.15)));
	float h = clamp((world.y - bottom) / (top - bottom), 0.0, 1.0);
	// Trois paliers nets, dans l'esprit des facettes.
	float band = floor(n * 4.0) / 4.0;
	// Dense et soutenu en bas, où se lit la frontière ; léger vers le ciel.
	float low_part = 1.0 - smoothstep(0.2, 0.65, h);
	ALBEDO = mix(low_color, high_color, clamp(h * 1.2 + band * 0.35 + streak * 0.3, 0.0, 1.0));
	ALPHA = clamp((0.22 + band * 0.3 + low_part * 0.3 + streak * low_part * 0.25)
			* (1.0 - smoothstep(0.45 + band * 0.3, 1.0, h)), 0.0, 0.88);
	if (drowned) {
		discard;
	}
}
