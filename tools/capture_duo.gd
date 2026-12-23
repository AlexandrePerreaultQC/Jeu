extends SceneTree
## Images du mode Duo : écran de départ, partie avec l'allié, carte, joueur à terre qui
## suit son allié, victoire et défaite d'équipe.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_duo.gd -- --seed=1 --out=captures

var _out := "captures"
var _main: Node


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await _shot("duo_depart", 30)
	_press(KEY_2)
	while _main.player == null:
		await process_frame
	var sim: RefCounted = _main.server.sim
	assert(sim.mode == "duo")
	sim.tick = 2000
	sim.time = 100.0

	# Au bord d'un village : le joueur, et son allié quelques pas devant.
	var data: RefCounted = _main.data
	var village: Dictionary = data.villages.filter(func(v: Dictionary) -> bool: return v.tier == 2)[0]
	var centre: Vector2 = village.pos
	var at := _free(centre + Vector2(0, float(village.radius) * 0.9))
	var me: RefCounted = sim.fighters[0]
	var mate: RefCounted = sim.fighters[1]
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	_stand(me, at, centre)
	_stand(mate, _free(Vector2(at.x, at.z) + Vector2(-1.8, -4.0)), centre)
	me.weapons.assign(["sword", "bow"])
	me.shield = 1
	me.arrows = 14
	me.hp = 72.0
	mate.weapons.assign(["axe", "crossbow"])
	mate.arrows = 10
	mate.hp = 85.0
	mate.armor = 2
	await _shot("duo_jeu", 90)
	_stand(mate, _free(Vector2(me.pos.x, me.pos.z) + Vector2(90.0, 60.0)), centre)
	_press(KEY_M)
	await _shot("duo_carte", 8)
	_press(KEY_M)

	# Une flèche adverse abat le joueur ; l'allié continue.
	_stand(mate, _free(Vector2(me.pos.x, me.pos.z) + Vector2(-2.0, -7.0)), centre)
	me.hp = 0.01
	me.shield = 0
	var from: Vector3 = me.pos + Vector3(2.0, 1.2, 0.0)
	sim._arrows.append({"id": 9999, "by": 5, "weapon": "crossbow", "from": from,
			"dir": Vector3.LEFT, "speed": 60.0, "damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	await _shot("duo_spectateur", 150)
	assert(not me.alive)

	# Plus personne en face : le duo gagne.
	for f in sim.fighters:
		f.alive = f == mate
	sim.alive_count = 1
	await _shot("duo_victoire", 40)

	# Nouvelle partie dans le même mode, puis défaite de l'équipe.
	_press(KEY_R)
	while _main.player == null or _main.server.sim == sim:
		await process_frame
	sim = _main.server.sim
	assert(sim.mode == "duo")
	sim.tick = 2000
	sim.time = 100.0
	for f in sim.fighters:
		f.alive = f.id >= 3
		if f.id <= 2:
			f.rank = 14
	sim.alive_count = 26
	_main.client.fighter_died.emit(1, 5, "sword", 14)
	await _shot("duo_defaite", 40)
	quit()


func _free(p: Vector2) -> Vector3:
	var ground: RefCounted = _main.server.sim.ground
	for ring in 30:
		for k in 16:
			var q := p + Vector2.from_angle(k * TAU / 16.0) * ring * 0.5
			if ground.is_free(q.x, q.y):
				return Vector3(q.x, ground.ground_y(q.x, q.y), q.y)
	return Vector3(p.x, ground.ground_y(p.x, p.y), p.y)


func _stand(f: RefCounted, at: Vector3, toward: Vector2) -> void:
	f.pos = at
	f.heading = atan2(at.x - toward.x, at.z - toward.y)
	if f.id == 1:
		_main.player.place(at, Vector3(toward.x, at.y, toward.y))


func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = true
	Input.parse_input_event(event)


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
