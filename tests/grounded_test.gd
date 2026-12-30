extends SceneTree
## Rien ne flotte : arbres, rochers, buissons, herbes, braseros, blocs des repaires et des
## grottes, petits objets du sol touchent le sol ou une paroi.
## godot --headless --path . -s tests/grounded_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const CaveMesh := preload("res://src/world/cave_mesh.gd")
const CaveNetMesh := preload("res://src/world/cave_net_mesh.gd")
const Themes := preload("res://src/world/lair_themes.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const Style := preload("res://src/world/ground_style.gd")
const NatureLooks := preload("res://src/view/nature_looks.gd")
const NatureModel := preload("res://src/view/nature_model.gd")
const NatureView := preload("res://src/view/nature_view.gd")
const TownWorks := preload("res://src/view/town_works.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS: Array[int] = [1, 7, 531010, 345674]
const GAP := 0.15 ## m de jour tolérés sous une assise

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	OS.add_logger(_errors)
	for seed_value in SEEDS:
		var data := IslandGenerator.generate(seed_value)
		_test_plants(data, seed_value)
		_test_feet(data, seed_value)
		_test_summits(data, seed_value)
		_test_fires(data, seed_value)
		_test_wall_torches(data, seed_value)
		_test_lair_blocks(data, seed_value)
		_test_gates(data, seed_value)
		_test_details(data, seed_value)
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


## Le plus grand jour sous une assise ronde, sondée plus finement que ne le fait l'île.
func _air(data: IslandData, at: Vector3, radius: float) -> float:
	var out := at.y - data.height_at(at.x, at.z)
	for ring: float in [0.5, 1.0]:
		for k in 16:
			var a := k * TAU / 16.0
			out = maxf(out, at.y - data.height_at(at.x + cos(a) * radius * ring, at.z + sin(a) * radius * ring))
	return out


func _test_plants(data: IslandData, seed_value: int) -> void:
	var lists := {"trees": data.trees, "bush": data.bushes, "grass": data.grass}
	for label: String in lists:
		var worst := 0.0
		var where := Vector3.ZERO
		for item: Dictionary in lists[label]:
			var foot: Array = IslandData.FOOTING[item.kind if label == "trees" else label]
			var air: float = _air(data, item.pos, float(foot[0]) * item.scale) - float(foot[1]) * item.scale
			if air > worst:
				worst = air
				where = item.pos
		_check(worst <= GAP, "île %d, %s : un décor flotte de %.2f m en %s" % [seed_value, label, worst, where])


## Les plantes telles qu'elles se dessinent : leur pied suit la pente du sol, aucun côté ne reste en l'air.
func _test_feet(data: IslandData, seed_value: int) -> void:
	var plants := NatureLooks.of_trees(data, data.trees)
	for more: Array[Dictionary] in [NatureLooks.of_bushes(data), NatureLooks.of_grass(data), NatureLooks.of_crops(data)]:
		plants.append_array(more)
	var worst := {} # modèle -> [jour (m), où]
	for p in plants:
		var air := _side_air(data, p.at.origin, p.slope, float(NatureLooks.SORTS[NatureLooks.MODELS[p.model]].foot) * p.at.basis.x.length())
		if air > worst.get(p.model, [0.0])[0]:
			worst[p.model] = [air, p.at.origin]
	for model: String in worst:
		_check(worst[model][0] <= GAP, "île %d, %s : un côté flotte de %.2f m en %s" % [seed_value, model, worst[model][0], worst[model][1]])


## Le plus grand jour entre le bord d'une plante, à ce rayon (m), et le sol qu'on voit, une fois couchée le long de la pente comme le
## fait nature_vertex.gdshaderinc.
func _side_air(data: IslandData, at: Vector3, slope: Vector2, radius: float) -> float:
	var out := at.y - data.surface_at(at.x, at.z)
	for k in 12:
		var side := Vector2.from_angle(k * TAU / 12.0) * radius
		out = maxf(out, at.y + slope.dot(side) - data.surface_at(at.x + side.x, at.z + side.y))
	return out


## Les sapins semés sur une montagne creuse se dessinent sur sa voûte, jamais dans la salle qu'elle couvre.
func _test_summits(data: IslandData, seed_value: int) -> void:
	for lair: Dictionary in data.mountains:
		if lair.has("net"): # une grotte en réseau : ses arbres poussent sur le relief
			continue
		var crust := MeshBuilder.new()
		var trees: Array[Dictionary] = []
		CaveMesh.build(MeshBuilder.new(), crust, data, lair, lair.spec, trees)
		var plants := NatureLooks.of_trees(data, trees)
		_check(not trees.is_empty() and plants.size() == trees.size(), "île %d, %s : %d sapins dessinés au sommet pour %d" % [seed_value, lair.kind, plants.size(), trees.size()])
		var worst := 0.0
		var side := 0.0
		for k in plants.size():
			var p := plants[k]
			var foot: float = NatureLooks.SORTS[NatureLooks.MODELS[p.model]].foot * p.at.basis.x.length()
			var steeper: float = (trees[k].slope - p.slope).length() * foot # ce que son pied ne suit pas : il s'enfonce d'autant
			worst = maxf(worst, _off_rock(crust.verts, p.at.origin) - steeper)
			side = maxf(side, _rim_air(crust.verts, p.at.origin, p.slope, foot))
		_check(worst <= CaveMesh.TREE_SINK + GAP, "île %d, %s : un sapin du sommet est à %.1f m de la roche" % [seed_value, lair.kind, worst])
		_check(side <= GAP, "île %d, %s : un sapin du sommet a un côté à %.2f m au-dessus de la roche" % [seed_value, lair.kind, side])
		var needles := _under_needles(crust.verts, lair)
		_check(needles.x <= GAP, "île %d, %s : une aiguille du sommet laisse voir son dessous, à %.1f m de la roche" % [seed_value, lair.kind, needles.x])
		_check(needles.y >= CaveMesh.VAULT_BUMP, "île %d, %s : le pied d'une aiguille perce le plafond de la salle (%.1f m)" % [seed_value, lair.kind, needles.y])


## Le dessous des aiguilles de la pointe, les seules faces de la croûte qui regardent le sol au-dessus de la salle : le plus grand jour
## (m) qu'on voit sous l'un d'eux, puis la hauteur du plus bas au-dessus du plafond de la salle.
func _under_needles(faces: PackedVector3Array, lair: Dictionary) -> Vector2:
	var unders := {} # où commence la face -> son milieu
	var lids := PackedVector3Array() # le milieu de celles qui regardent le ciel : une aiguille posée dessus, son pied, ne montre rien
	for i in range(0, faces.size(), 3):
		var middle := (faces[i] + faces[i + 1] + faces[i + 2]) / 3.0
		var down := (faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i]).normalized().y
		if down < -0.999:
			lids.append(middle)
		elif down > 0.999 and Vector2(middle.x - lair.pos.x, middle.z - lair.pos.y).length() < float(lair.spec.massif.cap):
			unders[i] = middle
	var out := Vector2(0.0, INF)
	for i: int in unders:
		var middle: Vector3 = unders[i]
		out.y = minf(out.y, middle.y - lair.y - float(lair.spec.massif.ceiling))
		if Array(lids).any(func(lid: Vector3) -> bool: return lid.distance_to(middle) < 0.05):
			continue
		for k in 3:
			var edge := faces[i + k]
			out.x = maxf(out.x, _rim_air(faces, edge + (edge - middle).normalized() * 0.05, Vector2.ZERO, 0.0))
	return out


## Le plus grand jour entre le bord d'une plante couchée le long de sa pente et ces faces.
func _rim_air(faces: PackedVector3Array, at: Vector3, slope: Vector2, radius: float) -> float:
	var near := PackedVector3Array()
	var foot := Rect2(at.x - radius, at.z - radius, radius * 2.0, radius * 2.0)
	for i in range(0, faces.size(), 3):
		var box := Rect2(faces[i].x, faces[i].z, 0.0, 0.0).expand(Vector2(faces[i + 1].x, faces[i + 1].z)).expand(Vector2(faces[i + 2].x, faces[i + 2].z))
		if box.intersects(foot, true):
			near.append_array([faces[i], faces[i + 1], faces[i + 2]])
	var out := 0.0
	for k in 12:
		var side := Vector2.from_angle(k * TAU / 12.0) * radius
		var point := at + Vector3(side.x, slope.dot(side), side.y)
		var buried := false
		var below := INF
		for i in range(0, near.size(), 3):
			buried = buried or Geometry3D.ray_intersects_triangle(point, Vector3.UP, near[i], near[i + 1], near[i + 2]) != null
			var hit: Variant = Geometry3D.ray_intersects_triangle(point, Vector3.DOWN, near[i], near[i + 1], near[i + 2])
			if hit != null:
				below = minf(below, point.distance_to(hit))
		if not buried:
			out = maxf(out, below)
	return out


## Écart vertical (m) entre ce point et la face la plus proche au-dessus ou au-dessous de lui.
func _off_rock(faces: PackedVector3Array, at: Vector3) -> float:
	var out := INF
	for i in range(0, faces.size(), 3):
		for way: Vector3 in [Vector3.UP, Vector3.DOWN]:
			var hit: Variant = Geometry3D.ray_intersects_triangle(at - way * 0.01, way, faces[i], faces[i + 1], faces[i + 2])
			if hit != null:
				out = minf(out, at.distance_to(hit))
	return out


func _test_fires(data: IslandData, seed_value: int) -> void:
	for lair: Dictionary in data.lairs + data.caves:
		for at: Vector3 in lair.net.torches if lair.has("net") else Themes.fires(data, lair):
			var air := _air(data, at, Themes.FIRE_FOOT)
			var rise := data.height_at(at.x, at.z) - at.y
			_check(air <= GAP and rise <= 0.5, "île %d, %s : brasero en l'air (%.2f m) ou enterré (%.2f m)" % [
					seed_value, lair.kind, air, rise])


## Les torches des parois touchent la roche : aucune ne flotte, aucune ne manque.
func _test_wall_torches(data: IslandData, seed_value: int) -> void:
	for lair: Dictionary in data.mountains:
		var torches: Array
		var walls := PackedVector3Array()
		if lair.has("net"):
			var parts := CaveNetMesh.build(data, lair)
			torches = parts.torches
			walls = parts.faces
			_check(torches.size() == lair.net.torches.size(), "île %d, %s : %d torche(s) au mur sur %d" % [
					seed_value, lair.kind, torches.size(), lair.net.torches.size()])
		else:
			torches = CaveMesh.wall_torches(data, lair, lair.spec)
			walls = CaveMesh.ring_faces(data, lair)
			_check(torches.size() == lair.spec.massif.torches.size(), "île %d, %s : torche(s) sans paroi" % [
					seed_value, lair.kind])
		var worst := 0.0
		for torch: Dictionary in torches:
			var at: Vector3 = torch.at
			var air := absf(at.y - data.height_at(at.x, at.z)) # le relief, pour les parois qui en sont
			var from: Vector3 = at + torch.out * 0.5
			for i in range(0, walls.size(), 3):
				var hit: Variant = Geometry3D.ray_intersects_triangle(from, -torch.out, walls[i], walls[i + 1], walls[i + 2])
				if hit != null:
					air = minf(air, (hit as Vector3).distance_to(at))
			worst = maxf(worst, air)
		_check(worst <= 0.1, "île %d, %s : une torche flotte à %.2f m de la paroi" % [seed_value, lair.kind, worst])


## Les blocs des repaires et des grottes : les quatre coins de leur pied (0,5 m sous « pos »
## au moins) sont sous le sol.
func _test_lair_blocks(data: IslandData, seed_value: int) -> void:
	var worst := 0.0
	var where := ""
	for b: Dictionary in data.buildings:
		if not b.get("lair", false):
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for x: float in [-0.5, 0.5]:
			for z: float in [-0.3, 0.3]:
				var p: Vector3 = xf * Vector3(x * b.size.x, 0.0, z * b.size.z)
				var air: float = b.pos.y - 0.3 - data.height_at(p.x, p.z)
				if air > worst:
					worst = air
					where = "%s en %s" % [b.kind, b.pos]
	_check(worst <= GAP, "île %d : un bloc flotte de %.2f m (%s)" % [seed_value, worst, where])


## Les portes des villes : la maçonnerie descend DEEP m sous « pos », les battants de SILL.
func _test_gates(data: IslandData, seed_value: int) -> void:
	var worst := 0.0
	for b: Dictionary in data.buildings:
		if not b.kind.begins_with("gate_"):
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var foot := -(TownWorks.SILL if b.kind == "gate_leaf" else TownWorks.DEEP)
		for x: float in [-0.5, 0.0, 0.5]:
			for z: float in [-0.5, 0.5]:
				var p: Vector3 = xf * Vector3(x * b.size.x, 0.0, z * b.size.z)
				worst = maxf(worst, b.pos.y + foot - data.height_at(p.x, p.z))
	_check(worst <= 0.25, "île %d : une porte flotte de %.2f m" % [seed_value, worst])


## Les petites choses semées près du joueur, autour des montagnes (là où les pentes sont les plus raides), chacune sur toute sa
## largeur : comme si tout y était de roche, puis d'herbe.
func _test_details(data: IslandData, seed_value: int) -> void:
	var worst := 0.0
	var count := 0
	for kind: float in [Style.KIND_ROCK, Style.KIND_GRASS]:
		var details := GroundDetails.new()
		details.setup(data, func(_i: int) -> Color: return Color(1, 1, 1, kind))
		for lair: Dictionary in data.mountains:
			for k in 8:
				var p: Vector2 = lair.pos + Vector2.from_angle(k * 2.4) * sqrt(k / 8.0) * (float(lair.clear) if lair.has("net") else float(lair.spec.massif.foot))
				details._compute(Vector2i((p / Style.DETAIL_CHUNK).floor()))
				for model: String in details._made.things:
					var box := NatureModel.form(model, 0).get_aabb()
					var all: PackedFloat32Array = details._made.things[model]
					for i in range(0, all.size(), NatureView.FLOATS): # le placement en trois lignes, la marque de la pente à la fin
						var size := Vector3(all[i], all[i + 4], all[i + 8]).length()
						var mark := int(all[i + NatureView.FLOATS - 1])
						@warning_ignore("integer_division")
						var slope := (Vector2(mark / 45, mark % 45) / 22.0 - Vector2.ONE) * NatureLooks.STEEP
						worst = maxf(worst, _side_air(data, Vector3(all[i + 3], all[i + 7], all[i + 11]), slope, maxf(box.size.x, box.size.z) * 0.5 * size))
						count += 1
		details.free()
	_check(count > 1000, "île %d : %d petites choses seulement" % [seed_value, count])
	_check(worst <= GAP, "île %d : une petite chose du sol flotte de %.2f m" % [seed_value, worst])


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)
