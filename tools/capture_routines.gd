extends "res://tools/capture_homes.gd"
## Images de la journée des habitants : la cloche au combat, la taverne le soir, la nuit.
## Écrit les trois vues et leur assemblage « routines.png ».
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_routines.gd -- --seed=1 --out=captures

const IslandData := preload("res://src/world/island_data.gd")
const Alarm := preload("res://src/creatures/alarm.gd")


func _run() -> void:
	_out = "captures"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(_seed)
	await _loaded()
	_sim = _main.server.sim
	_data = _main.data
	_sim.tick = 2000
	_sim.time = 100.0
	_main.server.bots = _StillBots.new()
	_away()
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 3000.0
	root.add_child(_camera)

	# La taverne le soir : loin de tous, chacun est posé à sa place du moment.
	await _at_hour(20.0)
	var tavern: Dictionary = {}
	var most := 0
	for home: Dictionary in _sim.ground.homes.list:
		if _data.buildings[home.index].kind == "tavern":
			var inside: int = _sim.population.list.filter(func(c: RefCounted) -> bool:
				return _sim.ground.homes.at(c.pos.x, c.pos.z).get("id", -9) == home.id).size()
			if inside > most:
				most = inside
				tavern = home
	print("À la taverne : ", most)
	var xf: Transform3D = tavern.xf
	var h: Vector3 = _data.buildings[tavern.index].size * 0.5
	var door := Vector3(tavern.plan.door_x, 0, tavern.plan.door_z)
	await _shot("routines_taverne", xf * Vector3(h.x - 1.2, 3.3, h.z - 0.7), xf * Vector3(-1.5, 0.5, -1.5),
			xf * (door + Vector3(1.6, 0, -1.0)), 20.0)

	# La nuit, chez soi.
	_away()
	await _at_hour(1.0)
	var bedroom: Dictionary = {}
	most = 0
	for home: Dictionary in _sim.ground.homes.list:
		var asleep: int = _sim.population.list.filter(func(c: RefCounted) -> bool:
			return c.asleep and _sim.ground.homes.at(c.pos.x, c.pos.z).get("id", -9) == home.id).size()
		if asleep > most:
			most = asleep
			bedroom = home
	print("Dormeurs dans la maison : ", most)
	xf = bedroom.xf
	h = _data.buildings[bedroom.index].size * 0.5
	door = Vector3(bedroom.plan.door_x, 0, bedroom.plan.door_z)
	await _shot("routines_nuit", xf * Vector3(h.x - 0.6, 2.7, h.z - 0.6), xf * Vector3(-0.8, 0.0, -0.8),
			xf * (door + Vector3(0.8, 0, -0.9)), 20.0)

	# Un combat sur la place : la cloche.
	_away()
	await _at_hour(12.0)
	var village := 0
	for index in _data.villages.size():
		if _data.villages[index].tier == 2:
			village = index
			break
	var v: Dictionary = _data.villages[village]
	var well: Vector2 = v.pos + IslandData.WELL_OFFSET
	var bell := Alarm.bell_pos(_data, village)
	var out := (well - (v.pos as Vector2)).normalized()
	var man := well + out * 9.0
	var man3 := Vector3(man.x, _data.height_at(man.x, man.y), man.y)
	var eye := man3 + Vector3.UP * 3.4
	for turn in 24: # un point de vue dégagé sur la cloche
		var p := well + out.rotated(turn * TAU / 24.0) * 9.0
		var from := Vector3(p.x, _data.height_at(p.x, p.y) + 3.0, p.y)
		if _sim.ground.line_clear(from, bell) and _sim.ground.is_free(p.x, p.y):
			eye = from
			man3 = Vector3(p.x + out.x, from.y - 3.0, p.y + out.y)
			break
	_main.player.place(man3 + Vector3.UP * 0.05, bell)
	_sim.fighters[0].pos = man3
	await _frames(20)
	var alarm: RefCounted = _sim.population.alarm
	alarm.disturb(_sim, man3)
	for k in 900:
		await process_frame
		_sim.fighters[0].hp = 100.0
		if alarm.states.get(village, {}).get("rung", false):
			break
	print("La cloche sonne : ", alarm.states.get(village, {}).get("rung", false))
	await _frames(12)
	await _shot("routines_cloche", eye, bell + Vector3.DOWN * 1.2, man3 + Vector3(out.x, 0, out.y) * 3.0, 12.0)

	var sheet := Image.create(1280, 720 * 3 / 2, false, Image.FORMAT_RGB8)
	var parts := {"routines_cloche": Rect2i(0, 0, 1280, 720), "routines_taverne": Rect2i(0, 720, 640, 360),
			"routines_nuit": Rect2i(640, 720, 640, 360)}
	for part: String in parts:
		var image := Image.load_from_file("%s/%s.png" % [_out, part])
		var rect: Rect2i = parts[part]
		image.resize(rect.size.x, rect.size.y, Image.INTERPOLATE_LANCZOS)
		image.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, rect.size), rect.position)
	sheet.save_png("%s/routines.png" % _out)
	quit()


## Tous les combattants au pied du château, loin des villages.
func _away() -> void:
	for f in _sim.fighters:
		f.pos = Vector3(0.0, _data.height_at(0.0, 80.0), 80.0 + f.id % 7)
	_main.player.place(_sim.fighters[0].pos + Vector3.UP * 0.05, Vector3.ZERO)


func _at_hour(hour: float) -> void:
	_sim.weather.start_hour = fposmod(hour - _sim.time * 24.0 / _sim.weather.DAY_SECONDS, 24.0)
	await _frames(75)


func _frames(count: int) -> void:
	for k in count:
		_sim.fighters[0].hp = 100.0
		await process_frame
