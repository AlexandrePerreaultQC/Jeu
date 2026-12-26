extends RefCounted
## Les plages d'une île et la répartition des équipes le long de la côte. Sans nœud de
## scène ni hasard propre : l'hôte et les joueurs trouvent les mêmes plages. Les places de
## débarquement sont les départs de l'île : chacun a son butin proche (start_places.gd).

const IslandData := preload("res://src/world/island_data.gd")
const Landing := preload("res://src/game/landing_rules.gd")


## Indice de la plage d'un point de la côte.
static func of(pos: Vector3) -> int:
	var turn := fposmod(atan2(pos.z, pos.x), TAU) / TAU
	return roundi(turn * Landing.BEACHES.size()) % Landing.BEACHES.size()


## Une entrée par plage : {name, pos: Vector2 (milieu de ses départs)}.
static func list(data: IslandData) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for k in Landing.BEACHES.size():
		var sum := Vector2.ZERO
		var count := 0
		for s in data.spawns:
			if of(s) == k:
				sum += Vector2(s.x, s.z)
				count += 1
		# Une plage sans départ (rare) : son milieu théorique, on débarquera à côté.
		var pos := sum / count if count > 0 \
				else Vector2.from_angle(k * TAU / Landing.BEACHES.size()) * IslandData.HALF * 0.85
		out.append({"name": Landing.BEACHES[k], "pos": pos})
	return out


## Équipe -> indice du départ. « wanted » : équipe -> plage visée. Les équipes passent dans
## un ordre tiré au sort, celles de « first » (avec un joueur) avant les autres ; chacune
## prend le départ libre le plus proche de sa plage qui reste à bonne distance des autres.
static func assign(data: IslandData, wanted: Dictionary, rng: RandomNumberGenerator,
		first: Array = []) -> Dictionary:
	var beaches := list(data)
	var teams := wanted.keys()
	for k in range(teams.size() - 1, 0, -1):
		var j := rng.randi_range(0, k)
		var swap: int = teams[k]
		teams[k] = teams[j]
		teams[j] = swap
	teams = teams.filter(func(t: int) -> bool: return t in first) \
			+ teams.filter(func(t: int) -> bool: return not t in first)
	var out := {}
	var free := range(data.spawns.size())
	for team: int in teams:
		var target: Vector2 = beaches[wanted[team]].pos
		var near := free.duplicate()
		near.sort_custom(func(a: int, b: int) -> bool:
			return _flat(data.spawns[a]).distance_squared_to(target) \
					< _flat(data.spawns[b]).distance_squared_to(target))
		var best := -1
		var gap := Landing.TEAM_GAP
		while best < 0 and not near.is_empty():
			for i: int in near:
				if out.values().all(func(j: int) -> bool:
						return _flat(data.spawns[i]).distance_to(_flat(data.spawns[j])) >= gap):
					best = i
					break
			gap = gap * Landing.GAP_SHRINK if gap > 1.0 else 0.0
		out[team] = best
		free.erase(best)
	return out


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)
