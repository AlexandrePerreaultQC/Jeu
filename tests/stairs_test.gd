extends "res://tests/creatures_test.gd"
## Escaliers, remparts, tours et étages : le vrai joueur monte et le serveur l'accepte,
## murets et flèches, bots qui montent et descendent, château imprenable.
## godot --headless --fixed-fps 60 --path . -s tests/stairs_test.gd -- --seed=1

const DeckPlan := preload("res://src/world/deck_plan.gd")
const Decks := preload("res://src/world/decks.gd")
const IslandView := preload("res://src/world/island_view.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const Player := preload("res://src/player/player.gd")
const MatchSim := preload("res://src/game/match_sim.gd")


func _tests() -> void:
	_test_plans()
	_test_every_stair()
	_test_castle()
	_test_server()
	_test_cover()
	_test_bots()
	_test_guards_climb()
	_test_ally()
	_test_gift()
	_test_horse()
	_test_beasts()
	await _test_walk()


## Un pan avec escalier, un pan avec tour (et son escalier voisin), un manoir.
func _sites() -> Dictionary:
	var out := {}
	for b in _data.buildings:
		if b.kind == "town_wall" and b.stair and not out.has("stair"):
			out.stair = b
		if b.kind == "town_tower" and not out.has("tower"):
			out.tower = b
		if b.kind == "manor" and not out.has("manor"):
			out.manor = b
	return out


static func _xf(b: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, b.rot), b.pos)


## Points du parcours (repère du bâtiment) : d'en bas jusqu'en haut.
func _courses() -> Array:
	var sites := _sites()
	var stair: Dictionary = sites.stair
	var wall := DeckPlan.make(stair)
	var out := [["rempart", stair, Array(wall.nodes).slice(wall.entries[0])]]
	var tower: Dictionary = sites.tower
	var t := DeckPlan.make(tower)
	out.append(["tour", tower, Array(t.nodes)])
	var manor: Dictionary = sites.manor
	var m := DeckPlan.make(manor)
	out.append(["manoir", manor, Array(m.nodes).slice(0, 5)])
	return out


func _test_plans() -> void:
	var sim := _arena_sim()
	# Le modèle de chaque maison à étage a sa rampe (tools/blender/poser_rampe.gd).
	for kind: String in PropLooks.HOUSES:
		if HomeCatalog.HOMES.get(kind, {}).has("upstairs"):
			for family: int in PropLooks.HOUSES[kind]:
				var name := "maison_%s_%d" % [kind, family]
				_check(load("res://assets/decor/objets/%s.res" % name).has_meta("rampe"), "%s : escalier sans rampe" % name)
	_check(_data.buildings.any(func(b: Dictionary) -> bool:
			return b.kind == "town_wall" and b.stair), "aucun escalier")
	for b in _data.buildings:
		if b.kind == "town_wall" and b.stair:
			var at := _entry(b)
			_check(sim.ground.homes.at(at.x, at.z).is_empty(), "une maison sur le pied d'un escalier en %s" % at)
	for course: Array in _courses():
		var xf := _xf(course[1])
		var points: Array = course[2]
		var y := (xf * (points[0] as Vector3)).y
		for k in points.size() - 1:
			var a: Vector3 = xf * (points[k] as Vector3)
			var b: Vector3 = xf * (points[k + 1] as Vector3)
			var count := ceili(a.distance_to(b) / 0.15)
			for i in count + 1:
				var p := a.lerp(b, float(i) / count)
				var h := sim.ground.ground_y(p.x, p.z, y)
				_check(absf(h - y) < 0.45 and sim.ground.is_free(p.x, p.z, h),
						"%s : marche coupée entre les points %d et %d (%.2f -> %.2f)" % [course[0], k, k + 1, y, h])
				if absf(h - y) >= 0.45 or not sim.ground.is_free(p.x, p.z, h):
					return
				y = h
		_check(absf(y - (xf * (points[-1] as Vector3)).y) < 0.2, "%s : arrivée à %.2f" % [course[0], y])


