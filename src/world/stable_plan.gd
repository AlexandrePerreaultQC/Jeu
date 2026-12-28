extends RefCounted
## Pose une écurie près de chaque ferme et de chaque village, après tout le reste : rien de ce
## qui existe ne bouge (hors les plantes de l'emprise). Un hasard à part. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/stable_catalog.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")


## gen : le générateur (IslandGenerator), pour ses outils.
static func place(gen: RefCounted) -> void:
	var d: IslandData = gen.d
	d.stables.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "ecuries"])
	for farm: Dictionary in d.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm"):
		for spot: Array in Catalog.FARM_SPOTS:
			if _try(gen, rng, farm.pos + (spot[0] as Vector2).rotated(-farm.rot), farm.rot + float(spot[1])):
				break
	for v: Dictionary in d.villages:
		var first := rng.randf() * TAU
		var found := false
		for out: float in Catalog.VILLAGE_OUT:
			for k in Catalog.VILLAGE_TURNS:
				var dir := Vector2.from_angle(first + k * TAU / Catalog.VILLAGE_TURNS)
				found = _try(gen, rng, v.pos + dir * (float(v.radius) + out), atan2(-dir.x, -dir.y))
				if found:
					break
			if found:
				break


static func _try(gen: RefCounted, rng: RandomNumberGenerator, p: Vector2, rot: float) -> bool:
	var d: IslandData = gen.d
	var style: Dictionary = HomeCatalog.HOMES[Catalog.KIND]
	var size: Vector3 = style.size_min
	var half := Vector2(size.x, size.z) * 0.5
	var lo := -half - Vector2.ONE * Catalog.MARGIN
	var hi := half + Vector2(Catalog.MARGIN, Catalog.MARGIN + Catalog.FRONT)
	var reach := hi.length()
	var around := half.length() + Catalog.SKIRT + IslandData.CELL * 3.0
	var near := d.buildings.filter(func(b: Dictionary) -> bool:
			return Vector2(b.pos.x, b.pos.z).distance_to(p) < around + Vector2(b.size.x, b.size.z).length() * 0.5)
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
					or d.road_dist[i] < Catalog.ROAD_GAP or d.river_dist[i] < Catalog.RIVER_GAP \
					or near.any(func(b: Dictionary) -> bool: return _covers(b, q, Catalog.BUILDING_GAP)) \
					or _fenced(d, q):
				return false
			low = minf(low, d.heights[i])
			high = maxf(high, d.heights[i])
			sum += d.heights[i]
			count += 1
	if high - low > Catalog.SPREAD:
		return false
	var y := sum / count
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
	for plants: Array in [d.trees, d.bushes, d.grass]:
		var tree := is_same(plants, d.trees)
		var kept: Array[Dictionary] = []
		for plant: Dictionary in plants:
			var at := Vector2(plant.pos.x, plant.pos.z)
			if at.distance_to(p) < reach + Catalog.SKIRT + IslandData.CELL:
				var local := (at - p).rotated(rot)
				if Rect2(lo, hi - lo).has_point(local):
					continue
				plant.pos.y = d.height_at(at.x, at.y) - (0.15 if tree else 0.0)
			kept.append(plant)
		plants.assign(kept)
	gen._add_building(Catalog.KIND, p, rot, size, NAN, rng.randf())
	d.stables.append({"pos": p, "rot": rot, "building": d.buildings.size() - 1})
	return true


## Une clôture passerait-elle là ?
static func _fenced(d: IslandData, p: Vector2) -> bool:
	for detail: Dictionary in d.details:
		if detail.kind != "fence":
			continue
		var line: PackedVector2Array = detail.points
		for k in line.size() - 1:
			if Geometry2D.get_closest_point_to_segment(p, line[k], line[k + 1]).distance_to(p) < Catalog.MARGIN:
				return true
	return false


static func _covers(b: Dictionary, p: Vector2, grow: float) -> bool:
	var local := (p - Vector2(b.pos.x, b.pos.z)).rotated(b.rot)
	return absf(local.x) <= float(b.size.x) * 0.5 + grow and absf(local.y) <= float(b.size.z) * 0.5 + grow
