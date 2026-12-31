extends SceneTree
## Bouche les trous des formes lointaines (objets, maisons, lieux) : simplifiés, un banc perdait les trois quarts de ses
## planches dès dix mètres et un toit laissait voir le ciel entre ses tuiles ; tout « se créait » quand on approchait.
## Chaque forme trouée (trous_loin.gd) reçoit les faces qui lui manquent, prises à une forme aux points regroupés ; trop
## trouée, elle est refaite ainsi tout entière. Celle qui n'allège plus assez disparaît : la précédente sert plus loin.
## Les toits de LINED ont des fentes même de près : une doublure, tirée d'une forme lointaine, passe sous leurs tuiles.
## Relancer l'outil ne change plus rien. Après graver_lieu.gd et images_loin.gd, avant tasser.gd ; il faut un affichage :
##   xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/blender/boucher_loin.gd [-- --noms=tour_2,banc_2]
##       [--regarder] (mesurer sans rien changer) [--part=0 --parts=4] (partager le travail entre plusieurs lancements)

const Holes := preload("res://tools/blender/trous_loin.gd")
const FineMesh := preload("res://tools/blender/maille_fine.gd")
const Graver := preload("res://tools/blender/graver_lieu.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const FOLDERS := ["res://assets/decor/objets/", "res://assets/decor/lieux/"]
const SOUND := 0.15     ## part perdue permise (%)
const RUINED := 15.0    ## au-delà, la forme est refaite tout entière
const COARSE := 2.0     ## cases de la forme refaite, en points de l'écran
const ROUNDS := 4       ## passes de bouchage au plus
const ONE_SIDED := "plein"  ## la sorte de pièce qui ne se voit que de face (site_model.gd)
const WORTH := 0.85     ## une forme ne vaut la peine que sous cette part des triangles de la précédente
const LINED := ["tour_1", "tour_2", "eglise_1"]
## La doublure : « from », rang de la forme dont elle vient ; « deep », de combien elle passe dessous (m) ; « slope », pente
## de ses faces (hauteur de leur normale), pour ne boucher que des toits ; « leak », fentes permises (%), vues au grain « grain » (m).
const LINING := {"from": 1, "deep": 0.05, "slope": Vector2(0.15, 0.9), "leak": 0.05, "grain": 0.012}
## Modèles qui ne gardent que leurs formes d'au plus ce grain (m) ; 0 : celle de près partout, ils sont assez légers. Les
## formes simplifiées des portes de bourg mettaient des dents à leur corniche, lisse de près : elle changeait d'un coup.
const FINEST_ONLY := {"arche_1": 0.0, "arche_2": 0.0}
## Matières qui gardent toutes leurs faces dans toutes les formes : les verres d'un vitrail, fondus de loin en quelques
## faces, prenaient la couleur d'un seul ; les fenêtres d'une église devenaient toutes rouges (essai : far_forms_test.gd).
const WHOLE: Array[String] = ["vitrail"]

var _eye := Holes.new()
var _whole: Array[int] = [] ## leurs couches, dans la famille du modèle en cours
var _look := false


func _initialize() -> void:
	_run()


func _run() -> void:
	var only: Array = []
	var part := 0
	var parts := 1
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		if arg.begins_with("--noms="):
			only = Array(value.split(","))
		elif arg.begins_with("--part="):
			part = value.to_int()
		elif arg.begins_with("--parts="):
			parts = value.to_int()
		elif arg == "--regarder":
			_look = true
	root.add_child(_eye)
	await process_frame
	var paths: Array[String] = []
	for folder: String in FOLDERS:
		for file in DirAccess.get_files_at(folder):
			if file.ends_with(".res") and (only.is_empty() or only.has(file.get_basename())):
				paths.append(folder + file)
	for k in range(part, paths.size(), parts):
		await _file(paths[k])
	quit()


func _file(path: String) -> void:
	var file: Resource = load(path)
	var name := path.get_file().get_basename()
	var changed := false
	_whole.clear()
	if file.has_meta("famille"):
		_whole.assign(WHOLE.map(func(paint: String) -> int: return SiteModel.layer(file.get_meta("famille"), paint)))
		_whole.erase(-1)
	var cells: Array = file.get_meta("cases", []).duplicate()
	for k in cells.size():
		changed = await _cell(cells, k, "%s.%d" % [name, k]) or changed
	var pieces: Dictionary = file.get_meta("pieces", {}).duplicate(true)
	for piece: String in pieces:
		var own: Array = pieces[piece].cases.duplicate()
		for k in own.size():
			changed = await _cell(own, k, "%s/%s.%d" % [name, piece, k]) or changed
		pieces[piece].cases = own
	if not changed or _look:
		return
	if not cells.is_empty():
		file.set_meta("cases", cells)
	if not pieces.is_empty():
		file.set_meta("pieces", pieces)
	print(name, " : ", error_string(ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)))


