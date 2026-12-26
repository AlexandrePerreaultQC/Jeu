shader_type spatial;
#define FINE
// Sol : une couleur unie par facette du relief, puis de petites facettes dessinées ici
// (un maillage en triangles d'environ un mètre) pour donner l'échelle sans géométrie en
// plus. La sorte de sol est dans l'alpha du sommet (ground_style.gd) ; UV.x porte la
// distance au milieu du chemin le plus proche, pour le dessiner ici avec un bord irrégulier.
render_mode specular_disabled;
uniform sampler2D grass_skin : filter_nearest_mipmap, repeat_enable;
uniform sampler2D earth_skin : filter_nearest_mipmap, repeat_enable;
uniform sampler2D rock_skin : filter_nearest_mipmap, repeat_enable;
uniform vec3 mood = vec3(0.86, 0.88, 0.70);

float spread(sampler2D skin, vec2 p) { // deux échelles : la répétition ne se voit pas
	return texture(skin, p).r * 0.72 + texture(skin, p.yx * 0.23 + 0.37).r * 0.28;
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

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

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
	float wide = noise(world.xz * 0.055) * 0.6 + noise(world.xz * 0.23) * 0.4;
	float grain;
	if (kind == 4) {
		// Herbe : plaques d'herbe sèche et de terre nue qui affleurent.
		grain = spread(grass_skin, world.xz / 3.0);
		color *= mix(vec3(1.0), vec3(1.14, 1.02, 0.72), smoothstep(0.40, 0.70, wide) * 0.75);
		float bare = smoothstep(0.60, 0.66, noise(world.xz * 0.31 + 11.0) * 0.6 + noise(world.xz * 1.9) * 0.28 + texture(earth_skin, world.xz / 5.0).r * 0.24);
		color = mix(color, vec3(0.42, 0.33, 0.20), bare * 0.75);
		grain = mix(grain, spread(earth_skin, world.xz / 3.0), bare);
	} else if (kind == 1) {
		vec3 w = pow(abs(world_normal), vec3(4.0));
		w /= w.x + w.y + w.z;
		grain = spread(rock_skin, world.zy / 6.0) * w.x + spread(rock_skin, world.xz / 6.0) * w.y + spread(rock_skin, world.xy / 6.0) * w.z;
	} else if (kind == 2) {
		grain = spread(rock_skin, world.xz / 3.6);
	} else {
		grain = spread(earth_skin, world.xz / 3.4);
	}
	color *= mood * (0.40 + 1.20 * grain) * mix(0.84, 1.12, wide);
	color = mix(vec3(dot(color, vec3(0.3, 0.59, 0.11))), color, 0.86);
	if (!OUTPUT_IS_SRGB) {
		color = pow(color, vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	if (kind != 1) { // le relief perd ses facettes, les falaises gardent les leurs
		NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.7));
	}
}
