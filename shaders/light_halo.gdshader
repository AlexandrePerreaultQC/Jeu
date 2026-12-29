shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Halo autour d'une flamme ou d'une fenêtre : un disque face à la caméra, qui ajoute de la
// lumière sans rien cacher. INSTANCE_CUSTOM : allumage, extinction, phase, vacillement.

uniform float hour = 12.0; // heure « du soir » (light_plan.gd)
uniform float fade = 0.25;
uniform float fog = 0.0;

#include "res://shaders/site_wake.gdshaderinc"
varying float power;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	power = smoothstep(c.x, c.x + fade, hour) * (1.0 - smoothstep(c.y, c.y + fade, hour));
	power *= 1.0 + c.w * (0.6 * sin(TIME * 9.0 + c.z) + 0.4 * sin(TIME * 23.0 + c.z * 2.3));
	power *= max(woken(MODEL_MATRIX[3].xyz), 0.0);
	float radius = length(MODEL_MATRIX[0].xyz);
	vec3 centre = (VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 at = centre + vec3(VERTEX.xy * radius, 0.0);
	// Avancé vers la caméra, à taille égale à l'écran : le disque n'est pas coupé par son mur.
	at *= 1.0 - min(radius * 0.7 / max(length(centre), 0.01), 0.5);
	power *= exp(-length(centre) * fog);
	POSITION = power > 0.001 ? PROJECTION_MATRIX * vec4(at, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	float d = max(1.0 - length(UV * 2.0 - 1.0), 0.0);
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a * power * d * d;
}
