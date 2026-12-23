extends SceneTree
## Images des escaliers : rempart, tour, chemin de ronde, étage d'un manoir.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_stairs.gd -- --seed=1 --out=captures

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
	for k in range(1, sim.fighters.size()):
		sim.fighters[k].alive = false
	_camera = Camera3D.new()
	_camera.fov = 70.0
	root.add_child(_camera)
	var data: RefCounted = _main.data
	var stair := {}
	var manor := {}
	var tower := {}
	for b in data.buildings:
		if b.kind == "town_wall" and b.stair and stair.is_empty():
			stair = b
		if b.kind == "town_tower" and tower.is_empty():
			tower = b
		if b.kind == "manor" and manor.is_empty():
			manor = b
	await _shot_at(stair, "escalier_rempart", Vector3(-11, 6, -13), Vector3(0, 2.5, -2), Vector3(-5.5, 0, -6))
	await _shot_at(stair, "chemin_de_ronde", Vector3(8.5, 6.6, -0.4), Vector3(-2, 4.6, -1.2), Vector3(2, 4.5, -0.5))
	await _shot_at(tower, "tour", Vector3(-11, 10, -13), Vector3(0, 5, 0), Vector3(-6, 4.5, -0.5))
	await _shot_at(tower, "tour_sommet", Vector3(5, 12.5, 5), Vector3(-1, 8.5, -1.5), Vector3(1.9, 8.5, -0.3))
	var h: Vector3 = manor.size * 0.5
	await _shot_at(manor, "manoir_escalier", Vector3(h.x - 1.0, 2.3, h.z - 1.2), Vector3(-1.5, 1.4, -h.z), Vector3(-3.0, 0.1, -h.z + 2.2))
	await _shot_at(manor, "manoir_etage", Vector3(h.x - 0.8, 5.0, h.z - 0.8), Vector3(-2, 3.2, -2), Vector3(0.5, 3.0, 0))
	await _shot_at(manor, "manoir_dehors", Vector3(7, 6, h.z + 10), Vector3(0, 3, 0), Vector3(3, 0, h.z + 3))
	quit()


func _shot_at(b: Dictionary, shot: String, from: Vector3, to: Vector3, man: Vector3) -> void:
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	_main.player.place(xf * man, xf * to)
	_main.server.sim.fighters[0].pos = xf * man
	_camera.current = true
	_camera.global_position = xf * from
	_camera.look_at(xf * to)
	for k in 40:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
