shader_type canvas_item;
// Fond du menu : l'image couvre l'écran sans se déformer, respire lentement, et une brume
// basse dérive devant elle. Une seule image lue par point : léger sur tout ordinateur.

uniform float image_ratio = 1.7778;
uniform float screen_ratio = 1.7778;
uniform float zoom = 0.035;        // part de l'image gagnée ou perdue en respirant
uniform float breath = 0.045;      // radians par seconde
uniform vec2 anchor = vec2(0.72, 0.62); // point immobile (le château)
uniform vec4 mist_color : source_color = vec4(0.62, 0.80, 0.86, 1.0);
uniform float mist_strength = 0.42;
uniform float mist_from = 0.52;    // hauteur dans l'image où la brume commence (0 en haut)
uniform float mist_full = 0.78;
uniform float mist_speed = 0.012;
uniform float mist_grain = 3.2;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float cloud(vec2 p) {
	return noise(p) * 0.55 + noise(p * 2.1 + 7.3) * 0.3 + noise(p * 4.3 + 1.9) * 0.15;
}

void fragment() {
	vec2 share = vec2(min(screen_ratio / image_ratio, 1.0), min(image_ratio / screen_ratio, 1.0));
	vec2 at = anchor + (UV - anchor) * share;
	at = anchor + (at - anchor) * (1.0 - zoom * (0.5 - 0.5 * cos(TIME * breath)));
	vec3 view = texture(TEXTURE, at).rgb;
	vec2 p = vec2(at.x * image_ratio, at.y * 2.6) * mist_grain;
	float drift = TIME * mist_speed * mist_grain;
	float veil = cloud(p + vec2(drift, 0.0)) * 0.6 + cloud(p * 1.7 - vec2(drift * 0.6, 3.0)) * 0.4;
	float low = smoothstep(mist_from, mist_full, at.y + (veil - 0.5) * 0.12);
	COLOR = vec4(mix(view, mist_color.rgb, low * smoothstep(0.32, 0.72, veil) * mist_strength), 1.0);
}
