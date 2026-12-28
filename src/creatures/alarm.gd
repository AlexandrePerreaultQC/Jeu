extends RefCounted
## Le combat au village (routine_catalog.gd) : qui s'enfuit, se cache, court sonner la
## cloche ou vient voir, et quand la vie reprend. Ne fait que donner des consignes
## (Creature.duty) ; le cerveau les suit. Personne ne devient hostile à cause d'elle : les
## gardes ne s'en prennent toujours qu'aux hors-la-loi et à qui les frappe. Aucun nœud.

const IslandData := preload("res://src/world/island_data.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/routine_catalog.gd")

var states := {} ## village en alerte -> {until, source, rung, ringer, asked, rings, next, guards}

var _residents := {} ## village -> Array[Creature] paisibles (sans poste)
var _guards := {}    ## village -> Array[Creature]
var _shelters := {}  ## village -> Array[Vector2] : places dans les maisons
var _rung_at := {}   ## village -> instant du dernier premier coup de cloche
var _rng := RandomNumberGenerator.new()


func setup(sim: RefCounted, _match_seed: int, creatures: Array, reach: PackedInt32Array) -> void:
	states.clear()
	_residents.clear()
	_guards.clear()
	_shelters.clear()
	_rung_at.clear()
	_rng.seed = sim.seed_for("alarme")
	for c: Creature in creatures:
		if c.village < 0 or c.stats.has("post"):
			continue
		var into: Dictionary = _guards if c.stats.temper == "guard" else _residents
		if c.stats.temper in ["guard", "meek"]:
			if not into.has(c.village):
				into[c.village] = []
			into[c.village].append(c)
	for home: Dictionary in sim.ground.homes.list:
		if home.village < 0 or home.vacant or sim.ground.homes.open_cell(sim.data, home.outside, reach) < 0:
			continue
		if not _shelters.has(home.village):
			_shelters[home.village] = []
		_shelters[home.village].append(home.middle)


## Où se tient le sonneur du village : la case libre la plus proche du puits, à portée de la
## corde (un point entre deux cases serait parfois trop collé au puits pour y arriver), de
## préférence côté place.
static func bell_spot(data: IslandData, village: int) -> Vector2:
	var centre: Vector2 = data.villages[village].pos
	var well: Vector2 = centre + IslandData.WELL_OFFSET
	var best := well + well.direction_to(centre) * float(Catalog.BELL.stand)
	var best_gap := INF
	for dz in range(-1, 3):
		for dx in range(-1, 3):
			var cell := data.index_at(well.x + (dx - 0.5) * IslandData.CELL, well.y + (dz - 0.5) * IslandData.CELL)
			var p := data.cell_pos(cell)
			var gap := p.distance_to(well) + p.distance_to(centre) * 0.01
			if data.blocked[cell] == 0 and p.distance_to(well) < float(Catalog.BELL.reach) - 0.3 and gap < best_gap:
				best = p
				best_gap = gap
	return best


static func bell_pos(data: IslandData, village: int) -> Vector3:
	var well: Vector2 = data.villages[village].pos + IslandData.WELL_OFFSET
	return Vector3(well.x, data.height_at(well.x, well.y) + float(Catalog.BELL.height), well.y)


## Après chaque tic : les coups, tirs et morts du tic, puis les alertes en cours.
func update(sim: RefCounted) -> void:
	for e: Dictionary in sim.events:
		match e.t:
			"hurt":
				if e.by != 0: # la brume n'est pas un combat
					disturb(sim, sim.being(e.id).pos)
			"died":
				if e.by != 0:
					disturb(sim, sim.being(e.id).pos)
			"slain":
				disturb(sim, sim.being(e.id).pos)
			"arrow":
				disturb(sim, e.from)
	for village: int in states.keys():
		_run(sim, village, states[village])


## Un combat à cet endroit.
func disturb(sim: RefCounted, pos: Vector3) -> void:
	var at := Vector2(pos.x, pos.z)
	for village: int in sim.data.villages.size():
		var v: Dictionary = sim.data.villages[village]
		if at.distance_to(v.pos) > float(v.radius) + float(Catalog.ALARM.margin) \
				or not _residents.has(village):
			continue
		var fresh := not states.has(village)
		if fresh:
			states[village] = {"until": 0.0, "source": at, "rung": false, "ringer": null,
					"asked": sim.time, "rings": 0, "next": 0.0, "guards": []}
		var state: Dictionary = states[village]
		state.until = sim.time + float(Catalog.ALARM.calm)
		state.source = at
		if fresh:
			if sim.time - float(_rung_at.get(village, -INF)) >= float(Catalog.ALARM.ring_again):
				_pick_ringer(sim, village, state)
			_send_guards(sim, village, state, int(Catalog.ALARM.guards))
		for c: Creature in _residents[village]:
			if not c.alive or c.rider != 0:
				continue
			var gap := c.pos.distance_to(pos)
			if c.asleep and gap > float(Catalog.ALARM.wake):
				continue
			if c.duty == "" and gap <= float(Catalog.ALARM.notice):
				_react(sim, c, state)
		for c: Creature in state.guards:
			c.duty_at = at


