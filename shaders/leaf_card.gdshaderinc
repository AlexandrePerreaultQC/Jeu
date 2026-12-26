// Feuillage peint : la carte découpée, sa normale de masse et son ombre propre.
uniform sampler2D skin : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 heart = vec3(0.0, 4.0, 0.0); // centre de la masse
uniform float depth_reach = 2.4;          // mètres du cœur sombre au bord clair
uniform float puff = 0.8;                 // 0 : normale de la carte, 1 : normale de la masse
uniform vec3 through = vec3(0.0);         // lumière qui traverse les feuilles
uniform vec3 tint = vec3(1.0);

varying float depth_in; // 0 au cœur, 1 au bord

float bayer(vec2 p) {
	vec2 a = floor(mod(p, 4.0));
	vec2 b = floor(mod(a, 2.0));
	vec2 c = floor(a * 0.5);
	return (mod(b.x * 2.0 + b.y * 3.0, 4.0) * 4.0 + mod(c.x * 2.0 + c.y * 3.0, 4.0) + 0.5) / 16.0;
}

float depth_at(vec3 at) {
	return clamp(length(at - heart) / depth_reach, 0.0, 1.0);
}

vec3 soft_normal(vec3 at, vec3 normal) {
	return puff > 0.0 ? normalize(mix(normal, normalize(at - heart + vec3(0.0, 0.6, 0.0)), puff)) : normal;
}

vec4 card(vec2 uv) {
	vec4 c = texture(skin, uv);
	vec2 texel = max(abs(dFdx(uv)), abs(dFdy(uv))) * vec2(textureSize(skin, 0));
	c.a *= 1.0 + 0.28 * max(0.0, log2(max(texel.x, texel.y))); // au loin, le feuillage reste plein
	return c;
}

vec3 painted(vec3 c, vec3 shade, float depth) {
	// L'écorce et la pierre ne prennent que la clarté de l'arbre, pas la couleur de ses feuilles.
	vec3 hue = c * tint * (puff > 0.0 ? shade : vec3(dot(shade, vec3(0.3, 0.59, 0.11))));
	if (puff > 0.0) { // cœur de la masse plus sombre, teintes un peu rabattues
		hue = mix(vec3(dot(hue, vec3(0.3, 0.59, 0.11))), hue, 0.80) * mix(0.42, 1.0, depth);
	}
	return hue;
}
