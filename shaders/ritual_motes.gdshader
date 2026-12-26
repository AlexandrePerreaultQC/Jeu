shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Les étincelles d'une résurrection (ritual_view.gd) : elles montent en spirale vers la
// colonne, puis jaillissent. INSTANCE_CUSTOM : angle, départ, vitesse, taille (0 à 1).

uniform vec3 tint : source_color = vec3(1.0);
uniform float power = 0.0;
uniform float clock = 0.0;
uniform float radius = 2.3;
uniform float height = 7.0;
uniform float burst = -1.0; // secondes depuis le jaillissement ; négatif : aucun
uniform float burst_seconds = 1.4;

varying float shine;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float life = fract(c.y + clock * mix(0.18, 0.4, c.z));
	float turn = c.x * 6.2832 + clock * mix(0.5, 1.3, c.z) + life * 2.5;
	vec3 at = vec3(cos(turn), 0.0, sin(turn)) * radius * mix(1.0, 0.2, life) * mix(0.7, 1.1, c.w);
	at.y = life * height;
	shine = power * sin(life * 3.1416);
	if (burst >= 0.0) {
		float k = clamp(burst / burst_seconds, 0.0, 1.0);
		float out_k = 1.0 - (1.0 - k) * (1.0 - k);
		vec3 way = normalize(vec3(cos(c.x * 6.2832), 0.3 + c.y * 1.4, sin(c.x * 6.2832)));
		at = vec3(0.0, 1.0, 0.0) + way * out_k * mix(2.0, 5.5, c.z);
		at.y = max(at.y - k * k * 2.0, 0.05);
		shine = (1.0 - k) * 1.5;
	}
	vec4 centre = MODELVIEW_MATRIX * vec4(at, 1.0);
	centre.xy += VERTEX.xy * mix(0.05, 0.13, c.w);
	POSITION = PROJECTION_MATRIX * centre;
}

void fragment() {
	float d = max(1.0 - length(UV * 2.0 - 1.0), 0.0);
	ALBEDO = tint;
	ALPHA = clamp(shine * d * d * 2.0, 0.0, 1.0);
}
