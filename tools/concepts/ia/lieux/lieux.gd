extends SceneTree
## Photographie un lieu proposé (village, montagne) dans le vrai décor du jeu : son île, son relief, son eau,
## son ciel et ses habitants. Le lieu actuel est retiré, les pièces du plan prennent sa place.
## Se copie dans tools/ d'une copie du jeu (photo.sh le fait), puis :
##   xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/_lieux.gd -- --plan=/chemin/plan.json --out=/chemin/prefixe [--vues=haut,rue] [--format=1500x1000]
##
## Le plan (écrit par chantier.py), tout en mètres dans le repère du lieu (x à droite, y vers le haut depuis la
## mer, z vers la mer ou la placette) :
##   seed, at, turn ; clear : {village, radius, dragon} ce qu'on retire ; ground : {i, h, road, inland} points
##   du relief changés ; glb, images : pièces et textures ; pieces : [[nom, x, y, z, cap, tangage, roulis, taille]] ;
##   lights : [[x, y, z, couleur, portée, force]] ; halos : [[x, y, z, couleur, rayon]] ; flames : [[x, y, z, taille, (1 : feu bleu)]] ;
##   pools : [[x, y, z, couleur, rayon, force, (plancher : hauteur, x0, x1, z0, z1 ; ou l'épaisseur du dallage sur le sol)]] lueurs posées au sol la nuit ;
##   smokes : [[x, y, z, largeur au pied, hauteur]] fumées des foyers ;
##   mirrors : [[x, y, z, couleur, force]] lanternes qui se reflètent dans l'eau, la nuit ;
##   trees : [[sorte, x, z, cap, taille]] ; people : [[sorte, x, z, cap, numéro, poste]] ;
##   guests : [{kind, at, yaw, pose, more}] dragons du jeu, dans une attitude de dragon_view.gd (more : ce qu'on y change),
##   montré seulement sur les vues dont « guest » donne son rang (1, 2…) ; il faut une copie du jeu qui a ces dragons ;
##   views : [{name, from, to, fov, hour, night, fog, cloud, guest}] ; studio : sans l'île, sur un sol nu (essais rapides).

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const HaloShader := preload("res://shaders/light_halo.gdshader")
const FAR := 4000.0
## Matière qui luit : la couleur des sommets teinte aussi la lueur (le matériau du moteur ne le fait pas).
const GLOW := """
shader_type spatial;
uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bumps : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float glow = 1.0;
uniform float rough = 0.4;
uniform float spec = 0.5;
uniform float bump = 0.0;
uniform float rim = 0.0;
uniform float cold = 0.0; // vitre au jour : elle rend le gris bleu du ciel
void fragment() {
	vec4 c = texture(image, UV) * COLOR;
	float light = dot(c.rgb, vec3(0.3, 0.6, 0.1));
	c.rgb = mix(c.rgb, vec3(0.42, 0.52, 0.58) * (0.35 + 0.75 * light), cold);
	ALBEDO = c.rgb * 0.55;
	float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
	EMISSION = c.rgb * (glow + rim * edge);
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = texture(bumps, UV).xyz;
	NORMAL_MAP_DEPTH = bump;
}
"""

