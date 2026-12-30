extends "res://tests/creatures_test.gd"
## Mode Duo : équipes, départs, alliés intouchables, fin et rang par équipe, allié bot
## (suivre, maisons, aider, ne pas tirer à travers le meneur, donner un soin, brume,
## butin) et ce que le client sait de son allié.
## godot --headless --path . -s tests/team_test.gd -- --seed=1

const MatchSim := preload("res://src/game/match_sim.gd")
const Tracks := preload("res://src/game/tracks.gd")
const Teamwork := preload("res://src/bots/teamwork.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")

var _gap_max := 0.0 ## plus grand écart de l'allié pendant une marche


func _tests() -> void:
	_test_teams()
	_test_no_friendly_fire()
	_test_team_ranks()
	_test_all_die()
	_test_follow()
	_test_house()
	_test_assist()
	_test_line_of_fire()
	_test_gift()
	_test_loot()
	_test_mist()
	_test_leader()
	_test_network()
	_test_allied_marks()
	_test_no_twin_loot()
	_test_formation()
	_test_ping()


## En équipe de 8 : après une marche, les alliés ne sont pas entassés sur le meneur.
func _test_formation() -> void:
	_server = MatchServer.new()
	_server.start(_data, 1, 1, "eight")
	var sim := _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	sim.chests.list.clear()
	for f in sim.fighters:
		f.alive = f.id <= 8
	sim.alive_count = 40
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	if _place == Vector2.INF:
		_place = _find_place()
	for f in sim.fighters.slice(0, 8):
		_put(f, Vector2(f.id - 1, 0.0))
	_run_for(12.0)
	var closest := INF
	var farthest := 0.0
	for i in 8:
		var a: Fighter = sim.fighters[i]
		farthest = maxf(farthest, _gap(a, sim.fighters[0]))
		for j in range(i + 1, 8):
			closest = minf(closest, _gap(a, sim.fighters[j]))
	print("  formation à 8 : plus proches %.1f m, plus loin %.1f m" % [closest, farthest])
	_check(closest >= 1.6 and farthest <= 12.0, "formation : %.1f m, %.1f m" % [closest, farthest])


## Repère : l'hôte borne et limite, seule l'équipe le reçoit, le bot allié s'y rend.
func _test_ping() -> void:
	var all := _duo(4)
	var sim := _server.sim
	var goal := _at(_place + Vector2(25.0, 0.0))
	_server.receive(1, {"k": "ping", "pos": Vector3(NAN, 0, 0)})
	_server.receive(1, {"k": "ping", "pos": goal + Vector3(PingRules.RANGE * 2.0, 0, 0)})
	_check(sim.pings.of_team(sim, 0).is_empty(), "repère impossible accepté")
	_server.receive(1, {"k": "ping", "pos": goal})
	_server.receive(1, {"k": "ping", "pos": goal + Vector3(3, 0, 0)})
	var marks := sim.pings.of_team(sim, 0)
	_check(marks.size() == 1 and _flat(marks[0].pos).distance_to(_flat(goal)) < 0.1,
			"repère ou fréquence : %s" % [marks])
	_check(_server._snapshot(all[0]).pings.size() == 1 and _server._snapshot(all[2]).pings.is_empty(),
			"le repère ne va pas à la seule équipe")
	_run_for(8.0)
	_check(_flat(all[1].pos).distance_to(_flat(goal)) < 8.0,
			"l'allié reste à %.1f m du repère" % _flat(all[1].pos).distance_to(_flat(goal)))
	_run_for(PingRules.SECONDS)
	_check(sim.pings.of_team(sim, 0).is_empty(), "le repère ne s'efface pas")


## Lieux isolés : les objets au hasard sont tirés sans remise.
func _test_no_twin_loot() -> void:
	for match_seed in range(1, 7):
		var sim := MatchSim.new()
		sim.setup(_data, match_seed, 0)
		for place in _data.places:
			var loot: Dictionary = PlaceCatalog.PLACES[place.kind].loot
			if int(loot.random) > loot.items.size():
				continue
			var found: Array = sim.loot_near(Vector3(place.pos.x, 0, place.pos.y), 14.0).map(
					func(l: Dictionary) -> Array: return [l.kind, l.item])
			for thing: Array in loot.items:
				var fixed: int = loot.each.filter(func(t: Array) -> bool:
						return t[0] == thing[0] and t[1] == thing[1]).size()
				_check(found.count([thing[0], thing[1]]) <= fixed + 1,
						"%s : %d fois %s" % [place.kind, found.count([thing[0], thing[1]]), thing])


