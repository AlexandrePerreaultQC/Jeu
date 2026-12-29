// Le vent de la montée du dragon : src/world/dragon_wind.gd refait ici, sommet par sommet, d'après la même
// heure et les mêmes réglages (WIND, dragon_catalog.gd), que view/wind_view.gd donne en entrant.
// path : un texel par mètre de sentier ; rang 0, son milieu (x, y, z) dans le repère du noeud ; rang 1, vers
// où est le vide (x, z).

uniform sampler2D path : filter_nearest, repeat_disable;
uniform float clock = 0.0;
uniform float every = 9.0;
uniform float rise = 1.6;
uniform vec2 blow = vec2(2.6, 3.6);
uniform float snap = 0.3;
uniform float fall = 0.6;
uniform float front = 30.0;
uniform float gusts = 0.0;
uniform vec3 reach = vec3(7.0, 141.0, 5.0); // d'où, jusqu'où, et sur combien de mètres il naît et meurt
uniform float swell = 0.55;
uniform float breeze = 0.12;
uniform vec4 lee = vec4(4.6, 1.55, 6.2, 0.8); // l'abri : longueur, demi-largeur ; la colonne : hauteur, demi-épaisseur
uniform vec2 columns[16];
uniform int column_count = 0;

const float RANK_STEP = 0.617;

// Secondes depuis que la rafale s'est levée à « s » mètres du plateau ; rank : la combientième.
float gust(float s, out float rank) {
	float here = clock - s / front;
	rank = floor(here / every);
	return here - rank * every;
}

float ends(float s) {
	return smoothstep(reach.x, reach.x + reach.z, s) * (1.0 - smoothstep(reach.y - reach.z, reach.y, s));
}

// Force du vent hors des abris, de 0 à 1.
float strength(float s) {
	float rank;
	float now = gust(s, rank);
	float rising = now < rise + snap ? smoothstep(0.0, rise, now) * swell : 0.0;
	float blowing = now - rise;
	float over = blowing - mix(blow.x, blow.y, fract(rank * RANK_STEP + gusts));
	float pressure = clamp(blowing / snap, 0.0, 1.0) * (1.0 - clamp(over / fall, 0.0, 1.0));
	return max(max(rising, pressure), breeze) * ends(s);
}

// Le point à « s » mètres du plateau, « across » vers le vide, « high » au-dessus du sentier.
vec3 along(float s, float across, float high) {
	float k = clamp(s, 0.0, float(textureSize(path, 0).x - 1) - 0.001);
	int i = int(k);
	float f = k - float(i);
	vec3 middle = mix(texelFetch(path, ivec2(i, 0), 0).xyz, texelFetch(path, ivec2(i + 1, 0), 0).xyz, f);
	vec2 out_ = normalize(mix(texelFetch(path, ivec2(i, 1), 0).xy, texelFetch(path, ivec2(i + 1, 1), 0).xy, f));
	return middle + vec3(out_.x, 0.0, out_.y) * across + vec3(0.0, high, 0.0);
}

// Le vent s'ouvre devant chaque colonne et ne se referme qu'après l'abri.
float around(float s, float across, float high) {
	for (int k = 0; k < column_count; k++) {
		float behind = s - columns[k].x;
		if (behind < -4.0 || behind > lee.x + 5.0) {
			continue;
		}
		float off = across - columns[k].y;
		float part = smoothstep(-4.0, -lee.w, behind) * (1.0 - smoothstep(lee.x * 0.7, lee.x + 5.0, behind))
				* (1.0 - smoothstep(lee.z - 0.7, lee.z + 0.9, high));
		float wide = lee.y + 0.25;
		return columns[k].y + (off < 0.0 ? -1.0 : 1.0) * mix(abs(off), sqrt(off * off + wide * wide), part);
	}
	return across;
}

// La part du vent qui passe encore derrière les colonnes : 0 à l'abri.
float open_to(float s, float across) {
	float left = 1.0;
	for (int k = 0; k < column_count; k++) {
		float behind = s - columns[k].x;
		float off = abs(across - columns[k].y);
		float hidden = smoothstep(-lee.w - 0.6, 0.0, behind) * (1.0 - smoothstep(lee.x - 0.4, lee.x + 2.6, behind))
				* (1.0 - smoothstep(lee.y - 0.35, lee.y + 0.45, off));
		left *= 1.0 - hidden;
	}
	return left;
}
