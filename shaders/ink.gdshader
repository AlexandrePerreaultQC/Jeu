shader_type spatial;
// Trait d'encre du dessin animé : là où la profondeur casse net. Un quadrilatère devant tout.
render_mode unshaded, fog_disabled, shadows_disabled, depth_test_disabled, depth_draw_never, cull_disabled;

uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 ink : source_color = vec4(0.07, 0.05, 0.10, 1.0);
uniform float width = 1.4;   // pixels, pour une image de 720 lignes
uniform float bite = 0.05;   // cassure, en part de la distance, à partir de laquelle on trace
uniform float reach = 260.0; // au-delà, plus de trait

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

float far_at(vec2 uv, mat4 inv) {
	float depth = texture(depth_texture, uv).r;
	vec4 view = inv * vec4(vec3(uv, depth) * 2.0 - 1.0, 1.0);
	return min(-view.z / view.w, 9000.0);
}

// Hauteur, dans le monde, du point dessiné à cet endroit de l'image.
float height_at(vec2 uv, mat4 inv, mat4 to_world) {
	vec4 view = inv * vec4(vec3(uv, texture(depth_texture, uv).r) * 2.0 - 1.0, 1.0);
	return (to_world * vec4(view.xyz / view.w, 1.0)).y;
}

void fragment() {
	vec2 step_uv = width * (VIEWPORT_SIZE.y / 720.0) / VIEWPORT_SIZE;
	float mid = far_at(SCREEN_UV, INV_PROJECTION_MATRIX);
	float l = far_at(SCREEN_UV - vec2(step_uv.x, 0.0), INV_PROJECTION_MATRIX);
	float r = far_at(SCREEN_UV + vec2(step_uv.x, 0.0), INV_PROJECTION_MATRIX);
	float u = far_at(SCREEN_UV - vec2(0.0, step_uv.y), INV_PROJECTION_MATRIX);
	float d = far_at(SCREEN_UV + vec2(0.0, step_uv.y), INV_PROJECTION_MATRIX);
	// En inverse de la distance, un plan reste plat : seules les vraies cassures ressortent.
	float bend = max(abs(1.0 / l + 1.0 / r - 2.0 / mid), abs(1.0 / u + 1.0 / d - 2.0 / mid)) * mid;
	float near = min(mid, min(min(l, r), min(u, d)));
	// Sous l'eau, le bord du fond marin n'a pas de trait : la mer le cache.
	vec2 at = near == mid ? SCREEN_UV : near == l ? SCREEN_UV - vec2(step_uv.x, 0.0) : near == r ? SCREEN_UV + vec2(step_uv.x, 0.0)
			: near == u ? SCREEN_UV - vec2(0.0, step_uv.y) : SCREEN_UV + vec2(0.0, step_uv.y);
	float dry = smoothstep(-0.6, -0.2, height_at(at, INV_PROJECTION_MATRIX, INV_VIEW_MATRIX));
	ALBEDO = ink.rgb;
	ALPHA = ink.a * dry * smoothstep(bite, bite * 2.0, bend) * (1.0 - smoothstep(reach * 0.35, reach, near));
}
