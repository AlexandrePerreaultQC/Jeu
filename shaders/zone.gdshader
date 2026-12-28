shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Une zone d'attaque annoncée au sol (src/view/zone_marks.gd) : toute son étendue, la part déjà
// remplie, son bord, puis l'éclat de l'impact. Une seule maille sert à toutes les zones : la place
// d'un sommet vient de UV (x : en travers ou en tournant, de -1 à 1 ; y : le long, de 0 à 1) et
// des mesures de la zone ; sa hauteur est celle du sol.

uniform bool lane = false;      // un couloir, sinon un disque, un anneau ou un cône
uniform vec3 size = vec3(1.0);  // couloir : demi-largeur, longueur ; sinon rayon, bord intérieur, demi-angle
uniform float part = 0.0;       // part remplie, de 0 à 1
uniform vec4 warn : source_color = vec4(1.0);
uniform vec4 fill : source_color = vec4(1.0);
uniform vec4 edge : source_color = vec4(1.0);
uniform float edge_width = 0.1; // mètres
// Une marée : tout son disque blesse, sauf les abris (x, z, rayon), éclairés.
uniform vec3 shelters[8];
uniform int shelter_count = 0;
uniform vec4 shelter : source_color = vec4(1.0);
uniform float burst = -1.0;     // mètres parcourus par l'onde d'une marée qui éclate ; négatif : aucune

varying vec2 at;

void vertex() {
	float across = UV.x * 2.0 - 1.0;
	if (lane) {
		at = vec2(across * size.x, -UV.y * size.y);
	} else {
		float r = mix(size.y, size.x, UV.y);
		at = vec2(sin(across * size.z), -cos(across * size.z)) * r;
	}
	VERTEX.xz = at;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float inside; // mètres jusqu'au bord, négatif au-dehors
	float along;
	if (lane) {
		inside = min(size.x - abs(at.x), min(-at.y, size.y + at.y));
		along = -at.y / size.y;
	} else {
		float r = length(at);
		inside = size.x - r;
		if (size.y > 0.0) {
			inside = min(inside, r - size.y);
		}
		if (size.z < 3.1) {
			inside = min(inside, r * sin(min(size.z - abs(atan(at.x, -at.y)), 1.5708)));
		}
		along = (r - size.y) / max(size.x - size.y, 0.01);
	}
	float lit = 0.0;
	for (int k = 0; k < shelter_count; k++) {
		float out_of = length(at - shelters[k].xy) - shelters[k].z;
		inside = min(inside, out_of);
		lit = max(lit, smoothstep(0.0, -0.25, out_of) * (0.45 + 0.55 * smoothstep(-shelters[k].z, 0.0, out_of)));
	}
	vec4 color = mix(warn, fill, step(along, part));
	float rim = 1.0 - smoothstep(edge_width, edge_width + max(fwidth(inside), 0.01), inside);
	color = mix(color, edge, rim * step(0.0, inside));
	if (burst >= 0.0) { // des ondes de lumière, l'une derrière l'autre
		float behind = burst - length(at);
		float wave = step(0.0, behind) * exp(-behind * 0.28) * (0.55 + 0.45 * cos(behind * 2.2));
		color = vec4(shelter.rgb, max(color.a * 0.4, wave * 0.85));
	}
	color.a *= step(0.0, inside);
	color = mix(color, shelter, lit);
	ALBEDO = color.rgb;
	ALPHA = color.a;
}
