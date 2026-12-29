shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, fog_disabled, shadows_disabled;
// Lumière posée à plat : vitre d'une fenêtre éclairée (cross = 1 : avec ses meneaux) ou
// tache au sol sous un feu (cross = 0). Elle ajoute de la lumière : on voit toujours au
// travers, et de près la vitre s'efface (near) pour ne pas cacher qui se tient derrière.
// INSTANCE_CUSTOM : allumage, extinction, phase, vacillement.

uniform float hour = 12.0;
uniform float fade = 0.25;
uniform float fog = 0.0;
uniform float cross = 0.0;
uniform float near_strength = 1.0; // part de l'éclat tout près de la caméra
uniform float near_from = 0.0; // m : en deçà, near_strength
uniform float near_to = 1.0; // m : au-delà, plein éclat

#include "res://shaders/site_wake.gdshaderinc"
varying float power;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	power = smoothstep(c.x, c.x + fade, hour) * (1.0 - smoothstep(c.y, c.y + fade, hour));
	power *= 1.0 + c.w * (0.6 * sin(TIME * 9.0 + c.z) + 0.4 * sin(TIME * 23.0 + c.z * 2.3));
	power *= max(woken(MODEL_MATRIX[3].xyz), 0.0);
	float away = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	power *= exp(-away * fog) * mix(near_strength, 1.0, smoothstep(near_from, near_to, away));
	if (power <= 0.001) {
		VERTEX = vec3(0.0);
	}
}

void fragment() {
	float shape;
	if (cross > 0.5) {
		vec2 p = abs(UV - 0.5);
		// Meneaux sombres, et le bas un peu plus clair (la chandelle est posée là).
		shape = (min(p.x, p.y) < 0.035 ? 0.25 : 1.0) * mix(0.75, 1.0, UV.y);
	} else {
		float d = max(1.0 - length(UV * 2.0 - 1.0), 0.0);
		shape = d * d * (3.0 - 2.0 * d);
	}
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a * power * shape;
}
