// La marche des grains d'une nuée (power_swarm.gdshader, power_dust.gdshader). Rien n'est
// gardé d'une image à l'autre : la place de chaque grain se calcule d'après l'heure et
// INSTANCE_CUSTOM (quatre nombres de 0 à 1, propres au grain). Un grain rapide s'étire dans
// le sens de sa course.
#include "res://shaders/power_common.gdshaderinc"

// Façons de bouger : 0 monte en spirale, 1 converge, 2 jaillit et retombe, 3 reste derrière
// ce qui vole, 4 file d'un point à un autre.
uniform int way = 0;
uniform float age = 0.0;         // secondes depuis le départ (2 et 3)
uniform float span = 1.0;        // vie d'un grain
uniform float reach = 1.0;       // rayon, ou distance parcourue
uniform float rise = 1.0;        // hauteur gagnée
uniform float fall = 0.0;        // pesanteur, m/s²
uniform float swirl = 2.0;       // tour fait pendant sa vie, en radians
uniform vec2 size = vec2(0.04, 0.10);
uniform float grow = 0.0;        // taille prise en vieillissant (fumée)
uniform float stretch = 1.0;
uniform vec3 path = vec3(0.0);   // 3 : vitesse de ce qui vole ; 4 : l'arrivée
uniform float flight = 99.0;     // 3 : durée du vol

varying float shine;
varying float old;
varying vec2 spot;
varying vec2 upward;

// Place du grain et, dans life, l'âge qu'il a (0 à 1 ; en dehors : pas là).
vec3 place(vec4 c, float now, float since, out float life) {
	float a = c.x * 6.2832;
	if (way == 1) {
		life = fract(c.y + now / span);
		float turn = a + swirl * life * life;
		vec3 dir = vec3(cos(turn) * sqrt(1.0 - (c.z * 2.0 - 1.0) * (c.z * 2.0 - 1.0)), c.z * 2.0 - 1.0,
				sin(turn) * sqrt(1.0 - (c.z * 2.0 - 1.0) * (c.z * 2.0 - 1.0)));
		return dir * reach * (1.0 - life * life) * mix(0.7, 1.0, c.w);
	}
	if (way == 2) {
		float mine = span * mix(0.55, 1.0, c.w);
		life = since / mine;
		float t = max(since, 0.0);
		vec3 dir = normalize(vec3(cos(a), mix(-0.15, 1.5, c.y * c.y), sin(a)));
		vec3 at = dir * reach * mix(0.45, 1.25, c.z) * (1.0 - exp(-t * 4.5));
		at.y += rise * t * c.y - 0.5 * fall * t * t;
		return at;
	}
	if (way == 3) {
		// Né là où passait la boule, il y a « life » : le repère reste au départ du tir.
		float beat = span * 0.999;
		float born = since - fract(c.y + since / beat) * beat;
		life = (since - born) / span;
		if (born < 0.0 || born > flight) {
			life = 2.0;
		}
		vec3 off = vec3(cos(a), sin(a * 3.7 + c.z * 5.0), sin(a)) * reach * (0.25 + life) * c.w;
		off.y += rise * life - 0.5 * fall * life * life * span * span;
		return path * born + off;
	}
	if (way == 4) {
		life = fract(c.y + now / span * mix(0.8, 1.25, c.z));
		float along = life * life * (3.0 - 2.0 * life);
		float turn = a + swirl * life;
		vec3 mid = path * 0.5 + vec3(0.0, rise, 0.0);
		vec3 at = mix(mix(vec3(0.0), mid, along), mix(mid, path, along), along);
		return at + vec3(cos(turn), sin(turn * 1.3) * 0.5, sin(turn)) * reach * sin(along * 3.1416) * mix(0.4, 1.0, c.w);
	}
	life = fract(c.y + now / span * mix(0.7, 1.3, c.z));
	float turn = a + now * 0.35 + swirl * life;
	return vec3(cos(turn), 0.0, sin(turn)) * reach * mix(1.0, 0.35, life) * mix(0.45, 1.1, c.w)
			+ vec3(0.0, rise * life, 0.0);
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float life;
	float life_before;
	vec3 at = place(c, clock, age, life);
	vec3 was = place(c, clock - 0.03, age - 0.03, life_before);
	vec4 centre = MODELVIEW_MATRIX * vec4(at, 1.0);
	vec2 run = centre.xy - (MODELVIEW_MATRIX * vec4(was, 1.0)).xy;
	float far = life_before < life ? min(length(run), 0.6) : 0.0;
	vec2 along = far > 0.0004 ? run / max(length(run), 0.0001) : vec2(0.0, 1.0);
	float wide = mix(size.x, size.y, fract(c.w * 7.3)) * (1.0 + grow * life);
	centre.xy += (vec2(-along.y, along.x) * VERTEX.x + along * VERTEX.y * (1.0 + far * stretch / wide)) * wide;
	old = clamp(life, 0.0, 1.0);
	bool there = life >= 0.0 && life < 1.0;
	shine = there ? smoothstep(0.0, 0.12, life) * (1.0 - smoothstep(0.45, 1.0, life)) * power : 0.0;
	spot = c.xy;
	upward = along;
	shine *= clear_view(-centre.z);
	POSITION = there ? PROJECTION_MATRIX * centre : vec4(2.0, 2.0, 2.0, 1.0);
}
