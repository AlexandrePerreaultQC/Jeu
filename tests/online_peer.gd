extends SceneTree
## Un joueur dans son propre processus, lancé par online_test.gd : il rejoint par l'écran du
## jeu (main.gd), marche, puis part (--role=quitter) ou attend que l'hôte ferme.

const ErrorCounter := preload("res://tests/error_counter.gd")

const LIMIT_MS := 150000
## Écrit par online_test.gd quand celui qui reste marche : l'autre peut partir. Avant, sur une machine chargée, celui qui
## reste finissait de charger après ce départ et comptait un joueur de moins.
const LEAVE := "user://pair_partir"

var _errors := ErrorCounter.new()
var _role := "stayer"
var _port := 7795
var _code := ""
var _main: Node
var _start := 0


func _initialize() -> void:
	_run()


func _wait(condition: Callable, what: String) -> void:
	while not condition.call():
		if Time.get_ticks_msec() - _start > LIMIT_MS:
			_end(false, "trop long : " + what)
			await create_timer(100.0).timeout
		await process_frame


func _end(ok: bool, message := "") -> void:
	if message != "":
		print("PAIR %s : %s" % [_role, message])
	if _errors.count > 0:
		print("PAIR %s : %d erreur(s) de script" % [_role, _errors.count])
	quit(0 if ok and _errors.count == 0 else 1)


func _run() -> void:
	OS.add_logger(_errors)
	_start = Time.get_ticks_msec()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--role="):
			_role = arg.substr(7)
		elif arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
		elif arg.begins_with("--code="):
			_code = arg.substr(7)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await process_frame
	_main.join_game("Pair " + _role, "127.0.0.1", 0, _code)
	await _wait(func() -> bool: return _main.player != null and _main.client.time > 1.0, "partie")
	if _main.client.names.size() != 3:
		_end(false, "noms : %s" % _main.client.names)
		return
	if _role == "quitter":
		await _wait(func() -> bool: return FileAccess.file_exists(LEAVE), "signal du départ")
		_end(true)
		return
	var key := InputEventKey.new()
	key.keycode = KEY_W
	key.physical_keycode = KEY_W
	key.pressed = true
	Input.parse_input_event(key)
	await _wait(func() -> bool: return _main.client == null, "retour à la salle")
	if _main.session == null or _main.session.players.size() != 2 or not _main.lobby.visible:
		_end(false, "salle après la partie")
		return
	await _wait(func() -> bool: return _main.session == null, "fermeture par l'hôte")
	_end(_main.lobby != null and _main.lobby.visible and _main.player == null, "")
