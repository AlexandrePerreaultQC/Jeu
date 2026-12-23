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
	signal action_requested(action: String, value: int)

	var _body := Node3D.new()
	var _left := Node3D.new()
	var _right := Node3D.new()
	var _hand := Node3D.new()
	var _shield := Node3D.new()

	func _init() -> void:
		add_child(_body)
		_body.add_child(_left)
		_body.add_child(_right)
		_left.position = Vector3(-0.35, 1.38, 0)
		_right.position = Vector3(0.35, 1.38, 0)
		_left.add_child(_shield)
		_right.add_child(_hand)

	func body() -> Node3D:
		return _body

	func shield_anchor() -> Node3D:
		return _shield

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
	_display(data)
	var failed := _failures > 0 or _errors.count > 0
	print("view_test : %s (%d échec(s), %d erreur(s))" % ["ÉCHEC" if failed else "OK", _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## Qualité d'affichage (display_settings.gd) et île construite avec chaque profil.
func _display(data) -> void:
	var settings: GDScript = load("res://src/view/display_settings.gd")
	var path := "user://display_test.json"
	_check(settings.load_choice(path) == settings.DEFAULT, "sans fichier : affichage normal")
	settings.save_choice("leger", path)
	_check(settings.load_choice(path) == "leger", "choix d'affichage gardé")
	DirAccess.remove_absolute(path)
	_check(settings.clean("n'importe quoi") == settings.DEFAULT, "profil inconnu refusé")
	_check(settings.next("leger") == settings.DEFAULT, "les profils tournent en rond")
	var island: GDScript = load("res://src/world/island_view.gd")
	# Un arbre à portée de vue garde son tronc : son morceau peut avoir le centre à
	# une demi-diagonale plus loin que lui.
	var reach: float = load("res://src/game/rules.gd").SEE_FIGHTERS \
			+ float(island.get_script_constant_map().PROP_CHUNK) * sqrt(0.5)
	var normal: Dictionary = settings.PRESETS[settings.DEFAULT]
	_check(normal.tree_detail >= reach, "arbres sans tronc à portée de vue (moins de %.0f m)" % reach)
	for key: String in settings.PRESETS:
		_check(settings.PRESETS[key].keys() == settings.PRESETS[settings.DEFAULT].keys(),
				"profil %s complet" % key)
		for hiding: String in ["tree_detail", "bush_detail", "bush_range", "grass_detail", "grass_range"]:
			_check(settings.PRESETS[key][hiding] >= normal[hiding],
					"profil %s : %s sous le profil normal, on verrait les joueurs cachés" % [key, hiding])
		var view: Node3D = island.new()
		view.display = settings.PRESETS[key]
		root.add_child(view)
		view.build(data)
		var bodies := view.find_children("*", "StaticBody3D", true, false)
		_check(not bodies.is_empty() and bodies.all(func(b: Node) -> bool: return b.get_child_count() > 0),
				"profil %s : corps de collision en place" % key)
		view.free()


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
	var items := ["weapon", "armor", "bandage", "arrows", "food", "potion"]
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
	await _combat(client, view, hud, player)
	await _armor(client, view, player)
	# Repères : boussole (nord vers -Z) et annonces de l'ouverture.
	var compass: Control = hud._compass
	compass.point(Vector3.FORWARD, Vector3(0, 0, 100), false)
	_check(is_zero_approx(compass.bearing) and is_zero_approx(compass.castle)
			and is_equal_approx(compass.x_of(0.0), compass.size.x * 0.5), "boussole au nord")
	compass.point(Vector3.RIGHT, Vector3(100, 0, 0), false)
	_check(is_equal_approx(compass.bearing, 90.0) and is_equal_approx(compass.castle, 270.0),
			"boussole à l'est : %.0f, %.0f" % [compass.bearing, compass.castle])
	_check(hud._banner.text.begins_with("Les portes"), "annonce de l'ouverture")
	client.gates_open = false
	client.alive = 12
	hud._warned = false
	await _wait(0.2)
	_check(hud._banner.visible and "12 survivants" in hud._banner.text, "annonce anticipée")
	client.gates_open = true

	# Mort pendant une roulade ou une garde.
	for id in range(2, 27):
		client.fighters[id].guard = id % 4 == 0
		if id % 4 != 0:
			client.fighter_rolled.emit(id, Vector3.RIGHT)
	client.me.guard = true
	client.fighter_rolled.emit(1, Vector3.RIGHT)
	await _wait(0.15)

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
	await _wait(0.6)
	_check(player.body().transform.is_equal_approx(Transform3D.IDENTITY) if not won
			else player.body().position.is_zero_approx(), "modèle du joueur remis à zéro")
	await _wait(6.0) # corps, flèches plantées
	_check(view.get_child_count() == base, "aucun nœud restant dans l'affichage (%d de trop)"
			% (view.get_child_count() - base))
	scene.queue_free()
	await _wait(0.1)
	_check(root.get_child_count() == before, "scène entièrement libérée")


## L'armure portée se voit sur le joueur et sur les autres, et change avec le niveau.
func _armor(client, view: Node3D, player: FakePlayer) -> void:
	var seen := {}
	for level: int in [1, 2, 3, 0]:
		client.me.armor = level
		client.fighters[2].armor = level
		await _wait(0.1)
		var pieces := {}
		for piece: Dictionary in view._armor_nodes:
			if piece.node.mesh != null:
				pieces[piece.part] = piece.node.mesh
		if level == 0:
			_check(pieces.is_empty(), "armure retirée du joueur")
		else:
			_check(pieces.has("torso") and pieces.has("head"), "armure niveau %d du joueur" % level)
		var other: MeshInstance3D = view._fighters[2]._torso
		_check(not seen.has(other.mesh), "buste distinct au niveau %d" % level)
		seen[other.mesh] = true
	_check(view._armor_nodes[0].node.get_parent() == player.body(), "armure accrochée au joueur")


## Nouveaux états et signaux pour les cinquante combattants.
func _combat(client, view: Node3D, hud: CanvasLayer, player: FakePlayer) -> void:
	for id in range(2, 52):
		client.fighters[id].shield = id % 3
		client.fighters[id].guard = id % 2 == 0
		client.fighters[id].stagger = id % 5 == 0
	client.me.shield = 2
	client.me.guard = true
	client.me.stamina = 12.0
	await _wait(0.3)
	for id in range(1, 52):
		client.fighter_blocked.emit(id, 1 if id != 1 else 2, id % 3 == 0, id % 7 == 0)
		client.fighter_rolled.emit(id, Vector3(sin(id), 0, cos(id)))
	client.too_tired.emit()
	client.me.hidden = true
	client.me.crouched = true
	client.heal_refused.emit("full")
	await _wait(0.2)
	_check(hud._stealth_label.text == "Caché · accroupi" and hud._call_label.visible,
			"indicateur caché et soin refusé")
	client.me.hidden = false
	client.me.crouched = false
	await _wait(0.05)
	_check(hud._stealth_label.text == "Visible", "indicateur visible")
	_check(not player.body().transform.is_equal_approx(Transform3D.IDENTITY), "le joueur roule")
	_check(hud._stamina_bar.value == 12.0, "barre d'endurance")
	await _wait(0.5)
	_check(player.body().position.is_zero_approx()
			and absf(player.body().rotation.z) < 0.001, "roulade finie, modèle remis debout")
	# Arc bandé et arme au dos, pour le joueur et les autres.
	client.me.guard = false
	client.me.slot = 1
	client.me.draw = 0.8
	client.fighters[2].weapon = "bow"
	client.fighters[2].stowed = "sword"
	client.fighters[2].draw = 0.8
	client.fighters[2].stagger = false
	await _wait(0.6)
	var other: Node3D = view._fighters[2]
	_check(other._back.mesh != null and other._nock.visible, "arme au dos et flèche d'un combattant")
	_check(view._back.visible and view._nock.visible and view._back.get_parent() == player.body(),
			"arme au dos et flèche du joueur")
	client.me.draw = -1.0
	client.me.slot = 0
	client.fighters[2].draw = -1.0
	await _wait(0.4)
	_check(not view._nock.visible and not other._nock.visible, "flèche encore encochée")
	client.me.stagger = 1.0
	await _wait(0.2)
	client.me.stagger = 0.0
	client.me.slot = 1
	client.me.stowed_cooldown = 1.4
	for id in range(2, 52):
		client.fighters[id].guard = false
		client.fighters[id].stagger = false
		client.fighters[id].weapon = "bow"
	player.action_requested.emit("roll", 90)
	await _wait(0.6)
	_check(player.body().position.is_zero_approx(), "roulade annoncée par le joueur finie")
	_check(view.get_child_count() > 0, "affichage en place")
	client.me.slot = 0

	# La pose d'impact tombe à la fin de l'élan.
	var anim_script: GDScript = load("res://src/view/combat_anim.gd")
	var rules: GDScript = load("res://src/game/rules.gd")
	for weapon: String in rules.WEAPONS:
		var anim = anim_script.new()
		anim.equip(weapon)
		anim.play_attack(weapon)
		var windup: float = rules.WEAPONS[weapon].windup
		anim.advance(windup)
		var pose: Dictionary = anim.pose(0.0, 0.0, 0.0)
		var impact: Vector3 = anim_script.strike_keys(weapon)[1][0]
		_check((pose.ra as Vector3).is_equal_approx(impact), "impact à la fin de l'élan : %s" % weapon)
		anim.advance(rules.RECOVERY + 0.001)
		_check(anim.attack < 0.0, "retour en %.1f s : %s" % [rules.RECOVERY, weapon])
