extends RefCounted
## Les objets du décor au modèle choisi (prop_looks.gd) : un fichier par objet dans assets/decor/objets, rangé par
## tools/blender/graver_lieu.gd, et les matières de leur famille en une image à couches, comme les lieux au modèle
## d'un seul tenant (site_model.gd). Repère d'un objet : son milieu au sol, x le long, z vers l'avant.
##
## Interface : prepare(names) déplie d'avance, build(parent, name) pose un objet et rend ses pièces ; new_far() et
## append_far(...) font une maille commune des formes les plus lointaines (prop_field.gd), samples() donne une pièce de
## chaque sorte.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const FOLDER := "res://assets/decor/objets/%s.res"
const FAMILY := "village"      ## leurs matières : assets/decor/lieux/matieres_village.res
const CLEAR := "filet"         ## la sorte de pièce qu'on voit à travers : ni ombre ni forme lointaine

static var _models := {}       ## nom -> {pieces: [{mesh, sort, end}], far: tableaux d'une maille}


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
	var unpacked := SiteModel.unpack(files)
	for k in missing.size():
		var pieces: Array[Dictionary] = []
		var far := new_far()
		for cell: Dictionary in unpacked[k].cells:
			pieces.append({"mesh": PackedMesh.build(cell.parts), "sort": cell.sort, "end": cell.end})
			if cell.sort != CLEAR and cell.end == 0.0:
				_farthest(cell.parts, far)
		_models[missing[k]] = {"pieces": pieces, "far": far}


## Pose l'objet dans parent. Une pièce qui s'efface de loin (touffes, emblèmes) a déjà sa portée.
static func build(parent: Node3D, name: String) -> Array[MeshInstance3D]:
	prepare([name])
	var paints := SiteModel.paints(FAMILY)
	var out: Array[MeshInstance3D] = []
	for piece: Dictionary in _models[name].pieces:
		var node := MeshInstance3D.new()
		node.mesh = piece.mesh
		node.material_override = paints[piece.sort]
		node.visibility_range_end = piece.end
		if piece.sort == CLEAR:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
		out.append(node)
	return out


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
	into[Mesh.ARRAY_NORMAL].append_array(Transform3D(at.basis, Vector3.ZERO) * (from[Mesh.ARRAY_NORMAL] as PackedVector3Array))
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
			out[piece.sort] = {"mesh": piece.mesh, "paint": SiteModel.paints(FAMILY)[piece.sort]}
	var list: Array[Dictionary] = []
	list.assign(out.values())
	return list
