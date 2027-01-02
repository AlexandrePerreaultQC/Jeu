extends SceneTree
## La page de chargement (loading_page.gd) : son drakkar suit le vrai avancement (load_steps.gd), ne recule
## jamais, et l'écran continue de bouger pendant que l'île et son décor se préparent.
## godot --headless --path . -s tests/loading_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandView := preload("res://src/world/island_view.gd")
const LoadSteps := preload("res://src/game/load_steps.gd")
const LoadingPage := preload("res://src/ui/loading_page.gd")
const LoadingSea := preload("res://src/ui/loading_sea.gd")
const ViewMaker := preload("res://src/view/view_maker.gd")

const SEED := 3
const STAGES := 12 ## places différentes que le drakkar prend au moins, sur vingt
const FROZEN_MS := 4000 ## bâti sur place, le décor figeait la page de 15 à 20 s ; large, d'autres essais tournent à côté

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
	_test_steps()
	_test_page()
	_test_stale()
	await _test_game()
	print("RÉSUMÉ loading_test : %d échec(s), %d erreur(s) de script" % [_failures, _errors.count])
	quit(1 if _failures + _errors.count > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC chargement : ", what)


func _test_steps() -> void:
	var steps := LoadSteps.new()
	_check(steps.total() == 0.0, "rien n'est fait au départ")
	steps.tell(0.5, "island")
	steps.tell(0.2, "island")
	_check(steps.of("island") == 0.5, "une étape recule")
	for step: String in LoadSteps.SHARES:
		steps.tell(1.0, step)
	_check(is_equal_approx(steps.total(), 1.0), "les étapes ne font pas un tout")
	var last := 0.0
	for share: float in IslandView.BUILD_STEPS.values():
		_check(share >= last, "le décor recule")
		last = share
	_check(last == 1.0, "le décor n'arrive pas au bout")


func _test_page() -> void:
	var page := LoadingPage.new()
	root.add_child(page)
	page.open("Génération de l'île…")
	page.tell(0.4) # déjà fait avant d'ouvrir
	_check(page._sea.goal == 0.0, "le drakkar ne part pas du bord")
	page.tell(0.7)
	_check(is_equal_approx(page._sea.goal, 0.5), "la moitié du reste n'est pas la moitié de la mer")
	for k in 5:
		page._process(0.1)
	_check(page._sea.share > 0.3 and page._sea.share <= 0.5, "le drakkar dépasse le chargement ou traîne")
	page.tell(1.0)
	page._process(0.1)
	_check(page._percent.text == "100 %", "la page ne finit pas à 100 %")
	page.open("Génération de l'île…")
	_check(page._percent.text == "0 %", "la page rouverte ne repart pas de zéro")
	page.tell(1.0)
	_check(page._sea.goal == 1.0, "tout était prêt, et le drakkar reste au bord")
	for size: Vector2 in [Vector2(1600, 900), Vector2(2150, 900), Vector2(1600, 1200)]:
		page._fit(size)
		var grow: float = page._board.scale.x
		_check(page._sea._right * grow < page._brand.position.x * grow and (page._brand.position.x + page._brand.size.x) * grow <= size.x,
				"la barre touche la marque en %s" % size)
		_check((page._sea._level + LoadingSea.UP) * grow <= size.y + 0.5, "la mer sort de l'écran en %s" % size)
		_check(page._sea._right - page._sea._left > LoadingSea.START + LoadingSea.SHORE, "plus de mer en %s" % size)
	page.free()


## Le décor fini d'une autre île ne fait pas croire que la nôtre est prête.
func _test_stale() -> void:
	var maker := ViewMaker.new()
	var mine := IslandData.new()
	maker._view = Node3D.new()
	maker.island = mine
	maker._steps.tell(1.0, "view")
	_check(maker.share(mine) == 1.0, "notre décor n'est pas compté")
	_check(maker.share(IslandData.new()) == 0.0 and maker.share(null) == 0.0, "le décor d'une autre île est compté")
	maker.cancel()
	_check(maker.share(mine) == 0.0, "un décor abandonné est compté")
	maker._view.free()


## Une île neuve, sans rien de prêt : tout se voit avancer.
func _test_game() -> void:
	var main: Node = load("res://src/main.tscn").instantiate()
	main.quality = "minimal"
	main.warm_views = true
	root.add_child(main)
	main.new_island(SEED)
	_check(main._loading.visible, "pas d'écran de chargement")
	var places := {}
	var last := 0.0
	var longest := 0
	var since := Time.get_ticks_msec()
	while main._loading.visible:
		await process_frame
		var now := Time.get_ticks_msec()
		if main._thread != null:
			longest = maxi(longest, now - since)
		since = now
		var share: float = main._loading._sea.share
		_check(share >= last, "le drakkar recule")
		last = share
		places[floori(share * 20.0)] = true
	print("places du drakkar : %s ; plus longue image avant l'arrivée : %d ms" % [places.keys(), longest])
	_check(places.size() >= STAGES, "le drakkar n'a pris que %d places" % places.size())
	_check(longest < FROZEN_MS, "la page se fige %d ms" % longest)
	_check(last == 1.0, "la page s'en va à %d %%" % roundi(last * 100.0))
	_check(main.player != null and main._view.data == main.data, "la partie n'a pas son île")
	main.new_island(SEED + 1) # en pleine génération : la fermeture ne se bloque pas
	await process_frame
	_check(main._loading._sea.share < 0.2, "la page suivante ne repart pas du bord")
	root.remove_child(main)
	main.free()
