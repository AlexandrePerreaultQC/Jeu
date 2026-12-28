// Commun aux effets des pouvoirs (src/view/powers/) : la palette d'un pouvoir, son heure et
// un bruit doux. Les couleurs dépassent 1 au cœur : l'éclat du rendu les fait rayonner.
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable; // « bruit » (decor.gd)
uniform vec3 core : source_color = vec3(1.0);
uniform vec3 tint : source_color = vec3(0.6);
uniform vec3 deep : source_color = vec3(0.2);
uniform float clock = 0.0; // secondes, données par la vue
uniform float power = 1.0; // force de l'effet, de 0 à 1

float cloud(vec2 p) {
	return textureLod(noise_map, p, 0.0).r;
}

// Le même bruit, fondu : de grosses bosses, sans grain.
float lump(vec2 p) {
	return textureLod(noise_map, p, 3.5).r;
}

// Des langues qui montent : deux bruits qui glissent l'un sur l'autre. De 0 à 1 environ.
// « soft » : plus grand, plus fondues.
float tongues(vec2 p, vec2 drift, float soft) {
	float a = textureLod(noise_map, p + drift, soft + 1.0).r;
	float b = textureLod(noise_map, p * 2.3 + drift * 1.7 + 0.37, soft).r;
	return clamp((a * 0.62 + b * 0.38 - 0.22) * 1.9, 0.0, 1.0);
}

// La couleur d'un feu de ce pouvoir : 0 le bord sombre, 1 le cœur presque blanc.
vec3 heat(float k) {
	vec3 c = mix(deep, tint, smoothstep(0.0, 0.45, k));
	c = mix(c, core, smoothstep(0.52, 0.98, k));
	return c * mix(0.85, 1.6, smoothstep(0.35, 1.0, k));
}

// Rien ne vient se coller à l'objectif : un effet s'efface tout près de la caméra.
float clear_view(float depth) {
	return smoothstep(0.6, 2.2, depth);
}
