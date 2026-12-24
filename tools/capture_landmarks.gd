extends SceneTree
## Images des repères : moulin et phare, de jour et de nuit, de loin, dedans, et la carte.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_landmarks.gd -- \
##     --seed=1 --out=captures/reperes

const Weather := preload("res://src/world/weather.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const IslandView := preload("res://src/world/island_view.gd")

var _out := "captures/reperes"
var _main: Node
var _sim: RefCounted
var _camera: Camera3D


func _initialize() -> void:
	_run()


class _StillBots extends BotDirector:
	func update() -> void:
		pass


class _StillBeasts extends CreatureDirector:
	func update() -> void:
		pass


func _run() -> void:
	var seed_value := 1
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
	_main.server.creatures = _StillBeasts.new()
	for c in _sim.population.list:
		c.alive = false
	_sim.population._cells.clear()
	_main._hud.visible = false
	_camera = Camera3D.new()
	_camera.fov = 65.0
	_camera.far = 4000.0
	root.add_child(_camera)
	var data: RefCounted = _main.data
	for kind: String in ["windmill", "lighthouse"]:
		var place: Dictionary = data.places.filter(func(p: Dictionary) -> bool: return p.kind == kind)[0]
		var home: Dictionary = _sim.ground.homes.list.filter(func(h: Dictionary) -> bool:
				return h.index == place.building)[0]
		var high := 4.0 if kind == "windmill" else 8.0
		var far := 17.0 if kind == "windmill" else 28.0
		_hour(10.0)
		_stand(home, Vector3(3.0, 0, home.half.y + 4.0), false)
		_look(home, Vector3(far * 0.5, high, home.half.y + far), Vector3(0, high, 0))
		await _shot(kind + "_jour", 40)
		_look(home, Vector3(-far * 0.9, high + 3.0, home.half.y + far * 0.4), Vector3(0, high, 0))
		await _shot(kind + "_cote", 10)
		# Dedans, depuis la porte.
		_stand(home, Vector3(0, 0, home.half.y - 0.9), true)
		_look(home, Vector3(0.6, 2.2, home.half.y - 0.8), Vector3(-0.6, 0.4, -2.0))
		await _shot(kind + "_dedans", 30)
		_stand(home, Vector3(3.0, 0, home.half.y + 4.0), false)
		_look(home, Vector3(far * 0.6, high, home.half.y + far), Vector3(0, high + 1.0, 0))
		_hour(22.5)
		await _shot(kind + "_nuit", 40)
		# De loin, à hauteur d'homme ou un peu plus.
		_hour(10.0 if kind == "windmill" else 20.6)
		_look(home, Vector3(60.0, 20.0, 150.0), Vector3(0, 6.0, 0))
		await _shot(kind + "_loin", 30)
	var map := IslandView.map_image(data)
	map.save_png("%s/carte.png" % _out)
	quit()


func _hour(hour: float) -> void:
	_main._ambience.freeze({"hour": hour, "night": Weather.night_at_hour(hour), "rain": 0.0, "fog": 0.0,
			"cloud": 0.15, "kind": "clair"})


func _loaded() -> void:
	while _main.player == null:
		await process_frame


func _stand(home: Dictionary, local: Vector3, hidden: bool) -> void:
	var at: Vector3 = home.xf * local
	at.y = _sim.ground.ground_y(at.x, at.z)
	_main.player.place(at, home.xf * Vector3(0, 0, 0))
	_sim.fighters[0].pos = at
	_main.player.visible = not hidden


func _look(home: Dictionary, from: Vector3, to: Vector3) -> void:
	_camera.current = true
	_camera.global_position = home.xf * from
	var p := _camera.global_position
	_camera.global_position.y = maxf(p.y, _main.data.height_at(p.x, p.z) + 2.0) if from.y > 3.0 else p.y
	_camera.look_at(home.xf * to)


func _shot(shot: String, frames: int) -> void:
	for k in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
