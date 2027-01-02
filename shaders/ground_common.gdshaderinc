// Sol : la couleur du relief par sommet, et par-dessus un dessin peint (assets/decor) avec son
// relief. CUSTOM0 dit la part de chaque matière (ground_style.gd, LAYERS) ; UV.x porte la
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
uniform float wet = 0.0;            // sol mouillé par la pluie : assombri, flaques (ambience.gd)

// Chemins, falaises et neige (ground_style.gd).
uniform vec3 road_color = vec3(0.58, 0.43, 0.27);
uniform float road_half = 3.3;
uniform float road_soft = 0.25;
uniform vec2 road_jag = vec2(1.7, 0.7);
uniform vec3 rock_color = vec3(0.50, 0.44, 0.39);
uniform vec3 snow_color = vec3(0.77, 0.81, 0.87);
uniform vec2 rock_up = vec2(0.72, 0.82);
uniform vec2 rock_height = vec2(78.0, 96.0);
uniform vec2 snow_height = vec2(94.0, 108.0);
uniform vec2 relief_seen = vec2(12.0, 60.0); // le relief de la roche s'efface entre ces distances (m)
uniform vec2 snow_up = vec2(0.50, 0.64);
// Plus haut que snow_height, elle tient aussi sur les pentes : (hauteur où cela commence, hauteur pleine, pente gagnée).
// Sans cela, une crête raide n'en gardait qu'un losange par sommet, qui semblait flotter dans la brume.
uniform float snow_shade = 0.3; // part de l'ombre des pentes que garde la neige
uniform vec3 snow_cap = vec3(100.0, 118.0, 0.34);

varying vec3 world;
varying vec3 world_normal;
varying vec4 layer; // sable, terre, pavés, roche
varying float bare_wall; // 1 : falaise ou neige

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	layer = CUSTOM0;
}

// Une matière du sol : sa couleur, sa pente dans le monde.
struct Soil {
	vec3 color;
	vec3 bump;
};

// La couleur sous la clarté et la chaleur (grain) de la photo.
vec3 printed(vec3 color, vec2 grain) {
	float warm = (grain.y - 0.5) * hue;
	return color * (0.42 + 1.16 * grain.x) * vec3(1.0 + warm, 1.0, 1.0 - warm);
}

Soil flat_soil(sampler2D skin, vec2 q, vec3 color, float rough) {
	vec2 g = slope(skin, q) * rough;
	return Soil(printed(color, mix(vec2(0.5), spread(skin, q), rough)), vec3(g.x, 0.0, g.y));
}

