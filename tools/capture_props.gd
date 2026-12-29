extends SceneTree
## Les objets du décor (view/prop_looks.gd) et les coffres (view/chest_view.gd) là où l'île les pose, sur une seule
## planche : de près, le jour, puis de loin ou la nuit si on le demande ; et le compte de chaque modèle.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_props.gd -- --seed=1 --out=captures/objets.png [--only=charrette_1,etal_2] [--loin=30] [--heure=0.5]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"}
const TILE := Vector2i(640, 440)
const PER_ROW := 3
const TURNS := [0.6, -0.6, 0.0, 1.1, -1.1] ## d'où regarder, par rapport au devant : la première place libre
const INDOORS := 1.5 ## d'où regarder un coffre, dans sa maison (m)
const NEAR_ENOUGH := 0.8 ## ce que l'œil rencontre d'abord est bien l'objet (part de sa taille)


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var options := {"seed": "1", "out": "captures/objets.png", "only": "", "loin": "4.6", "heure": "11"}
	for arg in OS.get_cmdline_user_args():
		options[arg.get_slice("=", 0).trim_prefix("--")] = arg.get_slice("=", 1)
	var data := IslandGenerator.generate(int(options.seed))
	var viewport := SubViewport.new()
	viewport.size = TILE
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(viewport)
	var view := IslandView.new()
	viewport.add_child(view)
	view.build(data)
	var camera := Camera3D.new()
	camera.fov = 55.0
	camera.near = 0.05
	camera.far = 4000.0
	viewport.add_child(camera)
	camera.make_current()
	var weather := Weather.new()
	weather.setup(int(options.seed), 1)
	var ambience := Ambience.new()
	viewport.add_child(ambience)
	ambience.setup(data, view, weather)
	var state := CLEAR.duplicate()
	state.hour = float(options.heure)
	state.night = Weather.night_at_hour(state.hour)

	var found := {} # modèle -> ses bâtiments
	for b: Dictionary in data.buildings:
		var model := PropLooks.of(b.kind, Styles.at(data, b.pos.x, b.pos.z))
		if model != "":
			if not found.has(model):
				found[model] = []
			found[model].append(b)
	for k in view.chests.size():
		var chest := view.chests[k]
		var name := "coffre_%d" % chest.look
		if not found.has(name):
			found[name] = []
		var ahead := chest.global_basis.z
		found[name].append({"pos": chest.global_position, "rot": atan2(ahead.x, ahead.z), "size": ChestView.SIZE, "eye": INDOORS})
		chest.set_open(k % 2 == 0)
	var names := found.keys()
	names.sort()
	for name: String in names:
		print("%-14s %d" % [name, found[name].size()])
	var wanted: Array = names if options.only == "" else Array(options.only.split(","))
	wanted = wanted.filter(func(name: String) -> bool: return found.has(name))
	var sheet := Image.create(TILE.x * PER_ROW, TILE.y * ceili(wanted.size() / float(PER_ROW)), false, Image.FORMAT_RGB8)
	for i in 3:
		await physics_frame
	var space := viewport.find_world_3d().direct_space_state
	for k in wanted.size():
		var best := {}
		for b: Dictionary in found[wanted[k]]:
			for turn: float in TURNS:
				var ahead := Vector3.BACK.rotated(Vector3.UP, float(b.rot) + turn)
				var eye: Vector3 = b.pos + ahead * (float(b.get("eye", options.loin)) + float(b.size.x) * 0.5)
				eye.y = b.pos.y + 1.5 if b.has("eye") else maxf(data.height_at(eye.x, eye.z), 0.0) + 1.9
				var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, b.pos + Vector3.UP * 0.6))
				if hit.is_empty() or (hit.position as Vector3).distance_to(b.pos) < (b.size as Vector3).length() * NEAR_ENOUGH:
					best = {"eye": eye, "at": b.pos + Vector3.UP * (b.size.y as float) * 0.7}
					break
			if not best.is_empty():
				break
		if best.is_empty():
			continue
		camera.look_at_from_position(best.eye, best.at)
		ambience.freeze(state)
		ambience.update(100.0, 0.3, Vector3(0, -900, 0), best.eye)
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		for i in 3:
			await RenderingServer.frame_post_draw
		var shot := viewport.get_texture().get_image()
		shot.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, TILE), Vector2i(k % PER_ROW, k / PER_ROW) * TILE)
		viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	DirAccess.make_dir_recursive_absolute((options.out as String).get_base_dir())
	sheet.save_png(options.out)
	print("planche ", options.out)
	quit()
