extends SceneTree
## Rien n'est posé à travers autre chose : meubles (les deux niveaux), escalier, coffres,
## points de butin, habitués, décor des bourgs. Les tables sont au milieu des pièces.
## godot --headless --path . -s tests/overlap_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const Rules := preload("res://src/game/rules.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS: Array[int] = [1, 7, 531010, 345674]
const GATE_SEEDS: Array[int] = [976882, 1, 7, 987293] ## la première avait deux portes côte à côte
const SEATS := ["bench", "stage"] ## un habitué peut s'y tenir
## Se joignent comme les pans d'un rempart (les murs d'un village côtier : talus, côtes, mâchoire).
const MASONRY := ["gate_post", "gate_wing", "coast_bone", "coast_wood"]
const LOOT_CLEAR := 0.2           ## m : un objet à terre reste hors des meubles
const LOOT_APART := 0.3           ## m : deux objets d'une même pièce ne tombent pas au même endroit
const TABLE_WALL := 0.95          ## m : une table reste loin des murs, vers le milieu de la pièce
const TABLE_AISLE := 0.45         ## m : de quoi en faire le tour, avec ses bancs
const BODY := 0.35                ## m : rayon d'un combattant

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _seen := {}
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	OS.add_logger(_errors)
	for kind: String in HomeCatalog.HOMES:
		var style: Dictionary = HomeCatalog.HOMES[kind]
		var low: Vector3 = style.size_min
		var high: Vector3 = style.get("size_max", low)
		for k in 5:
			_test_home({"kind": kind, "size": low.lerp(high, k / 4.0), "rot": 0.0, "pos": Vector3.ZERO})
	for seed_value in GATE_SEEDS:
		_test_gates(seed_value)
	for seed_value in SEEDS:
		var data := IslandGenerator.generate(seed_value)
		for b: Dictionary in data.buildings:
			if BuildingPlan.enterable(b.kind):
				_test_home(b)
		_test_decor(data, seed_value)
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


static func _crosses(a: AABB, b: AABB) -> bool:
	return a.grow(-0.01).intersects(b.grow(-0.01))


func _test_home(b: Dictionary) -> void:
	var plan := BuildingPlan.make(b)
	var deck: Dictionary = DeckPlan.make(b) if HomeCatalog.HOMES[b.kind].has("upstairs") else {}
	var items: Array = plan.furniture + plan.above
	for i in items.size():
		var a: Dictionary = items[i]
		for j in range(i + 1, items.size()):
			_check(not _crosses(a.box, items[j].box), "%s : %s à travers %s" % [b.kind, a.kind, items[j].kind])
		for wall: AABB in plan.walls:
			_check(not _crosses(a.box, wall), "%s : %s dans un mur" % [b.kind, a.kind])
		for ramp: Dictionary in deck.get("ramps", []):
			if ramp.has("outside"):
				continue
			for step: AABB in DeckPlan.steps(ramp):
				_check(not _crosses(a.box, step), "%s : %s dans l'escalier" % [b.kind, a.kind])
	var spots: Array[Vector3] = []
	for spot: Vector2 in plan.spots:
		spots.append(Vector3(spot.x, BuildingPlan.FLOOR, spot.y))
	for spot: Vector3 in deck.get("spots", []):
		spots.append(spot)
	for spot in spots:
		for a: Dictionary in items:
			_check(not _crosses(a.box, AABB(spot - Vector3(LOOT_CLEAR, -0.02, LOOT_CLEAR),
					Vector3(LOOT_CLEAR * 2.0, 0.3, LOOT_CLEAR * 2.0))),
					"%s : butin %s dans %s" % [b.kind, spot, a.kind])
	if HomeCatalog.HOMES[b.kind].has("furniture") and not plan.get("open", false):
		_test_tables(b, plan, deck)
	var crew: Array = plan.get("crew", [])
	for i in crew.size():
		var at := Vector3(crew[i].at.x, BuildingPlan.FLOOR + float(crew[i].lift) + 0.05, crew[i].at.y)
		var body := AABB(at - Vector3(0.25, 0, 0.25), Vector3(0.5, 1.6, 0.5))
		for a: Dictionary in items:
			_check(a.kind in SEATS or not _crosses(a.box, body), "%s : un %s dans %s" % [b.kind, crew[i].kind, a.kind])
		for j in range(i + 1, crew.size()):
			_check((crew[i].at as Vector2).distance_to(crew[j].at) > 0.5, "%s : deux habitués l'un sur l'autre" % b.kind)


