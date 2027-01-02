extends "res://tests/team_test.gd"
## Équipes de 3, 4, 6 et 8, et résurrection à l'église contre des jetons d'âmes.
## godot --headless --path . -s tests/revive_test.gd -- --seed=1

const Cosmetics := preload("res://src/game/cosmetics.gd")
const ReviveRules := preload("res://src/game/revive_rules.gd")
const RitualView := preload("res://src/view/ritual_view.gd")
const ChurchPlan := preload("res://src/world/church_plan.gd")


func _tests() -> void:
	_test_modes()
	_test_churches()
	_test_souls_and_ritual()
	_test_interrupted()
	_test_bot_ritual()
	_test_guest_sees()
	_test_ritual_view()


## La lumière, faible au début, monte et s'avive avec le rituel, puis s'éteint.
func _test_ritual_view() -> void:
	var view := RitualView.new()
	root.add_child(view)
	view.set_process(false)
	var bright: Array[float] = []
	var tall: Array[float] = []
	var left := ReviveRules.SECONDS
	while left > 0.0:
		view.sync([{"pos": Vector3.ZERO, "left": left}])
		view.advance(0.25)
		bright.append(view._rites[0].light.light_energy)
		tall.append((view._rites[0].beams[0] as Node3D).scale.y)
		left -= 0.25
	var grows := func(values: Array[float]) -> bool:
		return range(1, values.size()).all(func(k: int) -> bool: return values[k] >= values[k - 1])
	_check(grows.call(bright) and bright[0] > 0.0 and bright[-1] > bright[0] * 4.0,
			"lumière : %.2f au début, %.2f à la fin" % [bright[0], bright[-1]])
	_check(grows.call(tall) and tall[-1] > tall[0] * 2.5 and tall[-1] * RitualView.HEIGHT >= 250.0,
			"colonne : %.0f m au début, %.0f m à la fin" % [tall[0] * RitualView.HEIGHT, tall[-1] * RitualView.HEIGHT])
	view.sync([])
	for k in 40:
		view.advance(0.1)
	_check(view._rites.is_empty(), "rituel fini, encore affiché")
	view.free()


func _test_modes() -> void:
	for mode: String in ["trio", "quad", "six", "eight"]:
		var size: int = Rules.MODES[mode].team_size
		var server: MatchServer = MatchServer.new()
		server.start(_data, 1, 2, mode)
		var sim: MatchSim = server.sim
		_check(sim.fighters.size() == Rules.FIGHTERS, "%s : %d combattants" % [mode, sim.fighters.size()])
		_check(sim.teams_alive() == ceili(float(Rules.FIGHTERS) / size), "%s : %d équipes" % [mode, sim.teams_alive()])
		_check(Fighter.allied(sim.fighters[0], sim.fighters[1]), "%s : amis séparés" % mode)
		_check(not Fighter.allied(sim.fighters[0], sim.fighters[size]), "%s : équipes mêlées" % mode)
		for f in sim.members(0):
			_check(_gap(sim.fighters[0], f) < 25.0, "%s : départ à %.0f m" % [mode, _gap(sim.fighters[0], f)])
			_check(Cosmetics.team_dress(server.looks[f.id], server.looks[1]) == server.looks[f.id],
					"%s : tenue différente" % mode)
		# Un invité qui choisit sa tenue ne change pas celle de l'équipe.
		server.receive(2, {"k": "look", "v": "3,2,1"})
		_check(server.looks[2] == server.looks[1], "%s : l'invité change la tenue commune" % mode)
		# Fin : la dernière équipe debout.
		for f in sim.fighters:
			f.alive = f.team == 1
		sim.alive_count = size
		sim._check_end()
		_check(sim.winner_team == 1, "%s : gagnant %d" % [mode, sim.winner_team])


func _test_churches() -> void:
	var big: int = _data.villages.filter(func(v: Dictionary) -> bool: return v.tier in ChurchPlan.TIERS).size()
	_check(_data.churches.size() == big and big > 0, "%d églises pour %d villes" % [_data.churches.size(), big])
	var field: PackedInt32Array = _data.walk_field()
	var ground: MatchSim = MatchSim.new()
	ground.setup(_data, 1, 1, "trio")
	for church: Dictionary in _data.churches:
		var v: Dictionary = _data.villages[church.village]
		_check(church.pos.distance_to(v.pos) <= float(v.radius) + 95.0, "église loin de sa ville")
		_check(field[_data.index_at(church.altar.x, church.altar.y)] >= 0, "parvis inaccessible")
		_check(ground.ground.is_free(church.altar.x, church.altar.y), "parvis bouché")
		_check(not ground.ground.is_free(church.pos.x, church.pos.y), "l'église se traverse")


