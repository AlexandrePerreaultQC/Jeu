shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_disabled, diffuse_burley, fog_disabled, shadows_disabled;
// La brume qui tourne au pied d'un autel (altar_view.gd) : éclairée comme le reste du monde,
// avec un peu de sa propre lueur. UV : un carré de côté 2 × half_size (power_parts.gd, carpet()).
#include "res://shaders/power_common.gdshaderinc"

uniform float half_size = 4.6;
uniform float seed = 0.0;
uniform float turning = 0.035;  // tours par seconde
uniform float inward = 0.02;    // vitesse à laquelle elle est aspirée vers le milieu
uniform float thick = 0.5;
uniform float glow = 0.30;
uniform vec3 pale : source_color = vec3(0.80, 0.87, 0.92);

varying float near;

void vertex() {
	near = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	vec2 at = (UV * 2.0 - 1.0) * half_size;
	float r = length(at);
	// Un tour vaut un nombre entier d'images : la spirale n'a pas de raccord.
	float turn = atan(at.y, at.x) / 6.28318;
	float deepness = log(max(r, 0.05));
	vec2 p = vec2(turn * 2.0 + deepness * 0.30 - clock * turning * 2.0, deepness * 0.38 + clock * inward + seed);
	float far = 3.2 + max(log2(2.4 / max(r, 0.2)), 0.0); // vers le milieu le dessin se resserre : plus fondu
	float a = textureLod(noise_map, p, far).r;
	float b = textureLod(noise_map, vec2(p.x * 1.5 + clock * turning * 0.6, p.y * 1.9 - seed), far - 1.0).r;
	float veil = smoothstep(0.36, 0.72, a * 0.70 + b * 0.30);
	// Elle s'ouvre au milieu : on voit les dalles et leur cercle.
	float edge = smoothstep(half_size * 0.98, half_size * 0.35, r) * mix(0.30, 1.0, smoothstep(0.8, 2.3, r));
	float cover = mix(0.22, 1.0, veil) * edge * thick * power * smoothstep(0.8, 3.2, near);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = mix(pale, tint, 0.28);
	EMISSION = mix(tint, core, veil * 0.35) * glow * veil;
	ALPHA = clamp(cover, 0.0, 1.0);
	ROUGHNESS = 1.0;
}
