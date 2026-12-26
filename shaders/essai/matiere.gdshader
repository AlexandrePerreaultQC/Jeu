shader_type spatial;
// Essai de style : objet peint par une petite image, un pixel visible par grain.
render_mode specular_disabled, diffuse_burley;
uniform sampler2D skin : source_color, filter_nearest_mipmap, repeat_enable;
uniform vec3 tint = vec3(1.0);
void fragment() {
	ALBEDO = texture(skin, UV).rgb * tint;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
