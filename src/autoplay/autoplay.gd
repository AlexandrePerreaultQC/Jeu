extends Node
## Joueurs automatiques pour essayer le réseau (docs/essai-reseau.md) : chacun est un
## joueur ordinaire (finder_client.gd, match_client.gd), sans affichage ni message spécial.
## <jeu> --headless -- --joueurs-auto=8 [--adresse=hôte:port] [--parties=N] [--groupe]
## [--code=ABC123] [--mode=solo] [--secondes=N] [--bilan=fichier] [--veille=fichier] [--fluidite]

const AutoRules := preload("res://src/autoplay/auto_rules.gd")
const AutoBrain := preload("res://src/autoplay/auto_brain.gd")
const AutoFluidity := preload("res://src/autoplay/auto_fluidity.gd")
const AutoClient := preload("res://src/autoplay/auto_client.gd")
const AutoIslands := preload("res://src/autoplay/auto_islands.gd")
const Isle := preload("res://src/net/isle.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const FinderScreen := preload("res://src/ui/finder_screen.gd")
const ServerSearch := preload("res://src/net/server_search.gd")
const ServerList := preload("res://src/net/server_list.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Rules := preload("res://src/game/rules.gd")
const Boot := preload("res://src/boot/boot.gd")

signal finished ## le bilan final est écrit


class Errors extends Logger:
	var count := 0
	var first: Array[String] = []
	var _lock := Mutex.new()

	func _log_error(_function: String, file: String, line: int, code: String, rationale: String,
			_notify: bool, type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		if type == ERROR_TYPE_WARNING:
			return
		_lock.lock()
		count += 1
		if first.size() < 5:
			first.append("%s:%d %s" % [file.get_file(), line, rationale if rationale != "" else code])
		_lock.unlock()


class Seat:
	var name := ""
	var session: FinderClient
	var client: MatchClient
	var brain: AutoBrain
	var game := 0
	var ready := false
	var greeted := false
	var retry_at := 0.0
	var search_at := 0.0


var options := {}   ## vide : lus sur la ligne de commande
var quit_at_end := true
var seats: Array[Seat] = []
var errors := Errors.new()
var matches := {}    ## graine de partie finie -> true
var entered := 0     ## entrées en partie, tous joueurs
var refused := 0     ## positions refusées
var cuts := 0
var failures := 0    ## connexions qui n'ont pas abouti
var peak := 0        ## joueurs connectés en même temps, au plus
var why := ""        ## dernière raison d'échec
var _address := ""
var _target: Array = []
var _print := PackedByteArray() ## empreinte annoncée par la liste
var _choosing: ServerSearch    ## sans « --adresse » : le même choix que le jeu
var _mode := Rules.DEFAULT_MODE
var _parties := 0
var _seconds := 0.0
var _group := false
var _code := ""
var _report := ""
var _watch := ""
var _clock := 0.0
var _connect_at := 0.0
var _report_at := 0.0
var _sample_at := 0.0
var _frames := 0
var _rtt: Array[float] = []
var _rtt_max := 0.0
var _down := 0.0 ## octets reçus
var _up := 0.0
var _online_s := 0.0 ## secondes-joueur connectées
var _islands := AutoIslands.new()
var _clean_at := 0.0
var _done := false
var _fluidity: AutoFluidity ## « --fluidite » : mesurée chez le premier joueur


static func wanted() -> bool:
	return Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool:
		return a.get_slice("=", 0) == AutoRules.FLAG)


static func _command_line() -> Dictionary:
	var out := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			out[arg.get_slice("=", 0).substr(2)] = arg.substr(arg.find("=") + 1) \
					if "=" in arg else ""
	return out


func _ready() -> void:
	OS.add_logger(errors)
	if options.is_empty():
		options = _command_line()
	var count := str(options.get("joueurs-auto", "")).to_int()
	if count > AutoRules.MAX_PLAYERS:
		print("Au plus %d joueurs automatiques" % AutoRules.MAX_PLAYERS)
	count = clampi(count if count > 0 else AutoRules.DEFAULT_PLAYERS, 1, AutoRules.MAX_PLAYERS)
	_address = str(options.get("adresse", ""))
	_target = LobbyScreen.parse_address(_address)
	_mode = str(options.get("mode", _mode))
	if not Rules.MODES.has(_mode):
		_mode = Rules.DEFAULT_MODE
	_parties = str(options.get("parties", "")).to_int()
	_seconds = str(options.get("secondes", "")).to_float()
	_group = options.has("groupe")
	_code = str(options.get("code", "")).to_upper()
	_watch = str(options.get("veille", ""))
	_report = str(options.get("bilan", ""))
	if _report == "":
		var folder := "user://" if OS.has_feature("editor") \
				else OS.get_executable_path().get_base_dir()
		_report = folder.path_join("bilan-bots.txt")
	if options.has("fluidite"):
		_fluidity = AutoFluidity.new()
	Engine.max_fps = AutoRules.MAX_FPS if _fluidity == null else AutoRules.FLUID_FPS
	var tag := randi_range(10, 99)
	for k in count:
		var seat := Seat.new()
		seat.name = "Auto %d-%d" % [tag, k + 1]
		seats.append(seat)
	if _address == "":
		_choosing = ServerSearch.new()
		add_child(_choosing)
		_choosing.start("", "", false, ServerList.url(), FinderScreen.server_address(),
				FinderScreen.saved_choice())
		return
	if _target.is_empty():
		why = "aucune adresse de serveur : ajoutez --adresse=…"
		_finish.call_deferred()
		return
	print("%d joueurs automatiques vers %s. Bilan : %s" % [count, _address,
			ProjectSettings.globalize_path(_report)])


func _process(delta: float) -> void:
	if _done:
		return
	if _choosing != null:
		_pick()
		return
	_clock += delta
	_frames += 1
	if _frames == 10 and quit_at_end:
		Boot.confirm() # le pack de mise à jour monté démarre bien
	_islands.update()
	for seat in seats:
		_step(seat, delta)
	if _clock >= _clean_at:
		_clean_at = _clock + AutoRules.ISLAND_CLEAN_S
		_clean()
	if _fluidity != null:
		_fluidity.frame(seats[0].client, delta)
	_search()
	_measure(delta)
	if _clock >= _report_at:
		_report_at = _clock + AutoRules.REPORT_EVERY_S
		_write(false)
		if _watch != "" and (not FileAccess.file_exists(_watch) or Time.get_unix_time_from_system()
				- FileAccess.get_modified_time(_watch) > AutoRules.WATCH_STALE_S):
			_finish()
	if (_seconds > 0.0 and _clock >= _seconds) or (_parties > 0 and matches.size() >= _parties
			and seats.all(func(s: Seat) -> bool: return s.client == null)):
		_finish()


## Attend le choix automatique du serveur ; son nom remplace l'adresse au bilan.
func _pick() -> void:
	var best := _choosing.winner()
	if best < 0 and not _choosing.done():
		return
	if best >= 0:
		var found: Dictionary = _choosing.candidates[best]
		_target = [found.address, found.port]
		_print = found.print
		_address = found.name
		print("%d joueurs automatiques vers %s. Bilan : %s" % [seats.size(), _address,
				ProjectSettings.globalize_path(_report)])
	else:
		why = _choosing.reason()
	_choosing.close()
	_choosing.queue_free()
	_choosing = null
	if best < 0:
		_finish()


func _step(seat: Seat, delta: float) -> void:
	if seat.session == null:
		if _clock < seat.retry_at or _clock < _connect_at:
			return
		_connect_at = _clock + AutoRules.CONNECT_EVERY_S
		seat.session = FinderClient.open(_target[0], _target[1], seat.name, "", false, _print)
		if seat.session == null:
			why = "adresse invalide"
			failures += 1
			seat.retry_at = _clock + AutoRules.RECONNECT_S
		return
	var session := seat.session
	if seat.client == null or session.game != seat.game:
		session.update()
	else:
		seat.client.update(delta)
	if session.over():
		why = session.refused if session.refused != "" else session.lost_why
		if session.refused == "version":
			why = "le serveur et ce jeu n'ont pas la même version : mettez le jeu à jour"
		if seat.greeted:
			cuts += 1
		else:
			failures += 1
		session.close()
		seat.session = null
		seat.client = null
		seat.greeted = false
		seat.retry_at = _clock + AutoRules.RECONNECT_S
		return
	seat.greeted = seat.greeted or session.state != ""
	if session.in_match and session.game != seat.game:
		_enter(seat)
	elif not session.in_match:
		seat.client = null
		if not session.isle.is_empty(): # annoncée dans la salle : prête avant le départ
			_islands.fetch(session.isle.seed, Isle.settings(session.isle))
	if seat.client != null:
		_play(seat, delta)


func _enter(seat: Seat) -> void:
	entered += 1
	seat.game = seat.session.game
	seat.ready = false
	seat.brain = AutoBrain.new()
	seat.client = AutoClient.new()
	seat.client.setup(seat.session.match_link(), null)
	if _fluidity == null or seat != seats[0]:
		seat.client.pace = null # retard d'affichage : rien n'est affiché
	var brain := seat.brain
	var client := seat.client
	client.position_fixed.connect(func(at: Vector3) -> void:
		if brain.moved:
			refused += 1
		brain.fixed(at))
	client.match_over.connect(func(_winner: int) -> void: matches[client.match_seed] = true)


func _play(seat: Seat, delta: float) -> void:
	var client := seat.client
	if client.island_seed == 0:
		return
	var made := _islands.fetch(client.island_seed, client.settings)
	if made.is_empty():
		return
	if not seat.ready:
		seat.ready = true
		seat.session.send({"k": "ready"})
	seat.brain.island = made[0]
	seat.brain.act(client, made[1], delta)


## Oublie les îles que plus personne ne joue ni n'attend.
func _clean() -> void:
	var used := {}
	for seat in seats:
		if seat.client != null and seat.client.island_seed != 0:
			used[AutoIslands.key(seat.client.island_seed, seat.client.settings)] = true
		if seat.session != null and not seat.session.isle.is_empty():
			var isle: Dictionary = seat.session.isle
			used[AutoIslands.key(isle.seed, Isle.settings(isle))] = true
	_islands.keep_only(used)


## Relance les recherches : chacun pour soi, ou le chef quand tout le groupe est revenu.
func _search() -> void:
	if _parties > 0 and matches.size() >= _parties:
		return
	if _group and _code == "":
		var chief := seats[0].session
		if chief == null or chief.state != "home":
			return
		if chief.code == "":
			if _clock >= seats[0].search_at:
				seats[0].search_at = _clock + AutoRules.RETRY_SEARCH_S
				chief.create_group()
			return
		var all := true
		for k in range(1, seats.size()):
			var mate := seats[k].session
			all = all and mate != null and mate.state == "home" and mate.code == chief.code
			if mate != null and mate.state == "home" and mate.code != chief.code \
					and _clock >= seats[k].search_at:
				seats[k].search_at = _clock + AutoRules.RETRY_SEARCH_S
				mate.join_group(chief.code)
		if all and _clock >= seats[0].search_at:
			seats[0].search_at = _clock + AutoRules.RETRY_SEARCH_S
			chief.search(_mode)
		return
	for seat in seats:
		var session := seat.session
		if session == null or session.state != "home" or _clock < seat.search_at:
			continue
		seat.search_at = _clock + AutoRules.RETRY_SEARCH_S
		if _code == "": # seul
			session.search(_mode)
		elif session.code != _code: # dans le groupe d'une personne : son chef lance
			session.join_group(_code)


## Délai (ENet) et débit, par les compteurs de la liaison.
func _measure(delta: float) -> void:
	if _clock < _sample_at:
		return
	var span := 1.0
	_sample_at = _clock + span
	var online := 0
	for seat in seats:
		var link: Variant = seat.session.get("_link") if seat.session != null else null
		if link == null or not link.is_open():
			continue
		online += 1
		var peer: ENetMultiplayerPeer = link.get("_peer")
		var rtt := peer.get_peer(MultiplayerPeer.TARGET_PEER_SERVER).get_statistic(
				ENetPacketPeer.PEER_ROUND_TRIP_TIME)
		_rtt.append(rtt)
		_rtt_max = maxf(_rtt_max, rtt)
		_down += peer.host.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_DATA)
		_up += peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA)
		_online_s += span
	peak = maxi(peak, online)
	if _rtt.size() > 4000:
		_rtt = _rtt.slice(_rtt.size() - 2000)


