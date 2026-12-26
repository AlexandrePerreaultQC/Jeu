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


static func draw(rng: RandomNumberGenerator, tier: int, plenty := 1.0) -> Array:
	var table: Dictionary = Catalog.LOOT[tier]
	var items: Array = (table.each as Array).duplicate()
	var bag: Array = []
	for k in maxi(roundi(int(table.random) * plenty), 1):
		if bag.is_empty():
			bag = (table.items as Array).duplicate()
		items.append(bag.pop_at(rng.randi_range(0, bag.size() - 1)))
	return items
