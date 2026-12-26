shader_type spatial;
// Essai de style : rayons de soleil entre les arbres. Un seul carré devant la caméra ; chaque
// point cherche, vers le soleil, combien de ciel est dégagé.
render_mode unshaded, blend_add, depth_draw_never, depth_test_disabled, fog_disabled, cull_disabled, shadows_disabled;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 sun_way = vec3(0.0, 0.5, 1.0); // vers le soleil, dans le monde
uniform vec3 color : source_color = vec3(1.0, 0.80, 0.50);
uniform float strength = 0.55;
uniform float reach = 0.85;
const int STEPS = 28;
varying flat vec3 sun_at; // position du soleil à l'écran, z : devant ou non
void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
	vec4 p = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(normalize(sun_way), 0.0));
	sun_at = vec3(p.xy / max(p.w, 0.001) * 0.5 + 0.5, p.w);
}
void fragment() {
	float away = length((SCREEN_UV - sun_at.xy) * vec2(VIEWPORT_SIZE.x / VIEWPORT_SIZE.y, 1.0));
	float light = 0.0;
	if (sun_at.z > 0.0) {
		vec2 stride = (sun_at.xy - SCREEN_UV) * reach / float(STEPS);
		float jitter = fract(sin(dot(floor(FRAGCOORD.xy), vec2(12.9898, 78.233))) * 43758.5453);
		vec2 p = SCREEN_UV + stride * jitter;
		float left = 1.0;
		for (int k = 0; k < STEPS; k++) {
			float d = texture(depth_map, clamp(p, vec2(0.001), vec2(0.999))).r;
			light += (d <= 0.00002 ? 1.0 : 0.0) * left;
			left *= 0.965;
			p += stride;
		}
		light /= float(STEPS) * 0.62;
	}
	ALBEDO = color * light * strength * exp(-away * 1.5) * smoothstep(0.0, 0.25, sun_at.z);
}
