shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Le cercle au sol d'une résurrection (ritual_view.gd) : il se trace pendant le rituel, puis
// une onde en part. Le motif est à nous : deux lignes tressées entre des cercles, au dedans et au dehors de l'anneau
// de fer (tools/concepts/ia/divers/e139_rituel.py).

uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float drawn = 1.0;  // part du tour déjà tracée
uniform float radius = 2.3; // mètres
uniform float half_size = 9.0;
uniform float wave = -1.0;  // mètres parcourus par l'onde ; négatif : aucune
uniform float reach = 8.0;  // où l'onde s'éteint
uniform float clock = 0.0;
uniform float spin = 0.10;  // radians par seconde
const vec3 rings[4] = {vec3(2.525, 0.75, 0.050), vec3(2.075, 0.75, 0.050), vec3(1.786, 0.85, 0.040), vec3(0.70, 0.80, 0.040)}; // rayon (m), force, largeur
const vec3 braid = vec3(1.245, 0.330, 4.5); // rayon, écart (m), ondes par tour : ses deux brins se rejoignent en deux tours

float line(float d, float width) {
	return smoothstep(width, 0.0, abs(d));
}

void fragment() {
	vec2 at = (UV * 2.0 - 1.0) * half_size;
	float r = length(at);
	float turn = atan(at.y, at.x);
	float part = fract(turn / 6.2832 + 0.25);
	float traced = smoothstep(part - 0.02, part + 0.02, drawn * 1.04);
	float marks = 0.0;
	for (int k = 0; k < 4; k++) {
		marks += rings[k].y * line(r - rings[k].x, rings[k].z);
	}
	// Les deux brins de la tresse, qui tournent lentement ; leur distance vraie, pas celle du seul rayon.
	float wide = braid.y * cos(braid.z * (turn + clock * spin));
	float lean = braid.y * braid.z * sin(braid.z * (turn + clock * spin)) / max(r, 0.2);
	float along = inversesqrt(1.0 + lean * lean);
	marks += 0.85 * (line((r - braid.x - wide) * along, 0.045) + line((r - braid.x + wide) * along, 0.045));
	float glow = 0.35 * exp(-r * r / (radius * radius) * 1.6);
	float ring = wave < 0.0 ? 0.0 : line(r - wave, 0.25 + wave * 0.12) * (1.0 - smoothstep(0.3, 1.0, wave / reach));
	ALBEDO = tint;
	ALPHA = clamp(power * (marks * traced + glow) + ring, 0.0, 1.0);
}
