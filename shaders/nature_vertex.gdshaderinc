// Les sommets d'une plante de près, à mi-distance ou de loin : hors de sa portée, elle se replie en un point.
#include "res://shaders/scorched.gdshaderinc"
uniform float burns = 0.0; // 1 : ces petites choses disparaissent de la terre brûlée (nature_looks.gd)
void vertex() {
	layer = int(COLOR.a * 255.0 + 0.5);
	bool leafy = layer < CARDS;
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	float away = distance(eye, MODEL_MATRIX[3].xyz);
	dye = tint_of(COLOR.rgb) * INSTANCE_CUSTOM.rgb;
	float low = dot(slope_of(INSTANCE_CUSTOM.a), (mat3(MODEL_MATRIX) * VERTEX).xz) * (1.0 - smoothstep(0.0, settle, VERTEX.y));
	VERTEX = swayed(VERTEX, MODEL_MATRIX, TIME, leafy);
	VERTEX.y += low / length(MODEL_MATRIX[1].xyz);
	if (IN_SHADOW_PASS) {
		kept = vec2(0.0, 2.0);
		hole = 1.0;
		if (away < shade.x || away >= shade.y) {
			VERTEX = vec3(0.0);
		}
	} else {
		kept = 1.0 - vec2(smoothstep(span.x, span.y, away), smoothstep(span.z, span.w, away));
		hole = opened(VERTEX, MODEL_MATRIX, eye, leafy);
		if (away <= span.x || away >= span.w || burns * burnt(MODEL_MATRIX[3].xz) > 0.5) {
			VERTEX = vec3(0.0);
		}
	}
}
