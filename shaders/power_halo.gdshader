shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Le halo d'un pouvoir : un disque face à la caméra, sans bord, qui ajoute sa lumière. Au
// choix, des rayons fins qui tournent lentement.
#include "res://shaders/power_common.gdshaderinc"

uniform float rays = 0.0;
uniform float hard = 2.2;  // plus grand : lueur plus serrée
uniform float white = 1.0; // part du cœur clair ; 0 : tout à la teinte
uniform float hollow = 0.0; // creux au milieu (part du rayon) : il entoure ce qu'il éclaire
uniform float veil = 0.45; // ce qu'il cache du décor : 1, sa teinte reste pure sur un fond clair
uniform float rim = 0.0;   // 1 : son bord tire vers le sombre de la palette
uniform float pull = 0.35; // avancé vers la caméra d'autant de son rayon : rien ne le coupe
uniform vec3 along = vec3(0.0); // non nul : ne se voit que si l'on regarde dans ce sens (de dos)

varying float shown;

void vertex() {
	float radius = length(MODEL_MATRIX[0].xyz);
	vec3 centre = (VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 at = centre + vec3(VERTEX.xy * radius, 0.0);
	at *= 1.0 - min(radius * pull / max(length(centre), 0.01), 0.5);
	POSITION = PROJECTION_MATRIX * vec4(at, 1.0);
	vec3 way = mat3(VIEW_MATRIX) * along;
	shown = mix(1.0, smoothstep(0.55, 0.92, dot(normalize(centre), way)), step(0.5, length(along)));
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float d = max(1.0 - r, 0.0);
	float glow = pow(d, hard);
	float turn = atan(p.y, p.x) / 6.2832;
	float beam = cloud(vec2(turn * 1.0 + clock * 0.013, 0.31)) * cloud(vec2(turn * 2.0 - clock * 0.021, 0.77));
	glow += rays * smoothstep(0.16, 0.42, beam) * d * d * 0.8;
	float cover = clamp(glow, 0.0, 1.0) * power * shown * smoothstep(hollow * 0.55, hollow * 1.1 + 0.0001, r + step(hollow, 0.0));
	vec3 c = mix(tint, deep, rim * (1.0 - smoothstep(0.05, 0.60, d)));
	c = mix(c, core, smoothstep(0.45, 1.0, d) * white) * mix(1.0, 1.5, glow);
	ALBEDO = c * cover;
	ALPHA = cover * veil;
}
