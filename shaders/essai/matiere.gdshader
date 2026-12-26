shader_type spatial;
// Essai de style : objet peint par une petite image.
render_mode specular_disabled, diffuse_burley;
uniform sampler2D skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint = vec3(1.0);
void fragment() {
	ALBEDO = texture(skin, UV).rgb * tint;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
