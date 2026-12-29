extends SceneTree
## La salle d'attente à toutes les tailles de fenêtre : lancer et sortir restent à l'écran, même
## quand les explications s'allongent, et deux Échap en sortent.
## godot --headless --path . -s tests/lobby_fit_test.gd [-- --image=dossier]

const ErrorCounter := preload("res://tests/error_counter.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")

const SIZES := [Vector2i(1600, 900), Vector2i(2433, 1370), Vector2i(1366, 768), Vector2i(1280, 720),
		Vector2i(1024, 600), Vector2i(3440, 1440), Vector2i(800, 1200)]
const BASE := Vector2i(1600, 900) ## project.godot
const LONG := "RÉSEAU LOCAL SEULEMENT : saisissez votre adresse publique (ou Radmin), puis Entrée.\nVotre box ne répond pas à l'ouverture automatique (UPnP). Redirigez les ports UDP 7777 et 7778 vers ce PC, ou utilisez Radmin VPN."
const PLACES := "Même réseau : ils ajoutent l'adresse 172.17.0.1:7777 ou 172.18.0.1:7777 ou 172.19.0.1:7777 ou 192.168.1.148:7777"

var _errors := ErrorCounter.new()
var _started := false
var _failures := 0


func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	root.content_scale_size = BASE
	for size: Vector2i in SIZES:
		root.size = size
		await _test_room(size, true)
		await _test_room(size, false)
	await _test_escape()
	await _test_again()
	print("RÉSUMÉ lobby_fit_test : %d échec(s), %d erreur(s)" % [_failures, _errors.count])
	quit(1 if _failures + _errors.count > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC salle : ", what)


func _open(host: bool) -> LobbyScreen:
	var screen := LobbyScreen.new()
	root.add_child(screen)
	screen.show_room([{"id": 1, "name": "Zoé", "look": 0}], 0, "solo", 7777 if host else 0)
	return screen


func _test_room(size: Vector2i, host: bool) -> void:
	var screen := _open(host)
	await process_frame
	if host: # les explications arrivent après coup, comme la réponse de la box
		screen._room.address.text = PLACES
		screen.show_invite("AAAAA-BBBBB-CCCCC-DDDDD-EEEEE-FFFFF-GGGG", LONG, true, true)
	for turn in 4:
		await process_frame
	var view := Rect2(Vector2.ZERO, screen._back.size)
	for button: Button in screen._foot.find_children("*", "Button", true, false):
		_check(view.encloses(button.get_global_rect()), "%s : « %s » hors de l'écran (%s)" % [size, button.text, button.get_global_rect()])
	_check(view.encloses(screen._frame.get_global_rect()), "%s : le cadre dépasse (%s)" % [size, screen._frame.get_global_rect()])
	_check(screen._scroll.size.y > 200.0 or not host, "%s : il ne reste rien à lire" % size)
	if host and size == BASE:
		for button: Button in screen._room.modes.values():
			_check(screen._scroll.get_global_rect().encloses(button.get_global_rect()), "à la taille habituelle, « %s » est caché" % button.text)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--image=") and host:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(arg.substr(8).path_join("salle_%dx%d.png" % [size.x, size.y]))
	screen.free()


func _test_escape() -> void:
	var screen := _open(true)
	var gone := [0]
	screen.left.connect(func() -> void: gone[0] += 1)
	await process_frame
	await _press_escape()
	_check(gone[0] == 0 and screen._leave.text != "Fermer la salle", "un seul Échap ferme la salle, ou rien ne le dit")
	await _press_escape()
	_check(gone[0] == 1, "deux Échap ne ferment pas la salle")
	screen.free()


## Refait dans la même image, à la même taille : il doit rester visible.
func _test_again() -> void:
	var screen := LobbyScreen.new()
	root.add_child(screen)
	for text in ["Connexion…", "Connexion."]:
		screen.show_waiting(text)
	for turn in 3:
		await process_frame
	_check(screen._scroll.size.y >= screen._box.get_combined_minimum_size().y, "un écran refait est vide")
	screen.free()


func _press_escape() -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.keycode = KEY_ESCAPE
		event.pressed = down
		root.push_input(event)
	await process_frame
