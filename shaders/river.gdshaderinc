
// Rivière : sans transparence pour les douves et canaux (river.gdshader). Les vagues et les
// filets d'écume descendent avec le courant (UV : travers et long, en mètres). Près de la mer,
// la couleur rejoint celle de la mer sur le sable, et le dernier bout des rivières (MOUTH,
// river_mouth.gdshader) se fond dans elle.
#include "res://shaders/water_common.gdshaderinc"

uniform vec3 shallow : source_color = vec3(0.34, 0.69, 0.70);
uniform vec3 deep : source_color = vec3(0.075, 0.38, 0.58);
uniform float full_depth = 0.95;
uniform float wave_size = 1.3;
uniform float wave_slope = 0.16;
uniform float wave_tone = 0.4;
uniform float flow_speed = 1.7;
uniform float foam_edge = 0.13;
uniform float streaks = 0.16;
uniform float streak_tone = 0.4;
uniform float rapids = 0.0;
uniform float far_tilt = 0.15;
uniform float foam_jitter = 0.22;
uniform float foam_opacity = 0.75;
uniform vec2 lane_size = vec2(0.75, 3.4);
uniform float steep_streaks = 0.25;
uniform vec3 mouth_shallow : source_color = vec3(0.5, 0.7, 0.6);
uniform vec3 mouth_deep : source_color = vec3(0.1, 0.5, 0.6);
uniform float mouth_depth = 2.8;
uniform vec2 mouth_height = vec2(0.05, 0.9);
uniform float mouth_fade = 0.45;
uniform float source_length = 45.0;
uniform float source_half = 0.5;
uniform float wide_half = 9.0;

varying vec2 flow;
varying float steep;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	flow = UV2;
	steep = COLOR.r;
}

void fragment() {
	bool lost = world.y < 0.0; // sous la mer, qui se dessine elle-même ; jeté seulement à la fin : voir nature_leaf.gdshader
	float bed = ground_at(world.xz);
	float ragged = noise(world.xz * 0.9) * 0.6 + noise(world.xz * 2.7 + 5.0) * 0.4;
#ifndef MOUTH
	// Douves et canaux : un bout qui descendrait sous la mer s'effiloche, sans transparence.
	lost = lost || world.y < mouth_height.y && ragged < smoothstep(0.0, mouth_fade, -bed);
#endif
	// À la source, un mince filet qui s'élargit.
	float grown = smoothstep(0.0, source_length, UV.y);
	lost = lost || abs(UV.x) > mix(source_half, wide_half, grown * grown) + (ragged - 0.5) * 1.2;
	float depth = world.y - bed;
	float far = length(VERTEX);
	float near = 1.0 - smoothstep(detail_near, detail_far, far);
	// Repère du courant, qui défile vers l'aval.
	vec2 q = vec2(UV.x, UV.y - TIME * flow_speed);
	vec2 slope = vec2(0.0);
	float crest = 0.0;
	float twinkle = 0.0;
	if (detail) {
		vec3 w = waves(q * vec2(1.0, 0.65) / wave_size, TIME * 0.6);
		vec2 local = w.xy * vec2(1.0, 0.65) * wave_slope * (1.0 + steep) * mix(far_tilt, 1.0, near);
		vec2 along = normalize(flow + vec2(0.00001));
		slope = vec2(-along.y, along.x) * local.x + along * local.y;
		crest = (w.z - 0.5) * near;
		twinkle = w.z;
	}
	float mouth = 1.0 - smoothstep(mouth_height.x, mouth_height.y, world.y);
	vec3 color = mix(mix(shallow, deep, smoothstep(0.08, full_depth, depth)),
			mix(mouth_shallow, mouth_deep, smoothstep(0.1, mouth_depth, depth)), mouth);
	color *= 1.0 + crest * wave_tone;

	// Filets d'écume étirés dans le courant, plus nombreux en eau vive.
	float strand = noise(q / lane_size + 17.0) * 0.6 + noise(q / lane_size * vec2(2.3, 1.4) + 3.0) * 0.4;
	float line = smoothstep(0.0, 0.16, strand - 1.0 + streaks + steep * steep_streaks) * (1.0 - mouth);
	line *= detail ? smoothstep(0.30, 0.75, lace(q * vec2(1.0, 0.5), TIME)) : 0.5;
	vec3 froth = mix(foam_color, foam_night, night);
	color = mix(color, froth, line * streak_tone * near);

	float bits = detail ? mix(0.5, lace(q, TIME), near) : 0.5;
	float foam = 1.0 - smoothstep(foam_edge * 0.5, foam_edge * 1.6, depth + (bits - 0.5) * foam_jitter);
	foam = max(foam, smoothstep(1.0 - steep * rapids, 1.15 - steep * rapids, bits));
	if (detail && rain > 0.0 && far < ripple_range) {
		foam = max(foam, ripples(world.xz, TIME) * rain_ripple * (1.0 - far / ripple_range));
	}

	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	vec3 seen = normalize(CAMERA_POSITION_WORLD - world);
	vec4 sky_part = mirror(seen, n, twinkle);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = mix(color * (1.0 - sky_part.w), froth, foam * foam_opacity);
	EMISSION = sky_part.xyz * (1.0 - foam);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
#ifdef MOUTH
	// Au-dessus de la mer, la rivière s'efface à mesure qu'elle descend vers son niveau : la mer
	// prend le relais sans arête, et le sable ne paraît pas entre les deux.
	float under = smoothstep(0.0, mouth_fade, -bed); // le sable sec reste couvert
	ALPHA = 1.0 - under * (1.0 - smoothstep(0.02, mouth_height.y, world.y));
#endif
	if (lost) {
		discard;
	}
}
