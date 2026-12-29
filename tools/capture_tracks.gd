extends SceneTree
## Images des traces (pas, sabots, sang, pente) et de la couronne (la mienne, de près, de
## loin, carte).
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_tracks.gd -- --seed=1 --out=captures

const EYE := Vector3.UP * 1.0

var _out := "captures"
var _main: Node
var _sim: RefCounted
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
	_sim = _main.server.sim
	_sim.tick = 2000
	_sim.time = 100.0
	for c in _sim.population.list:
		c.alive = false
	_sim.population._cells.clear()
	# Seuls le joueur et un porteur, qui ne pense pas.
	for f in _sim.fighters:
		f.alive = f.id <= 2
		f.human = f.id <= 2
	_sim.alive_count = 2
	_camera = Camera3D.new()
	_camera.fov = 65.0
	root.add_child(_camera)

	var flat := _spot(0.0, 0.04)
	_far_away()
	for pair: Array in [["pas", "foot"], ["sabots", "hoof"], ["sang", "blood"],
			["sang_leger", "blood_light"], ["sang_grave", "blood_heavy"]]:
		await _trail_shots(pair[0], pair[1], flat)
	await _trail_shots("pente", "foot", _spot(0.25, 0.45))

	# La couronne.
	_sim.tracks.setup()
	_main.client.tracks.clear()
	_stand(1, flat, Vector2(0, -1))
	_sim.crown.give(_sim, [1])
	await _wait(40)
	_main._hud._crown_told = false # réannonce le message de début de partie
	_player_camera()
	await _shot("couronne_moi", 20)
	_sim.crown.give(_sim, [2])
	_stand(2, flat + Vector2(0.6, -4.5), Vector2(0, 1))
	await _shot("couronne_pres", 30)
	_stand(2, flat + Vector2(3.0, -70.0), Vector2(0, 1))
	await _shot("couronne_loin", 30)
	_stand(2, flat + Vector2(60.0, 230.0), Vector2(0, 1))
	_press(KEY_M)
	await _shot("couronne_carte", 20)
	quit()


## Trois vues d'une piste : depuis le jeu, de près et de dessus.
func _trail_shots(shot: String, kind: String, start: Vector2) -> void:
	_sim.tracks.setup()
	_main.client.tracks.clear()
	var server: RefCounted = _main.server
	server._sent.clear()
	_stand(1, start, Vector2(0, -1))
	var gap: float = load("res://src/game/tracks.gd").KINDS[kind].gap
	var at := start + Vector2(0.8, -1.5)
	var k := 0
	while at.distance_to(start) < 22.0:
		var dir := Vector2(sin(k * gap * 0.12) * 0.5, -1.0).normalized()
		at += dir * gap
		var pos := Vector3(at.x, _sim.ground.ground_y(at.x, at.y), at.y)
		_sim.tracks.add(kind, pos, atan2(-dir.x, -dir.y), 2)
		k += 1
	await _wait(40)
	_player_camera()
	await _shot("trace_%s" % shot, 10)
	var near := _ground(start + Vector2(1.2, -5.0))
	_camera.current = true
	_camera.global_position = near + Vector3(2.4, 2.6, 2.6)
	_camera.look_at(near)
	await _shot("trace_%s_pres" % shot, 10)


func _ground(p: Vector2) -> Vector3:
	return Vector3(p.x, _sim.ground.ground_y(p.x, p.y), p.y)


## Un terrain dégagé et sec dont la pente est entre low et high (dénivelé par mètre).
func _spot(low: float, high: float) -> Vector2:
	var data: RefCounted = _main.data
	for i in range(0, data.N * data.N, 11):
		var p: Vector2 = data.cell_pos(i)
		var rise: float = data.height_at(p.x, p.y - 12.0) - data.height_at(p.x, p.y)
		if rise / 12.0 < low or rise / 12.0 > high or data.height_at(p.x, p.y) < 2.0:
			continue
		var ok := true
		for dx: float in [-6.0, 0.0, 6.0]:
			for dz in range(8, -26, -3):
				var q := p + Vector2(dx, dz)
				ok = ok and _sim.ground.is_free(q.x, q.y) and _sim.tracks.can_mark(_sim, _ground(q)) \
						and not _sim.ground.in_bush(_ground(q))
		if ok:
			return p
	push_error("aucun terrain")
	return Vector2.ZERO


func _far_away() -> void:
	_stand(2, Vector2(-600, 0), Vector2(0, -1))


func _stand(id: int, p: Vector2, facing: Vector2) -> void:
	var f: RefCounted = _sim.fighters[id - 1]
	f.pos = _ground(p)
	f.heading = atan2(-facing.x, -facing.y)
	f.hp = 100.0
	if id == 1:
		_main.player.place(f.pos, f.pos + Vector3(facing.x, 0, facing.y) * 10.0)
		_main.player.visible = true


func _player_camera() -> void:
	_main.player._camera.current = true


func _press(key: int) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = true
	Input.parse_input_event(event)


func _wait(frames: int) -> void:
	for k in frames:
		await process_frame


func _shot(shot: String, frames: int) -> void:
	await _wait(frames)
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
