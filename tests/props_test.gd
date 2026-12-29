extends SceneTree
## Les objets du décor et les coffres au modèle choisi (view/prop_looks.gd, view/chest_view.gd) : chaque lieu a son
## style, chaque modèle tient dans sa boîte de collision, rien ne disparaît avec la distance, et les râteliers de la salle
## du trône arrêtent les tirs sans prendre la place du butin.
## godot --headless --path . -s tests/props_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const PropField := preload("res://src/view/prop_field.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const LootTable := preload("res://src/game/loot_table.gd")

const ISLANDS := [1, 2, 3]
const OUT := 0.5        ## ce qui peut sortir de la boîte sans gêner : bout d'un tronc, manche posé contre (m)
const HEAD := 2.0       ## … sous cette hauteur ; une toile au-dessus des têtes déborde davantage
const LOW := 0.65       ## part de la hauteur de la boîte que l'objet remplit au moins
const AIR := 2.6        ## hauteur au plus au-dessus de la boîte : montants d'un étal, pointes d'un râtelier (m)
const FAR_FILL := 0.65  ## part de la boîte que la forme de loin remplit au moins : sans les brancards, trop minces

var _failed := 0


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	_styles()
	_models()
	_field()
	_chests()
	_racks()
	print("%s objets du décor" % ("OK" if _failed == 0 else "%d échec(s)" % _failed))
	quit(1 if _failed > 0 else 0)


func _check(good: bool, what: String) -> void:
	if not good:
		_failed += 1
		printerr("ÉCHEC : " + what)


## Chaque lieu a son style : la côte, les riches, le château, le reste ; et une île a les quatre.
func _styles() -> void:
	for seed_value: int in ISLANDS:
		var data := IslandGenerator.generate(seed_value)
		var seen := {}
		for k in data.villages.size():
			var village: Dictionary = data.villages[k]
			var style := Styles.of_village(data, k)
			seen[style] = true
			_check(not village.has("coast") or style == Styles.SEA, "île %d : le village côtier %d n'a pas le style de la plage" % [seed_value, k])
			_check(style != Styles.GUILD or int(village.tier) >= Styles.RICH, "île %d : le village %d, de niveau %d, a le style des riches" % [seed_value, k, village.tier])
			_check(Styles.at(data, village.pos.x, village.pos.y) == style, "île %d : le milieu du village %d n'a pas son style" % [seed_value, k])
		_check(Styles.at(data, 0.0, IslandData.CASTLE_HALF - 4.0) == Styles.CASTLE, "île %d : la cour du château n'a pas le sien" % seed_value)
		_check(seen.size() == 3, "île %d : %d styles de village, 3 attendus" % [seed_value, seen.size()])
		for spawn: Vector3 in data.spawns:
			_check(Styles.at(data, spawn.x, spawn.z) == Styles.SEA, "île %d : un départ n'est pas à la plage" % seed_value)


