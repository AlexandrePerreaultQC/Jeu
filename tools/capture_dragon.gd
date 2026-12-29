extends SceneTree
## La montagne du dragon et ce qui s'y passe, dans le vrai jeu : l'énigme, la montée et ses rafales, le nid, puis le
## dragon dans le ciel et au combat. Chaque île n'a qu'une des trois montagnes (DragonPlan, « layout »).
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_dragon.gd -- --seed=1 --out=captures [--vues=porte,rafale,souffle] [--taille=1280x720]
## Pour juger la montagne seule, et non l'île autour : --mesure dit ses appels et ses triangles.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const DragonSiteView := preload("res://src/view/dragon_site_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const BossCatalog := preload("res://src/creatures/boss_catalog.gd")

const DAY := 9.0
const NIGHT := 22.5
## Dans le repère de la montagne (DragonPlan.frame) : d'où, vers où, champ (degrés), heure, échos déjà justes.
const PLACES := {
	"ensemble": [Vector3(-74.8, -53.2, -80.7), Vector3(-10.4, -42.0, -12.3), 75.0, DAY, 1],
	"ensemble_nuit": [Vector3(-74.8, -53.2, -80.7), Vector3(-10.4, -42.0, -12.3), 75.0, NIGHT, 1],
	"placette": [Vector3(-92.4, -80.7, -35.5), Vector3(-66.8, -94.4, -26.9), 62.0, DAY, 1],
	"placette_nuit": [Vector3(-92.4, -80.7, -35.5), Vector3(-66.8, -94.4, -26.9), 62.0, NIGHT, 1],
	"porte": [Vector3(-74.9, -95.2, -24.7), Vector3(-63.3, -88.6, -36.0), 68.0, DAY, 2],
	"porte_nuit": [Vector3(-74.9, -95.2, -24.7), Vector3(-63.3, -88.6, -36.0), 68.0, NIGHT, 3],
	"gardiens": [Vector3(-71.7, -95.3, -31.1), Vector3(-73.9, -94.0, -20.3), 60.0, 14.5, 1],
	"stele": [Vector3(-72.4, -95.3, -28.0), Vector3(-76.5, -94.4, -37.0), 58.0, 13.0, 0],
	"falaise": [Vector3(-42.4, -33.2, -64.5), Vector3(-19.5, -18.0, -22.0), 64.0, 7.0, 0],
	"falaise_nuit": [Vector3(-42.4, -33.2, -64.5), Vector3(-19.5, -18.0, -22.0), 64.0, NIGHT, 0],
	"nid": [Vector3(-10.1, 2.7, 8.4), Vector3(4.8, 2.4, -1.4), 62.0, DAY, 3],
	"nid_nuit": [Vector3(-10.1, 2.7, 8.4), Vector3(4.8, 2.4, -1.4), 62.0, NIGHT, 3],
}
## Le long du sentier, avec un grimpeur à l'abri de cette colonne : d'où et vers où [s, écart, haut], champ, heure,
## secondes depuis que la rafale s'est levée là où il se tient.
const COLUMN := 3
const CLIMB := {
	"accalmie": [[8.2, 1.6, 2.3], [-6.8, -1.0, 2.2], 64.0, DAY, 7.6],
	"rafale_vient": [[8.2, 1.6, 2.3], [-6.8, -1.0, 2.2], 64.0, DAY, 1.75],
	"rafale": [[8.2, 1.6, 2.3], [-6.8, -1.0, 2.2], 64.0, DAY, 3.0],
	"rafale_nuit": [[8.2, 1.6, 2.3], [-6.8, -1.0, 2.2], 64.0, NIGHT, 3.0],
	"rafale_dos": [[3.8, -4.2, 2.1], [-4.8, 0.8, 1.6], 68.0, DAY, 3.0],
	"rafale_dessus": [[15.2, 5.5, 11.0], [-2.8, -1.0, 0.0], 60.0, DAY, 3.0],
}
## L'œuf brisé : il descend du ciel, se pose, souffle.
const FIGHT := ["ciel", "pose", "souffle", "combat_de_loin"]

