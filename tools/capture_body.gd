extends SceneTree
## Gros plans des personnages : le joueur, des combattants à chaque niveau d'armure et des
## habitants, de face, de trois quarts et de dos.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/capture_body.gd -- --out=captures/beaute

const Player := preload("res://src/player/player.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")

const RESIDENTS := ["farmer", "militia", "merchant", "soldier", "bandit", "castle_guard"]


func _initialize() -> void:
	_run()


func _run() -> void:
	var out := "captures/beaute"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(out)
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1600, 900)
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 205, 0)
	sun.light_energy = 0.8
	viewport.add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.50, 0.62, 0.72)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.74, 0.86)
	env.ambient_light_energy = 0.64
	var world := WorldEnvironment.new()
	world.environment = env
	viewport.add_child(world)
	var camera := Camera3D.new()
	camera.fov = 30.0
	viewport.add_child(camera)

	var people: Array[Node3D] = []
	var player := Player.new()
	player.local_control = false
	viewport.add_child(player)
	player.set_physics_process(false)
	player.set_process(false)
	people.append(player)
	for level in 4:
		var fighter := FighterView.new()
		viewport.add_child(fighter)
		fighter.setup({"id": level + 1, "pos": Vector3.ZERO, "heading": 0.0, "armor": level,
				"weapon": "sword" if level % 2 == 0 else "fists", "speed": 0.0})
		people.append(fighter)
	for kind: String in RESIDENTS:
		var body := ResidentView.new()
		viewport.add_child(body)
		body.setup({"id": 1, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0,
				"weapon": "fists", "armor": 0, "shield": 0})
		people.append(body)
	camera.current = true
	camera.look_at_from_position(Vector3(0, 1.9, -13.5), Vector3(0, 0.95, 0))
	for view: Array in [["face", 0.0], ["profil", PI * 0.3], ["dos", PI]]:
		for k in people.size():
			@warning_ignore("integer_division")
			var row := k / 6
			people[k].position = Vector3((2.5 - k % 6) * 1.15, 1.15 - row * 2.3, row * 0.01)
			people[k].rotation.y = view[1]
			if people[k] is FighterView:
				people[k].apply({"pos": people[k].position, "heading": view[1], "speed": 0.0,
						"armor": people[k].armor, "weapon": people[k].weapon})
		for k in 30:
			await process_frame
		await RenderingServer.frame_post_draw
		viewport.get_texture().get_image().save_png("%s/corps_%s.png" % [out, view[0]])
		print("image corps ", view[0])
	quit()
