extends SceneTree
## Images du jeu à la manette, tout commandé par des appuis fabriqués : menu, options,
## saisie d'un nom, commandes ; avec --partie, une partie d'entraînement.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_pad.gd -- --out=captures [--partie]

const Controls := preload("res://src/player/controls.gd")

var _out := "captures"
var _main: Node


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_run()


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await _frames(20)
	Input.joy_connection_changed.emit(0, true)
	if not "--partie" in OS.get_cmdline_user_args():
		await _menus()
		quit()
		return
	await _match()
	quit()


func _menus() -> void:
	await _shot("manette_menu", 10)
	await _tap(JOY_BUTTON_DPAD_DOWN)
	await _shot("manette_menu_bas", 10)
	await _tap(JOY_BUTTON_START)
	await _shot("manette_commandes", 10)
	await _tap(JOY_BUTTON_B)
	await _frames(5)
	_main.show_network_form(false)
	await _shot("manette_reseau", 10)
	for control in root.find_children("*", "LineEdit", true, false):
		if control.is_visible_in_tree() and control.editable:
			_pad().menu.current = control
			break
	await _tap(JOY_BUTTON_A)
	await _shot("manette_clavier", 10)
	await _tap(JOY_BUTTON_B)
	await _tap(JOY_BUTTON_B)
	await _shot("manette_retour", 10)


func _match() -> void:
	_main._menu.queue_free()
	_main._menu = null
	_main.training = true
	_main.new_island(2)
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	await _frames(30)
	print("souris prise : ", Input.mouse_mode == Input.MOUSE_MODE_CAPTURED)
	var from: Vector3 = _main.player.global_position
	var yaw: float = _main.player._yaw.rotation.y
	_axis(JOY_AXIS_LEFT_Y, -1.0)
	_axis(JOY_AXIS_RIGHT_X, 0.6)
	await _frames(40)
	print("marché : %.1f m, tourné : %.2f rad" % [from.distance_to(_main.player.global_position),
			_main.player._yaw.rotation.y - yaw])
	_axis(JOY_AXIS_LEFT_Y, 0.0)
	_axis(JOY_AXIS_RIGHT_X, 0.0)
	await _shot("manette_partie", 10)


func _pad() -> Node:
	return _main.get_children().filter(func(n: Node) -> bool: return n.has_method("_wake"))[0]


func _axis(axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)


func _tap(index: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = index
		event.pressed = down
		Input.parse_input_event(event)
		await _frames(3)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


func _shot(name: String, wait: int) -> void:
	await _frames(wait)
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, name])
