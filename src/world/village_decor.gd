extends RefCounted
## Place le décor plein des bourgs et de la cour (decor_catalog.gd), une fois tout le reste
## de l'île fait : rien d'autre ne bouge. Un décor s'ajoute aux bâtiments, donc a la même
## collision pour la simulation, les bots, les flèches et l'écran. Il est refusé s'il gêne
## une porte, une rue, un escalier ou coupe un chemin. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Catalog := preload("res://src/world/decor_catalog.gd")

const CELL := IslandData.CELL
const N := IslandData.N

var _d: IslandData
var _rng := RandomNumberGenerator.new()
var _by_pos := {} # position d'une maison -> son plan
var _doors := {}   ## indice d'une maison de village -> plan
var _porches := {} ## cases des devants de porte et des départs : jamais fermées


static func place(d: IslandData) -> void:
	new()._run(d)


func _run(d: IslandData) -> void:
	_d = d
	_rng.seed = hash([d.seed_value, "decor"])
	for k in d.buildings.size():
		var b := d.buildings[k]
		if not b.has("village") or not BuildingPlan.enterable(b.kind):
			continue
		var plan := BuildingPlan.make(b)
		_doors[k] = plan
		_by_pos[b.pos] = plan
		var outs: Array[float] = [BuildingPlan.DOOR_OUT, BuildingPlan.PORCH,
				b.size.z * 0.5 - float(plan.door_z) + 3.0]
		if (plan.wings as Array).size() > 1:
			outs.append(b.size.z * 0.5 - float(plan.door_z) + Catalog.COURT_MOUTH)
		for out: float in outs:
			var at := _world(b, Vector2(plan.door_x, float(plan.door_z) + out))
			_porches[d.index_at(at.x, at.y)] = true
	for s in d.spawns:
		_porches[d.index_at(s.x, s.z)] = true
	for index in d.villages.size():
		_village(index)
	_court()


static func _world(b: Dictionary, local: Vector2) -> Vector2:
	return Vector2(b.pos.x, b.pos.z) + local.rotated(-b.rot)


static func _local(b: Dictionary, p: Vector2) -> Vector2:
	return (p - Vector2(b.pos.x, b.pos.z)).rotated(b.rot)


func _village(index: int) -> void:
	var v := _d.villages[index]
	if v.has("coast"): # son modèle a déjà tout son décor
		return
	var table: Dictionary = Catalog.VILLAGES[v.tier]
	var centre: Vector2 = v.pos
	var near := _d.buildings.filter(func(b: Dictionary) -> bool:
			return Vector2(b.pos.x, b.pos.z).distance_to(centre) < float(v.radius) + 30.0)
	var houses := _doors.keys().filter(func(k: int) -> bool: return _d.buildings[k].village == index)
	if houses.is_empty():
		return
	var well := centre + IslandData.WELL_OFFSET
	# La place d'abord : les étals tournent leur devant vers le puits.
	for kind: String in table.square:
		for attempt in Catalog.TRIES:
			var p := well + Vector2.from_angle(_rng.randf() * TAU) \
					* _rng.randf_range(Catalog.SQUARE[0], float(v.radius) * Catalog.SQUARE[1])
			var to := well - p
			if _try(kind, p, atan2(to.x, to.y), near, well):
				near.append(_d.buildings[-1])
				break
	for n in int(table.wall_count):
		var kind: String = table.wall[n % table.wall.size()]
		var size: Vector3 = PlaceCatalog.PROPS[kind].size
		for attempt in Catalog.TRIES:
			var k: int = houses[_rng.randi_range(0, houses.size() - 1)]
			var house := _d.buildings[k]
			var faces: Array = _doors[k].faces.filter(func(f: Dictionary) -> bool:
					return f.lo == 0.0 and not f.door)
			var face: Dictionary = faces[_rng.randi_range(0, faces.size() - 1)]
			var room: float = (face.to - face.from - size.x) * 0.5
			if room < 0.0:
				continue
			var mid: float = (face.from + face.to) * 0.5
			var t := mid + _rng.randf_range(-room, room)
			# Un décor haut ne bouche pas une fenêtre.
			if size.y > BuildingPlan.SILL and (face.windows as Array).any(func(w: Dictionary) -> bool:
					return absf(float(w.at) - t) < size.x * 0.5 + float(w.w) * 0.5):
				continue
			var at := Vector2(t, face.line) if face.side < 2 else Vector2(face.line, t)
			var local: Vector2 = at + BuildingPlan.NORMALS[face.side] * (size.z * 0.5 + Catalog.WALL_GAP)
			# Le dos du décor contre le mur.
			var turn: float = house.rot + [0.0, PI, PI * 0.5, -PI * 0.5][face.side]
			if _try(kind, _world(house, local), turn, near, well, house):
				near.append(_d.buildings[-1])
				break


