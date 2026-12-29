extends SceneTree
## Ce qui se prépare d'avance : les îles rangées sur le disque (island_store.gd), le résultat regardé sans
## être pris (next_match.gd), le décor construit dans un fil (view_maker.gd), puis tout cela dans le jeu.
## godot --headless --path . -s tests/store_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandStore := preload("res://src/game/island_store.gd")
const IslandView := preload("res://src/world/island_view.gd")
const NextMatch := preload("res://src/game/next_match.gd")
const Sharpness := preload("res://src/view/sharpness.gd")
const ViewMaker := preload("res://src/view/view_maker.gd")

const PATH := "user://essai-ile.dat"
const SEED := 3
const SMALL := {"map_size": 90}

var _errors := ErrorCounter.new()
var _started := false
var _failures := 0


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var data := IslandGenerator.generate(SEED)
	_test_store(data)
	_test_peek()
	await _test_maker(data)
	await _test_game()
	DirAccess.remove_absolute(PATH)
	print("RÉSUMÉ store_test : %d échec(s), %d erreur(s) de script" % [_failures, _errors.count])
	quit(1 if _failures + _errors.count > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC store : ", what)


func _test_store(data: IslandData) -> void:
	DirAccess.remove_absolute(PATH)
	_check(IslandStore.peek(PATH).is_empty(), "une île sans fichier")
	IslandStore.keep(PATH, data)
	_check(IslandStore.peek(PATH).get("seed") == SEED, "l'île rangée n'est pas annoncée")
	_check(IslandStore.holds(PATH, SEED, {}), "l'île rangée n'est pas reconnue")
	_check(not IslandStore.holds(PATH, SEED + 1, {}), "un autre numéro est accepté")
	_check(not IslandStore.holds(PATH, SEED, SMALL), "d'autres réglages sont acceptés")
	var since := Time.get_ticks_msec()
	var back := IslandStore.fetch(PATH, SEED)
	print("île relue en %d ms" % (Time.get_ticks_msec() - since))
	for name in IslandStore._fields(data):
		_check(typeof(back.get(name)) == typeof(data.get(name)) and back.get(name) == data.get(name), "« %s » a changé" % name)
	_check(data.rock_cells.is_empty() or back.rock_cells.values()[0] in back.mountains, "montagne perdue")
	_check((back.peak == null) == (data.peak == null), "le sol de la montagne manque")
	if data.peak != null:
		_check(back.peak.heights == data.peak.heights and back.peak.frame == data.peak.frame and back.peak.box == data.peak.box,
				"le sol de la montagne a changé")
	_check(IslandStore.peek(PATH).is_empty(), "une île déjà prise reste rangée")
	IslandStore.keep(PATH, data)
	# Abîmée : ignorée, sans erreur.
	var bytes := FileAccess.get_file_as_bytes(PATH)
	bytes[bytes.size() - 100] ^= 0xFF
	_write(bytes)
	_check(IslandStore._read(PATH) == null, "une île abîmée est acceptée")
	_write(bytes.slice(0, 40))
	_check(IslandStore._read(PATH) == null, "une île tronquée est acceptée")
	_check(IslandStore.fetch(PATH, SEED, {}, [true]) == null, "la génération de secours ne s'interrompt pas")


func _write(bytes: PackedByteArray) -> void:
	var file := FileAccess.open(PATH, FileAccess.WRITE)
	file.store_buffer(bytes)
	file.close()


func _test_peek() -> void:
	var next := NextMatch.new()
	next.prepare(["solo"], func() -> Dictionary: return {"data": 1})
	while next.peek().is_empty():
		OS.delay_msec(1)
	_check(next.pending(), "regarder le résultat le fait disparaître")
	next.prepare(["duo"], func() -> Dictionary: return {"data": 2})
	_check(next.take(["solo"], Callable()).wait_to_finish().data == 1, "le résultat regardé n'est pas rendu")
	_check(not next.pending(), "le résultat est rendu deux fois")
	next.prepare(["solo"], func() -> Dictionary: return {"data": 3})
	while next.peek().is_empty():
		OS.delay_msec(1)
	_check(next.take(["duo"], func(made: Dictionary) -> Dictionary: return {"data": made.data * 10}).wait_to_finish().data == 30,
			"un autre mode ne refait pas la partie")


func _test_maker(data: IslandData) -> void:
	var display := DisplaySettings.resolve(DisplaySettings.DEFAULT)
	var plain := IslandView.new()
	plain.display = display
	plain.build(data)
	var maker := ViewMaker.new()
	maker.start(_view(display), data)
	# Sans rendre la main : attendre sur place ne doit jamais bloquer le jeu.
	var made := maker.take(data, display)
	_check(made != null and not ViewMaker.working(), "le décor n'est pas rendu")
	_check(_shape(made) == _shape(plain), "le décor construit à part diffère")
	made.free()
	plain.free()
	maker.start(_view(display), data)
	await process_frame
	_check(maker.take(data, DisplaySettings.resolve("minimal")) == null, "un autre affichage est accepté")
	_check(not ViewMaker.working(), "un décor jeté se construit encore")


func _view(display: Dictionary) -> IslandView:
	var view := IslandView.new()
	view.display = display
	return view


## Ce que contient un décor : nœuds par sorte, et triangles.
func _shape(view: Node3D) -> Dictionary:
	var out := {}
	for node in view.find_children("*", "", true, false):
		out[node.get_class()] = out.get(node.get_class(), 0) + 1
		if node is MeshInstance3D and node.mesh is ArrayMesh:
			for k in node.mesh.get_surface_count():
				out.points = out.get("points", 0) + node.mesh.surface_get_array_len(k)
	return out


## Le décor se construit derrière l'écran de départ, puis la partie le reprend.
func _test_game() -> void:
	var main: Node = load("res://src/main.tscn").instantiate()
	main.ask_mode = true
	main.prepare_ahead = true
	main.quality = "minimal"
	root.add_child(main)
	for turn in 2: # le second passage après un changement d'affichage
		while not main._ahead.holds(main._next.peek().get("data"), DisplaySettings.resolve(main.quality, main.shadows)) \
				or ViewMaker.working():
			await process_frame
		if turn == 0:
			main.quality = "leger" if DisplaySettings.PRESETS.has("leger") else DisplaySettings.DEFAULT
	var ready: Node3D = main._ahead._view
	main._menu.chosen.emit("solo")
	while main._view == null:
		await process_frame
	_check(main._view == ready, "la partie refait le décor déjà prêt")
	_check(main._view.data == main.data and main.player != null, "la partie n'a pas la bonne île")
	main._keep_saves = true
	main._sharpen()
	main._keep_saves = false
	_check(main._view.has_node(Sharpness.NAME), "la netteté automatique manque")
	# Un décor devenu inutile n'est pas attendu, et le menu prépare l'île qu'il lancera.
	main._prepare_next(777)
	main._quit_match()
	_check(main._start_seed == 777, "le menu lance une autre île que celle préparée")
	while not main._ahead.busy():
		await process_frame
	main.quality = "minimal"
	await process_frame
	_check(main._ahead._stop.size() > 0 or main._ahead.holds(main._next.peek().data, DisplaySettings.resolve("minimal", main.shadows)),
			"un décor périmé continue")
	await process_frame
	root.remove_child(main) # en pleine préparation : la fermeture ne se bloque pas
	main.free()
	_check(not ViewMaker.working(), "un décor se construit encore après la fermeture")
