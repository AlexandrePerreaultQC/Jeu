extends RefCounted
## Les lieux au modèle fait d'un seul tenant (villages côtiers, montagnes du dragon) : leurs pièces, recoupées
## par cases avec leurs formes lointaines, et les matières de leur famille en une image à couches. Rangés par
## tools/blender/graver_lieu.gd dans assets/decor/lieux. Repère d'un village : son centre au sol de la mer (y = 0
## au niveau de l'eau), x à droite, z vers la mer ; d'une montagne : le milieu de son sommet.
##
## Interface : prepare(name) déplie d'avance, build(parent, name) pose le modèle, fires(name) dit où sont ses
## feux et ses lanternes, set_night(night) allume ce qui luit, size_pictures(part) allège les images pour un PC
## modeste, samples() donne une case de chaque sorte.
## Les pièces à part, que le jeu allume, bouge ou enlève (site_part.gd) : parts(name) dit lesquelles ; build et
## fires les prennent en dernier argument, frame(name, part) dit où elles se posent, slots(name) donne les
## places de celles qui changent de rang.
## unpack(lots), paints(family) et layer(family, paint) servent aussi aux objets du décor (prop_model.gd), rangés de la même façon.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/lieux/%s.res"
const PAINTS := "matieres_"
## Matière de chaque sorte de case : vue d'un côté, des deux (toiles, herbes), à travers (filets) ; d'une pièce à part ; et de ce qui se voit malgré le brouillard.
const SHADERS := {"plein": preload("res://shaders/site.gdshader"), "mince": preload("res://shaders/site_thin.gdshader"),
		"filet": preload("res://shaders/site_net.gdshader"), "apart": preload("res://shaders/site_part.gdshader"),
		"ciel": preload("res://shaders/site_sky.gdshader")}
const LAYERS := 64         ## couches au plus (site_common.gdshaderinc)

static var night := 0.0     ## de 0 (jour) à 1, le dernier donné à set_night

static var _notes := {}    ## nom -> ce qui accompagne le modèle : {fires, slots, parts: {pièce à part -> {frame, fires}}}
static var _places := {}   ## nom -> {family, lots: {pièce à part ("" : le lieu lui-même) -> [{mesh, sort, end}]}}
static var _paints := {}   ## famille -> sorte -> matière
static var _part := 1.0    ## part de leur côté que gardent les images de matières


static func fires(name: String, part := "") -> Dictionary:
	return _note(name).fires if part == "" else _note(name).parts[part].fires


static func parts(name: String) -> Array:
	return _note(name).parts.keys()


static func slots(name: String) -> PackedVector3Array:
	return _note(name).slots


## Où une pièce à part se pose dans le repère du lieu : elle tourne et bouge autour de là.
static func frame(name: String, part: String) -> Transform3D:
	return _note(name).parts[part].frame


## Gardé pour toute la séance, sans les maillages : relire le fichier à chaque image coûterait 10 ms.
static func _note(name: String) -> Dictionary:
	if not _notes.has(name):
		var file: Resource = load(FOLDER % name)
		var apart := {}
		var pieces: Dictionary = file.get_meta("pieces", {})
		for part: String in pieces:
			var p: Dictionary = pieces[part]
			apart[part] = {"frame": Transform3D(Basis(Vector3.UP, deg_to_rad(p.cap)), p.pos), "fires": p.feux}
		_notes[name] = {"fires": file.get_meta("feux"), "slots": file.get_meta("places", PackedVector3Array()), "parts": apart}
	return _notes[name]


## Déplie un lieu, ses pièces à part et ses matières, sur tous les cœurs : environ 0,3 s. Gardé pour toute la séance.
static func prepare(name: String) -> Dictionary:
	if _places.has(name):
		return _places[name]
	var file: Resource = load(FOLDER % name)
	var lots := {"": file.get_meta("cases")}
	var apart: Dictionary = file.get_meta("pieces", {})
	for part: String in apart:
		lots[part] = apart[part].cases
	var loose := unpack(lots.values())
	var out := {"family": file.get_meta("famille"), "lots": {}}
	for part: String in lots:
		out.lots[part] = loose[out.lots.size()]
		for cell: Dictionary in out.lots[part]:
			cell.mesh = PackedMesh.build(cell.parts)
			cell.erase("parts")
			if part != "" and cell.sort == "plein":
				cell.sort = "apart"
	_places[name] = out
	return out


