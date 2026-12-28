shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Rubans d'air laissés par une course (wake_view.gd). « spine » : où le corps était, du plus
// récent au plus ancien ; w : force de l'élan à ce moment. Maille : power_parts.gd,
// ribbons(). UV2 : place du ruban sur le corps (à droite, en haut) ; COLOR : largeur (demi-
// mètres), ondulation (m), retard au départ, longueur (part de « life »).
#include "res://shaders/power_common.gdshaderinc"

const int SPINE = 20;
uniform vec4 spine[SPINE];
uniform vec3 origin = vec3(0.0); // place du nœud, que « spine » contient
uniform float beat = 0.03;       // secondes entre deux points de spine
uniform float phase = 0.0;       // secondes depuis le dernier
uniform float life = 0.35;
uniform float tip = 0.0;         // 1 : clair au bout plutôt qu'au départ (queue de renard)
uniform float blunt = 0.0;       // 1 : large dès le départ, sinon il commence en pointe
uniform vec2 open_near = vec2(1.4, 4.6); // il s'efface en venant vers la caméra (m) : derrière
                                 // un coureur, il ne barre pas l'image

varying float side;
varying float along;
varying float force;
varying float mine;

// Où était le corps il y a « t » secondes : courbe lisse par les points de spine.
vec4 past(float t) {
	float k = t < phase ? t / max(phase, 0.0001) : 1.0 + (t - phase) / beat;
	k = clamp(k, 0.0, float(SPINE - 1) - 0.001);
	int i = int(k);
	float f = k - float(i);
	vec4 b = spine[i];
	vec4 c = spine[i + 1];
	if (i == 0) { // le bout le plus récent, plus court que les autres : tout droit
		return mix(b, c, f);
	}
	vec4 a = i == 1 ? 2.0 * b - c : spine[i - 1];
	vec4 d = spine[min(i + 2, SPINE - 1)];
	return b + 0.5 * f * (c - a + f * (2.0 * a - 5.0 * b + 4.0 * c - d + f * (3.0 * (b - c) + d - a)));
}

void vertex() {
	side = UV.x * 2.0 - 1.0;
	along = max(UV.y, 0.0);
	mine = fract(UV2.x * 7.1 + UV2.y * 3.7);
	float t = COLOR.b * 0.2 + along * life * COLOR.a;
	vec4 now = past(t);
	vec3 run = past(max(t - 0.05, 0.0)).xyz - past(t + 0.05).xyz;
	float fast = length(run);
	run /= max(fast, 0.0001);
	vec3 right = normalize(vec3(-run.z, 0.0, run.x) + vec3(0.0001, 0.0, 0.0));
	float a = clock * 5.0 + mine * 19.0 - t * 13.0;
	vec3 at = now.xyz - origin + right * (UV2.x * (1.0 + along * 0.35) + sin(a) * COLOR.g * along)
			+ vec3(0.0, UV2.y + cos(a * 0.77) * COLOR.g * along + along * along * 0.10, 0.0);
	vec4 seen = MODELVIEW_MATRIX * vec4(at, 1.0);
	// Sa largeur est face à la caméra, en travers de la course : l'ondulation ne le tord pas.
	vec3 across = cross(mat3(VIEW_MATRIX) * run, normalize(seen.xyz));
	float open = length(across);
	float wide = COLOR.r * 0.5 * mix(smoothstep(0.0, 0.16, along + 0.02), 1.0, blunt) * mix(1.0, 0.25, along * along)
			* clamp(-seen.z / open_near.y, 0.35, 1.0);
	seen.xyz += across / max(open, 0.001) * side * wide;
	// Il ne se voit que là où il y avait de l'élan ; vu dans son axe (de dos), il s'efface.
	force = clamp(now.w, 0.0, 1.0) * smoothstep(0.02, 0.15, fast) * smoothstep(0.03, 0.50, open) * smoothstep(open_near.x, open_near.y, -seen.z);
	POSITION = PROJECTION_MATRIX * seen;
}

void fragment() {
	float d = max(1.0 - abs(side), 0.0);
	float grain = textureLod(noise_map, vec2(along * 0.40 - clock * 0.9, side * 0.10 + mine * 3.1), 1.0).r;
	float thread = smoothstep(0.30, 0.75, grain + d * 0.35);
	float body = d * d * (3.0 - 2.0 * d) * mix(0.18, 1.0, thread);
	float left = pow(1.0 - along, 1.35) * mix(smoothstep(0.0, 0.16, along), 1.0, blunt);
	float cover = body * left * force * power;
	float k = mix(1.0 - along * 0.85, 0.25 + along * 0.9, tip);
	ALBEDO = heat(clamp(k * mix(0.30, 0.86, d * thread), 0.0, 1.0)) * cover;
	ALPHA = cover * 0.80;
}
