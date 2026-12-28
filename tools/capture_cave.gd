extends SceneTree
## Images de la caverne du troll, ou d'une grotte de la sorte donnée, dehors et dedans.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_cave.gd -- --seed=1 --out=captures [--quality=minimal] [--kind=goblin_warren [--nth=2]]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Weather := preload("res://src/world/weather.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Display := preload("res://src/view/display_settings.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Player := preload("res://src/player/player.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Population := preload("res://src/creatures/population.gd")
const MatchServer := preload("res://src/net/match_server.gd")

var _viewport: SubViewport
var _camera: Camera3D
var _ambience: Ambience
var _out := "captures"
var _quality := "normal"
var _hour := 11.0


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	var kind := "troll_cave"
	var nth := 1
	var boss := "" # --boss=troll_epaves : cette version du troll dans sa salle
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--kind="):
			kind = arg.get_slice("=", 1)
		elif arg.begins_with("--boss="):
			boss = arg.get_slice("=", 1)
		elif arg.begins_with("--nth="):
			nth = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--hour="):
			_hour = arg.get_slice("=", 1).to_float()
		elif arg.begins_with("--quality="):
			_quality = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(1280, 720)
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	if boss != "":
		for l: Dictionary in data.mountains:
			if l.kind == kind:
				l.boss = boss
	var island := IslandView.new()
	island.display = Display.resolve(_quality)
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
	var view := CreaturesView.new()
	_viewport.add_child(view)
	view.setup(client)
	var lair: Dictionary
	for l in data.mountains:
		if l.kind == kind:
			nth -= 1
			if nth == 0:
				lair = l
	if lair.has("net"):
		await _net(data, lair, client, "%s_%s_%d_%d_" % [kind, _quality, seed_value, int(_hour)])
		quit()
		return
	var at := Vector3(lair.pos.x, lair.y, lair.pos.y)
	var dir := Vector3(cos(lair.rot), 0, sin(lair.rot))
	var side := Vector3(-dir.z, 0, dir.x)
	var man := at + dir * 9.0 + side * 2.0
	var bot := FighterView.new()
	_viewport.add_child(bot)
	bot.setup({"id": 2, "pos": man, "heading": atan2(dir.x, dir.z), "weapon": "sword", "armor": 2, "shield": 1})
	if kind == "troll_cave":
		client.creatures = {1: {"id": 1, "kind": boss if boss != "" else "troll", "pos": at, "heading": atan2(-dir.x, -dir.z),
				"speed": 0.0, "weapon": "troll_club", "armor": 0, "shield": 0, "health": 0.7}}
	else:
		for line: Array in lair.spec.crew[lair.tier]:
			for k in int(line[1]):
				var id := client.creatures.size() + 1
				client.creatures[id] = {"id": id, "kind": line[0], "heading": atan2(-dir.x, -dir.z) + 0.3 * k,
						"pos": at + side * (2.2 * id - 6.0) - dir * (1.0 + id % 2 * 1.5), "speed": 0.0,
						"weapon": "fangs", "armor": 0, "shield": 0, "rider": 0}
	var p := "%s_%s_%d_%d_" % [boss if boss != "" else kind, _quality, seed_value, int(_hour)]
	var map := IslandView.map_image(data)
	map.save_png("%s/%scarte.png" % [_out, p])
	await create_timer(0.6).timeout
	await _shot(p + "loin", at + dir * 190.0 + side * 60.0 + Vector3.UP * 55.0, at + Vector3.UP * 12.0)
	await _shot(p + "cote", at - side * 140.0 + dir * 90.0 + Vector3.UP * 75.0, at + Vector3.UP * 12.0)
	await _shot(p + "entree", at + dir * 72.0 + Vector3.UP * 4.0, at + Vector3.UP * 9.0)
	await _shot(p + "bouche", at + dir * 52.0 + side * 2.0 + Vector3.UP * 3.0, at + Vector3.UP * 5.0)
	await _shot(p + "dessus", at + dir * 120.0 + Vector3.UP * 130.0, at)
	# Comme le joueur : la caméra à bras de la troisième personne, dedans.
	await _third(data, p + "galerie", at + dir * 32.0, at, -0.1)
	await _third(data, p + "salle", man, at, -0.2)
	await _third(data, p + "salle_haut", man, at, 0.35)
	await _shot(p + "monstres", at + dir * 5.5 - side * 1.0 + Vector3.UP * 2.4, at - dir * 2.0 - side * 1.0 + Vector3.UP * 1.0)
	await _third(data, p + "paroi", at - dir * 14.0 + side * 6.0, at + dir * 20.0, -0.45)
	await _third(data, p + "sortie", at + dir * 8.0, at + dir * 50.0, -0.05)
	quit()