## Déplie ces listes de cases, toutes ensemble : pour chacune [{parts (PackedMesh.spread), sort, end}].
static func unpack(lots: Array) -> Array[Array]:
	var out: Array[Array] = []
	var packed: Array[Resource] = []
	var cells: Array[Dictionary] = []
	for lot: Array in lots:
		var mine: Array[Dictionary] = []
		for cell: Resource in lot:
			packed.append(cell)
			mine.append({"sort": cell.get_meta("sorte"), "end": cell.get_meta("fin")})
		cells.append_array(mine)
		out.append(mine)
	var loose: Array[Dictionary] = []
	loose.resize(packed.size())
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: loose[k] = PackedMesh.spread(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for k in cells.size():
		cells[k].parts = loose[k]
	return out


## Pose le lieu, ou une de ses pièces à part, dans parent. Ce qui est posé porte des ombres, sauf les filets.
static func build(parent: Node3D, name: String, part := "") -> Array[MeshInstance3D]:
	var place := prepare(name)
	var painted := paints(place.family)
	var made: Array[MeshInstance3D] = []
	for cell: Dictionary in place.lots[part]:
		var node := MeshInstance3D.new()
		node.mesh = cell.mesh
		node.material_override = painted[cell.sort]
		node.visibility_range_end = cell.end
		if cell.sort == "filet":
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
		made.append(node)
	return made


## now : de 0 (jour) à 1 ; vitres, lanternes et verre brillent la nuit.
static func set_night(now: float) -> void:
	night = now
	for family: Dictionary in _paints.values():
		for material: ShaderMaterial in family.values():
			material.set_shader_parameter("night", now)


## part : display_settings.gd, « place_pictures ». Les matières déjà faites changent sur place.
static func size_pictures(part: float) -> void:
	if part == _part:
		return
	_part = part
	for family: String in _paints:
		var pictures := _pictures(load(FOLDER % (PAINTS + family)))
		for material: ShaderMaterial in _paints[family].values():
			for key: String in pictures:
				material.set_shader_parameter(key, pictures[key])


## Une case de chaque sorte, parmi les lieux déjà dépliés : {mesh, paint}.
static func samples() -> Array[Dictionary]:
	var out := {}
	for place: Dictionary in _places.values():
		for lot: Array in place.lots.values():
			for cell: Dictionary in lot:
				out[place.family + cell.sort] = {"mesh": cell.mesh, "paint": paints(place.family)[cell.sort]}
	var list: Array[Dictionary] = []
	list.assign(out.values())
	return list


## Les matières d'une famille : une par sorte de pièce (SHADERS).
static func paints(family: String) -> Dictionary:
	if _paints.has(family):
		return _paints[family]
	var file: Resource = load(FOLDER % (PAINTS + family))
	var pictures := _pictures(file)
	var matter := PackedVector4Array()
	var shine := PackedVector4Array()
	var weave := PackedVector4Array()
	var laid := PackedInt32Array()
	for p: Dictionary in file.get_meta("matieres"):
		matter.append(Vector4(p.rough, p.metal, p.spec, p.bump))
		shine.append(Vector4(p.glow[0], p.glow[1], p.cold, p.rim))
		weave.append(Vector4(1.0 / p.tile[0], 1.0 / p.tile[1], p.cut, p.through))
		laid.append(int(p.get("laid", false)))
	laid.resize(LAYERS)
	for list: PackedVector4Array in [matter, shine, weave]:
		list.resize(LAYERS)
	var out := {}
	for sort: String in SHADERS:
		var m := ShaderMaterial.new()
		m.shader = SHADERS[sort]
		for key: String in pictures:
			m.set_shader_parameter(key, pictures[key])
		m.set_shader_parameter("matter", matter)
		m.set_shader_parameter("shine", shine)
		m.set_shader_parameter("weave", weave)
		m.set_shader_parameter("laid", laid)
		out[sort] = m
	_paints[family] = out
	return out


## La couche d'une matière dans l'image de sa famille.
static func layer(family: String, paint: String) -> int:
	var paints_: Array = load(FOLDER % (PAINTS + family)).get_meta("matieres")
	return paints_.find_custom(func(p: Dictionary) -> bool: return p.name == paint)


static func _pictures(file: Resource) -> Dictionary:
	return {"skins": _layers(file.get_meta("couleurs"), Image.FORMAT_RGBA8),
			"reliefs": _layers(file.get_meta("reliefs"), Image.FORMAT_RGB8)}


static func _layers(packed: Array, format: Image.Format) -> Texture2DArray:
	var images: Array[Image] = []
	images.resize(packed.size())
	var side := 0
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k] = Image.new()
		images[k].load_webp_from_buffer(packed[k]), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for image in images:
		side = maxi(side, int(image.get_width() * _part))
	task = WorkerThreadPool.add_group_task(func(k: int) -> void:
		images[k].convert(format)
		if images[k].get_width() != side:
			images[k].resize(side, side, Image.INTERPOLATE_BILINEAR)
		images[k].generate_mipmaps(), packed.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	var texture := Texture2DArray.new()
	texture.create_from_images(images)
	return texture
