// Faisceau d'un phare : une lueur ajoutée à l'image, qui s'éteint avec la distance. Aucune
// lumière : ça ne coûte presque rien et ne cache personne.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;

uniform vec4 tone : source_color = vec4(1.0, 0.86, 0.55, 0.3);

void fragment() {
	ALBEDO = tone.rgb;
	ALPHA = tone.a * pow(1.0 - UV.x, 1.5);
}
