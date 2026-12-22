extends SceneTree
## Affichage de la partie avec un MatchClient rempli à la main : apparitions, disparitions,
## tous les signaux, victoire et défaite, sans erreur ni nœud restant.
## godot --headless --path . -s tests/view_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const ISLAND := 1

class FakePlayer extends Node3D:
	var heading := 0.0
	var flying := false
	var swimming := false
	var _hand := Node3D.new()

	func _init() -> void:
		add_child(_hand)

	func hand_anchor() -> Node3D:
		return _hand


var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		printerr("ÉCHEC (île %d) : %s" % [ISLAND, what])


func _wait(seconds: float) -> void:
	var left := seconds
	while left > 0.0:
		await process_frame
		left -= root.get_process_delta_time()


func _run() -> void:
	await process_frame
	var generator: GDScript = load("res://src/world/island_generator.gd")
	var client_script: GDScript = load("res://src/net/match_client.gd")
	var view_script: GDScript = load("res://src/view/match_view.gd")
	var hud_script: GDScript = load("res://src/ui/hud.gd")
	var data = generator.generate(ISLAND)
	for won: bool in [true, false]:
		await _play(data, client_script, view_script, hud_script, won)
	var failed := _failures > 0 or _errors.count > 0
	print("view_test : %s (%d échec(s), %d erreur(s))" % ["ÉCHEC" if failed else "OK", _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


func _play(data, client_script: GDScript, view_script: GDScript, hud_script: GDScript, won: bool) -> void:
	var before := root.get_child_count()
	var scene := Node3D.new()
	root.add_child(scene)
	var player := FakePlayer.new()
	scene.add_child(player)
	var client = client_script.new()
	client.data = data
	client.my_id = 1
	var view: Node3D = view_script.new()
	scene.add_child(view)
	view.setup(data, client, player)
	var hud: CanvasLayer = hud_script.new()
	scene.add_child(hud)
	var image := Image.create_empty(16, 16, false, Image.FORMAT_RGB8)
	hud.setup(data, player, image, client)
	var base := view.get_child_count()

	var kinds := ["fists", "dagger", "axe", "sword", "spear", "bow", "crossbow"]
	var items := ["weapon", "armor", "bandage", "arrows"]
	for id in range(2, 52):
		client.fighters[id] = {"id": id, "pos": Vector3(id, 0, -id), "heading": 0.3, "speed": 4.2,
				"weapon": kinds[id % kinds.size()], "armor": id % 4, "human": false}
		var kind: String = items[id % items.size()]
		client.loot[id] = {"id": id, "kind": kind, "item": kinds[1 + id % 6] if kind == "weapon" else "",
				"amount": 1 + id % 3, "pos": Vector3(0.1 * id, 0, 1)}
	await _wait(0.2)
	_check(view.get_child_count() == base + 100, "50 combattants et 50 objets affichés")

	client.me.weapons = ["sword", "bow"]
	client.me.arrows = 12
	client.me.bandages = 2
	client.me.heal_left = 1.5
	client.mist = {"radius": 20.0, "next_radius": 10.0, "left": 30.0, "shrinking": true, "damage": 4.0}
	player.position = Vector3(100, 0, 0)
	var key := InputEventKey.new()
	key.keycode = KEY_M
	key.pressed = true
	hud._unhandled_input(key)
	for id in range(2, 52):
		client.fighters[id].pos += Vector3(0.4, 0, 0)
		client.fighter_attacked.emit(id, kinds[id % kinds.size()])
		client.fighter_hurt.emit(id, 1, 10.0)
		client.arrow_fired.emit(id, id, Vector3(id, 1.4, 0), Vector3.FORWARD, 45.0, "bow")
		if id % 2 == 0:
			client.arrow_ended.emit(id, Vector3(id, 1.4, -5))
	for weapon: String in kinds:
		client.fighter_attacked.emit(1, weapon)
		await _wait(0.1)
	client.fighter_hurt.emit(1, 2, 25.0)
	client.item_picked.emit(1, 2)
	client.gates_open = true
	client.gates_opened.emit()
	client.position_fixed.emit(Vector3.ZERO)
	await _wait(0.5)
	_check(view.mist.inside, "le joueur hors du cercle est dans la brume")

	# La moitié meurt (message avant le retrait, puis après), l'autre sort de vue.
	for id in range(2, 27):
		if id % 2 == 0:
			client.fighter_died.emit(id, 1, "sword", 52 - id)
			client.fighters.erase(id)
		else:
			client.fighters.erase(id)
			client.fighter_died.emit(id, 0, "mist", 52 - id)
	client.fighters.clear()
	client.loot.clear()
	client.alive = 1 if won else 30
	if won:
		client.me.rank = 1
		client.me.kills = 3
		client.winner_id = 1
		client.match_over.emit(1)
	else:
		client.me.alive = false
		client.me.hp = 0.0
		client.me.rank = 31
		client.fighter_died.emit(1, 7, "axe", 31)
	await _wait(0.2)
	_check(hud._end.visible, "écran de fin affiché")
	_check(hud._end_title.text == ("VICTOIRE" if won else "DÉFAITE"), "titre de fin")
	_check(won or not player.visible, "le joueur mort est remplacé par son corps")
	await _wait(6.0) # corps, flèches plantées
	_check(view.get_child_count() == base, "aucun nœud restant dans l'affichage (%d de trop)"
			% (view.get_child_count() - base))
	scene.queue_free()
	await _wait(0.1)
	_check(root.get_child_count() == before, "scène entièrement libérée")