func summary() -> Dictionary:
	var online := seats.filter(func(s: Seat) -> bool: return s.session != null and s.greeted).size()
	var mean := 0.0
	for v in _rtt:
		mean += v / _rtt.size()
	return {"connected": online, "peak": peak, "asked": seats.size(), "entered": entered,
			"matches": matches.size(), "rtt": mean, "rtt_max": _rtt_max,
			"down": _down / 1024.0 / maxf(_online_s, 1.0), "up": _up / 1024.0 / maxf(_online_s, 1.0),
			"refused": refused, "cuts": cuts, "failures": failures, "errors": errors.count}


func _write(last: bool) -> void:
	var s := summary()
	var lines: Array[String] = ["Joueurs automatiques vers %s, depuis %d s" % [_address, int(_clock)],
			"Joueurs connectés : %d sur %d (au plus %d)" % [s.connected, s.asked, s.peak],
			"Parties finies : %d (entrées en partie : %d)" % [s.matches, s.entered],
			"Délai réseau : %d ms en moyenne, %d au pire" % [int(s.rtt), int(s.rtt_max)],
			"Débit par joueur : %.1f Ko/s reçus, %.1f Ko/s envoyés" % [s.down, s.up],
			"Positions refusées : %d" % s.refused,
			"Coupures : %d ; connexions échouées : %d" % [s.cuts, s.failures],
			"Erreurs : %d" % s.errors]
	if _fluidity != null:
		lines.append_array(_fluidity.lines())
	if why != "":
		lines.append("Dernier problème : " + why)
	lines.append_array(errors.first)
	if last:
		lines.append("fin=oui")
	var text := "\n".join(lines) + "\n"
	var file := FileAccess.open(_report, FileAccess.WRITE)
	if file != null:
		file.store_string(text)
		file.close()
	print(text)


func _finish() -> void:
	if _done:
		return
	_done = true
	_write(true)
	_islands.close()
	if _fluidity != null:
		_fluidity.close()
	for seat in seats:
		if seat.session != null:
			seat.session.close()
	OS.remove_logger(errors)
	finished.emit()
	if quit_at_end:
		Boot.release()
		get_tree().quit()
