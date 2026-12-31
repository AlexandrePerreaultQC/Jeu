shader_type spatial;
// Feuilles, herbes et fleurs en cartes découpées ; et, à mi-distance et de loin, la plante entière : son bois d'une teinte unie, un
// rocher avec l'image de ses six côtés. Une carte s'éclaire comme la masse qui la porte, et le soleil la traverse.
render_mode cull_disabled, specular_disabled, diffuse_burley;
#include "res://shaders/nature_common.gdshaderinc"
#include "res://shaders/nature_vertex.gdshaderinc"

uniform vec3 through[9];              // la lumière qui passe au travers, par planche
uniform vec2 glow = vec2(0.8, 1.4);   // éclat d'un cristal, de jour et de nuit

const float CUT = 0.42;               // sous cette opacité, rien ne se dessine
const float VIVID = 0.80;             // des verts sobres, sous un ciel du Nord

void fragment() {
	// Un point ne se jette qu'à la fin : sinon ses voisins calculent la finesse de leur image sur du vide et sortent
	// blancs sur une vraie carte graphique (le rendu sans carte ne le montre pas).
	bool lost = gone(FRAGCOORD.xy);
	vec3 color = dye;
	if (layer < CARDS) {
		vec4 c = texture(leaves, vec3(UV, float(layer)));
		vec2 texel = max(abs(dFdx(UV)), abs(dFdy(UV))) * vec2(textureSize(leaves, 0).xy);
		vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		float seen = smoothstep(0.10, 0.45, abs(dot(face, VIEW))); // vue par la tranche, une carte s'efface au lieu de faire une arête
		lost = lost || c.a * seen * (1.0 + 0.28 * max(0.0, log2(max(texel.x, texel.y)))) < CUT; // plus pleine au loin, où l'image fond
		if (!FRONT_FACING) {
			NORMAL = -NORMAL;
		}
		color *= c.rgb;
		BACKLIGHT = through[layer] * c.rgb * 2.0 * dye.g;
		color = mix(vec3(dot(color, vec3(0.3, 0.59, 0.11))), color, VIVID);
	} else if (layer < GLOWING) {
		color *= texture(leaves, vec3(UV, float(layer))).rgb;
	} else if (layer == GLOWING) {
		EMISSION = color * mix(glow.x, glow.y, night);
		color *= 0.55;
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	if (lost) {
		discard;
	}
}
