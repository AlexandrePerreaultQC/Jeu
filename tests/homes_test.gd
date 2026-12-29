extends "res://tests/creatures_test.gd"
## Les formes de maisons : chacune se trouve à son niveau de village, on va à pied de sa
## porte à chaque pièce, à l'étage et au coffre puis on ressort, les murs de la simulation
## sont ceux du plan (celui qu'on dessine), et les emprises ne se chevauchent pas.
## godot --headless --path . -s tests/homes_test.gd -- --seed=1

const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const CoastHomes := preload("res://src/world/coast_homes.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")

const SAME_NEIGHBOUR := 0.2  ## part tolérée de maisons dont la plus proche a la même forme


func _tests() -> void:
	_test_tiers()
	_test_footprints()
	_test_solid()
	_test_gables()
	_test_walk_in()


## Les formes prévues dans les villages.
func _shapes() -> Array[String]:
	var out: Array[String] = []
	for tier: int in IslandGenerator.TIERS:
		for line: Array in IslandGenerator.TIERS[tier].homes:
			if not out.has(line[0]):
				out.append(line[0])
	return out


func _houses() -> Array:
	var shapes := _shapes()
	return _data.buildings.filter(func(b: Dictionary) -> bool:
			return b.has("village") and shapes.has(b.kind))


func _test_tiers() -> void:
	var seen := {}
	var alike := 0
	var houses := _houses()
	for b: Dictionary in houses:
		var tier: int = _data.villages[b.village].tier
		var table: Array = IslandGenerator.home_table(_data.villages[b.village]).map(func(l: Array) -> String: return l[0])
		_check(table.has(b.kind), "%s dans un village de niveau %d" % [b.kind, tier])
		seen[b.kind] = true
		var nearest := {}
		var best := INF
		for o: Dictionary in houses:
			var gap: float = (o.pos as Vector3).distance_to(b.pos)
			if o.pos != b.pos and gap < best:
				best = gap
				nearest = o
		if nearest.kind == b.kind:
			alike += 1
	for kind: String in _shapes():
		_check(seen.has(kind), "aucune maison « %s » sur l'île" % kind)
	_check(alike <= houses.size() * SAME_NEIGHBOUR,
			"%d maisons sur %d ont une voisine de même forme" % [alike, houses.size()])


func _area(b: Dictionary) -> Dictionary:
	return {"c": Vector2(b.pos.x, b.pos.z), "half": Vector2(b.size.x, b.size.z) * 0.5, "rot": b.rot}


func _test_footprints() -> void:
	var others := _data.buildings.filter(func(b: Dictionary) -> bool:
			return b.has("village") or b.kind in ["well", "town_wall", "town_tower"])
	var houses := _houses()
	for b: Dictionary in houses:
		var plan := BuildingPlan.make(b)
		var porch := Vector2(b.pos.x, b.pos.z) \
				+ Vector2(plan.door_x, float(plan.door_z) + BuildingPlan.DOOR_OUT).rotated(-b.rot)
		for o: Dictionary in others:
			if o.pos == b.pos:
				continue
			_check(IslandGenerator._apart(_area(b), _area(o), 0.0),
					"%s chevauche %s en %s" % [b.kind, o.kind, b.pos])
			_check(IslandGenerator._point_gap(_area(o), porch) > 0.3,
					"la porte de %s en %s donne dans %s" % [b.kind, b.pos, o.kind])


