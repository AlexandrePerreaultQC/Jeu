shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_prepass_alpha, cull_back, fog_disabled, shadows_disabled;
// Silhouette de lumière qu'un Dash laisse derrière lui (ghosts.gd), ou voile sur un corps :
// le contour brille, le dedans se devine, et tout s'effiloche vers l'arrière.
#include "res://shaders/power_common.gdshaderinc"

uniform float gone = 0.0;            // 0 : entière, 1 : dissoute
uniform vec3 behind = vec3(0.0);     // vers où elle s'effiloche, dans le monde, en mètres
uniform float inside = 0.30;         // ce qu'on voit du dedans
uniform float edge = 1.7;            // finesse du contour

varying vec3 spot;
varying float open;

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	float turned = max(dot(n, normalize(behind + vec3(0.0, 0.0001, 0.0))), 0.0);
	float strand = lump(vec2(spot.y * 0.42, dot(spot.xz, vec2(0.05, 0.07))));
	vec3 world = spot + behind * turned * turned * (0.12 + strand * 0.8) * (0.3 + gone);
	vec4 at = VIEW_MATRIX * vec4(world, 1.0);
	open = clear_view(-at.z * 0.8);
	POSITION = PROJECTION_MATRIX * at;
}

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), edge);
	float grain = cloud(vec2(spot.x + spot.z, spot.y) * 0.31 + vec2(clock * 0.15, -clock * 0.05));
	float left = smoothstep(gone - 0.12, gone + 0.12, grain * 0.75 + 0.18) * (1.0 - gone);
	float cover = (rim * 0.45 + inside) * left * power * open;
	cover = clamp(cover, 0.0, 1.0);
	ALBEDO = heat(clamp(0.26 + rim * 0.50, 0.0, 1.0)) * cover;
	ALPHA = cover * 0.80;
}