static func _entry(b: Dictionary) -> Vector3:
	var entry: Vector2 = DeckPlan.STAIR.entry
	return _xf(b) * Vector3(entry.x, 0, entry.y)


## Sur plusieurs îles (les 5, 6 et 15 ont eu le défaut) : chaque pied d'escalier se rejoint
## à pied, et de chaque sommet de tour on redescend par un escalier.
func _test_every_stair() -> void:
	for s in [_seed, 5, 6, 15]:
		var d := _data if s == _seed else IslandGenerator.generate(s)
		var reach := d.walk_field()
		var decks := Decks.new()
		decks.setup(d)
		for b in d.buildings:
			if b.kind == "town_wall" and b.stair:
				var at := _entry(b)
				_check(reach[d.index_at(at.x, at.z)] >= 0,
						"île %d : pied d'escalier inaccessible à pied en %s" % [s, at])
		for deck in decks.list:
			if deck.index >= d.buildings.size(): # une passerelle de marais : pas un bâtiment
				continue
			var b: Dictionary = d.buildings[deck.index]
			if b.kind != "town_tower":
				continue
			var top: Vector3 = deck.xf * Vector3(0, b.size.y, 0.8)
			var below := Vector3(b.pos.x + 12.0, 0, b.pos.z)
			below.y = d.height_at(below.x, below.z)
			var c: Dictionary = decks.clusters[deck.key]
			var cost := PackedFloat32Array()
			cost.resize(c.nodes.size())
			cost.fill(INF)
			for k: int in c.entries:
				cost[k] = 0.0
			Decks._spread(c, cost)
			_check(cost[Decks._closest(c, top)[0].x] < INF and not decks.route(top, below).is_empty(),
					"île %d : tour sans escalier en %s" % [s, b.pos])


func _test_castle() -> void:
	for s in [_seed, _seed + 1, _seed + 2]:
		var d := _data if s == _seed else IslandGenerator.generate(s)
		var decks := Decks.new()
		decks.setup(d)
		for deck in decks.list:
			var at: Vector3 = deck.xf.origin
			_check(Vector2(at.x, at.z).length() > IslandData.CASTLE_HALF + 100.0,
					"île %d : un escalier près du château" % s)
		for b in d.buildings:
			if b.kind.begins_with("castle"):
				_check(DeckPlan.make(b).is_empty(), "île %d : %s praticable" % [s, b.kind])
	# Portes fermées : ni à pied ni d'en haut.
	var sim := _arena_sim()
	for claim: Vector3 in [Vector3(0, _data.castle_y + 12.0, 53.0), Vector3(0, _data.castle_y + 12.0, 40.0)]:
		var f := sim.fighters[0]
		f.pos = Vector3(0, sim.ground.ground_y(0, 58.0), 58.0)
		f.intent.has_claim = true
		f.intent.claim = claim
		sim.step()
		_check(f.pos.z > IslandData.CASTLE_HALF, "entré dans le château en %s" % claim)


func _arena_sim() -> MatchSim:
	var sim := MatchSim.new()
	sim.setup(_data, 1, 2)
	sim.time = 100.0
	sim.tick = 2000
	return sim


## Le serveur suit un humain jusqu'en haut, refuse l'envol et accepte la chute.
func _test_server() -> void:
	var sim := _arena_sim()
	var f := sim.fighters[0]
	var b: Dictionary = _sites().stair
	var xf := _xf(b)
	var plan := DeckPlan.make(b)
	var start: Vector3 = xf * plan.nodes[plan.entries[0]]
	f.pos = start
	f.intent.has_claim = true
	f.intent.claim = start + Vector3.UP * 4.5
	sim.step()
	_check(f.pos.y < start.y + 0.5, "le serveur accepte un envol de 4,5 m")
	var top: Vector3 = xf * plan.nodes[-1]
	f.pos = top
	f.intent.roll = true
	sim.step()
	_check(f.roll_left > 0.0, "pas de roulade sur le rempart")
	sim = _arena_sim()
	f = sim.fighters[0]
	f.pos = top
	var down: Vector3 = xf * (plan.nodes[-1] + Vector3(0, -3.0, 0.5))
	f.intent.has_claim = true
	f.intent.claim = down
	sim.step()
	_check(f.pos.is_equal_approx(down), "chute refusée : %s %s %s" % [f.pos, down, sim.refused])


