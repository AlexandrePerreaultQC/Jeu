extends SceneTree
## Images 1280x720 des repaires des mini-boss, attaque annoncée comprise.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_lairs.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const BossCatalog := preload("res://src/creatures/boss_catalog.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")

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
	_camera = Camera3D.new()
	_camera.fov = 65.0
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
	for boss in sim.population.bosses:
		var lair: Dictionary = data.lairs[sim.population.bosses.find(boss)]
		var at: Vector3 = boss.pos
		var turn: float = lair.rot
		var ahead := Vector3(cos(turn), 0, sin(turn)) # vers la première entrée
		var p := at + ahead * 8.0
		var bot := FighterView.new()
		_viewport.add_child(bot)
		bot.setup({"id": 2, "pos": Vector3(p.x, sim.ground.ground_y(p.x, p.z), p.z),
				"heading": atan2(ahead.x, ahead.z), "weapon": "sword", "armor": 2, "shield": 1})
		client.creatures = {boss.id: {"id": boss.id, "kind": boss.kind, "pos": at,
				"heading": atan2(-ahead.x, -ahead.z), "speed": 0.0, "weapon": boss.weapon(), "armor": 0,
				"shield": 0, "health": 0.7}}
		await create_timer(0.4).timeout
		var name: String = boss.kind
		await _shot(name + "_dehors", at + ahead * 52.0 + Vector3.UP * 17.0, at + Vector3.UP * 2.0)
		await _shot(name + "_salle", at + ahead * 14.0 + Vector3.UP * 6.0, at + Vector3.UP * 2.0)
		await _shot(name + "_dessus", at + ahead * 18.0 + Vector3.UP * 34.0, at)
		# Vu d'un joueur dans la salle, puis depuis une entrée.
		await _shot(name + "_joueur", at + ahead * 14.0 + Vector3.UP * 3.0, at + Vector3.UP * 3.0)
		await _shot(name + "_entree", at + ahead * 27.0 + Vector3.UP * 3.0, at + Vector3.UP * 3.0)
		var moves: Array = Creatures.moves_of(boss.stats)
		if "knight_charge" in moves:
			client.boss_warned.emit(boss.id, "knight_charge", BossMoves.zones_for(sim, boss,
					BossCatalog.MOVES.knight_charge, boss, Vector2(ahead.x, ahead.z)), 0.2)
			await create_timer(0.3).timeout
			client.creatures[boss.id].pos = at + ahead * 15.0
			await create_timer(0.2).timeout
			await _shot(name + "_charge", at + ahead * 8.0 + Vector3(-ahead.z, 0, ahead.x) * 14.0
					+ Vector3.UP * 5.0, at + ahead * 7.0 + Vector3.UP)
			client.creatures[boss.id].pos = at
			await create_timer(0.8).timeout
		# Une attaque annoncée.
		var key: String = moves[0]
		var zones := BossMoves.zones_for(sim, boss, BossCatalog.MOVES[key], boss, Vector2(ahead.x, ahead.z))
		client.boss_warned.emit(boss.id, key, zones, 3.0)
		await create_timer(1.8).timeout
		await _shot(name + "_attaque", at + ahead * 14.0 + Vector3(-ahead.z, 0, ahead.x) * 6.0 + Vector3.UP * 9.0,
				at + ahead * 3.0)
		bot.queue_free()
		client.creatures = {}
		await create_timer(0.5).timeout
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
