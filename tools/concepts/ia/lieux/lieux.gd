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
##   lights : [[x, y, z, couleur, portée, force]] ; halos : [[x, y, z, couleur, rayon]] ; flames : [[x, y, z, taille]] ;
##   pools : [[x, y, z, couleur, rayon, force, (hauteur du plancher)]] lueurs posées au sol la nuit, comme dans le jeu ;
##   trees : [[sorte, x, z, cap, taille]] ; people : [[sorte, x, z, cap, numéro, poste]] ;
##   views : [{name, from, to, fov, hour, night, fog, cloud}] ; studio : sans l'île, sur un sol nu (essais rapides).

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const HaloShader := preload("res://shaders/light_halo.gdshader")
const FlameShader := preload("res://shaders/flame.gdshader")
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
void fragment() {
	vec4 c = texture(image, UV) * COLOR;
	ALBEDO = c.rgb * 0.55;
	float edge = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
	EMISSION = c.rgb * (glow + rim * edge);
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = texture(bumps, UV).xyz;
	NORMAL_MAP_DEPTH = bump;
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
			who.work(p[5], info.heading, 0.35 * int(p[4]))
		for label: Node in who.find_children("*", "Label3D", true, false):
			label.visible = false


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
	for f: Array in _plan.get("flames", []):
		var flame := MeshInstance3D.new()
		flame.mesh = LightsView.flame_mesh()
		var m := ShaderMaterial.new()
		m.shader = FlameShader
		flame.material_override = m
		flame.position = _frame * Vector3(f[0], f[1], f[2])
		flame.scale = Vector3.ONE * float(f[3])
		_vp.add_child(flame)


## Lueur posée au sol sous une lanterne : une nappe qui suit le relief, ajoutée à l'image.
func _pool(l: Array) -> void:
	var at := _frame * Vector3(l[0], l[1], l[2])
	var floor_y := float(l[6]) if l.size() > 6 else INF
	if floor_y == INF:
		floor_y = _data.height_at(at.x, at.z) if _data != null else 0.0
		if at.y - floor_y > 9.0:
			return
	var r := float(l[4])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDE := 8
	for iz in SIDE + 1:
		for ix in SIDE + 1:
			var u := Vector2(ix, iz) / SIDE
			var p := Vector3(at.x + (u.x * 2.0 - 1.0) * r, 0, at.z + (u.y * 2.0 - 1.0) * r)
			p.y = (_data.height_at(p.x, p.z) if _data != null and l.size() <= 6 else floor_y) + 0.07
			st.set_uv(u)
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
	for node in _night:
		node.visible = night > 0.3
	for m in _glows:
		var g: Array = m.get_meta("glow")
		m.set_shader_parameter("glow", lerpf(float(g[0]), float(g[1]), night))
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
