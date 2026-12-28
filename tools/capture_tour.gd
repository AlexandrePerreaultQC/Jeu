extends SceneTree
## Tournée de chasse aux défauts visuels : à hauteur de joueur, les villages, lieux isolés,
## repaires, grottes, ponts, rivières, rivages, montagnes, églises, champs et château.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_tour.gd -- --seed=1 --out=captures/tour [--only=pont,lieu]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"}

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _data: IslandData
var _out := "captures/tour"
var _only := PackedStringArray()


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seeds := PackedInt32Array([1])
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seeds = PackedInt32Array()
			for s in arg.get_slice("=", 1).split(","):
				seeds.append(s.to_int())
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	for seed_value in seeds:
		await _tour(seed_value)
	quit()


func _tour(seed_value: int) -> void:
	_data = IslandGenerator.generate(seed_value)
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(960, 540)
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	var view := IslandView.new()
	_viewport.add_child(view)
	view.build(_data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.near = 0.05
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(_data, view, weather)
	var tag := "i%d_" % seed_value

	var count := {}
	for v in _data.villages:
		count[v.tier] = count.get(v.tier, 0) + 1
		if count[v.tier] > 2:
			continue
		var c := Vector3(v.pos.x, v.y, v.pos.y)
		var id := "%svillage%d_%d" % [tag, v.tier, count[v.tier]]
		await _shot(id + "_rue", _eye(v.pos + Vector2(v.radius * 0.45, v.radius * 0.3), 2.6), c + Vector3.UP * 2.0)
		await _shot(id + "_haut", c + Vector3(v.radius * 0.9, v.radius * 0.8, v.radius * 0.9), c)
		await _shot(id + "_bord", _eye(v.pos - Vector2(v.radius + 6.0, 4.0), 2.6), c + Vector3.UP * 2.0)
	var seen := {}
	for place in _data.places:
		if seen.has(place.kind):
			continue
		seen[place.kind] = true
		var b: Dictionary = _data.buildings[place.building]
		await _around(tag + "lieu_" + place.kind, b.pos, 16.0, 6.0)
	seen = {}
	for lair in _data.lairs:
		if seen.has(lair.kind):
			continue
		seen[lair.kind] = true
		await _around(tag + "repaire_" + lair.kind, Vector3(lair.pos.x, lair.y, lair.pos.y),
				lair.radius + 14.0, 9.0)
	for k in mini(_data.caves.size(), 2):
		var cave: Dictionary = _data.caves[k]
		await _around("%sgrotte%d" % [tag, k], Vector3(cave.pos.x, cave.y, cave.pos.y), cave.radius + 16.0, 8.0)
		var mouth: Dictionary = cave.net.mouths[0]
		var at := CaveNet.mouth_spot(cave, mouth)
		var out: Vector2 = Vector2(mouth.dir.x, mouth.dir.y)
		await _shot("%sbouche%d" % [tag, k], _eye(at + out * 16.0, 3.5),
				Vector3(at.x, _data.height_at(at.x, at.y) + 2.5, at.y))
	for k in mini(_data.bridges.size(), 3):
		var b: Dictionary = _data.bridges[k]
		var side: Vector3 = Basis(Vector3.UP, b.rot) * Vector3(b.length * 0.6 + 4.0, 0, b.length * 0.6 + 5.0)
		await _shot("%spont%d_cote" % [tag, k], _above(b.pos + side, 3.0), b.pos)
		var along: Vector3 = Basis(Vector3.UP, b.rot) * Vector3(b.length * 0.5 + 9.0, 0, 0.5)
		await _shot("%spont%d_bout" % [tag, k], _above(b.pos + along, 2.4), b.pos + Vector3.UP * 0.5)
	for k in mini(_data.rivers.size(), 3):
		var pts: PackedVector3Array = _data.rivers[k].points
		for where: Array in [["source", 0], ["milieu", pts.size() / 2], ["bouche", pts.size() - 3]]:
			var i: int = clampi(where[1], 0, pts.size() - 2)
			var t := (pts[i + 1] - pts[i]).normalized()
			var side := Vector3(t.z, 0, -t.x)
			await _shot("%sriviere%d_%s" % [tag, k, where[0]],
					_above(pts[i] + side * 16.0 - t * 14.0, 5.0), pts[i] + t * 8.0)
	for k in 4:
		var dir := Vector2.from_angle(k * TAU / 4.0 + 0.4)
		var r := IslandData.HALF - 8.0
		while r > 300.0 and _data.height_at(dir.x * r, dir.y * r) < 0.3:
			r -= 2.0
		var p := dir * r
		var t := dir.orthogonal()
		await _shot("%srivage%d" % [tag, k], _eye(p - dir * 8.0, 3.0), _eye(p + t * 30.0, 0.0))
		var high := dir * (r * 0.55)
		await _shot("%spaysage%d" % [tag, k], _eye(high, 4.0), _eye(high * 0.4, 6.0))
	var peak := Vector2.ZERO
	var top := 0.0
	for i in IslandData.N * IslandData.N:
		if _data.heights[i] > top:
			top = _data.heights[i]
			peak = _data.cell_pos(i)
	await _around(tag + "sommet", Vector3(peak.x, top - 15.0, peak.y), 120.0, 20.0)
	if not _data.dragon.is_empty():
		var at: Vector2 = _data.dragon.pos
		await _around(tag + "dragon", Vector3(at.x, _data.height_at(at.x, at.y), at.y), 60.0, 20.0)
	for k in mini(_data.churches.size(), 2):
		var ch: Dictionary = _data.churches[k]
		await _around("%seglise%d" % [tag, k], Vector3(ch.pos.x, ch.y, ch.pos.z if ch.pos is Vector3 else ch.pos.y),
				20.0, 8.0)
	await _shot(tag + "chateau_porte", _eye(Vector2(14, IslandData.CASTLE_HALF + 30.0), 3.0),
			Vector3(0, _data.castle_y + 6.0, IslandData.CASTLE_HALF))
	await _shot(tag + "chateau_cour", Vector3(38, _data.castle_y + 9.0, 40), Vector3(0, _data.castle_y + 3.0, 0))
	await _shot(tag + "chateau_haut", Vector3(120, _data.castle_y + 90.0, 130), Vector3(0, _data.castle_y, 0))
	_viewport.queue_free()
	await process_frame


func _eye(p: Vector2, lift: float) -> Vector3:
	return Vector3(p.x, maxf(_data.height_at(p.x, p.y), 0.0) + lift, p.y)


func _above(p: Vector3, lift: float) -> Vector3:
	return Vector3(p.x, maxf(maxf(_data.height_at(p.x, p.z), p.y), 0.0) + lift, p.z)


## Deux vues opposées d'un même point.
func _around(id: String, centre: Vector3, reach: float, lift: float) -> void:
	for k in 2:
		var p := centre + Vector3(reach, 0, 0).rotated(Vector3.UP, 0.7 + k * PI)
		await _shot("%s_%s" % [id, "ab"[k]], _above(p, lift), centre + Vector3.UP * 2.0)


func _shot(id: String, from: Vector3, to: Vector3, hour := 12.5) -> void:
	if not _only.is_empty() and not Array(_only).any(func(o: String) -> bool: return o in id):
		return
	_camera.position = from
	_camera.look_at(to)
	_camera.make_current()
	var state := CLEAR.duplicate()
	state.hour = hour
	state.night = Weather.night_at_hour(hour)
	_ambience.freeze(state)
	_ambience.update(100.0, 0.3, Vector3(0, -900, 0), from)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i in 3:
		await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_jpg("%s/%s.jpg" % [_out, id], 0.9)
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	print("image ", id)
