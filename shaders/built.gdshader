shader_type spatial;
// Murs, toits et boiseries : couleurs des sommets, avec planches, pierres, tuiles ou enduit
// peints (assets/decor) et leur relief. La matière est dans l'alpha du sommet (opaque) :
// 1 uni, 0.875 chaume, 0.75 planches, 0.5 pierre, 0.25 tuiles, 0 enduit. Tailles : surface_settings.gd.
render_mode specular_disabled, diffuse_burley;
uniform sampler2D wood : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stone : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tiles : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D straw : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float hue = 0.9; // part des écarts de couleur de la photo
uniform vec3 mood = vec3(0.94, 0.88, 0.76);
// Largeur d'une image, en mètres.
uniform float plank_span;
uniform float stone_span;
uniform float tile_span;
uniform float plaster_span;
uniform float straw_span;
// Sous cette part de face, le relief s'efface : le soleil qui frôle un mur changeait chaque bosse peinte en tache sombre.
uniform float grazed = 0.35;
varying vec3 world;
varying vec3 facing;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
void fragment() {
	vec3 color = COLOR.rgb;
	int kind = int(COLOR.a * 4.0 + 0.5);
	bool lying = abs(facing.y) > 0.92;
	vec2 along = lying ? vec2(1.0, 0.0) : normalize(vec2(-facing.z, facing.x));
	vec2 at = vec2(dot(world.xz, along), lying ? world.z : -world.y);
	vec4 skin;
	float bumpy = 1.0;
	if (COLOR.a > 0.82 && COLOR.a < 0.94) {
		skin = texture(straw, at / straw_span);
		bumpy = 1.2;
	} else if (kind == 3) {
		skin = texture(wood, at / plank_span);
	} else if (kind == 2) {
		skin = texture(stone, at / stone_span);
	} else if (kind == 1) {
		skin = texture(tiles, at * vec2(1.0, 1.35) / tile_span);
		bumpy = 1.3;
	} else if (kind == 0) {
		skin = texture(plaster, at / plaster_span);
		bumpy = 0.7;
	} else {
		skin = texture(wood, at / 1.9);
		skin.r = skin.r * 0.7 + 0.16;
	}
	float grain = skin.r;
	vec3 across = vec3(along.x, 0.0, along.y);
	vec3 down = normalize(cross(across, facing));
	down *= (lying ? down.z : -down.y) < 0.0 ? -1.0 : 1.0;
	vec2 g = (skin.gb * 2.0 - 1.0) * bumpy;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(facing) + across * g.x + down * g.y, 0.0)).xyz);
	// Salissures : coulures et boue, qui cassent les grands aplats.
	float stain = texture(dirt, at / 7.0).r;
	color *= mood * (0.40 + 1.20 * grain) * mix(0.86, 1.08, stain);
	float warm = (skin.a - 0.5) * hue; // points plus chauds ou plus froids de la photo
	color *= vec3(1.0 + warm, 1.0, 1.0 - warm);
	float grey = dot(color, vec3(0.3, 0.59, 0.11));
	color = mix(vec3(grey), color, 0.92);
	if (!OUTPUT_IS_SRGB) {
		color = pow(max(color, vec3(0.0)), vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

float edge_of(float along) {
	return pow(1.0 - along, 5.0);
}

// La lumière d'ordinaire (diffuse_burley), avec le relief effacé quand elle rase la face.
void light() {
	vec3 plain = normalize((VIEW_MATRIX * vec4(facing, 0.0)).xyz);
	vec3 rough = normalize(mix(plain, NORMAL, smoothstep(0.0, grazed, abs(dot(plain, LIGHT)))));
	float lit = clamp(dot(rough, LIGHT), 0.0, 1.0);
	float seen = clamp(dot(rough, VIEW), 0.0, 1.0);
	float half_way = clamp(dot(LIGHT, normalize(VIEW + LIGHT)), 0.0, 1.0);
	float rim = 2.0 * half_way * half_way * ROUGHNESS - 0.5;
	DIFFUSE_LIGHT += (1.0 + rim * edge_of(seen)) * (1.0 + rim * edge_of(lit)) * lit / PI * ATTENUATION * LIGHT_COLOR;
}