## Le parapet arrête les flèches, pas au-dessus ; le plancher d'un étage aussi.
func _test_cover() -> void:
	var sim := _arena_sim()
	var b: Dictionary = _sites().stair
	var xf := _xf(b)
	var top: float = b.size.y
	var out: float = b.size.z * 0.5
	var inside := xf * Vector3(7.0, top + 0.5, 0)
	var beyond := xf * Vector3(7.0, top + 0.5, out + 4.0)
	_check(not sim.ground.line_clear(inside, beyond), "le parapet ne protège pas")
	_check(sim.ground.line_clear(inside + Vector3.UP * 1.3, beyond + Vector3.UP * 1.3),
			"on ne tire pas par-dessus le parapet")
	var m: Dictionary = _sites().manor
	var xm := _xf(m)
	_check(not sim.ground.line_clear(xm * Vector3(0, 1.4, 1.0), xm * Vector3(0, 4.4, 1.0)),
			"on voit à travers le plancher de l'étage")
	# Les barreaux de la rampe : le corps n'y passe pas, une flèche si.
	var bars: Array = DeckPlan.make(m).rails.filter(func(r: Dictionary) -> bool: return r.open)
	_check(not bars.is_empty(), "manoir : aucune rampe d'escalier")
	for bar: Dictionary in bars:
		var middle: Vector3 = bar.box.get_center()
		var at := xm * middle
		_check(sim.ground.line_clear(xm * (middle + Vector3(0, 0, -0.3)), xm * (middle + Vector3(0, 0, 0.3))),
				"une flèche s'arrête entre les barreaux en %s" % middle)
		_check(not sim.ground.is_free(at.x, at.z, xm.origin.y + bar.box.position.y), "on traverse la rampe en %s" % middle)
	_check(sim.ground.ground_y(xm.origin.x, xm.origin.z) < xm.origin.y + 0.5, "le rez-de-chaussée est perdu")
	_check(not sim.loot.values().filter(func(i: Dictionary) -> bool:
			return i.pos.y > sim.data.height_at(i.pos.x, i.pos.z) + 2.0).is_empty(), "rien à prendre à l'étage")


## Un bot monte vers un joueur en haut, puis redescend.
func _test_bots() -> void:
	for course: Array in _courses():
		_server = MatchServer.new()
		_server.start(_data, 1, 1)
		var sim := _server.sim
		sim.time = 100.0
		sim.tick = 2000
		for c in sim.population.list:
			c.alive = false
		for k in range(2, sim.fighters.size()):
			sim.fighters[k].alive = false
		sim.loot.clear()
		sim._loot_cells.clear()
		var xf := _xf(course[1])
		var points: Array = course[2]
		var bot := sim.fighters[1]
		var man := sim.fighters[0]
		man.hp = 100000.0
		bot.weapons = ["sword", ""]
		# Hors du manoir, on part devant sa porte ; ailleurs, du pied de l'escalier.
		var start: Vector3 = xf * (points[0] as Vector3)
		if course[0] == "tour":
			start = xf * ((points[0] as Vector3) + Vector3(-4.0, 0, 0))
		elif course[0] == "manoir":
			var home: Dictionary = sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
					return sim.data.buildings[h.index].pos == course[1].pos)[0]
			start = _at(home.outside)
		var goal: Vector3 = xf * (points[-1] as Vector3)
		bot.pos = start
		man.pos = goal
		var reached := _drive(bot, goal, 30.0)
		_check(reached, "%s : le bot ne monte pas (%s, but %s)" % [course[0], bot.pos, goal])
		if not reached:
			continue
		_check(_drive(bot, start, 30.0), "%s : le bot ne redescend pas (%s, but %s)" % [course[0], bot.pos, start])
		_test_long_steps(sim, xf, points, course[0])
		# Et de lui-même : il poursuit le joueur à l'étage.
		bot.pos = start
		man.pos = goal
		bot.last_hurt_by = man.id
		var closest := INF
		for k in 600:
			bot.last_hurt_time = sim.time
			man.pos = goal
			man.hp = 100000.0
			_server.tick()
			closest = minf(closest, bot.pos.distance_to(goal))
		_check(closest < 3.0, "%s : le bot ne poursuit pas en haut (au plus près %.1f m, %s)" % [course[0], closest, bot.pos])


