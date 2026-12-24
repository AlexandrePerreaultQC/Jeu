shader_type spatial;
render_mode cull_disabled, specular_disabled;

// Rivière : opaque pour éviter les superpositions visibles dans les virages. Les facettes et
// les filets d'écume descendent avec le courant (UV : travers et long, en mètres).
#include "res://shaders/water_common.gdshaderinc"

uniform vec3 shallow : source_color = vec3(0.34, 0.69, 0.70);
uniform vec3 deep : source_color = vec3(0.075, 0.38, 0.58);
uniform float full_depth = 0.95;
uniform float facet_size = 1.7;
uniform float wave_height = 0.075;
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
uniform float wobble = 0.4;

varying vec2 flow;
varying float steep;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	flow = UV2;
	steep = COLOR.r;
}

void fragment() {
	float depth = world.y - ground_at(world.xz);
	float far = length(VERTEX);
	float near = 1.0 - smoothstep(detail_near, detail_far, far);
	// Repère du courant, qui défile vers l'aval.
	vec2 q = vec2(UV.x, UV.y - TIME * flow_speed);
	vec2 slope = vec2(0.0);
	float crest = 0.0;
	float twinkle = 0.0;
	if (detail) {
		vec2 centre;
		vec4 f = facet(q + vec2(sin(q.y * 0.7), sin(q.x * 0.9)) * wobble, facet_size, TIME * 0.6, centre);
		vec2 local = f.xy * wave_height * facet_size * mix(far_tilt, 1.0, near);
		vec2 along = normalize(flow + vec2(0.00001));
		slope = vec2(-along.y, along.x) * local.x + along * local.y;
		crest = (f.z + (f.w - 0.5) * 0.5) * near;
		twinkle = fract(f.w * 7.0 + f.z * 0.8 + TIME * 0.2);
	}
	vec3 color = mix(shallow, deep, smoothstep(0.08, full_depth, depth));
	color *= 1.0 + crest * wave_tone;

	// Filets d'écume étirés dans le courant, plus nombreux en eau vive.
	vec2 lane = q / lane_size;
	lane.y += hash(vec2(floor(lane.x), 7.0));
	vec2 id = floor(lane);
	vec2 inside = fract(lane) - 0.5;
	float line = step(hash(id), streaks + steep * steep_streaks)
			* step(abs(inside.x + (hash(id + 5.0) - 0.5) * 0.4) * 3.5 + abs(inside.y) * 1.25, 0.6);
	vec3 froth = mix(foam_color, foam_night, night);
	color = mix(color, froth, line * streak_tone * near);

	float bits = shard(q, TIME) * near + 0.5 * (1.0 - near);
	float foam = step(depth + (bits - 0.5) * foam_jitter, foam_edge);
	foam = max(foam, step(1.0 - steep * rapids, bits) * step(0.0001, steep * rapids));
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
}