// « near » : 1 de près, 0 au loin, où le relief de la photo ne ferait que des carrés.
Soil cliff(vec3 color, vec3 up, float ragged, float near) {
	vec3 w = pow(abs(up), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec2 a = vec2(world.z, -world.y) / 6.5;
	vec2 b = world.xz / 6.5;
	vec2 c = vec2(world.x, -world.y) / 6.5;
	vec2 grain = vec2(0.0);
	vec3 bump = vec3(0.0);
	if (w.x > 0.02) {
		grain += spread(rock_skin, a) * w.x;
		vec2 g = slope(rock_skin, a) * w.x;
		bump += vec3(0.0, -g.y, g.x);
	}
	if (w.y > 0.02) {
		grain += spread(rock_skin, b) * w.y;
		vec2 g = slope(rock_skin, b) * w.y;
		bump += vec3(g.x, 0.0, g.y);
	}
	if (w.z > 0.02) {
		grain += spread(rock_skin, c) * w.z;
		vec2 g = slope(rock_skin, c) * w.z;
		bump += vec3(g.x, -g.y, 0.0);
	}
	color *= mood * mix(0.84, 1.12, wide_tone(world.xz + world.y));
	// Couches de roche : des bandes penchées, par endroits seulement, plus sombres ou plus chaudes.
	float side = world.x * 0.8 + world.z * 0.6;
	float level = world.y + side * 0.11 + noise(vec2(side * 0.035, world.y * 0.03)) * 14.0
			+ (noise(vec2(side * 0.13, world.y * 0.16)) - 0.5) * 7.0;
	float shown = smoothstep(0.45, 0.85, noise(vec2(side * 0.028 + 5.0, world.y * 0.045))) * (1.0 - w.y);
	float band = noise(vec2(level * 0.30, side * 0.02));
	float thin = noise(vec2(level * 1.1 + ragged * 1.6, side * 0.05 + 9.0));
	float tone = mix(0.5, band * 0.65 + thin * 0.35, 0.35 + 0.65 * shown);
	color *= mix(vec3(0.80, 0.81, 0.85), vec3(1.13, 1.09, 1.03), smoothstep(0.2, 0.8, tone));
	bump.y += (thin - 0.5) * 0.45 * shown;
#ifdef FINE
	// De près, le grain fin que la photo étirée n'a plus.
	vec2 close = w.x > w.z ? a : c;
	grain = mix(grain, texture(rock_skin, (w.y > 0.5 ? b : close) * 4.3).ra, 0.3);
#endif
	return Soil(printed(color, grain), bump * mix(0.25, 1.5, near));
}

// Part d'une matière, au bord déchiré par le bruit ; franche au cœur de chaque zone.
float torn(float part, float ragged) {
	return smoothstep(0.38, 0.62, part + (ragged - 0.5) * 2.6 * part * (1.0 - part));
}

void fragment() {
	vec3 base = COLOR.rgb * (1.0 + lift);
	vec3 up = normalize(world_normal);
	float ragged = noise(world.xz * 0.37) * 0.6 + noise(world.xz * 1.6) * 0.4;
	float sand = torn(layer.x, ragged);
	float dirt = torn(layer.y, ragged);
	float paving = torn(layer.z, ragged);
	float den = torn(layer.w, ragged);
	float natural = (1.0 - sand) * (1.0 - dirt) * (1.0 - paving) * (1.0 - den);
	float steep = 1.0 - smoothstep(rock_up.x, rock_up.y, up.y + (ragged - 0.5) * 0.22);
	float high = world.y + (wide_tone(world.xz) - 0.5) * 30.0 + (ragged - 0.5) * 9.0;
	float rocky = max(steep, smoothstep(rock_height.x, rock_height.y, high)) * natural;
	float held = snow_cap.z * smoothstep(snow_cap.x, snow_cap.y, high);
	float snowy = smoothstep(snow_height.x, snow_height.y, high)
			* smoothstep(snow_up.x - held, snow_up.y - held, up.y + (ragged - 0.5) * 0.25) * natural;
	float away = UV.x + (noise(world.xz * 0.37) - 0.5) * road_jag.x + (noise(world.xz * 1.6) - 0.5) * road_jag.y;
	float road = 1.0 - smoothstep(road_half - road_soft, road_half + road_soft, away);
	// Le chemin s'use au bord, et passe par-dessus le reste.
	base = mix(base, road_color, (1.0 - smoothstep(road_half, road_half + 1.2, away)) * 0.3 * (1.0 - road));

	Soil soil = Soil(vec3(0.0), vec3(0.0));
	if (natural > 0.01 && rocky < 0.99 && road < 0.99) {
		// Le dessin des brins couchés, puis la terre nue par endroits.
		float bare = bare_ground(world.xz);
		vec2 q = world.xz / 3.4;
		vec2 grain = mix(vec2(0.5), spread(grass_skin, q), 0.75);
		vec2 g = slope(grass_skin, q);
		vec3 color = meadow(base, world.xz);
		float edge = smoothstep(0.35, 0.65, bare + (grain.x - 0.5) * 0.9);
		if (edge > 0.01) {
			color = mix(color, vec3(0.45, 0.36, 0.23) * mix(0.88, 1.08, wide_tone(world.xz)), edge * 0.85);
			grain = mix(grain, spread(earth_skin, world.xz / 2.6), edge);
			g = mix(g, slope(earth_skin, world.xz / 2.6), edge);
		}
		soil = Soil(printed(color, grain), vec3(g.x, 0.0, g.y));
	}
	float stone = max(rocky, den);
	if (stone > 0.01 && road < 0.99) {
		vec3 color = mix(rock_color * (1.0 + lift), base, den);
		// Mousse et herbe rase sur les replats de la roche.
		float moss = smoothstep(0.62, 0.86, up.y + (ragged - 0.5) * 0.7) * (1.0 - den)
				* (1.0 - smoothstep(rock_height.x, rock_height.y, high)) * 0.55;
		color = mix(color, meadow(base, world.xz), moss);
		Soil rock = cliff(color, up, ragged, 1.0 - smoothstep(relief_seen.x, relief_seen.y, length(VERTEX)));
		soil.color = mix(soil.color, rock.color, stone);
		soil.bump = mix(soil.bump, rock.bump, stone);
	}
	if (snowy > 0.01) {
		// Neige : congères douces, bleutées dans les creux.
		Soil snow = flat_soil(earth_skin, world.xz / 9.0, snow_color * (1.0 + lift), 0.35);
		float drift = noise(world.xz * vec2(0.45, 0.16) + ragged * 0.6);
		snow.color *= mix(vec3(0.84, 0.91, 1.02), vec3(1.05, 1.04, 1.0), smoothstep(0.25, 0.75, drift));
		snow.bump += vec3(drift - 0.5, 0.0, (drift - 0.5) * 0.5) * 0.7;
		soil.color = mix(soil.color, snow.color, snowy);
		soil.bump = mix(soil.bump, snow.bump, snowy);
	}
	float loose = max(max(sand, dirt), road);
	if (loose > 0.01) {
		vec3 earth = mix(base, road_color * (1.0 + lift) * (1.0 + 0.07 * (1.0 - smoothstep(0.3, 2.2, away))), road);
		// Sable : grain plus doux.
		Soil ground = flat_soil(earth_skin, world.xz / 2.6, earth * mix(0.88, 1.08, wide_tone(world.xz)),
				mix(1.0, 0.55, sand * (1.0 - road)));
		soil.color = mix(soil.color, ground.color, loose);
		soil.bump = mix(soil.bump, ground.bump, loose);
	}
	float tiled = paving * (1.0 - road);
	if (tiled > 0.01) {
		Soil slab = flat_soil(stone_skin, world.xz / 3.0, base * mood * mix(0.90, 1.08, wide_tone(world.xz)), 1.0);
		soil.color = mix(soil.color, slab.color, tiled);
		soil.bump = mix(soil.bump, slab.bump, tiled);
	}
	vec3 color = soil.color;
	if (wet > 0.001) {
		// Sol trempé : plus sombre et un peu plus froid ; des flaques sur le plat.
		float flat_ground = smoothstep(0.985, 0.998, up.y) * (1.0 - stone);
		float puddle = smoothstep(0.60, 0.72, noise(world.xz * 0.21)) * flat_ground * wet;
		color *= mix(vec3(1.0), vec3(0.70, 0.73, 0.78), wet);
		color = mix(color, vec3(0.30, 0.36, 0.44) * (1.0 + lift), puddle * 0.55);
	}
	if (!OUTPUT_IS_SRGB) {
		color = pow(max(color, vec3(0.0)), vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	// Les prés gardent peu l'ombre des pentes ; les falaises la montrent toute.
	// La neige renvoie la lumière de partout : à l'ombre de la pente, elle ne se confond pas avec la brume.
	bare_wall = mix(stone, snow_shade, snowy);
	vec3 face = normalize(mix(mix(up, vec3(0.0, 1.0, 0.0), 0.6), up, bare_wall));
	NORMAL = normalize((VIEW_MATRIX * vec4(face + soil.bump, 0.0)).xyz);
}

// Une paroi rasée par le soleil se couvrirait de carrés sombres (les points de la carte
// d'ombre) : sa lumière s'éteint en douceur avant d'en arriver là.
void light() {
	float facing = dot(normalize((VIEW_MATRIX * vec4(world_normal, 0.0)).xyz), LIGHT);
	float open = mix(1.0, smoothstep(0.05, 0.40, facing), bare_wall);
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * open * ATTENUATION * LIGHT_COLOR / PI;
}
