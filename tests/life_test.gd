extends SceneTree
## La vie de l'île : postes de travail au sec et hors des murs, les mêmes pour un même
## numéro ; outils tenus et qui touchent l'ouvrage ; poissons, fanions et feux ; volets qui se
## ferment puis se rouvrent ; herbe couchée dans les hautes herbes seulement.
## godot --headless --path . -s tests/life_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const WorkSpots := preload("res://src/world/work_spots.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const WildlifeView := preload("res://src/view/wildlife_view.gd")
const ShuttersView := preload("res://src/view/shutters_view.gd")
const TracksView := preload("res://src/view/tracks_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Routine := preload("res://src/creatures/routine.gd")
const WorkCatalog := preload("res://src/view/work_catalog.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const Folk := preload("res://src/creatures/folk.gd")
const Routines := preload("res://src/creatures/routine_catalog.gd")

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


func _run() -> void:
	await process_frame
	var data := IslandGenerator.generate(1)
	_test_spots(data)
	_test_jobs(data)
	_test_tools()
	_test_fish(data)
	_test_shutters(data)
	_test_grass(data)
	await process_frame
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ : vie de l'île, %d vérification(s), %d échec(s), %d erreur(s)%s"
			% [_checks, _failures, _errors.count, " : ÉCHEC" if failed else ""])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


func _test_spots(data: RefCounted) -> void:
	var spots := WorkSpots.find(data)
	_check(spots == WorkSpots.find(data), "postes stables")
	_check(spots.any(func(s: Dictionary) -> bool: return s.place == "forge"), "au moins une forge")
	_check(spots.any(func(s: Dictionary) -> bool: return s.place == "shore"), "au moins un pêcheur")
	for spot in spots:
		var p: Vector2 = spot.pos
		_check(data.height_at(p.x, p.y) >= 0.2, "poste dans l'eau %s" % p)
		_check(data.blocked[data.index_at(p.x, p.y)] == 0, "poste dans un obstacle %s" % p)


func _test_jobs(data: RefCounted) -> void:
	for job: Dictionary in Routines.JOBS.values():
		_check(WorkCatalog.WORK.has(job.place), "métier sans allure : %s" % job.place)
	var server := MatchServer.new()
	server.start(data, 1, 2)
	var held := {}
	for c: RefCounted in server.sim.population.routine.list:
		var step: Dictionary = c.day.get("craft", {})
		if step.get("place", "") in WorkCatalog.WORK:
			held[step.place] = true
	_check(held.has("forge") and held.has("shore"), "personne au travail : %s" % held)
	_check(Routine.place_at("villager", 8.0) == "market", "marché du matin")
	_check(Routine.place_at("villager", 13.2) == "meal", "repas")


## Chaque modèle à son poste, même arrêté un peu à côté : les outils dans les mains, et au moment du
## coup, sur l'ouvrage.
func _test_tools() -> void:
	for job: Dictionary in Routines.JOBS.values():
		var entry: Dictionary = WorkCatalog.WORK[job.place]
		for breed in Folk.LOOKS[job.kind].size():
			for off: Vector3 in [Vector3.ZERO, Vector3(0.05, 0, 0), Vector3(-0.05, 0, 0), Vector3(0, 0, 0.05), Vector3(0, 0, -0.05)]:
				var mark: Vector3 = entry.get("mark", Vector3.ZERO) + off - Vector3(0, 0, entry.ahead)
				var who: Node3D = CreaturesView.make(job.kind)
				root.add_child(who)
				who.setup({"id": 1, "kind": job.kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0,
						"weapon": "fists", "armor": 0})
				who.set_process(false)
				for k in 60:
					who.work(job.place, 0.0, maxf(entry.impact, 0.0) * float(entry.beat), mark)
					who._animate(1.0 / 60.0)
				var what := "%s %d, à %s" % [job.place, breed, off]
				for i in who._tools.size():
					var tool: MeshInstance3D = who._tools[i]
					var held: float = tool.global_position.distance_to(who._rig.wrists[1 - i].global_position)
					_check(held < 0.03, "%s : outil %d à %.2f m de la main" % [what, i, held])
					var near := INF
					for v: Vector3 in tool.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
						near = minf(near, (tool.global_transform * v).distance_to(mark))
					_check(near < 0.03 or not entry.has("mark"), "%s : outil %d à %.2f m de l'ouvrage" % [what, i, near])
				who.free()


func _test_fish(data: RefCounted) -> void:
	var client := MatchClient.new()
	var player := Node3D.new()
	root.add_child(player)
	player.position = Vector3(5000, 0, 5000)
	var view := WildlifeView.new()
	root.add_child(view)
	view.setup(data, client, player, null, DisplaySettings.PRESETS.normal)
	view.set_process(false)
	_check(view.campfires.size() > 0, "aucun feu de camp")
	var river: PackedVector3Array = data.rivers[0].points
	view.update(0.1, river[2] + Vector3(0, 3, 3), {"hour": 11.0, "night": 0.0, "rain": 0.0})
	_check(view.counts.fish > 0 and view.counts.fish <= int(DisplaySettings.PRESETS.normal.fish),
			"poissons : %d" % view.counts.fish)
	view.free()
	player.free()


func _test_shutters(data: RefCounted) -> void:
	var client := MatchClient.new()
	var player := Node3D.new()
	root.add_child(player)
	var view := ShuttersView.new()
	root.add_child(view)
	view.setup(data, client, player)
	var home := Vector3.INF
	for b: Dictionary in data.buildings:
		if b.has("village") and BuildingPlan.enterable(b.kind):
			home = b.pos
			break
	client.arrow_fired.emit(1, 2, home, Vector3.FORWARD, 30.0, "bow")
	_check(not view.shut.is_empty(), "un tir à côté ferme les volets")
	view._process(ShuttersView.HOLD + 1.0)
	_check(view.shut.is_empty(), "ils se rouvrent au calme")
	view.fight_at(Vector3(5000, 0, 5000))
	_check(view.shut.is_empty(), "un combat loin ne ferme rien")
	view.free()
	player.free()


func _test_grass(data: RefCounted) -> void:
	var view := TracksView.new()
	root.add_child(view)
	view.setup(data, MatchClient.new())
	view.set_process(false)
	_check(view.in_grass(data.grass[0].pos), "dans la touffe")
	_check(not view.in_grass(Vector3(5000, 0, 5000)), "hors de l'herbe")
	view.free()
