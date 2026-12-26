// Sol : la couleur du relief par sommet, et par-dessus un dessin peint (assets/decor) avec son
// relief. La sorte de sol est dans l'alpha du sommet (ground_style.gd) ; UV.x porte la
// distance au milieu du chemin le plus proche, pour le dessiner ici avec un bord irrégulier.
render_mode specular_disabled;
#include "res://shaders/meadow.gdshaderinc"
uniform sampler2D earth_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stone_skin : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_skin : filter_linear_mipmap_anisotropic, repeat_enable;

// Clarté et chaleur (0 à 1, moyenne 0,5) de la photo, à deux échelles : la répétition ne se
// voit pas.
vec2 spread(sampler2D skin, vec2 p) {
#ifndef FINE
	return texture(skin, p).ra;
#endif
	return texture(skin, p).ra * 0.72 + texture(skin, p.yx * 0.23 + 0.37).ra * 0.28;
}

vec2 slope(sampler2D skin, vec2 p) {
	return texture(skin, p).gb * 2.0 - 1.0;
}

uniform float hue = 1.1;            // part des écarts de couleur de la photo
uniform float lift = 0.0;           // sol éclairci la nuit (ambience.gd)

// Chemins et grandes taches (ground_style.gd).
uniform vec3 road_color = vec3(0.58, 0.43, 0.27);
uniform float road_half = 3.3;
uniform float road_soft = 0.25;
uniform vec2 road_jag = vec2(1.7, 0.7);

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
	vec3 color = base * (1.0 + lift);
	vec2 grain; // clarté, chaleur
	vec3 bump = vec3(0.0); // relief lu dans l'image, dans le monde
	float bumpy = 1.0;
	if (kind == 4) {
		// Le dessin des brins couchés, puis la terre nue par endroits.
		float bare = bare_ground(world.xz);
		vec2 q = world.xz / 3.4;
		grain = mix(vec2(0.5), spread(grass_skin, q), 0.75);
		vec2 g = slope(grass_skin, q);
		color = meadow(color, world.xz);
		vec3 soil = vec3(0.45, 0.36, 0.23) * mix(0.88, 1.08, wide_tone(world.xz));
		float edge = smoothstep(0.35, 0.65, bare + (grain.x - 0.5) * 0.9);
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
	} else if (kind == 2 && COLOR.r > 0.75) { // la neige : presque lisse
		grain = mix(vec2(0.5), spread(earth_skin, world.xz / 7.0), 0.3);
	} else if (kind == 2) {
		grain = spread(stone_skin, world.xz / 3.0);
		vec2 g = slope(stone_skin, world.xz / 3.0);
		bump = vec3(g.x, 0.0, g.y);
		color *= mood * mix(0.90, 1.08, wide_tone(world.xz));
	} else {
		float rough = kind == 0 ? 0.55 : 1.0; // sable : grain plus doux
		grain = mix(vec2(0.5), spread(earth_skin, world.xz / 2.6), rough);
		vec2 g = slope(earth_skin, world.xz / 2.6) * rough;
		bump = vec3(g.x, 0.0, g.y);
		color *= mix(0.88, 1.08, wide_tone(world.xz));
	}
	color *= 0.42 + 1.16 * grain.x;
	float warm = (grain.y - 0.5) * hue;
	color *= vec3(1.0 + warm, 1.0, 1.0 - warm);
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
