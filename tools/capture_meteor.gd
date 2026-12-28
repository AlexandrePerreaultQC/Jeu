extends SceneTree
## Images de la météorite et du golem de magma : chute, cible au sol, impact, cratère, golem.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_meteor.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const BossView := preload("res://src/view/boss_view.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const Data := preload("res://src/game/meteor_rules.gd")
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
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	var sim := MatchSim.new()
	sim.setup(data, seed_value, 0)
	sim.time = Data.LATEST
	sim.meteor.launch(sim)
	var at: Vector3 = sim.meteor.spot
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(1280, 720)
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	var island := IslandView.new()
	_viewport.add_child(island)
	island.build(data)
	_camera = Camera3D.new()
	_camera.fov = 70.0
	_camera.far = 4000.0
	_viewport.add_child(_camera)
	var weather := Weather.new()
	weather.setup(seed_value, 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(data, island, weather)
	var client := MatchClient.new()
	var meteor := MeteorView.new()
	_viewport.add_child(meteor)
	meteor.setup(data, client)
	meteor.set_process(false)
	var side := Vector3(1, 0, -0.4).normalized()
	var eye := at + Vector3(-12, 0, 34)
	eye.y = data.height_at(eye.x, eye.z) + 3.0
	client.meteor = {"pos": at, "left": 9.0, "fall": Data.FALL_SECONDS, "radius": Data.RADIUS}
	meteor._process(0.3)
	await _shot("1_chute", eye, at.lerp(at + MeteorView.COME_FROM * 9.0 / Data.FALL_SECONDS, 0.6))
	var far := at + Vector3(120, 0, 260)
	far.y = maxf(data.height_at(far.x, far.z), 0.0) + 14.0
	await _shot("2_de_loin", far, at + Vector3(0, 100, 0))
	client.meteor.left = 1.2
	meteor._process(0.2)
	await _shot("3_cible", at + Vector3(0, 9, 19), at + Vector3(0, 4, 0))
	client.meteor.left = 0.0
	meteor._process(0.01)
	meteor._process(0.35)
	await _shot("4_impact", at + Vector3(4, 13, 30), at + Vector3(0, 2, 0))
	meteor._process(3.0)
	await process_frame
	var view := BossView.new()
	_viewport.add_child(view)
	view.setup({"id": 1, "kind": Data.BOSS, "pos": at, "heading": PI, "health": 1.0})
	for k in 20:
		view._process(0.05)
	await _shot("5_cratere", at + Vector3(0, 12, 20), at)
	await _shot("6_golem", at + Vector3(3.5, 2.4, 8.0), at + Vector3(0, 2.4, 0))
	await _shot("7_golem_profil", at + Vector3(8.0, 3.0, 1.0), at + Vector3(0, 2.3, 0))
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
