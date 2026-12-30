shader_type spatial;
// Le dedans d'une barque reste au sec : une nappe invisible, posée dans la coque au-dessus du niveau de la mer.
// Dessinée avant la mer (boat_view.gd), elle n'écrit que sa profondeur, et l'eau qui passe dessous n'est pas peinte.
render_mode unshaded, depth_draw_always, cull_disabled, shadows_disabled, fog_disabled;

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = 0.0;
}