## Un bot endormi fait des pas de 1,5 m : il monte et descend quand même.
func _test_long_steps(sim: MatchSim, xf: Transform3D, points: Array, what: String) -> void:
	# La volée la plus longue du parcours.
	var low := Vector3.ZERO
	var high := Vector3.ZERO
	for k in points.size() - 1:
		var a: Vector3 = xf * (points[k] as Vector3)
		var b: Vector3 = xf * (points[k + 1] as Vector3)
		if b.y - a.y > high.y - low.y:
			low = a
			high = b
	for way: Array in [[low, high], [high, low]]:
		var at: Vector3 = way[0]
		for k in 8:
			var to: Vector3 = at + (way[1] - at).limit_length(1.5)
			if not sim.ground.can_move(at, to):
				break
			to.y = sim.ground.walk_y(at, to)
			at = to
		_check(at.distance_to(way[1]) < 0.3, "%s : grands pas arrêtés en %s (but %s)" % [what, at, way[1]])


## Mène le corps du bot par les seuls points de passage, sans autre décision.
func _drive(bot: RefCounted, goal: Vector3, seconds: float) -> bool:
	var sim := _server.sim
	var nav := _server.nav
	var path := PackedVector2Array()
	for k in int(seconds * 20):
		var pos := Vector2(bot.pos.x, bot.pos.z)
		if Vector3(bot.pos).distance_to(goal) < 1.0: # le joueur visé occupe la place
			return true
		var way := nav.decks.route(bot.pos, goal)
		var next := Vector2(goal.x, goal.z)
		if way.has("step"):
			next = way.step
			path.clear()
		else:
			if way.has("to"):
				next = way.to
			while not path.is_empty() and pos.distance_to(path[0]) < 0.3:
				path.remove_at(0)
			if path.is_empty():
				path = nav.path(pos, next)
			if not path.is_empty():
				next = path[0]
		var to := next - pos
		bot.intent.move_dir = Vector3(to.x, 0, to.y).normalized() * minf(1.0, to.length() / 0.21)
		bot.intent.aim = bot.intent.move_dir
		sim.step()
	return false


## Partie d'essai sans créature ni butin : le premier combattant et le second.
func _clear_sim(humans: int, mode := "solo") -> MatchSim:
	_server = MatchServer.new()
	_server.start(_data, 1, humans, mode)
	var sim := _server.sim
	sim.time = 100.0
	sim.tick = 2000
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for k in range(2, sim.fighters.size()):
		sim.fighters[k].alive = false
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	sim.chests.list.clear()
	return sim


## Départ au sol et arrivée en haut d'un parcours.
func _ends(sim: MatchSim, course: Array) -> Array[Vector3]:
	var xf := _xf(course[1])
	var points: Array = course[2]
	var start: Vector3 = xf * (points[0] as Vector3)
	if course[0] == "tour":
		start = xf * ((points[0] as Vector3) + Vector3(-4.0, 0, 0))
	elif course[0] == "manoir":
		var home: Dictionary = sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
				return sim.data.buildings[h.index].pos == course[1].pos)[0]
		start = _at(home.outside)
	return [start, xf * (points[-1] as Vector3)]


