shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Le feu autour de la météorite (meteor_view.gd) : des jupes de flammes qui partent de ses flancs et se tordent vers la queue.
// UV : x le tour, y de la roche (0) à la pointe (1).

uniform sampler2D flames : source_color, filter_linear_mipmap, repeat_enable;
uniform float bright = 1.35;
uniform float strength = 0.95;
uniform float flow = 0.05;   // tours d'image par seconde
uniform float lash = 0.10;   // de combien les pointes s'allongent et se tordent

void fragment() {
	float tip = UV.y * UV.y;
	vec2 at = UV;
	at.x += TIME * flow + lash * tip * sin(UV.y * 9.0 - TIME * 11.0 + UV.x * 12.6);
	at.y *= 1.0 + lash * sin(TIME * 7.0 + UV.x * 25.1) * UV.y;
	vec4 c = texture(flames, clamp(at, vec2(-1000.0, 0.01), vec2(1000.0, 0.99)));
	ALBEDO = c.rgb * bright;
	ALPHA = c.a * strength;
}
