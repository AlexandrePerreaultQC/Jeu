extends SceneTree
## Images 1280x720 des animaux et des habitants, de près puis dans leur décor.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_creatures.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _client := MatchClient.new()
var _out := "captures"


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	var sim := MatchSim.new()
	sim.setup(data, 1, 0)
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(1280, 720)
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	var island := IslandView.new()
	_viewport.add_child(island)
	island.build(data)
	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(data, island, weather)
	var view := CreaturesView.new()
	_viewport.add_child(view)
	view.setup(_client)

	# Une rangée d'animaux, puis une d'habitants avec un combattant pour comparer.
	var flat := _flat_place(data)
	for resident: bool in [false, true]:
		_client.creatures.clear()
		var kinds := Catalog.KINDS.keys().filter(func(k: String) -> bool: return Catalog.is_resident(k) == resident)
		for i in kinds.size():
			var stats: Dictionary = Catalog.KINDS[kinds[i]]
			_show(9000 + i + (50 if resident else 0), kinds[i], flat + Vector3((i - (kinds.size() - 1) * 0.5) * 2.0, 0, 0), stats, data)
		var bot: FighterView = null
		if resident:
			bot = FighterView.new()
			_viewport.add_child(bot)
			var p := flat + Vector3(6.2, 0, 0)
			bot.setup({"id": 2, "pos": Vector3(p.x, data.height_at(p.x, p.z), p.z), "heading": PI - 0.5, "weapon": "axe", "armor": 1})
		await create_timer(0.6).timeout # la rangée précédente disparaît
		await _shot("habitants" if resident else "animaux", flat + Vector3(0.6 if resident else 0.0, 2.0, 7.5), flat + Vector3(0.6 if resident else 0.0, 0.8, 0))
		if bot != null:
			bot.queue_free()

	# Dans leur décor : le village le plus riche et une meute.
	_client.creatures.clear()
	for c in sim.population.list:
		_client.creatures[c.id] = {"id": c.id, "kind": c.kind, "pos": c.pos, "heading": c.heading,
				"speed": 0.0, "weapon": c.weapon(), "armor": c.armor, "shield": c.shield}
	for want: String in ["farmer", "soldier", "wolf", "deer"]:
		for c in sim.population.list:
			if c.kind != want or not _outside(sim, c.pos):
				continue
			var out := Vector3(sin(c.heading + PI + 0.6), 0, cos(c.heading + PI + 0.6)) * 9.0
			var eye: Vector3 = c.pos + out
			eye.y = maxf(data.height_at(eye.x, eye.z), c.pos.y) + 2.6
			if sim.ground.line_clear(eye, c.pos + Vector3.UP):
				await _shot("decor_" + want, eye, c.pos + Vector3.UP * 0.9)
				break
	quit()


static func _outside(sim: MatchSim, pos: Vector3) -> bool:
	return sim.ground.homes.at(pos.x, pos.z).is_empty()


func _show(id: int, kind: String, at: Vector3, stats: Dictionary, data) -> void:
	at.y = data.height_at(at.x, at.z)
	_client.creatures[id] = {"id": id, "kind": kind, "pos": at, "heading": PI - 0.6, "speed": 0.0,
			"weapon": stats.get("weapon", "fists"), "armor": stats.get("armor", 0), "shield": stats.get("shield", 0)}


func _flat_place(data) -> Vector3:
	for v in data.villages:
		for k in 40:
			var p: Vector2 = v.pos + Vector2.from_angle(k * 0.7) * (v.radius + 20.0 + k)
			if data.slope_at(p.x, p.y) < 0.06 and data.height_at(p.x, p.y) > 2.0 \
					and not data.trees.any(func(t: Dictionary) -> bool: return Vector2(t.pos.x, t.pos.z).distance_to(p) < 12.0):
				return Vector3(p.x, data.height_at(p.x, p.y), p.y)
	return Vector3.ZERO


func _shot(shot: String, from: Vector3, to: Vector3) -> void:
	_camera.look_at_from_position(from, to)
	_ambience.freeze({"hour": 11.0, "night": 0.0, "rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"})
	_ambience.update(0.0, 0.0, Vector3(0, -900, 0), from)
	for k in 3:
		await process_frame
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await process_frame
	await process_frame
	_viewport.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)
