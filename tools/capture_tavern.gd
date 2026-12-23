extends "res://tools/capture_homes.gd"
## Images de la taverne : de la rue (enseigne), dedans, le musicien, un joueur au luth, de nuit.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_tavern.gd -- --seed=1 --out=captures

const Tunes := preload("res://src/audio/tunes.gd")


func _run() -> void:
	_out = "captures"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(_seed)
	await _loaded()
	_sim = _main.server.sim
	_data = _main.data
	_sim.tick = 2000
	_sim.time = 100.0
	_main.server.bots = _StillBots.new()
	_main.server.creatures = _StillBeasts.new()
	for f in _sim.fighters:
		f.pos = Vector3(900.0, maxf(_data.height_at(900.0, 900.0), 0.0), 900.0)
	for c in _sim.population.list:
		if not c.stats.has("post"):
			_sim.population.remove(c)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 3000.0
	root.add_child(_camera)

	var home: Dictionary = _sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
			return _data.buildings[h.index].kind == "tavern")[0]
	var b: Dictionary = _data.buildings[home.index]
	var plan: Dictionary = home.plan
	var xf: Transform3D = home.xf
	var s: Vector3 = b.size
	var h := s * 0.5
	var door := Vector3(plan.door_x, 0, plan.door_z)
	var stage: AABB = plan.stage
	var singer := Vector3(stage.get_center().x, 1.3, stage.get_center().z)

	var front := _sight(xf, Vector3(0, 2.5, h.z + 0.4), [Vector3(-9.0, 3.4, h.z + 8.0),
			Vector3(9.0, 3.4, h.z + 8.0), Vector3(-6.0, 5.0, h.z + 11.0), Vector3(0, 6.0, h.z + 13.0)])
	await _shot("taverne_dehors", front, xf * Vector3(-1.0, 2.2, h.z), xf * (door + Vector3(3.5, 0, 4.0)))
	await _shot("taverne_enseigne", xf * Vector3(-5.6, 2.3, h.z + 3.8), xf * Vector3(-1.2, 2.5, h.z + 0.6),
			xf * (door + Vector3(4.0, 0, 5.0)))
	var corner := Vector3(h.x - 2.3, 2.9, h.z - 0.7)
	await _shot("taverne_interieur", xf * corner, xf * Vector3(-2.0, 0.6, -2.0), xf * (door + Vector3(1.6, 0, -1.3)))
	var bar: AABB = plan.furniture.filter(func(item: Dictionary) -> bool:
			return item.kind == "counter")[0].box
	var counter := bar.get_center()
	var inward := Vector3(-counter.x, 0, -counter.z).normalized()
	await _shot("taverne_comptoir", xf * (Vector3(counter.x, 2.2, counter.z) + inward * 3.4),
			xf * Vector3(counter.x, 0.9, counter.z), xf * (door + Vector3(-2.0, 0, -1.3)))
	await _shot("taverne_musicien", xf * Vector3(1.3, 1.9, -1.3), xf * singer, xf * (door + Vector3(1.6, 0, -1.3)))
	await _shot("taverne_nuit", front, xf * Vector3(-1.0, 2.2, h.z), xf * (door + Vector3(3.5, 0, 4.0)), 0.5)
	await _shot("taverne_nuit_interieur", xf * corner, xf * Vector3(-2.0, 0.6, -2.0),
			xf * (door + Vector3(1.6, 0, -1.3)), 0.5)

	# Un joueur au luth, vu par un autre : devant la porte, dans la rue.
	var other: RefCounted = _sim.fighters[1]
	var at: Vector3 = xf * (door + Vector3(1.8, 0, 3.2))
	other.pos = _sim.ground.on_floor(at) if _sim.ground.has_method("on_floor") else \
			Vector3(at.x, _sim.ground.ground_y(at.x, at.z), at.z)
	other.human = true
	other.weapons.assign(["lute", "sword"])
	other.heading = atan2(-xf.basis.z.x, -xf.basis.z.z)
	other.tune = Tunes.of("traveller")[0]
	other.tune_since = _sim.time
	var face: Vector3 = xf.basis.z
	await _shot("taverne_joueur", other.pos + face * 2.6 + Vector3.UP * 1.7 + xf.basis.x * 0.7,
			other.pos + Vector3.UP * 1.1, xf * (door + Vector3(6.0, 0, 6.0)))

	# Moi, au luth, puis au repos le luth à la main.
	var me: RefCounted = _sim.fighters[0]
	other.pos = Vector3(900.0, other.pos.y, 900.0)
	me.weapons.assign(["lute", "sword"])
	me.tune = Tunes.of("traveller")[0]
	me.tune_since = _sim.time
	var spot: Vector3 = xf * (door + Vector3(0.5, 0, 4.0))
	await _mine("taverne_joueur_moi", spot, -face)
	me.tune = -1
	await _mine("taverne_luth_en_main", spot, -face)
	quit()


## Ma vue ordinaire (caméra derrière moi), et la même de face.
func _mine(shot: String, at: Vector3, toward: Vector3) -> void:
	var me: RefCounted = _sim.fighters[0]
	at.y = _sim.ground.ground_y(at.x, at.z)
	_main.player.place(at + Vector3.UP * 0.05, at + toward * 10.0)
	me.pos = at
	for face: bool in [false, true]:
		var own := root.get_camera_3d()
		_camera.current = face
		if face:
			_camera.global_position = at + toward * 2.4 + Vector3.UP * 1.6
			_camera.look_at(at + Vector3.UP * 1.0)
		for k in 14:
			me.hp = 100.0
			await process_frame
		await RenderingServer.frame_post_draw
		var name := shot + ("_face" if face else "")
		root.get_texture().get_image().save_png("%s/%s.png" % [_out, name])
		print("Image : ", name)
		_camera.current = false
		if own != null and own != _camera:
			own.current = true
