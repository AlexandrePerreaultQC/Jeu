extends SceneTree
## Un joueur dans son propre processus, lancé par finder_test.gd : il passe par le jeu
## (main.gd et l'écran « Trouver une partie »). --role=chef, ami ou solo.

const ErrorCounter := preload("res://tests/error_counter.gd")

const LIMIT_MS := 280000
const CODE_FILE := "user://finder_code.txt"

var _errors := ErrorCounter.new()
var _role := "solo"
var _port := 7870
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


func _state() -> String:
	return _main.session.state if _main.session != null else ""


func _playing() -> bool:
	return _main.player != null and _main.client != null and _main.client.time > 1.0


func _texts(node: Node) -> String:
	var out := ""
	if node is Label or node is Button:
		out += node.text + "\n"
	for child in node.get_children():
		out += _texts(child)
	return out


func _check_hidden() -> bool:
	var client: RefCounted = _main.client
	if client.names.size() != client.fighter_count:
		_end(false, "noms : %d sur %d" % [client.names.size(), client.fighter_count])
		return false
	for info: Dictionary in client.fighters.values():
		if info.has("human"):
			_end(false, "« human » envoyé au joueur")
			return false
	return true


func _run() -> void:
	OS.add_logger(_errors)
	_start = Time.get_ticks_msec()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--role="):
			_role = arg.substr(7)
		elif arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await process_frame
	_main.find_game()
	var screen: Node = _main.lobby
	screen.show_custom()
	screen._name_field.text = "Pair " + _role
	screen._server_field.text = "127.0.0.1:%d" % _port
	screen.connect_to_server()
	await _wait(func() -> bool: return _state() == "home", "accueil du serveur")
	if _role == "chef":
		_main.session.create_group()
		await _wait(func() -> bool: return _main.session.code != "", "code du groupe")
		var file := FileAccess.open(CODE_FILE + ".tmp", FileAccess.WRITE)
		file.store_string(_main.session.code)
		file.close()
		DirAccess.rename_absolute(CODE_FILE + ".tmp", CODE_FILE)
		await _wait(func() -> bool: return _main.session.players.size() == 2, "l'ami")
		_main.session.search("duo")
	else:
		await _wait(func() -> bool: return FileAccess.file_exists(CODE_FILE), "code")
		if _role == "ami":
			_main.session.join_group(FileAccess.get_file_as_string(CODE_FILE).to_lower())
			await _wait(func() -> bool: return _main.session.code != "", "groupe rejoint")
		else:
			await create_timer(2.0).timeout
			_main.session.search("duo")
	await _wait(func() -> bool: return _state() == "room", "salle")
	var counts := {}
	while _state() == "room":
		counts[_main.session.players.size()] = true
		if _texts(screen).to_lower().contains("bot"):
			_end(false, "le mot « bot » est à l'écran")
			return
		await process_frame
	if counts.size() < 3:
		_end(false, "remplissage d'un coup : %s" % [counts.keys()])
		return
	await _wait(_playing, "partie")
	if not _check_hidden():
		return
	if _role == "solo":
		_main.leave_network()
		_end(true, "parti en pleine partie")
		return
	var friend := "Pair " + ("ami" if _role == "chef" else "chef")
	var mates: Array = _main.client.names.keys().filter(
			func(id: int) -> bool: return _main.client.is_ally(id))
	if mates.size() != 1 or _main.client.names[mates[0]] != friend:
		_end(false, "allié : %s" % [mates])
		return
	await _wait(func() -> bool: return _main.client == null and _state() == "home", "fin de partie")
	if _main.session.players.size() != 2 or not _main.lobby.visible or _main.player != null:
		_end(false, "groupe après la partie : %d" % _main.session.players.size())
		return
	if _role == "chef":
		await create_timer(1.0).timeout
		_main.session.search("solo")
	await _wait(_playing, "seconde partie")
	if not _check_hidden():
		return
	_main.leave_network()
	_end(true, "deux parties")
