extends SceneTree
## Images 1280x720 de la salle du trône, du seigneur et de sa garde.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_boss.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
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
	if not OS.get_cmdline_user_args().has("--closed"):
		island.open_gates()
	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(data, island, weather)
	var client := MatchClient.new()
	var view := CreaturesView.new()
	_viewport.add_child(view)
	view.setup(client)

	var lord: RefCounted = null
	for c in sim.population.list:
		if c.stats.has("domain"):
			client.creatures[c.id] = {"id": c.id, "kind": c.kind, "pos": c.pos,
					"heading": c.heading, "speed": 0.0, "weapon": c.weapon(), "armor": c.armor,
					"shield": c.shield}
			if c.kind == "lord":
				lord = c
				client.creatures[c.id]["health"] = 0.7
	var at: Vector3 = lord.pos
	var y := at.y
	# Un joueur à côté, pour comparer les tailles.
	var bot := FighterView.new()
	_viewport.add_child(bot)
	var p := at + Vector3(1.8, 0, 3.0)
	bot.setup({"id": 2, "pos": p, "heading": 0.0, "weapon": "sword", "armor": 2, "shield": 1})
	await create_timer(0.5).timeout
	await _shot("salle_porte", Vector3(5, y + 5.0, 40.0), Vector3(0, y + 4.0, 0))
	await _shot("salle_ciel", Vector3(20, y + 48.0, 46.0), Vector3(0, y, 0))
	await _shot("salle_entree", Vector3(0, y + 3.2, 17.0), Vector3(0, y + 1.0, -8.0))
	await _shot("boss_pres", at + Vector3(2, 3, 8), at + Vector3.UP * 1.2)
	for id: int in view._views:
		if client.creatures[id].kind == "lord":
			view._views[id].play_warn("lord_finisher", [{"shape": "cone", "pos": at, "dir": Vector2(0, 1),
					"radius": 4.4, "inner": 0.0, "angle": 70.0, "length": 0.0, "width": 0.0}], 0.8)
	await create_timer(0.5).timeout
	await _shot("boss_coup", at + Vector3(7, 7, 9), at + Vector3(0, 0.5, 2))
	quit()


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