## Une partie en duo où seuls les « alive » premiers combattants sont debout, sans
## créature, au milieu du terrain dégagé. 1 est le joueur, 2 son allié.
func _duo(alive := 4, humans := 1, exact := false) -> Array[Fighter]:
	_server = MatchServer.new()
	_server.start(_data, 1, humans, "duo")
	var sim := _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	sim.chests.list.clear()
	for f in sim.fighters:
		f.alive = f.id <= alive
	# Sauf pour les rangs, le compteur reste haut : portes fermées, comme en début de partie.
	sim.alive_count = alive if exact else 40
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	if _place == Vector2.INF:
		_place = _find_place()
	for f in sim.fighters:
		if f.id <= alive:
			_put(f, Vector2(200.0 + f.id * 3.0, 200.0))
	_put(sim.fighters[0], Vector2.ZERO)
	_put(sim.fighters[1], Vector2(2.0, 0.0))
	return sim.fighters


func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


func _gap(a: Fighter, b: Fighter) -> float:
	return _flat(a.pos).distance_to(_flat(b.pos))


func _test_teams() -> void:
	var solo := MatchSim.new()
	solo.setup(_data, 5, 2)
	var sim := MatchSim.new()
	sim.setup(_data, 5, 2, "duo")
	_check(solo.team_size == 1 and solo.teams_alive() == 50, "solo : %d équipes" % solo.teams_alive())
	_check(sim.teams_alive() == 25, "duo : %d équipes" % sim.teams_alive())
	_check(Fighter.allied(sim.fighters[0], sim.fighters[1]), "les deux humains ne sont pas alliés")
	_check(not Fighter.allied(solo.fighters[0], solo.fighters[1]), "des alliés en solo")
	_check(not Fighter.allied(sim.fighters[1], sim.fighters[2]), "deux équipes alliées")
	var spots := {}
	for team in 25:
		var mates := sim.members(team)
		_check(mates.size() == 2 and _gap(mates[0], mates[1]) < 7.0,
				"équipe %d : départ à %.1f m" % [team, _gap(mates[0], mates[1])])
		_check(sim.ground.is_free(mates[1].pos.x, mates[1].pos.z), "équipe %d : départ bouché" % team)
		_check(_data.height_at(mates[1].pos.x, mates[1].pos.z) > -1.0, "équipe %d : départ à la mer" % team)
		spots[_flat(mates[0].pos)] = true
	_check(spots.size() == 25, "équipes au même départ")
	_check(solo.loot.size() == sim.loot.size(), "le mode change le butin")


func _test_no_friendly_fire() -> void:
	# Mêlée : l'allié devant, l'ennemi juste derrière.
	var all := _duo(4, 4)
	var sim := _server.sim
	_put(all[1], Vector2(1.0, 0))
	_put(all[2], Vector2(1.8, 0.0))
	all[0].weapons = ["sword", ""]
	all[0].intent.aim = Vector3.RIGHT
	all[0].intent.attack = true
	sim.step()
	all[0].intent.attack = false
	_run_for(0.5)
	_check(all[1].hp == Rules.MAX_HP, "un coup blesse l'allié")
	_check(all[2].hp < Rules.MAX_HP, "le coup s'arrête sur l'allié")
	# Flèche : elle traverse l'allié.
	all = _duo(4, 4)
	sim = _server.sim
	_put(all[1], Vector2(5.0, 0))
	_put(all[2], Vector2(10.0, 0.0))
	all[0].weapons = ["crossbow", ""]
	all[0].arrows = 5
	all[0].intent.aim = Vector3.RIGHT
	all[0].intent.attack = true
	sim.step()
	all[0].intent.attack = false
	_run_for(1.0)
	_check(all[1].hp == Rules.MAX_HP, "une flèche blesse l'allié")
	_check(all[2].hp < Rules.MAX_HP, "la flèche ne traverse pas l'allié")
	# Charge : ni l'allié ni sa monture.
	all = _duo(4, 4)
	sim = _server.sim
	var horse := _spawn("pony", Vector2(1.5, 0))
	all[1].pos = horse.pos
	all[1].mount = horse
	all[1].lift = 1.0
	horse.rider = all[1].id
	var hp: float = horse.hp
	all[0].weapons = ["spear", ""]
	all[0].intent.aim = Vector3.RIGHT
	all[0].intent.attack = true
	sim.step()
	all[0].intent.attack = false
	_run_for(0.6)
	_check(all[1].hp == Rules.MAX_HP and horse.hp == hp, "l'allié à cheval ou sa monture sont blessés")