## Aucune table contre un mur (règle d'Alexandre, 29 déc. 2026) : on en fait le tour, bancs compris, et le butin
## qu'elle écarte du milieu ne se ramasse pas à travers un mur.
func _test_tables(b: Dictionary, plan: Dictionary, deck: Dictionary) -> void:
	var tables: Array = plan.furniture.filter(func(item: Dictionary) -> bool: return item.kind == "table")
	if tables.is_empty():
		return
	for table: Dictionary in tables:
		for wall: AABB in plan.walls:
			_check(not _crosses((table.box as AABB).grow(TABLE_WALL), wall), "%s %s : table contre un mur" % [b.kind, b.size])
	var around: Array[AABB] = plan.walls.duplicate()
	for ramp: Dictionary in deck.get("ramps", []):
		if not ramp.has("outside"):
			around.append_array(DeckPlan.steps(ramp))
	var islands := BuildingPlan._islands(plan.furniture)
	_check(islands.size() == tables.size(), "%s %s : %d table(s) pour %d groupe(s)" % [b.kind, b.size, tables.size(), islands.size()])
	for item: Dictionary in plan.furniture:
		if not item.kind in BuildingPlan.ISLANDS:
			around.append(item.box)
	for island in islands:
		var ring := island.grow(TABLE_AISLE + BODY)
		var aisle := AABB(Vector3(ring.position.x, 0.3, ring.position.y), Vector3(ring.size.x, 1.2, ring.size.y))
		for box in around:
			_check(not _crosses(aisle, box), "%s %s : on ne fait pas le tour d'une table" % [b.kind, b.size])
		for other in islands:
			_check(other == island or not other.intersects(ring), "%s %s : deux tables trop proches" % [b.kind, b.size])
	for i in plan.spots.size():
		_check(BuildingPlan.depth(plan, plan.spots[i]) > Rules.PICKUP_RANGE - BODY,
				"%s %s : butin %s à portée du dehors" % [b.kind, b.size, plan.spots[i]])
		for j in i:
			_check(plan.spots[i].distance_to(plan.spots[j]) >= LOOT_APART, "%s %s : deux butins au même endroit" % [b.kind, b.size])


## Les emprises du décor plein des bourgs ne se recoupent ni entre elles ni avec les maisons.
func _test_decor(data: IslandData, seed_value: int) -> void:
	var solid: Array[Dictionary] = []
	for b: Dictionary in data.buildings:
		if BuildingPlan.is_prop(b.kind) and not b.get("lair", false):
			solid.append(b)
	for i in solid.size():
		var a: Dictionary = solid[i]
		for b: Dictionary in data.buildings:
			if b == a or b.get("lair", false) or b.kind == "field" \
					or Vector2(a.pos.x - b.pos.x, a.pos.z - b.pos.z).length() > 30.0 \
					or (BuildingPlan.is_prop(b.kind) and solid.find(b) <= i) \
					or not (BuildingPlan.is_prop(b.kind) or BuildingPlan.enterable(b.kind)):
				continue
			if a.kind in MASONRY and b.kind in MASONRY:
				continue
			_check(not _overlap(a, b), "île %d : %s à travers %s en %s" % [seed_value, a.kind, b.kind, a.pos])


## Deux rectangles tournés se recoupent-ils (axes séparateurs) ? Une maison compte par ses murs.
static func _overlap(a: Dictionary, b: Dictionary) -> bool:
	for pa: PackedVector2Array in _shapes(a):
		for pb: PackedVector2Array in _shapes(b):
			if not Geometry2D.intersect_polygons(pa, pb).is_empty():
				return true
	return false


static func _shapes(b: Dictionary) -> Array:
	var boxes: Array = []
	if BuildingPlan.enterable(b.kind):
		var plan := BuildingPlan.make(b)
		boxes = plan.walls + plan.furniture.map(func(i: Dictionary) -> AABB: return i.box)
	else:
		boxes = [BuildingPlan.prop_box(b)]
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	return boxes.map(func(box: AABB) -> PackedVector2Array:
		var s: AABB = box.grow(-0.02)
		var out := PackedVector2Array()
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			var p := xf * Vector3(s.position.x + s.size.x * c.x, 0, s.position.z + s.size.z * c.y)
			out.append(Vector2(p.x, p.z))
		return out)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		if not _seen.has(message):
			_seen[message] = true
			print("ÉCHEC : " + message)


## Deux portes d'une même enceinte ne se touchent jamais, et chaque enceinte en a au moins une.
func _test_gates(seed_value: int) -> void:
	var data := IslandGenerator.generate(seed_value)
	var arches: Array[Vector3] = []
	for b in data.buildings:
		if b.kind == "gate_post" and b.has("span"):
			arches.append(b.pos)
	for a in arches.size():
		for c in a:
			_check(arches[a].distance_to(arches[c]) > 20.0, "île %d : deux portes côte à côte en %s" % [seed_value, arches[a]])
	for b in data.buildings: # le chemin passe au milieu de la porte, jamais sous un pilier
		if b.kind != "gate_post":
			continue
		var side := Vector2(b.size.x * 0.5 + 1.5, 0).rotated(-b.rot)
		var post := Vector2(b.pos.x, b.pos.z)
		for road: PackedVector2Array in data.roads:
			for k in road.size() - 1:
				_check(Geometry2D.segment_intersects_segment(road[k], road[k + 1], post - side, post + side) == null,
						"île %d : un chemin passe sous le pilier en %s" % [seed_value, post])
	for v in data.villages:
		if v.tier == 3:
			_check(arches.any(func(p: Vector3) -> bool: return Vector2(p.x, p.z).distance_to(v.pos) < v.radius + 12.0),
					"île %d : enceinte sans porte" % seed_value)
