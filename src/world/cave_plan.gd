extends RefCounted
## Bâtit les grottes (cave_catalog.gd) après les repaires, avec leur propre hasard : elles
## ne déplacent rien de ce qui est déjà là. Leur forme vient de cave_net.gd. Aucun nœud.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")
const LairPlan := preload("res://src/world/lair_plan.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Massif := preload("res://src/world/massif.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const SHAPE := Catalog.SHAPE
const BOULDER := Vector3(2.4, 2.6, 2.4)


static func place(d: IslandData) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "caves"])
	var walk := d.walk_field() # d'avant les grottes, qui se tiennent loin les unes des autres
	var plans := {}
	for kind: String in Catalog.CAVES:
		var spec: Dictionary = Catalog.CAVES[kind]
		for k in int(spec.count):
			var zones: Array = [spec.zones[k % spec.zones.size()]]
			if k == 0 and spec.has("must"):
				zones.append(spec.must)
			var net := {}
			for zone: Array in zones:
				for layout: String in spec.layouts:
					if net.is_empty():
						net = _dig(d, rng, layout, zone, walk, plans)
			if net.is_empty():
				continue
			var at := d.cell_pos(net.centre)
			var cave := {"kind": kind, "spec": spec, "pos": at, "y": d.height_at(at.x, at.y), "net": net,
					"radius": float(net.reach), "clear": float(net.reach) + float(SHAPE.cliff),
					"rot": Vector2(net.mouths[0].dir).angle(), "tier": d.zone_tier(at.x, at.y)}
			d.caves.append(cave)
			Massif.register(d, cave)
			_plant(d, rng, cave)
			for p: Vector2 in net.boulders:
				var q := CaveNet.spot(cave, p)
				d.buildings.append({"kind": "boulder", "rot": rng.randf() * TAU, "size": BOULDER, "tint": rng.randf(),
						"theme": spec.theme, "lair": true, "pos": Vector3(q.x, d.low_ground(q.x, q.y, BOULDER.x * 0.6), q.y)})
			CaveNet.furnish(d, cave)


## Choisit une place, y lève la montagne et creuse le réseau ; {} faute de place. Une place dont
## une pente serait trop forte est rendue telle quelle, et on essaie la suivante.
static func _dig(d: IslandData, rng: RandomNumberGenerator, layout: String, zone: Array,
		walk: PackedInt32Array, plans: Dictionary) -> Dictionary:
	var sites: Array[Dictionary] = []
	for attempt in Catalog.CANDIDATES:
		var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(Catalog.CENTRE[0], Catalog.CENTRE[1])
		var way := rng.randi_range(0, 7)
		var centre := d.index_at(p.x, p.y)
		if d.inland[centre] < zone[0] or d.inland[centre] > zone[1]:
			continue
		var key := "%s%d" % [layout, way]
		if not plans.has(key):
			@warning_ignore("integer_division")
			plans[key] = CaveNet.plan(Catalog.LAYOUTS[layout], way % 4, way / 4 == 1)
		var plan: Dictionary = plans[key]
		if not _apart(d, d.cell_pos(centre), plan):
			continue
		var site := CaveNet.survey(d, plan, centre, walk)
		if site.is_empty() or not _clear_of_buildings(d, d.cell_pos(centre), plan) or not _open_around(plan, centre, walk):
			continue
		sites.append({"plan": plan, "centre": centre, "levels": site.levels, "score": site.score})
		if sites.size() >= Catalog.KEEP:
			break
	sites.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.score < b.score)
	for site in sites:
		var heights := d.heights.duplicate()
		var blocked := d.blocked.duplicate()
		var net := CaveNet.shape(d, rng, site.plan, site.centre, site.levels)
		if not net.is_empty() and _all_joined(d, net, site.centre):
			net.centre = site.centre
			return net
		d.heights = heights
		d.blocked = blocked
	return {}


## Assez loin du château, des villages, des lieux, des départs et des autres montagnes.
static func _apart(d: IslandData, p: Vector2, plan: Dictionary) -> bool:
	var gap: Dictionary = Catalog.GAP
	var reach: float = plan.reach
	if p.length() < float(gap.castle) + reach:
		return false
	for v in d.villages:
		if p.distance_to(v.pos) < float(v.radius) + float(gap.village) + reach:
			return false
	for other in d.places:
		if p.distance_to(other.pos) < float(gap.place) + reach:
			return false
	for other in d.lairs + d.caves:
		if p.distance_to(other.pos) < float(gap.lair):
			return false
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_to(p) < float(gap.spawn) + reach:
			return false
	return true


## Aucun bâtiment sur la montagne ni trop près. À part, et en dernier : ils sont nombreux.
static func _clear_of_buildings(d: IslandData, p: Vector2, plan: Dictionary) -> bool:
	for b in d.buildings:
		var c := ((Vector2(b.pos.x, b.pos.z) - p) / CELL).round() - Vector2(plan.lo)
		if c.x >= 0.0 and c.y >= 0.0 and c.x < plan.size.x and c.y < plan.size.y \
				and plan.dist[int(c.y) * plan.size.x + int(c.x)] < float(Catalog.GAP.building):
			return false
	return true


