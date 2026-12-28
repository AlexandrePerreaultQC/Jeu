extends "res://tools/capture_wildlife.gd"
## Images des métiers, des volets, des fanions, des poissons, de la pluie et des traces.
## Même commande que capture_wildlife.gd, avec « -s tools/capture_life.gd ».

const WorkSpots := preload("res://src/world/work_spots.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")


func _run() -> void:
	var seed_value := 8
	_out = "captures/life"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(seed_value)
	await _loaded()
	_sim = _main.server.sim
	_sim.tick = 2000
	_sim.time = 100.0
	_main.server.bots = _StillBots.new()
	for f in _sim.fighters:
		f.alive = f.id <= 2
		f.pos = Vector3(900.0, 0.0, 900.0)
	_sim.alive_count = 2
	_main._hud.visible = false
	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.far = 3000.0
	root.add_child(_camera)
	_life = _main._wildlife
	var data: RefCounted = _main.data
	_sim.weather.start_hour = 8.2 # à 100 s de partie, il est 11 h
	await _work(data, "forge")
	await _work(data, "shore")
	await _flag_and_shutters(data)
	await _fish(data)
	await _wet(data)
	quit()


func _work(data: RefCounted, place: String) -> void:
	for spot: Dictionary in WorkSpots.find(data):
		if spot.place != place:
			continue
		var worker: RefCounted = null
		for c: RefCounted in _sim.population.routine.list:
			if c.village == spot.village and c.day.get("craft", {}).get("place", "") == place:
				worker = c
		if worker == null:
			continue
		var at: Vector2 = spot.pos
		worker.place = "craft"
		worker.home = at
		worker.roam_now = 0.0
		worker.asleep = false
		worker.lie(false)
		_sim.population.relocate(worker, at)
		worker.path = PackedVector2Array()
		_sky(11.0)
		var face: Vector2 = spot.face
		var side := face.orthogonal()
		var from := at + face * 1.2 + side * 2.8
		var y: float = data.height_at(at.x, at.y)
		_look(Vector3(from.x, y + 1.9, from.y), Vector3(at.x + face.x * 0.4, y + 1.0, at.y + face.y * 0.4))
		await _shot("metier_%s" % place, 70)
		return


func _flag_and_shutters(data: RefCounted) -> void:
	var v: Dictionary = data.villages[0]
	var centre := Vector3(v.pos.x, v.y, v.pos.y)
	var house: Dictionary = {}
	for b: Dictionary in data.buildings:
		if b.get("village", -1) == 0 and b.kind in ["house_two", "house", "house_long", "manor"]:
			house = b
			break
	_sky(11.0)
	var front := Vector3(0, 0, 1).rotated(Vector3.UP, house.rot)
	var from: Vector3 = house.pos + front * (house.size.z * 0.5 + 9.0) + Vector3.UP * 3.0
	_look(from, house.pos + Vector3.UP * 2.0)
	await _shot("volets_ouverts", 20)
	for node in root.find_children("*", "Node3D", true, false):
		if node.has_method("fight_at"):
			node.fight_at(house.pos)
	await _shot("volets_fermes", 5)
	var bell := centre + Vector3.UP * 5.0
	_look(bell + Vector3(9.0, 1.0, 9.0), bell)
	await _shot("fanion", 20)


func _fish(data: RefCounted) -> void:
	var river: PackedVector3Array = data.rivers[0].points
	var at: Vector3 = river[2 + 6 * (river.size() / 12)]
	_sky(12.0)
	_look(at + Vector3(2.6, 2.4, 2.6), at)
	await _shot("poissons", 45)


func _wet(data: RefCounted) -> void:
	var v: Dictionary = data.villages[1]
	var centre := Vector3(v.pos.x, v.y, v.pos.y)
	for rain: Array in [[0.0, "sec"], [0.8, "pluie"]]:
		_main._ambience.freeze({"rain": rain[0], "fog": 0.0, "cloud": 0.5, "kind": "pluie", "hour": 11.0,
				"night": 0.0})
		_look(centre + Vector3(16.0, 9.0, 16.0), centre)
		await _shot("sol_%s" % rain[1], 30)