## Chaque modèle existe, tient dans la boîte que connaissent les règles, et sa forme de loin a la même silhouette.
func _models() -> void:
	PropModel.prepare(PropLooks.all())
	for kind: String in PropLooks.PROPS:
		var size: Vector3 = PlaceCatalog.PROPS[kind].size
		_check(not PlaceCatalog.PROPS[kind].has("shape"), "%s : deux dessins, une forme et un modèle" % kind)
		for style: int in [Styles.MIST, Styles.GUILD, Styles.SEA, Styles.CASTLE]:
			var name := PropLooks.of(kind, style)
			var holder := Node3D.new()
			var points := PackedVector3Array()
			for piece in PropModel.build(holder, name):
				points.append_array(piece.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
			holder.free()
			var box := _box(points)
			var low := _box(Array(points).filter(func(p: Vector3) -> bool: return p.y < HEAD))
			for axis: int in [0, 2]:
				_check(low.position[axis] > -size[axis] * 0.5 - OUT and low.end[axis] < size[axis] * 0.5 + OUT,
						"%s : sort de sa boîte de %.2f m" % [name, maxf(-size[axis] * 0.5 - low.position[axis], low.end[axis] - size[axis] * 0.5)])
			_check(box.position.y > -0.3 and box.end.y > size.y * LOW and box.end.y < size.y + AIR,
					"%s : de %.2f à %.2f m de haut pour une boîte de %.2f m" % [name, box.position.y, box.end.y, size.y])
			var far := PropModel.new_far()
			PropModel.append_far(far, name, Transform3D.IDENTITY)
			var away := _box(far[Mesh.ARRAY_VERTEX])
			for axis: int in [0, 2]:
				_check(away.size[axis] > size[axis] * FAR_FILL,
						"%s : de loin, il n'occupe que %s d'une boîte de %s" % [name, away, size])
			_check(away.end.y > size.y * LOW, "%s : de loin, il n'a que %.2f m de haut" % [name, away.end.y])


func _box(points: Variant) -> AABB:
	var out := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		out = out.expand(p)
	return out


## D'où qu'on regarde, un objet est dessiné : à part, ou avec ceux de son carré.
func _field() -> void:
	var field := PropField.new()
	root.add_child(field)
	var spots := [Vector3(2, 0, 3), Vector3(30, 1, 30), Vector3(14, 0, 9), Vector3(200, 4, -70)]
	for at: Vector3 in spots:
		field.add("charrette_1", Transform3D(Basis(Vector3.UP, at.x), at))
	field.finish()
	var squares := field.get_children().filter(func(node: Node) -> bool: return node is MeshInstance3D)
	_check(squares.size() == 2, "%d mailles communes, 2 attendues" % squares.size())
	for holder: Node in field.get_children():
		if holder is MeshInstance3D:
			continue
		for piece: MeshInstance3D in holder.get_children():
			if piece.visibility_range_end < PropField.MERGED: # une touffe, un emblème peint
				continue
			var middle := piece.global_transform * piece.get_aabb().get_center()
			var covered := squares.any(func(square: MeshInstance3D) -> bool:
					var centre := square.global_transform * square.get_aabb().get_center()
					return square.visibility_range_begin + centre.distance_to(middle) <= piece.visibility_range_end + 0.01)
			_check(covered, "une pièce s'efface à %.1f m avant que la maille commune la remplace" % piece.visibility_range_end)
	field.free()


## Les trois coffres, fermés puis ouverts, à la taille demandée.
func _chests() -> void:
	for style: int in ChestView.LOOKS:
		for size: Vector3 in [Vector3(1.1, 0.6, 0.7), Vector3(0.85, 0.55, 0.65), Vector3(1.2, 0.65, 0.8)]:
			var chest := ChestView.make(style, size)
			root.add_child(chest)
			var box := _box_of(chest)
			_check(absf(box.size.x - size.x) < 0.32 and absf(box.size.z - size.z) < 0.2 and absf(box.position.y) < 0.02,
					"coffre %d : %s pour une boîte de %s" % [chest.look, box.size, size])
			_check(not chest.is_open(), "un coffre neuf est ouvert")
			chest.set_open(true)
			_check(chest.is_open() and chest.find_children("*", "MeshInstance3D", true, false).filter(
					func(node: MeshInstance3D) -> bool: return node.visible).size() == 2, "coffre ouvert : ni caisse ni couvercle")
			chest.set_open(false)
			_check(not chest.is_open() and _box_of(chest).is_equal_approx(box), "coffre mal refermé")
			chest.free()


func _box_of(chest: Node3D) -> AABB:
	var out := AABB()
	for node: MeshInstance3D in chest.find_children("*", "MeshInstance3D", true, false):
		if node.visible:
			var box := node.global_transform * node.get_aabb()
			out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


## Les râteliers de la salle du trône : adossés aux murs, dans la salle, hors du butin et du trône.
func _racks() -> void:
	var size: Vector3 = PlaceCatalog.PROPS[ThroneHall.RACK].size
	var deep := size.z
	var walls := ThroneHall.walls()
	_check(ThroneHall.racks().size() == ThroneHall.BANNERS.size() * 3, "il manque un râtelier sous une bannière")
	for at: Transform3D in ThroneHall.racks():
		var box := at * AABB(Vector3(-size.x * 0.5, 0.0, -size.z * 0.5), size)
		for corner in 4:
			var p := Vector3(box.position.x if corner % 2 == 0 else box.end.x, 0, box.position.z if corner < 2 else box.end.z)
			_check(ThroneHall.inside(p.x, p.z), "un râtelier sort de la salle : %s" % p)
			_check(maxf(absf(p.x), absf(p.z)) > ThroneHall.HALF - deep - 0.2 and maxf(absf(p.x), absf(p.z)) > LootTable.HALL_RING[1],
					"un râtelier prend la place du butin : %s" % p)
		_check(not walls.any(func(wall: AABB) -> bool: return wall.grow(-0.01).intersects(box)), "un râtelier traverse un mur ou le trône : %s" % box)