## La montagne ne coupe aucun passage : ce qui se rejoignait à pied à son pied se rejoint
## encore en la contournant, sans trop s'éloigner (Catalog.AROUND).
static func _open_around(plan: Dictionary, centre: int, walk: PackedInt32Array) -> bool:
	var size: Vector2i = plan.size
	var wide := ceili(Catalog.AROUND / CELL)
	var free := {}
	var rim: Array[int] = [] # les cases au pied même
	for z in range(-wide, size.y + wide):
		for x in range(-wide, size.x + wide):
			var gap: float = plan.dist[z * size.x + x] if z >= 0 and x >= 0 and z < size.y and x < size.x else 1000.0
			var i := centre + (int(plan.lo.y) + z) * N + int(plan.lo.x) + x
			if gap <= float(SHAPE.foot) or i < 0 or i >= walk.size() or walk[i] < 0:
				continue
			free[i] = true
			if gap < float(SHAPE.foot) + CELL * 1.5:
				rim.append(i)
	if rim.is_empty():
		return false
	var queue: Array[int] = [rim[0]]
	free.erase(rim[0])
	while not queue.is_empty():
		var c: int = queue.pop_back()
		for step: int in IslandData.STEPS:
			if free.erase(c + step):
				queue.append(c + step)
	var lost := 0
	for i in rim:
		lost += int(free.has(i))
	return lost <= Catalog.LOST_MAX


## Va-t-on à pied de la grande salle à chaque salle et au terrain devant chaque entrée, sur le
## relief qui vient d'être posé ?
static func _all_joined(d: IslandData, net: Dictionary, centre: int) -> bool:
	var seen := {centre: true}
	var queue: Array[int] = [centre]
	while not queue.is_empty():
		var c: int = queue.pop_back()
		for step: int in IslandData.STEPS:
			var n := c + step
			if seen.has(n) or not CaveNet.kind_at(net, n) in [CaveNet.FLOOR, CaveNet.PORCH] or not Massif.gentle(d, n):
				continue
			seen[n] = true
			queue.append(n)
	for room: Dictionary in net.rooms:
		if not seen.has(centre + room.at.y * N + room.at.x):
			return false
	for mouth: Dictionary in net.mouths:
		var out: Vector2i = mouth.at + mouth.dir * (int(SHAPE.approach) - 1)
		var before: Vector2i = out + Vector2i(mouth.dir)
		if not seen.has(centre + out.y * N + out.x) or not Massif.gentle(d, centre + before.y * N + before.x):
			return false
	return true


## Dégage les gorges et la montagne, repose le reste au sol, et boise les versants.
static func _plant(d: IslandData, rng: RandomNumberGenerator, cave: Dictionary) -> void:
	var net: Dictionary = cave.net
	var lists: Array = [d.trees, d.bushes, d.grass]
	for k in lists.size():
		var kept: Array[Dictionary] = []
		for item: Dictionary in lists[k]:
			if k < 2 and _before_mouth(cave, item.pos):
				continue
			var s := CaveNet.slot(net, d.index_at(item.pos.x, item.pos.z))
			if s >= 0 and net.dist[s] < float(SHAPE.foot):
				if net.dist[s] < float(SHAPE.cliff) or _on_porch(d, net, item.pos):
					continue
				item.pos.y = d.height_at(item.pos.x, item.pos.z) - (0.15 if k == 0 else 0.0)
			kept.append(item)
		match k:
			0: d.trees = kept
			1: d.bushes = kept
			2: d.grass = kept
	for pair: Array in [["pine", SHAPE.trees], ["rock", SHAPE.rocks]]:
		for n in int(pair[1]):
			var c := Vector2(rng.randf(), rng.randf()) * (Vector2(net.size) - Vector2.ONE) + Vector2(net.lo)
			var p := CaveNet.spot(cave, c)
			var turn := rng.randf() * TAU
			var size := rng.randf_range(0.75, 1.35)
			var s := CaveNet.slot(net, d.index_at(p.x, p.y))
			if s < 0 or net.dist[s] < float(SHAPE.cliff) + 1.0 or net.dist[s] > float(SHAPE.foot) \
					or _on_porch(d, net, Vector3(p.x, 0.0, p.y)) or _before_mouth(cave, Vector3(p.x, 0.0, p.y)):
				continue
			d.trees.append({"kind": pair[0], "pos": Vector3(p.x, d.height_at(p.x, p.y) - 0.15, p.y),
					"rot": turn, "scale": size})


## Sur le pas d'une entrée, là où l'on arrive ? Ni arbre ni buisson : on doit la voir et y entrer.
static func _before_mouth(cave: Dictionary, p: Vector3) -> bool:
	if Vector2(p.x, p.z).distance_to(cave.pos) > float(cave.net.reach) + (float(SHAPE.approach) + 2.0) * CELL:
		return false
	for mouth: Dictionary in cave.net.mouths:
		var far := CaveNet.mouth_spot(cave, mouth, (float(SHAPE.approach) + 1.0) * CELL)
		var near := CaveNet.mouth_spot(cave, mouth)
		if Geometry2D.get_closest_point_to_segment(Vector2(p.x, p.z), near, far).distance_to(Vector2(p.x, p.z)) < CELL * 2.0:
			return true
	return false


## Dans la gorge d'une entrée, ou à une case d'elle ?
static func _on_porch(d: IslandData, net: Dictionary, p: Vector3) -> bool:
	var i := d.index_at(p.x, p.z)
	if CaveNet.kind_at(net, i) == CaveNet.PORCH:
		return true
	for step: int in IslandData.STEPS:
		if CaveNet.kind_at(net, i + step) == CaveNet.PORCH:
			return true
	return false