## Murs et meubles du plan arrêtent le marcheur ; les points de passage sont libres ; chaque
## pan de toit arrête une flèche.
func _test_solid() -> void:
	var sim := _arena_sim_bare()
	var homes: RefCounted = sim.ground.homes
	var shapes := _shapes()
	for home: Dictionary in homes.list:
		var b: Dictionary = _data.buildings[home.index]
		if home.village < 0 or not shapes.has(b.kind):
			continue
		var plan: Dictionary = home.plan
		var solid: Array = plan.walls.filter(func(w: AABB) -> bool: return w.position.y < 1.0)
		for item: Dictionary in plan.furniture:
			solid.append(item.box)
		for box: AABB in solid:
			var c: Vector3 = home.xf * box.get_center()
			_check(not homes.is_free(c.x, c.z), "%s : on traverse un mur ou un meuble en %s" % [b.kind, c])
		for p: Vector2 in Array(plan.nodes) + Array(plan.spots):
			var at: Vector3 = home.xf * Vector3(p.x, 0, p.y)
			_check(homes.is_free(at.x, at.z), "%s : passage bouché en %s (maison %s)" % [b.kind, p, b.pos])
		_check(homes.walk_clear(home.outside, home.inside), "%s : porte bouchée en %s" % [b.kind, b.pos])
		for pan: Dictionary in BuildingPlan.make(b).roof:
			var mid := Vector3.ZERO
			for corner: Vector3 in pan.corners:
				mid += corner / pan.corners.size()
				_check(absf(corner.y - RoofPlan.height(pan, corner.x, corner.z)) < 0.01,
						"%s : un coin de pan hors de son plan" % b.kind)
			var above: Vector3 = home.xf * (mid + Vector3.UP * 1.5)
			var below: Vector3 = home.xf * (mid - Vector3.UP * 0.6)
			_check(not sim.ground.line_clear(above, below), "%s : la flèche traverse un toit" % b.kind)


## Le pignon de chaque sorte de maison arrête une flèche jusque sous le toit, qu'il soit droit ou bombé.
func _test_gables() -> void:
	var sim := _arena_sim_bare()
	var seen := {}
	for home: Dictionary in sim.ground.homes.list:
		var kind: String = _data.buildings[home.index].kind
		if home.village < 0 or seen.has(kind):
			continue
		seen[kind] = true
		for gable: Dictionary in home.plan.gables:
			var outward := Vector3.RIGHT if gable.side >= 2 else Vector3.BACK
			var along := Vector3.BACK if gable.side >= 2 else Vector3.RIGHT
			for part: float in [-0.5, 0.0, 0.5]:
				var high := RoofPlan.gable_top(gable, absf(part) * gable.half) - 0.2
				var at: Vector3 = Vector3(gable.at.x, high, gable.at.y) + along * part * gable.half
				_check(not sim.ground.line_clear(home.xf * (at + outward * 0.4), home.xf * (at - outward * 0.4)),
						"%s : la flèche traverse un pignon" % kind)
	for kind in CoastHomes.HOMES:
		_check(seen.has(kind) or kind.ends_with("_bare"), "aucune maison « %s » à essayer" % kind)


func _arena_sim_bare() -> RefCounted:
	_server = MatchServer.new()
	_server.start(_data, 1, 1)
	var sim := _server.sim
	sim.time = 100.0
	sim.tick = 2000
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	for k in range(2, sim.fighters.size()):
		sim.fighters[k].alive = false
	sim.loot.clear()
	sim._loot_cells.clear()
	return sim


## Un bot de chaque forme : de dehors au coffre, à chaque pièce et à l'étage, puis dehors.
func _test_walk_in() -> void:
	var sim := _arena_sim_bare()
	var bot: RefCounted = sim.fighters[1]
	var man: RefCounted = sim.fighters[0]
	man.pos = Vector3(900.0, 0.0, 900.0)
	for kind: String in _shapes():
		var found: Array = sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
				return h.village >= 0 and _data.buildings[h.index].kind == kind)
		if found.is_empty():
			continue
		var home: Dictionary = found[0]
		var b: Dictionary = _data.buildings[home.index]
		var outside := _at(home.outside)
		var goals: Array[Vector3] = []
		for chest: Dictionary in sim.chests.list:
			if chest.home == home.id:
				goals.append(Vector3(chest.stand.x, chest.floor, chest.stand.y))
		_check(not goals.is_empty(), "%s : pas de coffre" % kind)
		for p: Vector2 in home.plan.spots:
			var at: Vector3 = home.xf * Vector3(p.x, 0, p.y)
			goals.append(_at_floor(home, Vector2(at.x, at.z)))
		if HomeCatalog.HOMES[kind].has("upstairs"):
			var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
			var high := 0
			for p: Vector3 in DeckPlan.make(b).nodes:
				if p.y > float(home.plan.split) - 0.1:
					goals.append(xf * p)
					high += 1
			_check(high > 0, "%s : l'étage n'a aucun point de passage" % kind)
		for goal: Vector3 in goals:
			bot.pos = outside
			bot.hp = 100.0
			_check(_drive(bot, goal, 25.0), "%s en %s : le bot n'arrive pas en %s (reste en %s)"
					% [kind, b.pos, goal, bot.pos])
			_check(_drive(bot, outside, 25.0), "%s en %s : le bot ne ressort pas de %s (reste en %s)"
					% [kind, b.pos, goal, bot.pos])
	_test_upstairs_loot(sim)


