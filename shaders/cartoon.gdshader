shader_type canvas_item;
// La peinture du dessin animé : aplats de lumière, couleurs franches, bandes noires et iris.

uniform sampler2D screen_texture : hint_screen_texture, repeat_disable, filter_linear;
uniform float bands = 6.0;      // paliers de lumière
uniform float softness = 0.18;  // fondu entre deux paliers
uniform float saturation = 1.35;
uniform float bars = 0.085;     // hauteur de chaque bande noire
uniform float iris = 1.0;       // 1 : ouvert ; 0 : tout noir
uniform vec2 iris_at = vec2(0.5, 0.5);

void fragment() {
	vec3 c = texture(screen_texture, SCREEN_UV).rgb;
	float light = max(max(c.r, c.g), c.b);
	float level = light * bands;
	float flat_light = (floor(level) + smoothstep(0.5 - softness, 0.5 + softness, fract(level))) / bands;
	c *= mix(1.0, flat_light / max(light, 0.001), 0.8);
	float grey = dot(c, vec3(0.30, 0.59, 0.11));
	c = clamp(mix(vec3(grey), c, saturation), 0.0, 1.0);
	vec2 gap = (SCREEN_UV - iris_at) * vec2(SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, 1.0);
	float edge = iris * 1.25;
	c *= 1.0 - smoothstep(edge - 0.004, edge, length(gap));
	c *= step(bars, SCREEN_UV.y) * step(SCREEN_UV.y, 1.0 - bars);
	COLOR = vec4(c, 1.0);
}
