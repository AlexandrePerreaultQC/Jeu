extends "res://tools/capture_beauty.gd"
## Tournée de l'eau : mer, rivages, rivières et ponts à plusieurs heures et temps.
## Mêmes options que capture_beauty.gd (« --out=captures/eau »).

var _free: Camera3D


func _tour() -> void:
	# Ni brume de zone ni HUD : on juge l'eau.
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var material := node.material_override as ShaderMaterial
		if material == null and node.mesh != null and node.mesh.get_surface_count() > 0:
			material = node.mesh.surface_get_material(0) as ShaderMaterial
		if material != null and material.shader.resource_path.ends_with("mist.gdshader"):
			node.layers = 0
	for child in _main.find_children("*", "CanvasLayer", true, false):
		child.visible = false
	var spawn: Vector3 = _data.spawns[7]
	var inward := Vector3(-spawn.x, 0, -spawn.z).normalized()
	var along := inward.rotated(Vector3.UP, PI * 0.5)
	await _view("plage", spawn, along.rotated(Vector3.UP, -0.45), -0.2)
	var sunset := _toward_sun(19.2)
	await _view("couchant", _beach_facing(sunset), sunset, -0.06, {"hour": 19.2})
	var moon := _toward_sun(22.5)
	await _view("nuit", _beach_facing(moon), moon, -0.06, {"hour": 22.5, "cloud": 0.1})

	var river: Dictionary = _data.rivers[0]
	var line: PackedVector3Array = river.points
	@warning_ignore("integer_division")
	var k := line.size() / 2
	var flow := (line[k + 4] - line[k]).normalized()
	var side := Vector3(-flow.z, 0, flow.x).normalized()
	var bank := _ground(line[k] + side * (float(river.width) * 0.5 + 3.5))
	await _view("riviere", bank, flow - side * 0.35, -0.24)
	await _view("riviere_pluie", bank, flow - side * 0.35, -0.24,
			{"rain": 1.0, "cloud": 1.0, "fog": 0.15})

	if not _data.bridges.is_empty():
		var bridge: Dictionary = _data.bridges[0]
		var axis := Basis(Vector3.UP, bridge.rot) * Vector3.RIGHT
		var cross := axis.rotated(Vector3.UP, PI * 0.5)
		var eye: Vector3 = bridge.pos + cross * 13.0 - axis * 8.0
		eye.y = maxf(bridge.pos.y + 4.0, _data.height_at(eye.x, eye.z) + 3.0)
		await _aerial("pont", eye, bridge.pos - Vector3.UP * 1.2)

	# La côte vue de loin.
	var out := Vector3(spawn.x, 0, spawn.z).normalized()
	await _aerial("lointain", spawn - out * 40.0 + along * 160.0 + Vector3.UP * 55.0, spawn + out * 60.0)

	# Un nageur vu depuis la berge.
	var swimmer: RefCounted = _sim.fighters[1]
	var deep := spawn
	for step in 200:
		deep = spawn - inward * step
		if _data.height_at(deep.x, deep.z) < -1.7:
			break
	swimmer.pos = Vector3(deep.x, -1.25, deep.z)
	swimmer.heading = atan2(inward.x, inward.z)
	await _aerial("nageur", deep + inward * 7.0 + Vector3.UP * 3.0, deep + Vector3.DOWN * 0.8)
	swimmer.pos = Vector3(900.0, 0.0, 900.0)


## Le départ d'où le large est le mieux dans cette direction.
func _beach_facing(dir: Vector3) -> Vector3:
	var best: Vector3 = _data.spawns[0]
	for s: Vector3 in _data.spawns:
		if Vector3(s.x, 0, s.z).normalized().dot(dir) > Vector3(best.x, 0, best.z).normalized().dot(dir):
			best = s
	return best


func _toward_sun(hour: float) -> Vector3:
	var turn := (hour - Weather.DAWN) / (Weather.DUSK - Weather.DAWN)
	if Weather.night_at_hour(hour) > 0.5:
		turn = fposmod(hour - Weather.DUSK, 24.0) / (24.0 - Weather.DUSK + Weather.DAWN)
	var side := lerpf(-1.9, 1.9, clampf(turn, 0.0, 1.0)) + 0.66
	return Vector3(sin(side), 0, cos(side))


## Vue d'une caméra libre ; le joueur est posé au pied pour la météo et le détail proche.
func _aerial(shot: String, from: Vector3, to: Vector3, sky := {}) -> void:
	if not _wanted(shot):
		return
	if _free == null:
		_free = Camera3D.new()
		_free.fov = 65.0
		_free.near = 0.3
		_free.far = 9000.0
		root.add_child(_free)
	_free.position = from
	_free.look_at(to)
	_put(_ground(from), to - from)
	var state := CLEAR.duplicate()
	state.hour = 11.0
	state.merge(sky, true)
	state.night = Weather.night_at_hour(state.hour)
	_main._ambience.freeze(state)
	_free.make_current()
	_main.player.visible = false
	await _frames(24)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/ile%d_%s.png" % [_out, _seed, shot])
	print("vue %s : appels %d, triangles %d" % [shot,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	if _measure > 0:
		var times := PackedFloat64Array()
		var last := Time.get_ticks_usec()
		for k in _measure:
			await process_frame
			var now := Time.get_ticks_usec()
			times.append((now - last) / 1000.0)
			last = now
		times.sort()
		@warning_ignore("integer_division")
		print("vue %s : image médiane %.1f ms" % [shot, times[times.size() / 2]])
	_free.current = false
	_main.player.visible = true
	_main.player._camera.make_current()