var args := {"seed": "1", "out": "captures", "vues": "", "taille": "1280x720", "mesure": ""}
var data: RefCounted
var site: Dictionary
var sim: MatchSim
var client: MatchClient
var _viewport: SubViewport
var _camera: Camera3D
var _island: IslandView
var _ambience: Ambience
var _lights: LightsView
var _moving: DragonSiteView
var _hero: FighterView


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	for a in OS.get_cmdline_user_args():
		args[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1) if "=" in a else "oui"
	DirAccess.make_dir_recursive_absolute(args.out)
	data = IslandGenerator.generate(int(args.seed))
	site = data.dragon
	if site.is_empty():
		print("Cette île n'a pas de dragon.")
		quit()
		return
	RenderingServer.render_loop_enabled = false # rien ici ne dépend des images : on ne dessine que ce qu'on garde
	_build()
	var wanted: PackedStringArray = args.vues.split(",", false)
	if wanted.is_empty():
		wanted = PackedStringArray(PLACES.keys() + CLIMB.keys() + FIGHT)
	var frame := DragonPlan.frame(site)
	for name in wanted:
		if PLACES.has(name):
			var v: Array = PLACES[name]
			client.dragon = {"s": DragonQuest.SEALED, "lit": v[4], "egg": 0, "order": [1, 0, 2]}
			await _shot(name, frame * (v[0] as Vector3), frame * (v[1] as Vector3), v[2], v[3])
		elif CLIMB.has(name):
			await _climber(name)
	if wanted.has(FIGHT[0]) or wanted.has(FIGHT[1]) or wanted.has(FIGHT[2]) or wanted.has(FIGHT[3]):
		await _fight(wanted)
	quit()


func _build() -> void:
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(int(args.taille.get_slice("x", 0)), int(args.taille.get_slice("x", 1)))
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_viewport)
	_island = IslandView.new()
	_island.display = DisplaySettings.resolve("normal")
	_viewport.add_child(_island)
	_island.build(data)
	_camera = Camera3D.new()
	_camera.far = 4000.0
	_camera.near = 0.12
	_viewport.add_child(_camera)
	_camera.make_current()
	var weather := Weather.new()
	weather.setup(int(args.seed), 1)
	_ambience = Ambience.new()
	_viewport.add_child(_ambience)
	_ambience.setup(data, _island, weather)
	_lights = LightsView.new()
	_viewport.add_child(_lights)
	_lights.setup(data, _island.display)
	sim = MatchSim.new()
	sim.setup(data, 1, 0)
	client = MatchClient.new()
	_moving = DragonSiteView.new()
	_viewport.add_child(_moving)
	_moving.setup(data, client)


## Le grimpeur à l'abri de sa colonne, et la rafale là où il se tient.
func _climber(name: String) -> void:
	var v: Array = CLIMB[name]
	var spot := DragonWind.shelter(COLUMN)
	var seen := []
	for k in 2:
		var s := spot.x + float(v[k][0])
		var p := DragonPlan.point(site, s, float(v[k][1]))
		seen.append(Vector3(p.x, DragonPlan.ramp_y(site, s) + float(v[k][2]), p.y))
	client.dragon = {"s": DragonQuest.OPEN, "lit": 3, "egg": 0, "order": [1, 0, 2]}
	_stand(DragonPlan.point(site, spot.x, spot.y), DragonPlan.point(site, spot.x - 4.0, spot.y))
	# La quatrième rafale, « v[4] » secondes après qu'elle s'est levée ici.
	var clock := 3.0 * float(DragonWind.WIND.every) + spot.x / float(DragonWind.WIND.front) + float(v[4])
	await _shot(name, seen[0], seen[1], v[2], v[3], clock)
	_hero.queue_free()


func _stand(at: Vector2, toward: Vector2) -> void:
	_hero = FighterView.new()
	_viewport.add_child(_hero)
	_hero.setup({"id": 2, "pos": Vector3(at.x, data.surface_at(at.x, at.y), at.y),
			"heading": atan2(at.x - toward.x, at.y - toward.y), "weapon": "sword", "armor": 2, "shield": 1})


