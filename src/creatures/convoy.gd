extends RefCounted
## Le convoi : une fois par partie, une charrette et son escorte vont d'un bourg à un autre
## par les chemins. Tout est calculé ici, par le serveur, avec son propre hasard. La
## charrette est une créature menée par ce fichier ; les gardes passent par le cerveau
## commun (temper « escort » : ils ne s'en prennent qu'à qui a touché au convoi).

const Rules := preload("res://src/game/rules.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Chests := preload("res://src/game/chests.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Riding := preload("res://src/game/riding.gd")
const Data := preload("res://src/creatures/convoy_catalog.gd")

const GROUP := 4000 ## bande de l'escorte : elle s'entraide

var rng := RandomNumberGenerator.new()
var start_at := INF          ## instant du départ, INF : pas de convoi
var state := "waiting"       ## « waiting », « rolling », « looted » ou « gone »
var cart: Creature
var escort: Array[Creature] = []
var culprits := {}           ## numéro de combattant -> true : il a touché au convoi
var route := PackedVector2Array()
var travelled := 0.0

var _lengths := PackedFloat32Array() ## distance parcourue à chaque point de « route »


func setup(sim: RefCounted, _match_seed: int) -> void:
	rng.seed = sim.seed_for("convoi")
	var settings: Dictionary = sim.data.settings
	start_at = INF
	if MatchSettings.value(settings, "convoy") == 1:
		start_at = MatchSettings.value(settings, "convoy_time") + rng.randf_range(-Data.JITTER, Data.JITTER)
	state = "waiting"
	cart = null
	escort.clear()
	culprits.clear()
	route = PackedVector2Array()
	travelled = 0.0


## Un tic, après les déplacements.
func update(sim: RefCounted) -> void:
	if state == "waiting":
		if sim.time >= start_at:
			_start(sim)
		return
	if state == "gone":
		return
	var at: Vector3 = cart.pos
	if Vector2(at.x, at.z).length() > float(sim.mist.radius):
		_end(sim, "lost")
		return
	if state != "rolling":
		return
	var guards := escort.filter(func(c: Creature) -> bool: return c.alive)
	if not cart.alive or guards.is_empty():
		_spill(sim)
		return
	cart.speed = 0.0
	if not guards.any(func(c: Creature) -> bool: return c.foe != 0):
		travelled += Data.SPEED * Rules.TICK
		cart.speed = Data.SPEED
	if travelled >= _lengths[-1]:
		_end(sim, "arrived")
		return
	_place(sim, guards)


## La charrette sur le chemin, les gardes à leur place (« home ») autour d'elle.
func _place(sim: RefCounted, guards: Array) -> void:
	var p := point(travelled)
	var ahead := point(travelled + 2.0) - p
	if ahead.length() > 0.01:
		cart.heading = atan2(-ahead.x, -ahead.y)
	cart.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y, cart.pos.y), p.y)
	cart.home = p
	sim.population.moved(cart)
	var forward := Vector2(0, -1).rotated(-cart.heading)
	var side := Vector2(-forward.y, forward.x)
	for c: Creature in guards:
		var offset: Vector2 = Data.ESCORT[escort.find(c)].at
		var spot := p + side * offset.x + forward * offset.y
		c.home = spot if sim.ground.is_free(spot.x, spot.y) else p
		if c.span_ticks == 0 and c.foe == 0:
			sim.population.relocate(c, c.home)
		elif c.foe == 0 and Vector2(c.pos.x, c.pos.z).distance_to(spot) > Data.LOST_GAP \
				and sim.population.routine.unseen(sim, c.pos, c.home):
			sim.population.relocate(c, c.home)


func point(distance: float) -> Vector2:
	var k := clampi(_lengths.bsearch(distance), 1, route.size() - 1)
	var span := _lengths[k] - _lengths[k - 1]
	return route[k - 1].lerp(route[k], clampf((distance - _lengths[k - 1]) / maxf(span, 0.001), 0.0, 1.0))


## Quelqu'un a frappé l'escorte ou la charrette : tous les gardes du convoi s'en prennent à lui.
func accuse(sim: RefCounted, by: int) -> void:
	if not escort.any(func(c: Creature) -> bool: return c.alive):
		return
	if not culprits.has(by):
		culprits[by] = true
		sim.events.append({"t": "convoy_crime", "id": by})
	for c in escort:
		if c.alive and c.foe == 0:
			c.foe = by
			c.in_reach_since = -1.0
			c.span_ticks = maxi(c.span_ticks, 1)


## Ce que les joueurs voient sur la carte : {pos, to}, ou {} hors du trajet.
func mark() -> Dictionary:
	if state != "rolling":
		return {}
	return {"pos": cart.pos, "to": route[-1]}


