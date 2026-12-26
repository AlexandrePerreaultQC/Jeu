extends SceneTree
## Images des autels et des pouvoirs.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/capture_powers.gd -- --seed=1 --out=captures

const Player := preload("res://src/player/player.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")

var _out := "captures"
var _seed := 1


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var data = load("res://src/world/island_generator.gd").generate(_seed)
	var view := SubViewport.new()
	view.size = Vector2i(960, 540)
	view.msaa_3d = Viewport.MSAA_2X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var island: Node3D = load("res://src/world/island_view.gd").new()
	view.add_child(island)
	island.build(data)
	var client = load("res://src/net/match_client.gd").new()
	var player = Player.new()
	player.data = data
	player.local_control = false
	view.add_child(player)
	var powers: Node3D = load("res://src/view/power_view.gd").new()
	view.add_child(powers)
	powers.setup(data, client, player)
	var camera := Camera3D.new()
	camera.fov = 65.0
	camera.far = 4000.0
	view.add_child(camera)
	var altars := AltarPlan.make(data)
	var shot := {}
	for k in altars.size():
		var key: String = altars[k].power
		if shot.has(key):
			continue
		shot[key] = true
		var at: Vector3 = altars[k].pos
		client.my_id = 1
		client.me.alive = true
		client.me.power = key
		client.me.sprint_left = 3.0 if key == "sprint" else 0.0
		client.me.cast_left = 0.5 if key == "fire" else 0.0
		client.me.channel = 1.0 if key == "leap" else -1.0
		player.place(at + Vector3(2.6, 0.3, 1.2), at)
		camera.position = at + Vector3(7.5, 4.5, 7.5)
		camera.look_at(at + Vector3.UP * 1.4)
		camera.current = true
		if key == "fire":
			client.fireball_fired.emit(1, at + Vector3(-4, 2.0, 3), Vector3(0.2, 0, 0.1).normalized())
			client.fireball_ended.emit(2, at + Vector3(-3.5, 1.0, -1.5))
		for n in 8:
			if key == "sprint":
				player.global_position = at + Vector3(4.6 - n * 0.3, 0.3, -0.5 + n * 0.25)
			await process_frame
		await RenderingServer.frame_post_draw
		view.get_texture().get_image().save_png("%s/autel_%s.png" % [_out, key])
	quit()
