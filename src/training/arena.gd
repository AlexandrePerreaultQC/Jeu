extends RefCounted
## Le lieu d'entraînement d'une île : un terrain plat et dégagé à côté d'un village côtier
## qui a une maison avec un coffre. Aucun nœud ; ne dépend que de l'île.

const RADII: Array[float] = [14.0, 11.0, 8.0] ## rayon voulu, puis de repli (m)
const SEARCH: Array[float] = [18.0, 24.0, 30.0, 38.0, 46.0] ## distances essayées depuis le coffre
const TURNS := 16             ## directions essayées
const RINGS := 4              ## cercles de contrôle du terrain
const SLOPE := 2.0            ## dénivelé accepté (m)
const DRY := 0.3              ## hauteur au-dessus de la mer
const BUSH_FREE := 0.8        ## part du rayon sans buisson : on voit cibles et repères


## {centre: Vector2, forward: Vector2 (vers le village), radius, village (indice),
## chest (indice dans Chests.list)}. sim : MatchSim, déjà préparée.
static func find(sim: RefCounted) -> Dictionary:
	var order: Array = range(sim.data.villages.size())
	order.sort_custom(func(a: int, b: int) -> bool:
		return sim.data.villages[a].tier < sim.data.villages[b].tier)
	for radius in RADII:
		for village: int in order:
			var best := {}
			var flattest := INF
			for k in sim.chests.list.size():
				var home: Dictionary = sim.ground.homes.list[sim.chests.list[k].home]
				if home.village != village:
					continue
				var at := Vector2(home.xf.origin.x, home.xf.origin.z)
				var bushes := _bushes_near(sim, at, SEARCH[-1] + radius)
				for distance in SEARCH:
					for turn in TURNS:
						var centre := at + Vector2.from_angle(turn * TAU / TURNS) * distance
						var relief := _relief(sim, centre, radius)
						if relief >= 0.0 and relief < flattest and bushes.all(func(b: Vector2) -> bool:
								return b.distance_to(centre) > radius * BUSH_FREE):
							flattest = relief
							best = {"centre": centre, "forward": centre.direction_to(at),
									"radius": radius, "village": village, "chest": k}
					if not best.is_empty():
						break # le plus près de la maison
			if not best.is_empty():
				return best
	# Aucun terrain convenable : au milieu du premier village.
	var v: Dictionary = sim.data.villages[order[0]]
	return {"centre": v.pos, "forward": Vector2.UP, "radius": RADII[-1], "village": order[0],
			"chest": 0}


static func _bushes_near(sim: RefCounted, at: Vector2, radius: float) -> Array[Vector2]:
	var found: Array[Vector2] = []
	for bush: Dictionary in sim.data.bushes:
		var p := Vector2(bush.pos.x, bush.pos.z)
		if p.distance_to(at) <= radius:
			found.append(p)
	return found


## Dénivelé du disque s'il est entièrement libre, sec et hors des maisons ; -1 sinon.
static func _relief(sim: RefCounted, centre: Vector2, radius: float) -> float:
	var low := INF
	var high := -INF
	for ring in RINGS + 1:
		for k in (1 if ring == 0 else TURNS):
			var p := centre + Vector2.from_angle(k * TAU / TURNS) * radius * ring / RINGS
			var h: float = sim.data.height_at(p.x, p.y)
			low = minf(low, h)
			high = maxf(high, h)
			if h < DRY or high - low > SLOPE or not sim.ground.is_free(p.x, p.y) \
					or not sim.ground.homes.at(p.x, p.y).is_empty():
				return -1.0
	return high - low
