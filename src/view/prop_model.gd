extends RefCounted
## Les objets du décor au modèle choisi (prop_looks.gd) : un fichier par objet dans assets/decor/objets, rangé par
## tools/blender/graver_lieu.gd, et les matières de leur famille en une image à couches, comme les lieux au modèle
## d'un seul tenant (site_model.gd). Repère d'un objet : son milieu au sol, x le long, z vers l'avant.
##
## Interface : prepare(names) déplie d'avance, build(parent, name) pose un objet et rend ses pièces, build_row(...) en pose
## plusieurs d'un coup ; fires(name) dit où sont ses feux ; new_far() et append_far(...) font une maille commune des formes
## les plus lointaines (prop_field.gd), samples() donne une pièce de chaque sorte. Les objets en mouvement (convoi, couronne,
## météorite, rituel) se posent de même ; leur fichier dit de quelle famille sont leurs matières.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const FOLDER := "res://assets/decor/objets/%s.res"
const FAMILY := "village"      ## les matières des objets du décor, seules à se fondre en une maille commune : assets/decor/lieux/matieres_village.res
const CLEAR := "filet"         ## la sorte de pièce qu'on voit à travers : ni ombre ni forme lointaine

## Finesse des modèles posés ensuite : 2, leurs formes de près restent deux fois plus loin (display_settings.gd, « model_detail »).
static var detail := 1.0

static var _models := {}       ## nom -> {pieces: [{mesh, sort, end, family}], far: tableaux d'une maille}
static var _fires := {}        ## nom -> ses feux


## Déplie ces objets, tous ensemble, sur tous les cœurs. Gardés pour toute la séance.
static func prepare(names: Array[String]) -> void:
	var missing: Array[String] = []
	var files: Array[Resource] = []
	for name in names:
		if not _models.has(name) and not name in missing:
			missing.append(name)
			files.append(load(FOLDER % name))
	if missing.is_empty():
		return
	var unpacked := SiteModel.unpack(files.map(func(file: Resource) -> Array: return file.get_meta("cases")))
	for k in missing.size():
		_fires[missing[k]] = files[k].get_meta("feux")
		var family: String = files[k].get_meta("famille")
		var pieces: Array[Dictionary] = []
		var far := new_far()
		for cell: Dictionary in unpacked[k]:
			pieces.append({"mesh": PackedMesh.build(cell.parts), "sort": cell.sort, "end": cell.end, "family": family})
			if cell.sort != CLEAR and cell.end == 0.0:
				_farthest(cell.parts, far)
		_models[missing[k]] = {"pieces": pieces, "far": far}


## Les feux du modèle, dans son repère : {flames: [[x, y, z, taille]], halos: [[x, y, z, couleur, rayon]],
## pools: [[x, y, z, couleur, rayon, force]]}, une sorte absente s'il n'en a pas (light_plan.gd).
static func fires(name: String) -> Dictionary:
	if not _fires.has(name):
		_fires[name] = load(FOLDER % name).get_meta("feux")
	return _fires[name]


## Pose l'objet dans parent. Une pièce qui s'efface de loin (touffes, emblèmes) a déjà sa portée.
static func build(parent: Node3D, name: String) -> Array[MeshInstance3D]:
	prepare([name])
	var out: Array[MeshInstance3D] = []
	for piece: Dictionary in _models[name].pieces:
		var node := MeshInstance3D.new()
		node.mesh = piece.mesh
		_dress(parent, node, piece)
		out.append(node)
	return out


## Pose l'objet dans parent à chacune de ces places, en un seul appel de dessin par pièce.
static func build_row(parent: Node3D, name: String, places: Array[Transform3D]) -> Array[MultiMeshInstance3D]:
	prepare([name])
	var out: Array[MultiMeshInstance3D] = []
	for piece: Dictionary in _models[name].pieces:
		var row := MultiMesh.new()
		row.transform_format = MultiMesh.TRANSFORM_3D
		row.mesh = piece.mesh
		row.instance_count = places.size()
		for k in places.size():
			row.set_instance_transform(k, places[k])
		var node := MultiMeshInstance3D.new()
		node.multimesh = row
		_dress(parent, node, piece)
		out.append(node)
	return out


## Les tableaux de ses pièces, pour qui les plie à sa façon (meteor_view.gd) : [{parts (PackedMesh.spread), sort, end}].
static func loose(name: String) -> Array:
	return SiteModel.unpack([load(FOLDER % name).get_meta("cases")])[0]


static func _dress(parent: Node3D, node: GeometryInstance3D, piece: Dictionary) -> void:
	node.material_override = SiteModel.paints(piece.family)[piece.sort]
	node.visibility_range_end = piece.end
	node.lod_bias = detail
	if piece.sort == CLEAR:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)


## La matière d'une maille commune : des deux côtés, de si loin tout tient en un seul appel.
static func far_paint() -> Material:
	return SiteModel.paints(FAMILY).mince


## Ajoute à into (tableaux d'une maille) la forme lointaine de l'objet, posée en at.
static func append_far(into: Array, name: String, at: Transform3D) -> void:
	prepare([name])
	_join(into, _models[name].far, at)


## Les tableaux vides d'une maille commune.
static func new_far() -> Array:
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = PackedVector3Array()
	out[Mesh.ARRAY_NORMAL] = PackedVector3Array()
	out[Mesh.ARRAY_TEX_UV] = PackedVector2Array()
	out[Mesh.ARRAY_TEX_UV2] = PackedVector2Array()
	out[Mesh.ARRAY_COLOR] = PackedColorArray()
	out[Mesh.ARRAY_INDEX] = PackedInt32Array()
	return out


static func _join(into: Array, from: Array, at: Transform3D) -> void:
	var base: int = into[Mesh.ARRAY_VERTEX].size()
	into[Mesh.ARRAY_VERTEX].append_array(at * (from[Mesh.ARRAY_VERTEX] as PackedVector3Array))
	var turn := at.basis.inverse().transposed() # un objet étiré garde ses normales d'aplomb
	into[Mesh.ARRAY_NORMAL].append_array(Transform3D(turn, Vector3.ZERO) * (from[Mesh.ARRAY_NORMAL] as PackedVector3Array))
	for key: int in [Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
		into[key].append_array(from[key])
	for i: int in from[Mesh.ARRAY_INDEX]:
		into[Mesh.ARRAY_INDEX].append(base + i)


## La forme la plus lointaine d'une pièce, avec ses seuls sommets.
static func _farthest(parts: Dictionary, into: Array) -> void:
	var index: PackedInt32Array = parts.arrays[Mesh.ARRAY_INDEX]
	var last := -1.0
	for size: float in parts.lods:
		if size > last:
			last = size
			index = parts.lods[size]
	var moved := {}
	for i in index:
		if not moved.has(i):
			moved[i] = into[Mesh.ARRAY_VERTEX].size()
			for key: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
				into[key].append(parts.arrays[key][i])
		into[Mesh.ARRAY_INDEX].append(moved[i])


## Une pièce de chaque sorte, parmi les objets déjà dépliés : {mesh, paint} (warmup.gd).
static func samples() -> Array[Dictionary]:
	var out := {}
	for model: Dictionary in _models.values():
		for piece: Dictionary in model.pieces:
			out[piece.family + piece.sort] = {"mesh": piece.mesh, "paint": SiteModel.paints(piece.family)[piece.sort]}
	var list: Array[Dictionary] = []
	list.assign(out.values())
	return list
