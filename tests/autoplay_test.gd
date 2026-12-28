extends SceneTree
## Joueurs automatiques (docs/essai-reseau.md) : un serveur ici, trois joueurs qui s'y
## connectent, entrent en partie, bougent, et un bilan écrit.
## godot --headless --path . -s tests/autoplay_test.gd -- --port=7806

const FinderServer := preload("res://src/net/finder_server.gd")
const Autoplay := preload("res://src/autoplay/autoplay.gd")

const PLAYERS := 3
const PLAY_S := 12.0 ## secondes de jeu observées
const LIMIT_MS := 240000

var _failures := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, message: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _run() -> void:
	var port := 7806
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			port = arg.substr(7).to_int()
	var server := FinderServer.new()
	server.log_line = func(_text: String) -> void: pass
	server.bots_after = 1.0
	server.start_after = 4.0
	server.settings["players"] = 8
	DirAccess.make_dir_recursive_absolute("user://autoplay_test")
	_check(server.open(port, FinderServer.identity("user://autoplay_test")) == OK, "serveur")
	var bots := Autoplay.new()
	bots.quit_at_end = false
	bots.options = {"joueurs-auto": str(PLAYERS), "adresse": "127.0.0.1:%d" % port,
			"groupe": "", "bilan": "user://bilan-test.txt"}
	root.add_child(bots)
	var end := Time.get_ticks_msec() + LIMIT_MS
	var starts := {} ## siège -> première position
	var far := {}
	var playing_since := 0
	while Time.get_ticks_msec() < end and (playing_since == 0
			or Time.get_ticks_msec() - playing_since < PLAY_S * 1000.0):
		server.poll()
		server.tick_matches()
		for k in bots.seats.size():
			var seat: RefCounted = bots.seats[k]
			if seat.brain == null or not seat.brain.moved:
				continue
			if not starts.has(k):
				starts[k] = seat.brain.pos
			far[k] = maxf(far.get(k, 0.0), seat.brain.pos.distance_to(starts[k]))
		if playing_since == 0 and starts.size() == PLAYERS:
			playing_since = Time.get_ticks_msec()
		await process_frame
	var s := bots.summary()
	_check(s.entered == PLAYERS, "entrés en partie : %d" % s.entered)
	_check(starts.size() == PLAYERS and far.values().all(func(d: float) -> bool: return d > 8.0),
			"déplacements : %s" % [far])
	_check(s.connected == PLAYERS and s.cuts == 0, "connectés %d, coupures %d"
			% [s.connected, s.cuts])
	# Un départ peut coûter une correction à chacun ; au-delà, la marche est mal simulée.
	_check(s.refused <= PLAYERS * 2, "positions refusées : %d" % s.refused)
	_check(s.errors == 0, "erreurs : %s" % [bots.errors.first])
	bots._finish()
	_check(FileAccess.get_file_as_string("user://bilan-test.txt").contains("fin=oui"), "bilan")
	server.close()
	print("RÉSUMÉ autoplay : %s ; refus %d ; %s" % ["OK" if _failures == 0 else "ÉCHEC",
			s.refused, far.values()])
	quit(0 if _failures == 0 else 1)
