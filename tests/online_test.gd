extends SceneTree
## De bout en bout, avec trois processus : l'hôte ici, deux joueurs lancés à part, tous par
## le jeu lui-même (main.gd) sur 127.0.0.1.
## godot --headless --path . -s tests/online_test.gd -- --port=7795

const ErrorCounter := preload("res://tests/error_counter.gd")
const Room := preload("res://src/net/room.gd")
const Peer := preload("res://tests/online_peer.gd")

const LIMIT_MS := 180000

var _errors := ErrorCounter.new()
var _port := 7795
var _failures := 0
var _checks := 0
var _main: Node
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


func _wait(condition: Callable, what: String) -> bool:
	var end := Time.get_ticks_msec() + 90000
	while not condition.call():
		if Time.get_ticks_msec() > end or Time.get_ticks_msec() - _start > LIMIT_MS:
			_check(false, "trop long : " + what)
			_finish()
			await create_timer(100.0).timeout
		await process_frame
	return true


func _finish() -> void:
	for role: String in _pids:
		if OS.is_process_running(_pids[role]):
			OS.kill(_pids[role])
	print("RÉSUMÉ : partie en réseau à 3 processus, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _spawn(role: String) -> void:
	_pids[role] = OS.create_process(OS.get_executable_path(), ["--headless", "--path",
			ProjectSettings.globalize_path("res://"), "--log-file", "user://pair_%s.log" % role,
			"-s", "tests/online_peer.gd", "--", "--role=" + role, "--port=%d" % _port,
			"--code=" + _main.invite_code()])


func _ended(role: String) -> void:
	await _wait(func() -> bool: return not OS.is_process_running(_pids[role]), "fin de " + role)
	if not _check(OS.get_process_exit_code(_pids[role]) == 0, "le joueur %s a échoué" % role):
		var log := FileAccess.get_file_as_string("user://pair_%s.log" % role)
		for line in log.split("\n"):
			if line.contains("PAIR") or line.contains("ERROR"):
				print(line)


func _run() -> void:
	OS.add_logger(_errors)
	_start = Time.get_ticks_msec()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	_main.threaded_match = true # comme le vrai jeu
	root.add_child(_main)
	await process_frame
	_main.host_game("Hôte du test", _port) # « hôte » réservé au début : devient « Joueur »
	if not _check(_main.room != null, "salle non ouverte"):
		_finish()
		return
	DirAccess.remove_absolute(Peer.LEAVE)
	_spawn("stayer")
	await _wait(func() -> bool: return _main.session.players.size() == 2, "premier joueur")
	_spawn("quitter")
	await _wait(func() -> bool: return _main.session.players.size() == 3, "second joueur")
	_main.session.send({"k": "mode", "v": "duo"})
	_main.session.send({"k": "start"})
	await _wait(func() -> bool: return _main.player != null and _main.server != null, "île de l'hôte")
	var sim: RefCounted = _main.server.sim
	_check(sim.mode == "duo" and sim.fighters[1].human and sim.fighters[2].human
			and not sim.fighters[3].human, "joueurs de la partie")
	var spawn: Vector3 = sim.fighters[1].pos
	await _wait(func() -> bool: return sim.tick > 0, "début des tics")
	_check(_main.room.state == Room.State.PLAYING, "état de la salle")
	await _wait(func() -> bool: return sim.fighters[1].pos.distance_to(spawn) > 0.5, "départ de celui qui reste")
	FileAccess.open(Peer.LEAVE, FileAccess.WRITE).close()
	await _ended("quitter")
	await _wait(func() -> bool: return not sim.fighters[2].human, "remplacement par un bot")
	await _wait(func() -> bool: return sim.fighters[1].pos.distance_to(spawn) > 2.5, "marche à distance")
	_check(sim.fighters[1].human and sim.fighters[1].alive, "le joueur resté a disparu")
	# L'hôte arrête la partie (deux appuis sur R) : retour à la salle.
	_main._restart_pressed()
	_main._restart_pressed()
	await _wait(func() -> bool: return _main.client == null and _main.lobby.visible, "retour à la salle")
	_check(_main.room.state == Room.State.LOBBY and _main.session.players.size() == 2
			and _main.player == null, "salle après la partie")
	for k in 30:
		await process_frame
	_main.leave_network()
	await _ended("stayer")
	_check(_main.room == null and _main.session == null and _main._menu != null, "retour à l'accueil")
	_finish()
