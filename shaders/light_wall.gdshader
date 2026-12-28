shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Un mur de lumière dressé sur un couloir d'attaque (src/view/zone_things.gd) : les rayons d'un
// vitrail, ou un rideau d'aurore qui ondule. UV : x le long du couloir, y de bas (0) en haut (1).

uniform vec3 low : source_color = vec3(1.0);
uniform vec3 middle : source_color = vec3(1.0);
uniform vec3 high : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float long = 10.0;  // mètres
uniform float panes = 0.0;  // carreaux de couleur par mètre ; 0 : un voile continu
uniform float sway = 0.0;   // de combien il ondule (m)

varying vec2 at; // mètres le long, part de la hauteur

float scatter(float n) {
	return fract(sin(n * 78.233) * 43758.5453);
}

void vertex() {
	at = vec2(UV.x * long, UV.y);
	VERTEX.x += sway * (0.35 + at.y) * (sin(at.x * 0.9 + TIME * 1.4) + 0.5 * sin(at.x * 2.1 - TIME * 2.3));
}

void fragment() {
	vec3 color;
	float beam;
	if (panes > 0.0) {
		float cell = floor(at.x * panes);
		float pick = scatter(cell);
		color = pick < 0.4 ? low : (pick < 0.8 ? middle : high);
		float x = fract(at.x * panes) * 2.0 - 1.0;
		beam = (1.0 - x * x) * (0.55 + 0.45 * sin(TIME * 2.0 + cell * 1.7)) + 0.15;
	} else {
		float folds = 0.5 + 0.5 * sin(at.x * 3.1 + 1.6 * sin(at.x * 0.7 + TIME * 0.8) + TIME * 1.1);
		color = mix(mix(low, middle, smoothstep(0.0, 0.45, at.y)), high, smoothstep(0.4, 1.0, at.y));
		beam = 0.35 + 0.65 * folds;
	}
	float ends = smoothstep(0.0, 0.6, at.x) * smoothstep(0.0, 0.6, long - at.x);
	ALBEDO = color;
	ALPHA = power * beam * ends * pow(1.0 - at.y, 1.3) * smoothstep(0.0, 0.03, at.y + 0.015);
}
