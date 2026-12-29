shader_type spatial;
// Ce que le vent de la montée emporte : des traits qui filent, des flocons, et la nuée qui roule en tête de
// chaque rafale. Tout est placé ici ; VERTEX ne porte que des hasards (de 0 à 1) : où il part, son écart, sa
// hauteur ; CUSTOM0 : sa vitesse, sa phase, sa taille ; UV : le coin (le long, de côté) ; UV2.x : la sorte.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

#include "res://shaders/dragon_wind.gdshaderinc"

const float STREAK = 0.0; // trait
const float FLAKE = 1.0;  // flocon qu'une rafale emporte
const float IDLE = 2.0;   // flocon qui flâne entre deux rafales
const float CLOUD = 3.0;  // la nuée de tête

uniform vec4 tone_a : source_color = vec4(0.9, 0.95, 1.0, 1.0);
uniform vec4 tone_b : source_color = vec4(0.7, 0.8, 0.95, 1.0);
uniform vec4 flake_a : source_color = vec4(1.0);
uniform vec4 flake_b : source_color = vec4(1.0);
uniform vec4 cloud_tone : source_color = vec4(0.85, 0.9, 1.0, 0.5);
uniform float light = 1.0;       // clarté du moment : 1 de jour
uniform float glow = 0.0;        // part de sa couleur qu'il garde dans le noir
uniform float ribbons = 0.0;     // 1 : chaque trait passe d'une couleur à l'autre en filant (aurore)
uniform vec4 streak = vec4(26.0, 38.0, 5.0, 9.0);  // vitesse (m/s) et longueur (m), au moins et au plus
uniform vec2 streak_wide = vec2(0.03, 0.075);
uniform vec4 flake = vec4(18.0, 30.0, 0.03, 0.07); // vitesse et taille
uniform vec4 idle = vec4(1.2, 3.0, 0.025, 0.05);
uniform vec4 cloud = vec4(1.3, 3.0, 16.0, 3.5);    // taille, sur combien de mètres derrière le front, hauteur
uniform float half_way = 7.6;    // jusqu'où il s'étend de chaque côté du sentier (m)
uniform float high = 5.5;        // et au-dessus

varying float kind;
varying vec4 tint;

vec3 flown(float s, vec3 who, float phase) {
	float up = 0.25 + who.z * who.z * high + 0.18 * sin(s * 0.7 + phase * 40.0);
	float side = (who.y * 2.0 - 1.0) * half_way + 0.5 * sin(s * 0.31 + phase * 20.0) + 0.2 * sin(s * 0.83 + phase * 50.0);
	return along(s, around(s, side, up), up);
}

void vertex() {
	vec3 who = VERTEX;
	vec3 more = CUSTOM0.xyz;
	vec2 corner = UV;
	kind = UV2.x;
	float span = reach.y - reach.x + 14.0;
	float shade = fract(more.y * 7.3);
	vec3 at;
	float alpha;
	vec4 tone;
	bool gone; // rien à montrer : tout le trait, ou tout le flocon, part hors de l'image
	if (kind < 0.5) {
		float size = mix(streak.z, streak.w, more.z);
		float lead = mod(who.x * span + clock * mix(streak.x, streak.y, more.x), span) + reach.x - 7.0;
		float s = lead - corner.x * size;
		gone = max(strength(lead), strength(lead - size)) < 0.2;
		at = flown(s, who, more.y);
		vec3 ahead = normalize(flown(s + 0.4, who, more.y) - at);
		vec3 eye = CAMERA_POSITION_WORLD - (MODEL_MATRIX * vec4(at, 1.0)).xyz;
		float far = length(eye);
		float wide = mix(streak_wide.x, streak_wide.y, shade);
		float seen = max(wide, far * 0.0011); // jamais plus fin qu'un point : il grésillerait
		at += normalize(cross(ahead, eye)) * corner.y * seen;
		alpha = smoothstep(0.2, 0.95, strength(s)) * sin(clamp(corner.x, 0.0, 1.0) * PI) * (wide / seen)
				* mix(0.25, 1.0, smoothstep(2.0, 9.0, far)) * smoothstep(0.8, 2.0, far); // il ne barre pas l'écran
		tone = mix(tone_a, tone_b, mix(shade, 0.5 + 0.5 * sin(s * 0.09 - clock * 0.7 + more.y * 5.0), ribbons));
	} else {
		float s;
		float size;
		vec3 off;
		if (kind < 1.5) {
			s = mod(who.x * span + clock * mix(flake.x, flake.y, more.x), span) + reach.x - 7.0;
			size = mix(flake.z, flake.w, more.z);
			at = flown(s, who, more.y);
			off = (flown(s + 0.3, who, more.y) - at) * corner.x * 1.4; // étiré par la vitesse
			alpha = smoothstep(0.15, 0.8, strength(s));
			tone = mix(flake_a, flake_b, shade);
		} else if (kind < 2.5) {
			s = mod(who.x * span + clock * mix(idle.x, idle.y, more.x), span) + reach.x - 7.0;
			size = mix(idle.z, idle.w, more.z);
			at = flown(s, who, more.y) + vec3(sin(clock * 0.9 + more.y * 30.0), 0.5 * sin(clock * 0.7 + more.y * 50.0), cos(clock * 0.8 + more.y * 70.0)) * 0.5;
			off = vec3(0.0);
			alpha = (1.0 - smoothstep(0.15, 0.6, strength(s))) * ends(s) * 0.8;
			tone = mix(flake_a, flake_b, shade);
		} else {
			s = mod(clock - rise, every) * front - who.x * cloud.z;
			size = mix(cloud.x, cloud.y, more.z);
			float up = size * 0.35 + who.z * cloud.w;
			float side = (who.y * 2.0 - 1.0) * (half_way - 0.8);
			at = along(s, around(s, side, up), up);
			off = vec3(0.0);
			alpha = ends(s) * (1.0 - 0.7 * who.x);
			tone = cloud_tone;
		}
		vec3 eye = normalize(CAMERA_POSITION_WORLD - (MODEL_MATRIX * vec4(at, 1.0)).xyz);
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), eye));
		vec3 above = cross(eye, right);
		float far = distance(CAMERA_POSITION_WORLD, (MODEL_MATRIX * vec4(at, 1.0)).xyz);
		if (kind > 2.5) { // la nuée roule
			float turn = clock * 2.0 * (shade - 0.5) + more.y * TAU;
			vec2 c = corner;
			corner = vec2(c.x * cos(turn) - c.y * sin(turn), c.x * sin(turn) + c.y * cos(turn));
			alpha *= smoothstep(1.0, 5.0, far);
		} else {
			size = max(size, far * 0.0013);
			alpha *= smoothstep(1.2, 4.0, far);
		}
		at += off + (right * corner.x + above * corner.y) * size;
		gone = alpha * tone.a < 0.004;
	}
	tint = vec4(tone.rgb * mix(light, 1.0, glow), tone.a * alpha);
	VERTEX = gone ? vec3(0.0, -4000.0, 0.0) : at;
}

void fragment() {
	float shape;
	if (kind < 0.5) {
		shape = 1.0 - UV.y * UV.y;
	} else {
		float r = length(UV);
		shape = kind > 2.5 ? pow(max(1.0 - r, 0.0), 1.4) : 1.0 - smoothstep(0.55, 1.0, r);
	}
	ALBEDO = tint.rgb;
	ALPHA = tint.a * shape;
}
