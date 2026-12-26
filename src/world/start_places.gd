extends RefCounted
## Après tout le reste : chaque plage de départ a un lieu avec du butin à courte marche (un
## village, un lieu « start » de PlaceCatalog, au besoin un campement bâti exprès), et un
## chemin vers le château sans grand détour. Aucun nœud de scène. Son hasard est à part.
## `gen` : l'IslandGenerator en cours.

const IslandData := preload("res://src/world/island_data.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF

## walk_max : marche (m) du départ au butin, environ 18 s de course ; arrive : à cette
## distance du centre d'un lieu, on y est (un village : dès son rayon) ; camp : sorte de lieu
## bâtie là où il n'y a rien ; detour_max : plus long chemin permis vers le château, en fois
## la ligne droite (detour_margin : marge gardée) ; stride : une case sur tant est essayée pour un campement ; shift : pas
## (rad) pour déplacer un départ le long de la plage ; apart : entre deux départs ; keep :
## entre un départ déplacé et un lieu ou un repaire.
const START := {"walk_max": 140.0, "arrive": 12.0, "camp": "outpost", "detour_max": 1.7,
		"detour_margin": 0.04,		"stride": 2, "shift": 0.01, "apart": 40.0, "keep": 42.0}


## ways, next : walk_obstacles() et walk_field() de l'île à cet instant.
static func place(gen: RefCounted, ways: Array, next: PackedInt32Array) -> void:
	var d: IslandData = gen.d
	var goals := goal_cells(d)
	var dist := d.walk_distances(goals, START.walk_max, ways)
	# Les départs trop loin du château passent d'abord : le campement se bâtit là où ils vont.
	for k in d.spawns.size():
		if _detour(d, next, d.spawns[k]) > _detour_limit():
			_move_spawn(gen, k, next, dist, false)
	var built := _build_camps(gen, dist, ways)
	if built > 0:
		_tidy(gen, built)
		gen._mark_blocked()
		# Seuls les campements sont à mesurer, puis à garder au plus court. Faces et pas coupés
		# d'avant restent sûrs : un campement aplanit et déboise.
		var near := d.walk_distances(goal_cells(d, built), START.walk_max, ways)
		for i in N * N:
			if near[i] < dist[i]:
				dist[i] = near[i]
	# Là où rien ne peut se bâtir, c'est le départ qui bouge.
	for k in d.spawns.size():
		var s := d.spawns[k]
		if dist[d.index_at(s.x, s.z)] > float(START.walk_max) \
				or _detour(d, next, s) > _detour_limit():
			_move_spawn(gen, k, next, dist, true)
	_clear_spawns(d)


## Un peu sous la limite promise : un campement bâti ensuite peut allonger un chemin.
static func _detour_limit() -> float:
	return float(START.detour_max) - float(START.detour_margin)


## Les cases où l'on est arrivé à un lieu qui sert les départs ; `last` : seulement les
## `last` derniers lieux, sans les villages.
static func goal_cells(d: IslandData, last := 0) -> PackedInt32Array:
	var spots: Array[Vector3] = [] # x, z, rayon
	for v in d.villages if last == 0 else []:
		spots.append(Vector3(v.pos.x, v.pos.y, v.radius))
	for p in d.places.slice(d.places.size() - last if last > 0 else 0):
		if PlaceCatalog.PLACES[p.kind].get("start", false):
			spots.append(Vector3(p.pos.x, p.pos.y, START.arrive))
	var cells := PackedInt32Array()
	for spot in spots:
		var centre := Vector2(spot.x, spot.y)
		for i in _box(d, centre, spot.z):
			if d.blocked[i] == 0 and d.heights[i] > -IslandData.MAX_WADE \
					and d.cell_pos(i).distance_to(centre) <= spot.z:
				cells.append(i)
	return cells


## Longueur du chemin vers le château, en fois la ligne droite (INF : aucun chemin).
static func _detour(d: IslandData, next: PackedInt32Array, spawn: Vector3) -> float:
	var i := d.index_at(spawn.x, spawn.z)
	var length := 0.0
	while next[i] >= 0 and next[i] != i:
		length += d.cell_pos(i).distance_to(d.cell_pos(next[i]))
		i = next[i]
	if next[i] != i:
		return INF
	return length / maxf(Vector2(spawn.x, spawn.z).length() - IslandData.CASTLE_HALF - 10.0, 1.0)


static func _box(d: IslandData, centre: Vector2, reach: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	var lo := d.index_at(centre.x - reach, centre.y - reach)
	var hi := d.index_at(centre.x + reach, centre.y + reach)
	@warning_ignore("integer_division")
	for iz in range(lo / N, hi / N + 1):
		for ix in range(lo % N, hi % N + 1):
			out.append(iz * N + ix)
	return out


## Bâtit le moins de campements possible : à chaque tour, à l'endroit qui sert le plus de
## départs encore sans rien. Renvoie leur nombre.
static func _build_camps(gen: RefCounted, dist: PackedFloat32Array, ways: Array) -> int:
	var d: IslandData = gen.d
	var kind: String = START.camp
	var spec: Dictionary = PlaceCatalog.PLACES[kind]
	var zone: Array = spec.zones[0]
	var local := RandomNumberGenerator.new()
	local.seed = hash([d.seed_value, "starts"])
	var serves := {} # case candidate -> départs qui l'atteignent à pied
	for k in d.spawns.size():
		var s := d.spawns[k]
		var from := d.index_at(s.x, s.z)
		if dist[from] <= float(START.walk_max):
			continue
		var walk := d.walk_distances(PackedInt32Array([from]), START.walk_max, ways)
		for i in _box(d, Vector2(s.x, s.z), START.walk_max):
			if walk[i] == INF or (i % N) % int(START.stride) != 0:
				continue
			@warning_ignore("integer_division")
			if (i / N) % int(START.stride) != 0:
				continue
			if not serves.has(i):
				serves[i] = []
			serves[i].append(k)
	var order := serves.keys()
	var served := {}
	var built := 0
	var refused := {}
	while built < int(spec.count):
		var best := -1
		var most := 0
		for i: int in order:
			if refused.has(i) or serves[i].size() <= most:
				continue
			var fresh := 0
			for k: int in serves[i]:
				fresh += int(not served.has(k))
			if fresh <= most:
				continue
			if not _camp_fits(gen, d.cell_pos(i), spec, zone):
				refused[i] = true
				continue
			best = i
			most = fresh
		if best < 0:
			break
		var before := d.places.size()
		gen._build_place(kind, spec, d.cell_pos(best), local)
		refused[best] = true
		if d.places.size() == before:
			continue
		built += 1
		for k: int in serves[best]:
			served[k] = true
	return built


static func _camp_fits(gen: RefCounted, p: Vector2, spec: Dictionary, zone: Array) -> bool:
	var d: IslandData = gen.d
	if not gen._place_fits(p, spec, zone):
		return false
	var reach: float = Vector2(spec.pad).length() * 0.5 + 3.0
	for lair in d.lairs + d.caves:
		if p.distance_to(lair.pos) < float(lair.clear) + reach + 10.0:
			return false
	return d.buildings.all(func(b: Dictionary) -> bool:
			return Vector2(b.pos.x, b.pos.z).distance_to(p) > reach + Vector2(b.size.x, b.size.z).length() * 0.5)


## Les derniers lieux bâtis : clairière, et ce qui pousse autour suit le terrain aplani.
static func _tidy(gen: RefCounted, built: int) -> void:
	var d: IslandData = gen.d
	var camps := d.places.slice(d.places.size() - built)
	for plants: Array in [d.trees, d.bushes, d.grass]:
		var sunk := 0.15 if is_same(plants, d.trees) else 0.0
		var kept: Array[Dictionary] = []
		for plant: Dictionary in plants:
			var at := Vector2(plant.pos.x, plant.pos.z)
			var inside := false
			for camp: Dictionary in camps:
				var gap := at.distance_to(camp.pos)
				inside = inside or gap < float(PlaceCatalog.PLACES[camp.kind].clear)
				if gap < gen.LEVEL_REACH:
					plant.pos.y = d.height_at(at.x, at.y) - sunk
			if not inside:
				kept.append(plant)
		plants.assign(kept)


## Déplace un départ le long de la plage, au plus près : d'abord là où le butin est proche
## et le château sans détour ; à défaut (`need_loot` faux), sans détour seulement.
static func _move_spawn(gen: RefCounted, k: int, next: PackedInt32Array, dist: PackedFloat32Array,
		need_loot: bool) -> void:
	var d: IslandData = gen.d
	var old := d.spawns[k]
	var base := Vector2(old.x, old.z).angle()
	var fallback := Vector3.INF
	for step in int(PI / float(START.shift)):
		for side: float in [1.0, -1.0]:
			var dir := Vector2.from_angle(base + side * step * float(START.shift))
			var r := HALF - 8.0
			while r > 300.0 and d.height_at(dir.x * r, dir.y * r) < 1.0:
				r -= 2.0
			var p := dir * r
			var i := d.index_at(p.x, p.y)
			var at := Vector3(p.x, d.height_at(p.x, p.y), p.y)
			if d.river_dist[i] < 8.0 or d.blocked[i] != 0 or d.slope_at(p.x, p.y) > 0.5 \
					or not _room(d, k, p) or _detour(d, next, at) > _detour_limit():
				continue
			if dist[i] <= float(START.walk_max):
				d.spawns[k] = at
				return
			if fallback == Vector3.INF:
				fallback = at
		if not need_loot and fallback != Vector3.INF and step * float(START.shift) > 0.3:
			break
	if not need_loot and fallback != Vector3.INF:
		d.spawns[k] = fallback


static func _room(d: IslandData, k: int, p: Vector2) -> bool:
	for j in d.spawns.size():
		if j != k and Vector2(d.spawns[j].x, d.spawns[j].z).distance_to(p) < float(START.apart):
			return false
	for other in d.places + d.lairs + d.caves:
		if p.distance_to(other.pos) < float(START.keep):
			return false
	return true


## Les départs restent dégagés, même déplacés.
static func _clear_spawns(d: IslandData) -> void:
	for plants: Array in [d.trees, d.bushes, d.grass]:
		var kept: Array[Dictionary] = []
		for plant: Dictionary in plants:
			var at := Vector2(plant.pos.x, plant.pos.z)
			if not Array(d.spawns).any(func(s: Vector3) -> bool:
					return Vector2(s.x, s.z).distance_squared_to(at) < 36.0):
				kept.append(plant)
		plants.assign(kept)
