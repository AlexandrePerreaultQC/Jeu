shader_type spatial;
render_mode cull_back, specular_disabled;

// Mer : couleur et transparence selon la profondeur, vagues, écume et rouleaux au rivage.
// La surface reste plate (le niveau du jeu) : la houle n'est que dans l'éclairage.
#include "res://shaders/water_common.gdshaderinc"

uniform vec3 shallow : source_color = vec3(0.36, 0.83, 0.76);
uniform vec3 middle : source_color = vec3(0.10, 0.54, 0.69);
uniform vec3 deep : source_color = vec3(0.045, 0.23, 0.43);
uniform float middle_depth = 2.8;
uniform float deep_depth = 11.0;
uniform float wave_size = 2.6;
uniform float wave_slope = 0.16;
uniform float wave_tone = 0.3;
uniform float wave_speed = 1.0;
uniform float foam_edge = 0.26;
uniform float surf_depth = 1.7;
uniform float surf_gap = 0.85;
uniform float surf_speed = 0.2;
uniform float far_tilt = 0.12;
uniform float patch_tone = 0.07;
uniform float foam_jitter = 0.2;
uniform float foam_breathe = 0.07;
uniform float roll_width = 0.2;
uniform float roll_strength = 0.85;
uniform float alpha_near = 0.55;
uniform float alpha_deep = 0.97;
uniform float alpha_depth = 10.0;
uniform float foam_alpha = 0.92;
uniform float depth_step = 840000.0;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float depth = -ground_at(world.xz);
	float far = length(VERTEX);
	float near = 1.0 - smoothstep(detail_near, detail_far, far);
	float t = TIME * wave_speed;
	vec2 slope = vec2(0.0);
	float crest = 0.0;
	float twinkle = 0.0;
	// Plus petites qu'un pixel, vagues et dentelle clignoteraient d'une image à l'autre : elles
	// se fondent en une teinte unie avant d'en arriver là.
	float pixel = length(fwidth(world.xz));
	float fine = 1.0 - smoothstep(0.2, 0.7, pixel / wave_size);
	float fine_foam = 1.0 - smoothstep(0.3, 1.0, pixel / foam_cell);
	if (detail) {
		vec3 w = waves(world.xz / wave_size, t);
		vec3 wide = waves(world.xz / (wave_size * 6.0) + 9.0, t * 0.5);
		slope = (w.xy * fine + wide.xy * 0.7) * wave_slope * mix(far_tilt, 1.0, near);
		crest = ((w.z - 0.5) * fine + (wide.z - 0.5) * 0.8) * near;
		twinkle = w.z * fine;
	}
	vec3 color = mix(shallow, middle, smoothstep(0.1, middle_depth, depth));
	color = mix(color, deep, smoothstep(middle_depth, deep_depth, depth));
	// Grandes plaques de houle, lisibles de loin.
	float patches = sin(world.x * 0.031 + sin(world.z * 0.023) * 2.0 + TIME * 0.11)
			* sin(world.z * 0.041 - TIME * 0.09);
	color *= 1.0 + crest * wave_tone + patches * patch_tone;

	// Écume : un liseré qui respire, puis des rouleaux cassés qui viennent vers la plage.
	float foam = 0.0;
	if (depth < surf_depth) {
		float breathe = sin(TIME * 1.1 + world.x * 0.17 + world.z * 0.13);
		float bits = detail ? mix(0.5, lace(world.xz, TIME), near * fine_foam) : 0.5;
		float edge = depth + (bits - 0.5) * foam_jitter - breathe * foam_breathe;
		foam = 1.0 - smoothstep(foam_edge * 0.6, foam_edge * 1.2, edge);
		// Un rouleau : front net côté plage, traîne en dentelle derrière lui.
		float wave = fract(depth / surf_gap + TIME * surf_speed
				+ sin(world.x * 0.061) * 0.35 + sin(world.z * 0.047) * 0.35 + (bits - 0.5) * 0.12);
		float roll = smoothstep(0.0, 0.03, wave) * (1.0 - smoothstep(roll_width * 0.35, roll_width, wave))
				* smoothstep(0.25 + wave * 1.4, 0.45 + wave * 1.4, bits)
				* (1.0 - smoothstep(surf_depth * 0.45, surf_depth, depth));
		foam = max(foam, roll * roll_strength);
	}
	if (detail && rain > 0.0 && far < ripple_range) {
		foam = max(foam, ripples(world.xz, TIME) * rain_ripple * (1.0 - far / ripple_range));
	}

	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	vec3 seen = normalize(CAMERA_POSITION_WORLD - world);
	vec4 sky_part = mirror(seen, n, twinkle);
	// Au loin, le tampon de profondeur ne sépare plus la mer du sable presque à fleur : ces
	// points-là sont laissés au sable, sinon le rivage scintille entre les deux.
	float unsure = far * far * max(seen.y, 0.0) / depth_step;
	float shore = smoothstep(0.0, unsure * 2.0 + 0.0001, depth);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = mix(color * (1.0 - sky_part.w), mix(foam_color, foam_night, night), foam);
	EMISSION = sky_part.xyz * (1.0 - foam);
	// Même transparence qu'avant selon la profondeur : un nageur se voit autant.
	ALPHA = max(mix(alpha_near, alpha_deep, clamp(depth / alpha_depth, 0.0, 1.0)), foam * foam_alpha) * shore;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
