extends SceneTree
## Pose la rampe des escaliers dans les maisons à étage : leurs modèles n'avaient que le poteau du bas. Une main courante et
## ses barreaux, aux places de DeckPlan.banister, dans le bois et la teinte de ce poteau. À relancer après avoir gravé
## une maison à étage, avant tasser.gd ; un modèle qui a déjà sa rampe (méta « rampe ») n'est pas touché :
##   godot --headless --path . -s tools/blender/poser_rampe.gd

const DeckPlan := preload("res://src/world/deck_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const Generator := preload("res://src/world/island_generator.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const Graver := preload("res://tools/blender/graver_lieu.gd")

const PATH := "res://assets/decor/objets/%s.res"
const DONE := "rampe"
const HAND := Vector2(0.09, 0.07)  ## main courante : largeur, épaisseur
const BAR := 0.045                 ## côté d'un barreau
const INSET := 0.02                ## les barreaux, en retrait du limon vers les marches
const GRAIN := Vector2(2.4, 1.0)   ## une image de bois : tant de mètres le long du fil, et en travers
const POST := 1.05                 ## hauteur du poteau du bas
const ISLANDS := 6                 ## îles où chercher une maison de chaque sorte


func _initialize() -> void:
	var homes := {}
	for number in range(1, ISLANDS + 1):
		for b: Dictionary in Generator.new().generate(number).buildings:
			if HomeCatalog.HOMES.get(b.kind, {}).has("upstairs") and PropLooks.HOUSES.has(b.kind):
				homes[b.kind] = b
	for kind: String in PropLooks.HOUSES:
		if not HomeCatalog.HOMES.get(kind, {}).has("upstairs"):
			continue
		if not homes.has(kind):
			printerr(kind, " : aucune maison sur ces îles")
			continue
		for family: int in PropLooks.HOUSES[kind]:
			_house("maison_%s_%d" % [kind, family], homes[kind])
	quit()


func _house(name: String, b: Dictionary) -> void:
	var path := PATH % name
	var file: Resource = load(path)
	if file.has_meta(DONE):
		return
	var plan := DeckPlan.make(b)
	var ramp: Dictionary = plan.ramps[0]
	var low: float = plan.floors[0].box.position.y
	var line := DeckPlan.banister(ramp, low)
	var cells: Array = file.get_meta("cases").duplicate()
	for k in cells.size():
		var parts := PackedMesh.spread(cells[k])
		var model := _post(parts.arrays, ramp)
		if cells[k].get_meta("sorte") != "plein" or model < 0:
			continue
		var added := PackedInt32Array()
		_beam(parts.arrays, added, model, line[0], line[1], HAND)
		var steps := DeckPlan.steps(ramp)
		for step: AABB in steps:
			var x := step.get_center().x
			var z: float = ramp.z1 - INSET
			var top := minf(lerpf(line[0].y, line[1].y, (x - line[0].x) / (line[1].x - line[0].x)), low)
			_beam(parts.arrays, added, model, Vector3(x, step.end.y, z), Vector3(x, top, z), Vector2(BAR, BAR))
		parts.arrays[Mesh.ARRAY_INDEX].append_array(added)
		for size: float in parts.lods:
			parts.lods[size].append_array(added)
		var fresh: Resource = PackedMesh.pack(PackedMesh.build(parts), Graver.FINEST)
		for key: String in ["sorte", "fin"]:
			fresh.set_meta(key, cells[k].get_meta(key))
		cells[k] = fresh
		file.set_meta("cases", cells)
		file.set_meta(DONE, true)
		@warning_ignore("integer_division")
		print(name, " : ", steps.size(), " barreaux, ", added.size() / 3, " triangles, ", error_string(ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)))
		return
	printerr(name, " : poteau introuvable")


## Un sommet du haut du poteau, sur sa face tournée vers la pièce ; -1 s'il n'est pas dans cette pièce du modèle.
func _post(arrays: Array, ramp: Dictionary) -> int:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var top := Vector3(ramp.x0 - 0.02, POST, ramp.z1)
	for i in at.size():
		if absf(at[i].y - top.y) < 0.02 and normals[i].z > 0.95 and Vector2(at[i].x - top.x, at[i].z - top.z).length() < 0.12:
			return i
	return -1


## Une pièce de bois de from à to, large de size.x (vers z ou en travers) et épaisse de size.y, au grain du sommet « model ».
func _beam(arrays: Array, index: PackedInt32Array, model: int, from: Vector3, to: Vector3, size: Vector2) -> void:
	var along := (to - from).normalized()
	var side := Vector3.BACK
	var over := side.cross(along).normalized()
	var length := from.distance_to(to)
	var start := fposmod(from.x * 0.37, 1.0) # chaque pièce a son bout de fil
	for face: Array in [[side, over, size.x, size.y], [-side, over, size.x, size.y], [over, side, size.y, size.x],
			[-over, side, size.y, size.x]]:
		var out: Vector3 = face[0]
		var wide: Vector3 = face[1]
		_quad(arrays, index, model, [from + out * face[2] * 0.5 - wide * face[3] * 0.5, to + out * face[2] * 0.5 - wide * face[3] * 0.5,
				to + out * face[2] * 0.5 + wide * face[3] * 0.5, from + out * face[2] * 0.5 + wide * face[3] * 0.5], out,
				[Vector2(start, 0), Vector2(start + length / GRAIN.x, 0), Vector2(start + length / GRAIN.x, face[3] / GRAIN.y), Vector2(start, face[3] / GRAIN.y)])


func _quad(arrays: Array, index: PackedInt32Array, model: int, corners: Array, out: Vector3, spots: Array) -> void:
	var base: int = arrays[Mesh.ARRAY_VERTEX].size()
	for k in 4:
		arrays[Mesh.ARRAY_VERTEX].append(corners[k])
		arrays[Mesh.ARRAY_NORMAL].append(out)
		arrays[Mesh.ARRAY_TEX_UV].append(spots[k])
		arrays[Mesh.ARRAY_TEX_UV2].append(arrays[Mesh.ARRAY_TEX_UV2][model])
		arrays[Mesh.ARRAY_COLOR].append(arrays[Mesh.ARRAY_COLOR][model])
	# Sens horaire vu de dehors : la face visible.
	var turned := (corners[1] - corners[0] as Vector3).cross(corners[2] - corners[0]).dot(out) > 0.0
	for k: int in ([0, 2, 1, 0, 3, 2] if turned else [0, 1, 2, 0, 2, 3]):
		index.append(base + k)
