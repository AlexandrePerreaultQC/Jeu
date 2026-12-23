extends "res://tests/creatures_test.gd"
## Couronne : héritage, passage à la mort, réseau, fichier et affichage.
## godot --headless --path . -s tests/crown_test.gd -- --seed=1

const Crown := preload("res://src/game/crown.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const FighterView := preload("res://src/view/fighter_view.gd")

const FILE := "user://couronne_essai.txt"


func _tests() -> void:
	_test_inherit()
	_test_passes_to_killer()
	_test_disappears()
	_test_no_advantage()
	_test_network()
	_test_file()
	_test_view()


func _test_inherit() -> void:
	for mode: String in Rules.MODES:
		var size: int = Rules.MODES[mode].team_size
		var sim := MatchSim.new()
		sim.setup(_data, 5, 1, mode)
		var spawn := sim.fighters[7].pos
		var draw := sim.rng.state
		sim.crown.inherit(sim, Crown.PLAYER, 5)
		_check(sim.crown.bearers == sim.members(0).map(func(f: Fighter) -> int: return f.id),
				"%s, joueur gagnant : %s" % [mode, sim.crown.bearers])
		sim.crown.inherit(sim, Crown.BOT, 5)
		var bots := sim.crown.bearers.duplicate()
		var team: int = sim.fighters[bots[0] - 1].team
		_check(bots.size() == size and sim.members(team).all(func(f: Fighter) -> bool:
				return not f.human and f.id in bots), "%s, bot gagnant : %s" % [mode, bots])
		sim.crown.inherit(sim, Crown.BOT, 5)
		_check(sim.crown.bearers == bots and sim.rng.state == draw and sim.fighters[7].pos == spawn,
				"%s : la couronne change le hasard de la partie" % mode)
		for memory: String in ["", "n'importe quoi"]:
			sim.crown.reset()
			sim.crown.inherit(sim, memory, 5)
			_check(sim.crown.bearers.is_empty(), "couronne sans gagnant")
		sim.crown.give(sim, [3, 3, 0, 99]) # un serveur en ligne fournit les porteurs
		_check(sim.crown.bearers == [3], "porteurs fournis : %s" % [sim.crown.bearers])
	var server := MatchServer.new()
	server.start(_data, 5, 1, "duo", Crown.PLAYER)
	_check(server.sim.crown.bearers == [1, 2], "duo : %s" % [server.sim.crown.bearers])
	var first := server.take_messages(1)
	_check(first.any(func(m: Dictionary) -> bool: return m.k == "snap" and m.me.crown and m.allies[0].crown),
			"le premier instantané ne dit pas la couronne")


## Trois debout : le 1 et le 2 sur le terrain, le 3 à l'écart.
func _three() -> Fighter:
	var f := _arena()
	var sim := _server.sim
	sim.fighters[2].alive = true
	_put(f, Vector2.ZERO)
	_put(sim.fighters[1], Vector2(3, 0))
	_put(sim.fighters[2], Vector2(0, 20))
	return f


## Un coup mortel, jugé comme à la fin d'un tic.
func _strike(victim: int, by: int) -> Array[Dictionary]:
	var sim := _server.sim
	sim.events.clear()
	sim._hits.clear()
	sim._damage.clear()
	var before := {}
	for f in sim.fighters:
		before[f.id] = f.hp
	sim.fighters[victim - 1].hp = 1.0
	sim._hit(sim.fighters[victim - 1], by, 60.0, "sword", Vector2.ZERO)
	sim._resolve(before)
	return sim.events.filter(func(e: Dictionary) -> bool: return e.t == "crown")


func _test_passes_to_killer() -> void:
	_three()
	var sim := _server.sim
	sim.crown.give(sim, [2])
	var events := _strike(2, 1)
	_check(sim.crown.bearers == [1], "porteurs après la mort : %s" % [sim.crown.bearers])
	_check(events.size() == 1 and events[0].id == 1 and events[0].from == 2, "annonce : %s" % [events])


func _test_disappears() -> void:
	for why: String in ["brume", "bête", "déjà couronné"]:
		_three()
		var sim := _server.sim
		sim.crown.give(sim, [1, 2] if why == "déjà couronné" else [2])
		var events: Array[Dictionary] = []
		if why == "brume":
			var f := sim.fighters[1]
			f.pos = _at(Vector2.ONE * (IslandData.HALF - 60.0)) # hors du cercle de brume
			f.hp = 0.001
			sim.step()
			events = sim.events.filter(func(e: Dictionary) -> bool: return e.t == "crown")
		elif why == "bête":
			var wolf := _spawn("wolf", Vector2(4, 0))
			events = _strike(2, wolf.id)
		else:
			events = _strike(2, 1)
		_check(not sim.fighters[1].alive, "%s : le porteur n'est pas mort" % why)
		_check(sim.crown.bearers == ([1] if why == "déjà couronné" else []), "%s : %s" % [why, sim.crown.bearers])
		_check(events.size() == 1 and events[0].id == 0, "%s : annonce %s" % [why, events])


func _test_no_advantage() -> void:
	var left := []
	for crowned: Array in [[], [1], [2]]:
		_three()
		var sim := _server.sim
		sim.crown.give(sim, crowned)
		var before := {1: sim.fighters[0].hp, 2: sim.fighters[1].hp}
		sim._hit(sim.fighters[1], 1, 30.0, "sword", Vector2.ZERO)
		sim._resolve(before)
		left.append(sim.fighters[1].hp)
	_check(left[0] == left[1] and left[0] == left[2] and left[0] < Rules.MAX_HP, "dégâts selon la couronne : %s" % [left])


func _test_network() -> void:
	_three()
	var sim := _server.sim
	sim.crown.give(sim, [2])
	_server.take_messages(1)
	var client := MatchClient.new()
	client.my_id = 1
	var told := []
	client.crown_passed.connect(func(id: int, from: int) -> void: told.append([id, from]))
	var read := func() -> void:
		_run_for(0.2)
		for m in _server.take_messages(1):
			client._read(m)
	read.call()
	_check(client.fighters[2].crown and not client.me.crown, "porteur mal transmis")
	_check(client.crowns.size() == 1 and client.crowns[0].id == 2
			and client.crowns[0].pos.distance_to(sim.fighters[1].pos) <= Crown.MARK_ROUND, "repère : %s" % [client.crowns])
	sim.fighters[1].pos = _at(Vector2(Crown.MARK_RANGE + 40.0, 0))
	read.call()
	_check(client.crowns.is_empty(), "repère au-delà de la portée")
	_put(sim.fighters[1], Vector2(3, 0))
	var events := _strike(2, 1)
	for m: Dictionary in events: # ce que le serveur transmet à tous
		client._read({"k": "event", "e": m})
	read.call()
	_check(told == [[1, 2]] and client.me.crown and client.crowns.is_empty(), "passage mal transmis : %s" % [told])


func _test_file() -> void:
	DirAccess.remove_absolute(FILE)
	_check(Crown.load_memory(FILE) == "", "fichier absent")
	for memory: String in [Crown.PLAYER, Crown.BOT, ""]:
		Crown.save_memory(memory, FILE)
		_check(Crown.load_memory(FILE) == memory, "relu : « %s »" % Crown.load_memory(FILE))
	for junk: PackedByteArray in [PackedByteArray([0, 255, 254, 3]), "joueur".to_utf8_buffer(),
			"player et la suite".to_utf8_buffer()]:
		var file := FileAccess.open(FILE, FileAccess.WRITE)
		file.store_buffer(junk)
		file.close()
		_check(Crown.load_memory(FILE) == "", "fichier abîmé accepté")
	DirAccess.remove_absolute(FILE)


func _test_view() -> void:
	var view := FighterView.new()
	root.add_child(view)
	view.setup({"id": 2, "pos": Vector3.ZERO, "crown": true})
	_check(view.crowned(), "pas de couronne sur la tête")
	view.apply({"pos": Vector3.ZERO, "crown": false})
	_check(not view.crowned(), "couronne restée")
	view.free()
