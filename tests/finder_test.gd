extends SceneTree
## Serveur de recherche de partie : le serveur ici, trois joueurs dans leurs processus (par le
## jeu lui-même), et des clients hostiles. Tout en DTLS sur 127.0.0.1.
## godot --headless --path . -s tests/finder_test.gd -- --port=7870

const ErrorCounter := preload("res://tests/error_counter.gd")
const FinderServer := preload("res://src/net/finder_server.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const Secure := preload("res://src/net/secure.gd")
const Isle := preload("res://src/net/isle.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const FinderNames := preload("res://src/net/finder_names.gd")
const Rules := preload("res://src/game/rules.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const FinderScreen := preload("res://src/ui/finder_screen.gd")
const ServerUpdate := preload("res://src/net/server_update.gd")
const Updater := preload("res://src/update/updater.gd")
const Boot := preload("res://src/boot/boot.gd")

const LIMIT_MS := 300000
const CODE_FILE := "user://finder_code.txt"
const FOLDER := "user://finder_test"

var _errors := ErrorCounter.new()
var _port := 7870
var _failures := 0
var _checks := 0
var _server := FinderServer.new()
var _identity := {}
var _extra: Array = [] ## clients dans ce processus
var _next_server: FinderServer ## la relève, sur l'autre paire de ports
var _pids := {}
var _start := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, message: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)
	return ok


func _pump() -> void:
	_server.poll()
	_server.tick_matches()
	if _next_server != null:
		_next_server.poll()
		_next_server.tick_matches()
	for client: RefCounted in _extra:
		client.update()


func _wait(condition: Callable, what: String, ms := 90000) -> bool:
	var end := Time.get_ticks_msec() + ms
	while not condition.call():
		if Time.get_ticks_msec() > end or Time.get_ticks_msec() - _start > LIMIT_MS:
			_check(false, "trop long : " + what)
			_finish()
			await create_timer(100.0).timeout
		_pump()
		await process_frame
	return true


func _spin(ms: int) -> void:
	var end := Time.get_ticks_msec() + ms
	while Time.get_ticks_msec() < end:
		_pump()
		await process_frame


func _finish() -> void:
	for role: String in _pids:
		if OS.is_process_running(_pids[role]):
			OS.kill(_pids[role])
	for client: RefCounted in _extra:
		client.close()
	_server.close()
	print("RÉSUMÉ : serveur de recherche, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _connect(name: String) -> RefCounted:
	var client := FinderClient.open("127.0.0.1", _port, name, "", false)
	_extra.append(client)
	return client


func _drop(client: RefCounted) -> void:
	client.close()
	_extra.erase(client)


func _spawn(role: String) -> void:
	_pids[role] = OS.create_process(OS.get_executable_path(), ["--headless", "--path",
			ProjectSettings.globalize_path("res://"), "--log-file", "user://finder_%s.log" % role,
			"-s", "tests/finder_peer.gd", "--", "--role=" + role, "--port=%d" % _port])


func _ended(role: String) -> void:
	await _wait(func() -> bool: return not OS.is_process_running(_pids[role]), "fin de " + role)
	if not _check(OS.get_process_exit_code(_pids[role]) == 0, "le joueur %s a échoué" % role):
		for line in FileAccess.get_file_as_string("user://finder_%s.log" % role).split("\n"):
			if line.contains("PAIR") or line.contains("ERROR"):
				print(line)


func _named(name: String) -> Dictionary:
	for peer: int in _server.clients:
		if _server.clients[peer].name == name:
			return _server.clients[peer]
	return {}


## Tue tous les combattants hors de l'équipe de « keep ».
func _end_match(room: Dictionary, keep: int) -> void:
	var sim: RefCounted = room.game.sim
	var team: int = sim.fighters[keep - 1].team
	for f: RefCounted in sim.fighters:
		if f.alive and f.team != team:
			sim._die(f, 0, "mist")
			sim.alive_count -= 1
	room.end_left = 1.0


func _run() -> void:
	OS.add_logger(_errors)
	_start = Time.get_ticks_msec()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	DirAccess.remove_absolute(CODE_FILE)
	DirAccess.make_dir_recursive_absolute(FOLDER)
	for file in ["serveur.key", "serveur.crt"]:
		DirAccess.remove_absolute(FOLDER.path_join(file))
	_identity = FinderServer.identity(FOLDER)
	_check(not _identity.is_empty() and FinderServer.identity(FOLDER).print == _identity.print,
			"identité non gardée d'un lancement à l'autre")
	var journal := PackedStringArray()
	_server.log_line = func(text: String) -> void: journal.append(text)
	_server.bots_after = 4.0
	_server.start_after = 16.0
	_server.settings.players = 8
	if not _check(_server.open(_port, _identity) == OK, "serveur non ouvert"):
		_finish()
		return

	# --- Trois joueurs : groupe en duo, joueur seul, bots, deux parties.
	for role: String in ["chef", "ami", "solo"]:
		_spawn(role)
	await _wait(func() -> bool: return (_server.rooms.size() == 1
			and _server.rooms[0].peers.size() == 3), "trois joueurs dans la même salle")
	var room: Dictionary = _server.rooms[0]
	_check(room.bots.is_empty(), "des bots avant le délai")
	await _wait(func() -> bool: return room.state == FinderServer.State.PLAYING, "partie")
	var chef := _named("Pair chef")
	var friend := _named("Pair ami")
	var solo := _named("Pair solo")
	var sim: RefCounted = room.game.sim
	_check(sim.fighters.size() == 8 and sim.fighters.filter(
			func(f: RefCounted) -> bool: return f.human).size() == 3, "places de la partie")
	var team := func(client: Dictionary) -> int: return sim.fighters[client.fighter - 1].team
	_check(team.call(chef) == team.call(friend) and team.call(solo) != team.call(chef),
			"amis pas dans la même équipe")
	var left: int = solo.fighter
	await _ended("solo")
	await _wait(func() -> bool: return not sim.fighters[left - 1].human, "départ repris par le jeu")
	await _spin(3000)
	_end_match(room, chef.fighter)
	await _wait(func() -> bool: return _server.played == 1, "fin de la première partie")
	await _wait(func() -> bool: return (_server.rooms.size() == 1
			and _server.rooms[0].state == FinderServer.State.PLAYING), "seconde partie")
	room = _server.rooms[0]
	await _spin(6000) # que les deux aient la leur à l'écran
	await _ended("chef")
	await _ended("ami")
	await _wait(func() -> bool: return (_server.rooms.is_empty() and _server.clients.is_empty()
			and _server.groups.is_empty()), "ménage après les départs")

	# --- Assez de joueurs : aucun bot. Serveur plein : on attend.
	_server.settings.players = 2
	_server.max_rooms = 1
	var a := _connect("A")
	var b := _connect("B")
	var c := _connect("C")
	await _wait(func() -> bool: return (a.state == "home" and b.state == "home"
			and c.state == "home"), "accueil")
	a.search("solo")
	b.search("solo")
	await _wait(func() -> bool: return (_server.rooms.size() == 1
			and _server.rooms[0].state != FinderServer.State.WAITING), "salle pleine", 5000)
	_check(_server.rooms[0].bots.is_empty(), "des bots malgré assez de joueurs")
	c.search("solo")
	await _wait(func() -> bool: return c.state == "queued", "file d'attente", 5000)
	_check(_server.rooms.size() == 1, "plafond de salles dépassé")
	for client: RefCounted in [a, b, c]:
		_drop(client)
	await _wait(func() -> bool: return _server.rooms.is_empty(), "salle vide retirée")

	_journal(journal)
	_check_closed_screen()
	_check_log_bounds()
	_server.log_line = func(_text: String) -> void: pass
	_seating()
	await _rules()
	await _teams()
	await _hostile()
	_quotas()
	await _flooded()
	await _relay()
	await _failed_successor()
	await _second_server()
	_finish()


func _rules() -> void:
	# « Prénom + initiale » : la lettre est au hasard.
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var same := 0
	var seen := 0
	for k in 20000:
		var n := FinderNames.pick_name(rng, [])
		if n.length() > 3 and n.ends_with(".") and n[-3] == " ":
			seen += 1
			same += int(n[-2] == n[0])
	_check(seen > 1000 and same < seen / 8, "initiale reprise du prénom : %d sur %d" % [same, seen])
	_check(_server.bind_ip == "0.0.0.0", "le serveur n'est pas limité à IPv4")
	if "0:0:0:0:0:0:0:1" in IP.get_local_addresses(): # machine avec IPv6 : port libre
		var probe := PacketPeerUDP.new()
		_check(probe.bind(_port, "::1") == OK, "le serveur écoute aussi en IPv6")
		probe.close()

	# Deux joueurs sans nom : dédoublonnés dans la salle comme les bots.
	_server.settings.players = 4
	_server.max_rooms = 4
	_server.bots_after = 600.0
	_server.start_after = 600.0
	var a := _connect("")
	var b := _connect("")
	await _wait(func() -> bool: return a.state == "home" and b.state == "home", "accueil", 8000)
	a.search("solo")
	b.search("solo")
	await _wait(func() -> bool: return b.players.size() == 2 and a.players.size() == 2, "salle", 5000)
	var names: Array = a.players.map(func(p: Dictionary) -> String: return p.name)
	_check(names[0] != names[1], "noms par défaut non dédoublonnés : %s" % [names])
	_drop(a)
	_drop(b)
	await _wait(func() -> bool: return _server.clients.is_empty() and _server.rooms.is_empty(),
			"ménage", 5000)

	# Deux adresses ne prennent pas toutes les salles.
	_server.settings.players = 2
	_server.max_rooms = 3
	_server.bots_after = 0.0
	_server.start_after = 0.0
	var hogs: Array = []
	for k in 4:
		var hog := _connect("H%d" % k)
		hogs.append(hog)
		await _wait(func() -> bool: return hog.state == "home", "accueil", 8000)
		var entry := _named("H%d" % k)
		entry.address = "10.0.0.%d" % (k % 2)
		hog.search("solo")
		await _spin(400)
	_check(_server.rooms.size() == 2, "deux adresses : %d salles sur 3" % _server.rooms.size())
	var honest := _connect("Honnete")
	await _wait(func() -> bool: return honest.state == "home", "accueil", 8000)
	_named("Honnete").address = "10.0.0.9"
	honest.create_group()
	var friend := _connect("Copain")
	await _wait(func() -> bool: return friend.state == "home" and honest.code != "", "groupe", 8000)
	_named("Copain").address = "10.0.0.8"
	friend.join_group(honest.code)
	await _wait(func() -> bool: return friend.code != "", "groupe rejoint", 5000)
	honest.search("duo")
	var started := func(r: Dictionary) -> bool:
		return r.state == FinderServer.State.LOADING or r.state == FinderServer.State.PLAYING
	await _wait(func() -> bool: return _server.rooms.size() == 3 and _server.rooms.all(started),
			"parties lancées")
	var room: Dictionary = _named("Honnete").room
	_check(room.game.sim.data.settings.bot_damage == FinderRules.BOT_DAMAGE
			and _server.settings.bot_damage == 60, "dégâts des bots")
	for other: Dictionary in _server.rooms:
		for peer: int in other.peers:
			_server.clients[peer].ready = true
	await _wait(func() -> bool: return _server.rooms.all(func(r: Dictionary) -> bool:
			return r.state == FinderServer.State.PLAYING), "en jeu", 8000)

	# Éliminés : retour à l'accueil, groupe gardé ; un ami mort qui regarde ne bloque pas.
	var sim: RefCounted = room.game.sim
	var alive: Dictionary = _named("Copain")
	honest.go_home()
	await _spin(500)
	_check(_named("Honnete").room != null, "un vivant a quitté par « home »")
	for who: String in ["Honnete", "Copain"]:
		var f: RefCounted = sim.fighters[_named(who).fighter - 1]
		sim._die(f, 0, "mist")
		sim.alive_count -= 1
	room.end_left = 1000.0
	sim.winner_id = 0
	honest.go_home()
	await _wait(func() -> bool: return honest.state == "home", "retour après la mort", 5000)
	_check(honest.code != "" and alive.group == honest.code and alive.room != null,
			"groupe perdu au retour")
	_server.max_rooms = 4
	honest.search("duo")
	await _wait(func() -> bool: return (_named("Copain").room != null
			and _named("Copain").room == _named("Honnete").room
			and _named("Copain").room != room), "nouvelle recherche avec l'ami mort", 8000)

	# Serveur plein : une salle sans humain actif est libérée pour qui attend.
	_server.max_rooms = _server.rooms.size()
	var late := _connect("Tard")
	await _wait(func() -> bool: return late.state == "home", "accueil", 8000)
	_named("Tard").address = "10.0.0.7"
	late.search("solo")
	await _wait(func() -> bool: return late.state == "queued", "file", 5000)
	_server.idle_match = 1.0
	await _wait(func() -> bool: return late.state != "queued", "salle inactive libérée", 8000)
	for client: RefCounted in _extra.duplicate():
		_drop(client)
	await _wait(func() -> bool: return _server.clients.is_empty() and _server.rooms.is_empty(),
			"ménage", 30000)
	_server.idle_match = FinderRules.IDLE_MATCH_S

	await _full_server()

	# Guetter (visée, accroupissement) est une activité ; ne toucher à rien n'en est pas une.
	var watch := {}
	var still := {"k": "move", "dir": Vector3.ZERO, "pos": Vector3.ZERO, "aim": Vector3.FORWARD,
			"crouch": false}
	_server._note_activity(watch, still)
	_server._note_activity(watch, still)
	_check(not watch.has("acted_at"), "immobile compté comme actif")
	_server._note_activity(watch, still.merged({"aim": Vector3.RIGHT}, true))
	_check(watch.has("acted_at"), "visée ignorée")
	watch.erase("acted_at")
	_server._note_activity(watch, still.merged({"aim": Vector3.RIGHT, "crouch": true}, true))
	_check(watch.has("acted_at"), "accroupissement ignoré")
	_check(FinderRules.IDLE_MATCH_S >= 180.0, "délai d'inactivité trop court")

	# Les tables par adresse sont purgées.
	_server._bad["10.1.1.1"] = {"count": 3, "until": 0}
	_server._connects["10.1.1.1"] = {"count": 3, "until": 0}
	_server._buckets["10.1.1.1"] = {"tokens": 0.0, "at": 0}
	_server._purged_at = -FinderRules.PURGE_MS
	await _spin(100)
	_check(not _server._bad.has("10.1.1.1") and not _server._connects.has("10.1.1.1")
			and not _server._buckets.has("10.1.1.1"), "tables non purgées")


## Placement, sans réseau ni île : des groupes de toutes tailles jusqu'à refus, puis des
## départs ; chacun a une place, et les blocs d'amis sont dans la même équipe.
func _seating() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for mode: String in Rules.MODES:
		_check(Rules.MODES[mode].get("finder", false), "mode absent de la recherche : " + mode)
		var size: int = Rules.MODES[mode].team_size
		for players: int in [50, 2, 13]:
			for attempt in 20:
				var server := FinderServer.new()
				server.log_line = func(_text: String) -> void: pass
				server.settings.players = players
				var parties: Array = []
				var next := 1
				for k in 60:
					var party: Array = range(next, next + rng.randi_range(1, mini(size + 2, players)))
					next += party.size()
					for peer: int in party:
						server.clients[peer] = {"group": "", "name": "J", "address": "a%d" % peer,
								"mode": mode, "room": null, "searching": true}
					if server._place(party):
						parties.append(party)
				var room: Dictionary = server.rooms[0]
				for peer: int in room.peers.duplicate():
					if rng.randf() < 0.15:
						server._leave_room(peer)
				var seating := server._seat(room)
				var of := {} ## pair -> numéro
				for id: int in seating.seats:
					of[seating.seats[id]] = id
				var ok: bool = of.size() == room.peers.size() and seating.seats.size() == of.size() \
						and seating.count == clampi(players, 2 * size, Rules.FIGHTERS) \
						and seating.seats.keys().all(func(id: int) -> bool:
							return id >= 1 and id <= seating.count)
				for party: Array in parties:
					for k in range(0, party.size(), size):
						var teams := {}
						for peer: int in party.slice(k, k + size):
							if of.has(peer):
								teams[Rules.team_of(of[peer], size)] = true
						ok = ok and teams.size() <= 1
				if not _check(ok, "placement %s, %d combattants, essai %d" % [mode, players, attempt]):
					return
	# Aucun numéro d'équipe réservé aux joueurs : un joueur seul n'est pas toujours premier.
	var lone := FinderServer.new()
	lone.settings.players = 50
	var positions := {}
	for k in 100:
		var id: int = lone._seat({"mode": "eight", "teams": [[[7]]]}).seats.keys()[0]
		positions[(id - 1) % 8] = true
	_check(positions.size() == 8, "places dans l'équipe non tirées au sort : %s" % [positions.keys()])
	# Une tenue commune dont la place varie aussi chez les équipes sans joueur : sinon elle
	# désigne les équipes qui en ont un.
	var ranks := {}
	for k in 100:
		var seating := lone._seat({"mode": "eight", "teams": FinderServer.pack([[7]], lone.team_places("eight"))})
		var mine: int = Rules.team_of(seating.seats.keys()[0], 8)
		for team: int in seating.captains:
			if team != mine:
				ranks[(seating.captains[team] - 1) % 8] = true
	_check(ranks.size() == 8, "tenue d'équipe des bots toujours à la même place : %s" % [ranks.keys()])


## Équipes dont la taille ne divise pas la partie : de la recherche à la partie, et l'écran.
func _teams() -> void:
	_server.settings.players = 10
	_server.max_rooms = 4
	_server.bots_after = 0.0
	_server.start_after = 0.0
	var a := _connect("Ami1")
	await _wait(func() -> bool: return a.state == "home", "accueil", 8000)
	a.create_group()
	var b := _connect("Ami2")
	await _wait(func() -> bool: return b.state == "home" and a.code != "", "groupe", 8000)
	b.join_group(a.code)
	await _wait(func() -> bool: return b.code != "" and a.players.size() == 2, "groupe rejoint", 5000)
	_check_screen(a)
	_server.bots_after = 600.0
	_server.start_after = 600.0
	a.search("quad")
	await _wait(func() -> bool: return a.state == "room", "salle", 5000)
	_check_screen(a)
	# L'île se génère pendant l'attente ; quitter puis revenir la retrouve, sans travail de plus.
	await _wait(func() -> bool: return _server.rooms[0].isle.has("data"), "île générée d'avance")
	var ready: RefCounted = _server.rooms[0].isle.data
	_check(Isle.fits(ready, a.isle), "île annoncée autre que celle générée")
	a.cancel()
	await _wait(func() -> bool: return a.state == "home" and _server.rooms.is_empty(), "retour", 5000)
	_check(a.isle.is_empty(), "île annoncée à l'accueil")
	a.search("quad")
	await _wait(func() -> bool: return a.state == "room", "salle", 5000)
	# Celle-ci, ou une autre gardée d'une salle précédente : l'essentiel est de n'en générer aucune.
	ready = _server.rooms[0].isle.get("data")
	_check(ready != null and Isle.fits(ready, a.isle), "aucune île prête reprise")
	_server.bots_after = 0.0
	_server.start_after = 0.0
	await _wait(func() -> bool: return _named("Ami1").room.state == FinderServer.State.LOADING,
			"partie par 4")
	var room: Dictionary = _named("Ami1").room
	var sim: RefCounted = room.game.sim
	var first: int = _named("Ami1").fighter
	var second: int = _named("Ami2").fighter
	_check(sim.data == ready, "partie sur une autre île que celle annoncée")
	_check(sim.fighters.size() == 10 and first > 0 and second > 0
			and sim.fighters[first - 1].team == sim.fighters[second - 1].team, "équipe de 4")
	var uniform: bool = sim.fighters.all(func(f: RefCounted) -> bool:
		# La même tenue pour tous ; le visage et les cheveux restent à chacun.
		var look: String = room.game.looks[f.id]
		return look == Cosmetics.team_dress(look, room.game.looks[sim.members(f.team)[0].id]))
	_check(uniform, "tenue d'équipe remplacée par la garde-robe")
	_check(room.game.looks[second] == _named("Ami1").look, "tenue d'équipe : pas celle d'un ami")
	_check(room.names.size() == 10, "places sans nom")
	for client: RefCounted in _extra.duplicate():
		_drop(client)
	await _wait(func() -> bool: return _server.clients.is_empty() and _server.rooms.is_empty(),
			"ménage", 30000)


## Le journal du serveur raconte la soirée, horodaté, sans adresse, et à débit borné.
func _journal(lines: PackedStringArray) -> void:
	var all := "\n".join(lines)
	for wanted in ["Arrivée #1 ", "Départ #", "Groupe créé", "rejoint le groupe",
			"Partie lancée", "Partie terminée", "en partie"]:
		_check(all.contains(wanted), "journal sans « %s »" % wanted)
	var stamp := RegEx.create_from_string("^\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\d ")
	_check(Array(lines).all(func(l: String) -> bool: return stamp.search(l) != null), "ligne non datée")
	_check(not all.contains("127.0.0.1"), "adresse dans le journal")
	var flooded := FinderServer.new()
	var count := [0]
	flooded.log_line = func(_text: String) -> void: count[0] += 1
	for k in int(FinderRules.LOG_BURST) * 2:
		flooded.say("x")
	_check(count[0] <= FinderRules.LOG_BURST + 10, "journal non borné : %d lignes" % count[0])


class Capture extends Logger:
	var lines := PackedStringArray()

	func _log_message(message: String, _error: bool) -> void:
		if message.begins_with("Réseau "):
			lines.append(message.strip_edges())


## Ni un joueur (côté serveur) ni un serveur (côté jeu) ne peut noyer ou forger le journal.
func _check_log_bounds() -> void:
	var server := FinderServer.new()
	var said := PackedStringArray()
	server.log_line = func(text: String) -> void: said.append(text)
	for k in 5000:
		server.say_for("a", "Avis")
	_check(said.size() <= int(FinderRules.LOG_ADDRESS_BURST) + 1,
			"avis non bornés par adresse : %d" % said.size())
	server.say_for("b", "Refus d'un autre")
	server.say("Départ")
	var all := "\n".join(said)
	_check(all.contains("Refus d'un autre") and all.contains("Départ"), "journal épuisé par un seul")
	var capture := Capture.new()
	OS.add_logger(capture)
	var client := FinderClient.new(null, "x", "")
	client.remember = false
	for k in 500:
		client._read({"k": "lobby", "state": "a%d\nFORGÉ" % k, "names": [], "looks": [], "ids": [],
				"you": 0, "mode": Rules.DEFAULT_MODE, "code": "", "friends": [], "fighters": 8, "left": 0})
		client._read({"k": "moved", "v": "b\nFORGÉ"})
	OS.remove_logger(capture)
	_check(capture.lines.size() > 0 and capture.lines.size() <= FinderRules.LINK_LOG_LINES
			+ FinderRules.LINK_LOG_FAILURES, "lignes du jeu non bornées : %d" % capture.lines.size())
	_check(not "\n".join(capture.lines).contains("FORGÉ"), "texte du serveur recopié au journal")


## L'écran d'échec tient à l'écran, même complet, et son bouton demande le rapport.
func _check_closed_screen() -> void:
	var screen := FinderScreen.new()
	root.add_child(screen)
	screen._show_closed("Serveur injoignable : éteint, port non ouvert ou pare-feu", "x:1")
	var asked := [0]
	screen.report_requested.connect(func() -> void: asked[0] += 1)
	for button: Button in screen.find_children("*", "Button", true, false):
		if button.text == "Signaler le problème":
			button.pressed.emit()
	_check(asked[0] == 1, "pas de bouton pour signaler le problème")
	var needed: float = screen._box.get_combined_minimum_size().y \
			+ screen._foot.get_combined_minimum_size().y + FinderScreen.GAP
	_check(needed <= 720.0, "écran d'échec trop grand : %.0f" % needed)
	screen.free()


## L'écran de recherche tient dans 1280×720 (avec la place du bas).
func _check_screen(client: RefCounted) -> void:
	var screen := FinderScreen.new()
	root.add_child(screen)
	screen.client = client
	screen.show_room(client.players, client.me, client.mode, 0)
	var needed: Vector2 = screen._box.get_combined_minimum_size()
	var foot: Vector2 = screen._foot.get_combined_minimum_size()
	needed = Vector2(maxf(needed.x, foot.x), needed.y + foot.y + FinderScreen.GAP)
	_check(needed.x <= 1280.0 and needed.y <= 720.0, "écran trop grand (%s) : %s" % [client.state, needed])
	screen.free()


## Une prise UDP depuis une autre adresse de la machine (tout 127/8 est local sous Linux).
func _udp_from(ip: String, port: int) -> PacketPeerUDP:
	var udp := PacketPeerUDP.new()
	if udp.bind(0, ip) != OK or udp.connect_to_host("127.0.0.1", port) != OK:
		return null
	return udp


func _cert_request() -> PackedByteArray:
	var request := Secure.MAGIC.to_utf8_buffer()
	request.resize(NetRules.CERT_REQUEST)
	return request


## Certificat : un préfixe trop bavard n'épuise pas le quota des autres ; les joueurs d'une
## même box sont tous servis.
func _quotas() -> void:
	if OS.get_name() != "Linux":
		return
	_check(Secure.Beacon.prefix_of("10.1.2.3") == "10.1.2" and Secure.Beacon.prefix_of(
			"2001:db8:0:1:2:3:4:5") == "2001:db8:0:1", "préfixes")
	var beacon := Secure.Beacon.new()
	_check(beacon.listen(_port + 2, _identity.pem) == OK, "certificat : écoute")
	var noisy: Array = []
	for k in NetRules.CERT_PER_PREFIX * 2: # assez peu pour le tampon de réception du système
		noisy.append(_udp_from("127.0.2.%d" % (1 + k % 100), _port + 2))
	var box: Array = []
	for k in NetRules.PER_ADDRESS:
		box.append(_udp_from("127.0.0.1", _port + 2))
	for udp: PacketPeerUDP in noisy + box:
		udp.put_packet(_cert_request())
	OS.delay_msec(100)
	beacon.poll(5000)
	OS.delay_msec(100)
	var count := func(list: Array) -> int:
		var got := 0
		for udp: PacketPeerUDP in list:
			got += udp.get_available_packet_count()
		return got
	var flood: int = count.call(noisy)
	var served: int = count.call(box)
	_check(flood == NetRules.CERT_PER_PREFIX, "%d réponses à un seul préfixe" % flood)
	_check(served == NetRules.PER_ADDRESS, "%d joueurs servis sur %d" % [served, NetRules.PER_ADDRESS])
	beacon.close()


## Pendant qu'une autre adresse insiste (certificat, liaisons chiffrées, demandes jamais
## achevées), plusieurs joueurs d'une même box entrent.
func _flooded() -> void:
	if OS.get_name() != "Linux":
		return
	_server._connects.clear()
	var certs: Array = []
	for k in 100:
		certs.append(_udp_from("127.0.2.%d" % (1 + k), _port + NetRules.CERT_PORT_OFFSET))
	var links: Array = []
	for k in 20:
		var dtls := PacketPeerDTLS.new()
		dtls.connect_to_peer(_udp_from("127.0.5.1", _port), NetRules.CERT_NAME,
				TLSOptions.client_unsafe())
		links.append(dtls)
	var sent := [0]
	var noise := func() -> void:
		for udp: PacketPeerUDP in certs:
			udp.put_packet(_cert_request())
			while udp.get_available_packet_count() > 0:
				udp.get_packet()
		for dtls: PacketPeerDTLS in links:
			dtls.poll()
			if dtls.get_status() == PacketPeerDTLS.STATUS_CONNECTED and sent[0] < 300:
				sent[0] += 1
				dtls.put_packet(_connect_packet(sent[0]))
	for k in 30:
		noise.call()
		_pump()
		await process_frame
	var friends: Array = []
	for k in 6:
		friends.append(_connect("Box%d" % k))
	await _wait(func() -> bool:
		noise.call()
		return friends.all(func(c: RefCounted) -> bool: return c.state == "home"),
			"joueurs d'une même box pendant l'inondation", 20000)
	_check(sent[0] > 0, "aucune demande inachevée envoyée")
	# Un paquet trop gros : coupé aussitôt.
	var before: int = _server.kicked
	var big := PackedByteArray()
	big.resize(NetRules.MAX_PACKET + 4)
	friends[0]._link._peer.set_target_peer(MultiplayerPeer.TARGET_PEER_SERVER)
	friends[0]._link._peer.put_packet(big)
	await _wait(func() -> bool: return friends[0].lost, "gros paquet", 8000)
	_check(_server.kicked == before + 1 and _server.clients.size() == 5, "gros paquet toléré")
	for dtls: PacketPeerDTLS in links:
		dtls.disconnect_from_peer()
	for client: RefCounted in _extra.duplicate():
		_drop(client)
	await _wait(func() -> bool: return _server.clients.is_empty(), "ménage", 30000)


func _quiet_server(port: int) -> FinderServer:
	var server := FinderServer.new()
	server.log_line = func(_text: String) -> void: pass
	server.settings.players = 2
	server.bots_after = 600.0
	server.start_after = 600.0
	_check(server.open(port, _identity) == OK, "serveur non ouvert sur %d" % port)
	return server


## Relève : l'ancien finit sa partie, les autres passent sur l'autre paire avec leur groupe,
## les nouveaux aussi ; et sans l'ancien, on trouve encore le nouveau.
func _relay() -> void:
	_server.close()
	_server = _quiet_server(_port)
	var next_port := _port + NetRules.PAIR_OFFSET
	var player := _connect("Joueur")
	var other := _connect("Adversaire")
	await _wait(func() -> bool: return player.state == "home" and other.state == "home", "accueil")
	player.search("solo")
	other.search("solo")
	await _wait(func() -> bool: return (_server.rooms.size() == 1
			and _server.rooms[0].state == FinderServer.State.LOADING), "partie sur l'ancien")
	var room: Dictionary = _server.rooms[0]
	for peer: int in room.peers:
		_server.clients[peer].ready = true
	var chief := _connect("Chef")
	await _wait(func() -> bool: return chief.state == "home", "accueil", 8000)
	chief.create_group()
	await _wait(func() -> bool: return chief.code != "", "groupe", 8000)
	var friend := _connect("Copine")
	await _wait(func() -> bool: return friend.state == "home", "accueil", 8000)
	friend.join_group(chief.code)
	await _wait(func() -> bool: return friend.code != "", "groupe rejoint", 8000)
	var code: String = chief.code

	_next_server = _quiet_server(next_port)
	_server.retire(NetRules.PROTOCOL)
	await _wait(func() -> bool: return (_next_server.clients.size() == 2
			and _next_server.groups.get(code, {}).get("peers", []).size() == 2
			and chief.state == "home" and friend.code == code), "groupe passé au nouveau", 20000)
	_check(not chief.over() and not friend.over(), "liaison dite perdue pendant la relève")
	_check(room in _server.rooms and room.state == FinderServer.State.PLAYING
			and _server.clients.size() == 2 and not _server.drained(), "partie en cours coupée")
	var late := _connect("Nouveau")
	await _wait(func() -> bool: return late.state == "home", "nouveau renvoyé", 20000)
	_check(_next_server.clients.size() == 3 and _server.clients.size() == 2,
			"nouvel arrivant resté sur l'ancien")
	late.search("solo")
	await _wait(func() -> bool: return late.state == "room", "salle du nouveau", 8000)
	_check(_server.rooms.size() == 1, "l'ancien a ouvert une salle")
	_end_match(room, _server.clients[room.peers[0]].fighter)
	await _wait(func() -> bool: return _server.drained(), "ancien vidé", 30000)
	await _wait(func() -> bool: return (player.state == "home" and other.state == "home"
			and _next_server.clients.size() == 5), "joueurs de la partie passés au nouveau", 20000)
	_server.close()
	# L'ancien est éteint : l'adresse habituelle mène quand même au nouveau.
	var after := _connect("Apres")
	await _wait(func() -> bool: return after.state == "home" or after.over(), "autre paire", 30000)
	_check(after.state == "home" and _next_server.clients.size() == 6, "nouveau introuvable")
	# Une version que ce client ne parle pas : il est dit périmé, pour se mettre à jour.
	_server = _quiet_server(_port)
	_server.retire(NetRules.PROTOCOL + 1)
	var stale := _connect("Perime")
	await _wait(func() -> bool: return stale.over(), "version périmée", 20000)
	_check(stale.refused == "version", "périmé non signalé : %s" % stale.lost_why)
	# La relève s'arrête : l'ancien reprend les arrivants.
	_server.retire(0)
	var back := _connect("Retour")
	await _wait(func() -> bool: return back.state == "home", "reprise", 20000)
	_check(_server.clients.size() == 1, "l'ancien n'a pas repris")
	for client: RefCounted in _extra.duplicate():
		_drop(client)
	_next_server.close()
	_next_server = null


## Une nouvelle version qui s'arrête sans écouter : l'ancienne continue et ne la reprend pas.
func _failed_successor() -> void:
	var update := ServerUpdate.new()
	update.server = _server
	update.base_port = _port
	update.folder = FOLDER
	update.updater = Updater.new()
	update.updater.store = FOLDER.path_join("maj")
	update.updater.update = {"version": "9.9.9"}
	DirAccess.remove_absolute(update.updater.store.path_join(Boot.BAD))
	_check(not update.is_free(0) and update.is_free(1), "ports libres mal jugés")
	DirAccess.make_dir_recursive_absolute(update.updater.store)
	FileAccess.open(update.updater.store.path_join("9.9.9.pck"), FileAccess.WRITE).store_string("x")
	update._child = OS.create_process(OS.get_executable_path(), ["--headless", "--version"])
	update._deadline = Time.get_ticks_msec() + 30000
	await _wait(func() -> bool:
		update._process(0.0)
		return update._child == 0, "abandon de la nouvelle version", 40000)
	_check(_server.successor == 0 and Boot.bad(update.updater.store) == "9.9.9"
			and not FileAccess.file_exists(update.updater.store.path_join("9.9.9.pck")),
			"version qui ne démarre pas non écartée")
	update.updater.free()
	update.free()


## Relancé à la main alors qu'un serveur tient l'autre paire : il s'arrête.
func _second_server() -> void:
	var pid := OS.create_process(OS.get_executable_path(), ["--headless", "--path",
			ProjectSettings.globalize_path("res://"), "res://src/net/finder_main.tscn", "--",
			"--port=%d" % (_port - NetRules.PAIR_OFFSET), "--sans-upnp", "--sans-maj",
			"--dossier=" + ProjectSettings.globalize_path(FOLDER)])
	await _wait(func() -> bool: return not OS.is_process_running(pid), "arrêt du second serveur", 30000)
	if OS.is_process_running(pid):
		OS.kill(pid)
	else:
		_check(OS.get_process_exit_code(pid) == ServerUpdate.EXIT_BUSY, "second serveur mal arrêté")


## Une demande de connexion ENet que personne n'achèvera.
func _connect_packet(k: int) -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.big_endian = true
	for v: int in [0x8FFF, 1]:
		b.put_u16(v)
	b.put_u8(0x82)
	b.put_u8(0xFF)
	for v: int in [1, k, 0xFFFF]:
		b.put_u16(v)
	for v: int in [1392, 65536, 3, 0, 0, 5000, 2, 2, 1000 + k, 0]:
		b.put_u32(v)
	return b.data_array


func _full_server() -> void:
	_server.settings.players = 4
	_server.max_rooms = 2
	_server.bots_after = 0.0
	_server.start_after = 0.0
	var a := _connect("Proche1")
	await _wait(func() -> bool: return a.state == "home", "accueil", 8000)
	_named("Proche1").address = "10.0.1.1"
	a.search("solo")
	await _wait(func() -> bool: return (_named("Proche1").room != null
			and _named("Proche1").room.state == FinderServer.State.LOADING), "partie du proche")
	var room: Dictionary = _named("Proche1").room
	_named("Proche1").ready = true
	await _wait(func() -> bool: return room.state == FinderServer.State.PLAYING, "en jeu", 8000)
	# Un proche (même adresse) rejoint une salle d'attente ouverte par un autre.
	_server.bots_after = 600.0
	_server.start_after = 600.0
	var other := _connect("Autre")
	var b := _connect("Proche2")
	await _wait(func() -> bool: return other.state == "home" and b.state == "home", "accueil", 8000)
	_named("Autre").address = "10.0.1.2"
	_named("Proche2").address = "10.0.1.1"
	other.search("solo")
	await _wait(func() -> bool: return _named("Autre").room != null, "salle ouverte", 5000)
	b.search("solo")
	await _spin(500)
	_check(_named("Proche2").room != null and _named("Proche2").room == _named("Autre").room,
			"proche refusé d'une salle d'attente")
	_drop(other)
	_drop(b)
	await _wait(func() -> bool: return _server.rooms.size() == 1, "salle vide retirée", 5000)
	# Serveur plein : l'écran de fin du mort n'est pas coupé tout de suite.
	_server.max_rooms = 1
	var sim: RefCounted = room.game.sim
	sim._die(sim.fighters[_named("Proche1").fighter - 1], 0, "mist")
	sim.alive_count -= 1
	room.end_left = 1000.0
	var late := _connect("Suivant")
	await _wait(func() -> bool: return late.state == "home", "accueil", 8000)
	_named("Suivant").address = "10.0.1.3"
	late.search("solo")
	await _spin(1000)
	_check(late.state == "queued" and room in _server.rooms, "écran de fin coupé")
	_named("Proche1").out_at -= int(NetRules.END_SECONDS * 1000.0)
	await _wait(func() -> bool: return not room in _server.rooms, "salle libérée après la fin", 5000)
	for client: RefCounted in _extra.duplicate():
		_drop(client)
	await _wait(func() -> bool: return _server.clients.is_empty() and _server.rooms.is_empty(),
			"ménage", 30000)


func _hostile() -> void:
	# Autre version.
	var old := _connect("Vieux")
	old._greeted = true
	await _wait(func() -> bool: return old._link.is_open(), "liaison")
	var said := PackedStringArray()
	_server.log_line = func(text: String) -> void: said.append(text)
	old._link.send({"k": "hello", "v": NetRules.PROTOCOL - 1, "name": "x", "look": ""})
	await _wait(func() -> bool: return old.refused == "version", "version refusée", 5000)
	_check("\n".join(said).contains("version reçue %d, attendue %d" % [NetRules.PROTOCOL - 1,
			NetRules.PROTOCOL]), "refus absent du journal")
	_server.log_line = func(_text: String) -> void: pass
	_drop(old)
	# Codes devinés au hasard : bloqué, même avec le bon code ensuite.
	var host := _connect("Hote")
	var thief := _connect("Voleur")
	await _wait(func() -> bool: return host.state == "home" and thief.state == "home", "accueil")
	host.create_group()
	await _wait(func() -> bool: return host.code.length() == FinderRules.CODE_LENGTH, "code", 5000)
	for k in FinderRules.BAD_JOINS:
		thief.join_group("AAAAA%d" % k)
	thief.join_group(host.code)
	await _spin(1000)
	_check(thief.code == "" and thief.note == FinderRules.NOTES.blocked, "devinettes non bloquées")
	# Messages d'un autre type et ordres sans droit.
	thief.send({"k": "search", "mode": 7})
	thief.send({"k": "join", "code": 12})
	thief.send({"k": "mode", "v": "duo"})
	thief.send({"k": "start"})
	thief.send({"k": "move", "pos": Vector3.ZERO})
	await _spin(500)
	_check(_server.rooms.is_empty() and _server.clients.size() == 2, "ordre hostile obéi")
	# Déluge d'ordures : expulsé, les autres restent.
	var before: int = _server.kicked
	thief._link._peer.set_target_peer(MultiplayerPeer.TARGET_PEER_SERVER)
	for k in 200:
		thief._link._peer.put_packet("n'importe quoi".to_utf8_buffer())
	await _wait(func() -> bool: return _server.kicked > before and thief.lost, "expulsion", 8000)
	_check(_server.clients.size() == 1, "l'honnête a été expulsé")
	_drop(thief)
	_drop(host)
	# Empreinte différente de celle retenue : refus clair.
	var other := PackedByteArray()
	other.resize(NetRules.PRINT_BYTES)
	var link := EnetLink.new()
	link.connect_invite({"address": "127.0.0.1", "port": _port, "print": other, "pinned": true})
	var spy := FinderClient.new(link, "Espion", "")
	_extra.append(spy)
	await _wait(func() -> bool: return spy.lost, "refus de l'empreinte", 8000)
	_check(spy.changed_print and spy.lost_why.contains("identité"), "message d'identité changée")
	_drop(spy)
