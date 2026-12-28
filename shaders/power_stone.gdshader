shader_type spatial;
render_mode specular_disabled, diffuse_burley;
// La pierre d'un autel de brume et ses runes (altar_view.gd). Aucune image à elle : la roche
// des falaises plaquée par trois côtés, et ce que portent les sommets (tools/blender/autels.py) :
// COLOR.r 1 pour une rune, COLOR.g le creux, COLOR.b l'usure (pour une rune : d'un bord à
// l'autre du sillon), UV.x le moment où la lueur l'atteint dans le tour de l'autel, UV.y ce
// que les runes éclairent de la pierre voisine.
#include "res://shaders/power_common.gdshaderinc"

uniform sampler2D rock_skin : filter_linear_mipmap_anisotropic, repeat_enable; // clarté, pente (vert, bleu), chaleur
uniform vec3 low : source_color = vec3(0.24, 0.27, 0.31);
uniform vec3 high : source_color = vec3(0.60, 0.64, 0.68);
uniform vec3 moss : source_color = vec3(0.26, 0.34, 0.16);
uniform float mossy = 0.5;
uniform float skin_span = 2.6;  // largeur de l'image, en mètres

uniform float awake = 1.0;      // 0 : l'autel dort, ses runes sont éteintes
uniform float charge = 0.0;     // part de la prière : les runes s'allument l'une après l'autre
uniform float flash = 0.0;      // tout brille d'un coup (réveil, don)
uniform vec3 fog : source_color = vec3(0.80, 0.87, 0.92); // la brume au pied (power_mist.gdshader)
uniform float foggy = 1.0;      // 0 : la pierre flotte, au-dessus de la brume
const float FOG_HIGH = 0.50;    // jusqu'où elle monte sur la pierre (m)
const float LINE = 0.44;        // part du sillon qui luit

const int LAND = 9;
uniform float land[81];         // hauteur du sol sous l'autel : LAND × LAND points
uniform float land_half = 3.2;  // de -land_half à land_half

varying vec3 place;
varying vec3 facing;
varying vec4 carved;

// Le sol à cet endroit : la pierre suit la pente sans maille à refaire.
float ground(vec2 p) {
	vec2 g = clamp((p / land_half * 0.5 + 0.5) * float(LAND - 1), 0.0, float(LAND - 1) - 0.001);
	ivec2 i = ivec2(g);
	vec2 f = g - vec2(i);
	int k = i.y * LAND + i.x;
	return mix(mix(land[k], land[k + 1], f.x), mix(land[k + LAND], land[k + LAND + 1], f.x), f.y);
}

void vertex() {
	carved = COLOR;
	place = VERTEX;
	facing = NORMAL;
	VERTEX.y += ground(VERTEX.xz);
	if (COLOR.r > 0.9) { // de loin, une rune se perdrait dans la pierre : elle avance un peu
		vec3 eye = (inverse(MODELVIEW_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xyz - VERTEX;
		VERTEX += normalize(eye) * min(length(eye) * 0.0006, 0.04);
	}
}

// Ce qui luit ici, de 0 à 1 : la houle au repos, puis la lueur qui fait le tour.
float lit(float order) {
	float calm = awake * (0.40 + 0.16 * sin(clock * 1.4 - order * 12.566));
	float front = charge * 1.06 - order;
	float done = smoothstep(-0.015, 0.03, front) * step(0.001, charge);
	return clamp(max(calm * mix(1.0, 0.55, step(0.001, charge)), done) + flash, 0.0, 1.6)
			+ smoothstep(0.07, 0.0, abs(front)) * step(0.001, charge) * 0.6;
}

void fragment() {
	float shine = lit(UV.x);
	if (carved.r > 0.9) {
		// Un sillon en V, sombre, et la lueur au fond.
		float off = abs(carved.b * 2.0 - 1.0);
		float soft = fwidth(off) + 0.06;
		float line = 1.0 - smoothstep(LINE - soft, LINE + soft, off);
		vec3 along = cross(dFdy(VERTEX), NORMAL) * dFdx(carved.b) + cross(NORMAL, dFdx(VERTEX)) * dFdy(carved.b);
		NORMAL = normalize(NORMAL + normalize(along + 0.00001) * sign(0.5 - carved.b) * 0.9 * (1.0 - line));
		ALBEDO = mix(mix(low, high, 0.25), mix(low * 0.5, tint * 0.35, awake), line);
		EMISSION = heat(clamp(0.22 + shine * 0.62, 0.0, 1.0)) * shine * 1.25 * line
				+ tint * shine * 0.30 * (1.0 - off) * (1.0 - line);
	} else {
		vec3 n = normalize(facing);
		vec3 w = pow(abs(n), vec3(4.0));
		w /= w.x + w.y + w.z;
		vec2 a = vec2(place.z, -place.y) / skin_span + 0.31;
		vec2 b = place.xz / skin_span;
		vec2 c = vec2(place.x, -place.y) / skin_span + 0.67;
		vec4 grain = texture(rock_skin, a) * w.x + texture(rock_skin, b) * w.y + texture(rock_skin, c) * w.z;
		vec2 g = (grain.gb * 2.0 - 1.0) * 0.9;
		vec3 across = normalize(vec3(-n.z, 0.0, n.x) + vec3(0.0001, 0.0, 0.0));
		vec3 up = cross(n, across);
		vec3 bumped = normalize(n + across * g.x - up * g.y);
		NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(bumped, 0.0)).xyz);
		float patch_ = lump(place.xz * 0.21 + place.y * 0.13);
		vec3 color = mix(low, high, clamp(grain.r * 1.15 - 0.10 + (patch_ - 0.5) * 0.5, 0.0, 1.0));
		float warm = (grain.a - 0.5) * 0.8;
		color *= vec3(1.0 + warm, 1.0, 1.0 - warm);
		// Les arêtes usées sont plus claires, les creux gardent l'ombre.
		color = mix(color, high * 1.18, smoothstep(0.60, 0.92, carved.b + (grain.r - 0.5) * 0.5) * 0.55);
		float hollow = carved.g;
		// La mousse tient sur le dessus, au pied et dans les creux.
		float damp = smoothstep(0.55, 1.05, n.y * 0.55 + patch_ * 0.75 + smoothstep(0.9, 0.0, place.y) * 0.30 - carved.b * 0.25 + (grain.r - 0.5) * 0.4);
		color = mix(color, moss * (0.55 + grain.r * 0.9), damp * mossy);
		color *= mix(0.22, 1.0, hollow * hollow * 0.6 + hollow * 0.4);
		// Le pied se perd dans la brume : on ne voit pas où la nappe coupe la pierre.
		float drowned = smoothstep(FOG_HIGH, -0.05, place.y + (patch_ - 0.5) * 0.45) * mix(0.18, 0.48, awake) * foggy;
		drowned *= 1.0 - smoothstep(0.6, 0.9, n.y); // le dessus des dalles reste net
		ALBEDO = mix(color, mix(fog, tint, 0.28), drowned);
		EMISSION = tint * (UV.y * UV.y * shine * 0.42 * mix(0.6, 1.0, grain.r) + drowned * awake * 0.08);
	}
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