## Un garde monte vers un hors-la-loi, éveillé (un humain regarde) ou endormi, puis redescend.
func _test_guards_climb() -> void:
	for humans in [1, 0]:
		for course: Array in _courses():
			var what := "%s, garde %s" % [course[0], "éveillé" if humans == 1 else "endormi"]
			var sim := _clear_sim(humans)
			var ends := _ends(sim, course)
			var man := sim.fighters[0]
			sim.fighters[1].alive = false
			var guard := sim.population._add(sim, "militia", Vector2(ends[0].x, ends[0].z), 500, 0)
			guard.rest_until = 1e9
			guard.span_ticks = 1
			guard.pos = ends[0] # la tour se prend depuis le chemin de ronde
			sim.population.moved(guard)
			man.pos = ends[1]
			var hit := false
			for k in 800:
				man.hp = 100000.0
				man.pos = ends[1]
				man.wanted = true
				man.wanted_until = sim.time + 90.0
				_server.tick()
				hit = hit or man.hp < 100000.0
			# La lance frappe d'un peu loin : être à portée et toucher suffit.
			_check(hit and guard.pos.distance_to(ends[1]) < 3.2,
					"%s : n'atteint pas le hors-la-loi (%s, but %s, touché %s)" % [what, guard.pos, ends[1], hit])
			# Le hors-la-loi disparaît : le garde ne reste pas perché.
			man.wanted = false
			guard.foe = 0
			guard.climb_goal = Vector3.INF
			guard.path = PackedVector2Array()
			for k in 800:
				man.wanted = false
				# Quelqu'un reste dans les parages : loin de tous, le garde dormirait sur place.
				man.pos = guard.pos + Vector3(20.0, 0, 0)
				_server.tick()
			_check(guard.pos.y - _data.height_at(guard.pos.x, guard.pos.z) < 0.8,
					"%s : ne redescend pas (%s)" % [what, guard.pos])


## L'allié du duo monte avec son meneur, s'arrête près de lui, puis redescend avec lui.
func _test_ally() -> void:
	for course: Array in _courses():
		var sim := _clear_sim(1, "duo")
		var ends := _ends(sim, course)
		var man := sim.fighters[0]
		var mate := sim.fighters[1]
		man.pos = ends[0]
		mate.pos = ends[0]
		for way: Array in [["monte", ends[1]], ["redescend", ends[0]]]:
			var want: Vector3 = way[1]
			for k in 700:
				man.pos = want
				_server.tick()
			_check(absf(mate.pos.y - want.y) < 1.2 and mate.pos.distance_to(want) < 6.0,
					"%s : l'allié ne %s pas (%s, meneur %s)" % [course[0], way[0], mate.pos, want])


## L'allié donne son soin à la hauteur du meneur, jamais à l'étage du dessous.
func _test_gift() -> void:
	for course: Array in _courses():
		var sim := _clear_sim(1, "duo")
		var ends := _ends(sim, course)
		var man := sim.fighters[0]
		var mate := sim.fighters[1]
		var top: Vector3 = ends[1]
		man.pos = top
		# Au plus près en plan, mais en bas.
		mate.pos = Vector3(top.x, sim.ground.ground_y(top.x, top.z), top.z) \
				if course[0] == "manoir" else ends[0]
		mate.supplies = {"bandage": 1}
		var dropped := {}
		for k in 900:
			man.hp = 30.0
			man.pos = top
			_server.tick()
			for item: Dictionary in sim.loot.values():
				dropped = item
			if not dropped.is_empty():
				break
		_check(not dropped.is_empty() and absf(dropped.pos.y - top.y) < 0.5,
				"%s : soin posé en %s (meneur %s, allié %s)" % [course[0], dropped.get("pos"), top, mate.pos])


## Un cavalier qui prend un escalier met pied à terre, sans refus ; on ne se met pas en
## selle en hauteur.
func _test_horse() -> void:
	var sim := _clear_sim(1)
	var f := sim.fighters[0]
	sim.fighters[1].alive = false
	var b: Dictionary = _sites().stair
	var xf := _xf(b)
	var plan := DeckPlan.make(b)
	var first: int = plan.entries[0]
	var foot: Vector3 = xf * plan.nodes[first + 1]
	var head: Vector3 = xf * plan.nodes[first + 2]
	f.pos = foot
	var horse := sim.population._add(sim, "horse", Vector2(foot.x, foot.z), 500, -1)
	f.intent.mount = true
	sim.step()
	_check(f.mount == horse, "pas en selle au pied de l'escalier")
	var refused := 0
	for k in range(1, 61):
		var p := foot.lerp(head, k / 60.0)
		p.y = sim.ground.ground_y(p.x, p.z, f.pos.y)
		f.intent.has_claim = true
		f.intent.claim = p
		sim.step()
		refused += int(f.id in sim.refused)
	_check(f.mount == null and horse.rider == 0 and refused == 0 and sim.ground.decks.raised(f.pos),
			"cavalier sur l'escalier : monture %s, %d refus, en %s" % [f.mount != null, refused, f.pos])
	_check(not sim.ground.decks.raised(horse.pos), "le cheval est resté en haut : %s" % horse.pos)
	horse.pos = f.pos
	sim.population.moved(horse)
	f.intent.mount = true
	sim.step()
	_check(f.mount == null, "en selle en hauteur")


