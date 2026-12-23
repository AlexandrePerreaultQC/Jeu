extends SceneTree
## Images des lieux isolés et des coffres : chalet dehors et dedans, scierie, coffre.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_places.gd -- --seed=1 --out=captures

var _out := "captures"
var _main: Node
var _camera: Camera3D


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	root.add_child(_main)
	while _main.player == null:
		await process_frame
	var sim: RefCounted = _main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	_camera = Camera3D.new()
	_camera.fov = 65.0
	root.add_child(_camera)
	var data: RefCounted = _main.data
	for kind: String in ["cabin", "sawmill"]:
		var place: Dictionary = data.places.filter(func(p: Dictionary) -> bool: return p.kind == kind)[0]
		var home: Dictionary = sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
				return h.index == place.building)[0]
		var far := 10.0 if kind == "cabin" else 16.0
		var side := 1.0 if kind == "cabin" else -0.4
		_stand(home, Vector3(far * 0.45, 0, home.half.y + far), false)
		_look(home, Vector3(far * 0.55 * side, far * 0.32, home.half.y + far * 0.75), Vector3(0, 1.4, 0))
		await _shot("lieu_%s_dehors" % kind, 30)
		if kind == "sawmill":
			_look(home, Vector3(-13.0, 6.0, 13.0), Vector3(-1.0, 0.8, 1.0))
			await _shot("lieu_sawmill_cour", 10)
		# Dedans, depuis la porte.
		_stand(home, Vector3(home.plan.door_x, 0, home.half.y - 0.9), true)
		_look(home, Vector3(home.plan.door_x + 0.35, 2.2, home.half.y - 1.5), Vector3(-0.7, 0.2, -1.0))
		await _shot("lieu_%s_dedans" % kind, 20)
	# Coffres : chez des habitants (vol), puis dans une scierie (à personne).
	var owned: Dictionary = sim.chests.list.filter(func(c: Dictionary) -> bool:
			return c.village >= 0 and data.villages[c.village].tier == 2 and c.items.size() > 1)[0]
	var mill: Dictionary = sim.chests.list.filter(func(c: Dictionary) -> bool:
			return data.buildings[sim.ground.homes.list[c.home].index].kind == "sawmill")[0]
	for pair: Array in [["maison", owned], ["scierie", mill]]:
		await _chest_shots(pair[0], pair[1])
	quit()


## Coffre fermé avec son invite, puis ouvert avec ses objets.
func _chest_shots(shot: String, chest: Dictionary) -> void:
	var sim: RefCounted = _main.server.sim
	var home: Dictionary = sim.ground.homes.list[chest.home]
	var box: Vector3 = home.inv * (chest.pos as Vector3)
	var stand: Vector3 = home.inv * Vector3(chest.stand.x, box.y, chest.stand.y)
	var front := Vector3(stand.x - box.x, 0, stand.z - box.z).normalized()
	_stand(home, Vector3(stand.x, 0, stand.z), false)
	_main.player.visible = false
	# Caméra en retrait, dans la pièce.
	var from := Vector3(box.x, 2.5, box.z) + front * 2.6 + front.cross(Vector3.UP) * 1.1
	var inner: Vector2 = home.half - Vector2.ONE * 0.5
	from.x = clampf(from.x, -inner.x, inner.x)
	from.z = clampf(from.z, -inner.y, inner.y)
	var middle := Vector3(box.x, 0.3, box.z) + front * 0.9
	_look(home, from, middle)
	await _shot("lieu_coffre_%s_ferme" % shot, 30)
	sim.fighters[0].intent.pickup = 0
	await _shot("lieu_coffre_%s_ouvert" % shot, 40)


## Pose le joueur (et son combattant) à ce point du repère d'une maison.
func _stand(home: Dictionary, local: Vector3, hidden: bool) -> void:
	var at: Vector3 = home.xf * local
	at.y = _main.server.sim.ground.ground_y(at.x, at.z)
	_main.player.place(at, home.xf * Vector3(0, 0, 0))
	_main.server.sim.fighters[0].pos = at
	_main.player.visible = not hidden


func _look(home: Dictionary, from: Vector3, to: Vector3) -> void:
	_camera.current = true
	_camera.global_position = home.xf * from
	_camera.look_at(home.xf * to)


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
