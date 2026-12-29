extends RefCounted
## La journée des habitants (routine_catalog.gd) : où chacun doit être selon l'heure.
## Ne fait que dire où est « chez lui » pour le moment ; le cerveau l'y conduit. Loin de
## tous, il l'y pose directement. Aucun nœud.

const IslandData := preload("res://src/world/island_data.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/routine_catalog.gd")
const WorkSpots := preload("res://src/world/work_spots.gd")

var list: Array[Creature] = [] ## les habitants qui ont une journée

var _homes := {}  ## village -> Array : maisons habitées où l'on peut aller
var _seats := {}  ## numéro de maison (taverne) -> places déjà données
var _spots := {}  ## [village, lieu] -> poste de métier (WorkSpots)
var _hired := {}  ## [village, métier] -> vrai dès que quelqu'un le tient
var _seed := 0


## residents : toutes les créatures ; reach : IslandData.walk_field().
func setup(sim: RefCounted, residents: Array, reach: PackedInt32Array) -> void:
	list.clear()
	_homes.clear()
	_seats.clear()
	_spots.clear()
	_hired.clear()
	var data: IslandData = sim.data
	_seed = data.seed_value
	var taverns: Array[Dictionary] = []
	var fields := {} ## village -> Array de champs
	for home: Dictionary in sim.ground.homes.list:
		if home.vacant or home.village < 0 or sim.ground.homes.open_cell(data, home.outside, reach) < 0:
			continue
		if home.plan.has("stage"): # une taverne, ou la grande salle d'un village côtier
			taverns.append(home)
		else:
			if not _homes.has(home.village):
				_homes[home.village] = []
			_homes[home.village].append(home)
	for b: Dictionary in data.buildings:
		if b.kind != "field":
			continue
		var at := Vector2(b.pos.x, b.pos.z)
		for index in data.villages.size():
			var v := data.villages[index]
			if at.distance_to(v.pos) < float(v.radius) + 40.0:
				if not fields.has(index):
					fields[index] = []
				fields[index].append(b)
	for c: Creature in residents:
		if c.village >= 0 and c.stats.temper == "meek" and not c.stats.has("post") \
				and Catalog.DAYS.has(c.kind):
			_plan(sim, c, reach, taverns, fields.get(c.village, []))
			_hire(sim, c, reach)
			list.append(c)


## Un nombre entre 0 et 1 propre à cet habitant : ne consomme pas le hasard de la partie.
func _roll(c: Creature, salt: String) -> float:
	return float(posmod(hash([_seed, c.id, salt]), 10007)) / 10007.0


## Ses places pour chaque moment de sa journée.
func _plan(sim: RefCounted, c: Creature, reach: PackedInt32Array, taverns: Array[Dictionary],
		fields: Array) -> void:
	var data: IslandData = sim.data
	c.shift = (_roll(c, "avance") * 2.0 - 1.0) * Catalog.SPREAD_HOURS
	var homes: Array = _homes.get(c.village, [])
	for step: Array in Catalog.DAYS[c.kind]:
		var place: String = step[1]
		var at := Vector2.INF
		while at == Vector2.INF:
			at = _spot(sim, c, place, reach, taverns, fields, homes)
			if at == Vector2.INF:
				var next: String = Catalog.PLACES[place].get("fallback", "")
				if next == "":
					at = c.home
				else:
					place = next
		c.day[step[1]] = {"at": at, "roam": float(Catalog.PLACES[place].roam), "place": place}


func _spot(sim: RefCounted, c: Creature, place: String, reach: PackedInt32Array,
		taverns: Array[Dictionary], fields: Array, homes: Array) -> Vector2:
	var data: IslandData = sim.data
	var v := data.villages[c.village]
	match place:
		"stall":
			return c.home
		"square", "vigil":
			var well: Vector2 = IslandData.well_of(v)
			return _open(sim, reach, func(k: int) -> Vector2:
				return well + Vector2.from_angle(_roll(c, place + str(k)) * TAU) \
						* lerpf(2.8, 9.0, _roll(c, place + "r" + str(k))))
		"field":
			if fields.is_empty():
				return Vector2.INF
			var field: Dictionary = fields[int(_roll(c, "champ") * fields.size())]
			var middle := Vector2(field.pos.x, field.pos.z)
			return _open(sim, reach, func(k: int) -> Vector2:
				return middle + Vector2((_roll(c, "fx%d" % k) - 0.5) * (field.size.x - 2.0),
						(_roll(c, "fz%d" % k) - 0.5) * (field.size.z - 2.0)).rotated(-field.rot))
		"craft":
			if homes.is_empty():
				return Vector2.INF
			var home: Dictionary = homes[int(_roll(c, "metier") * homes.size())]
			return _open(sim, reach, func(k: int) -> Vector2:
				return home.outside + Vector2.from_angle(_roll(c, "m%d" % k) * TAU) \
						* (0.5 + 2.0 * _roll(c, "mr%d" % k)))
		"bed":
			if homes.is_empty():
				return Vector2.INF
			# À tour de rôle : les maisons se remplissent également.
			var home: Dictionary = homes[c.id % homes.size()]
			return _inside(sim, c, home, "lit")
		"meal":
			if homes.is_empty():
				return Vector2.INF
			var home: Dictionary = homes[c.id % homes.size()]
			return _inside(sim, c, home, "table")
		"market":
			var stalls: Array = data.buildings.filter(func(b: Dictionary) -> bool:
				return b.kind == "stall" and Vector2(b.pos.x, b.pos.z).distance_to(v.pos) < float(v.radius) + 10.0)
			if stalls.is_empty():
				return Vector2.INF
			var stall: Dictionary = stalls[int(_roll(c, "etal") * stalls.size())]
			var front := Vector2(sin(stall.rot), cos(stall.rot)) # le devant de l'étal
			return _open(sim, reach, func(k: int) -> Vector2:
				return Vector2(stall.pos.x, stall.pos.z) + front * (1.6 + 0.3 * k) \
						+ front.orthogonal() * (_roll(c, "e%d" % k) - 0.5) * 2.0)
		"tavern":
			var best := {}
			var best_gap := Catalog.TAVERN_REACH
			for home in taverns:
				var gap: float = c.home.distance_to(home.outside)
				if gap < best_gap and int(_seats.get(home.id, 0)) < Catalog.TAVERN_SEATS:
					best_gap = gap
					best = home
			if best.is_empty():
				return Vector2.INF
			_seats[best.id] = int(_seats.get(best.id, 0)) + 1
			return _inside(sim, c, best, "table")
	return Vector2.INF


