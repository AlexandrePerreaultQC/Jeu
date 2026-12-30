extends "res://tools/concepts/ia/village/photo.gd"
## Photos des animaux proposés (134 à 136), avec la peinture, la lumière et les décors du village (../village/photo.gd).
## Se lance dans une copie du jeu préparée par copie.py ; planche.py écrit les plans. Une photo a les clés de village/photo.gd, plus :
##   "animaux": [{"fiche": nom.json, "pose": "repos" ou une pose de la fiche, "at": [x, y, z], "cap": degrés (0 : face à nous),
##     "echelle", "penche": [tangage, roulis] degrés, "sans": [pièces]}] : un modèle, dans une pose toute faite ;
##   "vivants": [{"sorte": "sheep" ou "dog", "fiche", "at", "cap", "allure": m/s, "phase", "acte": clé de Manners.ACTS, "secondes",
##     "regard": radians, "id"}] : la même bête, menée par le vrai mouvement du jeu ;
##   "jeu": [[sorte, x, y, z, cap, choix, "vole"]] : ce que le jeu montre aujourd'hui (sheep, hen, dog, gull, crow, sparrow, pigeon, fish) ;
##   "scene": 4 : un sol nu de studio, 5 : le ciel, vu d'en bas ou de côté, 6 : l'eau claire (surface à y = 0), sur du sable ;
##   "fond": [r, v, b] du studio.

const Wildlife := preload("res://src/view/wildlife_view.gd")
const Birds := preload("res://src/view/wildlife_catalog.gd")
const Yard := preload("res://src/view/village_life_catalog.gd")
const SheepMesh := preload("res://src/view/sheep_mesh.gd")
const PartsShader := preload("res://shaders/body.gdshader")
const Bodies := preload("res://src/view/body_parts.gd")
const ZONES := {"metal": 7.0, "lueur": 8.0} ## comme graver.gd : par le début du nom de la matière
const STEP := 1.0 / 60.0
const EARTH := [Color(0.225, 0.225, 0.185), Color(0.30, 0.29, 0.235)] ## le sol du studio : deux teintes mêlées
const SAND := [Color(0.42, 0.37, 0.27), Color(0.56, 0.50, 0.37)]
const POOL := 0.75 ## profondeur de l'eau (m)
const SHEEP_TODAY := {"coat": Color(0.88, 0.86, 0.79), "leg": 0.40, "long": 0.95, "wide": 0.55, "deep": 0.50, "hump": 0.02, "neck": [0.15, 0.13], "thick": 0.09}
const SHEEP_LEGS := {"avant": [0.221, 0.46, -0.342, 0.0], "arriere": [0.221, 0.46, 0.342, 0.0]}

var _floor: MeshInstance3D
var _water: MeshInstance3D
var _soils := {} ## les sols déjà dessinés, par teintes


func _aim(shot: Dictionary, shown: Array, turned: Basis) -> void:
	var where := int(shot.get("scene", 0))
	_env.fog_enabled = false
	if where in [4, 5, 6]:
		_neutral(shot, where)
	elif _floor != null:
		_floor.visible = false
	if _water != null:
		_water.visible = where == 6
	for one: Dictionary in shot.get("animaux", []):
		shown.append(_animal(one))
	for one: Dictionary in shot.get("vivants", []):
		shown.append(_living(one))
	for one: Array in shot.get("jeu", []):
		shown.append(_as_today(one))
	for node: Node3D in shown:
		if node.has_meta("a_part"): # à côté, sans compter dans le cadre
			shown = shown.filter(func(n: Node3D) -> bool: return not n.has_meta("a_part"))
			break
	await super._aim(shot, shown, turned)


## Un sol de studio, sans dessin : la terre sombre des planches des bêtes ; ou seulement le ciel.
func _neutral(shot: Dictionary, where: int) -> void:
	if _floor == null:
		_floor = MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(160, 160)
		var skin := StandardMaterial3D.new()
		skin.uv1_scale = Vector3(56, 56, 1)
		skin.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		skin.roughness = 1.0
		skin.metallic_specular = 0.0
		plane.material = skin
		_floor.mesh = plane
		_vp.add_child(_floor)
		_stay.append(_floor)
	_floor.visible = where != 5
	_floor.position.y = -POOL if where == 6 else 0.0
	_floor.mesh.material.albedo_texture = _earth(SAND if where == 6 else EARTH)
	if where == 6:
		_sea()
	var night: float = shot.get("nuit", 0)
	var tone: Array = shot.get("fond", [0.50, 0.55, 0.57] if where == 4 else [0.55, 0.66, 0.74])
	var haze := Color(tone[0], tone[1], tone[2]).lerp(Color(0.035, 0.05, 0.075), night)
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = haze
	_env.fog_enabled = where != 5
	_env.fog_mode = Environment.FOG_MODE_DEPTH
	_env.fog_light_color = haze
	_env.fog_density = 1.0
	_env.fog_sky_affect = 0.0
	var half := float(shot.get("half", 0.8))
	var away := half / tan(deg_to_rad(float(shot.get("lentille", LENS))) / 2.0)
	_env.fog_depth_begin = away + half * 2.5
	_env.fog_depth_end = away * 2.0 + half * 9.0
	_env.fog_depth_curve = 0.8


