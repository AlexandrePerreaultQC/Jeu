extends SceneTree
## Images de la vie ambiante : mouettes sur la plage, envol devant un coureur, oiseaux de
## village, fumée des cheminées, papillons et lucioles.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_wildlife.gd -- --seed=1 --out=captures/vie

const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const Weather := preload("res://src/world/weather.gd")

var _out := "captures/vie"
var _main: Node
var _sim: RefCounted
var _camera: Camera3D
var _life: Node3D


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
	for f in _sim.fighters:
		f.alive = f.id <= 2
		f.pos = Vector3(900.0, 0.0, 900.0)
	_sim.alive_count = 2
	for c in _sim.population.list:
		c.alive = false
	_sim.population._cells.clear()
	_main._hud.visible = false
	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.far = 3000.0
	root.add_child(_camera)
	_life = _main._wildlife
	await _tour(_main.data)
	quit()


func _tour(data: RefCounted) -> void:
	await _gulls(data)
	await _village_birds("pigeon")
	await _village_birds("crow")
	await _smoke(data)
	await _butterflies(data)
	await _fireflies(data)


func _gulls(data: RefCounted) -> void:
	var group := _group("gull")
	var centre: Vector3 = group.centre
	# Depuis la mer vers les terres.
	var sea := Vector3(centre.x, 0, centre.z).normalized()
	_sky(9.0)
	_look(centre + sea * 5.0 + Vector3.UP * 2.2, centre + Vector3.UP * 0.2)
	await _shot("mouettes_sol", 25)
	# Un coureur arrive de l'intérieur des terres.
	var runner: RefCounted = _sim.fighters[1]
	var at := centre - sea * 5.0
	runner.pos = Vector3(at.x, data.height_at(at.x, at.z), at.z)
	runner.speed = 7.5
	runner.heading = atan2(-sea.x, -sea.z)
	_look(centre + sea * 6.0 + sea.cross(Vector3.UP) * 4.0 + Vector3.UP * 2.4, centre + Vector3.UP * 1.8)
	await _shot("mouettes_envol", 27)
	_look(centre + sea * 22.0 + Vector3.UP * 5.0, centre + Vector3.UP * 8.0)
	await _shot("mouettes_ronde", 75)
	runner.pos = Vector3(900.0, 0.0, 900.0)
	runner.speed = 0.0


func _village_birds(kind: String) -> void:
	# Un groupe posé sur un toit si possible, sinon le premier.
	var found := _group(kind)
	for g: Dictionary in _life.groups:
		if g.kind == kind and g.centre.y > _main.data.height_at(g.centre.x, g.centre.z) + 2.0:
			found = g
			break
	var centre: Vector3 = found.centre
	var roof: bool = centre.y > _main.data.height_at(centre.x, centre.z) + 2.0
	_sky(10.0)
	var away := Vector3(4.0, 2.2, 3.5) if roof else Vector3(2.8, 1.8, 2.8)
	_look(centre + away, centre)
	await _shot("oiseaux_%s" % kind, 25)


func _smoke(data: RefCounted) -> void:
	for v: Dictionary in data.villages:
		if v.tier != 2:
			continue
		var centre := Vector3(v.pos.x, v.y, v.pos.y)
		for hour: Array in [[7.5, "matin"], [13.0, "midi"]]:
			_sky(hour[0])
			_look(centre + Vector3(1.0, 0.55, 0.9).normalized() * float(v.radius) * 1.35, centre + Vector3.UP * 5.0)
			await _shot("fumee_%s" % hour[1], 60)
		break


func _butterflies(data: RefCounted) -> void:
	_sky(11.0)
	for patch: Dictionary in data.grass:
		var p: Vector3 = patch.pos
		if p.y > 3.0 and data.slope_at(p.x, p.z) < 0.12 and patch.scale > 1.0:
			_look(p + Vector3(3.2, 2.0, 3.2), p + Vector3.UP * 0.9)
			await _shot("papillons", 40)
			return


func _fireflies(data: RefCounted) -> void:
	_sky(23.0)
	var river: PackedVector3Array = data.rivers[0].points
	@warning_ignore("integer_division")
	var k := river.size() / 2
	var at := river[k]
	var flow := (river[k + 4] - at).normalized()
	var side := Vector3(-flow.z, 0, flow.x) * 7.0
	var from := at + side
	from.y = maxf(data.height_at(from.x, from.z), at.y) + 2.6
	_look(from, at + flow * 9.0 + Vector3.UP * 0.6)
	await _shot("lucioles_riviere", 45)
	for bush: Dictionary in data.bushes:
		var p: Vector3 = bush.pos
		if p.y > 3.0 and data.slope_at(p.x, p.z) < 0.12:
			_look(p + Vector3(5.0, 2.4, 5.0), p + Vector3.UP * 0.8)
			await _shot("lucioles_buissons", 45)
			return


func _group(kind: String) -> Dictionary:
	for g: Dictionary in _life.groups:
		if g.kind == kind and g.spots.size() >= 3:
			return g
	return {}


func _sky(hour: float) -> void:
	_main._ambience.freeze({"rain": 0.0, "fog": 0.0, "cloud": 0.2, "kind": "clair", "hour": hour,
			"night": Weather.night_at_hour(hour)})


## La caméra, et mon personnage rangé derrière elle : assez loin pour ne rien déranger.
func _look(from: Vector3, to: Vector3) -> void:
	var data: RefCounted = _main.data
	from.y = maxf(from.y, data.height_at(from.x, from.z) + 1.0)
	var back := (from - to) * Vector3(1, 0, 1)
	var spot := from + back.normalized() * 30.0
	spot.y = maxf(data.height_at(spot.x, spot.z), 0.0)
	_main.player.place(spot + Vector3.UP * 0.05, Vector3(to.x, spot.y, to.z))
	_sim.fighters[0].pos = spot
	_camera.current = true
	_camera.global_position = from
	_camera.look_at(to)


func _shot(name: String, frames: int) -> void:
	for k in frames:
		_sim.fighters[0].hp = 100.0
		_camera.current = true
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, name])
	print("IMAGE %s/%s.png %s" % [_out, name, _life.counts])


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
