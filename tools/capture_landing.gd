extends SceneTree
## Images de l'arrivée en barque.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_landing.gd -- --seed=1 --out=captures

var _main: Node
var _out := "captures"


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.substr(6)
	DirAccess.make_dir_recursive_absolute(_out)
	_run.call_deferred()


func _wait(seconds: float) -> void:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		await process_frame


func _shot(name: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(_out.path_join(name + ".png"))
	print("image : " + name)


func _run() -> void:
	_main = load("res://src/main.tscn").instantiate()
	_main.beach_choice = true
	_main.match_mode = "trio"
	root.add_child(_main)
	while _main.player == null or _main.client == null:
		await process_frame
	await _wait(1.0)
	await _shot("plage_0_vide")
	var landing: RefCounted = _main.server.landing
	_main.client.send_beach(2)
	while landing.left > 18.0: # le rendu logiciel fait avancer lentement
		await process_frame
	await _wait(1.0)
	await _shot("plage_1_choix")
	while landing.phase == 0:
		await process_frame
	await _wait(2.0)
	await _shot("plage_2_barque")
	_main.client.send_skip()
	await _wait(2.0)
	await _shot("plage_3_debarque")
	quit()
