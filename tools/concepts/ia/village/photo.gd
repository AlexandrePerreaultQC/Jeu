extends "res://tools/concepts/ia/lieux/lieux.gd"
## Photos du décor de village proposé, avec les matières et les lumières du jeu ; rien n'est importé ni changé dans le jeu.
## Une seule partie de Godot fait toutes les photos d'un plan :
##   xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path <jeu> \
##     -s tools/concepts/ia/village/photo.gd -- plan.json
##   sous la roche : la seule lumière est celle des lampes ("nuit": 1) et d'un fond sombre (« clarte » : combien de fois celui du jeu) ;
##     "jour": 0.4 : une part de soleil, pour une maquette ouverte ; "brume": 0.0 : sans la brume qui noie le fond ;
##   un modèle peut dire ses « rayons » : [x, y du haut, z, y du bas, rayon en haut, en bas, couleur, force], la lumière qui tombe d'un puits ;
##   "penombre": [demi-largeur, hauteur, z0, z1, nombre, voile] : le noir qui s'épaissit dans une galerie vue du dehors ;
## Plan : {"cour": dossier de cour.py, "images": dossier des matières, "photos": [ {…}, … ]}. Une photo :
##   "out", "size": [l, h] ; "nuit": 1 : la nuit, lanternes allumées ; "soir": 1 : le crépuscule du jeu, un soleil bas et les feux allumés ;
##   "teintes": {matière de feuillage: [r, v, b]} : une autre saison ;
##   ce qu'on voit : "modele": NN-k.json d'atelier.py (devant vers +z, posé sur y = 0), "sans": [parties à taire, leurs lumières avec elles], "ouvre": {partie: [x, y, z, tangage, cap, roulis]}, "glisse": [x, y, z] : tout le modèle déplacé ;
##     ou, tel que le jeu le montre aujourd'hui, "decor": clé de PlaceCatalog.PROPS ou d'aujourdhui.gd ; "avec": [[clé ou .json, x, y, z, cap, parties à taire, échelle], …] : d'autres choses à côté ;
##   d'où : "cap" (degrés, 0 : de face, 90 : de son côté droit), "plongee" (degrés vers le bas), "look": [x, y, z], "half" : demi-hauteur de l'image (m) ;
##     sans « look », la photo se cadre toute seule sur l'objet, avec "marge" ;
##   "riviere": {"pont": 18.0, "eau": -0.75, "piles": true} : une rivière coule sous un pont de cette longueur (l'eau et l'écume du jeu), entre ses berges, le long de z ;
##   "loin": 4 : pour un château, le pré et son horizon s'éloignent d'autant ; "clarte": 1.6 : une nuit plus claire, pour une pierre noire ;
##   "scene": 1 : dans un coin de cour, 2 : dans un pré (../nature/pre.py, « pre » du plan), 3 : sur le sable, 4 : sous la roche, avec "gens": [[sorte, x, z, cap, numéro, poste, y]] et "betes": [[sorte, x, z, cap, race]] (un boss aussi) ; sinon sur fond transparent, avec son ombre au sol ("nu": sans ombre).

