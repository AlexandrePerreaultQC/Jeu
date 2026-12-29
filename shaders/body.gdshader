shader_type spatial;
// Corps, vêtements et armures peints : ils plient selon body_bend.gdshaderinc, la peinture est dans body_paint.gdshaderinc.
render_mode diffuse_burley;
#include "res://shaders/body_paint.gdshaderinc"
#include "res://shaders/body_bend.gdshaderinc"
// Une bordure passe devant l'étoffe qu'elle borde, même quand une jupe se plie fort : de combien (m), et sous quelle hauteur.
const float TRIM_AHEAD = 0.007;
const float TRIM_UNDER = 0.93;
void vertex() {
	NOTE_REST
	bend_body(VERTEX, NORMAL, COLOR);
	if (zone == TRIM && at.y < TRIM_UNDER) {
		vec3 eye = transpose(mat3(MODEL_MATRIX)) * (CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz);
		VERTEX += normalize(eye - VERTEX) * TRIM_AHEAD;
	}
}
