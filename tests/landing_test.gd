extends SceneTree
## Arrivée en barque : choix des plages, décompte, étalement des équipes, coffres, réseau.
## godot --headless --path . -s tests/landing_test.gd -- --port=7860

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const Landing := preload("res://src/game/landing.gd")
const Beaches := preload("res://src/game/beaches.gd")
const Departures := preload("res://src/game/departures.gd")
const Challenges := preload("res://src/game/challenges.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const FinderMatch := preload("res://src/net/finder_match.gd")
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const LandingScreen := preload("res://src/ui/landing_screen.gd")
const Codec := preload("res://src/net/codec.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const APART := 35.0 ## jamais deux équipes plus près que cela
const TOGETHER := 20.0

var _errors := ErrorCounter.new()
var _data: IslandData
var _port := 7860
var _failures := 0
var _checks := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	_run()
	return false


func _check(ok: bool, message: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)
	return ok


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_data = IslandGenerator.generate(1)
	_test_beaches()
	_test_option()
	_test_choice()
	_test_departures()
	_test_crowd()
	_test_modes()
	_test_finder()
	_test_network()
	await _test_screen()
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ landing_test : %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(0 if _failures == 0 else 1)


func _server(humans: int, mode := "solo", choice := true, island := _data,
		match_seed := 3) -> MatchServer:
	var server := MatchServer.new()
	server.beach_choice = choice
	server.start(island, match_seed, humans, mode)
	return server


func _ticks(server: MatchServer, seconds: float) -> void:
	for k in ceili(seconds / Rules.TICK):
		server.tick()


## Jusqu'au débarquement, avant que la partie avance.
func _land(server: MatchServer) -> void:
	for k in ceili(LandingRules.CHOICE_SECONDS / Rules.TICK) + 2:
		if server.landing.phase != Landing.Phase.CHOOSE:
			return
		server.tick()


## Passe la barque.
func _finish(server: MatchServer) -> void:
	for f in server.sim.fighters:
		if f.human:
			server.receive(f.id, {"k": "skip"})
	_ticks(server, 0.1)


func _test_beaches() -> void:
	var list := Beaches.list(_data)
	_check(list.size() == LandingRules.BEACHES.size(), "nombre de plages")
	_check(list == Beaches.list(IslandGenerator.generate(1)), "plages non déterministes")
	for k in list.size():
		_check(Beaches.of(Vector3(list[k].pos.x, 0, list[k].pos.y)) == k, "plage %d mal placée" % k)


## Sans l'option, la partie commence tout de suite, comme avant.
func _test_option() -> void:
	var server := _server(1, "solo", false)
	server.tick()
	_check(server.landing == null and server.sim.tick == 1, "l'option coupée retient la partie")
	_check(_landed(server.sim) == 0, "coffres sans arrivée")


func _test_choice() -> void:
	var server := _server(2, "duo") # deux amis, une même équipe
	var client := MatchClient.new()
	client.setup(LocalLink.new(server, 1), _data)
	client.update(0.0)
	_check(client.landing.get("phase") == "choose" and client.landing.mine == -1, "pas d'annonce")
	for bad: Variant in [-1, 8, "2", 1.0, null]:
		server.receive(1, {"k": "beach", "v": bad})
	server.receive(3, {"k": "beach", "v": 1}) # un bot
	server.receive(1, {"k": "skip"}) # trop tôt
	server.receive(1, {"k": "move", "dir": Vector3.FORWARD, "aim": Vector3.FORWARD,
			"pos": Vector3.ZERO, "run": false, "attack": true})
	_check(server.landing.choices.is_empty() and not server.sim.fighters[0].intent.attack,
			"message refusé pris en compte")
	server.receive(1, {"k": "beach", "v": 2})
	server.receive(1, {"k": "beach", "v": 5}) # on change d'avis
	client.send_beach(6)
	_ticks(server, 0.5)
	client.update(0.0)
	_check(client.landing.mine == 6, "choix non retenu")
	var told: Dictionary = server.landing.message(2)
	_check(told.allies.get(1) == 6 and told.allies.size() == 1, "choix de l'allié invisible")
	_check(server.landing.message(3).allies.size() <= 1
			and not server.landing.message(3).allies.has(1), "choix d'un adversaire détaillé")
	# Les bots se décident à des moments étalés.
	var moments := {}
	var before := server.landing.choices.size()
	for k in int(30.0 / Rules.TICK):
		server.tick()
		if server.landing.choices.size() != before:
			before = server.landing.choices.size()
			moments[k] = true
	_check(moments.size() > 10, "bots pas étalés : %d moments" % moments.size())
	var counts := server.landing.counts()
	var total := 0
	for n in counts:
		total += n
	_check(total == server.landing.choices.size() and total == 49, "compteurs : %s" % counts)
	_check(Array(counts).filter(func(n: int) -> bool: return n > 0).size() >= 4, "bots peu variés")
	_check(server.sim.tick == 0 and server.landing.left > LandingRules.ALL_CHOSEN_SECONDS,
			"décompte raccourci trop tôt")
	server.receive(2, {"k": "beach", "v": 6})
	server.tick()
	_check(server.landing.left <= LandingRules.ALL_CHOSEN_SECONDS, "tout le monde a choisi : pas de 5 s")
	_ticks(server, LandingRules.ALL_CHOSEN_SECONDS)
	_check(server.landing.phase == Landing.Phase.SAIL, "la barque ne part pas")
	client.update(0.0)
	_check(client.landing.phase == "sail" and client.fix_pos == server.sim.fighters[0].pos
			and client.landing.spot == client.fix_pos, "place de débarquement non envoyée")
	_check_landed(server, "duo")
	_check(absf(angle_difference(_angle(server.sim.fighters[0].pos),
			6 * TAU / LandingRules.BEACHES.size())) < 0.6, "l'équipe n'est pas à sa plage")
	server.receive(1, {"k": "skip"})
	server.tick()
	_check(server.landing.active(), "un seul joueur passe la barque pour deux")
	server.receive(2, {"k": "skip"})
	server.tick()
	server.tick()
	client.update(0.0)
	_check(not server.landing.active() and client.landing.is_empty() and server.sim.tick >= 1,
			"la partie ne commence pas")
	_test_chest(server)


func _test_chest(server: MatchServer) -> void:
	var sim: RefCounted = server.sim
	var f: RefCounted = sim.fighters[0]
	var near: Array = sim.chests.beach_near(f.pos, 10.0)
	if not _check(not near.is_empty(), "pas de coffre près de l'équipe"):
		return
	var chest: Dictionary = sim.chests.list[near[0].id]
	f.pos = Vector3(chest.stand.x, chest.floor, chest.stand.y)
	_check(sim.chests.open(sim, f, chest.id), "coffre de plage impossible à ouvrir")
	var found: Array = sim.loot_near(f.pos, Rules.PICKUP_RANGE).filter(
			func(item: Dictionary) -> bool: return item.kind == "weapon")
	_check(not found.is_empty(), "pas d'arme au pied du coffre")


func _angle(pos: Vector3) -> float:
	return atan2(pos.z, pos.x)


## Membres ensemble, équipes écartées, un coffre chacune.
func _check_landed(server: MatchServer, label: String) -> void:
	var sim: RefCounted = server.sim
	var closest := INF
	for f: RefCounted in sim.fighters:
		for other: RefCounted in sim.fighters:
			var gap: float = f.pos.distance_to(other.pos)
			if other.team != f.team:
				closest = minf(closest, gap)
			elif gap > TOGETHER:
				_check(false, "%s : équipe %d éclatée (%.0f m)" % [label, f.team, gap])
		_check(not sim.chests.beach_near(f.pos, TOGETHER).is_empty(), "%s : sans coffre" % label)
		_check(sim.ground.is_free(f.pos.x, f.pos.z), "%s : débarqué dans un mur" % label)
	_check(closest >= APART, "%s : deux équipes à %.0f m" % [label, closest])
	# Un coffre par joueur, plus un pour les bots de l'équipe.
	var wanted := 0
	for team in (sim.fighters.size() - 1) / sim.team_size + 1:
		var humans: int = sim.members(team).filter(func(m: RefCounted) -> bool: return m.human).size()
		wanted += humans + int(humans < sim.members(team).size())
	_check(_landed(sim) == wanted, "%s : %d coffres pour %d" % [label, _landed(sim), wanted])


## Les coffres posés au débarquement : ceux du dehors, sans celui que chaque grotte cache.
static func _landed(sim: RefCounted) -> int:
	return sim.chests.beach_near(Vector3.ZERO, 5000.0).size() - sim.data.caves.size()


## Mon coffre contient le départ choisi, et personne d'autre ne l'ouvre.
func _test_departures() -> void:
	_check(Departures.unlocked({}) == ["dagger"], "seule la dague est offerte")
	_check(Departures.unlocked({"start_bow": true}) == ["dagger", "bow"], "arc débloqué")
	for key: String in Departures.LIST:
		var unlock: String = Departures.LIST[key].unlock
		_check(unlock == "" or Challenges.LIST.has(unlock), "%s : défi absent" % key)
	for kit: String in ["", "bow", "bandages", "random", "trompette"]:
		var server := _server(1)
		if kit != "":
			server.receive(1, {"k": "kit", "v": kit})
		_land(server)
		var sim: RefCounted = server.sim
		var f: RefCounted = sim.fighters[0]
		var near: Array = sim.chests.beach_near(f.pos, 10.0).filter(
				func(c: Dictionary) -> bool: return sim.chests.list[c.id].owner == f.id)
		if not _check(near.size() == 1, "« %s » : %d coffre(s)" % [kit, near.size()]):
			continue
		var chest: Dictionary = sim.chests.list[near[0].id]
		var held: Array = chest.items.map(func(i: Array) -> String: return i[1] if i[1] != "" else i[0])
		var wanted: Dictionary = {"bow": ["bow", "arrows"], "bandages": ["bandage"]}
		if kit == "random":
			_check(not held.is_empty(), "coffre au hasard vide")
		else:
			_check(held == wanted.get(kit, ["dagger"]), "« %s » : %s" % [kit, held])
		var other: RefCounted = sim.fighters[1]
		other.pos = Vector3(chest.stand.x, chest.floor, chest.stand.y)
		_check(sim.chests.available(sim, other).get("id", -1) != chest.id, "coffre pris par un autre")
		f.pos = other.pos
		_check(sim.chests.open(sim, f, chest.id), "« %s » : impossible à ouvrir" % kit)


## Tout le monde sur la même plage, puis personne ne choisit.
func _test_crowd() -> void:
	var server := _server(50)
	for f in server.sim.fighters:
		server.receive(f.id, {"k": "beach", "v": 0})
	_land(server)
	_check_landed(server, "50 sur une plage")
	_finish(server)
	_check(not server.landing.active(), "50 joueurs : pas fini")
	var first := _server(1)
	var second := _server(1)
	_land(first)
	_land(second)
	_check(first.landing.choices.has(1), "sans choix : pas de plage au hasard")
	_check(first.sim.fighters.all(func(f: RefCounted) -> bool:
			return f.pos == second.sim.fighters[f.id - 1].pos), "débarquement non reproductible")


func _test_modes() -> void:
	for mode: String in Rules.MODES:
		var size: int = Rules.MODES[mode].team_size
		var server := _server(mini(size, 2), mode)
		server.sim.drop_human(1) # parti pendant le choix : rien ne bloque
		_land(server)
		_check_landed(server, mode)
		_finish(server)
		_check(not server.landing.active(), "%s : bloqué" % mode)
	var small := IslandGenerator.generate(2, {"players": 2})
	var server := _server(1, "solo", true, small)
	_land(server)
	_check_landed(server, "deux combattants")
	_finish(server)
	_check(server.sim.fighters.size() == 2 and not server.landing.active(), "partie à deux")


## Serveur de recherche : ni les alliés bots ni la barque ne trahissent qui est un joueur.
func _test_finder() -> void:
	var server := FinderMatch.new()
	server.beach_choice = true
	server.seats = {1: true}
	server.start(_data, 3, 1, _team_mode())
	var landing: Landing = server.landing
	if not _check(landing != null and landing.masked, "recherche : arrivée non masquée"):
		return
	var mates: Array = server.sim.members(0).map(func(f: RefCounted) -> int: return f.id)
	mates.erase(1)
	_ticks(server, 1.0)
	server.receive(1, {"k": "beach", "v": 2})
	_check(landing.message(1).allies.is_empty(), "recherche : allié bot qui copie à l'instant")
	var moments := {}
	for k in ceili(LandingRules.FOLLOW_DELAY.y / Rules.TICK) + 1:
		server.tick()
		for id: int in mates:
			if landing.choices.has(id) and not moments.has(id):
				moments[id] = k
	_check(moments.size() == mates.size() and mates.all(func(id: int) -> bool:
			return landing.choices[id] == 2), "recherche : alliés bots sans suivre")
	_check(moments.values().min() >= floori(LandingRules.FOLLOW_DELAY.x / Rules.TICK) - 1,
			"recherche : allié bot trop prompt")
	_check(moments.size() < 2 or moments.values().min() != moments.values().max(),
			"recherche : alliés bots tous au même instant")
	server.receive(1, {"k": "beach", "v": 5})
	_ticks(server, LandingRules.FOLLOW_DELAY.y)
	_check(mates.all(func(id: int) -> bool: return landing.choices[id] == 2),
			"recherche : changement recopié")
	_land(server)
	_check(mates.all(func(id: int) -> bool: return landing.choices[id] == 2),
			"recherche : choix affiché qui saute au débarquement")
	server.receive(1, {"k": "skip"})
	_ticks(server, LandingRules.SAIL_SECONDS - 0.5)
	_check(landing.phase == Landing.Phase.SAIL and landing.message(1).fixed,
			"recherche : la barque d'un joueur seul s'écourte")
	_ticks(server, 1.0)
	_check(not landing.active(), "recherche : la barque n'accoste pas")


## Le mode aux plus grandes équipes.
func _team_mode() -> String:
	var out := "solo"
	for mode: String in Rules.MODES:
		if Rules.MODES[mode].team_size > Rules.MODES[out].team_size:
			out = mode
	return out


## L'hôte et un invité, par le réseau.
func _test_network() -> void:
	for msg: Dictionary in [{"k": "beach", "v": 3}, {"k": "skip"}]:
		_check(Codec.read(var_to_bytes(msg)) == msg, "message refusé par la garde : %s" % msg)
	var room := Room.new()
	if not _check(room.open(_port) == OK, "ouverture de la salle"):
		return
	var link := EnetLink.new()
	link.connect_to("127.0.0.1", _port)
	var sessions: Array[RoomClient] = [RoomClient.new(room.local_link(), "Hôte", ""),
			RoomClient.new(link, "Ami", "")]
	var wait := func(done: Callable) -> bool:
		var end := Time.get_ticks_msec() + 5000
		while Time.get_ticks_msec() < end:
			room.poll()
			for s in sessions:
				s.update()
			if done.call():
				return true
			OS.delay_msec(5)
		return false
	if not _check(wait.call(func() -> bool: return sessions[1].players.size() == 2), "salle"):
		return
	sessions[0].send({"k": "start"})
	var server := MatchServer.new()
	server.beach_choice = true
	server.start(_data, 3, room.humans(), "solo")
	room.begin(server)
	_check(wait.call(func() -> bool: return sessions[1].in_match), "accueil")
	var clients: Array[MatchClient] = []
	for s in sessions:
		var client := MatchClient.new()
		client.setup(s.match_link(), _data)
		clients.append(client)
		s.send({"k": "ready"})
	var play := func(done: Callable) -> bool:
		return wait.call(func() -> bool:
			room.tick()
			for c in clients:
				c.update(0.05)
			return done.call())
	_check(play.call(func() -> bool: return not clients[1].landing.is_empty()), "choix non annoncé")
	clients[1].send_beach(4)
	_check(play.call(func() -> bool: return server.landing.choices.get(2) == 4),
			"choix de l'invité perdu")
	_check(play.call(func() -> bool: return clients[0].landing.get("counts",
			PackedInt32Array([0, 0, 0, 0, 0]))[4] >= 1), "compteur non reçu par l'hôte")
	# L'invité décroche : la phase continue et se termine.
	link.close()
	server.receive(1, {"k": "beach", "v": 1})
	for k in int(LandingRules.CHOICE_SECONDS / Rules.TICK) + 2:
		server.tick()
	server.receive(1, {"k": "skip"})
	server.sim.drop_human(2)
	server.tick()
	_check(not server.landing.active(), "un joueur parti bloque la partie")
	room.close()


## Clavier et boutons (la souris et la manette pressent les mêmes).
func _test_screen() -> void:
	var server := _server(1)
	var client := MatchClient.new()
	client.setup(LocalLink.new(server, 1), _data)
	client.update(0.0)
	var screen := LandingScreen.new()
	root.add_child(screen)
	screen.setup(_data, null, client)
	var step := func() -> void:
		server.tick()
		for k in LandingRules.RESEND_TICKS:
			server.tick()
		client.update(0.0)
	var key := func(code: int) -> void:
		var event := InputEventKey.new()
		event.physical_keycode = code
		event.pressed = true
		screen._input(event)
		step.call()
	key.call(KEY_3)
	_check(client.landing.mine == 2, "clavier : chiffre")
	key.call(KEY_RIGHT)
	_check(client.landing.mine == 3, "clavier : flèche")
	screen.buttons[6].pressed.emit()
	step.call()
	await process_frame
	await process_frame # l'écran s'affiche à l'image suivante
	_check(client.landing.mine == 6 and screen.active() and screen.buttons[6].is_visible_in_tree(),
			"bouton de plage")
	_land(server)
	client.update(0.0)
	key.call(KEY_SPACE)
	_check(not screen.active(), "clavier : passer la barque")
	screen.queue_free()