## L'eau : une nappe claire et ridée au-dessus du sable.
func _sea() -> void:
	if _water != null:
		return
	_water = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(160, 160)
	var wave := FastNoiseLite.new()
	wave.seed = 3
	wave.frequency = 0.02
	wave.fractal_octaves = 3
	var ripples := wave.get_seamless_image(256, 256)
	ripples.convert(Image.FORMAT_RGB8)
	ripples.bump_map_to_normal_map(2.4)
	ripples.generate_mipmaps()
	var skin := StandardMaterial3D.new()
	skin.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	skin.albedo_color = Color(0.10, 0.27, 0.29, 0.50)
	skin.roughness = 0.16
	skin.metallic_specular = 0.65
	skin.normal_enabled = true
	skin.normal_scale = 0.55
	skin.normal_texture = ImageTexture.create_from_image(ripples)
	skin.uv1_scale = Vector3(110, 110, 1)
	plane.material = skin
	_water.mesh = plane
	_vp.add_child(_water)
	_stay.append(_water)


func _earth(tones: Array) -> ImageTexture:
	if _soils.has(tones):
		return _soils[tones]
	var wide := FastNoiseLite.new()
	wide.seed = 5
	wide.frequency = 0.012
	wide.fractal_octaves = 5
	var fine := FastNoiseLite.new()
	fine.seed = 11
	fine.frequency = 0.09
	fine.fractal_octaves = 3
	var a := wide.get_seamless_image(512, 512)
	var b := fine.get_seamless_image(512, 512)
	var img := Image.create(512, 512, true, Image.FORMAT_RGB8)
	for y in 512:
		for x in 512:
			var m := a.get_pixel(x, y).r
			var c: Color = tones[0].lerp(tones[1], smoothstep(0.3, 0.7, m))
			img.set_pixel(x, y, c * (0.74 + 0.46 * b.get_pixel(x, y).r))
	img.generate_mipmaps()
	_soils[tones] = ImageTexture.create_from_image(img)
	return _soils[tones]


# --- Les modèles proposés ---------------------------------------------------------------------------------------------

## Les mailles d'un modèle, pièce par pièce, avec la peinture du jeu : {pièce: maille}, et sa fiche.
func _read(card_path: String) -> Dictionary:
	if _shared.has(card_path):
		return _shared[card_path]
	var base := card_path.trim_suffix(".json")
	var card: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(card_path))
	var picture := Image.load_from_file(base + ".png")
	picture.generate_mipmaps()
	var paint := ShaderMaterial.new()
	paint.shader = PartsShader
	paint.set_shader_parameter("skin", ImageTexture.create_from_image(picture))
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(base + ".glb", state)
	var scene := doc.generate_scene(state)
	var parts := {}
	var start := base.get_file() + "_"
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		for s in node.mesh.get_surface_count():
			var arrays := node.mesh.surface_get_arrays(s)
			var zone := 0.0
			for key: String in ZONES:
				if node.mesh.surface_get_material(s).resource_name.begins_with(key):
					zone = ZONES[key]
			tool.set_color(Color(zone / 8.0, 0, 0))
			for i: int in arrays[Mesh.ARRAY_INDEX]:
				tool.set_normal(arrays[Mesh.ARRAY_NORMAL][i])
				tool.set_uv(arrays[Mesh.ARRAY_TEX_UV][i])
				tool.add_vertex(arrays[Mesh.ARRAY_VERTEX][i])
		tool.index()
		var mesh := tool.commit()
		mesh.surface_set_name(0, base.get_file())
		mesh.surface_set_material(0, paint)
		parts[String(node.name).trim_prefix(start)] = mesh
	scene.free()
	_shared[card_path] = {"card": card, "parts": parts, "picture": picture, "paint": paint}
	return _shared[card_path]


static func _place(n: Array) -> Transform3D:
	return Transform3D(Basis(Vector3(n[0], n[3], n[6]), Vector3(n[1], n[4], n[7]), Vector3(n[2], n[5], n[8])), Vector3(n[9], n[10], n[11]))


