extends RefCounted
## Où se dressent les autels de brume. Ne dépend que de l'île : le serveur et les joueurs
## font le même calcul, sans rien s'envoyer. Son propre hasard : les îles ne changent pas.

const IslandData := preload("res://src/world/island_data.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")

const TRIES := 4000           ## essais par pouvoir avant d'abandonner un autel
const MAX_SLOPE := 0.2
const CASTLE_CLEAR := 45.0    ## hors du château et de ses portes
const CLEAR := {"river": 6.0, "road": 4.0, "village": 8.0, "building": 6.0, "tree": 3.0,
		"lair": 12.0, "dragon": 8.0}


## [{power, pos: Vector3}], au plus 62 (le serveur les note sur les bits d'un entier).
static func make(data: IslandData) -> Array[Dictionary]:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([data.seed_value, "autels"])
	var found: Array[Dictionary] = []
	for key: String in PowerRules.POWERS:
		var stats: Dictionary = PowerRules.POWERS[key]
		var inland: Vector2 = stats.inland
		var left: int = stats.altars
		for n in TRIES:
			if left == 0:
				break
			var p := Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0)) * IslandData.HALF
			var i := data.index_at(p.x, p.y)
			if data.inland[i] < inland.x or data.inland[i] > inland.y or not _fits(data, p, i, found):
				continue
			found.append({"power": key, "pos": Vector3(p.x, data.height_at(p.x, p.y), p.y)})
			left -= 1
	return found


static func _fits(data: IslandData, p: Vector2, i: int, found: Array[Dictionary]) -> bool:
	if data.blocked[i] != 0 or data.rock_cells.has(i) or data.caps.has(i) \
			or data.height_at(p.x, p.y) < 0.6 or data.slope_at(p.x, p.y) > MAX_SLOPE \
			or data.river_dist[i] < CLEAR.river or data.road_dist[i] < CLEAR.road \
			or DragonPlan.covers(data, p, CLEAR.dragon) \
			or maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + CASTLE_CLEAR:
		return false
	for other in found:
		if Vector2(other.pos.x, other.pos.z).distance_to(p) < float(PowerRules.ALTAR.gap):
			return false
	for v in data.villages:
		if p.distance_to(v.pos) < float(v.radius) + CLEAR.village:
			return false
	for site: Array in [data.lairs, data.caves]:
		for lair: Dictionary in site:
			if p.distance_to(lair.pos) < float(lair.radius) + CLEAR.lair:
				return false
	for b in data.buildings:
		if Vector2(b.pos.x, b.pos.z).distance_to(p) < Vector2(b.size.x, b.size.z).length() * 0.5 \
				+ CLEAR.building:
			return false
	for t in data.trees:
		if absf(t.pos.x - p.x) < CLEAR.tree and absf(t.pos.z - p.y) < CLEAR.tree:
			return false
	return true
