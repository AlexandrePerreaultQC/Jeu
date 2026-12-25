extends RefCounted
## Butin des grottes (world/cave_catalog.gd « LOOT »), posé au sol de leur salle. Son hasard
## est à part : le reste du butin de l'île ne change pas.

const Catalog := preload("res://src/world/cave_catalog.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Massif := preload("res://src/world/massif.gd")


## sim : MatchSim (non préchargé ici pour éviter une boucle) ; reach : IslandData.walk_field().
static func fill(sim: RefCounted, match_seed: int, reach: PackedInt32Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([sim.data.seed_value, match_seed, "caves"])
	var plenty := MatchSettings.factor(sim.data.settings, "loot")
	for cave: Dictionary in sim.data.caves:
		var spots: Array = cave.spec.spots
		var items := draw(rng, cave.tier, plenty)
		var taken: Array[Vector2] = []
		for k in items.size():
			var item: Array = items[k]
			var p := LootTable.open_near(sim, reach, Massif.point(cave, spots[k % spots.size()]), taken)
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
