shader_type spatial;
#define FINE
#include "res://shaders/essai/pre.gdshaderinc"
// Sol : une couleur unie par facette du relief, puis de petites facettes dessinées ici
// (un maillage en triangles d'environ un mètre) pour donner l'échelle sans géométrie en
// plus. La sorte de sol est dans l'alpha du sommet (ground_style.gd) ; UV.x porte la
// distance au milieu du chemin le plus proche, pour le dessiner ici avec un bord irrégulier.
render_mode specular_disabled;
uniform sampler2D grass_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stone_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_skin : filter_linear_mipmap_anisotropic, repeat_enable;

float spread(sampler2D skin, vec2 p) { // deux échelles : la répétition ne se voit pas
	return texture(skin, p).r * 0.72 + texture(skin, p.yx * 0.23 + 0.37).r * 0.28;
}

vec2 slope(sampler2D skin, vec2 p) {
	return texture(skin, p).gb * 2.0 - 1.0;
}

// Par sorte : sable, roche, pavés, terre, herbe.
uniform float cell_size[5];
uniform float cell_tone[5];   // écart de clarté d'une petite facette
uniform float cell_tint[5];   // écart de teinte (vers le jaune ou le froid)
uniform float cell_tilt[5];   // inclinaison de la normale : accroche la lumière
uniform float detail_near = 45.0;
uniform float detail_far = 120.0;
uniform float strata_height = 2.6;  // bancs de la roche
uniform float strata_tone = 0.14;
uniform float ripple_tone = 0.05;   // rides du sable
uniform float lift = 0.0;           // sol éclairci la nuit (ambience.gd)
uniform vec2 cobble_size = vec2(0.85, 0.6);
uniform float cobble_tone = 0.11;
uniform float cobble_joint = 0.24;

// Chemins et grandes taches (ground_style.gd).
uniform vec3 road_color = vec3(0.58, 0.43, 0.27);
uniform float road_half = 3.3;
uniform float road_soft = 0.25;
uniform vec2 road_jag = vec2(1.7, 0.7);
uniform vec3 patch_tint = vec3(1.14, 1.03, 0.74);
uniform float patch_strength = 0.55;
uniform float patch_tone = 0.09;

varying vec3 world;
varying vec3 world_normal;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	int kind = int(COLOR.a * 4.0 + 0.5);
	vec3 base = COLOR.rgb;
	float away = UV.x;
#ifdef FINE
	away += (noise(world.xz * 0.37) - 0.5) * road_jag.x + (noise(world.xz * 1.6) - 0.5) * road_jag.y;
#endif
	float road = 1.0 - smoothstep(road_half - road_soft, road_half + road_soft, away);
	if (road > 0.0 || away < road_half + 1.2) {
		// Terre tassée plus claire au milieu, herbe usée juste au bord.
		vec3 earth = road_color * (1.0 + 0.07 * (1.0 - smoothstep(0.3, 2.2, away)));
		float worn = (1.0 - smoothstep(road_half, road_half + 1.2, away)) * 0.3;
		base = mix(mix(base, road_color, worn), earth, road);
		if (road > 0.5) {
			kind = 3;
		}
	}
	float steep = 1.0 - smoothstep(0.70, 0.82, world_normal.y);
	// Sur une paroi, le dessin vu de dessus s'étirerait : on le projette de côté.
	vec2 at = world.xz;
	if (steep > 0.5) {
		at = vec2(world.x + world.z * 0.8, world.y * 1.3);
	}
	vec2 p = at / cell_size[kind];
	// Réseau de triangles équilatéraux (avec « + », la diagonale les étirait en lames).
	vec2 s = vec2(p.x - p.y * 0.57735, p.y * 1.1547);
	vec2 i = floor(s);
	vec2 f = s - i;
	vec2 id = vec2(i.x * 2.0 + step(1.0, f.x + f.y), i.y);
	float a = hash(id) - 0.5;
	float b = hash(id + vec2(17.0, 43.0)) - 0.5;
	float near = 1.0 - smoothstep(detail_near, detail_far, length(VERTEX));
	vec3 color = base * (1.0 + lift);
	float grain;
	vec3 bump = vec3(0.0); // relief lu dans l'image, dans le monde
	float bumpy = 1.0;
	if (kind == 4) {
		// Le dessin des brins couchés, puis la terre nue par endroits.
		float bare = bare_ground(world.xz);
		vec2 q = world.xz / 3.4;
		grain = mix(0.5, spread(grass_skin, q), 0.75);
		vec2 g = slope(grass_skin, q);
		color = meadow(color, world.xz);
		vec3 soil = vec3(0.45, 0.36, 0.23) * mix(0.88, 1.08, wide_tone(world.xz));
		float edge = smoothstep(0.35, 0.65, bare + (grain - 0.5) * 0.9);
		color = mix(color, soil, edge * 0.85);
		grain = mix(grain, spread(earth_skin, world.xz / 2.6), edge);
		g = mix(g, slope(earth_skin, world.xz / 2.6), edge);
		bump = vec3(g.x, 0.0, g.y);
	} else if (kind == 1) {
		vec3 w = pow(abs(world_normal), vec3(4.0));
		w /= w.x + w.y + w.z;
		vec2 a = vec2(world.z, -world.y) / 6.5;
		vec2 b = world.xz / 6.5;
		vec2 c = vec2(world.x, -world.y) / 6.5;
		grain = spread(rock_skin, a) * w.x + spread(rock_skin, b) * w.y + spread(rock_skin, c) * w.z;
		vec2 ga = slope(rock_skin, a) * w.x;
		vec2 gb = slope(rock_skin, b) * w.y;
		vec2 gc = slope(rock_skin, c) * w.z;
		bump = vec3(gb.x + gc.x, -ga.y - gc.y, ga.x + gb.y);
		color *= mood * mix(0.84, 1.12, wide_tone(world.xz + world.y));
		bumpy = 1.5;
	} else if (kind == 2) {
		grain = spread(stone_skin, world.xz / 3.0);
		vec2 g = slope(stone_skin, world.xz / 3.0);
		bump = vec3(g.x, 0.0, g.y);
		color *= mood * mix(0.90, 1.08, wide_tone(world.xz));
	} else {
		grain = spread(earth_skin, world.xz / 2.6);
		vec2 g = slope(earth_skin, world.xz / 2.6);
		bump = vec3(g.x, 0.0, g.y);
		color *= mix(0.88, 1.08, wide_tone(world.xz));
	}
	color *= 0.42 + 1.16 * grain;
	if (!OUTPUT_IS_SRGB) {
		color = pow(color, vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	vec3 face = world_normal;
	if (kind != 1) { // le relief perd ses facettes, les falaises gardent les leurs
		face = normalize(mix(face, vec3(0.0, 1.0, 0.0), 0.6));
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(face + bump * bumpy, 0.0)).xyz);
}
