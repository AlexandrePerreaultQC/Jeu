extends SceneTree
## La salle du trône : porte et murs, garnison qui attend, combat (difficulté mesurée avec les
## joueurs simulés de boss_duel.gd), butin, bots, retrait devant la brume, affichage et fin.
## godot --headless --path . -s tests/boss_test.gd -- --seed=1

const SHOW_SECONDS := 150.0  ## par phase : le tirage (quatorze attaques) doit pouvoir toutes les montrer
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const Riding := preload("res://src/game/riding.gd")
const Duel := preload("res://tests/boss_duel.gd")

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _seed := 1
var _data: IslandData
var _server: MatchServer


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.substr(7).to_int()
	_data = IslandGenerator.generate(_seed)
	_test_placement()
	_test_hall()
	_test_outside()
	_test_entry()
	_test_peeking()
	_test_attacks()
	_test_difficulty()
	_test_blade()
	_test_fall()
	_test_bots()
	_test_bot_thresholds()
	_test_stay()
	_test_views()
	_test_ending()
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, message])


func _garrison() -> Array[Creature]:
	var out: Array[Creature] = []
	for c in _server.sim.population.list:
		if c.stats.has("domain"):
			out.append(c)
	return out


func _lord() -> Creature:
	return _garrison().filter(func(c: Creature) -> bool: return c.kind == "lord")[0]


## Deux combattants debout ; le second, humain et immobile, loin de tout.
func _arena(open := true) -> Fighter:
	_server = MatchServer.new()
	_server.start(_data, 1, 2)
	var sim := _server.sim
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.alive_count = 2
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	sim.fighters[1].hp = 1e9 # qu'aucune bête ne finisse la partie
	_put(sim.fighters[1], Vector2(400, 0))
	if open:
		sim.gate_time = sim.time
		sim.ground.gates_open = true
	return sim.fighters[0]


func _put(f: Fighter, p: Vector2) -> void:
	f.pos = Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)


func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


