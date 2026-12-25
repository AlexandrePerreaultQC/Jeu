extends SceneTree
## Test de charge du serveur de recherche, sur cette machine : un processus serveur et des
## processus de faux joueurs (liaison chiffrée, comme le jeu).
##   godot --headless --path . -s tools/load_test.gd -- --salles=1,2,4 --duree=150
## Options : --salles= (une mesure par valeur), --joueurs=50 (humains par salle),
## --duree= (secondes mesurées), --par-processus=25, --port=7850, --sorties=dossier.
## Lire « coeur » (part d'un cœur prise par le serveur) et « tic » (budget : 50 ms).

const FinderServer := preload("res://src/net/finder_server.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const FinderMatch := preload("res://src/net/finder_match.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Wire := preload("res://src/net/wire.gd")

const PREPARE_S := 240.0 ## au plus, pour relier tout le monde et bâtir les îles
const ROOM_GAP_S := 20.0 ## entre les joueurs de deux salles


class Probe:
	static var on := false
	static var us := {}      ## poste -> microsecondes
	static var ticks := PackedInt32Array()

	static func add(part: String, since: int) -> void:
		if on:
			us[part] = int(us.get(part, 0)) + Time.get_ticks_usec() - since


class TimedSim extends MatchSim:
	func step() -> void:
		var t := Time.get_ticks_usec()
		super.step()
		Probe.add("simulation", t)


class TimedBots extends BotDirector:
	func update() -> void:
		var t := Time.get_ticks_usec()
		super.update()
		Probe.add("bots", t)


class TimedCreatures extends CreatureDirector:
	func update() -> void:
		var t := Time.get_ticks_usec()
		super.update()
		Probe.add("creatures", t)


class TimedMatch extends FinderMatch:
	func _new_sim() -> MatchSim:
		var out := TimedSim.new()
		out.seats = seats
		return out

	func _new_bots() -> BotDirector:
		return TimedBots.new()

	func start(data: IslandData, match_seed: int, humans: int,
			mode := Rules.DEFAULT_MODE, crowned := "", public_seed := 0) -> void:
		super.start(data, match_seed, humans, mode, crowned, public_seed)
		creatures = TimedCreatures.new()
		creatures.setup(sim, nav)

	func tick() -> void:
		var t := Time.get_ticks_usec()
		super.tick()
		if Probe.on:
			Probe.ticks.append(Time.get_ticks_usec() - t)
			Probe.add("tic total", t)

	func _sees(f: Fighter, other: Fighter) -> bool:
		var t := Time.get_ticks_usec()
		var out := super._sees(f, other)
		Probe.add("dont visibilité", t)
		return out

	func _snapshot(f: Fighter) -> Dictionary:
		var t := Time.get_ticks_usec()
		var out := super._snapshot(f)
		Probe.add("instantanés", t)
		return out


class TimedServer extends FinderServer:
	## Tous les faux joueurs viennent de 127.0.0.1 : chacun reçoit une adresse à lui.
	func _on_connected(id: int) -> void:
		Wire.tune(_peer.get_peer(id))
		_gates[id] = {"tokens": NetRules.BURST, "strikes": 0.0, "at": _now, "since": _now,
				"address": "charge%d" % id}
		_accept(id)

	func _put(id: int, msg: Dictionary) -> void:
		var t := Time.get_ticks_usec()
		super._put(id, msg)
		Probe.add("compression et envoi", t)


var _role := "main"
var _rooms: Array[int] = [1, 2, 4]
var _players := 50
var _duration := 150.0
var _per_process := 25
var _port := 7850
var _count := 0
var _out := "user://charge"
var _children: Array[int] = []

var _server: TimedServer
var _wanted := 0
var _since := 0
var _measure_from := 0
var _cpu_from := 0.0
var _frames := PackedInt32Array()
var _bytes := [0.0, 0.0]
var _alive_from := 0
var _humans_from := 0

var _clients: Array[Dictionary] = []
var _islands := {} ## "numéro/réglages" -> [île, sol]
var _rng := RandomNumberGenerator.new()


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		match arg.get_slice("=", 0):
			"--role": _role = value
			"--salles": _rooms.assign(Array(value.split(",")).map(func(t: String) -> int: return t.to_int()))
			"--joueurs": _players = value.to_int()
			"--duree": _duration = value.to_float()
			"--par-processus": _per_process = value.to_int()
			"--port": _port = value.to_int()
			"--nombre": _count = value.to_int()
			"--sorties": _out = value
	_out = ProjectSettings.globalize_path(_out)
	DirAccess.make_dir_recursive_absolute(_out)
	Engine.max_fps = 100
	_since = Time.get_ticks_msec()
	match _role:
		"main":
			_drive()
		"serveur":
			_open_server()
		"clients":
			_open_clients()


func _process(delta: float) -> bool:
	if _role == "serveur":
		return _serve()
	if _role == "clients":
		return _play(delta)
	return false


func _finalize() -> void:
	for pid in _children: # seulement ceux lancés ici
		if OS.is_process_running(pid):
			OS.kill(pid)


func _spawn(args: Array, log: String) -> int:
	var all: Array = ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"--log-file", _out.path_join(log), "-s", "tools/load_test.gd", "--"]
	all.append_array(args)
	var pid := OS.create_process(OS.get_executable_path(), PackedStringArray(all))
	_children.append(pid)
	return pid


