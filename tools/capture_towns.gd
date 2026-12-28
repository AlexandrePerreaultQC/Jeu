extends SceneTree
## Villes et château vus d'en haut, dans la rue et à l'approche, comme sur les maquettes : le
## monde seul, sans partie (rapide).
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_towns.gd -- --seed=1 --out=captures \
##     [--only=timbers,slate,terraces,canals,castle] [--night]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")

var _out := "captures"
var _seed := 1
var _only := PackedStringArray()
var _night := false
var _camera: Camera3D
var _data: RefCounted


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
		elif arg == "--night":
			_night = true
	DirAccess.make_dir_recursive_absolute(_out)
	_data = IslandGenerator.generate(_seed)
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	if _night:
		view.set_night(1.0)
		view.sun.light_energy *= 0.25
		view.sun.light_color = Color(0.6, 0.7, 1.0)
	IslandView.map_image(_data).save_png("%s/carte_%d.png" % [_out, _seed])
	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.far = 3000.0
	root.add_child(_camera)
	_camera.make_current()
	var seen := {}
	for v: Dictionary in _data.villages:
		var style: String = v.get("style", "")
		if style == "" or seen.has(style) or (not _only.is_empty() and not style in _only):
			continue
		seen[style] = true
		var at := Vector3(v.pos.x, v.y, v.pos.y)
		var r: float = v.radius
		var road := Vector3(0, 0, 1)
		for b: Dictionary in _data.buildings: # la première porte
			if b.kind == "gate_post" and b.has("span") and Vector2(b.pos.x, b.pos.z).distance_to(v.pos) < r + 9.0:
				road = (b.pos - at).normalized()
				break
		await _shot(style + "_haut", at + Vector3(0.25, 0, 1).normalized() * r * 1.45 + Vector3.UP * r * 1.05, at)
		await _shot(style + "_plan", at + Vector3(0, r * 2.4, 1), at)
		if style == "terraces":
			await _shot(style + "_rue", at + Vector3(2, 2.6, 41), at + Vector3(0, 6, 0))
			await _shot(style + "_marches", at + Vector3(-2, 5.4, 24), at + Vector3(0, 10, 0))
		elif style == "canals":
			await _shot(style + "_rue", at + Vector3(-14, 3.0, 42), at + Vector3(-14, 3, -20))
			await _shot(style + "_quai", at + Vector3(-6, 2.2, 10), at + Vector3(-16, 1, -24))
		else:
			await _shot(style + "_rue", at + road * 12.0 + Vector3(0, 2.4, 0), at - road * 14.0 + Vector3.UP * 5.0)
		await _shot(style + "_approche", at + road * (r + 26.0) + Vector3(0, 6.5, 0), at + Vector3.UP * 5.0)
	if _only.is_empty() or "castle" in _only:
		var c := Vector3(0, _data.castle_y, 0)
		await _shot("castle_haut", c + Vector3(45, 95, 135), c)
		await _shot("castle_rue", c + Vector3(1, 3.4, 92), c + Vector3(0, 14, 0))
		await _shot("castle_approche", c + Vector3(75, 14, 125), c + Vector3(0, 10, 0))
		await _shot("castle_cour", c + Vector3(14, 2.4, 48), c + Vector3(-2, 11, 0))
		await _shot("castle_nord", c + Vector3(-60, 30, -120), c + Vector3(0, 8, 0))
		await _shot("castle_salle", c + Vector3(5, 2.6, 16), c + Vector3(0, 9, -18))
	quit()


func _shot(name: String, from: Vector3, to: Vector3) -> void:
	from.y = maxf(from.y, _data.height_at(from.x, from.z) + 1.8)
	_camera.look_at_from_position(from, to)
	for k in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s_%d.png" % [_out, name, _seed])
