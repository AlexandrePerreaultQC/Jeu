extends SceneTree
## Le seigneur du château et sa garde : place, réveil, combat, couverture, butin, bots,
## affichage et fin de partie.
## godot --headless --path . -s tests/boss_test.gd -- --seed=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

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
	_test_closed_then_attacks()
	_test_step_back()
	_test_blade()
	_test_cover()
	_test_fall()
	_test_bots()
	_test_bot_thresholds()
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
		var edge := maxf(absf(c.pos.x), absf(c.pos.z))
		_check(edge < float(c.stats.domain) and edge > 16.0, "%s hors de la cour : %s" % [c.kind, c.pos])
		_check(_server.sim.ground.is_free(c.pos.x, c.pos.z), "%s dans un obstacle" % c.kind)
		_check(c.span_ticks == 0, "%s éveillé alors que personne n'approche" % c.kind)
	var from := _lord().pos
	for k in 200:
		_server.tick()
	_check(_lord().pos == from, "le seigneur bouge portes fermées, loin de tous")


func _test_closed_then_attacks() -> void:
	var f := _arena(false)
	_server.sim.alive_count = 20 # sinon les portes s'ouvrent au premier tic
	var lord := _lord()
	_put(f, _flat(lord.pos).normalized() * 62.0) # dehors, devant le rempart
	_run_for(5.0)
	_check(f.hp == Rules.MAX_HP and lord.foe == 0, "attaque à travers le rempart")
	_put(f, _flat(lord.pos) + Vector2(1.5, 0))
	_run_for(3.0)
	_check(f.hp == Rules.MAX_HP and lord.foe == 0, "attaque avant l'ouverture des portes")
	f = _arena()
	lord = _lord()
	_put(f, _flat(lord.pos).normalized() * 45.0)
	f.hp = 10000.0
	var events := _run_for(8.0)
	_check(lord.foe == f.id, "le seigneur n'attaque pas qui entre")
	var blows := events.filter(func(e: Dictionary) -> bool: return e.t == "attack" and e.id == lord.id)
	_check(not blows.is_empty() and f.hp < 10000.0, "il ne frappe pas")
	_check(float(lord.tempo.get("windup", Rules.WEAPONS[lord.weapon()].windup)) >= 0.6,
			"coup trop rapide pour être lu")
	_check(not f.wanted, "se défendre est devenu un crime")
	f = _arena()
	var guard := _garrison().filter(func(c: Creature) -> bool: return c.kind == "castle_guard")[0] as Creature
	_put(f, _flat(guard.pos) * 1.1)
	f.hp = 10000.0
	_run_for(5.0)
	_check(guard.foe == f.id, "le garde n'attaque pas à son coin")


## Reculer en marchant, un quart de seconde après le début de l'élan, suffit à
## éviter le coup ; rester sur place, non.
func _test_step_back() -> void:
	for back: bool in [false, true]:
		var f := _arena()
		var lord := _lord()
		_put(f, _flat(lord.pos) - _flat(lord.pos).normalized() * 2.3)
		var limit := roundi(8.0 / Rules.TICK)
		while lord.swing == "" and limit > 0:
			_server.tick()
			limit -= 1
		_check(lord.swing != "", "le seigneur n'arme pas son coup")
		var hp := f.hp
		var since := 0.0
		while lord.swing != "" and since < 2.0:
			var away := _flat(f.pos - lord.pos).normalized()
			f.intent.aim = Vector3(-away.x, 0, -away.y)
			if back and since >= 0.25:
				var step := away * Rules.WALK_SPEED * Rules.BACK_FACTOR * Rules.TICK
				f.intent.claim = f.pos + Vector3(step.x, 0, step.y)
				f.intent.has_claim = true
			_server.tick()
			since += Rules.TICK
		_check(since >= 0.6, "élan trop court : %.2f s" % since)
		if back:
			_check(f.hp == hp, "touché malgré le recul")
		else:
			_check(f.hp < hp, "immobile et pas touché")


## En main d'un joueur, la lame tue plus vite que l'épée, mais jamais en un coup.
func _test_blade() -> void:
	var times := {}
	for key: String in ["sword", "lordblade"]:
		var arm: Dictionary = Rules.WEAPONS[key]
		var hits := ceili(Rules.MAX_HP / float(arm.damage))
		_check(hits >= 3, "%s tue en %d coup(s)" % [key, hits])
		times[key] = float(arm.windup) + (hits - 1) * float(arm.cooldown)
	_check(times.lordblade < times.sword * 0.85, "lame pas nettement meilleure : %s" % times)


## Frappé de hors de la cour, il passe derrière le donjon.
func _test_cover() -> void:
	var f := _arena()
	var lord := _lord()
	var side := _flat(lord.pos).normalized()
	_put(f, side * 90.0)
	lord.last_hurt_by = f.id
	lord.last_hurt_time = _server.sim.time
	lord.span_ticks = 1
	_run_for(11.0)
	_check(lord.foe == 0, "il sort de la cour après un tireur")
	_check(_flat(lord.pos).dot(side) < 0.0, "il reste à découvert : %s, tireur vers %s" % [lord.pos, side])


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
		var start := _flat(lord.pos).normalized() * 30.0 \
				+ _flat(lord.pos).normalized().orthogonal() * 14.0
		_put(f, start)
		f.weapons[0] = "sword"
		f.hp = 100.0 if fit else 40.0
		f.armor = 2 if fit else 0
		var gap := f.pos.distance_to(lord.pos)
		lord.foe = f.id
		var events := _run_for(3.0)
		var swung := events.any(func(e: Dictionary) -> bool: return e.t == "attack" and e.id == f.id)
		if fit:
			_check(swung, "un bot en état ne combat pas la garnison")
		else:
			_check(not swung, "un bot mal en point attaque la garnison")


## Le seigneur garde la règle de la garnison, pas celle des mini-boss.
func _test_bot_thresholds() -> void:
	var f := _arena()
	f.human = false
	f.weapons[0] = "sword"
	f.hp = 50.0
	f.armor = 1
	_server.tick()
	_check(not _server.bots.brains[f.id]._shuns(_lord()), "un bot à 50 PV fuit le seigneur")
	for c in _server.sim.population.bosses:
		_check(_server.bots.brains[f.id]._shuns(c), "un bot à 50 PV affronte %s" % c.kind)


func _test_views() -> void:
	var view := ResidentView.new()
	root.add_child(view)
	view.setup({"id": 1001, "kind": "lord", "pos": Vector3.ZERO, "weapon": "lordblade", "armor": 2,
			"health": 0.5})
	_check(view.scale.y > 1.1, "le seigneur n'est pas plus grand")
	view.play_attack("lordblade")
	_check(view.telling(), "pas d'annonce au sol")
	view._process(1.0)
	_check(not view.telling(), "l'annonce reste")
	view.play_death()
	view.free()


## Personne ne le combat : la brume finit tout de même la partie.
func _test_ending() -> void:
	var f := _arena()
	var other := _server.sim.fighters[1]
	f.human = false
	other.human = false
	_put(other, Vector2(0, 40))
	_put(f, Vector2(0, -40))
	var limit := roundi(400.0 / Rules.TICK)
	while _server.sim.winner_id == 0 and limit > 0:
		_server.tick()
		limit -= 1
	_check(_server.sim.winner_id != 0, "la partie ne finit pas")