## Tue ces combattants au même tic, par la brume.
func _kill(ids: Array) -> Array[Dictionary]:
	var sim := _server.sim
	sim.mist = {"radius": 0.0, "damage": 1000.0}
	sim._damage.clear()
	var before := {}
	for f in sim.fighters:
		before[f.id] = f.hp
	sim.events.clear()
	for id: int in ids:
		sim._damage.append({"to": sim.fighters[id - 1], "by": 0, "amount": 500.0, "cause": "mist"})
	sim._resolve(before)
	return sim.events


func _test_team_ranks() -> void:
	var all := _duo(6, 1, true)
	var sim := _server.sim
	var events := _kill([1])
	_check(all[0].rank == 0 and sim.winner_id == 0 and sim.teams_alive() == 3,
			"mort seul : rang %d, %d équipes" % [all[0].rank, sim.teams_alive()])
	_kill([2])
	_check(all[0].rank == 3 and all[1].rank == 3 and sim.teams_alive() == 2,
			"équipe tombée : rangs %d et %d" % [all[0].rank, all[1].rank])
	_kill([3])
	_check(all[2].rank == 0 and sim.winner_id == 0, "partie finie avec deux duos debout")
	events = _kill([5, 6])
	_check(sim.winner_team == 1 and sim.winner_id == 4, "gagnants : %d / %d" % [sim.winner_team, sim.winner_id])
	_check(all[2].rank == 1 and all[3].rank == 1, "le mort du duo gagnant n'a pas gagné")
	_check(all[4].rank == 2 and all[5].rank == 2, "deuxièmes : %d, %d" % [all[4].rank, all[5].rank])
	_check(events.any(func(e: Dictionary) -> bool: return e.t == "over" and e.team == 1), "fin non annoncée")


func _test_all_die() -> void:
	var all := _duo(4, 1, true)
	var sim := _server.sim
	_kill([1, 2, 3, 4])
	var alive := all.filter(func(f: Fighter) -> bool: return f.alive)
	_check(alive.size() == 1 and sim.alive_count == 1 and sim.teams_alive() == 1
			and alive[0].id == sim.winner_id, "tous morts : %d debout" % alive.size())
	for f in all.slice(0, 4):
		_check(f.rank == (1 if f.team == sim.winner_team else 2), "tous morts : rang %d de %d" % [f.rank, f.id])


# --- Allié bot --------------------------------------------------------------

## Le joueur fictif court le long du champ vers « goal » en proposant sa position,
## comme un vrai client. Rend la distance parcourue.
func _march(goal: Vector2, metres: float, run := true) -> float:
	var sim := _server.sim
	var f := sim.fighters[0]
	var mate := sim.fighters[1]
	var next := _server.nav.field_to(goal)
	var done := 0.0
	var target := Vector2.INF
	for k in 4000:
		var here := _flat(f.pos)
		var cell := _data.index_at(here.x, here.y)
		if done >= metres or here.distance_to(goal) < 2.0:
			break
		# En biais, on peut frôler une case qu'un tronc isole du champ : on garde alors le cap.
		if next[cell] >= 0:
			target = _data.cell_pos(next[cell])
		elif target == Vector2.INF:
			break
		var speed := Rules.RUN_SPEED if run else Rules.WALK_SPEED
		var dir := here.direction_to(target)
		var to := here + dir * minf(speed * Rules.TICK, here.distance_to(target))
		if not sim.ground.is_free(to.x, to.y):
			to = target
		var move := Vector3(dir.x, 0, dir.y)
		_server.receive(1, {"k": "move", "dir": move, "run": run, "aim": move, "attack": false,
				"pos": _at(to)})
		_server.tick()
		done += here.distance_to(_flat(f.pos))
		_gap_max = maxf(_gap_max, _gap(f, mate))
	return done


