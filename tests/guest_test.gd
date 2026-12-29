extends SceneTree
## Un invité par le vrai jeu (main.gd), face à une salle tenue par le test : il ne marche pas
## tant que la partie n'a pas commencé ; figé pendant la fin et la relance, il change d'île.
## godot --headless --path . -s tests/guest_test.gd -- --port=7856

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Isle := preload("res://src/net/isle.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _room := Room.new()
var _host: RoomClient
var _main: Node


func _initialize() -> void:
	_run()


func _check(ok: bool, message: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)
	return ok


func _finish() -> void:
	if _main != null:
		_main.leave_network()
	_room.close()
	print("RÉSUMÉ : invité en partie, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _step() -> void:
	_room.poll()
	_room.tick()
	_room.flush()
	_host.update()
	await process_frame


func _until(condition: Callable, what: String) -> bool:
	var end := Time.get_ticks_msec() + 60000
	while not condition.call():
		if Time.get_ticks_msec() > end:
			_check(false, "trop long : " + what)
			return false
		await _step()
	return true


func _launch(island: RefCounted) -> void:
	_host.send({"k": "start"})
	var server := MatchServer.new()
	server.start(island, 3, _room.humans(), "solo")
	_room.begin(server)


func _run() -> void:
	OS.add_logger(_errors)
	var port := 7856
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			port = arg.substr(7).to_int()
	var islands := [IslandGenerator.generate(1), IslandGenerator.generate(2)]
	if not _check(_room.open(port) == OK, "écoute impossible"):
		_finish()
		return
	_host = RoomClient.new(_room.local_link(), "Alix", "")
	_host.update()
	_room.set_isle(Isle.of(1, {})) # annoncée : l'invité la génère en attendant
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	_main.early_island = true
	root.add_child(_main)
	await process_frame
	_main.join_game("Bob", "127.0.0.1", port)
	if not await _until(func() -> bool: return _room.members.size() == 2, "arrivée"):
		_finish()
		return
	if not await _until(func() -> bool: return not _main._at_hand(_room.isle).is_empty(), "île générée pendant l'attente"):
		_finish()
		return
	var ready: RefCounted = _main._at_hand(_room.isle).data
	var asked := Time.get_ticks_msec()
	_launch(islands[0])
	# L'hôte n'est pas prêt : la partie attend, l'invité a son île.
	if not await _until(func() -> bool: return _main.player != null, "île de l'invité"):
		_finish()
		return
	print("invité en jeu %.1f s après le lancement" % ((Time.get_ticks_msec() - asked) / 1000.0))
	_check(_main.data == ready and _main.client.island_matches(), "l'invité reprend l'île déjà prête")
	for k in 20:
		await _step()
	var start: Vector3 = _main.player.global_position
	var key := InputEventKey.new()
	key.keycode = KEY_W
	key.physical_keycode = KEY_W
	key.pressed = true
	Input.parse_input_event(key)
	var until := Time.get_ticks_msec() + 800
	while Time.get_ticks_msec() < until:
		await _step()
	var walked := Vector2(_main.player.global_position.x - start.x,
			_main.player.global_position.z - start.z).length()
	_check(_room.server.sim.tick == 0 and walked < 0.05, "marche pendant l'attente : %.1f m" % walked)
	_host.send({"k": "ready"})
	await _until(func() -> bool: return _main.player.global_position.distance_to(start) > 1.0,
			"marche après le départ")
	# L'invité se fige ; l'hôte finit et relance.
	_main.process_mode = Node.PROCESS_MODE_DISABLED
	_room.finish() # annonce une île au hasard, mais la partie sera sur une autre : la bonne l'emporte
	_host.update()
	_launch(islands[1])
	for k in 20:
		await _step()
	_main.process_mode = Node.PROCESS_MODE_INHERIT
	var renewed := func() -> bool:
		return _main.data != null and _main.data.seed_value == 2 and _main.player != null \
				and _room.members[1].ready
	await _until(renewed, "nouvelle île chez l'invité")
	_finish()