func _court() -> void:
	var inner := IslandData.CASTLE_HALF - 2.0 # face intérieure des remparts
	var count: int = Catalog.COURT.per_side
	var from: float = Catalog.COURT.along[0]
	var to: float = Catalog.COURT.along[1]
	var kinds: Array = Catalog.COURT.kinds
	var placed: Array = []
	for side in 4:
		var turn := side * PI * 0.5
		for n in count:
			var kind: String = kinds[(side + n) % kinds.size()]
			var size: Vector3 = PlaceCatalog.PROPS[kind].size
			for attempt in Catalog.TRIES:
				var sign_t := 1.0 if n % 2 == 0 else -1.0
				var t := sign_t * _rng.randf_range(from, to)
				var p := Vector2(t, inner - Catalog.WALL_GAP - size.z * 0.5).rotated(-turn)
				if _try(kind, p, turn + PI, placed, Vector2.INF, {}, true):
					placed.append(_d.buildings[-1])
					break


## Pose ce décor s'il ne gêne rien. near : bâtiments à ne pas approcher ; host : la maison
## contre laquelle il s'appuie.
func _try(kind: String, p: Vector2, rot: float, near: Array, well: Vector2, host := {},
		court := false) -> bool:
	var size: Vector3 = PlaceCatalog.PROPS[kind].size
	var half := Vector2(size.x, size.z) * 0.5
	var y := _d.castle_y if court else _d.height_at(p.x, p.y)
	var samples: Array[Vector2] = []
	for x in 5:
		for z in 3:
			samples.append(p + (half * Vector2(x * 0.5 - 1.0, z - 1.0)).rotated(-rot))
	for q in samples:
		var i := _d.index_at(q.x, q.y)
		if not court and (_d.road_dist[i] < Catalog.ROAD_GAP or _d.river_dist[i] < 4.0
				or absf(_d.height_at(q.x, q.y) - y) > Catalog.FLAT):
			return false
		if q.distance_to(well) < Catalog.WELL_GAP:
			return false
	for b: Dictionary in near:
		if not _clear_of(b, samples, half, p, is_same(b, host)):
			return false
	var reach := half.length()
	for plants: Array in [_d.bushes, _d.grass]:
		var wide := IslandData.BUSH_RADIUS if is_same(plants, _d.bushes) else IslandData.GRASS_RADIUS
		for plant: Dictionary in plants:
			var gap := reach + wide * float(plant.scale)
			if Vector2(plant.pos.x, plant.pos.z).distance_squared_to(p) < gap * gap:
				return false
	var cells := _cells(p, rot, half)
	if cells.any(func(i: int) -> bool: return _porches.has(i)) or not _keeps_paths(p, cells):
		return false
	for i in cells:
		_d.blocked[i] = 2
	_d.buildings.append({"kind": kind, "rot": rot, "size": size, "tint": _rng.randf(),
			"pos": Vector3(p.x, y, p.y)})
	return true