func _test_follow() -> void:
	var all := _duo(2)
	var sim := _server.sim
	_gap_max = 0.0
	var goal := Vector2.ZERO
	for spot in _data.gate_fronts():
		if spot.distance_to(_place) > goal.distance_to(_place) or goal == Vector2.ZERO:
			goal = spot
	var walked := _march(goal, 400.0)
	_check(walked >= 300.0, "le joueur fictif n'a marché que %.0f m" % walked)
	_check(_gap_max < 25.0, "allié distancé : %.1f m au plus" % _gap_max)
	_run_for(6.0)
	var gap := _gap(all[0], all[1])
	_check(gap >= 1.5 and gap <= 12.0, "allié à %.1f m à l'arrêt" % gap)
	print("  suivre : %.0f m marchés, écart maximal %.1f m, %.1f m à l'arrêt" % [walked, _gap_max, gap])
	var still := all[1].pos
	_run_for(3.0)
	_check(all[1].pos.distance_to(still) < 0.5, "l'allié tourne autour du joueur arrêté")
	# Accroupi, l'allié l'imite ; debout, il se relève.
	for down: bool in [true, false]:
		for k in 40:
			_server.receive(1, {"k": "move", "dir": Vector3.ZERO, "run": false, "aim": Vector3.RIGHT,
					"attack": false, "pos": all[0].pos, "crouch": down})
			_server.tick()
		_check(all[0].crouched == down and all[1].crouched == down, "accroupi : joueur %s, allié %s" % [
				all[0].crouched, all[1].crouched])
	_check(sim.refused.is_empty(), "position du joueur refusée")


func _test_house() -> void:
	var tried := 0
	var entered := 0
	var used := {}
	for k in 8:
		var all := _duo(2)
		var sim := _server.sim
		var home: Dictionary = {}
		# Les plus grandes : dans une petite maison, l'allié est déjà à portée devant la porte.
		var homes: Array = sim.ground.homes.list.duplicate()
		homes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
				return a.half.x * a.half.y > b.half.x * b.half.y or (a.half.x * a.half.y == b.half.x * b.half.y and a.id < b.id))
		for h: Dictionary in homes:
			if h.village >= 0 and not used.has(h.id) \
					and not _server.nav.path(h.outside + (h.outside - h.inside) * 3.0, h.outside).is_empty():
				home = h
				break
		if home.is_empty():
			break
		used[home.id] = true
		tried += 1
		var door: Vector2 = home.outside
		var start: Vector2 = door + (door - (home.inside as Vector2)).normalized() * 6.0
		all[0].pos = _at(start)
		all[1].pos = _at(start + (start - door).normalized() * 2.0)
		# Le joueur passe la porte et va au milieu de la pièce.
		var way := [door, home.inside, (home.inside as Vector2).lerp(NavGrid.home_middle(home), 0.7)]
		for point: Vector2 in way:
			for step in 100:
				var here := _flat(all[0].pos)
				if here.distance_to(point) < 0.15:
					break
				var to := here.move_toward(point, Rules.WALK_SPEED * Rules.TICK)
				var move := Vector3(point.x - here.x, 0, point.y - here.y).normalized()
				_server.receive(1, {"k": "move", "dir": move, "run": false, "aim": move, "attack": false,
						"pos": _at(to)})
				_server.tick()
		_run_for(8.0)
		var inside: bool = sim.ground.homes.at(all[1].pos.x, all[1].pos.z).get("id", -1) == home.id
		entered += int(inside)
		var gap := _gap(all[0], all[1])
		_check(gap < 9.0, "maison %d : allié à %.1f m (dedans : %s)" % [home.id, gap, inside])
		_check(inside or _flat(all[1].pos).distance_to(door) > 0.9, "maison %d : allié dans la porte" % home.id)
	_check(tried >= 6 and entered >= tried - 2, "entré %d fois sur %d" % [entered, tried])
	print("  maisons : entré %d fois sur %d" % [entered, tried])


func _hurt_by(events: Array[Dictionary], id: int, by: int) -> int:
	return events.filter(func(e: Dictionary) -> bool: return e.t == "hurt" and e.id == id and e.by == by).size()


