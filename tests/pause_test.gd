extends SceneTree
## Menu en cours de partie, dans la vraie scène : Échap l'ouvre et le referme, le personnage
## s'arrête, « Carte » ouvre la carte, « Quitter » demande deux appuis et rend l'écran de
## départ ; la mini-carte suit le joueur.
##   godot --headless --path . -s tests/pause_test.gd

var _main: Node
var _checks := 0
var _failures := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, text: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC menu en partie : ", text)


func _press(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		Input.parse_input_event(event)


func _frames(count: int) -> void:
	for k in count:
		await physics_frame
		await process_frame


func _loaded() -> void:
	while _main._thread != null or _main.player == null:
		await process_frame
	await _frames(5)


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	var pause: CanvasLayer = _main._pause
	_check(not pause.visible, "menu ouvert sans rien demander")
	var map: Control = _main._hud._minimap
	_check(map.visible and map.place(Vector2(_main.player.global_position.x,
			_main.player.global_position.z)).distance_to(map.size * 0.5) < 1.0, "mini-carte mal centrée")

	_press(KEY_ESCAPE)
	await _frames(3)
	_check(pause.visible and _main.player.input_blocked, "Échap n'ouvre pas le menu")
	_press(KEY_ESCAPE)
	await _frames(3)
	_check(not pause.visible and not _main.player.input_blocked, "Échap ne referme pas le menu")

	_press(KEY_ESCAPE)
	await _frames(3)
	pause.map_requested.emit()
	await _frames(3)
	_check(not pause.visible and _main._hud._map_root.visible, "« Carte » n'ouvre pas la carte")
	_main._hud.toggle_map()

	_press(KEY_ESCAPE)
	await _frames(3)
	pause._quit.pressed.emit()
	_check(pause.visible and _main._menu == null, "quitté au premier appui")
	pause._quit.pressed.emit()
	await _frames(5)
	_check(not pause.visible and _main._menu != null and _main._hud == null, "pas de retour à l'écran de départ")
	_press(KEY_ESCAPE)
	await _frames(3)
	_check(not pause.visible, "le menu de partie s'ouvre sur l'écran de départ")
	print("RÉSUMÉ : menu en partie, %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)
