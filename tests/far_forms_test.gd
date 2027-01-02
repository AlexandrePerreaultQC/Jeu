extends SceneTree
## Les formes lointaines des objets et des lieux couvrent autant que celle de près : simplifié à l'excès, un banc perdait
## ses planches dès dix mètres et un toit laissait voir le ciel. Des rayons lancés de plusieurs côtés comptent ce qui manque.
## Un échec ici : passer tools/blender/boucher_loin.gd sur ce modèle.
## godot --headless --path . -s tests/far_forms_test.gd

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const FOLDERS := ["res://assets/decor/objets/", "res://assets/decor/lieux/"]
const RAYS := 28            ## rayons de chaque côté de la grille
const WAYS := [Vector3(0.3, -0.3, -0.9), Vector3(-0.85, -0.5, 0.2)]
const LOST := 6.0           ## part (%) des rayons arrêtés de près qui peuvent passer de loin
const FEW := 60             ## une pièce qui arrête moins de rayons est trop menue pour en juger
const WHOLE := "vitrail"    ## les verres d'un vitrail gardent chacun leur couleur à toute distance
const CENTIMETRES := 100.0  ## Godot ne voit pas les triangles trop petits

var _found: Array[PackedStringArray] = []
var _glass := -1 ## la couche des vitraux dans la famille du modèle en cours
var _forms := PackedInt32Array()


func _initialize() -> void:
	var cells: Array[Array] = []
	for folder: String in FOLDERS:
		for file in DirAccess.get_files_at(folder):
			if file.ends_with(".res"):
				var from: Resource = load(folder + file)
				_glass = SiteModel.layer(from.get_meta("famille"), WHOLE) if from.has_meta("famille") else -1
				_gather(cells, file.get_basename(), from.get_meta("cases", []))
				var pieces: Dictionary = from.get_meta("pieces", {}) # les pièces à part d'un lieu
				for name: String in pieces:
					_gather(cells, name, pieces[name].cases)
	_found.resize(cells.size())
	_forms.resize(cells.size())
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: _found[k] = _cell(cells[k][0], cells[k][1], k, cells[k][2]), cells.size())
	WorkerThreadPool.wait_for_group_task_completion(task)
	var checks := 0
	var failed := 0
	for k in cells.size():
		checks += _forms[k]
		for line in _found[k]:
			failed += 1
			printerr("ÉCHEC : ", line)
	if checks == 0:
		failed += 1
		printerr("ÉCHEC : aucune forme lointaine regardée")
	print("far_forms_test : %d formes, %d échec(s)" % [checks, failed])
	quit(1 if failed > 0 else 0)


func _gather(cells: Array[Array], name: String, own: Array) -> void:
	for k in own.size():
		cells.append(["%s, pièce %d" % [name, k], own[k], _glass])


func _cell(name: String, cell: Resource, rank: int, glass: int) -> PackedStringArray:
	var out := PackedStringArray()
	var parts := PackedMesh.spread(cell)
	if parts.lods.is_empty():
		return out
	var panes := _panes(parts.arrays, parts.arrays[Mesh.ARRAY_INDEX], glass)
	for size: float in parts.lods:
		var left := _panes(parts.arrays, parts.lods[size], glass)
		if left != panes:
			out.append("%s, forme de %.3f m : %d verres de vitrail sur %d" % [name, size, left, panes])
	var at: PackedVector3Array = parts.arrays[Mesh.ARRAY_VERTEX]
	var box := AABB(at[0], Vector3.ZERO)
	for p in at:
		box = box.expand(p)
	var near := _solid(at, parts.arrays[Mesh.ARRAY_INDEX])
	var stopped: Array[Array] = []
	for way: Vector3 in WAYS:
		var side := way.cross(Vector3.UP).normalized()
		var up := side.cross(way).normalized()
		var wide := box.size.length()
		var hits := {}
		for y in RAYS:
			for x in RAYS:
				var from := box.get_center() - way.normalized() * wide + side * wide * ((x + 0.5) / RAYS - 0.5) + up * wide * ((y + 0.5) / RAYS - 0.5)
				if not near.intersect_ray(from * CENTIMETRES, way.normalized()).is_empty():
					hits[Vector2i(x, y)] = from
		for spot: Vector2i in hits: # pas sur le bord de la silhouette, qui bouge un peu
			if hits.has(spot + Vector2i.LEFT) and hits.has(spot + Vector2i.RIGHT) and hits.has(spot + Vector2i.UP) and hits.has(spot + Vector2i.DOWN):
				stopped.append([hits[spot], way.normalized()])
	if stopped.size() < FEW:
		return out
	for size: float in parts.lods:
		_forms[rank] += 1
		var far := _solid(at, parts.lods[size])
		var lost := 0
		for ray in stopped:
			if far.intersect_ray(ray[0] * CENTIMETRES, ray[1]).is_empty():
				lost += 1
		if lost * 100.0 / stopped.size() > LOST:
			out.append("%s, forme de %.3f m : %.1f %% manquent" % [name, size, lost * 100.0 / stopped.size()])
	return out


func _panes(arrays: Array, index: PackedInt32Array, glass: int) -> int:
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var out := 0
	for t in range(0, index.size(), 3):
		if colors[index[t]].a8 == glass:
			out += 1
	return out


func _solid(at: PackedVector3Array, index: PackedInt32Array) -> TriangleMesh:
	var faces := PackedVector3Array()
	faces.resize(index.size())
	for i in index.size():
		faces[i] = at[index[i]] * CENTIMETRES
	var solid := TriangleMesh.new()
	solid.create_from_faces(faces)
	return solid