## Loin de ce bâtiment, de sa porte et, pour un rempart, de ses escaliers ?
func _clear_of(b: Dictionary, samples: Array[Vector2], half: Vector2, p: Vector2,
		is_host: bool) -> bool:
	var size := Vector2(b.size.x, b.size.z) * 0.5
	if Vector2(b.pos.x, b.pos.z).distance_to(p) > size.length() + half.length() + 12.0:
		return true
	var rampart: bool = b.kind == "town_wall" or b.kind == "town_tower"
	var grow := Vector2.ONE * Catalog.PASSAGE
	if rampart:
		grow = Vector2(2.0, Catalog.RAMPART_GAP)
	var door: Dictionary = _by_pos.get(b.pos, {}) # plan déjà fait : il sert des milliers de fois
	# Rien dans les caisses ni devant leur pied, pas même contre la maison qui les porte.
	var crates := (b.crate_zone as Rect2).grow(CratePlan.CRATES.clear) if b.has("crates") else Rect2()
	for q in samples:
		var at := _local(b, q)
		if crates.has_area() and crates.has_point(at):
			return false
		if not is_host and absf(at.x) < size.x + grow.x and absf(at.y) < size.y + grow.y:
			return false
		# Contre sa maison, pas dans l'aile d'à côté.
		if is_host and (door.wings as Array).any(func(w: Dictionary) -> bool:
				return (w.rect as Rect2).grow(0.1).has_point(at)):
			return false
		if not door.is_empty():
			var reach := float(door.door_z) + BuildingPlan.PORCH + Catalog.PORCH_EXTRA
			if (door.wings as Array).size() > 1: # porte au fond d'une cour : son débouché aussi
				reach = maxf(reach, b.size.z * 0.5 + Catalog.COURT_MOUTH)
			if absf(at.x - float(door.door_x)) < float(door.door_w) * 0.5 + Catalog.PORCH_SIDE \
					and at.y > float(door.door_z) - 0.1 and at.y < reach:
				return false
	return true


## Les cases libres que ce décor ferme (même règle que le générateur pour les bâtiments).
func _cells(p: Vector2, rot: float, half: Vector2) -> Array[int]:
	var out: Array[int] = []
	var wide := (half + Vector2.ONE * 0.6).max(Vector2.ONE * 2.1)
	var centre := _d.index_at(p.x, p.y)
	var span := ceili(wide.length() / CELL) + 1
	for dz in range(-span, span + 1):
		for dx in range(-span, span + 1):
			var i := centre + dz * N + dx
			var local := (_d.cell_pos(i) - p).rotated(rot)
			if absf(local.x) <= wide.x and absf(local.y) <= wide.y and _d.blocked[i] == 0:
				out.append(i)
	return out


## Fermer ces cases laisse-t-il reliées toutes les voisines qui l'étaient ?
func _keeps_paths(p: Vector2, closed: Array[int]) -> bool:
	const REACH := 6 ## cases autour du décor
	if closed.is_empty():
		return true
	var centre := _d.index_at(p.x, p.y)
	var before := {}
	for dz in range(-REACH, REACH + 1):
		for dx in range(-REACH, REACH + 1):
			var i := centre + dz * N + dx
			if _d.blocked[i] == 0:
				before[i] = true
	var after := before.duplicate()
	for i in closed:
		after.erase(i)
	var seen := {}
	for start: int in after:
		if seen.has(start):
			continue
		var full := _flood(before, start)
		var cut := _flood(after, start)
		seen.merge(cut)
		for i: int in full:
			if after.has(i) and not cut.has(i):
				return false
	return true


static func _flood(free: Dictionary, start: int) -> Dictionary:
	var seen := {start: true}
	var queue: Array[int] = [start]
	while not queue.is_empty():
		var c: int = queue.pop_back()
		for o: int in [1, -1, N, -N]:
			if free.has(c + o) and not seen.has(c + o):
				seen[c + o] = true
				queue.append(c + o)
	return seen