func _test_assist() -> void:
	for who: String in ["personne", "frappe le meneur", "frappé par le meneur"]:
		var all := _duo(3)
		var sim := _server.sim
		var foe := all[2]
		foe.human = true # sans cerveau : il ne fait rien de lui-même
		foe.hp = 1000.0
		all[0].hp = 1000.0
		all[1].weapons = ["sword", ""]
		# À 23 m, mais jamais dans un buisson : il y serait caché et l'allié n'aurait rien à voir.
		var far := Vector2(-23.0, 0)
		for k in 8:
			far = Vector2(-23.0, 0).rotated(k * TAU / 32.0)
			if not sim.ground.in_bush(_at(_place + far)):
				break
		_put(foe, far)
		_put(all[1], Vector2(3.0, 0))
		_run_for(0.2) # les cerveaux existent avant le coup
		if who != "personne":
			var event := {"t": "hurt", "id": 1, "by": 3} if who == "frappe le meneur" \
					else {"t": "hurt", "id": 3, "by": 1}
			sim.events.append(event)
		var events := _run_for(7.0)
		var hits := _hurt_by(events, 3, 2)
		if who == "personne":
			_check(hits == 0, "l'allié attaque un passant à 23 m du meneur")
		else:
			_check(hits > 0, "l'allié n'aide pas contre qui %s (à %.1f m)" % [who, _gap(all[1], foe)])
	# Un vrai coup, sans rien souffler à la main.
	var all := _duo(3)
	var sim := _server.sim
	var foe := all[2]
	foe.human = true
	foe.hp = 1000.0
	all[0].hp = 1000.0
	foe.weapons = ["spear", ""]
	all[1].weapons = ["axe", ""]
	_put(foe, Vector2(-2.5, 0))
	_put(all[1], Vector2(12.0, 0))
	foe.intent.aim = Vector3.RIGHT
	foe.intent.attack = true
	sim.step()
	foe.intent.attack = false
	var events := _run_for(8.0)
	_check(_hurt_by(events, 3, 2) > 0, "l'allié ne vient pas quand on frappe le meneur")
	# Trop loin du meneur, il ne poursuit pas.
	all = _duo(3)
	_put(all[2], Vector2(60.0, 0))
	all[2].human = true
	all[1].weapons = ["sword", ""]
	_server.sim.events.append({"t": "hurt", "id": 1, "by": 3})
	_run_for(5.0)
	_check(_gap(all[0], all[1]) < 12.0, "l'allié poursuit à %.1f m du meneur" % _gap(all[0], all[1]))


func _test_line_of_fire() -> void:
	var all := _duo(3)
	var sim := _server.sim
	var foe := all[2]
	foe.human = true
	foe.hp = 100000.0
	all[1].weapons = ["bow", ""]
	all[1].arrows = 40
	_put(all[1], Vector2(-9.0, 0))
	_put(foe, Vector2(9.0, 0))
	var team := Teamwork.new()
	_check(team.blocks_shot(sim, all[1], foe.pos), "le meneur sur la ligne n'est pas vu")
	_put(all[0], Vector2(0, 4.0))
	_check(not team.blocks_shot(sim, all[1], foe.pos), "ligne dégagée jugée bouchée")
	_put(all[0], Vector2.ZERO)
	var shots := 0
	var through := 0
	for k in 300:
		sim.events.append({"t": "hurt", "id": 1, "by": 3})
		# Le bot ne doit pas avoir besoin de l'événement précédent pour tenir sa cible.
		_server.tick()
		for e in sim.events:
			if e.t == "arrow" and e.by == 2:
				shots += 1
				var near := Geometry2D.get_closest_point_to_segment(_flat(all[0].pos), _flat(e.from), _flat(foe.pos))
				through += int(near.distance_to(_flat(all[0].pos)) < 0.9)
	_check(shots > 0, "l'allié archer ne tire jamais")
	_check(through == 0, "%d tir(s) sur %d à travers le meneur" % [through, shots])


