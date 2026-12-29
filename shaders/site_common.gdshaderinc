// Matières des lieux au modèle d'un seul tenant (src/view/site_model.gd). La couche de l'image est dans l'alpha du
// sommet, sa teinte et l'ombre des recoins dans sa couleur (tint_of), son point d'image en mètres dans UV, et dans
// UV2.x son ton de loin : celui de sa pièce, sans l'ombre des joints, plus fine qu'un point de l'écran.
uniform sampler2DArray skins : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray reliefs : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 matter[32]; // rugosité, métal, reflet, relief
uniform vec4 shine[32];  // éclat de jour, éclat de nuit, froideur de jour, liseré
uniform vec4 weave[32];  // tuiles par mètre (en long, en travers), seuil de découpe, lumière au travers
uniform float night = 0.0;
varying flat int layer;
const vec2 FADE = vec2(6.0, 13.0); // m : du ton de près au ton de loin ; la première forme lointaine commence à 13 m

int layer_of(float alpha) {
	return int(alpha * 255.0 + 0.5);
}

float tone_at(float near, float away, vec3 view) {
	return mix(near, away, smoothstep(FADE.x, FADE.y, length(view)));
}

// La teinte est rangée en un ton (la moyenne des trois couleurs) et les parts du rouge et du vert, qui se
// compriment mieux : voir dyed() d'alleger_lieu.py.
vec3 tint_of(vec3 stored) {
	return stored.r * 3.0 * vec3(stored.g, stored.b, max(1.0 - stored.g - stored.b, 0.0));
}

// Le relief de l'image, dans le repère que donnent les bords du point à l'écran : la maille n'a pas de tangentes.
vec3 relief(vec3 normal, vec3 at, vec2 uv, vec3 texel, float force) {
	vec3 n = texel * 2.0 - 1.0;
	vec3 dx = dFdx(at);
	vec3 dy = dFdy(at);
	vec2 ux = dFdx(uv);
	vec2 uy = dFdy(uv);
	vec3 a = cross(dy, normal);
	vec3 b = cross(normal, dx);
	vec3 t = a * ux.x + b * uy.x;
	vec3 v = a * ux.y + b * uy.y;
	float big = max(dot(t, t), dot(v, v));
	if (big < 1e-20) {
		return normal;
	}
	float k = inversesqrt(big);
	return normalize(normal * max(n.z, 0.2) + (t * n.x - v * n.y) * k * force);
}