func _drive() -> void:
	for rooms in _rooms:
		var report := _out.path_join("rapport_%d.json" % rooms)
		DirAccess.remove_absolute(report)
		var server := _spawn(["--role=serveur", "--salles=%d" % rooms, "--joueurs=%d" % _players,
				"--duree=%f" % _duration, "--port=%d" % _port, "--sorties=" + _out],
				"serveur_%d.log" % rooms)
		await create_timer(2.0).timeout
		var left := rooms * _players
		var k := 0
		var clients: Array[int] = []
		while left > 0:
			var count := mini(left, _per_process)
			clients.append(_spawn(["--role=clients", "--nombre=%d" % count, "--port=%d" % _port,
					"--sorties=" + _out], "clients_%d_%d.log" % [rooms, k]))
			left -= count
			k += 1
			# Une salle à la fois : chaque processus de joueurs ne bâtit qu'une île.
			if left > 0 and (rooms * _players - left) % _players == 0:
				await create_timer(ROOM_GAP_S).timeout
		while OS.is_process_running(server):
			await create_timer(1.0).timeout
		for pid in clients:
			if OS.is_process_running(pid):
				OS.kill(pid)
		print("RAPPORT %d salle(s) : %s" % [rooms, FileAccess.get_file_as_string(report)])
		await create_timer(3.0).timeout
	quit()


# --- Serveur ------------------------------------------------------------------

func _open_server() -> void:
	_wanted = _rooms[0]
	_server = TimedServer.new()
	_server.log_line = func(_text: String) -> void: pass
	_server.max_rooms = _wanted
	_server.max_players = _wanted * _players
	_server.match_script = TimedMatch
	_server.settings["players"] = Rules.FIGHTERS
	if _server.open(_port, FinderServer.identity(_out)) != OK:
		printerr("Port %d indisponible" % _port)
		quit(1)


## Secondes de processeur prises par ce processus (Linux ; 0 ailleurs).
static func _cpu() -> float:
	var file := FileAccess.open("/proc/self/stat", FileAccess.READ)
	if file == null:
		return 0.0
	var fields := file.get_buffer(1024).get_string_from_utf8().get_slice(") ", 1).split(" ")
	return (fields[11].to_float() + fields[12].to_float()) / 100.0


static func _memory_mb(key := "VmRSS") -> float:
	var file := FileAccess.open("/proc/self/status", FileAccess.READ)
	if file == null:
		return 0.0
	for line in file.get_buffer(8192).get_string_from_utf8().split("\n"):
		if line.begins_with(key):
			return line.get_slice(":", 1).strip_edges().to_float() / 1024.0
	return 0.0


func _serve() -> bool:
	var t := Time.get_ticks_usec()
	_server.poll()
	Probe.add("réception", t)
	_server.tick_matches()
	var spent := Time.get_ticks_usec() - t
	var playing := _server.rooms.filter(func(r: Dictionary) -> bool:
		return r.state == FinderServer.State.PLAYING).size()
	var now := Time.get_ticks_msec()
	if _measure_from == 0:
		if playing >= _wanted:
			_measure_from = now
			Probe.on = true
			Probe.us.clear()
			_cpu_from = _cpu()
			_alive_from = _alive()
			_humans_from = _server.clients.size()
			_server._peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA)
			_server._peer.host.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_DATA)
		elif now - _since > PREPARE_S * 1000.0:
			printerr("Salles prêtes : %d sur %d, %d joueurs" % [playing, _wanted, _server.clients.size()])
			return true
		return false
	_frames.append(spent)
	_bytes[0] += _server._peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA)
	_bytes[1] += _server._peer.host.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_DATA)
	if now - _measure_from < _duration * 1000.0 and playing > 0:
		return false
	_report((now - _measure_from) / 1000.0, playing)
	Probe.on = false
	_server.close()
	return true


func _alive() -> int:
	var total := 0
	for room: Dictionary in _server.rooms:
		if room.game != null:
			total += room.game.sim.alive_count
	return total


static func _quantile(sorted: PackedInt32Array, share: float) -> float:
	return 0.0 if sorted.is_empty() else sorted[mini(int(sorted.size() * share), sorted.size() - 1)] / 1000.0


