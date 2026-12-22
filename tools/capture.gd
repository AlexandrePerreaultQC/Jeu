extends SceneTree
## Produit des images 1280x720 d'une île.
## Options après `--` : --seed=1 --out=captures [--only=vue,plage] [--open]

const SIZE := Vector2i(1280, 720)

var _viewport: SubViewport
var _camera: Camera3D
var _out := "captures"
var _seed := 1
var _only := PackedStringArray()


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var open := false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
		elif arg == "--open":
			open = true
	DirAccess.make_dir_recursive_absolute(_out)
	var generator: GDScript = load("res://src/world/island_generator.gd")
	var view_script: GDScript = load("res://src/world/island_view.gd")
	var t0 := Time.get_ticks_msec()
	var data = generator.generate(_seed)
	var t1 := Time.get_ticks_msec()
	_viewport = SubViewport.new()
	_viewport.size = SIZE
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	if view_script == null or not view_script.can_instantiate():
		push_error("island_view.gd ne se charge pas")
		quit(1)
		return
	var view: Node3D = view_script.new()
	_viewport.add_child(view)
	view.build(data)
	print("île %d : génération %d ms, construction %d ms" % [_seed, t1 - t0, Time.get_ticks_msec() - t1])
	if open:
		view.open_gates()
		await create_timer(3.0).timeout # laisser les battants finir de tourner
	_camera = Camera3D.new()
	_camera.fov = 65.0
	_camera.near = 0.3
	_camera.far = 9000.0
	_viewport.add_child(_camera)

	if _wanted("carte"):
		view_script.map_image(data).save_png("%s/ile%d_carte.png" % [_out, _seed])
	await _shot("vue", Vector3(0, 1500, 1250), Vector3(0, 0, 90))

	var spawn: Vector3 = data.spawns[0]
	var inward := Vector3(-spawn.x, 0, -spawn.z).normalized()
	var eye := spawn - inward * 6.0
	eye.y = maxf(data.height_at(eye.x, eye.z), 0.0) + 2.2
	await _shot("plage", eye, eye + inward.rotated(Vector3.UP, 0.95) * 30.0 + Vector3(0, -1.5, 0))

	for tier in [1, 2, 3]:
		for v in data.villages:
			if v.tier != tier:
				continue
			var centre := Vector3(v.pos.x, v.y, v.pos.y)
			var away := Vector3(v.pos.x, 0, v.pos.y).normalized().rotated(Vector3.UP, 0.4)
			var from: Vector3 = centre + away * (v.radius + 22.0)
			from.y = maxf(data.height_at(from.x, from.z), v.y) + 8.0 + tier * 7.0
			await _shot("village%d" % tier, from, centre + Vector3(0, 1, 0))
			break

	if not data.bridges.is_empty():
		var bridge: Dictionary = data.bridges[0]
		var basis := Basis(Vector3.UP, bridge.rot)
		var from: Vector3 = bridge.pos + basis * Vector3(-15, 0, 19)
		from.y = maxf(data.height_at(from.x, from.z), bridge.pos.y) + 8.0
		await _shot("pont", from, bridge.pos)

	var peak := 0
	for i in data.heights.size():
		if data.heights[i] > data.heights[peak]:
			peak = i
	var top: Vector2 = data.cell_pos(peak)
	var summit := Vector3(top.x, data.heights[peak], top.y)
	var out_dir := Vector3(0.75, 0, 0.66) # côté éclairé par le soleil
	var from := summit + out_dir * 330.0
	if from.length() < 160.0: # éviter de se retrouver dans le château
		from = summit + out_dir * 480.0
	from.y = maxf(data.height_at(from.x, from.z) + 45.0, summit.y * 0.75)
	await _shot("montagne", from, summit + Vector3(0, -35, 0))

	await _shot("chateau", Vector3(11, data.castle_y + 4.0, 86), Vector3(0, data.castle_y + 9.0, 50))
	quit()


func _wanted(shot: String) -> bool:
	return _only.is_empty() or shot in _only


func _shot(shot: String, from: Vector3, to: Vector3) -> void:
	if not _wanted(shot):
		return
	_camera.position = from
	_camera.look_at(to)
	_camera.make_current()
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i in 3:
		await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/ile%d_%s.png" % [_out, _seed, shot])
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	print("image ", shot, " : appels de dessin ", _viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			", triangles ", _viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))
