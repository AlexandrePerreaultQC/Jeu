extends SceneTree
## Images de l'après-mort : défaite avec statistiques, vue d'un autre combattant, victoire.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_end.gd -- --seed=1 --out=captures
## Pour 1920×1080 : la même chose avec cette taille et --suffix=_1080.

var _out := "captures"
var _suffix := ""
var _seed := 1
var _main: Node


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--suffix="):
			_suffix = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(_seed)
	await _loaded()
	var sim := _stage()
	# Des records déjà là, pour montrer « Nouveau record ». Rien n'est écrit sur le disque.
	_main.records = {"rank_solo": 40, "kills": 1, "games": 6, "wins": 0}

	# Une flèche du combattant 2 abat le joueur.
	var me: RefCounted = sim.fighters[0]
	var foe: RefCounted = sim.fighters[1]
	me.hp = 0.01
	me.kills = 2
	me.tally = {"damage_dealt": 265.0, "damage_taken": 143.0, "arrows": 9.0, "arrow_hits": 4.0,
			"headshots": 1.0, "parries": 3.0, "on_foot": 1840.0, "on_horse": 920.0, "chests": 4.0,
			"picked": 17.0, "thefts": 2.0, "trades": 1.0, "creatures": 5.0}
	sim.time = 437.0
	sim.tick = roundi(437.0 / 0.05)
	sim._arrows.append({"id": 9999, "by": 2, "weapon": "crossbow",
			"from": me.pos + Vector3(2.0, 1.2, 0.0), "dir": Vector3.LEFT, "speed": 60.0,
			"damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	await _shot("fin_defaite", 60)
	assert(not me.alive)

	await create_timer(1.2).timeout
	foe.hp = 64.0
	foe.armor = 2
	foe.kills = 3
	_press(KEY_V)
	await _shot("fin_spectateur", 60)
	assert(_main.client.watch.id == 2)

	_press(KEY_R)
	await _loaded()
	sim = _stage()
	me = sim.fighters[0]
	me.kills = 7
	me.tally = {"damage_dealt": 812.0, "damage_taken": 310.0, "arrows": 22.0, "arrow_hits": 13.0,
			"headshots": 4.0, "parries": 6.0, "on_foot": 3120.0, "on_horse": 2450.0, "chests": 9.0,
			"picked": 41.0, "thefts": 3.0, "trades": 2.0, "creatures": 11.0}
	sim.time = 1130.0
	sim.tick = roundi(1130.0 / 0.05)
	for f in sim.fighters:
		f.alive = f.id == 1
		f.rank = 0 if f.alive else 2
	sim.alive_count = 1
	await _shot("fin_victoire", 60)
	quit()


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame


## Au bord d'un village : le joueur, et un adversaire quelques pas devant.
func _stage() -> RefCounted:
	var sim: RefCounted = _main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	var village: Dictionary = _main.data.villages.filter(
			func(v: Dictionary) -> bool: return v.tier == 2)[0]
	var centre: Vector2 = village.pos
	var at := _free(centre + Vector2(0, float(village.radius) * 0.9))
	for f: RefCounted in sim.fighters:
		if f.id > 2:
			f.pos = Vector3(0, f.pos.y, 0)
			f.hp = 1.0e6
	_stand(sim.fighters[0], at, centre)
	_stand(sim.fighters[1], _free(Vector2(at.x, at.z) + Vector2(-1.5, -5.0)), centre)
	sim.fighters[1].weapons.assign(["axe", "crossbow"])
	sim.fighters[1].arrows = 10
	return sim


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
	root.get_texture().get_image().save_png("%s/%s%s.png" % [_out, shot, _suffix])
	print("Image : ", shot, _suffix)
