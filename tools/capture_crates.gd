extends SceneTree
## Images des caisses contre les maisons et des toits.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_crates.gd -- --seed=1 --out=captures

const CratePlan := preload("res://src/world/crate_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")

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
	var found := {}
	for b in data.buildings:
		if b.has("crates") and not found.has(b.kind):
			found[b.kind] = b
	for kind: String in found:
		var b: Dictionary = found[kind]
		var s := CratePlan.shape(b)
		var m: float = s.way
		var z: float = (float(s.z0) + float(s.z1)) * 0.5
		var land: float = (float(s.head) + float(s.end)) * 0.5
		await _shot_at(b, "caisses_%s" % kind, Vector3(-m * 7.0, 4.5, s.z0 - 7.0), Vector3(0, 2.0, s.z1),
				Vector3(float(s.foot) - m * 1.0, 0, z))
		await _shot_at(b, "caisses_%s_dessus" % kind, Vector3(m * 8.0, s.top + 2.5, s.z0 - 3.0),
				Vector3(land - m, s.top, s.z1), Vector3(land, s.top, z))
		var pane: Dictionary = s.pane
		await _shot_at(b, "toit_%s" % kind, Vector3(-m * 8.0, float(pane.ridge) + 3.0, -9.0),
				Vector3(0, pane.ridge - 1.0, 0), Vector3(0, RoofPlan.height(pane, 0.0, -1.5), -1.5))
	await _shot_at(found.values()[0], "village", Vector3(18, 18, -28), Vector3(0, 0, 0), Vector3(0, 0, -9))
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
