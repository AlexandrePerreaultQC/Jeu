extends SceneTree
## Images 1280x720 du Dragon de brume : la montagne de loin, la placette de l'énigme, le
## sentier verglacé, le nid, puis le dragon dans le ciel et au combat.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_dragon.gd -- --seed=1 --out=captures

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const DragonSiteView := preload("res://src/view/dragon_site_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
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
	client.dragon = {"s": DragonQuest.SEALED, "lit": 1, "egg": 0, "order": sim.dragon.order}
	var site := DragonSiteView.new()
	_viewport.add_child(site)
	site.setup(data, client)
	var creatures := CreaturesView.new()
	_viewport.add_child(creatures)
	creatures.setup(client)
	await create_timer(0.4).timeout
	var dragon := data.dragon
	var top := Vector3(dragon.pos.x, dragon.y, dragon.pos.y)
	var foot: float = dragon.foot
	var court := Vector3(dragon.court.x, dragon.court_y, dragon.court.y)
	var gate := Vector3(dragon.gate.x, dragon.court_y, dragon.gate.y)
	var out := ((court - top) * Vector3(1, 0, 1)).normalized()
	var side := Vector3(-out.z, 0, out.x)
	var far := top + side * 420.0 + out * 120.0
	far.y = maxf(data.height_at(far.x, far.z), 0.0) + 12.0
	await _shot("dragon_de_loin", far, top - Vector3.UP * 40.0)
	await _shot("dragon_montagne", top + out * 240.0 + side * 60.0 - Vector3.UP * 60.0, top - Vector3.UP * 50.0)
	# L'énigme : les statues, la stèle et la porte de glace.
	var away := ((court - gate) * Vector3(1, 0, 1)).normalized()
	await _shot("dragon_placette", gate + away * 4.0 + Vector3.UP * 4.5, court + away * 8.0 + Vector3.UP * 1.5)
	await _shot("dragon_porte", court + Vector3.UP * 4.0, gate + Vector3.UP * 3.0)
	# De près, de côté et d'en haut : rien ne doit flotter au-dessus de la pente.
	var across := Vector3(-away.z, 0, away.x)
	var views := {"cote": across * 8.0 + away * 4.0, "cote_2": -across * 8.0 + away * 4.0,
			"amont": -away * 10.0, "amont_2": -away * 7.0 + across * 6.0}
	for key: String in views:
		var eye: Vector3 = gate + views[key]
		eye.y = data.height_at(eye.x, eye.z) + 2.2
		await _shot("dragon_porte_" + key, eye, gate + Vector3.UP * 1.0)
	await _shot("dragon_statues_dos", court + away * 13.0 + across * 4.0 + Vector3.UP * 1.2, court + Vector3.UP * 1.0)
	var stele := Vector3(dragon.stele.x, data.height_at(dragon.stele.x, dragon.stele.y), dragon.stele.y)
	var read := ((court - stele) * Vector3(1, 0, 1)).normalized()
	await _shot("dragon_stele", stele + read * 5.0 + Vector3.UP * 2.2, stele + Vector3.UP * 1.4)
	# La montée : le verglas, puis le nid.
	client.dragon = {"s": DragonQuest.OPEN, "lit": 3, "egg": 0}
	await create_timer(3.2).timeout
	for patch: Dictionary in [dragon.ice[2], dragon.ice[4]]:
		var at := Vector3(patch.pos.x, data.height_at(patch.pos.x, patch.pos.y), patch.pos.y)
		var down := Vector3(patch.dir.x, 0, patch.dir.y)
		var high := at - down * 13.0
		high.y = data.height_at(high.x, high.z) + 6.0
		await _shot("dragon_verglas_%d" % dragon.ice.find(patch), high, at)
	await _shot("dragon_nid", top + out * 9.0 + Vector3.UP * 3.0, top + Vector3.UP * 0.8)
	await _shot("dragon_sommet", top + out * 34.0 + side * 10.0 + Vector3.UP * 16.0, top)
	# L'œuf est brisé : le dragon descend du ciel, puis se bat sur le plateau.
	sim.dragon.hatch(sim)
	var beast = sim.dragon.beast
	var hero := FighterView.new()
	_viewport.add_child(hero)
	var stand := top + out * 9.0
	hero.setup({"id": 2, "pos": stand, "heading": atan2(out.x, out.z), "weapon": "sword", "armor": 2, "shield": 1})
	var info: Dictionary = sim.dragon.mark(sim, top).c
	info.pos = top + side * 26.0 - out * 30.0 + Vector3.UP * 24.0
	info.heading = atan2(side.x - out.x, side.z - out.z) + PI
	client.dragon = {"s": DragonQuest.AWAKE, "lit": 3, "egg": 3, "c": info}
	client.creatures = {info.id: info}
	await create_timer(1.6).timeout
	await _shot("dragon_ciel", stand + out * 7.0 + Vector3.UP * 2.4, (info.pos as Vector3) - Vector3.UP * 6.0)
	await _shot("dragon_ciel_de_loin", far, top)
	info.pos = top
	info.heading = atan2(-out.x, -out.z)
	info.aloft = false
	beast.pos = top
	beast.heading = info.heading
	await create_timer(1.6).timeout
	await _shot("dragon_pose", stand + out * 9.0 + side * 5.0 + Vector3.UP * 3.0, top + Vector3.UP * 3.0)
	var move: Dictionary = BossCatalog.MOVES.dragon_breath
	client.boss_warned.emit(info.id, "dragon_breath", BossMoves.zones_for(sim, beast, move, sim.fighters[0], Vector2(out.x, out.z)), 1.0)
	await create_timer(1.5).timeout
	await _shot("dragon_souffle", top + out * 13.0 + side * 17.0 + Vector3.UP * 6.0, top + out * 6.0 + Vector3.UP * 2.0)
	await _shot("dragon_combat_de_loin", far, top)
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