## Une bête poussée vers un escalier reste au sol.
func _test_beasts() -> void:
	var sim := _clear_sim(1)
	var b: Dictionary = _sites().stair
	var xf := _xf(b)
	var plan := DeckPlan.make(b)
	var first: int = plan.entries[0]
	var foot: Vector3 = xf * plan.nodes[first + 1]
	var head: Vector3 = xf * plan.nodes[first + 2]
	for kind: String in ["wolf", "militia"]:
		var c := sim.population._add(sim, kind, Vector2(foot.x, foot.z), 500, -1)
		for k in 120:
			c.intent.move_dir = Vector3(head.x - c.pos.x, 0, head.z - c.pos.z).limit_length(1.0)
			sim._move(c, Rules.TICK)
		var high := c.pos.y - _data.height_at(c.pos.x, c.pos.z)
		_check((high > 2.0) == c.climbs, "%s : à %.1f m du sol" % [kind, high])
		c.alive = false


## Le vrai personnage monte et descend au clavier, sans sauter, jugé par le serveur.
func _test_walk() -> void:
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	for course: Array in _courses():
		var sim := _arena_sim()
		var f := sim.fighters[0]
		var player := Player.new()
		player.local_control = false
		player.data = _data
		root.add_child(player)
		var xf := _xf(course[1])
		var points: Array = []
		for p: Vector3 in course[2]:
			points.append(xf * p)
		player.place((points[0] as Vector3) + Vector3.UP * 0.2, points[1])
		f.pos = player.global_position
		for i in 3:
			await physics_frame
		for way in ["monte", "descend"]:
			var k := 1
			var idle := 0
			var refused := 0
			while k < points.size() and idle < 600:
				var to: Vector3 = points[k] - player.global_position
				if Vector2(to.x, to.z).length() < 0.25:
					k += 1
					continue
				var dir := Vector2(to.x, to.z).normalized()
				player.set_intent(Vector3(dir.x, 0, dir.y), false, false)
				await physics_frame
				idle += 1
				if idle % 3 == 0:
					f.intent.has_claim = true
					f.intent.claim = player.global_position
					sim.refused.clear()
					sim.step()
					refused += int(f.id in sim.refused)
			var want: Vector3 = points[-1]
			_check(k == points.size() and absf(player.global_position.y - want.y) < 0.4,
					"%s : le joueur ne %s pas (point %d, %s, voulu %s)" % [course[0], way, k, player.global_position, points[mini(k, points.size() - 1)]])
			_check(refused == 0, "%s : %d positions refusées quand il %s" % [course[0], refused, way])
			points.reverse()
		# Chute du haut : il retombe au sol et peut encore marcher.
		var high: Vector3 = points[-1]
		player.place(high + Vector3.UP * 0.2, high + Vector3.FORWARD)
		player.set_intent(Vector3.ZERO, false, false)
		for i in 20:
			await physics_frame
		var away: Vector3 = xf.basis.z * -1.0 if course[0] != "manoir" else xf.basis.z
		player.set_intent(away, false, true)
		for i in 180:
			await physics_frame
		if course[0] != "manoir":
			var ground := _data.height_at(player.global_position.x, player.global_position.z)
			_check(player.global_position.y < ground + 0.5 and player.rescue_count == 0,
					"%s : la chute ne finit pas au sol (%s)" % [course[0], player.global_position])
		player.queue_free()
		await physics_frame
	view.queue_free()
