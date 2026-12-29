shader_type spatial;
// Flamme des attaques (zone_things.gd) et traînée de la météorite (meteor_view.gd) : un pan
// debout sur l'axe Y de son exemplaire, tourné vers la caméra, où des langues de bruit montent,
// se déchirent et finissent en fumée et en étincelles. Maille : flame_card.gd,
// UV.x en travers, UV.y du pied (0) à la pointe (1).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled,
		world_vertex_coords;

uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable; // « bruit » (decor.gd)
uniform vec3 core : source_color = vec3(1.0, 0.86, 0.34); // près du pied
uniform vec3 tip : source_color = vec3(1.0, 0.3, 0.04);   // vers la pointe
uniform float smoke = 0.0;  // 1 : un feu chaud, coiffé de fumée
uniform float seed = 0.0;
uniform float cover = 1.0;  // opacité de l'ensemble

varying float own; // le dessin propre à cet exemplaire

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 up = MODEL_MATRIX[1].xyz;
	float tall = length(up);
	up /= max(tall, 0.0001);
	float wide = length(MODEL_MATRIX[0].xyz);
	vec3 to = CAMERA_POSITION_WORLD - o;
	vec3 right = cross(up, to);
	if (dot(right, right) < 0.0001) {
		right = cross(up, vec3(1.0, 0.0, 0.0));
	}
	own = fract(float(INSTANCE_ID) * 0.618 + seed);
	VERTEX = o + normalize(right) * (UV.x - 0.5) * wide + up * UV.y * tall;
}

void fragment() {
	float x = (UV.x - 0.5) * 2.0;
	float y = UV.y;
	// Étiré vers le haut, lu dans des niveaux flous : des langues, pas du grain.
	vec2 at = vec2(x * 0.17 + own * 7.0, y * 0.22);
	float n1 = textureLod(noise_map, at + vec2(0.0, -TIME * 0.42), 2.6).r;
	float n2 = textureLod(noise_map, at * 2.1 + vec2(0.37, -TIME * 0.95), 2.0).r;
	float n = clamp((n1 * 0.62 + n2 * 0.38 - 0.22) * 1.9, 0.0, 1.0);
	// Les langues ondulent et se déchirent de plus en plus vers la pointe.
	float xx = x + (n - 0.5) * 1.5 * y + 0.16 * sin(TIME * 3.3 + own * 40.0 + y * 4.5) * y;
	float wide = 0.82 * pow(max(1.0 - y * (1.08 + (0.5 - n2) * 0.7), 0.0), 0.62) * smoothstep(-0.01, 0.20, y);
	float body = clamp((wide - abs(xx)) / max(wide, 0.05), 0.0, 1.0) * step(0.001, wide);
	float heat = clamp(body * 1.15 + (n - 0.55) * 1.25 * step(0.001, body) - y * 0.22, 0.0, 1.0);
	vec3 c = mix(tip * vec3(0.55, 0.22, 0.2), tip, smoothstep(0.08, 0.52, heat));
	c = mix(c, core, smoothstep(0.48, 0.90, heat));
	c = mix(c, mix(core, vec3(1.0), 0.45), smoothstep(0.82, 1.0, heat) * (1.0 - y));
	float fire = smoothstep(0.02, 0.62, heat);
	// Des volutes sombres au-dessus des langues.
	float puff = smoke * smoothstep(0.42, 0.72, y) * (1.0 - smoothstep(0.82, 1.0, y))
			* smoothstep(0.35, 0.8, textureLod(noise_map, at * 1.6 + vec2(0.71, -TIME * 0.3), 3.0).r)
			* (1.0 - smoothstep(0.35, 0.85, abs(x + (n - 0.5) * 0.6))) * (1.0 - fire);
	// Des étincelles qui s'envolent.
	vec2 g = vec2(x * 6.0 + sin(y * 5.0 + own * 20.0) * 0.6, y * 9.0 - TIME * 3.2);
	vec2 cell = floor(g);
	float pick = fract(sin(dot(cell, vec2(127.1, 311.7)) + own * 91.0) * 43758.5453);
	float spark = step(0.90, pick) * (1.0 - smoothstep(0.04, 0.22, length(fract(g) - vec2(0.5))))
			* smoothstep(0.25, 0.6, y) * (1.0 - smoothstep(0.75, 1.0, y)) * (1.0 - smoothstep(0.45, 0.9, abs(x)));
	// Prémultiplié : la flamme éclaire ce qui est derrière plus qu'elle ne le cache.
	vec3 lit = c * fire * 1.05 + vec3(0.09, 0.07, 0.06) * puff * 0.55 + mix(core, vec3(1.0), 0.3) * spark * 1.4;
	ALBEDO = lit * cover;
	ALPHA = clamp(fire * 0.92 + puff * 0.55, 0.0, 1.0) * cover;
}