## Lui confie un métier libre de son village : ce poste remplace un moment de sa journée.
func _hire(sim: RefCounted, c: Creature, reach: PackedInt32Array) -> void:
	if _spots.is_empty():
		for spot: Dictionary in WorkSpots.find(sim.data):
			_spots[[spot.village, spot.place]] = spot.pos
	for job: String in Catalog.JOBS:
		var entry: Dictionary = Catalog.JOBS[job]
		if entry.kind != c.kind or _hired.has([c.village, job]) or not c.day.has(entry.instead):
			continue
		var key := [c.village, entry.place]
		if not _spots.has(key):
			continue
		var at: Vector2 = _spots[key]
		if reach[sim.data.index_at(at.x, at.y)] < 0 or not sim.ground.is_free(at.x, at.y):
			continue
		_hired[[c.village, job]] = true
		c.day[entry.instead] = {"at": at, "roam": float(Catalog.PLACES[entry.place].roam), "place": entry.place}
		return


## Le premier point libre et accessible parmi ceux proposés.
func _open(sim: RefCounted, reach: PackedInt32Array, pick: Callable) -> Vector2:
	for k in 12:
		var p: Vector2 = pick.call(k)
		if reach[sim.data.index_at(p.x, p.y)] >= 0 and sim.ground.is_free(p.x, p.y):
			return p
	return Vector2.INF


## Une place libre dans cette maison, en vue d'un de ses passages.
func _inside(sim: RefCounted, c: Creature, home: Dictionary, salt: String) -> Vector2:
	var half: Vector2 = home.half
	for k in 24:
		var local := Vector3((_roll(c, "%sx%d" % [salt, k]) * 2.0 - 1.0) * (half.x - 0.8), 0,
				(_roll(c, "%sz%d" % [salt, k]) * 2.0 - 1.0) * (half.y - 0.8))
		var at: Vector3 = home.xf * local
		var p := Vector2(at.x, at.z)
		if sim.ground.is_free(p.x, p.y) and not sim.ground.homes.at(p.x, p.y).is_empty() \
				and Array(home.nodes).any(func(node: Vector2) -> bool: return sim.ground.homes.wide_clear(home, node, p)):
			return p
	return home.middle


## Le lieu de la journée à cette heure.
static func place_at(kind: String, hour: float) -> String:
	var day: Array = Catalog.DAYS[kind]
	var place: String = day[-1][1]
	for step: Array in day:
		if hour >= float(step[0]):
			place = step[1]
	return place


## Un lot par tic : chacun est revu toutes les BATCH tics.
func update(sim: RefCounted) -> void:
	for k in range(sim.tick % Catalog.BATCH, list.size(), Catalog.BATCH):
		var c := list[k]
		if c.alive:
			_keep_time(sim, c)


func _keep_time(sim: RefCounted, c: Creature) -> void:
	var place := place_at(c.kind, fposmod(float(sim.sky.hour) + c.shift, 24.0))
	if place != c.place:
		c.place = place
		var spot: Dictionary = c.day[place]
		c.home = spot.at
		c.roam_now = spot.roam
		c.path = PackedVector2Array()
		c.rest_until = sim.time + Catalog.GET_UP if c.asleep else 0.0
		c.lie(false)
	# Endormi par la distance : posé à sa place si personne ne peut le voir faire.
	if c.span_ticks != 0 or c.duty != "" or c.asleep:
		return
	if Vector2(c.pos.x, c.pos.z).distance_to(c.home) > Catalog.ARRIVE:
		if unseen(sim, c.pos, c.home):
			sim.population.relocate(c, c.home)
		else:
			return
	if c.day[place].place == "bed":
		c.lie(true)


## Aucun joueur ne peut voir ni le départ ni l'arrivée.
func unseen(sim: RefCounted, from: Vector3, to: Vector2) -> bool:
	for f in sim.watched():
		var p := Vector2(f.pos.x, f.pos.z)
		if p.distance_to(Vector2(from.x, from.z)) < Catalog.UNSEEN or p.distance_to(to) < Catalog.UNSEEN:
			return false
	return true