## Ajoute à la pièce la doublure de son toit ; rend le nombre de ses triangles.
func _line(parts: Dictionary) -> int:
	var sizes: Array = parts.lods.keys()
	sizes.sort()
	if sizes.size() <= LINING.from:
		return 0
	var arrays: Array = parts.arrays
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var far: PackedInt32Array = parts.lods[sizes[LINING.from]]
	var roof := PackedInt32Array()
	for t in range(0, far.size(), 3):
		var up := (at[far[t + 2]] - at[far[t]]).cross(at[far[t + 1]] - at[far[t]]).normalized().y
		if up > LINING.slope.x and up < LINING.slope.y:
			roof.append_array(far.slice(t, t + 3))
	var closed := arrays.duplicate()
	closed[Mesh.ARRAY_INDEX] = roof
	if await _eye.holes(closed, arrays[Mesh.ARRAY_INDEX], LINING.grain) <= LINING.leak:
		return 0
	var added := PackedInt32Array()
	for t in range(0, roof.size(), 3):
		var out := (at[roof[t + 2]] - at[roof[t]]).cross(at[roof[t + 1]] - at[roof[t]]).normalized()
		for i in roof.slice(t, t + 3):
			added.append(arrays[Mesh.ARRAY_VERTEX].size())
			for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
				if arrays[kind] != null:
					var value: Variant = arrays[kind][i]
					arrays[kind].append(value - out * float(LINING.deep) if kind == Mesh.ARRAY_VERTEX else value)
	arrays[Mesh.ARRAY_INDEX].append_array(added)
	for size: float in sizes.slice(0, LINING.from):
		parts.lods[size].append_array(added)
	return added.size() / 3


## Les faces de ces couches (ours), ou toutes les autres.
static func kept(colors: PackedColorArray, shape: PackedInt32Array, layers: Array[int], ours: bool) -> PackedInt32Array:
	var out := PackedInt32Array()
	for t in range(0, shape.size(), 3):
		if (colors[shape[t]].a8 in layers) == ours:
			out.append_array(shape.slice(t, t + 3))
	return out


func _cell(cells: Array, k: int, name: String) -> bool:
	var parts := PackedMesh.spread(cells[k])
	var arrays: Array = parts.arrays
	var both: bool = cells[k].get_meta("sorte") != ONE_SIDED
	var lining := 0
	if name.get_slice(".", 0) in LINED and not both and not _look:
		lining = await _line(parts)
	var whole: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var patches := PackedInt32Array()
	var sizes: Array = parts.lods.keys()
	sizes.sort()
	var lods := {}
	var glass := kept(arrays[Mesh.ARRAY_COLOR], whole, _whole, true)
	var line := "%s %s (%d)" % [name, cells[k].get_meta("sorte"), whole.size() / 3]
	var before := whole.size()
	var changed := lining > 0
	if changed:
		line += " doublure %d" % lining
	for size: float in sizes:
		if size > FINEST_ONLY.get(name.get_slice(".", 0), INF) and not _look:
			changed = true
			line += " | %.3f ôtée" % size
			continue
		var shape: PackedInt32Array = parts.lods[size]
		if not glass.is_empty() and not _look and kept(arrays[Mesh.ARRAY_COLOR], shape, _whole, true).size() != glass.size():
			shape = kept(arrays[Mesh.ARRAY_COLOR], shape, _whole, false) + glass
			changed = true
			line += " vitraux"
		var lost: float = await _eye.holes(arrays, shape, size, both)
		line += " | %.3f %d %.2f%%" % [size, shape.size() / 3, lost]
		if lost > SOUND and not _look:
			changed = true
			if patches.is_empty():
				patches = FineMesh._patches(arrays[Mesh.ARRAY_VERTEX].size(), whole)
			if lost > RUINED:
				shape = FineMesh._clumped(arrays[Mesh.ARRAY_VERTEX], whole, patches, size * COARSE)
				lost = await _eye.holes(arrays, shape, size, both)
			var fine := FineMesh._clumped(arrays[Mesh.ARRAY_VERTEX], whole, patches, size)
			for turn in ROUNDS:
				if lost <= SOUND:
					break
				shape = shape + _eye.missing(arrays, fine if turn < ROUNDS / 2 else whole)
				lost = await _eye.holes(arrays, shape, size, both)
			line += " -> %d %.2f%%" % [shape.size() / 3, lost]
			if shape.size() > before * WORTH:
				line += " ôtée"
				continue
		lods[size] = shape
		before = shape.size()
	print(line)
	if not changed:
		return false
	parts.lods = lods
	var fresh: Resource = PackedMesh.pack(PackedMesh.build(parts), Graver.FINEST)
	for key: String in ["sorte", "fin"]:
		fresh.set_meta(key, cells[k].get_meta(key))
	cells[k] = fresh
	return true
