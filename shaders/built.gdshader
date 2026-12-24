shader_type spatial;
// Murs, toits et boiseries : couleurs des sommets, avec pierres, planches, tuiles ou
// enduit dessinés d'après la position. La matière est dans l'alpha du sommet (opaque) :
// 1 uni, 0.75 planches, 0.5 pierre, 0.25 tuiles, 0 enduit. Réglages : surface_settings.gd.
render_mode specular_disabled, diffuse_burley;

uniform vec2 block_size;
uniform float block_tone;
uniform float joint_dark;
uniform vec2 tile_size;
uniform float tile_tone;
uniform float plank_width;
uniform float plank_tone;
uniform float plaster_size;
uniform float plaster_tone;
uniform float detail_near;
uniform float detail_far;

varying vec3 world;
varying vec3 world_normal;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 color = COLOR.rgb;
	int kind = int(COLOR.a * 4.0 + 0.5);
	float near = 1.0 - smoothstep(detail_near, detail_far, length(VERTEX));
	if (kind < 4 && near > 0.0) {
		// Sur un pan : u le long, v en hauteur ; à plat : la vue de dessus.
		bool flat_face = abs(world_normal.y) > 0.92;
		vec2 along = flat_face ? vec2(1.0, 0.0) : normalize(vec2(-world_normal.z, world_normal.x));
		vec2 at = vec2(dot(world.xz, along), flat_face ? world.z : world.y);
		if (kind == 2 || kind == 1) {
			vec2 size = kind == 2 ? block_size : tile_size;
			vec2 q = at / size;
			q.x += 0.5 * mod(floor(q.y), 2.0) + (kind == 2 ? hash(vec2(floor(q.y), 3.0)) * 0.3 : 0.0);
			vec2 cell = floor(q);
			vec2 edge = (0.5 - abs(fract(q) - 0.5)) * size;
			float tone = hash(cell) - 0.5;
			float joint = 0.0;
			if (kind == 2) {
				joint = 1.0 - smoothstep(0.015, 0.05, min(edge.x, edge.y));
				color *= 1.0 + near * (tone * 2.0 * block_tone - joint * joint_dark);
			} else {
				// Tuile : ombre sous le rang du dessus.
				joint = smoothstep(0.7, 1.0, fract(q.y));
				color *= 1.0 + near * (tone * 2.0 * tile_tone - joint * joint_dark);
			}
		} else if (kind == 3) {
			float x = (flat_face ? world.x : at.x) / plank_width;
			float joint = 1.0 - smoothstep(0.02, 0.06, (0.5 - abs(fract(x) - 0.5)) * plank_width);
			color *= 1.0 + near * ((hash(vec2(floor(x), 9.0)) - 0.5) * 2.0 * plank_tone - joint * joint_dark);
		} else {
			// Enduit : de larges facettes à peine marquées.
			vec2 g = at / plaster_size;
			vec2 t = vec2(g.x - g.y * 0.57735, g.y * 1.1547);
			vec2 i = floor(t);
			vec2 f = t - i;
			float mottle = hash(vec2(i.x * 2.0 + step(1.0, f.x + f.y), i.y)) - 0.5;
			color *= 1.0 + near * mottle * 2.0 * plaster_tone;
		}
	}
	if (!OUTPUT_IS_SRGB) {
		color = pow(color, vec3(2.2));
	}
	ALBEDO = color;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
