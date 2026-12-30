extends RefCounted
## Les modèles de plantes, de rochers et de pierres (nature_looks.gd) : leurs trois formes, de près à loin, et leurs matières. Rangés dans
## assets/decor/nature par tools/blender/graver_nature.gd. Repère d'un modèle : son pied au sol.
##
## Interface : prepare(names) déplie d'avance, form(name, k) rend une forme avec ses matières, silhouettes(names) une carte pour l'horizon ;
## set_wind, set_night, set_viewer et size_pictures changent les matières déjà faites, samples() en donne une de chaque.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const Looks := preload("res://src/view/nature_looks.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const FOLDER := "res://assets/decor/nature/%s.res"
const PICTURES := "images"
const WOOD := "bois"          ## la sorte des pièces pleines ; les autres sont en cartes
const Scorch := preload("res://src/view/scorch.gd")
const SHADERS := {WOOD: preload("res://shaders/nature_wood.gdshader"), "feuilles": preload("res://shaders/nature_leaf.gdshader")}
const HorizonShader := preload("res://shaders/nature_horizon.gdshader")
const MATTERS := 24           ## matières pleines au plus (nature_wood.gdshader)
const GRAIN := "roc"          ## celle dont un rocher peint d'un seul tenant prend le grain
const GLOWING := "cristal"    ## celle qui luit, même de loin
## La lumière qui traverse les feuilles ; les blés en laissent moins passer.
const THROUGH := Vector3(0.18, 0.22, 0.08)
const THROUGH_OF := {6: Vector3(0.10, 0.09, 0.05)}
const FOREVER := 1.0e6        ## m

static var _forms := {}       ## nom -> [ArrayMesh], de près à loin
static var _frames := {}      ## nom -> [demi-largeur, bas, haut] (m)
static var _paints := {}      ## sorte, forme et pièce -> matière
static var _horizon: ShaderMaterial
static var _pictures := {}    ## réglage du shader -> Texture2DArray
static var _file: Resource
static var _part := 1.0
static var _near := {}        ## sorte -> portée de la forme de près, si ce n'est pas celle de sa table


## Déplie ces modèles sur tous les cœurs ; gardés pour toute la séance.
static func prepare(names: Array) -> void:
	var missing := names.filter(func(name: String) -> bool: return not _forms.has(name))
	var packed: Array[Resource] = []
	var owners: Array[String] = []
	for name: String in missing:
		var file: Resource = load(FOLDER % name)
		_frames[name] = file.get_meta("cadre")
		_forms[name] = []
		for piece: Resource in file.get_meta("cases"):
			packed.append(piece)
			owners.append(name)
	if packed.is_empty():
		return
	var parts: Array[Dictionary] = []
	parts.resize(packed.size())
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: parts[k] = PackedMesh.spread(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for k in packed.size():
		var forms: Array = _forms[owners[k]]
		var level: int = packed[k].get_meta("forme")
		while forms.size() <= level:
			forms.append(ArrayMesh.new())
		var mesh: ArrayMesh = forms[level]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts[k].arrays, [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
		mesh.surface_set_name(mesh.get_surface_count() - 1, parts[k].name)
		mesh.surface_set_material(mesh.get_surface_count() - 1, _paint(Looks.MODELS[owners[k]], level, parts[k].name))


static func form(name: String, k: int) -> ArrayMesh:
	prepare([name])
	return _forms[name][k]


## Le côté (m) de la silhouette du modèle : son image est carrée, le pied en bas.
static func frame_side(name: String) -> float:
	prepare([name])
	return maxf(2.0 * float(_frames[name][0]), float(_frames[name][2]) - float(_frames[name][1]))


static func horizon_index(name: String) -> int:
	return (_source().get_meta("ordre") as Array).find(name)


## Une carte pour toutes les silhouettes : chaque arbre dit la sienne (nature_horizon.gdshader).
static func horizon_card() -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.5, 1, 0), Vector3(0.5, 1, 0), Vector3(0.5, 0, 0), Vector3(-0.5, 0, 0)])
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	if _horizon == null:
		_horizon = ShaderMaterial.new()
		_horizon.shader = HorizonShader
		_horizon.set_shader_parameter("shapes", _picture("silhouettes"))
		_horizon.set_shader_parameter("span", _span("tree", 3))
	mesh.surface_set_material(0, _horizon)
	return mesh


## Jusqu'où (m) une sorte garde sa forme de près : moins loin sur un PC modeste (display_settings.gd, « tree_near »).
static func set_near(sort: String, reach: float) -> void:
	_near[sort] = reach
	for key: String in _paints:
		if key.begins_with(sort + "/"):
			var form_index := int(key.get_slice("/", 1))
			_paints[key].set_shader_parameter("span", _span(sort, form_index))


## Les portées d'une sorte, de près à loin.
static func reach(sort: String) -> Array:
	var out: Array = Looks.SORTS[sort].reach.duplicate()
	out[0] = _near.get(sort, out[0])
	return out


## Où la forme k paraît et s'efface : (début, fin) de l'un puis de l'autre.
static func _span(sort: String, k: int) -> Vector4:
	var ends := reach(sort)
	var from := Vector2(-2.0, -1.0) if k == 0 else Vector2(ends[k - 1], ends[k - 1] * (1.0 + Looks.BLEND))
	var to := Vector2(FOREVER, FOREVER * 2.0) if k >= ends.size() else Vector2(ends[k], ends[k] * (1.0 + Looks.BLEND))
	return Vector4(from.x, from.y, to.x, to.y)


