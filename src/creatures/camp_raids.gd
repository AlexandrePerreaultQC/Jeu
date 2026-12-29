extends RefCounted
## Les sorties d'une bande de camp (PlaceCatalog « ranged » et « raid ») : un des hommes a
## toujours une arme à distance, et la bande, chef excepté, va se poster près d'un chemin,
## accroupie dans un buisson s'il y en a un, puis rentre. Elle marche par la patrouille de
## creature_brain.gd (round) ; ici, seulement qui sort, où et pour combien de temps.

const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Archery := preload("res://src/creatures/archery.gd")
const Creature := preload("res://src/creatures/creature.gd")
const IslandData := preload("res://src/world/island_data.gd")

const BUSH_NEAR := 7.0       ## un buisson si près du poste : c'est là qu'on se tapit
const TOWN_GAP := 25.0       ## jamais d'embuscade si près d'un village
const DRY := 1.0             ## hauteur au-dessus de la mer
const TRIES := 60


## place : le camp ; band : ses créatures. rng : un hasard à part.
static func setup(sim: RefCounted, place: Dictionary, band: Array, rng: RandomNumberGenerator) -> void:
	var spec: Dictionary = PlaceCatalog.PLACES[place.kind]
	if spec.has("ranged"):
		var men := band.filter(func(c: Creature) -> bool: return c.kind == spec.ranged[0])
		if not men.is_empty():
			Archery.arm(men[rng.randi_range(0, men.size() - 1)], spec.ranged[1])
	if not spec.has("raid"):
		return
	var raid: Dictionary = spec.raid
	var spot := ambush(sim, place.pos, raid, rng)
	if spot == Vector2.INF:
		return
	var out := band.filter(func(c: Creature) -> bool: return c.kind != raid.keeps)
	var posts := {}
	for c: Creature in out:
		posts[c.id] = c.home
	# Un seul dictionnaire pour toute la bande : elle part et rentre ensemble.
	var round := {"stops": PackedVector2Array([place.pos, spot]), "at": 0, "until": -1.0,
			"raid": raid, "posts": posts, "watch": _road_near(sim.data, spot),
			"rng": RandomNumberGenerator.new()}
	(round.rng as RandomNumberGenerator).seed = hash([rng.seed, place.pos])
	for c: Creature in out:
		c.round = round


## Où se poster : au bord du chemin le plus proche du camp ; sans chemin à portée, sous
## bois à quelque distance. Vector2.INF : nulle part.
static func ambush(sim: RefCounted, camp: Vector2, raid: Dictionary, rng: RandomNumberGenerator) -> Vector2:
	var data: IslandData = sim.data
	var road := _road_near(data, camp)
	if road != Vector2.INF and camp.distance_to(road) <= float(raid.reach):
		var spot := road + road.direction_to(camp) * float(raid.back)
		var best := float(BUSH_NEAR)
		var found := spot
		for bush: Dictionary in data.bushes:
			var at := Vector2(bush.pos.x, bush.pos.z)
			if at.distance_to(spot) < best and _fits(sim, at):
				best = at.distance_to(spot)
				found = at
		if _fits(sim, found):
			return found
	for attempt in TRIES:
		var p := camp + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(raid.roam[0], raid.roam[1])
		if _fits(sim, p):
			return p
	return Vector2.INF


static func _fits(sim: RefCounted, p: Vector2) -> bool:
	var data: IslandData = sim.data
	if not sim.ground.is_free(p.x, p.y) or data.height_at(p.x, p.y) < DRY:
		return false
	return not data.villages.any(func(v: Dictionary) -> bool:
		return p.distance_to(v.pos) < float(v.radius) + TOWN_GAP)


static func _road_near(data: IslandData, from: Vector2) -> Vector2:
	var found := Vector2.INF
	for road: PackedVector2Array in data.roads:
		for k in road.size() - 1:
			var p := Geometry2D.get_closest_point_to_segment(from, road[k], road[k + 1])
			if found == Vector2.INF or from.distance_squared_to(p) < from.distance_squared_to(found):
				found = p
	return found
