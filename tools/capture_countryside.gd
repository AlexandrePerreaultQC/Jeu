extends SceneTree
## Images de la campagne : fermes, arbres géants, marais, pierres levées.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_countryside.gd -- --seed=1 --out=captures

var _out := "captures"
var _only := "farm,giants,swamp,stones" ## « --only= » : les lieux voulus
var _main: Node
var _camera: Camera3D


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	root.add_child(_main)
	while _main.player == null:
		await process_frame
	var sim: RefCounted = _main.server.sim
	sim.tick = 2000
	sim.time = 100.0
	for c in sim.population.list:
		if c.kind != "sheep":
			c.alive = false
	_camera = Camera3D.new()
	_camera.fov = 65.0
	_camera.far = 3000.0
	root.add_child(_camera)
	var data: RefCounted = _main.data
	var done := {}
	for place: Dictionary in data.places:
		if place.kind == "farm" and not done.has("farm") and "farm" in _only:
			done.farm = true
			var at: Vector2 = place.pos
			var turn: float = place.rot
			await _view("ferme_ensemble", at, turn, Vector3(-30, 30, 52), Vector3(0, 0, 0))
			await _view("ferme_sol", at, turn, Vector3(0, 3.2, 36), Vector3(0, 1.5, 0))
			await _view("ferme_enclos", at, turn, Vector3(1, 4.5, 17), Vector3(14, 0.5, 1))
	for grove: Dictionary in data.groves:
		if done.has(grove.kind) or grove.kind not in _only:
			continue
		done[grove.kind] = true
		var at: Vector2 = grove.pos
		match grove.kind:
			"giants":
				await _view("geants_ensemble", at, 0.0, Vector3(-40, 42, 82), Vector3(0, 8, 0))
				await _view("geants_sol", at, 0.0, Vector3(6, 2.6, 36), Vector3(0, 8, 0))
			"swamp":
				await _view("marais_ensemble", at, 0.0, Vector3(-18, 24, 46), Vector3(0, 0, 0))
				await _view("marais_sol", at, 0.0, Vector3(4, 3.2, 25), Vector3(0, 0.5, 0))
			"stones":
				await _view("pierres_ensemble", at, 0.0, Vector3(-22, 26, 46), Vector3(0, 0, 0))
				await _view("pierres_sol", at, 0.0, Vector3(5.4, 3.0, 17), Vector3(0, 1.4, 0))
	quit()


## Caméra et cible dans le repère du lieu (hauteurs au-dessus du sol).
func _view(shot: String, at: Vector2, turn: float, from: Vector3, to: Vector3) -> void:
	var data: RefCounted = _main.data
	var world := func(local: Vector3) -> Vector3:
		var p := at + Vector2(local.x, local.z).rotated(-turn)
		return Vector3(p.x, data.height_at(p.x, p.y) + local.y, p.y)
	var stand: Vector3 = world.call(Vector3(from.x * 0.4, 0, from.z * 0.4))
	_main.player.place(stand, world.call(Vector3.ZERO))
	_main.server.sim.fighters[0].pos = stand
	_camera.position = world.call(from)
	_camera.look_at(world.call(to))
	_camera.make_current()
	for k in 30:
		_camera.make_current()
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
