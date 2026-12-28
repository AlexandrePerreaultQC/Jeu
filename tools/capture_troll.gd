extends SceneTree
## Images 1280x720 des gestes d'attaque d'un mini-boss : élan, frappe et impact.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_troll.gd -- --seed=1 --out=captures [--boss=troll]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const BossView := preload("res://src/view/boss_view.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const BossCatalog := preload("res://src/creatures/boss_catalog.gd")

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _out := "captures"


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	var kind := "troll"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--boss="):
			kind = arg.get_slice("=", 1)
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
	for boss in sim.population.bosses:
		if boss.kind != kind:
			continue
		var turn: float = data.lairs[sim.population.bosses.find(boss)].rot
		var ahead := Vector3(cos(turn), 0, sin(turn))
		var side := Vector3(-ahead.z, 0, ahead.x)
		var at: Vector3 = boss.pos
		for key: String in Creatures.moves_of(Creatures.KINDS[kind]):
			var move: Dictionary = BossCatalog.MOVES[key]
			var view := BossView.new()
			_viewport.add_child(view)
			view.setup({"id": boss.id, "kind": kind, "pos": at, "heading": atan2(-ahead.x, -ahead.z)})
			view.set_process(false)
			var windup: float = move.windup
			var swing := Gestures.swing_time(move.gesture, windup)
			var zones := BossMoves.zones_for(sim, boss, move, boss, Vector2(ahead.x, ahead.z))
			view.play_warn(key, zones, windup)
			var done := 0.0
			for shot: Array in [["1_leve", (windup - swing) * 0.3], ["2_haut", windup - swing],
					["3_frappe", windup - swing * 0.35], ["4_impact", windup + 0.05]]:
				while done < float(shot[1]) - 0.001:
					var step := minf(1.0 / 60.0, float(shot[1]) - done)
					view._process(step)
					done += step
				await _shot("%s_%s" % [key, shot[0]], at + ahead * 7.0 + side * 6.0 + Vector3.UP * 6.5,
						at + Vector3.UP * 2.6)
			view.queue_free()
			await process_frame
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