## Entre quelles distances la forme k porte l'ombre.
static func _shade(k: int) -> Vector2:
	return [Vector2(-2.0, -1.0), Vector2(-1.0, Looks.SHADOW_FINE), Vector2(Looks.SHADOW_FINE, FOREVER)][k]


static func _paint(sort: String, k: int, piece: String) -> ShaderMaterial:
	var key := "%s/%d/%s" % [sort, k, piece]
	if _paints.has(key):
		return _paints[key]
	var look: Dictionary = Looks.SORTS[sort]
	var m := ShaderMaterial.new()
	Scorch.watch(m)
	m.shader = SHADERS[piece]
	m.set_shader_parameter("leaves", _picture("feuilles"))
	m.set_shader_parameter("span", _span(sort, k))
	m.set_shader_parameter("shade", _shade(k))
	m.set_shader_parameter("settle", look.settle)
	if look.has("rise"):
		m.set_shader_parameter("rise", look.rise)
	if look.get("clears", false):
		m.set_shader_parameter("near_reach", Surface.CAMERA_CLEAR.reach)
		m.set_shader_parameter("near_left", Surface.CAMERA_CLEAR.left)
	m.set_shader_parameter("burns", 1.0 if look.get("burns", false) else 0.0)
	m.set_shader_parameter("opens", 1.0 if look.get("opens", false) else 0.0)
	if piece == WOOD:
		m.set_shader_parameter("solids", _picture("pleins"))
		m.set_shader_parameter("reliefs", _picture("reliefs"))
		_matter(m)
	else:
		var through := PackedVector3Array()
		for page in 9:
			through.append(THROUGH_OF.get(page, THROUGH))
		m.set_shader_parameter("through", through)
		for p: Dictionary in _source().get_meta("matieres"):
			if p.name == GLOWING:
				m.set_shader_parameter("glow", Vector2(p.glow[0], p.glow[1]))
	_paints[key] = m
	return m


static func _matter(m: ShaderMaterial) -> void:
	var matter := PackedVector4Array()
	var shine := PackedVector4Array()
	var own := PackedInt32Array()
	for p: Dictionary in _source().get_meta("matieres"):
		if p.name == GRAIN:
			m.set_shader_parameter("fine", matter.size())
		matter.append(Vector4(p.rough, p.metal, p.spec, p.bump))
		shine.append(Vector4(p.glow[0], p.glow[1], p.cold, p.rim))
		own.append(int(p.macro))
	matter.resize(MATTERS)
	shine.resize(MATTERS)
	own.resize(MATTERS)
	m.set_shader_parameter("matter", matter)
	m.set_shader_parameter("shine", shine)
	m.set_shader_parameter("own", own)


static func _source() -> Resource:
	if _file == null:
		_file = load(FOLDER % PICTURES)
	return _file


## wind : de 0 (calme) à 1 (grand vent).
static func set_wind(wind: float) -> void:
	for key: String in _paints:
		var look: Dictionary = Looks.SORTS[key.get_slice("/", 0)]
		if look.has("sway"):
			_paints[key].set_shader_parameter("amplitude" if look.has("rise") else "sway_amount", Surface.sway(look.sway, wind))


static func set_night(night: float) -> void:
	for material: ShaderMaterial in _paints.values():
		material.set_shader_parameter("night", night)


## Le joueur que suit la caméra : ce qui la gêne s'efface, et le feuillage où il se cache s'ouvre, chez lui seulement.
static func set_viewer(at: Vector3) -> void:
	for material: ShaderMaterial in _paints.values():
		material.set_shader_parameter("viewer", at)


## part : display_settings.gd, « place_pictures ». Les matières déjà faites changent sur place.
static func size_pictures(part: float) -> void:
	if part == _part:
		return
	_part = part
	var names := {"feuilles": "leaves", "pleins": "solids", "reliefs": "reliefs"}
	var known := _pictures.keys()
	_pictures.clear()
	for key: String in known:
		if names.has(key):
			for name: String in _paints:
				if key == "feuilles" or name.ends_with(WOOD):
					_paints[name].set_shader_parameter(names[key], _picture(key))
		elif _horizon != null:
			_horizon.set_shader_parameter("shapes", _picture(key))


## Les images de cette liste, déballées sur tous les cœurs.
static func _picture(key: String) -> Texture2DArray:
	if _pictures.has(key):
		return _pictures[key]
	var packed: Array = _source().get_meta(key)
	var images: Array[Image] = []
	images.resize(packed.size())
	var side := 0
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k] = Image.new()
		images[k].load_webp_from_buffer(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for image in images:
		side = maxi(side, int(image.get_width() * _part))
	var cut := key != "reliefs"
	task = WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k].convert(Image.FORMAT_RGBA8 if cut else Image.FORMAT_RGB8)
		if cut:
			images[k].fix_alpha_edges() # sans quoi le vide autour d'une feuille la borde de noir
		if images[k].get_width() != side:
			images[k].resize(side, side, Image.INTERPOLATE_BILINEAR)
		images[k].generate_mipmaps(), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	var texture := Texture2DArray.new()
	texture.create_from_images(images)
	_pictures[key] = texture
	return texture


## Une maille de chaque matière déjà faite (NatureView.sample).
static func samples() -> Array[Mesh]:
	var out := {}
	for name: String in _forms:
		for k in _forms[name].size():
			for s in _forms[name][k].get_surface_count():
				var shader: Shader = _forms[name][k].surface_get_material(s).shader
				if not out.has(shader):
					out[shader] = _forms[name][k]
	var list: Array[Mesh] = []
	list.assign(out.values())
	if _horizon != null:
		list.append(horizon_card())
	return list