func _start(sim: RefCounted) -> void:
	state = "gone"
	if not _choose_route(sim):
		return
	state = "rolling"
	var population: RefCounted = sim.population
	# Le hasard de la faune n'est pas touché par ces nouveaux venus.
	var kept: int = population.rng.state
	population.rng.seed = rng.randi()
	cart = population.add(sim, Data.CART, route[0], GROUP, -1)
	cart.steady_until = INF
	cart.locked = true
	for line: Dictionary in Data.ESCORT:
		escort.append(population.add(sim, line.kind, route[0], GROUP, -1, line.get("ranged", "")))
	population.rng.state = kept
	travelled = 0.0
	_place(sim, escort)
	for c in escort:
		population.relocate(c, c.home)
	sim.events.append({"t": "convoy", "state": "start"})


func _end(sim: RefCounted, why: String) -> void:
	var was := state
	state = "gone"
	if cart.rider != 0: # la brume l'emporte : le conducteur descend d'abord
		Riding.dismount(sim, sim.being(cart.rider))
	if cart.mate != 0:
		Riding.leave(sim, sim.being(cart.mate))
	for c: Creature in [cart] + escort:
		if c.alive:
			sim.population.remove(c)
	if was == "rolling":
		sim.events.append({"t": "convoy", "state": why})


func _spill(sim: RefCounted) -> void:
	state = "looted"
	cart.speed = 0.0
	# L'escorte tombée, qui veut peut prendre les rênes.
	cart.locked = escort.any(func(c: Creature) -> bool: return c.alive)
	var items := []
	for k in int(Data.LOOT.rolls):
		items.append(LootTable.item_for(rng, Data.LOOT.tier, LootTable.roll(rng, Chests.CHANCES)))
	items.append_array(Data.LOOT.extra)
	var base: Vector3 = cart.pos
	for item: Array in items:
		var at := Vector2(base.x, base.z)
		for attempt in 8:
			var p := at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(Data.SPILL.x, Data.SPILL.y)
			if sim.ground.is_free(p.x, p.y):
				at = p
				break
		sim.add_loot(item[0], item[1], item[2],
				Vector3(at.x, sim.ground.ground_y(at.x, at.y, base.y), at.y))
	sim.events.append({"t": "convoy", "state": "looted"})


# --- Trajet -------------------------------------------------------------------

## Deux bourgs reliés par les chemins, hors de la brume : remplit « route ».
func _choose_route(sim: RefCounted) -> bool:
	var data: IslandData = sim.data
	var graph := _graph(data.roads)
	var points: PackedVector2Array = graph.points
	if points.is_empty():
		return false
	var ends: Array[int] = []
	for v: Dictionary in data.villages:
		if (v.pos as Vector2).length() > float(sim.mist.radius):
			continue
		for k in points.size():
			if points[k].distance_to(v.pos) < 2.0:
				ends.append(k)
				break
	for k in range(ends.size() - 1, 0, -1):
		var j := rng.randi_range(0, k)
		var swap := ends[k]
		ends[k] = ends[j]
		ends[j] = swap
	for from in ends:
		var found := _paths(points, graph.links, from)
		for to in ends:
			var length: float = found.cost.get(to, INF)
			if to == from or length < Data.ROUTE_MIN or length > Data.ROUTE_MAX:
				continue
			var line := PackedVector2Array([points[to]])
			var k := to
			while k != from:
				k = found.prev[k]
				line.append(points[k])
			line.reverse()
			route = line
			_lengths = PackedFloat32Array([0.0])
			for n in range(1, route.size()):
				_lengths.append(_lengths[-1] + route[n - 1].distance_to(route[n]))
			return true
	return false


## Les points des chemins et leurs voisins ; le bout d'un chemin rejoint le point le plus
## proche d'un autre.
static func _graph(roads: Array[PackedVector2Array]) -> Dictionary:
	var points := PackedVector2Array()
	var links: Array[PackedInt32Array] = []
	var spans: Array[Vector2i] = []
	for road in roads:
		var first := points.size()
		for p in road:
			points.append(p)
			links.append(PackedInt32Array())
		spans.append(Vector2i(first, points.size()))
		for k in range(first + 1, points.size()):
			links[k].append(k - 1)
			links[k - 1].append(k)
	for span in spans:
		var tip := span.y - 1
		var best := -1
		var gap := Data.JOIN_GAP
		for k in points.size():
			if (k < span.x or k >= span.y) and points[k].distance_to(points[tip]) < gap:
				gap = points[k].distance_to(points[tip])
				best = k
		if best >= 0:
			links[tip].append(best)
			links[best].append(tip)
	return {"points": points, "links": links}


## Plus courts chemins depuis « from » : {cost: point -> m, prev: point -> précédent}.
static func _paths(points: PackedVector2Array, links: Array, from: int) -> Dictionary:
	var cost := {from: 0.0}
	var prev := {}
	var open: Array[int] = [from]
	while not open.is_empty():
		var k: int = open.pop_back()
		for n: int in links[k]:
			var total: float = cost[k] + points[k].distance_to(points[n])
			if total < float(cost.get(n, INF)):
				cost[n] = total
				prev[n] = k
				open.append(n)
	return {"cost": cost, "prev": prev}