func _fight(wanted: PackedStringArray) -> void:
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	var court := Vector3(site.court.x, site.court_y, site.court.y)
	var out := ((court - top) * Vector3(1, 0, 1)).normalized()
	var side := Vector3(-out.z, 0, out.x)
	var creatures := CreaturesView.new()
	_viewport.add_child(creatures)
	creatures.setup(client)
	sim.dragon.hatch(sim)
	var beast = sim.dragon.beast
	var stand := top + out * 9.0
	_stand(Vector2(stand.x, stand.z), Vector2(top.x, top.z))
	var info: Dictionary = sim.dragon.mark(sim, top).c
	info.pos = top + side * 26.0 - out * 30.0 + Vector3.UP * 24.0
	info.heading = atan2(side.x - out.x, side.z - out.z) + PI
	client.dragon = {"s": DragonQuest.AWAKE, "lit": 3, "egg": 3, "c": info}
	await _tell(info)
	if wanted.has("ciel"):
		await _shot("ciel", stand + out * 7.0 + Vector3.UP * 2.4, (info.pos as Vector3) - Vector3.UP * 6.0)
	info.pos = top
	info.heading = atan2(-out.x, -out.z)
	info.aloft = false
	beast.pos = top
	beast.heading = info.heading
	await _tell(info)
	if wanted.has("pose"):
		await _shot("pose", _view_of(top + Vector3.UP * 3.0, out, 19.0, 3.0), top + Vector3.UP * 3.0)
	var move: Dictionary = BossCatalog.MOVES.dragon_breath
	client.boss_warned.emit(info.id, "dragon_breath", BossMoves.zones_for(sim, beast, move, sim.fighters[0], Vector2(out.x, out.z)), 1.0)
	await create_timer(1.5).timeout
	if wanted.has("souffle"):
		await _shot("souffle", _view_of(top + Vector3.UP * 3.0, out.rotated(Vector3.UP, 0.9), 16.0, 5.0), top + out * 6.0 + Vector3.UP * 2.0)
	if wanted.has("combat_de_loin"):
		await _shot("combat_de_loin", _view_of(top + Vector3.UP * 12.0, side, 400.0, 12.0), top)


## Un instantané du dragon n'est lu qu'une fois (creatures_view.gd) : on en envoie de neufs, le temps qu'il arrive.
func _tell(info: Dictionary) -> void:
	for k in 20:
		client.creatures = {info.id: info.duplicate()}
		await create_timer(0.1).timeout


## D'où voir ce point, à cette distance : de ce côté-là, ou du plus proche d'où rien ne le cache.
func _view_of(goal: Vector3, way: Vector3, away: float, high: float) -> Vector3:
	var from := goal
	for k in 24:
		from = goal + way.rotated(Vector3.UP, ceilf(k * 0.5) * (0.26 if k % 2 == 0 else -0.26)) * away
		from.y = maxf(data.surface_at(from.x, from.z), 0.0) + high
		if sim.ground.ray_hit(from, goal) >= 1.0:
			break
	return from


## Le temps que tout s'éveille, puis l'image, seule dessinée.
func _shot(name: String, from: Vector3, to: Vector3, lens := 65.0, hour := DAY, clock := 0.0) -> void:
	_camera.fov = lens
	_camera.look_at_from_position(from, to)
	_ambience.freeze({"hour": hour, "night": float(hour == NIGHT), "rain": 0.0, "fog": 0.0, "cloud": 0.2, "kind": "clair"})
	for k in 15:
		RenderingServer.render_loop_enabled = k >= 12
		_ambience.update(clock, 0.2, from - Vector3.UP * 900.0, from)
		_lights.update(0.3, from, _ambience.sky_now, _island.environment.fog_density)
		_moving._process(0.25)
		await process_frame
	await RenderingServer.frame_post_draw
	_viewport.get_texture().get_image().save_png("%s/dragon_%s.png" % [args.out, name])
	print("Image : ", name)
	if args.mesure != "":
		await _measure()
	RenderingServer.render_loop_enabled = false


func _measure() -> void:
	var info := func(what: Viewport.RenderInfo) -> int: return _viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, what)
	var calls: int = info.call(Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
	var faces: int = info.call(Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
	var own: Array[Node] = _viewport.find_children("Lieu_*", "Node3D", true, false)
	own.append(_moving)
	for node: Node3D in own:
		node.visible = false
	for k in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	print("   appels %d, dont %d pour la montagne ; triangles %d, dont %d" % [calls, calls - int(info.call(Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)),
			faces, faces - int(info.call(Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))])
	for node: Node3D in own:
		node.visible = true