func _report(seconds: float, playing: int) -> void:
	var ticks := Probe.ticks.duplicate()
	ticks.sort()
	var frames := _frames.duplicate()
	frames.sort()
	var late := 0
	for us in _frames:
		late += int(us > Rules.TICK * 1000000.0)
	var parts := {}
	for part: String in Probe.us:
		parts[part] = snappedf(Probe.us[part] / 1000.0 / maxi(ticks.size(), 1), 0.01)
	var humans: int = _server.clients.size()
	var cpu := (_cpu() - _cpu_from) / seconds
	var report := {
		"salles": _wanted, "encore en jeu": playing, "joueurs reliés début/fin": [_humans_from, humans],
		"vivants début/fin": [_alive_from, _alive()], "secondes": snappedf(seconds, 1.0),
		"tic ms moyen/p95/p99/max": [snappedf(_sum(ticks) / maxf(ticks.size(), 1) / 1000.0, 0.1),
				_quantile(ticks, 0.95), _quantile(ticks, 0.99), _quantile(ticks, 1.0)],
		"image serveur ms p99/max": [_quantile(frames, 0.99), _quantile(frames, 1.0)],
		"images de plus de 50 ms": late,
		"tics faits/attendus": [ticks.size(), int(seconds / Rules.TICK) * _wanted],
		"coeur": snappedf(cpu, 0.01),
		"par tic et par salle, ms": parts,
		"débit par joueur, Ko/s envoyés/reçus": [snappedf(_bytes[0] / 1024.0 / seconds / maxi(humans, 1), 0.1),
				snappedf(_bytes[1] / 1024.0 / seconds / maxi(humans, 1), 0.1)],
		"mémoire serveur Mo (fin, max)": [snappedf(_memory_mb(), 1.0), snappedf(_memory_mb("VmHWM"), 1.0)],
	}
	var file := FileAccess.open(_out.path_join("rapport_%d.json" % _wanted), FileAccess.WRITE)
	file.store_string(JSON.stringify(report))


static func _sum(values: PackedInt32Array) -> float:
	var total := 0.0
	for v in values:
		total += v
	return total


# --- Faux joueurs -------------------------------------------------------------

func _open_clients() -> void:
	_rng.randomize()
	for k in _count:
		var session: RefCounted = FinderClient.open("127.0.0.1", _port, "Charge %d" % k, "", false)
		_clients.append({"session": session, "asked": false, "game": 0, "client": null,
				"pos": Vector3.ZERO, "turn": 0.0, "wait": 0.0, "attack": 0.0})


func _island(client: MatchClient) -> Array:
	var key := "%d/%s" % [client.island_seed, client.settings]
	if not _islands.has(key):
		var data := IslandGenerator.generate(client.island_seed, client.settings)
		var ground := SimGround.new()
		ground.setup(data)
		_islands[key] = [data, ground]
	return _islands[key]


func _play(delta: float) -> bool:
	var lost := 0
	for c in _clients:
		var session: RefCounted = c.session
		var client: MatchClient = c.client
		if session.over():
			lost += 1
			continue
		if client == null or session.game != c.game:
			session.update()
			if session.state == "home" and not c.asked:
				c.asked = true
				session.search(Rules.DEFAULT_MODE)
			if session.in_match and session.game != c.game:
				c.game = session.game
				c.client = MatchClient.new()
				c.client.setup(session.match_link(), null)
			continue
		client.update(delta)
		if client.island_seed == 0:
			continue
		if not c.has("ground"):
			c.ground = _island(client)[1]
			session.send({"k": "ready"})
		if client.fix_pos != null:
			c.pos = client.fix_pos
			client.fix_pos = null
		if client.time > 0.0:
			_act(c, client, delta)
	return lost == _clients.size() or Time.get_ticks_msec() - _since > (PREPARE_S + _duration) * 1000.0


## Un joueur plausible : marche et court vers l'intérieur des terres, tourne, frappe.
func _act(c: Dictionary, client: MatchClient, delta: float) -> void:
	c.wait -= delta
	c.attack -= delta
	if not client.me.alive:
		if c.wait <= 0.0:
			c.wait = 5.0
			client.request_watch(0)
		return
	var pos: Vector3 = c.pos
	if c.wait <= 0.0:
		c.wait = _rng.randf_range(1.0, 4.0)
		c.turn = atan2(-pos.x, -pos.z) + _rng.randf_range(-1.6, 1.6)
		c.run = _rng.randf() < 0.3
	var dir := Vector3(sin(c.turn), 0.0, cos(c.turn))
	var ground: SimGround = c.ground
	var to := pos + dir * (Rules.RUN_SPEED if c.get("run", false) else Rules.WALK_SPEED) * delta * 0.9
	if ground.can_move(pos, to):
		to.y = ground.walk_y(pos, to)
		c.pos = to
	else:
		c.turn += PI * 0.6
		dir = Vector3.ZERO
	if c.attack < -2.0:
		c.attack = 0.15
	client.send_move(dir, c.get("run", false), Vector3(sin(c.turn), 0.0, cos(c.turn)),
			c.attack > 0.0, c.pos)