## Équipe de 3 devant l'église : 1 officie, 2 est à terre, 3 et les autres au loin.
func _rite(humans := 1) -> Array[Fighter]:
	_server = MatchServer.new()
	_server.start(_data, 1, humans, "trio")
	var sim: MatchSim = _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	var altar: Vector2 = _data.churches[0].altar
	for f in sim.fighters:
		if f.team > 1:
			f.alive = false
	sim.alive_count = 40 # portes fermées
	_stand(sim.fighters[0], altar)
	_stand(sim.fighters[2], altar + Vector2(25, 25))
	for k in [3, 4, 5]:
		_stand(sim.fighters[k], altar + Vector2(150 + k * 3, 150))
	_stand(sim.fighters[1], altar + Vector2(2, 2))
	return sim.fighters


func _fell(f: Fighter) -> void:
	var sim: MatchSim = _server.sim
	f.hp = 0.0
	f.alive = false
	sim.alive_count -= 1
	sim._die(f, 0, "mist")


func _clear_ground() -> void:
	for id: int in _server.sim.loot.keys():
		_server.sim.remove_loot(id)


func _step(seconds: float) -> void:
	for k in ceili(seconds / Rules.TICK):
		_server.sim.step()


func _press_e(f: Fighter) -> void:
	f.intent.pickup = Rules.PICK_NEAREST
	_server.sim.step()


func _test_souls_and_ritual() -> void:
	var all := _rite()
	var sim: MatchSim = _server.sim
	all[1].weapons = ["sword", ""]
	all[1].souls = 1
	_fell(all[1])
	var souls: Array = sim.loot.values().filter(func(l: Dictionary) -> bool: return l.kind == "soul")
	_check(souls.size() == 1 and souls[0].amount == 2, "jetons au sol : %s" % [souls])
	_check(sim.revival.state(sim, all[0]) == "souls", "sans jetons : %s" % sim.revival.state(sim, all[0]))
	_press_e(all[0])
	_check(sim.revival.active.is_empty(), "rituel sans jetons")
	sim.take(all[0], souls[0].id) if Rules.in_reach(all[0].pos, souls[0].pos) else null
	# Il suffit de passer près d'un jeton, sans toucher à rien ; de plus loin, il reste là.
	all[0].souls = 0
	sim._drop(all[0].pos, "soul", "", 2)
	_step(0.2)
	_check(all[0].souls >= 2, "jeton proche non ramassé : %d" % all[0].souls)
	all[0].souls = 0
	sim._drop(all[0].pos + Vector3(ReviveRules.SOUL_PULL + 3.0, 0, 0), "soul", "", 1)
	_step(0.2)
	_check(all[0].souls == 0, "jeton ramassé de trop loin : %d" % all[0].souls)
	_clear_ground() # sinon l'allié revenu ramasse les jetons d'essai en passant
	all[0].souls = 2
	all[2].souls = 2 # mis en commun
	_check(sim.revival.state(sim, all[0]) == "ready", "prêt : %s" % sim.revival.state(sim, all[0]))
	_press_e(all[0])
	_check(sim.revival.active.has(1), "le rituel ne commence pas")
	_step(ReviveRules.SECONDS - 1.0)
	_check(not all[1].alive and sim.revival.active.has(1), "allié revenu trop tôt")
	var before: int = sim.alive_count
	_step(2.0)
	_check(all[1].alive and sim.alive_count == before + 1, "l'allié ne revient pas")
	_check(is_equal_approx(all[1].hp, Rules.MAX_HP * ReviveRules.HP_SHARE), "vie : %.0f" % all[1].hp)
	_check(all[1].weapons == ["", ""] and all[1].armor == 0 and all[1].rank == 0, "il a gardé son équipement")
	_check(Vector2(all[1].pos.x, all[1].pos.z).distance_to(_data.churches[0].altar) < 8.0, "pas à l'église")
	_check(sim.revival.souls(sim, all[0]) == 1, "jetons restants : %d" % sim.revival.souls(sim, all[0]))