## Le paisible le plus proche de la cloche, hors du combat.
func _pick_ringer(sim: RefCounted, village: int, state: Dictionary) -> void:
	var spot := bell_spot(sim.data, village)
	var best: Creature = null
	var best_gap: float = Catalog.ALARM.ringer_reach
	for c: Creature in _residents[village]:
		if not c.alive or c.rider != 0:
			continue
		var at := Vector2(c.pos.x, c.pos.z)
		var gap := at.distance_to(spot)
		if gap < best_gap and at.distance_to(state.source) > float(Catalog.ALARM.ringer_clear):
			best_gap = gap
			best = c
	if best == null:
		return
	state.ringer = best
	state.asked = sim.time
	_order(best, "ring", spot)


func _send_guards(sim: RefCounted, village: int, state: Dictionary, count: int) -> void:
	var free: Array = _guards.get(village, []).filter(func(c: Creature) -> bool:
		return c.alive and c.foe == 0 and c.duty == "" \
				and Vector2(c.pos.x, c.pos.z).distance_to(state.source) < float(Catalog.ALARM.guard_reach))
	free.sort_custom(func(a: Creature, b: Creature) -> bool:
		return Vector2(a.pos.x, a.pos.z).distance_squared_to(state.source) \
				< Vector2(b.pos.x, b.pos.z).distance_squared_to(state.source))
	for c: Creature in free.slice(0, maxi(count - state.guards.size(), 0)):
		state.guards.append(c)
		_order(c, "look", state.source)


func _order(c: Creature, duty: String, at: Vector2) -> void:
	c.lie(false)
	c.duty = duty
	c.duty_at = at
	c.cowering = false
	c.path = PackedVector2Array()
	c.rest_until = 0.0
	c.span_ticks = maxi(c.span_ticks, 1) # update_awake reprend ensuite la main


## Avant la cloche : se cacher, ou d'abord fuir en courant.
func _react(sim: RefCounted, c: Creature, state: Dictionary) -> void:
	var total := 0.0
	for key: String in Catalog.REACTIONS:
		total += float(Catalog.REACTIONS[key])
	var roll := _rng.randf() * total
	var chosen := "hide"
	for key: String in Catalog.REACTIONS:
		roll -= float(Catalog.REACTIONS[key])
		if roll < 0.0:
			chosen = key
			break
	_hide(sim, c, state.source)
	if chosen == "flee":
		c.fear = state.source
		c.fear_until = sim.time + float(Catalog.FLEE_FIRST)


## À l'abri : chez soi s'il y est déjà, sinon dans la maison la plus proche, loin du combat.
func _hide(sim: RefCounted, c: Creature, source: Vector2) -> void:
	var at := Vector2(c.pos.x, c.pos.z)
	var refuge := at
	var inside: Dictionary = sim.ground.homes.at(at.x, at.y)
	if inside.is_empty() or inside.vacant:
		var best := INF
		for spot: Vector2 in _shelters.get(c.village, []):
			# Une maison du côté du combat compte pour plus loin.
			var cost := at.distance_to(spot) + maxf(float(Catalog.ALARM.notice) - spot.distance_to(source), 0.0) * 2.0
			if cost < best:
				best = cost
				refuge = spot
		# Un peu à côté les uns des autres.
		var beside := refuge + Vector2.from_angle(c.id * 2.4) * 0.8
		if sim.ground.is_free(beside.x, beside.y) and not sim.ground.homes.at(beside.x, beside.y).is_empty():
			refuge = beside
	_order(c, "hide", refuge)
	# Personne pour le voir courir : il y est déjà.
	if c.span_ticks <= 1 and sim.population.routine.unseen(sim, c.pos, refuge):
		sim.population.relocate(c, refuge)


## Le sonneur est à la cloche : premier coup.
func ring(sim: RefCounted, c: Creature) -> void:
	var state: Dictionary = states.get(c.village, {})
	if state.is_empty() or state.ringer != c or state.rung:
		return
	state.rung = true
	state.rings = Catalog.ALARM.rings
	state.next = sim.time
	_rung_at[c.village] = sim.time
	for other: Creature in _residents[c.village]:
		if other != c and other.alive and other.rider == 0 and other.duty != "hide":
			_hide(sim, other, state.source)
	_send_guards(sim, c.village, state, int(Catalog.ALARM.guards_bell))


func _run(sim: RefCounted, village: int, state: Dictionary) -> void:
	var ringer: Creature = state.ringer
	if ringer != null and not state.rung and (not ringer.alive
			or sim.time - float(state.asked) > float(Catalog.ALARM.give_up)):
		ringer.duty = ""
		state.ringer = null
		if not ringer.alive: # un autre prend sa place
			_pick_ringer(sim, village, state)
	if state.rings > 0 and sim.time >= state.next:
		if ringer.alive:
			state.rings -= 1
			state.next = sim.time + float(Catalog.ALARM.ring_gap)
			state.until = maxf(state.until, sim.time + float(Catalog.ALARM.ring_gap))
			sim.events.append({"t": "bell", "pos": bell_pos(sim.data, village), "village": village})
		else:
			state.rings = 0
	if sim.time >= state.until and state.rings == 0:
		_calm(village)
		states.erase(village)


## Le calme revenu, chacun reprend sa journée.
func _calm(village: int) -> void:
	for c: Creature in _residents.get(village, []) + _guards.get(village, []):
		if c.duty != "":
			c.duty = ""
			c.cowering = false
			c.path = PackedVector2Array()
			c.rest_until = 0.0