## La caméra du jeu (bras de 5 m, pivot à 2,25 m) derrière « feet », tournée vers « toward ».
func _third(data: RefCounted, shot: String, feet: Vector3, toward: Vector3, tilt: float) -> void:
	feet.y = data.height_at(feet.x, feet.z)
	var look := toward - feet
	var yaw := Node3D.new()
	yaw.position = feet + Vector3.UP * Player.PIVOT_HEIGHT
	yaw.rotation.y = atan2(-look.x, -look.z)
	_viewport.add_child(yaw)
	var pitch := Node3D.new()
	pitch.rotation.x = tilt
	yaw.add_child(pitch)
	var arm := SpringArm3D.new()
	var probe := SphereShape3D.new()
	probe.radius = 0.25
	arm.shape = probe
	arm.spring_length = 7.0
	pitch.add_child(arm)
	var end := Node3D.new()
	arm.add_child(end)
	for k in 6:
		await physics_frame
	print(shot, " : bras ", arm.get_hit_length())
	_camera.global_transform = end.global_transform
	await _render(shot, _camera.global_position)
	yaw.queue_free()


func _shot(shot: String, from: Vector3, to: Vector3) -> void:
	_camera.look_at_from_position(from, to)
	await _render(shot, from)


func _render(shot: String, eye: Vector3) -> void:
	_ambience.freeze({"hour": _hour, "night": 0.0 if _hour > 6.0 and _hour < 20.0 else 1.0, "rain": 0.0, "fog": 0.0, "cloud": 0.12, "kind": "clair"})
	_ambience.update(0.0, 5.0, Vector3(0, -900, 0), eye)
	for k in 3:
		await process_frame
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await process_frame
	await process_frame
	_viewport.get_texture().get_image().save_png("%s/%s.png" % [_out, shot])
	print("Image : ", shot)


## Une grotte en réseau : la carte, dehors, chaque entrée, puis les galeries et les salles à
## hauteur de joueur, avec ses vrais monstres.
func _net(data, cave: Dictionary, client: MatchClient, p: String) -> void:
	IslandView.map_image(data).save_png("%s/%scarte.png" % [_out, p])
	var server := MatchServer.new()
	server.start(data, 1, 0)
	for c in server.sim.population.list:
		if c.group == Population.CAVE_GROUP + data.caves.find(cave):
			client.creatures[c.id] = {"id": c.id, "kind": c.kind, "heading": c.heading, "pos": c.pos, "speed": 0.0,
					"weapon": c.weapon(), "armor": c.armor, "shield": c.shield, "rider": 0}
	await create_timer(0.8).timeout
	var at := Vector3(cave.pos.x, cave.y, cave.pos.y)
	# Du côté d'une entrée : le terrain y est dégagé.
	var front: Vector2 = cave.net.mouths[0].dir
	var far := at + Vector3(front.x, 0.0, front.y).rotated(Vector3.UP, 0.4) * 150.0
	far.y = data.height_at(far.x, far.z) + 45.0
	await _shot(p + "loin", far, at + Vector3.UP * 8.0)
	for k in cave.net.mouths.size():
		var mouth: Dictionary = cave.net.mouths[k]
		var out := Vector3(mouth.dir.x, 0, mouth.dir.y)
		var side := Vector3(-out.z, 0, out.x)
		var foot := _on(data, CaveNet.mouth_spot(cave, mouth))
		await _shot(p + "entree%d" % k, foot + out * 34.0 + side * 9.0 + Vector3.UP * 6.0, foot + Vector3.UP * 4.0)
		await _shot(p + "seuil%d" % k, foot + out * 6.0 + Vector3.UP * 2.6, foot - out * 10.0 + Vector3.UP * 1.6)
	for k in cave.net.ways.size():
		var way: Array = cave.net.ways[k]
		var a := _on(data, CaveNet.spot(cave, Vector2(way[0])))
		var b := _on(data, CaveNet.spot(cave, Vector2(way[1])))
		await _shot(p + "galerie%d" % k, a + Vector3.UP * 2.5, b + Vector3.UP * 1.5)
	for room: Dictionary in cave.net.rooms:
		var half := (Vector2(room.half) * 4.0 - Vector2(2.5, 2.5))
		var a := _on(data, CaveNet.spot(cave, Vector2(room.at)) + half * Vector2(-1, -0.6))
		var b := _on(data, CaveNet.spot(cave, Vector2(room.at)) + half * Vector2(0.4, 0.3))
		await _shot(p + "salle_" + room.name, a + Vector3.UP * 2.8, b + Vector3.UP * 0.8)
	for id: int in client.creatures: # un portrait du premier de chaque sorte
		var c: Dictionary = client.creatures[id]
		if client.creatures.values().filter(func(o: Dictionary) -> bool: return o.kind == c.kind)[0].id != id:
			continue
		var look := Vector3(-sin(c.heading), 0, -cos(c.heading))
		await _shot(p + "portrait_" + c.kind, c.pos + look * 2.3 + Vector3(0.7, 1.5, 0.4), c.pos + Vector3.UP * 0.7)


func _on(data, p: Vector2) -> Vector3:
	return Vector3(p.x, data.height_at(p.x, p.y), p.y)
