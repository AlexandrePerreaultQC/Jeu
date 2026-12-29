shader_type spatial;
// Ce que le vent de la montée balaie au ras du sentier : une nappe qui coule vers le bas, plus épaisse quand la
// rafale passe, et qui laisse nu l'abri de chaque colonne. UV : (mètres descendus, écart au milieu).
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

#include "res://shaders/dragon_wind.gdshaderinc"

uniform vec4 tone : source_color = vec4(0.9, 0.95, 1.0, 0.8);
uniform float light = 1.0;
uniform float glow = 0.0;
uniform float pace = 24.0;     // m/s
uniform float half_way = 7.6;

varying float blowing;
varying float head;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1130));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 7.0 + p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0)), f.x), f.y);
}

void vertex() {
	blowing = strength(UV.x);
	float rank;
	float now = gust(UV.x, rank) - rise;
	head = smoothstep(-0.25, 0.05, now) * (1.0 - smoothstep(0.1, 0.7, now)) * ends(UV.x);
}

void fragment() {
	float s = UV.x;
	float across = UV.y;
	// Des filets longs dans le sens du vent, qui ondulent et se croisent.
	float bend = 0.9 * sin(s * 0.23 + clock * 0.8) + 0.5 * sin(s * 0.61 - clock * 1.7);
	float run = mod(clock * pace, 4096.0);
	float fine = noise(vec2((across + bend) * 1.9, (s - run) * 0.21));
	float broad = noise(vec2((across - bend * 0.6) * 0.7 + 17.0, (s - run * 0.82) * 0.09));
	float slow = noise(vec2(across * 1.1 + 5.0, (s - mod(clock * 1.6, 4096.0)) * 0.25));
	float veil = smoothstep(0.42, 0.95, fine * 0.62 + broad * 0.52) * smoothstep(0.15, 0.9, blowing);
	veil += head * smoothstep(0.25, 0.8, broad * 0.6 + fine * 0.5) * 0.8;
	veil += smoothstep(0.62, 0.95, slow) * 0.18 * ends(s);
	float edge = 1.0 - smoothstep(half_way - 1.6, half_way, abs(across));
	ALBEDO = tone.rgb * mix(light, 1.0, glow);
	ALPHA = clamp(veil, 0.0, 1.0) * tone.a * edge * open_to(s, across);
}
