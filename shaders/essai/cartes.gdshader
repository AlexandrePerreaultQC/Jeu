shader_type spatial;
// Essai de style : feuillage en cartes découpées dans une petite image, éclairé comme une masse.
render_mode cull_disabled, specular_disabled, diffuse_burley;

uniform sampler2D skin : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 heart = vec3(0.0, 4.0, 0.0); // centre de la masse, pour des normales douces
uniform float puff = 0.8;                 // 0 : normale de la carte, 1 : normale de la masse
uniform float sway = 0.05;                // mètres
uniform vec3 through = vec3(0.30, 0.34, 0.10); // lumière qui traverse les feuilles
uniform vec3 tint = vec3(1.0);
uniform float shrink_far = 0.0;
uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
uniform float near_reach = 0.0;

varying float shown;
varying float depth_in;

float bayer(vec2 p) {
	vec2 a = floor(mod(p, 4.0));
	vec2 b = floor(mod(a, 2.0));
	vec2 c = floor(a * 0.5);
	return (mod(b.x * 2.0 + b.y * 3.0, 4.0) * 4.0 + mod(c.x * 2.0 + c.y * 3.0, 4.0) + 0.5) / 16.0;
}

void vertex() {
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 out_way = VERTEX - heart;
	depth_in = clamp(length(out_way) / 2.4, 0.0, 1.0);
	if (puff > 0.0) {
		NORMAL = normalize(mix(NORMAL, normalize(out_way + vec3(0.0, 0.6, 0.0)), puff));
	}
	if (shrink_far > 0.0) {
		VERTEX *= 1.0 - smoothstep(shrink_far * 0.55, shrink_far, distance(MAIN_CAM_INV_VIEW_MATRIX[3].xyz, at));
	}
	float swing = sin(TIME * 1.4 + at.x * 0.6 + at.z * 0.5) + 0.4 * sin(TIME * 3.1 + at.x * 1.7 + at.y);
	VERTEX.xz += vec2(0.8, 0.5) * swing * sway * smoothstep(0.0, 1.0, VERTEX.y);
	shown = 1.0;
	if (near_reach > 0.0 && !IN_SHADOW_PASS) {
		vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
		float limit = min(near_reach, distance(eye, viewer + vec3(0.0, 1.0, 0.0)));
		shown = mix(0.12, 1.0, smoothstep(limit - 1.5, limit, distance(eye, at)));
	}
}

void fragment() {
	vec4 c = texture(skin, UV);
	vec2 texel = max(abs(dFdx(UV)), abs(dFdy(UV))) * vec2(textureSize(skin, 0));
	c.a *= 1.0 + 0.28 * max(0.0, log2(max(texel.x, texel.y))); // au loin, le feuillage reste plein
	if (c.a < 0.42 || bayer(FRAGCOORD.xy) >= shown) {
		discard;
	}
	// Le cœur de la masse est plus sombre : profondeur sans calcul de lumière en plus.
	float shade = puff > 0.0 ? mix(0.42, 1.0, depth_in) : 1.0;
	vec3 hue = c.rgb * COLOR.rgb * tint;
	hue = mix(vec3(dot(hue, vec3(0.3, 0.59, 0.11))), hue, 0.80);
	ALBEDO = hue * shade;
	BACKLIGHT = through * c.rgb * 2.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
