extends SceneTree
## Serveur sans affichage.
## godot --headless --path . -s src/net/server_main.gd -- --port=7777 --seed=1 --wait=30
## --match=N fixe le numéro de partie (tiré au sort sinon). --mode=duo : en équipes
## (clés de Rules.MODES). --crown=1,2 : numéros qui commencent couronnés (crown.gd).

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const EnetHost := preload("res://src/net/enet_host.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")

const GOODBYE_SECONDS := 1.0

var _host := EnetHost.new()
var _server: MatchServer
var _island_seed := 1
var _match_seed := 0
var _public_seed := 0 ## le seul numéro que les joueurs reçoivent
var _mode := Rules.DEFAULT_MODE
var _wait := 30.0
var _crowned: Array = []
var _start := 0
var _last := 0
var _late := 0.0
var _goodbye := 0.0


func _initialize() -> void:
	var port := 7777
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			port = arg.substr(7).to_int()
		elif arg.begins_with("--seed="):
			_island_seed = arg.substr(7).to_int()
		elif arg.begins_with("--match="):
			_match_seed = arg.substr(8).to_int()
		elif arg.begins_with("--mode="):
			_mode = arg.substr(7)
		elif arg.begins_with("--crown="):
			_crowned = Array(arg.substr(8).split(",", false)).map(func(t: String) -> int: return t.to_int())
		elif arg.begins_with("--wait="):
			_wait = arg.substr(7).to_float()
	if not Rules.MODES.has(_mode):
		printerr("ÉCHEC : mode inconnu « %s »" % _mode)
		quit(1)
		return
	var seeds := MatchServer.draw_seeds()
	if _match_seed == 0:
		_match_seed = seeds[0]
	_public_seed = seeds[1]
	Engine.max_fps = 100
	if _host.listen(port, Rules.FIGHTERS) != OK:
		printerr("ÉCHEC : impossible d'écouter sur le port %d" % port)
		quit(1)
		return
	print("Serveur : port %d, île %d, partie %d, attente %d s" % [port, _island_seed,
			_match_seed, _wait])
	_start = Time.get_ticks_msec()


func _process(delta: float) -> bool:
	_host.poll()
	var now := Time.get_ticks_msec()
	if _server == null:
		if now - _start >= _wait * 1000.0:
			var island := IslandGenerator.generate(_island_seed, MatchSettings.load_settings())
			_host.poll()
			var humans := _host.humans()
			_server = MatchServer.new()
			_server.beach_choice = not "--sans-barque" in OS.get_cmdline_user_args()
			_server.start(island, _match_seed, humans, _mode, "", _public_seed)
			if not _crowned.is_empty(): # la vue de départ est déjà partie : suit au tic
				_server.sim.crown.give(_server.sim, _crowned)
			_host.begin(_server)
			_host.flush()
			print("Départ : %d joueur(s), %d bot(s)" % [humans, _server.sim.fighters.size() - humans])
			_last = Time.get_ticks_msec()
		return false
	if _server.sim.winner_id != 0:
		_host.flush()
		_goodbye += delta
		return _goodbye >= GOODBYE_SECONDS # vrai : on quitte
	_late = minf(_late + (now - _last) / 1000.0, Rules.TICK * NetRules.MAX_TICKS)
	_last = now
	while _late >= Rules.TICK and _server.sim.winner_id == 0:
		_late -= Rules.TICK
		_server.tick()
		_host.flush()
	if _server.sim.winner_id != 0:
		var winner := _server.sim.fighters[_server.sim.winner_id - 1]
		print("Gagnant : combattant %d (%s), %d élimination(s), partie de %d s" % [winner.id,
				"joueur" if winner.human else "bot", winner.kills, _server.sim.time])
	return false


func _finalize() -> void:
	_host.close()