func _stand(node: Node3D, one: Dictionary) -> void:
	var at: Array = one.get("at", [0, 0, 0])
	var lean: Array = one.get("penche", [0, 0])
	var size := float(one.get("echelle", 1.0))
	node.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(float(one.get("cap", 0))) + PI) * Basis(Vector3.RIGHT, deg_to_rad(float(lean[0])))
			* Basis(Vector3.BACK, deg_to_rad(float(lean[1]))) * Basis.from_scale(Vector3.ONE * size), Vector3(at[0], at[1], at[2]))
	if one.get("a_part", 0) > 0:
		node.set_meta("a_part", true)


func _animal(one: Dictionary) -> Node3D:
	var model := _read(one.fiche)
	var whole := Node3D.new()
	_vp.add_child(whole)
	var pose: Dictionary = model.card.repos.duplicate()
	if one.get("pose", "repos") != "repos":
		pose = model.card.poses[one.pose]
	for key: String in pose:
		var part := key.get_slice(":", 0)
		if part in one.get("sans", []) or not model.parts.has(part):
			continue
		var node := MeshInstance3D.new()
		node.mesh = model.parts[part]
		node.transform = _place(pose[key])
		whole.add_child(node)
	if not one.has("echelle"): # un oiseau est bâti à la taille 1, comme les mailles de wildlife_view.gd
		one.echelle = float(model.card.get("taille", 1.0))
	_stand(whole, one)
	return whole


## La même bête, dans animal_view.gd : ses pièces et son image sont rangées dans la copie du jeu, qui les lit comme les siennes.
func _living(one: Dictionary) -> Node3D:
	var model := _read(one.fiche)
	var name: String = String(one.fiche).get_file().trim_suffix(".json")
	if not model.has("rangee"):
		model.rangee = true
		for part: String in model.parts:
			var mesh: ArrayMesh = model.parts[part].duplicate()
			mesh.surface_set_material(0, null)
			mesh.surface_set_name(0, name)
			ResourceSaver.save(mesh, "res://assets/decor/corps/%s_%s.res" % [name, part])
		ResourceSaver.save(model.paint.get_shader_parameter("skin"), "res://assets/decor/images/%s.res" % name)
	var breeds: Array = AnimalView.Breeds.BREEDS[one.sorte]
	var rank := 0
	for k in breeds.size():
		if breeds[k].model == name:
			rank = k
	var at: Array = one.get("at", [0, 0, 0])
	var beast := AnimalView.new()
	_vp.add_child(beast)
	beast.setup({"id": int(one.get("id", 1)), "kind": one.sorte, "pos": Vector3(at[0], at[1], at[2]), "heading": deg_to_rad(float(one.get("cap", 0))) + PI,
			"health": 1.0, "speed": 0.0, "breed": rank})
	beast.set_process(false)
	var motion: Object = beast._motion
	beast._speed = float(one.get("allure", 0.0))
	motion._act = one.get("acte", "rest")
	motion._act_time = 0.0
	motion._act_long = 1000.0
	for k in roundi(float(one.get("secondes", 2.0)) / STEP):
		beast._last_turn = beast.rotation.y
		beast._animate(STEP)
	if one.has("phase"):
		for k in 400:
			if absf(wrapf(float(motion.phase) - float(one.phase), -0.5, 0.5)) < 0.02:
				break
			beast._animate(STEP)
	if one.has("regard"):
		motion.neck = Vector3(motion.neck.x, float(one.regard) * 0.5, 0.0)
		motion.nod = Vector3(motion.nod.x, float(one.regard) * 0.5, 0.0)
		beast._pose()
	if one.get("echelle", 1.0) != 1.0:
		beast.scale = Vector3.ONE * float(one.echelle)
	if one.get("a_part", 0) > 0:
		beast.set_meta("a_part", true)
	return beast


# --- Ce que le jeu montre aujourd'hui ------------------------------------------------------------------------------------

func _as_today(p: Array) -> Node3D:
	var whole := Node3D.new()
	_vp.add_child(whole)
	var pick := int(p[5]) if p.size() > 5 else 0
	match String(p[0]):
		"sheep": _old_sheep(whole)
		"hen", "dog", "cat": _old_box(whole, p[0], pick)
		"fish": _old_wild(whole, Wildlife._fish_mesh(), Transform3D(Basis.from_scale(Vector3.ONE * float(Birds.FISH.size)), Vector3.ZERO), Color.WHITE)
		_: _old_bird(whole, p[0], p.size() > 6 and p[6] == "vole")
	whole.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(float(p[4])) + PI), Vector3(p[1], p[2], p[3]))
	return whole