func _test_gift() -> void:
	var all := _duo(2)
	var sim := _server.sim
	all[0].hp = 30.0
	all[1].supplies = {"bandage": 2, "food": 1}
	_put(all[1], Vector2(8.0, 0))
	_run_for(5.0)
	# Le meneur, à portée, le ramasse en passant.
	_check(all[0].supplies.get("bandage", 0) == 1 and all[1].supplies.bandage == 1,
			"bandage pas donné : meneur %s, allié %s" % [all[0].supplies, all[1].supplies])
	_run_for(8.0)
	_check(all[1].supplies.bandage == 1 and all[1].supplies.food == 1, "dons trop rapprochés : %s" % all[1].supplies)
	# Un soin posé près du meneur humain n'est pas pris en passant par son allié bot.
	var near := sim.add_loot("food", "", 1, all[1].pos + Vector3(0.5, 0, 0))
	all[0].human = true
	var back := all[0].pos
	all[0].pos = all[1].pos + Vector3(4.0, 0, 0)
	sim.step()
	_check(sim.loot.has(near), "l'allié prend le soin posé près du meneur")
	sim.remove_loot(near)
	all[0].pos = back
	all[0].supplies = {} # son bandage servi, il peut en recevoir un autre
	all[0].hp = 30.0
	_run_for(Teamwork.GIFT_PAUSE)
	_check(all[1].supplies.food + all[1].supplies.bandage == 1, "pas de second don : %s" % all[1].supplies)


func _test_loot() -> void:
	# [objet, distance au meneur, à un village, pris par l'allié]
	# L'allié vole dans certains villages seulement : un de chaque sorte.
	var mates := _duo(2)
	var probe := Teamwork.new()
	probe.update(_server.sim, mates[1])
	var honest: int = range(200).filter(func(v: int) -> bool: return not probe._steals(v))[0]
	var thief: int = range(200).filter(func(v: int) -> bool: return probe._steals(v))[0]
	for case: Array in [["sword", 3.0, -1, false], ["sword", 9.0, -1, true], ["sword", 9.0, honest, false],
			["sword", 9.0, thief, true], ["sword", 22.0, -1, false]]:
		var all := _duo(2)
		var sim := _server.sim
		var at: float = case[1]
		sim.add_loot("weapon", case[0], 0, _at(_place + Vector2(at, 0)), case[2])
		_put(all[1], Vector2(3.0, 2.0))
		_run_for(6.0)
		_check((case[0] in all[1].weapons) == case[3], "butin %s : pris = %s" % [case, case[0] in all[1].weapons])
	# Meneur au pas ou à l'arrêt, l'allié va chercher plus loin qu'auprès d'un meneur bot.
	var far := _duo(2)
	_server.sim.add_loot("weapon", "sword", 0, _at(_place + Vector2(18.0, 0)))
	_put(far[1], Vector2(3.0, 2.0))
	_run_for(8.0)
	_check("sword" in far[1].weapons, "arme à 18 m non ramassée")
	_test_theft()


## Selon le village, un allié vole ou non ; ni jamais, ni toujours.
func _test_theft() -> void:
	var all := _duo(2)
	var team := Teamwork.new()
	team.update(_server.sim, all[1])
	var bold := 0
	for village in 200:
		bold += int(team._steals(village))
	_check(bold > 40 and bold < 100, "part de villages volés : %d sur 200" % bold)


func _test_mist() -> void:
	var all := _duo(2)
	var sim := _server.sim
	sim.tick = roundi(1000.0 / Rules.TICK)
	sim.time = 1000.0
	var radius: float = Rules.mist_at(1000.0, -1.0).radius
	var out := _place.normalized() * (radius + 40.0)
	# Au sommet d'une montagne entourée d'à-pics, aucun chemin ne mène au centre : on part d'une
	# case reliée au reste de l'île, ici ou un peu plus loin sur le même cercle.
	var start := -1
	for k in 16:
		start = _server.nav.nearest_walkable(out.rotated(k * TAU / 16.0), _server.nav.gate_field())
		if start >= 0:
			break
	var walk := _data.cell_pos(maxi(start, 0))
	_check(start >= 0 and walk.length() > radius + 10.0, "pas de point dans la brume")
	all[0].pos = _at(walk)
	all[1].pos = _at(walk + Vector2(1.5, 0))
	all[0].hp = 100000.0
	var before := _flat(all[1].pos).length()
	_run_for(12.0)
	var after := _flat(all[1].pos).length()
	_check(after < before - 30.0, "l'allié reste dans la brume : %.0f puis %.0f (bord %.0f)" % [before, after, radius])
	# Meneur à l'abri : l'allié reste avec lui, même près du bord.
	all = _duo(2)
	sim = _server.sim
	sim.tick = roundi(1000.0 / Rules.TICK)
	sim.time = 1000.0
	walk = _data.cell_pos(_server.nav.nearest_walkable(_place.normalized() * (radius - 22.0)))
	all[0].pos = _at(walk)
	all[1].pos = _at(walk + Vector2(1.5, 0))
	_run_for(6.0)
	_check(_gap(all[0], all[1]) < 12.0, "près du bord, l'allié abandonne le meneur (%.1f m)" % _gap(all[0], all[1]))


