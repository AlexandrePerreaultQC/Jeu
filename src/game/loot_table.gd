extends RefCounted
## Répartition du butin au début de la partie. Tout le hasard vient de sim.rng.

const Rules := preload("res://src/game/rules.gd")
const IslandData := preload("res://src/world/island_data.gd")

const RANGED_WEAPONS := ["bow", "crossbow"]
const INDOORS := 0.6          ## part du butin d'un village rangée dans ses maisons


## Rend walk_field(), long à calculer, pour qui en a besoin ensuite.
## sim : MatchSim (non préchargé ici pour éviter une boucle).
static func fill(sim: RefCounted) -> PackedInt32Array:
	var data: IslandData = sim.data
	var rng: RandomNumberGenerator = sim.rng
	var reach: PackedInt32Array = data.walk_field()
	for spawn in data.spawns:
		var centre := Vector2(spawn.x, spawn.z)
		var at := _pick_ring(data, rng, reach, centre, 15.0, 40.0)
		_add(sim, -1, "weapon", at)
	for index in data.villages.size():
		var v := data.villages[index]
		var table: Dictionary = Rules.LOOT[v.tier]
		var spots := _indoor_spots(sim, index, reach)
		for k in int(table.count):
			var at: Vector2
			var owner := -1
			if k < int(table.count * INDOORS) and not spots.is_empty():
				# Une maison différente à chaque fois, tant qu'il en reste.
				var home: PackedVector2Array = spots.pop_at(rng.randi_range(0, spots.size() - 1))
				at = home[rng.randi_range(0, home.size() - 1)]
				owner = index # rangé chez quelqu'un
			else:
				at = _pick_ring(data, rng, reach, v.pos, 3.0, v.radius * 0.9)
			_add(sim, v.tier, _roll(rng), at, owner)
	# Cour du château : fermée, donc hors de walk_field ; il suffit d'une case libre.
	for k in int(Rules.LOOT[4].count):
		var at := Vector2.ZERO
		for attempt in 200:
			var p := Vector2(rng.randf_range(-45.0, 45.0), rng.randf_range(-45.0, 45.0))
			var cell := data.cell_pos(data.index_at(p.x, p.y))
			if cell.length() < 21.5 or cell.length() > 43.5 or data.blocked[data.index_at(p.x, p.y)] == 1:
				continue
			at = cell + Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0))
			break
		_add(sim, 4, _roll(rng), at)
	return reach


## Points de butin des maisons d'un village dont la porte est accessible à pied.
static func _indoor_spots(sim: RefCounted, village: int, reach: PackedInt32Array) -> Array[PackedVector2Array]:
	var found: Array[PackedVector2Array] = []
	for home: Dictionary in sim.ground.homes.list:
		if home.village != village or sim.ground.homes.open_cell(sim.data, home.outside, reach) < 0:
			continue
		var points := PackedVector2Array()
		for spot: Vector2 in home.plan.spots:
			var p: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
			points.append(Vector2(p.x, p.z))
		found.append(points)
	return found


static func _roll(rng: RandomNumberGenerator) -> String:
	var r := rng.randf()
	var sum := 0.0
	for kind: String in Rules.LOOT_CHANCES:
		sum += Rules.LOOT_CHANCES[kind]
		if r < sum:
			return kind
	return "arrows"


## Sorte de soin tirée selon les poids de la zone.
static func _supply(rng: RandomNumberGenerator, weights: Dictionary) -> String:
	var total := 0.0
	for weight: float in weights.values():
		total += weight
	var r := rng.randf() * total
	for kind: String in weights:
		r -= weights[kind]
		if r < 0.0:
			return kind
	return weights.keys()[-1]


## Point d'une case atteignable à pied, entre near et far mètres du centre.
static func _pick_ring(data: IslandData, rng: RandomNumberGenerator, reach: PackedInt32Array,
		centre: Vector2, near: float, far: float) -> Vector2:
	for attempt in 300:
		var p := centre + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(near, far)
		var i := data.index_at(p.x, p.y)
		if reach[i] < 0:
			continue
		var at := data.cell_pos(i) + Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0))
		var d := at.distance_to(centre)
		if d >= near and d <= far:
			return at
	return data.cell_pos(data.index_at(centre.x, centre.y))


static func _add(sim: RefCounted, zone: int, kind: String, at: Vector2, owner := -1) -> void:
	var rng: RandomNumberGenerator = sim.rng
	var table: Dictionary = Rules.LOOT[zone]
	var armors: Array = table.armor
	var shields: Array = table.shield
	if (kind == "armor" and armors.is_empty()) or (kind == "shield" and shields.is_empty()):
		kind = "weapon"
	var item := ""
	var amount := 1
	if kind == "supply":
		kind = _supply(rng, table.supplies)
	match kind:
		"weapon":
			var weapons: Array = table.weapons
			item = weapons[rng.randi_range(0, weapons.size() - 1)]
			amount = Rules.WEAPON_ARROWS if item in RANGED_WEAPONS else 0
		"armor":
			amount = armors[rng.randi_range(0, armors.size() - 1)]
		"shield":
			amount = shields[rng.randi_range(0, shields.size() - 1)]
		"arrows":
			amount = Rules.ARROW_BUNDLE
	sim.add_loot(kind, item, amount, Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y), owner)