func _old_sheep(whole: Node3D) -> void:
	var paint := Bodies.plain_paint()
	var down := 0.46
	for part: String in ["corps", "tete", "avant", "avant_bas", "avant_pied", "arriere", "arriere_bas", "arriere_pied"]:
		for side: float in ([1.0] if part in ["corps", "tete"] else [-1.0, 1.0]):
			var node := MeshInstance3D.new()
			node.mesh = SheepMesh.piece(SHEEP_TODAY, part)
			node.material_override = paint
			var hind := part.begins_with("arriere")
			var full := down * (1.09 if hind else 1.02)
			var upper := full * (0.50 if hind else 0.52)
			var lean := acos((upper * upper + down * down - (full - upper) * (full - upper)) / (2.0 * upper * down)) * (-1.0 if hind else 1.0)
			var hip := Vector3(0.221 * side, down, 0.342 if hind else -0.342)
			var knee := hip + Basis(Vector3.RIGHT, lean) * Vector3(0, -upper, 0)
			var way := (Vector3(hip.x, 0, hip.z) - knee).normalized()
			if part == "tete":
				node.position = Vector3(0, 0.795, -0.4275)
			elif part.ends_with("_pied"):
				node.position = Vector3(hip.x, 0, hip.z)
			elif part.ends_with("_bas"):
				node.transform = Transform3D(Basis(Vector3.RIGHT, atan2(-way.z, -way.y)), knee)
			elif part != "corps":
				node.transform = Transform3D(Basis(Vector3.RIGHT, lean), hip)
			whole.add_child(node)


## Les boîtes de village_life.gd (_add_animal), recopiées : elles n'ont pas de fonction à elles.
func _old_box(whole: Node3D, kind: String, pick: int) -> void:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	if kind == "dog":
		var coat: Color = Yard.DOG_COLORS[pick % Yard.DOG_COLORS.size()]
		mb.box(id, Vector3(-0.15, 0.3, -0.35), Vector3(0.15, 0.6, 0.35), coat)
		mb.box(id, Vector3(-0.13, 0.5, -0.62), Vector3(0.13, 0.78, -0.32), coat.lightened(0.1))
		mb.box(id, Vector3(-0.07, 0.52, -0.76), Vector3(0.07, 0.62, -0.6), coat.darkened(0.5))
		mb.box(id, Vector3(-0.04, 0.5, 0.34), Vector3(0.04, 0.82, 0.42), coat)
		for x: float in [-0.14, 0.06]:
			for z: float in [-0.32, 0.24]:
				mb.box(id, Vector3(x, 0.0, z), Vector3(x + 0.08, 0.32, z + 0.08), coat.darkened(0.2))
	else:
		var coat: Color = Yard.HEN_COLORS[pick % Yard.HEN_COLORS.size()]
		mb.box(id, Vector3(-0.1, 0.14, -0.14), Vector3(0.1, 0.34, 0.16), coat)
		mb.box(id, Vector3(-0.06, 0.3, -0.22), Vector3(0.06, 0.48, -0.1), coat)
		mb.box(id, Vector3(-0.025, 0.36, -0.28), Vector3(0.025, 0.4, -0.22), Color(0.95, 0.66, 0.1))
		mb.box(id, Vector3(-0.015, 0.48, -0.2), Vector3(0.015, 0.54, -0.12), Color(0.8, 0.12, 0.1))
		mb.box(id, Vector3(-0.07, 0.26, 0.14), Vector3(0.07, 0.44, 0.22), coat.darkened(0.2))
		for x: float in [-0.06, 0.03]:
			mb.box(id, Vector3(x, 0.0, -0.02), Vector3(x + 0.03, 0.15, 0.02), Color(0.95, 0.66, 0.1))
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = 0.95
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(material)
	whole.add_child(node)


func _old_bird(whole: Node3D, kind: String, flying: bool) -> void:
	var entry: Dictionary = Birds.BIRDS[kind]
	var solid := Wildlife._material(false, false)
	var size := float(entry.size)
	_old_wild(whole, Wildlife._body_mesh(entry, solid), Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3.ZERO), Color.WHITE)
	if not flying:
		return
	for side: float in [-1.0, 1.0]:
		var wide := Vector3(float(entry.span) * 0.5 - size * 0.12, size, size)
		_old_wild(whole, Wildlife._wing_mesh(side, solid), Transform3D(Basis(Vector3.BACK, side * 0.35) * Basis.from_scale(wide), Vector3(side * 0.12, 0.45, 0.0) * size), entry.wing)


func _old_wild(whole: Node3D, mesh: Mesh, at: Transform3D, tint: Color) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.mesh = mesh
	many.instance_count = 1
	many.set_instance_transform(0, at)
	many.set_instance_color(0, tint)
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	whole.add_child(node)
