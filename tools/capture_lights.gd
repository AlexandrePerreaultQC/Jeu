extends SceneTree
## Images du soir et de la nuit : hameau, haute ville (rue, remparts, vue de loin), château,
## camp de bandits, repaire, intérieur.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_lights.gd -- \
##     --seed=1 --out=captures/nuit [--affichage=leger] [--only=ville_rue,camp]

const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")
const Weather := preload("res://src/world/weather.gd")

const HOURS := {"soir": 19.6, "nuit": 22.0}

var _out := "captures/nuit"
var _only: PackedStringArray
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
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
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
	_camera.fov = 65.0
	_camera.far = 3000.0
	root.add_child(_camera)
	var data: RefCounted = _main.data
	var plan: Dictionary = _main._lights.plan

	for tier: int in [3, 1]:
		for v: Dictionary in data.villages:
			if v.tier != tier:
				continue
			var c := Vector3(v.pos.x, v.y, v.pos.y)
			var r: float = v.radius
			var label := "ville" if tier == 3 else "hameau"
			await _shot(label + "_rue", _from(data, c, c + Vector3(6, 0, 3), 2.4), c + Vector3(-12, 2.0, -10))
			await _shot(label + "_loin", _from(data, c, c + Vector3(r * 1.3, 0, r * 1.5), 30.0), c)
			break
	# Un passage des remparts : la torche de dehors la plus proche d'une porte.
	for b: Dictionary in data.buildings:
		if b.kind != "town_wall":
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var near: Array = plan.torches.filter(func(t: Dictionary) -> bool:
				var local: Vector3 = xf.affine_inverse() * t.pos
				return absf(local.x) < b.size.x * 0.5 and local.z > 0.0 and local.z < 2.0 and absf(local.x) > 2.0)
		if near.is_empty():
			continue
		var at: Vector3 = xf.affine_inverse() * near[0].pos
		var side := signf(at.x)
		await _shot("rempart", _from(data, xf * at, xf * Vector3(at.x + side * 5.0, 0, 11.0), 2.4),
				xf * Vector3(at.x - side * 3.0, 2.2, 0))
		break
	var gate := Vector3(0, data.castle_y, 0)
	await _shot("chateau", gate + Vector3(10, 6.0, data.CASTLE_HALF + 30.0), gate + Vector3(-2, 6, 0))
	for b: Dictionary in data.buildings:
		if b.kind == "bandit_camp":
			await _shot("camp", _from(data, b.pos, b.pos + Vector3(7, 0, 14).rotated(Vector3.UP, b.rot), 5.0),
					b.pos + Vector3.UP * 0.5)
			break
	for lair: Dictionary in data.lairs:
		var c := Vector3(lair.pos.x, lair.y, lair.pos.y)
		# Depuis la salle, vers le premier de ses braseros.
		var near: Array = plan.fires.filter(func(f: Dictionary) -> bool:
				return (f.pos as Vector3).distance_to(c) < float(lair.radius) + 2.0)
		if near.is_empty(): # la caverne : voir capture_cave.gd
			continue
		var fire: Vector3 = near[0].pos
		var from := fire.lerp(c, 0.75) + Vector3(2.0, 0, 2.0)
		await _shot("repaire_" + lair.kind, _from(data, c, from, 3.2), fire + Vector3.UP * 0.8)
	for p: Dictionary in plan.panes:
		if data.villages[data.buildings[p.home].village].tier != 1:
			continue
		var front: Vector3 = p.out
		await _shot("hameau_fenetre", _from(data, p.pos, p.pos + front * 9.0 + front.cross(Vector3.UP) * 3.0, 2.2), p.pos)
		break
	for p: Dictionary in plan.panes:
		var out: Vector3 = p.out
		await _shot("fenetre", p.pos + out * 4.5 + Vector3.UP * 0.3 + out.cross(Vector3.UP) * 2.0, p.pos)
		break
	quit()


## Point de vue à « height » au-dessus du sol.
func _from(data: RefCounted, _target: Vector3, at: Vector3, height: float) -> Vector3:
	return Vector3(at.x, data.height_at(at.x, at.z) + height, at.z)


func _shot(label: String, from: Vector3, to: Vector3) -> void:
	if not _only.is_empty() and not label in _only:
		return
	var data: RefCounted = _main.data
	var me: RefCounted = _sim.fighters[0]
	var spot := Vector3(from.x, data.height_at(from.x, from.z), from.z)
	_main.player.place(spot + Vector3.UP * 0.05, Vector3(to.x, spot.y, to.z))
	me.pos = spot
	_main.player.visible = false
	_camera.current = true
	_camera.global_position = from
	_camera.look_at(to)
	for moment: String in HOURS:
		var hour: float = HOURS[moment]
		_main._ambience.freeze({"rain": 0.0, "fog": 0.0, "cloud": 0.2, "kind": "clair", "hour": hour,
				"night": Weather.night_at_hour(hour)})
		for k in 20:
			me.hp = 100.0
			await process_frame
		var path := "%s/%s_%s.png" % [_out, label, moment]
		root.get_texture().get_image().save_png(path)
		print("image : ", path)


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
