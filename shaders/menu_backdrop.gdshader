shader_type canvas_item;
// Fond du menu : l'image couvre l'écran sans se déformer et respire lentement ; une aurore
// ondule dans son ciel, une brume basse dérive devant elle. Léger sur tout ordinateur.

uniform sampler2D sky_mask : filter_linear; // blanc : le ciel
uniform mat3 eye;                  // la caméra qui a pris l'image (menu_backdrop.gd)
uniform float eye_slope = 0.4877;  // tangente du demi-angle de vue, en hauteur
uniform vec3 aurora_low = vec3(0.09, 0.62, 0.50);
uniform vec3 aurora_high = vec3(0.22, 0.20, 0.55);
uniform float aurora_height = 0.24;   // au-dessus de l'horizon
uniform float aurora_strength = 1.0;
uniform float aurora_sway = 0.12;     // radians par seconde : l'ondulation du voile
uniform float aurora_shimmer = 0.09;  // le glissement des rayons

uniform float image_ratio = 1.7778;
uniform float screen_ratio = 1.7778;
uniform float zoom = 0.035;        // part de l'image gagnée ou perdue en respirant
uniform float breath = 0.045;      // radians par seconde
uniform vec2 anchor = vec2(0.72, 0.62); // point immobile (le château)
uniform vec4 mist_color : source_color = vec4(0.62, 0.80, 0.86, 1.0);
uniform float mist_strength = 0.48;
uniform float mist_from = 0.52;    // hauteur dans l'image où la brume commence (0 en haut)
uniform float mist_full = 0.78;
uniform float mist_speed = 0.035;
uniform float land_lift = 0.78;     // moins de 1 : éclaircit les ombres du décor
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

// Le voile du ciel du jeu (sky.gdshader), en mouvement.
vec3 aurora(vec3 dir) {
	float x = atan(dir.x, dir.z);
	float sway = TIME * aurora_sway;
	float wave = aurora_height + 0.075 * sin(x * 4.0 + sway) + 0.04 * sin(x * 9.0 + 2.0 - sway * 1.6)
			+ 0.012 * sin(x * 21.0 + sway * 2.7);
	float h = dir.y - wave;
	float veil = smoothstep(-0.02, 0.018, h) * exp(-max(h, 0.0) * 6.0);
	float slide = TIME * aurora_shimmer;
	float rays = 0.3 + 0.7 * cloud(vec2(x * 22.0 + slide * 2.0, dir.y * 1.5 + slide));
	float swell = 0.8 + 0.2 * sin(x * 3.0 - sway * 1.3);
	return mix(aurora_low, aurora_high, smoothstep(0.02, 0.28, h)) * veil * rays * swell * aurora_strength;
}

void fragment() {
	vec2 share = vec2(min(screen_ratio / image_ratio, 1.0), min(image_ratio / screen_ratio, 1.0));
	vec2 at = anchor + (UV - anchor) * share;
	at = anchor + (at - anchor) * (1.0 - zoom * (0.5 - 0.5 * cos(TIME * breath)));
	vec3 view = texture(TEXTURE, at).rgb;
	float open = texture(sky_mask, at).r;
	view = mix(pow(view, vec3(land_lift)), view, open);
	if (open > 0.0) {
		vec2 off = vec2(at.x * 2.0 - 1.0, 1.0 - at.y * 2.0) * eye_slope;
		view += aurora(normalize(eye * vec3(off.x * image_ratio, off.y, -1.0))) * open;
	}
	vec2 p = vec2(at.x * image_ratio, at.y * 2.6) * mist_grain;
	float drift = TIME * mist_speed * mist_grain;
	float veil = cloud(p + vec2(drift, 0.0)) * 0.6 + cloud(p * 1.7 - vec2(drift * 0.6, 3.0)) * 0.4;
	float low = smoothstep(mist_from, mist_full, at.y + (veil - 0.5) * 0.12);
	COLOR = vec4(mix(view, mist_color.rgb, low * smoothstep(0.32, 0.72, veil) * mist_strength), 1.0);
}
