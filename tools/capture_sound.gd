extends SceneTree
## Images de l'écran de départ et des réglages du son.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_sound.gd -- --out=captures

var _out := "captures"


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.substr(6)
	DirAccess.make_dir_recursive_absolute(_out)
	_run()


func _shot(name: String) -> void:
	for k in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, name])


func _run() -> void:
	await process_frame
	for size: Vector2i in [Vector2i(1280, 720), Vector2i(1920, 1080)]:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_size(size)
		root.size = size
		var main: Node = load("res://src/main.tscn").instantiate()
		main.ask_mode = true
		root.add_child(main)
		await _shot("son_menu_%d" % size.y)
		main._show_sound()
		await _shot("son_reglages_%d" % size.y)
		main._sound_panel.mute.button_pressed = true
		await _shot("son_coupe_%d" % size.y)
		main.free()
		main = load("res://src/main.tscn").instantiate()
		main.ask_mode = true
		main.first_time = true
		root.add_child(main)
		await _shot("son_menu_premiere_%d" % size.y)
		main.free()
	quit()
