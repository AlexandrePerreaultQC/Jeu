extends SceneTree
## Coût d'une image dans les hautes villes et autour : durée médiane, triangles et appels de
## dessin, à des points de vue fixes tirés du centre des villages (comparables d'une version
## à l'autre). Les durées dépendent de la machine : alterner les passes des deux versions.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/bench_view.gd -- \
##     --seed=1 [--affichage=leger] [--frames=30] [--villages=2] [--hour=22]

const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const Weather := preload("res://src/world/weather.gd")

const WARMUP := 6

var _main: Node
var _camera: Camera3D
var _frames := 30
var _villages := 99
var _hour := 11.0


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
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--frames="):
			_frames = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--villages="):
			_villages = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--hour="):
			_hour = arg.get_slice("=", 1).to_float()
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main.new_island(seed_value)
	await _loaded()
	var sim: RefCounted = _main.server.sim
	var data: RefCounted = _main.data
	sim.tick = 2000
	sim.time = 100.0
	_main.server.bots = _StillBots.new()
	_main.server.creatures = _StillBeasts.new()
	for f in sim.fighters:
		f.pos = Vector3(900.0, maxf(data.height_at(900.0, 900.0), 0.0), 900.0)
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 3000.0
	root.add_child(_camera)
	var sums := {} # sorte de vue -> [ms, triangles, appels, nombre]
	for v: Dictionary in data.villages:
		if v.tier != 3 or _villages <= 0:
			continue
		_villages -= 1
		var centre := Vector3(v.pos.x, v.y, v.pos.y)
		for k in 4:
			var dir := Vector3.FORWARD.rotated(Vector3.UP, k * PI * 0.5 + 0.4)
			# De la place, vers l'extérieur ; puis de l'extérieur, et de loin.
			await _measure(sums, "rue", centre + dir * 4.0 + Vector3.UP * 2.6, centre + dir * 30.0, data, sim)
			await _measure(sums, "abords", centre + dir * float(v.radius) * 1.4 + Vector3.UP * 14.0, centre, data, sim)
			await _measure(sums, "loin", centre + dir * 150.0 + Vector3.UP * 45.0, centre, data, sim)
	var total := 0.0
	for sort: String in sums:
		var s: Array = sums[sort]
		total += s[0] / s[3]
		print("BANC %s : %.1f ms, %d triangles, %d appels" % [sort, s[0] / s[3], s[1] / s[3], s[2] / s[3]])
	print("BANC moyenne : %.1f ms" % (total / sums.size()))
	_main._view.visible = true
	quit()


func _measure(sums: Dictionary, sort: String, from: Vector3, to: Vector3, data: RefCounted, sim: RefCounted) -> void:
	from.y = maxf(from.y, data.height_at(from.x, from.z) + 2.6)
	var me: RefCounted = sim.fighters[0]
	var spot := Vector3(from.x, data.height_at(from.x, from.z), from.z)
	_main.player.place(spot + Vector3.UP * 0.05, Vector3(to.x, spot.y, to.z))
	me.pos = spot
	var hour := _hour
	_main._ambience.freeze({"rain": 0.0, "fog": 0.0, "cloud": 0.25, "kind": "clair", "hour": hour,
			"night": Weather.night_at_hour(hour)})
	_camera.current = true
	_camera.global_position = from
	_camera.look_at(to)
	for k in WARMUP:
		me.hp = 100.0
		await process_frame
	var times: Array[float] = []
	var last := Time.get_ticks_usec()
	for k in _frames:
		me.hp = 100.0
		await process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		last = now
	times.sort()
	var s: Array = sums.get_or_add(sort, [0.0, 0, 0, 0])
	@warning_ignore("integer_division")
	s[0] += times[times.size() / 2]
	s[1] += int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	s[2] += int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	s[3] += 1


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
