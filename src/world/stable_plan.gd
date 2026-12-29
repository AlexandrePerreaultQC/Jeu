extends RefCounted
## Pose une écurie près de chaque ferme et de chaque village, après tout le reste : rien de ce
## qui existe ne bouge (hors les buissons et l'herbe de l'emprise), aucun arbre n'est abattu et
## aucune ne se met en travers du chemin d'un départ au butin. Un hasard à part. Aucun nœud.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/stable_catalog.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const StartPlaces := preload("res://src/world/start_places.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const BUCKET := 32.0 ## m : côté des cases de rangement


## gen : le générateur (IslandGenerator), pour ses outils.
static func place(gen: RefCounted) -> void:
	var d: IslandData = gen.d
	d.stables.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "ecuries"])
	var around := _around(d)
	for farm: Dictionary in d.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm"):
		var built := Catalog.FARM_SPOTS.any(func(spot: Array) -> bool: return _try(gen, rng, around,
				farm.pos + (spot[0] as Vector2).rotated(-farm.rot), farm.rot + float(spot[1])))
		for out: float in Catalog.FARM_OUT:
			for k in Catalog.VILLAGE_TURNS:
				var dir := Vector2.from_angle(k * TAU / Catalog.VILLAGE_TURNS)
				built = built or _try(gen, rng, around, farm.pos + dir * out, atan2(-dir.x, -dir.y))
	for v: Dictionary in d.villages:
		var first := rng.randf() * TAU
		var found := false
		for out: float in Catalog.VILLAGE_OUT:
			for k in Catalog.VILLAGE_TURNS:
				var dir := Vector2.from_angle(first + k * TAU / Catalog.VILLAGE_TURNS)
				found = _try(gen, rng, around, v.pos + dir * (float(v.radius) + out), atan2(-dir.x, -dir.y))
				if found:
					break
			if found:
				break
	_clear_plants(d)


## Ce que chaque essai consulte, rangé une fois : les chemins, puis arbres, bâtiments et pans de
## clôture par grandes cases.
static func _around(d: IslandData) -> Dictionary:
	var around := {"ways": _loot_ways(d), "trees": {}, "buildings": {}, "fences": {}, "widest": 0.0}
	for t: Dictionary in d.trees:
		var at := Vector2(t.pos.x, t.pos.z)
		_put(around.trees, Rect2(at, Vector2.ZERO), at)
	for b: Dictionary in d.buildings:
		_put(around.buildings, Rect2(b.pos.x, b.pos.z, 0, 0), b)
		around.widest = maxf(around.widest, Vector2(b.size.x, b.size.z).length() * 0.5)
	for detail: Dictionary in d.details:
		if detail.kind != "fence":
			continue
		var line: PackedVector2Array = detail.points
		for k in line.size() - 1:
			_put(around.fences, Rect2(line[k], Vector2.ZERO).expand(line[k + 1]), [line[k], line[k + 1]])
	return around


static func _put(grid: Dictionary, rect: Rect2, item: Variant) -> void:
	for x in range(floori(rect.position.x / BUCKET), floori(rect.end.x / BUCKET) + 1):
		for z in range(floori(rect.position.y / BUCKET), floori(rect.end.y / BUCKET) + 1):
			var key := Vector2i(x, z)
			if not grid.has(key):
				grid[key] = []
			grid[key].append(item)


## Ce qui est rangé à moins de « reach » de p (un pan à cheval sur deux cases revient deux fois).
static func _nearby(grid: Dictionary, p: Vector2, reach: float) -> Array:
	var out := []
	for x in range(floori((p.x - reach) / BUCKET), floori((p.x + reach) / BUCKET) + 1):
		for z in range(floori((p.y - reach) / BUCKET), floori((p.y + reach) / BUCKET) + 1):
			out.append_array(grid.get(Vector2i(x, z), []))
	return out


## Les cases du plus court chemin de chaque départ jusqu'au butin : on n'y bâtit pas.
static func _loot_ways(d: IslandData) -> Dictionary:
	var obstacles := d.walk_obstacles()
	var walk := d.walk_distances(StartPlaces.goal_cells(d), Catalog.WAY_REACH, obstacles)
	var cells := {}
	for spawn in d.spawns:
		var i := d.index_at(spawn.x, spawn.z)
		while walk[i] > 0.0 and walk[i] < INF and not cells.has(i):
			cells[i] = true
			var best := i
			for step: int in IslandData.STEPS:
				if walk[i + step] < walk[best]:
					best = i + step
			if best == i:
				break
			i = best
	return cells


