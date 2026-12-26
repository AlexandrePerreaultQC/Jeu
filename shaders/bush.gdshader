shader_type spatial;
// Hautes herbes et champs (buissons : bush_leaves.gdshader) : se trouent tout près de la caméra et autour du joueur caché,
// pour que lui voie encore. Trame de points : ni tri ni transparence à calculer.
render_mode cull_disabled, specular_disabled;

uniform vec3 viewer = vec3(0.0, -1000.0, 0.0);
// Brins d'herbe : la normale tournée vers le ciel vaut pour les deux faces.
uniform bool keep_normal = false;

// Balancement, en mètres par mètre de hauteur (surface_settings.gd, selon la météo).
uniform float sway_amount = 0.03;

varying float shown;

float bayer(vec2 p) {
	vec2 a = floor(mod(p, 4.0));
	vec2 b = floor(mod(a, 2.0));
	vec2 c = floor(a * 0.5);
	float low = mod(b.x * 2.0 + b.y * 3.0, 4.0);
	float high = mod(c.x * 2.0 + c.y * 3.0, 4.0);
	return (low * 4.0 + high + 0.5) / 16.0;
}

void vertex() {
	vec3 centre = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	// Léger balancement, nul au pied : la touffe penche d'un bloc et cache autant.
	float phase = TIME * 1.3 + centre.x * 0.7 + centre.z * 0.5;
	float reach = sway_amount * max(VERTEX.y, 0.0);
	VERTEX.x += sin(phase + VERTEX.z * 0.6) * reach;
	VERTEX.z += sin(phase * 0.8 + VERTEX.x * 0.6) * reach * 0.6;
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float inside = 1.0 - smoothstep(1.4, 2.4, distance(centre.xz, viewer.xz) / size);
	inside *= 1.0 - smoothstep(2.0, 4.0, abs(centre.y - viewer.y));
	float close = smoothstep(0.8, 3.0, distance(at, CAMERA_POSITION_WORLD));
	shown = min(mix(1.0, 0.5, inside), close);
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = pow(COLOR.rgb, vec3(2.2));
	}
}

void fragment() {
	if (bayer(FRAGCOORD.xy) >= shown) {
		discard;
	}
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	if (keep_normal) {
		NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	} else if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