## Reflet d'une lanterne dans l'eau : une traînée de rides qui s'étire vers la caméra, juste où un miroir la montrerait.
const MIRROR := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;
uniform vec3 tone : source_color;
uniform float force = 1.0;
varying vec2 at;
void vertex() {
	vec3 lamp = MODEL_MATRIX[3].xyz;
	vec2 way = CAMERA_POSITION_WORLD.xz - lamp.xz;
	float far = max(length(way), 0.1);
	way /= far;
	float eye = max(CAMERA_POSITION_WORLD.y, 0.3);
	float mid = far * lamp.y / (lamp.y + eye);
	float s = mix(mid * 0.45, mix(mid, far, 0.66), UV.y);
	float w = 0.20 + 0.021 * (far - s);
	vec2 p = lamp.xz + way * s + vec2(-way.y, way.x) * (UV.x * 2.0 - 1.0) * w;
	VERTEX = vec3(p.x, 0.05, p.y);
	at = vec2(UV.x * 2.0 - 1.0, s);
}
void fragment() {
	float y = at.y;
	float x = at.x + sin(y * 0.7 + TIME * 0.9) * 0.10 * (0.4 + UV.y);
	float bars = 0.5 + 0.5 * sin(y * 5.4 + sin(y * 0.9 + TIME * 0.6) * 1.6 + TIME * 1.8);
	float body = exp(-x * x * 20.0) * (0.34 + 0.40 * bars);
	float ripples = exp(-x * x * mix(26.0, 5.0, bars)) * smoothstep(0.25, 1.0, bars) * 0.85;
	float ends = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.38, 1.0, UV.y));
	ALBEDO = tone * vec3(1.25, 1.35, 1.2);
	ALPHA = clamp(max(body, ripples) * ends * force * 1.35, 0.0, 0.85);
}
"""

## Feu d'un foyer : des langues mêlées de bruit et quelques étincelles, sur un pan tourné vers la caméra.
const FIRE := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, world_vertex_coords;
uniform float size = 1.0;
uniform float seed = 0.0;
uniform float cold = 0.0;                                       // 1 : feu bleu
varying vec2 at;
float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - o;
	vec3 right = normalize(cross(vec3(0, 1, 0), vec3(to.x, 0, to.z)));
	at = vec2(UV.x * 2.0 - 1.0, (1.0 - UV.y) * 2.4);
	VERTEX = o + (right * at.x * 0.55 + vec3(0, at.y, 0)) * size + normalize(vec3(to.x, 0, to.z)) * 0.12 * size;
}
void fragment() {
	float y = at.y;
	float n = noise(vec2(at.x * 2.4 + seed, y * 2.1 - TIME * 2.4)) * 0.62 + noise(vec2(at.x * 5.6 - seed, y * 4.6 - TIME * 4.1)) * 0.38;
	float x = at.x + (n - 0.5) * 0.85 * y;
	float tongues = 0.72 + 0.28 * sin(at.x * 7.0 + seed * 3.0 + n * 3.0);
	float wide = 0.80 * pow(max(1.0 - y / (1.12 * tongues), 0.0), 0.62) * smoothstep(-0.12, 0.16, y);
	float heat = clamp((wide - abs(x)) / max(wide, 0.05) * 1.15 + (n - 0.55) * 0.7, 0.0, 1.0) * step(0.001, wide);
	vec3 c = mix(vec3(0.85, 0.16, 0.02), vec3(1.0, 0.46, 0.06), smoothstep(0.05, 0.42, heat));
	c = mix(c, vec3(1.0, 0.86, 0.42), smoothstep(0.42, 0.95, heat));
	c = mix(c, vec3(c.b * 0.9 + 0.05, c.g * 0.95 + 0.10, c.r), cold);
	float a = smoothstep(0.02, 0.26, heat);
	vec2 g = vec2(at.x * 7.0 + sin(y * 3.0 + seed) * 0.7, y * 6.0 - TIME * 1.6);
	vec2 cell = floor(g);
	vec2 dot_at = fract(g) - vec2(0.25 + 0.5 * hash(cell + 3.1), 0.25 + 0.5 * hash(cell + 7.7));
	float spark = step(0.86, hash(cell + seed)) * smoothstep(0.10, 0.02, length(dot_at)) * smoothstep(0.3, 0.8, y) * (1.0 - smoothstep(1.2, 2.3, y)) * (1.0 - smoothstep(0.5, 0.95, abs(at.x)));
	ALBEDO = mix(c * 1.5, mix(vec3(1.6, 0.85, 0.30), vec3(0.4, 1.1, 1.6), cold), step(a, spark));
	ALPHA = max(a * 0.94, spark);
}
"""