func _test_leader() -> void:
	var all := _duo(4)
	var sim := _server.sim
	_check(Teamwork.leader_of(sim, all[1]) == all[0], "le joueur ne mène pas")
	_check(Teamwork.leader_of(sim, all[3]) == all[2], "duo de bots sans meneur")
	_run_for(0.5)
	var brain: BotBrain = _server.bots.brains[2]
	_check(brain.team.leader == all[0], "l'allié ignore son meneur")
	_kill([1])
	sim.mist = Rules.mist_at(sim.time, -1.0)
	_run_for(1.0)
	_check(brain.team.leader == null and brain.mode != BotBrain.Mode.FOLLOW, "meneur mort toujours suivi")


# --- Réseau -----------------------------------------------------------------

func _test_network() -> void:
	var all := _duo(4, 1, true)
	_put(all[1], Vector2(600.0, 0))
	all[1].hp = 42.0
	all[1].weapons = ["axe", "bow"]
	var client := MatchClient.new()
	client.my_id = 1
	client.mode = "duo"
	var snap: Dictionary = _server._snapshot(all[0])
	client._read(bytes_to_var(var_to_bytes(snap)))
	_check(client.teams == 2 and client.allies.has(2) and client.allies.size() == 1, "allié absent : %s" % [client.allies.keys()])
	if client.allies.has(2):
		var mate: Dictionary = client.allies[2]
		_check(mate.hp == 42.0 and mate.alive and mate.weapons == ["axe", "bow"]
				and mate.pos.distance_to(all[1].pos) < 0.01, "état de l'allié : %s" % mate)
	_check(client.is_ally(2) and not client.is_ally(3) and not client.is_ally(1), "alliés mal reconnus")
	_check(not client.bodies().has(all[1].pos), "l'allié bloque le joueur")
	_server.start(_data, 1, 1, "duo")
	var welcome: Dictionary = _server.take_messages(1)[0]
	_check(welcome.k == "welcome" and welcome.mode == "duo", "mode absent de l'accueil")
	# Joueur mort : la vue suit l'allié, loin du corps.
	all = _duo(4, 1, true)
	_put(all[1], Vector2(600.0, 0))
	_put(all[2], Vector2(602.0, 0))
	_kill([1])
	snap = _server._snapshot(all[0])
	_check(snap.fighters.any(func(o: Dictionary) -> bool: return o.id == 3),
			"joueur mort : les voisins de l'allié manquent")
	_check(snap.allies.size() == 1 and not snap.me.alive and snap.me.rank == 0, "mort dont l'allié se bat")


## Traces et couronne : celles de l'allié ne se confondent pas avec celles d'un adversaire.
func _test_allied_marks() -> void:
	var all := _duo(4)
	var sim := _server.sim
	sim.tracks.add("foot", _at(_flat(all[0].pos) + Vector2(4, 0)), 1.0, 2)
	sim.tracks.add("foot", _at(_flat(all[0].pos) + Vector2(5, 0)), 1.0, 3)
	var sent := Tracks.new_sent()
	var found: Dictionary = sim.tracks.message(all[0].pos, sim.team_ids(all[0]), sent)
	_check(found.at.size() == 1, "traces de l'allié envoyées : %d" % found.at.size())
	all[2].pos = _at(_flat(all[0].pos) + Vector2(13.3, 0))
	sim.crown.give(sim, [2, 3])
	var marks := sim.crown.marks(sim, 1, all[0].pos)
	_check(marks.size() == 1 and marks[0].id == 3 and marks[0].pos == all[2].pos, "repères : %s" % [marks])
