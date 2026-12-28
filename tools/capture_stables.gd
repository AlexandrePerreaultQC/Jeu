extends SceneTree
## Images des écuries : dehors avec ses chevaux et dedans, à une ferme et à un village.
## Options après `--` : --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Population := preload("res://src/creatures/population.gd")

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
	var data = IslandGenerator.generate(_seed)
	var sim := MatchSim.new()
	sim.setup(data, 3, 1)
	var walk: PackedInt32Array = data.walk_field(data.walk_obstacles())
	print("écuries : %d" % data.stables.size())
	var homes: Array = sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
			return data.buildings[h.index].kind == "stable")
	for h: Dictionary in homes:
		if sim.ground.homes.open_cell(data, h.outside, walk) < 0:
			print("porte inaccessible : %s" % h.outside)
	var horses: Array = sim.population.list.filter(func(c) -> bool: return c.group >= Population.STABLE_GROUP)
	for c in horses:
		print("%s en %s, sol %.2f, pied %.2f, libre %s" % [c.kind, Vector2(c.pos.x, c.pos.z),
				data.height_at(c.pos.x, c.pos.z), c.pos.y, sim.ground.is_free(c.pos.x, c.pos.z)])
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1280, 720)
	viewport.msaa_3d = Viewport.MSAA_2X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var view: Node3D = load("res://src/world/island_view.gd").new()
	viewport.add_child(view)
	view.build(data)
	var camera := Camera3D.new()
	camera.fov = 60.0
	camera.far = 9000.0
	viewport.add_child(camera)
	var animals: GDScript = load("res://src/view/animal_view.gd")
	for c in horses:
		var beast: Node3D = animals.new()
		viewport.add_child(beast)
		beast.setup({"kind": c.kind, "id": c.id, "breed": c.breed, "pos": c.pos, "heading": c.heading,
				"speed": 0.0, "hp": c.hp, "coat": 0})
		beast.position = c.pos
		beast.rotation.y = c.heading
	var shots := [["ferme", homes[0]], ["village", homes[-1]]]
	for shot: Array in shots:
		var h: Dictionary = shot[1]
		var door: Vector3 = h.xf * Vector3(0, 0, h.plan.door_z)
		var eye: Vector3 = h.xf * Vector3(9.0, 4.5, 14.0)
		eye.y = maxf(data.height_at(eye.x, eye.z) + 2.0, eye.y)
		await _shot(viewport, camera, "%s/ecurie_%s.png" % [_out, shot[0]], eye, door + Vector3(0, 1, 0))
		var inside: Vector3 = h.xf * Vector3(2.5, 2.3, h.plan.door_z - 0.6)
		await _shot(viewport, camera, "%s/ecurie_%s_dedans.png" % [_out, shot[0]], inside,
				h.xf * Vector3(-2.0, 0.6, -3.0))
	quit()


func _shot(viewport: SubViewport, camera: Camera3D, path: String, eye: Vector3, at: Vector3) -> void:
	camera.look_at_from_position(eye, at)
	for k in 6:
		await process_frame
	viewport.get_texture().get_image().save_png(path)
