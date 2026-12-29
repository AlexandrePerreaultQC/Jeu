// Ce que partagent les plantes, les rochers et les pierres de l'île (src/view/nature_view.gd). Couleur d'un sommet : la racine
// de son ton, les parts du rouge et du vert, et dans l'alpha la couche de son image (alleger_nature.py, teindre).
// INSTANCE_CUSTOM : la teinte de la plante, et la pente du sol à son pied.
uniform sampler2DArray leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 span = vec4(-2.0, -1.0, 1e6, 2e6); // m : cette forme paraît entre les deux premières distances et s'efface entre les deux autres
uniform vec2 shade = vec2(0.0, 1e6);  // m : elle porte une ombre entre ces distances
uniform float amplitude = 0.0;        // m, tout en haut (selon la météo)
uniform vec2 rise = vec2(1.5, 6.0);   // m : le vent prend entre ces hauteurs
uniform float sway_amount = 0.0;      // m par mètre de hauteur : une touffe penche d'un bloc et cache autant
uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
uniform float near_reach = 0.0;       // m depuis la caméra : ce qui la gêne s'efface jusque-là, au plus
uniform float near_left = 0.15;       // part des points gardés tout près (tronc)
uniform float settle = 1.0;           // m : jusqu'à cette hauteur, la plante suit la pente du sol
uniform float branches = 2.6;         // m : au-dessus, le bois est une branche
uniform float opens = 0.0;            // 1 : s'ouvre autour du joueur caché dedans, chez lui seulement
uniform float night = 0.0;
varying flat int layer;
varying flat vec2 kept;               // parts des points de l'écran entre lesquelles la plante se dessine
varying float hole;
varying vec3 dye;

const int CARDS = 9;                  // les planches de feuilles viennent d'abord, puis les pierres
const int GLOWING = 254;              // un cristal : une teinte unie qui luit la nuit
const int PLAIN = 255;                // une teinte unie
const vec2 WIND = vec2(0.83, 0.56);

// La pente (montée par mètre vers x et vers z) rangée en un nombre par nature_view.gd, _slope_mark ; STEEP dans nature_looks.gd.
vec2 slope_of(float mark) {
	float a = floor(mark / 45.0 + 0.001);
	return (vec2(a, mark - a * 45.0) / 22.0 - 1.0) * 0.8;
}

vec3 tint_of(vec3 stored) {
	return stored.r * stored.r * 3.0 * vec3(stored.g, stored.b, max(1.0 - stored.g - stored.b, 0.0));
}

// Grain fin et irrégulier plutôt qu'une trame qui dessine des carreaux : deux formes se relaient sans trou, chacune ses points.
float grain(vec2 pixel) {
	return fract(52.9829189 * fract(dot(floor(pixel), vec2(0.06711056, 0.00583715))));
}

bool gone(vec2 pixel) {
	float g = grain(pixel);
	return g < kept.x || g >= kept.y || g >= hole;
}

vec3 swayed(vec3 vertex, mat4 model, float time, bool leafy) {
	vec3 at = model[3].xyz;
	float phase = at.x * 0.31 + at.z * 0.23;
	float gust = 0.65 + 0.35 * sin(time * 0.37 + at.x * 0.021 + at.z * 0.017);
	float swing = sin(time * 1.2 + phase) + 0.3 * sin(time * 2.76 + phase * 1.7);
	// Les branches frémissent chacune à son rythme, le tronc penche d'un bloc.
	float flutter = leafy ? 0.35 * sin(time * 2.7 + dot(vertex, vec3(2.1, 1.3, 1.7))) : 0.0;
	float reach = amplitude * smoothstep(rise.x, rise.y, vertex.y) + sway_amount * max(vertex.y, 0.0);
	vec3 push = vec3(WIND.x, 0.0, WIND.y) * (swing * gust + flutter) * reach;
	return vertex + (push * mat3(model)) / dot(model[0].xyz, model[0].xyz);
}

// Ce qui se voit d'un sommet tout près de la caméra, ou autour du joueur caché.
float opened(vec3 vertex, mat4 model, vec3 eye, bool leafy) {
	vec3 at = (model * vec4(vertex, 1.0)).xyz;
	float left = 1.0;
	if (near_reach > 0.0) {
		float limit = min(near_reach, distance(eye, viewer + vec3(0.0, 1.0, 0.0)));
		left = mix(leafy || vertex.y > branches ? 0.0 : near_left, 1.0, smoothstep(limit - 1.5, limit, distance(eye, at)));
	}
	if (opens > 0.0) {
		vec3 centre = model[3].xyz;
		float inside = 1.0 - smoothstep(1.4, 2.4, distance(centre.xz, viewer.xz) / length(model[0].xyz));
		inside *= 1.0 - smoothstep(2.0, 4.0, abs(centre.y - viewer.y));
		left = min(mix(1.0, 0.5, inside), smoothstep(0.8, 3.0, distance(at, eye)));
	}
	return left;
}
