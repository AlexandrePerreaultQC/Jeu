extends RefCounted
## Butin des grottes (world/cave_catalog.gd « LOOT »), posé au sol de leurs salles à butin. Son hasard
## est à part : le reste du butin de l'île ne change pas.

const Catalog := preload("res://src/world/cave_catalog.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const CaveNet := preload("res://src/world/cave_net.gd")

const APART := 1.5 ## m du milieu de la salle au plus


## sim : MatchSim (non préchargé ici pour éviter une boucle) ; reach : IslandData.walk_field().
static func fill(sim: RefCounted, match_seed: int, reach: PackedInt32Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = sim.seed_for("caves")
	var plenty := MatchSettings.factor(sim.data.settings, "loot")
	for cave: Dictionary in sim.data.caves:
		var rooms: Array = CaveNet.rooms(cave, "store")
		var items := draw(rng, cave.tier, plenty)
		var taken: Array[Vector2] = []
		for k in items.size():
			var item: Array = items[k]
			var room: Dictionary = rooms[k % rooms.size()]
			var near := CaveNet.spot(cave, Vector2(room.at)) + Vector2.from_angle(k * 2.4) * APART
			var p := LootTable.open_near(sim, reach, near, taken)
			if p == Vector2.INF:
				continue
			taken.append(p)
			sim.add_loot(item[0], item[1], item[2], Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))


## Les coffres cachés (CaveCatalog.CHEST), un par grotte. À appeler après Chests.sites.
static func hide_chests(sim: RefCounted, reach: PackedInt32Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = sim.seed_for("coffres-grottes")
	for cave: Dictionary in sim.data.caves:
		var room := deepest(cave)
		var at := hiding(sim, reach, cave, room)
		if at == Vector2.INF:
			continue
		var items: Array = (Catalog.CHEST.each as Array).duplicate(true)
		var bag: Array = (Catalog.LOOT[cave.tier].items as Array).duplicate(true)
		for k in mini(int(Catalog.CHEST.random), bag.size()):
			items.append(bag.pop_at(rng.randi_range(0, bag.size() - 1)))
		sim.chests.add_outdoor(sim, at, at.move_toward(CaveNet.spot(cave, Vector2(room.at)), sim.chests.STAND), items)


## La salle dont l'entrée la plus proche est la plus loin.
static func deepest(cave: Dictionary) -> Dictionary:
	var found := {}
	var best := -1.0
	for room: Dictionary in cave.net.rooms:
		var near := INF
		for mouth: Dictionary in cave.net.mouths:
			near = minf(near, Vector2(room.at).distance_to(Vector2(mouth.at)))
		if near > best:
			best = near
			found = room
	return found


## Un coin de la salle, le plus loin des entrées d'abord, où l'on peut se tenir ; INF sinon.
static func hiding(sim: RefCounted, reach: PackedInt32Array, cave: Dictionary, room: Dictionary) -> Vector2:
	var half := Vector2(room.half) - Vector2.ONE * float(Catalog.CHEST.margin)
	var spots: Array[Vector2] = []
	# D'abord les deux coins sans torche dans les petites salles (cave_net.furnish).
	for corner: Vector2 in [Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1)]:
		spots.append(CaveNet.spot(cave, Vector2(room.at) + half * corner))
	var far := func(p: Vector2) -> float:
		var near := INF
		for mouth: Dictionary in cave.net.mouths:
			near = minf(near, p.distance_to(CaveNet.mouth_spot(cave, mouth)))
		return near
	var dark := spots.slice(0, 2)
	var lit := spots.slice(2)
	for list: Array in [dark, lit]:
		list.sort_custom(func(a: Vector2, b: Vector2) -> bool: return far.call(a) > far.call(b))
		for p: Vector2 in list:
			if sim.ground.is_free(p.x, p.y) and reach[sim.data.index_at(p.x, p.y)] >= 0:
				return p
	return Vector2.INF


static func draw(rng: RandomNumberGenerator, tier: int, plenty := 1.0) -> Array:
	var table: Dictionary = Catalog.LOOT[tier]
	var items: Array = (table.each as Array).duplicate()
	var bag: Array = []
	for k in maxi(roundi(int(table.random) * plenty), 1):
		if bag.is_empty():
			bag = (table.items as Array).duplicate()
		items.append(bag.pop_at(rng.randi_range(0, bag.size() - 1)))
	return items