const Aujourdhui := preload("res://tools/concepts/ia/village/aujourdhui.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const NatureModel := preload("res://src/view/nature_model.gd")
const NatureView := preload("res://src/view/nature_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const CreatureCatalog := preload("res://src/creatures/creature_catalog.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const IslandData := preload("res://src/world/island_data.gd")
const WaterView := preload("res://src/view/water_view.gd")
const RiverShader := preload("res://shaders/river.gdshader")
const Sky3D := preload("res://src/view/sky_settings.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const BuiltShader := preload("res://shaders/built.gdshader")
const Decor := preload("res://src/view/decor.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const CaveSettings := preload("res://src/view/cave_settings.gd")
## La lumière du jeu en plein jour et la nuit (sky_3d : MOMENTS).
const DAY := {"ambient": Color(0.600, 0.700, 0.755), "energy": 0.62, "sun": Color(0.970, 0.918, 0.810), "force": 1.02, "rim": 0.26}
const DUSK := {"ambient": Color(0.576, 0.627, 0.816), "energy": 0.74, "sun": Color(1.000, 0.640, 0.430), "force": 1.05, "rim": 0.42}
const NIGHT := {"ambient": Color(0.322, 0.408, 0.620), "energy": 0.34, "sun": Color(0.651, 0.769, 0.933), "force": 0.22, "rim": 0.10}
## Un feuillage découpé : éclairé comme la masse qui le porte (sa normale vaut des deux côtés), plein au loin, traversé par le soleil. Comme leaves.gdshader.
const LEAF := """
shader_type spatial;
render_mode cull_disabled, specular_disabled, diffuse_burley;
uniform sampler2D skin : source_color, filter_linear_mipmap, repeat_enable;
uniform float cut = 0.42;
uniform vec3 through = vec3(0.0);
uniform vec3 tint = vec3(1.0);
void fragment() {
	vec4 c = texture(skin, UV);
	vec2 texel = max(abs(dFdx(UV)), abs(dFdy(UV))) * vec2(textureSize(skin, 0));
	vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	float seen = smoothstep(0.10, 0.45, abs(dot(face, VIEW)));      // une carte vue par la tranche s'efface au lieu de faire une arête
	if (c.a * seen * (1.0 + 0.28 * max(0.0, log2(max(texel.x, texel.y)))) < cut) {
		discard;
	}
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	vec3 hue = c.rgb * tint * COLOR.rgb;
	ALBEDO = mix(vec3(dot(hue, vec3(0.3, 0.59, 0.11))), hue, 0.80);
	BACKLIGHT = through * c.rgb * 2.0 * COLOR.g;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
"""
const GROUND := """
shader_type spatial;
uniform sampler2D dirt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 haze : source_color;
uniform float bare = 1.9;           // rayon de la terre battue
uniform vec2 fade = vec2(4.0, 17.0); // où le sol se perd dans la brume
uniform vec3 soil = vec3(0.86, 0.82, 0.77);
uniform float shore = 0.0;           // une rivière : sous cette hauteur, la berge est de terre et de galets
uniform float wide = 1.0;            // vu de loin (un château) : les taches grandissent, le dessin de l'herbe s'efface
varying vec2 p;
varying float level;
void vertex() {
	p = VERTEX.xz;
	level = VERTEX.y;
}
void fragment() {
	float a = atan(p.y, p.x);
	float r = length(vec2(p.x * 0.80, p.y)) + 0.30 * sin(a * 3.0 + 1.3) + 0.16 * sin(a * 7.0 + 0.4) + 0.08 * sin(p.x * 5.1 + p.y * 3.3);
	float k = clamp((r - bare) / 0.75, 0.0, 1.0);
	vec3 d = texture(dirt, p / 1.7).rgb;
	vec3 g = texture(grass, p / 1.5).rgb;
	if (wide > 1.5) {
		g = mix(g, vec3(0.5) * (texture(grass, p / 23.0).rgb + textureLod(grass, p, 9.0).rgb), 0.86) * vec3(0.74, 0.80, 0.84);
	}
	vec2 q = p / wide;
	float bite = smoothstep(0.15, 0.85, k + (dot(g, vec3(0.33)) - dot(d, vec3(0.33))) * 0.9);
	if (shore < 0.0) {
		float edge = level + 0.10 * sin(p.x * 1.9 + p.y * 1.3) * sin(p.y * 0.8 - p.x * 0.5) + (dot(g, vec3(0.33)) - dot(d, vec3(0.33))) * 0.35;
		bite = min(bite, smoothstep(shore - 0.06, shore + 0.14, edge));
	}
	float patches = 0.88 + 0.12 * sin(q.x * 1.3 + 0.7) * sin(q.y * 1.7 + 2.0);
	ALBEDO = mix((bare > 50.0 ? mix(vec3(0.30), vec3(dot(d, vec3(0.33))), 0.42) : d) * soil, g * vec3(0.62, 0.70, 0.58), bite) * patches;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
	NORMAL_MAP = mix(texture(dirt_n, p / 1.7).xyz, texture(grass_n, p / 1.5).xyz, bite);
	if (bare <= 0.0) {                                                // le pré : de grandes taches plus sèches
		float dry = 0.5 + 0.5 * sin(q.x * 0.41 + 1.1) * sin(q.y * 0.53 + 0.4) + 0.2 * sin(q.x * 0.17 - q.y * 0.23);
		ALBEDO = mix(vec3(dot(ALBEDO, vec3(0.3, 0.59, 0.11))), ALBEDO, 0.62) * mix(vec3(1.02, 1.05, 1.04), vec3(1.24, 1.16, 0.98), clamp(dry, 0.0, 1.0));
	}
	float far = smoothstep(fade.x, fade.y, length(p));
	ALBEDO *= 1.0 - far;
	EMISSION = haze * far;
}
"""
const BEAM := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 tone : source_color;
uniform float force = 0.3;
void fragment() {
	float side = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 1.7);
	float along = 0.62 + 0.38 * sin(UV.x * 75.0 + 1.3) * sin(UV.x * 31.0 + 0.4);
	ALBEDO = tone * force * side * along * smoothstep(1.0, 0.25, UV.y) * smoothstep(0.0, 0.06, UV.y);
	ALPHA = 1.0;
}
"""
const LENS := 18.0

var _shared := {}      ## images, matières et mailles déjà lues
var _stay: Array = []  ## ce qui reste d'une photo à l'autre
var _env := Environment.new()
var _sun := DirectionalLight3D.new()
var _rim := DirectionalLight3D.new()
var _yard: Array[Node3D] = []
var _meadow: Array[Node3D] = []
var _haze: ShaderMaterial
var _field: ShaderMaterial
var _leaf := Shader.new()
var _back: StandardMaterial3D
var _plan_of := {}     ## tout le plan
var _view: Dictionary


func _run() -> void:
	await process_frame
	_plan_of = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	RenderingServer.render_loop_enabled = false
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_vp)
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = _env
	_sun.shadow_enabled = true
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_sun.directional_shadow_max_distance = 40.0
	_sun.shadow_blur = 1.4
	_rim.light_color = Color(0.72, 0.84, 1.0)
	_cam = Camera3D.new()
	_cam.near = 0.2
	_cam.far = 400.0
	for node: Node in [world, _sun, _rim, _cam]:
		_vp.add_child(node)
	_cam.make_current()
	_leaf.code = LEAF
	_set_yard()
	if _plan_of.has("pre"):
		_set_meadow()
	_stay = _vp.get_children()
	for shot: Dictionary in _plan_of.photos:
		await _photo(shot)
	quit()


func _photo(shot: Dictionary) -> void:
	for node in _vp.get_children():
		if not node in _stay:
			node.free()
	_night.clear()
	_lamps.clear()
	_smokes.clear()
	_glows.clear()
	_view = shot
	var scene: bool = shot.get("scene", 0) > 0
	var night: float = 0.75 if shot.has("soir") else shot.get("nuit", 0)
	_vp.size = Vector2i(int(shot.size[0]), int(shot.size[1]))
	_vp.transparent_bg = not scene
	_env.background_mode = Environment.BG_COLOR if scene else Environment.BG_CLEAR_COLOR
	var where := int(shot.get("scene", 0))
	for node in _yard:
		node.visible = where == 1
	for node in _meadow:
		node.visible = where == 2 or where == 3 and not node.has_meta("herbes")
	_mow(shot.get("creux", []))
	if _field != null:
		_field.set_shader_parameter("bare", 100.0 if where == 3 else -100.0)
		_field.set_shader_parameter("soil", Vector3(1.30, 1.20, 1.02) if where == 3 else Vector3(0.86, 0.82, 0.77))
		var off := maxf(1.0, float(shot.get("loin", 1.0)))
		_field.set_shader_parameter("fade", Vector2(16.0, 62.0) * off)
		_field.set_shader_parameter("wide", off)
		_cam.far = 400.0 * off
		for node in _meadow:
			if node.has_meta("lointain"):
				node.scale = Vector3.ONE * off
	var shown := []
	if shot.has("modele"):
		var slid: Array = shot.get("glisse", [0, 0, 0])
		shown = _model(shot.modele, Transform3D(Basis.IDENTITY, Vector3(slid[0], slid[1], slid[2])), shot.get("sans", []), shot.get("ouvre", {}), not scene and not shot.has("nu") or scene)
	elif shot.has("decor"):
		shown = [_today(shot.decor, Transform3D.IDENTITY, float(shot.get("teinte", 0.3)))]
	for more: Array in shot.get("avec", []):
		var place := Transform3D(Basis(Vector3.UP, deg_to_rad(more[4])).scaled(Vector3.ONE * (float(more[6]) if more.size() > 6 else 1.0)), Vector3(more[1], more[2], more[3]))
		if String(more[0]).ends_with(".json"):
			shown.append_array(_model(more[0], place, more[5] if more.size() > 5 else [], {}, true))
		else:
			shown.append(_today(more[0], place, 0.3))
	var turned := Basis(Vector3.UP, deg_to_rad(float(shot.get("cap", 25)))) * Basis(Vector3.RIGHT, -deg_to_rad(float(shot.get("plongee", 12))))
	_light(turned, night, scene)
	if _field != null:
		_field.set_shader_parameter("shore", -0.34 if shot.has("riviere") else 0.0)
	if shot.has("riviere"):
		_river(shot.riviere, night)
	if shot.has("penombre"):
		_dim(shot.penombre)
	for p: Array in shot.get("gens", []):
		_someone(p)
	for p: Array in shot.get("betes", []):
		_beast(p)
	await _aim(shot, shown, turned)


## Le soleil se place selon la caméra pour éclairer les deux faces qu'elle voit (« soleil » : son écart à la caméra, en degrés).
func _light(turned: Basis, night: float, scene: bool) -> void:
	var evening: bool = _view.has("soir")
	var mood := DUSK if evening else {}
	for key: String in DAY if not evening else {}:
		mood[key] = lerp(DAY[key], NIGHT[key], night)
	_env.ambient_light_color = mood.ambient
	_env.ambient_light_energy = mood.energy * (1.0 if scene else 1.18) * float(_view.get("clarte", 1.0))
	_env.fog_enabled = false
	_sun.light_color = mood.sun
	_sun.light_energy = mood.force * float(_view.get("clarte", 1.0))
	_rim.light_energy = mood.rim
	_rim.light_color = Color(1.0, 0.62, 0.47) if evening else Color(0.72, 0.84, 1.0)
	var heading := turned.get_euler().y
	var side := (floorf(heading / (PI / 2.0)) + 0.5) * PI / 2.0      # entre les deux faces que l'on voit : les deux sont éclairées
	var from: float = heading + deg_to_rad(_view.soleil) if _view.has("soleil") else lerp_angle(heading, side + 0.20 * signf(heading - side), 0.85)
	_sun.basis = Basis(Vector3.UP, from) * Basis(Vector3.RIGHT, deg_to_rad(-20 if evening else -42))
	_rim.basis = Basis(Vector3.UP, heading + deg_to_rad(152)) * Basis(Vector3.RIGHT, deg_to_rad(-24))
	var sky := "soir" if evening else ("nuit" if night > 0.5 else "horizon")
	_back.albedo_texture = _picture(sky)
	for ground in [_haze, _field]:
		if ground != null:
			ground.set_shader_parameter("haze", _shared["brume:" + sky])
	var seasons: Dictionary = _view.get("teintes", {})
	for m: ShaderMaterial in _shared.values().filter(func(x: Variant) -> bool: return x is ShaderMaterial and x.shader == _leaf):
		var t: Array = seasons.get(m.resource_name, [1.0, 1.0, 1.0])
		m.set_shader_parameter("tint", Vector3(t[0], t[1], t[2]))
	_env.background_color = Color(0.62, 0.71, 0.76).lerp(Color(0.045, 0.065, 0.10), night)
	if int(_view.get("scene", 0)) == 4:
		_underground()
	for lamp in _lamps:
		lamp.light_energy = lerpf(lamp.get_meta("day"), lamp.get_meta("force"), night)
		lamp.visible = lamp.light_energy > 0.0
	for node in _night:
		node.visible = night > 0.3 and scene
	for m in _smokes:
		m.set_shader_parameter("night", night)
	for m: ShaderMaterial in _shared.values().filter(func(x: Variant) -> bool: return x is ShaderMaterial and x.has_meta("glow")):
		var g: Array = m.get_meta("glow")
		m.set_shader_parameter("glow", lerpf(float(g[0]), float(g[1]), night))
		m.set_shader_parameter("cold", float(m.get_meta("cold")) * (1.0 - night))


## L'ambiance du jeu au fond d'une grotte : ni ciel ni soleil, et l'air qui s'assombrit au loin.
func _underground() -> void:
	var deep := CaveSettings.AMBIENT
	_env.ambient_light_color = deep.color
	_env.ambient_light_energy = deep.energy * float(_view.get("clarte", 1.0))
	_env.background_color = deep.haze
	_env.fog_enabled = true
	_env.fog_light_color = deep.haze
	_env.fog_density = 0.012 * float(_view.get("brume", 1.0))
	_env.fog_sky_affect = 0.0
	_sun.light_energy = DAY.force * float(_view.get("jour", 0.0))
	_rim.light_energy = 0.0


## Des voiles noirs dans la galerie : vue du plein jour, on n'en devine que l'entrée.
func _dim(spec: Array) -> void:
	for k in int(spec[4]):
		var veil := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(float(spec[0]) * 2.0, float(spec[1]))
		veil.mesh = quad
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(0.035, 0.040, 0.055, float(spec[5]))
		veil.material_override = m
		veil.position = Vector3(0, float(spec[1]) * 0.5, lerpf(float(spec[2]), float(spec[3]), k / maxf(1.0, spec[4] - 1.0)))
		veil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_vp.add_child(veil)


func _aim(shot: Dictionary, shown: Array, turned: Basis) -> void:
	var half := float(shot.get("half", 1.0))
	var lens := float(shot.get("lentille", LENS))
	var ratio := float(shot.size[1]) / float(shot.size[0])
	var target := Vector3.ZERO
	var away := 1.0
	if shot.has("look"):
		target = Vector3(shot.look[0], shot.look[1], shot.look[2])
		away = half / tan(deg_to_rad(lens) / 2.0)
	else:                                                          # cadrer sur ce que la caméra voit : trois passes suffisent
		var spots := PackedVector3Array()
		for node: Node3D in shown:
			for one: Node in [node] + node.find_children("*", "GeometryInstance3D", true, false):
				var many := one as MultiMeshInstance3D
				var mesh: Mesh = many.multimesh.mesh if many != null else one.get("mesh")
				if mesh == null:
					continue
				var at: Transform3D = one.global_transform * (many.multimesh.get_instance_transform(0) if many != null else Transform3D.IDENTITY)
				for s in mesh.get_surface_count():
					var all: PackedVector3Array = mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
					for i in range(0, all.size(), maxi(1, all.size() / 4000)):
						spots.append(at * all[i])
		var low := Vector3.INF
		var high := -Vector3.INF
		for v in spots:
			low = low.min(turned.inverse() * v)
			high = high.max(turned.inverse() * v)
		target = turned * ((low + high) * 0.5)
		away = maxf(high.y - low.y, (high.x - low.x) * ratio) * 0.5 / tan(deg_to_rad(lens) / 2.0) + (high.z - low.z) * 0.5
		for k in 4:
			var a := Vector2.INF
			var b := -Vector2.INF
			for v in spots:
				var q := turned.inverse() * (v - target)
				a = a.min(Vector2(q.x, q.y) / (away - q.z))
				b = b.max(Vector2(q.x, q.y) / (away - q.z))
			target += turned * Vector3((a.x + b.x) * 0.5, (a.y + b.y) * 0.5, 0) * away
			away *= maxf(b.y - a.y, (b.x - a.x) * ratio) * 0.5 * float(shot.get("marge", 1.08)) / tan(deg_to_rad(lens) / 2.0)
		if shot.has("decale"):                                     # glisser l'image, en parts de sa demi-hauteur
			target += turned * Vector3(shot.decale[0], shot.decale[1], 0) * away * tan(deg_to_rad(lens) / 2.0)
	_cam.fov = lens
	_cam.near = clampf(away * 0.05, 0.02, 0.5)
	_cam.transform = Transform3D(turned, target + turned.z * away)
	_sun.directional_shadow_max_distance = away + maxf(9.0, half * 4.0 if int(shot.get("scene", 0)) >= 2 else 0.0)
	for k in 3:
		await process_frame
	RenderingServer.render_loop_enabled = true
	for k in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	_vp.get_texture().get_image().save_png(shot.out)
	RenderingServer.render_loop_enabled = false


# --- Ce qu'on photographie -----------------------------------------------------------------------------------

func _model(path: String, place: Transform3D, without: Array, opened: Dictionary, shadow: bool) -> Array[MeshInstance3D]:
	if not _shared.has(path):
		var card: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		_plan = card
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_file(card.glb, state)
		var read := doc.generate_scene(state)
		var parts := {}
		for node: MeshInstance3D in read.find_children("*", "MeshInstance3D", true, false):
			for s in node.mesh.get_surface_count():
				node.mesh.surface_set_material(s, _matter(node.mesh.surface_get_material(s).resource_name))
			parts[String(node.name)] = node.mesh
		read.free()
		_shared[path] = {"card": card, "parts": parts}
	var card: Dictionary = _shared[path].card
	var out: Array[MeshInstance3D] = []
	for part: String in _shared[path].parts:
		if part in without:
			continue
		var node := MeshInstance3D.new()
		node.mesh = _shared[path].parts[part]
		node.transform = place
		if opened.has(part):
			var o: Array = opened[part]
			node.transform = place * Transform3D(Basis.from_euler(Vector3(deg_to_rad(o[3]), deg_to_rad(o[4]), deg_to_rad(o[5]))), Vector3(o[0], o[1], o[2]))
		_vp.add_child(node)
		out.append(node)
	if shadow and card.has("ombre"):
		_ground_shadow(card.ombre, place)
	_plan = _lit(card, without)
	_frame = place
	_lights()
	for ray: Array in card.get("rayons", []):
		_beam(ray)
	_frame = Transform3D.IDENTITY
	return out


## La carte du modèle sans les lumières ni les flammes des parties tues (« de » : la partie de chacune).
func _lit(card: Dictionary, without: Array) -> Dictionary:
	if without.is_empty() or not card.has("de"):
		return card
	var out := card.duplicate()
	for kind: String in card.de:
		var names: Array = card.de[kind]
		out[kind] = range(names.size()).filter(func(i: int) -> bool: return names[i] not in without).map(func(i: int) -> Array: return card[kind][i])
	return out


## L'ombre douce de l'objet contre le sol (atelier.py la calcule : « ombre » : [image, x0, x1, z0, z1]).
func _ground_shadow(shade: Array, place: Transform3D) -> void:
	var node := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(shade[2] - shade[1], shade[4] - shade[3])
	node.mesh = plane
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.02, 0.022, 0.03, 0.92)
	m.albedo_texture = ImageTexture.create_from_image(Image.load_from_file(shade[0]))
	node.material_override = m
	node.transform = place * Transform3D(Basis.IDENTITY, Vector3((shade[1] + shade[2]) * 0.5, 0.004, (shade[3] + shade[4]) * 0.5))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vp.add_child(node)


## Un rayon de jour dans l'air poussiéreux : un cône qui s'efface vers le bas et sur ses bords.
func _beam(ray: Array) -> void:
	var node := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.height = float(ray[1]) - float(ray[3])
	cone.top_radius = float(ray[4])
	cone.bottom_radius = float(ray[5])
	cone.radial_segments = 40
	cone.cap_top = false
	cone.cap_bottom = false
	node.mesh = cone
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = BEAM
	m.render_priority = 3
	m.set_shader_parameter("tone", Color(ray[6]))
	m.set_shader_parameter("force", float(ray[7]))
	node.material_override = m
	node.position = _frame * Vector3(ray[0], (float(ray[1]) + float(ray[3])) * 0.5, ray[2])
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vp.add_child(node)


## Ce que le jeu montre aujourd'hui à cette place.
func _today(key: String, place: Transform3D, tint: float) -> Node3D:
	var plants := Aujourdhui.plants(key)
	if not plants.is_empty():
		return _planted(plants, place)
	if not _shared.has("bati"):
		var walls := ShaderMaterial.new()
		walls.shader = BuiltShader
		Decor.dress(walls, Surface.BUILT)
		Decor.dress(walls, Decor.WALLS)
		_shared["bati"] = walls
	var mb := MeshBuilder.new()
	var glow := MeshBuilder.new()
	if PropLooks.PROPS.has(key):                                    # un objet déjà refait : le modèle du jeu
		var prop := MeshInstance3D.new()
		prop.transform = place
		_vp.add_child(prop)
		PropModel.build(prop, PropLooks.of(key, PropLooks.Styles.MIST))
		return prop
	if PlaceCatalog.PROPS.has(key):
		var entry: Dictionary = PlaceCatalog.PROPS[key]
		HomeMesh.build_prop(mb, Transform3D.IDENTITY, entry.shape, entry.size, tint)
	else:
		Aujourdhui.build(key, mb, glow)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(_shared["bati"])
	if not glow.is_empty():
		var lit := StandardMaterial3D.new()
		lit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		lit.vertex_color_use_as_albedo = true
		var lamp := MeshInstance3D.new()
		lamp.mesh = glow.mesh(lit)
		node.add_child(lamp)
	for one: Array in Aujourdhui.models(key):
		var holder := Node3D.new()
		holder.transform = one[1]
		node.add_child(holder)
		PropModel.build(holder, one[0])
	node.transform = place
	_vp.add_child(node)
	return node


## Des arbres, des rochers, des cultures : leur forme de près, à toute distance, qui porte son ombre.
func _planted(plants: Array[Array], place: Transform3D) -> Node3D:
	var whole := Node3D.new()
	for one: Array in plants:
		var mesh := NatureModel.form(one[0], 0)
		for k in mesh.get_surface_count():
			var material: ShaderMaterial = mesh.surface_get_material(k)
			material.set_shader_parameter("near_reach", 0.0)
			material.set_shader_parameter("span", Vector4(-2.0, -1.0, NatureModel.FOREVER, NatureModel.FOREVER * 2.0))
			material.set_shader_parameter("shade", Vector2(-2.0, NatureModel.FOREVER))
		var part := NatureView.part(mesh)
		NatureView.fill(part, NatureView.record({"at": one[1], "tint": Color.WHITE, "slope": Vector2.ZERO}), AABB(-Vector3.ONE * 40.0, Vector3.ONE * 80.0))
		part.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		whole.add_child(part.node)
	whole.transform = place
	_vp.add_child(whole)
	return whole


func _someone(p: Array) -> void:
	var who := ResidentView.new()
	_vp.add_child(who)
	var info := {"id": int(p[4]), "kind": p[0], "pos": Vector3(p[1], p[6] if p.size() > 6 else 0.0, p[2]), "heading": deg_to_rad(p[3]) + PI, "health": 1.0}
	if p.size() > 7:                                             # ce que le serveur dirait de plus de lui : {"wake": 0} assoit le seigneur sur son trône
		info.merge(p[7], true)
	who.setup(info)
	who.apply(info)
	if p.size() > 5 and p[5] != "":
		who.work(p[5], info.heading, 0.35 * int(p[4]), info.pos + Basis(Vector3.UP, info.heading) * Vector3(0, 0.0, -0.75))
	for label: Node in who.find_children("*", "Label3D", true, false):
		label.visible = false


func _beast(p: Array) -> void:
	var boss: bool = CreatureCatalog.KINDS.get(p[0], {}).has("figure")
	var beast: Node3D = BossView.new() if boss else AnimalView.new()
	_vp.add_child(beast)
	beast.setup({"id": 1, "kind": p[0], "pos": Vector3(p[1], 0.0, p[2]), "heading": deg_to_rad(p[3]) + PI, "health": 1.0, "speed": 0.0, "breed": int(p[4]) if p.size() > 4 else 0})
	if not _view.has("nuit") and not _view.has("soir"):
		for lamp: Light3D in beast.find_children("*", "Light3D", true, false):
			lamp.visible = false
	for label: Node in beast.find_children("*", "Label3D", true, false):
		label.visible = false


# --- Matières, coin de cour et pré --------------------------------------------------------------------------------------

func _matter(name: String) -> Material:
	if not _shared.has("m:" + name):
		_shared["m:" + name] = _paint(name)
	return _shared["m:" + name]


func _paint(name: String) -> Material:
	var set_up: Dictionary = _plan.paints.get(name, {})
	if not set_up.has("leaf"):
		return super._paint(name)
	var m := ShaderMaterial.new()
	m.resource_name = name
	m.shader = _leaf
	m.set_shader_parameter("skin", _image(name, "a"))
	m.set_shader_parameter("cut", float(set_up.cut))
	m.set_shader_parameter("through", Vector3(set_up.leaf[0], set_up.leaf[1], set_up.leaf[2]))
	return m


func _image(name: String, suffix: String, bumps := false) -> Texture2D:
	var key := "%s_%s" % [name, suffix]
	if not _shared.has(key):
		_shared[key] = super._image(name, suffix, bumps)
	return _shared[key]


func _picture(name: String) -> Texture2D:
	if not _shared.has(name):
		var picture := Image.load_from_file("%s/%s.png" % [_plan_of.cour, name])
		_shared[name] = ImageTexture.create_from_image(picture)
		var tone := Color.BLACK                                    # le sol se perd dans la couleur du bas de l'image
		for k in 64:
			tone += picture.get_pixel(k * picture.get_width() / 64, int(picture.get_height() * 0.815)) / 64.0
		_shared["brume:" + name] = tone
	return _shared[name]


func _set_yard() -> void:
	_plan = {"images": _plan_of.images, "paints": {}}
	_haze = ShaderMaterial.new()
	_haze.shader = Shader.new()
	_haze.shader.code = GROUND
	for pair: Array in [["dirt", "terre", "a"], ["grass", "gazon", "a"], ["dirt_n", "terre", "n"], ["grass_n", "gazon", "n"]]:
		_haze.set_shader_parameter(pair[0], _image(pair[1], pair[2], pair[2] == "n"))
	_ground(_yard, _haze, 60.0)
	_back = StandardMaterial3D.new()                              # le lointain : un rouleau peint, derrière tout
	_back.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_back.cull_mode = BaseMaterial3D.CULL_DISABLED
	_back.disable_fog = true
	_horizon(_yard, 1.0)
	for node in _model(_plan_of.cour + "/cour.json", Transform3D.IDENTITY, [], {}, false):
		if String(node.name).begins_with("herbes") or node.mesh.surface_get_material(0).resource_name == "herbe":
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_yard.append(node)


## Un pré ouvert, trois fois plus grand que la cour : pour les arbres, les rochers, les bâtiments.
func _set_meadow() -> void:
	_field = _haze.duplicate()
	_field.set_shader_parameter("bare", -100.0)
	_field.set_shader_parameter("fade", Vector2(16.0, 62.0))
	_ground(_meadow, _field, 1600.0)
	_horizon(_meadow, 3.6)
	for node in _model(_plan_of.pre + "/pre.json", Transform3D.IDENTITY, [], {}, false):
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.set_meta("semis", true)
		if node.mesh.surface_get_material(0).resource_name == "herbe":
			node.set_meta("herbes", true)
		_meadow.append(node)


## Retire du pré les brins et les cailloux qui pousseraient dans la maison photographiée ; creux : [x0, x1, z0, z1], ou rien.
func _mow(hollow: Array) -> void:
	for node in _meadow:
		if not node.has_meta("semis"):
			continue
		if not node.has_meta("entier"):
			node.set_meta("entier", node.mesh)
		var whole: Mesh = node.get_meta("entier")
		if node.get_meta("creux", []) == hollow:
			continue
		node.set_meta("creux", hollow)
		if hollow.is_empty():
			node.mesh = whole
			continue
		var a := whole.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var f: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var kept := PackedInt32Array()
		for i in range(0, f.size(), 3):
			var p := v[f[i]]
			if p.x < hollow[0] or p.x > hollow[1] or p.z < hollow[2] or p.z > hollow[3]:
				kept.append_array([f[i], f[i + 1], f[i + 2]])
		a[Mesh.ARRAY_INDEX] = kept
		var mown := ArrayMesh.new()
		mown.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		mown.surface_set_material(0, whole.surface_get_material(0))
		node.mesh = mown


func _ground(into: Array[Node3D], skin: Material, wide: float) -> void:
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(wide, wide)
	plane.material = skin
	ground.mesh = plane
	_vp.add_child(ground)
	into.append(ground)


func _horizon(into: Array[Node3D], scale: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDES := 48
	for k in SIDES + 1:
		for ring: Array in [[28.0, -1.95, 1.0], [28.0, 8.45, 0.002], [2.0, 30.0, 0.002]]:   # le rouleau, puis un dôme de la couleur du haut
			var a := TAU * k / SIDES
			st.set_uv(Vector2(0.004 + 0.992 * pingpong(4.0 * k / SIDES, 1.0), ring[2])) # l'image et son reflet, tour à tour : aucune couture
			st.add_vertex(Vector3(sin(a) * ring[0], ring[1], cos(a) * ring[0]) * scale)
	for k in SIDES:
		for i: int in [0, 1, 3, 1, 4, 3, 1, 2, 4, 2, 5, 4]:
			st.add_index(k * 3 + i)
	var far := MeshInstance3D.new()
	far.mesh = st.commit()
	far.material_override = _back
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	far.set_meta("lointain", true)
	_vp.add_child(far)
	into.append(far)


# --- Une rivière et ses berges -------------------------------------------------------------------------------------------

const BED := [Vector2(0.0, -1.75), Vector2(1.8, -1.70), Vector2(3.2, -1.55), Vector2(4.4, -1.34), Vector2(5.4, -1.10), Vector2(6.4, -0.78),
		Vector2(7.4, -0.44), Vector2(8.3, -0.16), Vector2(9.1, -0.02), Vector2(9.8, 0.0)]   ## (écart au milieu, hauteur) sous un pont de 18 m, comme dans le jeu
const RAISED := 40.0      ## l'eau du jeu se tait sous le niveau de la mer : son shader la croit plus haut


## Le milieu de la rivière, qui serpente loin du pont.
static func _bend(z: float) -> float:
	return 7.0 * smoothstep(9.0, 46.0, absf(z)) * sin(z * 0.045 + 0.5 * signf(z))


static func _bed(off: float, wider: float) -> float:
	var a := maxf(absf(off) - wider, 0.0)
	for k in BED.size() - 1:
		if a < BED[k + 1].x:
			return lerpf(BED[k].y, BED[k + 1].y, (a - BED[k].x) / (BED[k + 1].x - BED[k].x))
	return 0.0


func _river(spec: Dictionary, night: float) -> void:
	var wider := (float(spec.pont) - 18.0) * 0.5
	for node in _meadow:
		if node is MeshInstance3D and node.mesh is PlaneMesh:
			node.visible = false
	# Le sol, creusé : le même pré, en mailles serrées près de l'eau.
	var key := "berges:%.1f" % wider
	if not _shared.has(key):
		var xs: Array[float] = []
		for x: float in [-800.0, -200.0, -90.0, -50.0, -34.0, -26.0, -20.0, -16.5, -14.0]:
			xs.append(x - wider)
		var x0 := -12.5 - wider
		while x0 < 12.6 + wider:
			xs.append(x0)
			x0 += 0.5
		for x: float in [14.0, 16.5, 20.0, 26.0, 34.0, 50.0, 90.0, 200.0, 800.0]:
			xs.append(x + wider)
		var zs: Array[float] = [-800.0, -300.0]
		for k in 141:
			zs.append((k - 70) * (1.0 + absf(k - 70) * 0.012))
		zs.append_array([300.0, 800.0])
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for z in zs:
			for x in xs:
				var h := _bed(x, wider)
				var rough := smoothstep(0.0, -0.35, h) * (0.09 * sin(x * 1.7 + z * 0.9) * sin(z * 1.3 - x * 0.6) + 0.05 * sin(x * 3.1 - z * 2.3))
				st.set_uv(Vector2(x, z))
				st.add_vertex(Vector3(x + _bend(z), h + rough, z))
		for i in zs.size() - 1:
			for j in xs.size() - 1:
				var a := i * xs.size() + j
				for q: int in [a, a + 1, a + xs.size(), a + 1, a + xs.size() + 1, a + xs.size()]:
					st.add_index(q)
		st.generate_normals()
		st.generate_tangents()
		_shared[key] = st.commit()
		# Une île vide, avec cette seule rivière : la vue de l'eau du jeu fait le reste.
		var land := IslandData.new()
		const N := IslandData.N
		land.heights.resize(N * N)
		land.heights.fill(RAISED)
		for i in range(N / 2 - 40, N / 2 + 41):
			for j in range(N / 2 - 14, N / 2 + 15):
				var at := land.cell_pos(i * N + j)
				land.heights[i * N + j] = RAISED + _bed(at.x - _bend(at.y), wider)
		var line := PackedVector3Array()
		for k in 81:
			var z := (k - 40) * 3.0
			line.append(Vector3(_bend(z), RAISED + float(spec.eau), z))
		land.rivers = [{"points": line, "width": 9.0 + wider * 2.0}]
		if spec.get("piles", true):
			land.bridges = [{"pos": Vector3(0, RAISED + float(spec.eau) + 0.9, 0), "rot": 0.0, "length": float(spec.pont)}]
		_shared["eau:" + key] = land
	var ground := MeshInstance3D.new()
	ground.mesh = _shared[key]
	ground.material_override = _field
	_vp.add_child(ground)
	var water := WaterView.new()
	_vp.add_child(water)
	water.setup(_shared["eau:" + key], true)
	water.get_node("Mer").free()
	water.position.y = -RAISED
	var high := Shader.new()                                        # le même shader, qui se croit à sa hauteur d'île
	high.code = RiverShader.code.replace("world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;", "world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz + vec3(0.0, %.1f, 0.0);" % RAISED) \
			.replace("CAMERA_POSITION_WORLD - world", "CAMERA_POSITION_WORLD + vec3(0.0, %.1f, 0.0) - world" % RAISED)
	for node in water.get_children():
		var mesh: Mesh = node.mesh
		for k in mesh.get_surface_count():
			var m: ShaderMaterial = mesh.surface_get_material(k)
			if m.shader == RiverShader:
				m.shader = high
	var now: Dictionary = Sky3D.blend(Sky3D.MOMENTS.day, Sky3D.MOMENTS.night, night)
	water.set_sky({"horizon": now.low, "top": now.top, "dir": _sun.basis.z, "color": now.sun, "glint": 0.5 * (1.0 - night), "rain": 0.0, "night": night})
