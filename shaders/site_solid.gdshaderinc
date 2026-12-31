// Matière des pièces pleines d'un lieu : site.gdshader (le lieu) et site_part.gdshader (ses pièces à part : PART).
#include "res://shaders/site_common.gdshaderinc"
#include "res://shaders/image_step.gdshaderinc"
#ifdef PART
#include "res://shaders/site_wake.gdshaderinc"
instance uniform float broken = 1000000.0; // plus haut (repère du modèle), la coquille a éclaté
const vec2 SHARDS = vec2(9.0, 0.55); // dents du bord cassé : nombre sur un tour, hauteur (m)
#endif
varying vec3 place;                  // dans le repère du modèle
varying vec3 side;                   // et la normale

void vertex() {
	layer = layer_of(COLOR.a);
	COLOR.r = tone_at(COLOR.r, UV2.x, (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	place = VERTEX;
	side = NORMAL;
}

void fragment() {
	float light_up = 1.0;
#ifdef PART
	light_up = woken(place);
	bool lost = light_up < 0.0; // un point ne se jette qu'à la fin : voir nature_leaf.gdshader
	float turn = atan(place.z, place.x) / TAU * SHARDS.x;
	lost = lost || place.y > broken + SHARDS.y * (abs(fract(turn) * 2.0 - 1.0) + 0.6 * abs(fract(turn * 2.7) * 2.0 - 1.0) - 0.8);
	lost = lost || !FRONT_FACING && broken > 100000.0; // le dedans d'une pièce ne se voit que cassée
#endif
	vec4 m = matter[layer];
	vec4 s = shine[layer];
	vec2 uv = UV;
	vec2 ux = dFdx(uv);
	vec2 uy = dFdy(uv);
	if (laid[layer] == 1) {
		uv = laid_at(place, side);
		ux = laid_at(dFdx(place), side); // pas dFdx(uv) : il saute là où la face change de côté
		uy = laid_at(dFdy(place), side);
	}
	uv *= weave[layer].xy;
	ux *= weave[layer].xy;
	uy *= weave[layer].xy;
	vec3 spot = vec3(uv, float(layer));
	vec3 color = texture(skins, spot).rgb;
	vec3 bump = texture(reliefs, spot).xyz;
	// Pas textureGrad : sur une vraie carte graphique, il étirait les murs en cercles qui suivaient la caméra.
	if (laid[layer] == 1 && seam(uv, ux, uy)) {
		color = textureLod(skins, spot, level_of(ux, uy, vec2(textureSize(skins, 0).xy))).rgb;
		bump = textureLod(reliefs, spot, level_of(ux, uy, vec2(textureSize(reliefs, 0).xy))).xyz;
	}
	color *= tint_of(COLOR.rgb);
	if (m.w > 0.0) {
		NORMAL = relief(normalize(NORMAL), VERTEX, ux, uy, bump, m.w);
	}
	if (s.y > 0.0) {
		float light = dot(color, vec3(0.3, 0.6, 0.1));
		color = mix(color, vec3(0.42, 0.52, 0.58) * (0.35 + 0.75 * light), s.z * (1.0 - night));
		float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
		EMISSION = color * (mix(s.x, s.y, night) + s.w * edge) * light_up;
		color *= 0.55;
	}
	ALBEDO = color;
	ROUGHNESS = m.x;
	METALLIC = m.y;
	SPECULAR = m.z;
#ifdef PART
	if (lost) {
		discard;
	}
#endif
}