func _run_for(seconds: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for k in roundi(seconds / Rules.TICK):
		_server.tick()
		events.append_array(_server.sim.events)
	return events


func _test_placement() -> void:
	_server = MatchServer.new()
	_server.start(_data, 1, 1)
	var crew := _garrison()
	_check(crew.size() == Catalog.CASTLE.crew.size(), "%d défenseurs" % crew.size())
	_check(crew.filter(func(c: Creature) -> bool: return c.kind == "lord").size() == 1, "pas un seul seigneur")
	for c in crew:
		_check(ThroneHall.inside(c.pos.x, c.pos.z, 1.0), "%s hors de la salle : %s" % [c.kind, c.pos])
		_check(_server.sim.ground.is_free(c.pos.x, c.pos.z), "%s dans un obstacle" % c.kind)
		_check(c.span_ticks == 0, "%s éveillé alors que personne n'approche" % c.kind)
	var from := _lord().pos
	for k in 200:
		_server.tick()
	_check(_lord().pos == from, "le seigneur bouge portes fermées, loin de tous")
	var inside := _server.sim.loot.values().filter(func(i: Dictionary) -> bool:
			return ThroneHall.inside(i.pos.x, i.pos.z))
	_check(inside.size() == int(Rules.LOOT[4].count), "%d objets dans la salle" % inside.size())


## Close, rien n'y entre ; ouverte, on passe par la porte et par elle seule.
func _test_hall() -> void:
	for open: bool in [false, true]:
		_arena(open)
		var ground := _server.sim.ground
		var nav := NavGrid.new()
		nav.setup(_data)
		if open:
			nav.open_gates()
		var y := _data.castle_y
		var porch := ThroneHall.porch()
		var door := Vector2(0, ThroneHall.HALF + 2.0)
		var here := Vector3(porch.x, y, porch.y)
		var through := true
		while here.z > 10.0:
			var next := here + Vector3(0, 0, -0.4)
			through = through and ground.can_move(here, next)
			here = next
		_check(through == open, "porte %s : on %s" % ["ouverte" if open else "close",
				"ne passe pas" if open else "passe"])
		_check(ground.line_clear(Vector3(0, y + 1, porch.y), Vector3(0, y + 1, 10)) == open,
				"la porte close n'arrête pas la vue")
		_check(not ground.line_clear(Vector3(10, y + 1, porch.y), Vector3(10, y + 1, 10)),
				"on voit à travers le mur")
		_check(not ground.is_free(door.x + 8.0, door.y), "le mur est creux")
		var field := nav.field_to(Vector2.ZERO)
		var start := nav.data.index_at(porch.x, porch.y)
		_check((field[start] >= 0) == open, "chemin vers le trône, porte %s" % open)
		_check(not nav.straight_clear(Vector2(12, 30), Vector2(12, 12)), "les bots traversent le mur")


## De dehors, rien : ni attaque, ni blessure, ni sortie, ni poursuite.
func _test_outside() -> void:
	var f := _arena()
	var lord := _lord()
	f.hp = 10000.0
	_put(f, Vector2(0, ThroneHall.HALF + 2.0)) # dans la porte
	_run_for(5.0)
	_check(f.hp == 10000.0 and lord.foe == 0, "attaque qui n'est pas entré")
	lord.hp = 300.0
	_server.sim._damage.clear()
	for c in _garrison():
		_server.sim._hit(c, f.id, 50.0, "sword", Vector2(0, 1))
		var hit: Dictionary = _server.sim._hits[-1]
		_check(hit.damage == 0.0, "%s blessé de dehors" % c.kind)
	_server.sim._hits.clear()
	_put(f, Vector2(0, 10))
	_run_for(3.0)
	_check(lord.foe == f.id, "le seigneur n'attaque pas qui entre")
	_put(f, ThroneHall.porch())
	var out := false
	for k in roundi(12.0 / Rules.TICK):
		_server.tick()
		for c in _garrison():
			out = out or not ThroneHall.inside(c.pos.x, c.pos.z)
	_check(not out, "la garnison sort de la salle")
	_check(lord.foe == 0 and lord.hp == float(lord.stats.hp), "salle vidée : il ne se remet pas (%.0f)" % lord.hp)


## Le seuil ne protège pas l'attaquant : il faut être nettement entré au départ du coup et à
## l'impact, la garnison garde sa cible dans l'embrasure et se soigne quand il recule.
func _test_entry() -> void:
	var f := _arena()
	var lord := _lord()
	var depth: float = lord.stats.entry
	_check(depth >= 3.0 and depth <= 4.0, "profondeur d'entrée : %.1f m" % depth)
	var deep := Vector3(0, f.pos.y, ThroneHall.HALF - depth - 0.2)
	var near := Vector3(0, f.pos.y, ThroneHall.HALF - depth + 0.2)
	_put(f, Vector2(deep.x, deep.z))
	for shot: Array in [[deep, deep, true], [near, near, false], [near, deep, false], [deep, near, false]]:
		f.pos = shot[0]
		_server.sim._hits.clear()
		_server.sim._hit(lord, f.id, 50.0, "crossbow", Vector2(0, 1), false, shot[1])
		var hit: Dictionary = _server.sim._hits[-1]
		_check((hit.damage > 0.0) == shot[2], "coup parti de %s, porté depuis %s : %.0f" % [
				shot[1], shot[0], hit.damage])
	_server.sim._hits.clear()
	f.hp = 1e9
	_put(f, Vector2(0, 10))
	_run_for(2.0)
	_put(f, Vector2(0, ThroneHall.HALF + 1.0))
	lord.hp = 200.0
	_run_for(1.0)
	_check(lord.foe == f.id, "il lâche qui recule dans l'embrasure")
	_run_for(8.0)
	_check(lord.hp == float(lord.stats.hp), "il ne se soigne pas quand on recule : %.0f" % lord.hp)
	for c in _garrison():
		_check(ThroneHall.inside(c.pos.x, c.pos.z), "%s passe la porte" % c.kind)
	# La porte close ne laisse aucune fente, ni à ses bords ni aux coins de la salle.
	_arena(false)
	var y := _data.castle_y + 1.0
	for x: float in [ThroneHall.DOOR_HALF + 0.3, -ThroneHall.DOOR_HALF - 0.3]:
		_check(_server.sim.ground.wall_between(Vector3(x, y, ThroneHall.OUTER + 1.0),
				Vector3(x, y, ThroneHall.HALF - 1.0)), "fente au bord de la porte close, x = %.1f" % x)
	for side: float in [1.0, -1.0]:
		var z := side * (ThroneHall.HALF - 0.1)
		_check(_server.sim.ground.wall_between(Vector3(ThroneHall.OUTER + 1.0, y, z),
				Vector3(0, y, z)), "fente au coin de la salle, z = %.1f" % z)


## Le va-et-vient au seuil, à l'arbalète, à la lance et à l'épée : on n'use pas le seigneur.
func _test_peeking() -> void:
	var depth: float = Catalog.KINDS.lord.entry
	for weapon: String in ["crossbow", "spear", "sword"]:
		for way: Array in [[ThroneHall.HALF - 0.4, ThroneHall.HALF + 0.4],
				[ThroneHall.HALF - depth - 0.6, ThroneHall.HALF + 0.4],
				[ThroneHall.HALF - depth - 0.6, ThroneHall.OUTER + 0.8]]:
			# Trois essais : le nombre de coups d'un seul dépend trop du hasard de la partie.
			var hits := 0
			for n in 3:
				var result := Duel.peek(Duel.arena(_data, _seed + n), weapon, way[0], way[1], false, 60.0)
				_check(not result.won and result.lowest > 0.7,
						"va-et-vient %s %s : %s" % [weapon, way, result])
				hits += result.hits
			# Sans coup porté, l'essai ne prouverait rien.
			if way[0] < ThroneHall.HALF - depth:
				_check(hits > 0, "va-et-vient %s %s : aucun coup porté" % [weapon, way])


## Tout est annoncé, assez longtemps ; il rattrape qui recule, punit qui reste collé et
## enrage à mi-vie.
func _test_attacks() -> void:
	var f := _arena()
	var lord := _lord()
	f.hp = 1e9
	_put(f, _flat(lord.pos) + Vector2(0, 2))
	var moves := {}
	var shortest := 99.0
	for phase in 2:
		for k in roundi(SHOW_SECONDS / Rules.TICK):
			if k % 160 == 80: # il s'éloigne d'un coup : bond ou charge
				_put(f, Vector2(-14 if lord.pos.x > 0 else 14, 14 if lord.pos.z < 0 else -14))
			elif k % 160 == 0:
				_put(f, _flat(lord.pos) + Vector2(0, -2 if lord.pos.z > 0 else 2))
			_server.tick()
			for e: Dictionary in _server.sim.events:
				if e.t == "warn" and e.id == lord.id:
					moves[e.move] = true
					shortest = minf(shortest, e.seconds)
		if phase == 0:
			_check(is_equal_approx(lord.pace, float(lord.stats.pace)), "enragé trop tôt")
			lord.hp = float(lord.stats.hp) * 0.4
	for move: String in lord.stats.moves:
		_check(moves.has(move), "%s jamais lancé : %s" % [move, moves.keys()])
	_check(shortest >= 0.4, "annonce trop courte : %.2f s" % shortest)
	_check(lord.pace > float(lord.stats.pace), "pas de rage sous la moitié")
	_check(lord.pace * Rules.RUN_SPEED > Rules.RUN_SPEED, "moins rapide qu'un joueur qui court")


## Frapper et reculer perd ; lire les annonces gagne.
func _test_difficulty() -> void:
	for dodges: bool in [false, true]:
		var server := Duel.arena(_data, _seed)
		var result := Duel.fight(server, dodges, false)
		print("  seigneur seul, %s : %s" % ["esquive" if dodges else "frappe et recule", result])
		_check(result.won == dodges, "joueur qui %s : %s" % [
				"esquive" if dodges else "frappe et recule", result])
	var guarded := Duel.fight(Duel.arena(_data, _seed), false, true)
	_check(not guarded.won, "avec la garde, frapper et reculer gagne : %s" % guarded)


## En main d'un joueur, la lame tue plus vite que l'épée, mais jamais en un coup.
func _test_blade() -> void:
	var times := {}
	for key: String in ["sword", "lordblade"]:
		var arm: Dictionary = Rules.WEAPONS[key]
		var hits := ceili(Rules.MAX_HP / float(arm.damage))
		_check(hits >= 3, "%s tue en %d coup(s)" % [key, hits])
		times[key] = float(arm.windup) + (hits - 1) * float(arm.cooldown)
	_check(times.lordblade < times.sword * 0.85, "lame pas nettement meilleure : %s" % times)


func _test_fall() -> void:
	var f := _arena()
	var lord := _lord()
	_put(f, _flat(lord.pos) + Vector2(1.5, 0))
	lord.hp = 1.0
	lord.guard = false
	f.weapons[0] = "sword"
	f.hp = 10000.0
	var to := lord.pos - f.pos
	f.intent.aim = Vector3(to.x, 0, to.z).normalized()
	f.intent.attack = true
	var events: Array[Dictionary] = []
	for k in 20:
		_server.sim.step()
		events.append_array(_server.sim.events)
	_check(not lord.alive and events.any(func(e: Dictionary) -> bool: return e.t == "slain" and e.kind == "lord"),
			"le seigneur ne tombe pas")
	var near := _server.sim.loot_near(lord.pos, 3.0)
	_check(near.any(func(i: Dictionary) -> bool: return i.item == "lordblade"), "pas de lame")
	_check(near.any(func(i: Dictionary) -> bool: return i.kind == "armor" and i.amount == 3), "pas d'armure")
	_check(near.all(func(i: Dictionary) -> bool: return i.owner < 0), "son butin serait un vol")
	_check(not f.wanted, "frapper le seigneur est devenu un crime")


func _test_bots() -> void:
	for fit: bool in [false, true]:
		var f := _arena()
		f.human = false
		var lord := _lord()
		_put(f, _flat(lord.pos) + Vector2(5, 6) if fit else Vector2(0, 15))
		f.weapons[0] = "sword"
		f.hp = 100.0 if fit else 40.0
		f.armor = 2 if fit else 0
		lord.foe = f.id
		var events := _run_for(6.0)
		var swung := events.any(func(e: Dictionary) -> bool: return e.t == "attack" and e.id == f.id)
		if fit:
			_check(swung, "un bot en état ne combat pas la garnison")
		else: # acculé il peut rendre un coup, mais il ressort
			_check(f.pos.z > 18.0 or not f.alive, "un bot mal en point reste dans la salle : %s" % f.pos)
	# Venu de la cour, un bot bien armé entre de lui-même.
	var bot := _arena()
	bot.human = false
	_put(bot, Vector2(28, 28))
	bot.weapons[0] = "sword"
	bot.armor = 2
	bot.shield = 1
	_server.sim.alive_count = 2
	var brain_seen := false
	for k in roundi(40.0 / Rules.TICK):
		_server.tick()
		if _server.bots.brains.has(bot.id):
			_server.bots.brains[bot.id]._skill = 1.0
		brain_seen = brain_seen or ThroneHall.inside(bot.pos.x, bot.pos.z)
		if brain_seen or not bot.alive:
			break
	_check(brain_seen, "un bot en état n'entre pas dans la salle : %s" % bot.pos)


## Le seigneur demande mieux qu'un mini-boss : une cuirasse.
func _test_bot_thresholds() -> void:
	var f := _arena()
	f.human = false
	f.weapons[0] = "sword"
	f.hp = 80.0
	f.armor = 1
	_server.tick()
	_check(_server.bots.brains[f.id]._shuns(_lord()), "un bot à peine cuirassé affronte le seigneur")
	for c in _server.sim.population.bosses:
		_check(not _server.bots.brains[f.id]._shuns(c), "un bot à 80 PV fuit %s" % c.kind)


## La brume finale gagne la salle : le seigneur et sa garde restent là, et la partie finit
## quand même.
func _test_stay() -> void:
	var f := _arena()
	f.human = false
	var other := _server.sim.fighters[1]
	other.human = false
	_put(f, Vector2(0, 30))
	_put(other, Vector2(30, 0))
	# Portes ouvertes tôt : la première resserre est allongée d'environ 133 s (FINALE_SPEED).
	_server.sim.tick = roundi((_server.sim.gate_time + 434.0) / Rules.TICK)
	_server.sim.time = _server.sim.tick * Rules.TICK
	var events := _run_for(1.0)
	_check(not events.any(func(e: Dictionary) -> bool: return e.t == "yield"), "le retrait est annoncé")
	_check(_garrison().all(func(c: Creature) -> bool: return c.alive), "la garnison s'en va")
	var stayed := true
	for k in roundi(400.0 / Rules.TICK):
		_server.tick()
		stayed = stayed and (not _lord() == null and _lord().alive)
		if _server.sim.winner_id != 0 or _server.sim.alive_count == 0:
			break
	_check(stayed, "le seigneur ne reste pas jusqu'au bout")
	_check(_server.sim.winner_id != 0 or _server.sim.alive_count == 0, "la partie ne finit pas")


func _test_views() -> void:
	var view := ResidentView.new()
	root.add_child(view)
	view.setup({"id": 1001, "kind": "lord", "pos": Vector3.ZERO, "weapon": "lordblade", "armor": 2,
			"health": 0.5})
	_check(view.scale.y > 1.1, "le seigneur n'est pas plus grand")
	view.play_warn("lord_quake", [{"shape": "circle", "pos": Vector3.ZERO, "dir": Vector2(0, 1),
			"radius": 5.0, "inner": 0.0, "angle": 0.0, "length": 0.0, "width": 0.0}], 0.9)
	_check(view.telling(), "pas d'annonce au sol")
	view._marks._process(1.0)
	view._marks._process(1.0)
	_check(not view.telling(), "l'annonce reste")
	view.play_death()
	view.free()


## Combien de temps attendre la fin (s) : que la brume ait tout couvert, puis de quoi achever un combattant intact.
func _last_mist() -> float:
	var gate := _server.sim.gate_time
	var after := 0.0
	while Rules.mist_at(gate + after, gate).radius > 0.0:
		after += 1.0
	return after + 20.0


## Personne ne le combat : la brume finit tout de même la partie.
func _test_ending() -> void:
	var f := _arena()
	var other := _server.sim.fighters[1]
	f.human = false
	other.human = false
	_put(other, Vector2(0, 40))
	_put(f, Vector2(0, -40))
	var limit := roundi(_last_mist() / Rules.TICK)
	while _server.sim.winner_id == 0 and limit > 0:
		_server.tick()
		limit -= 1
	_check(_server.sim.winner_id != 0, "la partie ne finit pas")