func _test_interrupted() -> void:
	var all := _rite()
	var sim: MatchSim = _server.sim
	_fell(all[1])
	_clear_ground() # le jeton du mort, tout près, fausserait le compte
	all[0].souls = 3
	_press_e(all[0])
	_step(5.0)
	var foe: Fighter = all[3]
	sim._damage.clear()
	_stand(foe, _flat(all[0].pos) + Vector2(1.3, 0))
	foe.weapons = ["sword", ""]
	foe.intent.aim = Vector3.LEFT
	foe.intent.attack = true
	sim.step()
	foe.intent.attack = false
	_step(1.5)
	_check(all[0].hp < Rules.MAX_HP, "le coup ne porte pas")
	_check(sim.revival.active.is_empty() and all[0].souls == 3, "un coup n'interrompt pas, ou coûte des jetons")
	_stand(foe, _flat(all[0].pos) + Vector2(150, 150))
	_press_e(all[0])
	_check(sim.revival.active.has(1), "on ne peut pas recommencer")
	all[0].intent.move_dir = Vector3.RIGHT
	all[0].intent.has_claim = false
	_stand(all[0], _flat(all[0].pos) + Vector2(1.5, 0))
	sim.step()
	all[0].intent.move_dir = Vector3.ZERO
	_check(sim.revival.active.is_empty(), "bouger n'interrompt pas")
	_stand(all[0], _data.churches[0].altar)
	sim.gate_time = sim.time
	_check(sim.revival.state(sim, all[0]) == "closed", "église ouverte sous la brume finale")


## Un allié bot qui a les jetons ramène l'humain.
func _test_bot_ritual() -> void:
	var all := _rite()
	var sim: MatchSim = _server.sim
	_stand(all[0], _data.churches[0].altar + Vector2(60, 60))
	_stand(all[1], _data.churches[0].altar + Vector2(0, 12))
	all[1].souls = 3
	_fell(all[0])
	for f in [all[3], all[4], all[5]]:
		f.alive = false
	_stand(all[2], _data.churches[0].altar + Vector2(1, 1))
	for k in ceili(70.0 / Rules.TICK):
		_server.bots.update()
		sim.step()
		if all[0].alive:
			break
	_check(all[0].alive, "le bot ne ramène pas son allié humain (%s, %s)"
			% [sim.revival.active, sim.revival.state(sim, all[1])])


## Ce qu'un invité reçoit : la lumière et la cloche s'il est près, rien s'il est loin ;
## et le client revit.
func _test_guest_sees() -> void:
	var all := _rite(6) # 1 à 3 : une équipe d'amis ; 4 à 6 : une autre
	var sim: MatchSim = _server.sim
	var altar: Vector2 = _data.churches[0].altar
	_stand(all[3], altar + Vector2(40, 0))
	_stand(all[4], altar + Vector2(600, 0))
	var near: MatchClient = MatchClient.new()
	near.setup(null, _data)
	var mine: MatchClient = MatchClient.new()
	mine.setup(null, _data)
	for msg: Dictionary in _server.take_messages(4):
		near._read(msg)
	for msg: Dictionary in _server.take_messages(2):
		mine._read(msg)
	_fell(all[1])
	all[0].souls = 3
	_press_e(all[0])
	_server.take_messages(5)
	var bells := 0
	for k in ceili((ReviveRules.SECONDS + 1.0) / Rules.TICK):
		if k % 100 == 0:
			_check(_server._snapshot(all[4]).rituals.is_empty(), "lumière vue de trop loin")
		_server.tick()
		for msg: Dictionary in _server.take_messages(4):
			near._read(msg)
			bells += int(msg.k == "event" and msg.e.t == "bell")
		for msg: Dictionary in _server.take_messages(2):
			mine._read(msg)
		if k == 40:
			_check(near.rituals.size() == 1, "l'invité proche ne voit pas la lumière")
		if not all[1].alive and k < 100:
			_check(not mine.me.alive or k < 2, "mort non reçue")
	_check(bells >= 2, "cloche : %d" % bells)
	_check(mine.me.alive and all[1].alive, "le client de l'allié ne revit pas")
	_check(not near._gone.has(2) and near.rituals.is_empty(), "l'adversaire le croit toujours mort")


## Pose un être à un point de l'île (et non autour du terrain d'essai).
func _stand(f: Fighter, at: Vector2) -> void:
	f.pos = _at(at)