static func _try(gen: RefCounted, rng: RandomNumberGenerator, around_all: Dictionary, p: Vector2, rot: float) -> bool:
	var d: IslandData = gen.d
	var style: Dictionary = HomeCatalog.HOMES[Catalog.KIND]
	var size: Vector3 = style.size_min
	var half := Vector2(size.x, size.z) * 0.5
	var lo := -half - Vector2.ONE * Catalog.MARGIN
	var hi := half + Vector2(Catalog.MARGIN, Catalog.MARGIN + Catalog.FRONT)
	var reach := hi.length()
	var around := half.length() + Catalog.SKIRT + IslandData.CELL * 3.0
	var ways: Dictionary = around_all.ways
	var centre := d.index_at(p.x, p.y) # rejet rapide avant tout le reste
	if d.heights[centre] < 2.0 or d.blocked[centre] != 0 or d.road_dist[centre] < Catalog.ROAD_GAP \
			or d.river_dist[centre] < Catalog.RIVER_GAP or ways.has(centre) or DragonPlan.covers(d, p, around):
		return false
	var near := _nearby(around_all.buildings, p, around + float(around_all.widest)).filter(func(b: Dictionary) -> bool:
			return Vector2(b.pos.x, b.pos.z).distance_to(p) < around + Vector2(b.size.x, b.size.z).length() * 0.5)
	var fences := _nearby(around_all.fences, p, reach + Catalog.MARGIN)
	for church: Dictionary in d.churches:
		if p.distance_to(church.pos) < reach + 20.0:
			return false
	for lair: Dictionary in d.lairs + d.caves:
		if p.distance_to(lair.pos) < float(lair.clear) + reach:
			return false
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_to(p) < reach + 10.0:
			return false
	for other: Dictionary in d.places:
		if other.kind != "farm" and p.distance_to(other.pos) < float(PlaceCatalog.PLACES[other.kind].clear) + reach:
			return false
	var low := INF
	var high := -INF
	var sum := 0.0
	var count := 0
	var nx := ceili((hi.x - lo.x) / 2.0)
	var nz := ceili((hi.y - lo.y) / 2.0)
	for iz in nz + 1:
		for ix in nx + 1:
			var q := p + (lo + (hi - lo) * Vector2(float(ix) / nx, float(iz) / nz)).rotated(-rot)
			var i := d.index_at(q.x, q.y)
			if d.heights[i] < 2.0 or d.blocked[i] != 0 or d.rock_cells.has(i) \
					or ways.has(i) or d.road_dist[i] < Catalog.ROAD_GAP or d.river_dist[i] < Catalog.RIVER_GAP \
					or near.any(func(b: Dictionary) -> bool: return _covers(b, q, Catalog.BUILDING_GAP)) \
					or _fenced(fences, q):
				return false
			low = minf(low, d.heights[i])
			high = maxf(high, d.heights[i])
			sum += d.heights[i]
			count += 1
	if high - low > Catalog.SPREAD:
		return false
	var y := sum / count
	# Aucun arbre à abattre.
	for at: Vector2 in _nearby(around_all.trees, p, reach):
		if Rect2(lo, hi - lo).has_point((at - p).rotated(rot)):
			return false
	# Le replat déborde d'une case et demie : le sol entre deux points de la grille suit aussi.
	var flat := half.length() + IslandData.CELL * 1.5
	var kept_cells := func(i: int) -> bool: # un chemin, une rivière, le pied d'un voisin
		var at := d.cell_pos(i)
		return d.river_dist[i] < 4.0 or d.road_dist[i] < 3.3 \
				or near.any(func(b: Dictionary) -> bool: return _covers(b, at, IslandData.CELL * 1.5))
	var uneven := [false]
	gen._for_cells(p, flat, func(i: int, _dist: float) -> void:
		if kept_cells.call(i) and (d.heights[i] > y + 0.04 or d.heights[i] < y - 0.3):
			uneven[0] = true)
	if uneven[0]: # le plancher serait percé
		return false
	gen._for_cells(p, flat + Catalog.SKIRT, func(i: int, dist: float) -> void:
		if not kept_cells.call(i):
			d.heights[i] = lerpf(d.heights[i], y, 1.0 - smoothstep(flat, flat + Catalog.SKIRT, dist)))
	gen._add_building(Catalog.KIND, p, rot, size, NAN, rng.randf())
	d.stables.append({"pos": p, "rot": rot, "building": d.buildings.size() - 1})
	var added: Dictionary = d.buildings[-1]
	_put(around_all.buildings, Rect2(p, Vector2.ZERO), added)
	around_all.widest = maxf(around_all.widest, half.length())
	return true


## Une clôture passerait-elle là ?
static func _fenced(fences: Array, p: Vector2) -> bool:
	for line: Array in fences:
		if Geometry2D.get_closest_point_to_segment(p, line[0], line[1]).distance_to(p) < Catalog.MARGIN:
			return true
	return false


## En un seul passage, à la fin : les plantes de l'emprise partent, celles des talus suivent le sol.
static func _clear_plants(d: IslandData) -> void:
	var style: Dictionary = HomeCatalog.HOMES[Catalog.KIND]
	var half := Vector2(style.size_min.x, style.size_min.z) * 0.5
	var lo := -half - Vector2.ONE * Catalog.MARGIN
	var hi := half + Vector2(Catalog.MARGIN, Catalog.MARGIN + Catalog.FRONT)
	var reach := hi.length() + Catalog.SKIRT + IslandData.CELL
	var grid := {}
	for stable: Dictionary in d.stables:
		_put(grid, Rect2(stable.pos, Vector2.ZERO).grow(reach), stable)
	for plants: Array in [d.trees, d.bushes, d.grass]:
		var tree := is_same(plants, d.trees)
		var kept: Array[Dictionary] = []
		for plant: Dictionary in plants:
			var at := Vector2(plant.pos.x, plant.pos.z)
			var gone := false
			for stable: Dictionary in grid.get(Vector2i(floori(at.x / BUCKET), floori(at.y / BUCKET)), []):
				if at.distance_to(stable.pos) >= reach:
					continue
				gone = gone or Rect2(lo, hi - lo).has_point((at - (stable.pos as Vector2)).rotated(stable.rot))
				plant.pos.y = d.height_at(at.x, at.y) - (0.15 if tree else 0.0)
			if not gone:
				kept.append(plant)
		plants.assign(kept)


static func _covers(b: Dictionary, p: Vector2, grow: float) -> bool:
	var local := (p - Vector2(b.pos.x, b.pos.z)).rotated(b.rot)
	return absf(local.x) <= float(b.size.x) * 0.5 + grow and absf(local.y) <= float(b.size.z) * 0.5 + grow