## Fumée d'un foyer : un seul pan tourné vers la caméra, qui s'élargit, plie au vent et s'efface.
const SMOKE := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, world_vertex_coords;
uniform float base = 0.9;
uniform float high = 7.5;
uniform float seed = 0.0;
uniform float night = 0.0;
varying float lean;
varying vec2 at;
float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.1 + 3.7) * 0.28 + noise(p * 4.3 + 9.1) * 0.15 + noise(p * 8.7 + 1.3) * 0.07;
}
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - o;
	vec3 right = normalize(cross(vec3(0, 1, 0), vec3(to.x, 0, to.z)));
	at = vec2((UV.x - 0.5) * high * 1.3, (1.0 - UV.y) * high);
	VERTEX = o + right * at.x + vec3(0, 1, 0) * at.y;
	lean = dot(right, vec3(0.62, 0, -0.78));
}
void fragment() {
	float y = at.y;
	float h = y / high;
	float r = base * 0.42 + 0.15 * y;
	float x = at.x - lean * (0.10 * y + 0.036 * y * y) - sin(y * 0.8 + seed) * 0.05 * y;
	vec2 q = vec2(x, y * 0.72 - TIME * 0.7) / (0.30 + 0.085 * y) + seed * 7.3;
	float n = fbm(q + fbm(q * 0.6 + 4.0) * 1.4);
	float body = smoothstep(1.0, 0.05, abs(x) / r + (n - 0.42) * 1.9);
	vec3 day = mix(vec3(0.46, 0.51, 0.56), vec3(0.90, 0.92, 0.93), smoothstep(0.25, 0.72, n + 0.25 * x / r));
	vec3 dark = mix(vec3(0.07, 0.10, 0.16), vec3(0.16, 0.22, 0.31), n);
	dark += vec3(1.0, 0.45, 0.12) * exp(-y / (base * 1.7)) * 1.1;
	ALBEDO = mix(day, dark, night);
	ALPHA = clamp(body * pow(1.0 - h, 1.15) * smoothstep(0.0, 0.05, h + 0.02) * 0.82, 0.0, 1.0);
}
"""

var _plan := {}
var _frame := Transform3D.IDENTITY
var _vp: SubViewport
var _cam: Camera3D
var _data
var _ambience: Ambience
var _night: Array[Node3D] = [] ## ce qui ne brille que la nuit
var _lamps: Array[OmniLight3D] = []
var _smokes: Array[ShaderMaterial] = []
var _guests: Array[Node3D] = []


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var args := {"plan": "", "out": "lieu", "vues": "", "format": "1500x1000"}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).trim_prefix("--")] = arg.substr(arg.find("=") + 1)
	_plan = JSON.parse_string(FileAccess.get_file_as_string(args.plan))
	if not _plan.has("studio"):
		_frame = Transform3D(Basis(Vector3.UP, float(_plan.turn)), Vector3(_plan.at[0], 0, _plan.at[1]))
		_data = IslandGenerator.generate(int(_plan.seed))
		_clear(_plan.get("clear", {}))
		_shape(_plan.get("ground", {}))
		_plant(_plan.get("trees", []))
	RenderingServer.render_loop_enabled = false # sans carte graphique : on ne dessine que les images gardées
	_vp = SubViewport.new()
	_vp.size = Vector2i(int(args.format.get_slice("x", 0)), int(args.format.get_slice("x", 1)))
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_vp)
	var island: IslandView = null
	if _data != null:
		island = IslandView.new()
		_vp.add_child(island)
		island.build(_data)
	else:
		_studio()
	_cam = Camera3D.new()
	_cam.far = FAR
	_cam.near = 0.12
	_vp.add_child(_cam)
	_cam.make_current()
	if island != null:
		var weather := Weather.new()
		weather.setup(int(_plan.seed), 1)
		_ambience = Ambience.new()
		_vp.add_child(_ambience)
		_ambience.setup(_data, island, weather)
	if _plan.has("glb"):
		_pieces()
	if _plan.has("site"):
		_dragon_site()
	_people()
	_lights()
	for k in 30:
		await process_frame
	var wanted: PackedStringArray = args.vues.split(",", false)
	for view: Dictionary in _plan.views:
		if wanted.is_empty() or wanted.has(view.name):
			var guest := int(view.get("guest", 0))
			if guest > 0 and _guests.is_empty():
				_host()
			for k in _guests.size():
				_guests[k].visible = k == guest - 1
				_guests[k]._show(0.1)
			await _shot(view, "%s_%s.png" % [args.out, view.name])
	quit()


# --- Le lieu actuel s'efface -------------------------------------------------

func _clear(what: Dictionary) -> void:
	if what.is_empty():
		return
	var centre := Vector2(_plan.at[0], _plan.at[1])
	var reach := float(what.get("radius", 0.0))
	if what.has("village"):
		var mine := int(what.village)
		_data.buildings = _data.buildings.filter(func(b: Dictionary) -> bool:
				return b.get("village", -1) != mine and Vector2(b.pos.x, b.pos.z).distance_to(centre) > reach)
	if what.has("dragon"):                                          # les six rochers du plateau
		_data.buildings = _data.buildings.filter(func(b: Dictionary) -> bool:
				return b.kind != "boulder" or Vector2(b.pos.x, b.pos.z).distance_to(centre) > 40.0)
	var spare: Array = what.get("spare", [])                       # [x, z, rayon] : où la nature reste
	var gone := func(p: Vector3) -> bool:
		var q := Vector2(p.x, p.z)
		if q.distance_to(centre) > reach:
			return false
		var here := _frame.affine_inverse() * Vector3(p.x, 0, p.z)
		for s: Array in spare:
			if Vector2(here.x - s[0], here.z - s[1]).length() < s[2]:
				return false
		return true
	for list: String in ["trees", "bushes", "grass", "crops"]:
		_data[list] = _data[list].filter(func(t: Dictionary) -> bool: return not gone.call(t.pos))


func _plant(trees: Array) -> void:
	for t: Array in trees:
		var at := _frame * Vector3(t[1], 0, t[2])
		at.y = _data.height_at(at.x, at.z) - 0.15
		_data.trees.append({"kind": t[0], "pos": at, "rot": deg_to_rad(t[3]), "scale": float(t[4])})


## Un sol nu et une lumière de plein jour, pour juger une maison en quelques secondes.
func _studio() -> void:
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.44, 0.50, 0.38)
	paint.roughness = 1.0
	plane.material = paint
	ground.mesh = plane
	_vp.add_child(ground)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.62, 0.71, 0.76)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.66, 0.74, 0.84)
	env.ambient_light_energy = 0.62
	world.environment = env
	_vp.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(deg_to_rad(-44), deg_to_rad(34), 0)
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 1.15
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 90.0
	_vp.add_child(sun)
	_studio_env = env
	_studio_sun = sun


var _studio_env: Environment
var _studio_sun: DirectionalLight3D


func _shape(ground: Dictionary) -> void:
	if ground.is_empty():
		return
	for k in ground.i.size():
		var i := int(ground.i[k])
		_data.heights[i] = ground.h[k]
		if ground.has("road"):
			_data.road_dist[i] = ground.road[k]
		if ground.has("inland"):
			_data.inland[i] = ground.inland[k]
	for list: String in ["trees", "bushes", "grass", "crops"]:      # la végétation suit le relief changé
		for t: Dictionary in _data[list]:
			var y: float = _data.height_at(t.pos.x, t.pos.z)
			if absf(y - t.pos.y) > 0.6 and Vector2(t.pos.x - _plan.at[0], t.pos.z - _plan.at[1]).length() < 260.0:
				t.pos.y = y - 0.15
		_data[list] = _data[list].filter(func(t: Dictionary) -> bool: return t.pos.y > 0.3)


## La montagne d'aujourd'hui : statues, stèle, porte de glace, verglas, nid (plan « site »).
func _dragon_site() -> void:
	var sim = load("res://src/game/match_sim.gd").new()
	sim.setup(_data, 1, 0)
	var client = load("res://src/net/match_client.gd").new()
	client.dragon = {"s": load("res://src/game/dragon_quest.gd").SEALED, "lit": 1, "egg": 0, "order": sim.dragon.order}
	var site = load("res://src/view/dragon_site_view.gd").new()
	_vp.add_child(site)
	site.setup(_data, client)


# --- Les pièces ----------------------------------------------------------------

func _pieces() -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(_plan.glb, state) != OK:
		push_error("glb illisible : " + str(_plan.glb))
		return
	var scene := doc.generate_scene(state)
	var meshes := {}
	var paints := {}
	for node: Node in scene.find_children("*", "", true, false):
		var mesh: Mesh = null
		if node is MeshInstance3D:
			mesh = node.mesh
		elif node.is_class("ImporterMeshInstance3D"):
			mesh = node.mesh.get_mesh()
		if mesh == null:
			continue
		for s in mesh.get_surface_count():
			var name: String = mesh.surface_get_material(s).resource_name
			if not paints.has(name):
				paints[name] = _paint(name)
			mesh.surface_set_material(s, paints[name])
		meshes[String(node.name)] = mesh
	scene.free()
	for p: Array in _plan.pieces:
		if not meshes.has(p[0]):
			push_error("pièce inconnue : " + str(p[0]))
			continue
		var node := MeshInstance3D.new()
		node.mesh = meshes[p[0]]
		var turn := Basis.from_euler(Vector3(deg_to_rad(p[5]), deg_to_rad(p[4]), deg_to_rad(p[6])))
		node.transform = _frame * Transform3D(turn.scaled(Vector3.ONE * float(p[7])), Vector3(p[1], p[2], p[3]))
		_vp.add_child(node)
		var airy := true
		for k in node.mesh.get_surface_count():
			airy = airy and _airy.has(node.mesh.surface_get_material(k).resource_name)
		if airy:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _image(name: String, suffix: String, bumps := false) -> Texture2D:
	var path: String = "%s/%s_%s.png" % [_plan.images, name, suffix]
	if not FileAccess.file_exists(path):
		return null
	var image := Image.load_from_file(path)
	image.generate_mipmaps(bumps)
	return ImageTexture.create_from_image(image)


## Matière : sa couleur (a), son relief (n) et sa rugosité (r), teintées par les couleurs des sommets.
func _paint(name: String) -> Material:
	var set_up: Dictionary = _plan.paints.get(name, {})
	if set_up.has("glow"):
		return _glowing(name, set_up)
	var m := StandardMaterial3D.new()
	m.resource_name = name
	m.albedo_texture = _image(name, "a")
	m.vertex_color_use_as_albedo = true
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.roughness = float(set_up.get("rough", 0.9))
	m.metallic = float(set_up.get("metal", 0.0))
	m.metallic_specular = float(set_up.get("spec", 0.35))
	var bumps := _image(name, "n", true)
	if bumps != null:
		m.normal_enabled = true
		m.normal_texture = bumps
		m.normal_scale = float(set_up.get("bump", 1.0))
	if set_up.get("two", false):
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if set_up.has("through"):                                       # toile : le soleil passe au travers
		m.backlight_enabled = true
		m.backlight = Color.WHITE * float(set_up.through)
	if set_up.has("cut"):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = float(set_up.cut)
	if set_up.has("glass"):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(1, 1, 1, float(set_up.glass))
	if set_up.get("blend", false):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_airy[name] = true
	return m


func _glowing(name: String, set_up: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.resource_name = name
	m.shader = Shader.new()
	m.shader.code = GLOW
	m.set_shader_parameter("image", _image(name, "a"))
	var bumps := _image(name, "n", true)
	if bumps != null:
		m.set_shader_parameter("bumps", bumps)
		m.set_shader_parameter("bump", float(set_up.get("bump", 1.0)))
	m.set_shader_parameter("rough", float(set_up.get("rough", 0.4)))
	m.set_shader_parameter("spec", float(set_up.get("spec", 0.5)))
	m.set_shader_parameter("rim", float(set_up.get("rim", 0.0)))
	m.set_meta("cold", float(set_up.get("cold", 0.0)))
	m.set_meta("glow", set_up.glow)                                 # [de jour, de nuit]
	_glows.append(m)
	return m


var _glows: Array[ShaderMaterial] = []
var _airy := {} ## matières trop légères pour porter une ombre (filets)


# --- Les habitants et les lumières ---------------------------------------------

func _people() -> void:
	for p: Array in _plan.get("people", []):
		var at := _frame * Vector3(p[1], 0, p[2])
		at.y = float(p[6]) if p.size() > 6 else (_data.height_at(at.x, at.z) if _data != null else 0.0)
		var who := ResidentView.new()
		_vp.add_child(who)
		var info := {"id": int(p[4]), "kind": p[0], "pos": at, "heading": (float(_plan.turn) if _data != null else 0.0) + deg_to_rad(p[3]) + PI, "health": 1.0}
		who.setup(info)
		who.apply(info)
		if p.size() > 5 and p[5] != "":
			who.work(p[5], info.heading, 0.35 * int(p[4]), info.pos + Basis(Vector3.UP, info.heading) * Vector3(0, 0.0, -0.75))
		for label: Node in who.find_children("*", "Label3D", true, false):
			label.visible = false


## Les dragons du plan, immobiles dans leur attitude.
func _host() -> void:
	for g: Dictionary in _plan.get("guests", []):
		var who: Node3D = load("res://src/view/dragon_view.gd").new()
		_vp.add_child(who)
		who.setup({"kind": g.kind, "pos": _frame * Vector3(g.at[0], g.at[1], g.at[2]), "heading": float(_plan.turn) + deg_to_rad(g.yaw) + PI})
		who.set_process(false)
		var pose: Dictionary = who._wanted(g.pose)
		pose.merge(g.get("more", {}), true)
		who._pose = pose
		for label: Node in who.find_children("*", "Label3D", true, false):
			label.visible = false
		_guests.append(who)


func _lights() -> void:
	for l: Array in _plan.get("lights", []):
		var lamp := OmniLight3D.new()
		lamp.position = _frame * Vector3(l[0], l[1], l[2])
		lamp.light_color = Color(l[3])
		lamp.omni_range = float(l[4])
		lamp.omni_attenuation = 1.2
		lamp.light_specular = 0.2
		lamp.set_meta("force", float(l[5]))
		lamp.set_meta("day", float(l[6]) if l.size() > 6 else 0.0)
		_vp.add_child(lamp)
		_lamps.append(lamp)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	for h: Array in _plan.get("halos", []):
		var halo := MeshInstance3D.new()
		halo.mesh = quad
		halo.material_override = _halo(Color(h[3]))
		halo.position = _frame * Vector3(h[0], h[1], h[2])
		halo.scale = Vector3.ONE * float(h[4])
		_vp.add_child(halo)
		_night.append(halo)
	for l: Array in _plan.get("pools", []):
		_pool(l)
	var strip := PlaneMesh.new()
	strip.size = Vector2.ONE
	strip.subdivide_depth = 15
	for l: Array in _plan.get("mirrors", []):
		var node := MeshInstance3D.new()
		node.mesh = strip
		var m := ShaderMaterial.new()
		m.shader = Shader.new()
		m.shader.code = MIRROR
		m.render_priority = 2                                       # après l'eau, elle-même transparente
		m.set_shader_parameter("tone", Color(l[3]))
		m.set_shader_parameter("force", float(l[4]))
		node.material_override = m
		node.position = _frame * Vector3(l[0], l[1], l[2])
		node.custom_aabb = AABB(Vector3.ONE * -300.0, Vector3.ONE * 600.0)
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_vp.add_child(node)
		_night.append(node)
	for f: Array in _plan.get("flames", []):
		var m := ShaderMaterial.new()
		m.render_priority = 2
		m.set_shader_parameter("size", float(f[3]))
		m.set_shader_parameter("cold", float(f[4]) if f.size() > 4 else 0.0)
		_banner(m, FIRE, f, 2.6 * float(f[3]))
	for f: Array in _plan.get("smokes", []):
		_smoke(f)


func _smoke(f: Array) -> void:
	var m := ShaderMaterial.new()
	m.render_priority = 1
	m.set_shader_parameter("base", float(f[3]))
	m.set_shader_parameter("high", float(f[4]))
	_banner(m, SMOKE, f, float(f[4]))
	_smokes.append(m)


## Pan de feu ou de fumée posé en f ; son shader le tourne vers la caméra et lui donne sa taille (reach au plus).
func _banner(m: ShaderMaterial, code: String, f: Array, reach: float) -> void:
	m.shader = Shader.new()
	m.shader.code = code
	m.set_shader_parameter("seed", fposmod(float(f[0]) * 1.7 + float(f[2]) * 2.3, 40.0))
	var node := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	node.mesh = quad
	node.material_override = m
	node.position = _frame * Vector3(f[0], f[1], f[2])
	node.custom_aabb = AABB(Vector3(-1, -0.1, -1) * reach, Vector3(2, 1.2, 2) * reach)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vp.add_child(node)


## Lueur posée au sol sous une lanterne : une nappe qui suit le relief (ou un plancher), ajoutée à l'image.
func _pool(l: Array) -> void:
	var flat := l.size() > 7
	var lift: float = float(l[6]) if l.size() == 7 else 0.0
	var at := _frame * Vector3(l[0], l[1], l[2])
	var floor_y: float = float(l[6]) if flat else (_data.height_at(at.x, at.z) + lift if _data != null else 0.0)
	if at.y - floor_y > 9.0 or (_data != null and floor_y < 0.0):
		return
	var r := float(l[4])
	var middle := Vector2(l[0], l[2])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDE := 8
	for iz in SIDE + 1:
		for ix in SIDE + 1:
			var q := middle + (Vector2(ix, iz) / SIDE * 2.0 - Vector2.ONE) * r
			if flat:                                                # le rond s'arrête au bord du plancher
				q = q.clamp(Vector2(l[7], l[9]), Vector2(l[8], l[10]))
			var p := _frame * Vector3(q.x, 0, q.y)
			p.y = (_data.height_at(p.x, p.z) + lift if _data != null and not flat else floor_y) + 0.07
			st.set_uv((q - middle) / (2.0 * r) + Vector2(0.5, 0.5))
			st.set_normal(Vector3.UP)
			st.add_vertex(p)
	for iz in SIDE:
		for ix in SIDE:
			var k := iz * (SIDE + 1) + ix
			for i: int in [k, k + 1, k + SIDE + 1, k + 1, k + SIDE + 2, k + SIDE + 1]:
				st.add_index(i)
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	var m := _halo(Color(l[3]), float(l[5]))
	m.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vp.add_child(node)
	_night.append(node)


func _halo(tone: Color, force := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.billboard_keep_scale = true
	m.disable_fog = true
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.12, 0.4, 1.0])
	ramp.colors = PackedColorArray([Color(tone, 0.75 * force), Color(tone, 0.34 * force), Color(tone, 0.10 * force), Color(tone, 0.0)])
	if force < 1.0:                                                 # au sol : un rond plus plat, sans point vif
		ramp.offsets = PackedFloat32Array([0.0, 0.25, 0.6, 1.0])
		ramp.colors = PackedColorArray([Color(tone, force), Color(tone, 0.72 * force), Color(tone, 0.24 * force), Color(tone, 0.0)])
	var dot := GradientTexture2D.new()
	dot.gradient = ramp
	dot.fill = GradientTexture2D.FILL_RADIAL
	dot.fill_from = Vector2(0.5, 0.5)
	dot.fill_to = Vector2(1.0, 0.5)
	dot.width = 128
	dot.height = 128
	m.albedo_texture = dot
	return m


# --- Les photos ------------------------------------------------------------------

func _shot(view: Dictionary, path: String) -> void:
	var from := _frame * Vector3(view.from[0], view.from[1], view.from[2])
	var to := _frame * Vector3(view.to[0], view.to[1], view.to[2])
	if view.get("sol", false) and _data != null:                    # hauteurs comptées du sol
		from.y = maxf(_data.height_at(from.x, from.z), 0.0) + float(view.from[1])
		to.y = maxf(_data.height_at(to.x, to.z), 0.0) + float(view.to[1])
	_cam.fov = float(view.get("fov", 50.0))
	_cam.look_at_from_position(from, to)
	var night := float(view.get("night", 0.0))
	if _ambience != null:
		_ambience.freeze({"hour": float(view.get("hour", 11.0)), "night": night, "rain": float(view.get("rain", 0.0)),
				"fog": float(view.get("fog", 0.0)), "cloud": float(view.get("cloud", 0.35)), "kind": "clair"})
	else:
		_studio_env.background_color = Color(0.62, 0.71, 0.76).lerp(Color(0.05, 0.09, 0.17), night)
		_studio_env.ambient_light_color = Color(0.66, 0.74, 0.84).lerp(Color(0.24, 0.34, 0.56), night)
		_studio_sun.light_energy = lerpf(1.15, 0.16, night)
		_studio_sun.light_color = Color(1.0, 0.95, 0.86).lerp(Color(0.62, 0.76, 1.0), night)
	for lamp in _lamps:
		lamp.light_energy = lerpf(lamp.get_meta("day"), lamp.get_meta("force"), night)
		lamp.visible = lamp.light_energy > 0.0
	for m in _smokes:
		m.set_shader_parameter("night", night)
	for node in _night:
		node.visible = night > 0.3
	for m in _glows:
		var g: Array = m.get_meta("glow")
		m.set_shader_parameter("glow", lerpf(float(g[0]), float(g[1]), night))
		m.set_shader_parameter("cold", float(m.get_meta("cold")) * (1.0 - night))
	for k in 12 if _ambience != null else 2:
		if _ambience != null:
			_ambience.update(12.0, 0.2, from - Vector3.UP * 900.0, from)
		await process_frame
	RenderingServer.render_loop_enabled = true
	for k in 4:
		if _ambience != null:
			_ambience.update(12.0, 0.03, from - Vector3.UP * 900.0, from)
		await process_frame
	await RenderingServer.frame_post_draw
	_vp.get_texture().get_image().save_png(path)
	RenderingServer.render_loop_enabled = false
	print("image ", view.name)