## Chaque maison de village à étage a un coffre en haut, qui s'ouvre d'en haut et répand son
## contenu sur ce plancher ; du butin attend aussi à l'étage.
func _test_upstairs_loot(sim: RefCounted) -> void:
	var man: RefCounted = sim.fighters[0]
	var opened := false
	for home: Dictionary in sim.ground.homes.list:
		var kind: String = _data.buildings[home.index].kind
		if home.village < 0 or not HomeCatalog.HOMES[kind].has("upstairs"):
			continue
		var up: Array = sim.chests.list.filter(func(c: Dictionary) -> bool:
				return c.home == home.id and c.upstairs)
		_check(not up.is_empty(), "%s : pas de coffre à l'étage" % kind)
		if up.is_empty() or opened:
			continue
		opened = true
		var chest: Dictionary = up[0]
		var before: int = sim.loot.size()
		var count: int = chest.items.size()
		man.alive = true
		man.hp = 100.0
		man.mount = null
		man.pos = Vector3(chest.stand.x, chest.floor, chest.stand.y)
		_check(sim.chests.open(sim, man, chest.id), "%s : le coffre de l'étage ne s'ouvre pas" % kind)
		var high := 0
		for item: Dictionary in sim.loot.values():
			high += int(absf(item.pos.y - chest.floor) < 0.1 and sim.ground.homes.at(item.pos.x, item.pos.z) == home)
		_check(sim.loot.size() == before + count and high >= count, "%s : le contenu ne reste pas en haut" % kind)


func _at_floor(home: Dictionary, p: Vector2) -> Vector3:
	return Vector3(p.x, home.floor_y, p.y)


## Mène le corps du bot par les seuls points de passage, sans autre décision, et le fait
## suivre son chemin comme le fait sa tête (BotBrain.steer) : un point est atteint de très
## près dans une maison, de plus loin dehors ; escaliers et échelles passent avant la grille.
func _drive(bot: RefCounted, goal: Vector3, seconds: float) -> bool:
	var sim := _server.sim
	var nav := _server.nav
	sim.time = 100.0 # le même instant pour tous : la brume ne gagne pas les côtes
	sim.tick = 2000
	bot.hp = 100.0
	var path := PackedVector2Array()
	var aim := Vector2.INF
	for k in int(seconds * 20):
		# La tête ne conduit que les tics où le corps agit, avec le pas qui va avec.
		var dt := sim.step_dt(bot)
		if dt <= 0.0:
			sim.step()
			continue
		var pos := Vector2(bot.pos.x, bot.pos.z)
		if Vector3(bot.pos).distance_to(goal) < 1.0: # le joueur visé occupe la place
			return true
		var pace := Rules.WALK_SPEED * dt
		var way := nav.decks.route(bot.pos, goal)
		var next := pos
		if way.has("step"):
			next = way.step
			path.clear()
		else:
			var to: Vector2 = way.get("to", Vector2(goal.x, goal.z))
			while not path.is_empty() and pos.distance_to(path[0]) \
					<= (BotBrain.INDOOR_SLACK if nav.indoors(path[0]) else 0.8):
				path.remove_at(0)
			if path.is_empty() or aim.distance_to(to) > 0.5:
				path = nav.path(pos, to)
				aim = to
			next = to if path.is_empty() else path[0]
		var gap := next - pos
		bot.intent.move_dir = Vector3(gap.x, 0, gap.y).normalized() * minf(1.0, gap.length() / pace)
		bot.intent.aim = bot.intent.move_dir
		bot.intent.run = false
		sim.step()
	return false
