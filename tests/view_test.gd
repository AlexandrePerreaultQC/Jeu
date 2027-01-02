extends SceneTree
## Affichage de la partie avec un MatchClient rempli à la main : apparitions, disparitions,
## tous les signaux, victoire et défaite, sans erreur ni nœud restant.
## godot --headless --path . -s tests/view_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const ISLAND := 1

const BodyRig := preload("res://src/view/body_rig.gd")


class FakePlayer extends Node3D:
	var heading := 0.0
	var flying := false
	var swimming := false
	signal action_requested(action: String, value: int)

	var _body := BodyRig.new()
	var _shield := Node3D.new()

	func _init() -> void:
		add_child(_body)
		_body.build()
		_body.chest.add_child(_shield)

	func wear(armor: int, boots: int) -> void:
		_body.wear(armor, boots)

	func body() -> Node3D:
		return _body

	func shield_anchor() -> Node3D:
		return _shield

	func hand_anchor() -> Node3D:
		return _body.hand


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
	_icons()
	var settings: GDScript = load("res://src/view/display_settings.gd")
	_check(not settings.ALLOW_NO_SHADOWS and settings.no_shadows_allowed == settings.ALLOW_NO_SHADOWS,
			"le jeu livré ne permet pas de couper les ombres")
	_shadows_locked()
	settings.no_shadows_allowed = true
	_shadows(data)
	_display_buttons()
	settings.no_shadows_allowed = settings.ALLOW_NO_SHADOWS
	var failed := _failures > 0 or _errors.count > 0
	print("view_test : %s (%d échec(s), %d erreur(s))" % ["ÉCHEC" if failed else "OK", _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


## Toutes les formes des icônes se dessinent ; les soins en ont une ; les armes des bêtes
## et un nom inconnu n'en ont pas, sans erreur.
func _icons() -> void:
	var icons: GDScript = load("res://src/ui/icons.gd")
	var rules: GDScript = load("res://src/game/rules.gd")
	for name: String in icons.SHAPES:
		for shape: Array in icons.SHAPES[name]:
			var points := PackedVector2Array()
			for i in range(0, shape[1].size(), 2):
				points.append(Vector2(shape[1][i], shape[1][i + 1]))
			_check(not Geometry2D.triangulate_polygon(points).is_empty(), "icône %s : forme impossible" % name)
	for kind: String in rules.CONSUMABLES:
		_check(icons.has(kind), "pas d'icône pour le soin %s" % kind)
	_check(not icons.has("tusks") and not icons.has("inconnu"), "icône inattendue")


## Qualité d'affichage (display_settings.gd) et île construite avec chaque profil.
func _display(data) -> void:
	var settings: GDScript = load("res://src/view/display_settings.gd")
	var path := "user://display_test.json"
	_check(settings.load_choice(path) == settings.DEFAULT, "sans fichier : affichage normal")
	settings.save_choice("leger", path)
	_check(settings.load_choice(path) == "leger", "choix d'affichage gardé")
	DirAccess.remove_absolute(path)
	_check(settings.clean("n'importe quoi") == settings.DEFAULT, "profil inconnu refusé")
	var turn: Array = [settings.DEFAULT]
	for k in settings.PRESETS.size():
		turn.append(settings.next(turn[-1]))
	_check(turn == ["normal", "leger", "minimal", "normal"], "les profils tournent en rond")
	var island: GDScript = load("res://src/world/island_view.gd")
	var normal: Dictionary = settings.PRESETS[settings.DEFAULT]
	for key: String in settings.PRESETS:
		_check(settings.PRESETS[key].keys() == settings.PRESETS[settings.DEFAULT].keys(),
				"profil %s complet" % key)
		for hiding: String in ["bush_range", "grass_range"]:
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
	_same_cover(data, settings, island)


## Avec tous les profils, les mêmes plantes et les mêmes rochers cachent les joueurs, et chacun se voit d'aussi loin qu'un joueur. Seul
## l'arbre prend plus tôt sa forme à mi-distance dans un affichage léger : elle cache autant (nature_test.gd).
func _same_cover(data, settings: GDScript, island: GDScript) -> void:
	var looks: GDScript = load("res://src/view/nature_looks.gd")
	var sight: float = load("res://src/game/rules.gd").SEE_FIGHTERS
	var stacks: int = data.trees.filter(func(t: Dictionary) -> bool: return t.kind == "haystack").size() # countryside_view.gd
	var expected := {}
	for key: String in settings.PRESETS:
		var view: Node3D = island.new()
		view.display = settings.resolve(key)
		root.add_child(view)
		view.build(data)
		var cover := {}
		var count := 0
		var every: Dictionary = view.nature.cover()
		for model: String in every:
			var ends: Array = every[model][1]
			count += every[model][0]
			_check(ends[-1] >= sight, "profil %s : %s disparaît à %.0f m, on verrait qui s'y cache" % [key, model, ends[-1]])
			for k in range(1, ends.size()):
				_check(ends[k] > ends[k - 1], "profil %s : %s, forme %d jamais dessinée" % [key, model, k])
			cover[model] = [every[model][0], ends.slice(1) if looks.MODELS[model] == "tree" else ends]
		_check(count >= data.trees.size() - stacks + data.bushes.size() + data.grass.size() + data.crops.size(), "profil %s : des plantes manquent" % key)
		if expected.is_empty():
			expected = cover
		_check(cover == expected, "profil %s : plantes et rochers identiques au profil normal" % key)
		view.free()


## Sans le droit de couper les ombres : bouton caché, demandes et fichier ignorés.
func _shadows_locked() -> void:
	var settings: GDScript = load("res://src/view/display_settings.gd")
	var path := "user://display_test.json"
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string('{"quality":"minimal","shadows":"non"}')
	file.close()
	_check(settings.load_choice(path) == "minimal" and settings.load_shadows(path) == settings.AUTO,
			"ombres coupées dans le fichier : ignoré")
	DirAccess.remove_absolute(path)
	_check(settings.clean_shadows("non") == settings.AUTO, "« --ombres=non » ignoré")
	for key: String in settings.PRESETS:
		_check(settings.PRESETS[key].shadows, "profil %s : ombres" % key)
		_check(settings.has_shadows(key, settings.OFF) and settings.resolve(key, settings.OFF).shadows,
				"profil %s : ombres impossibles à couper" % key)
	var main: Node = load("res://src/main.gd").new()
	var box := VBoxContainer.new()
	main._add_display_buttons(box)
	var buttons := box.find_children("*", "Button", true, false)
	_check(buttons.size() == 2 and buttons[0].visible and not buttons[1].visible,
			"bouton « Ombres » caché")
	box.free()
	main.free()


## Le choix des ombres, gardé à part du profil, et la lumière avec et sans elles.
func _shadows(data) -> void:
	var settings: GDScript = load("res://src/view/display_settings.gd")
	var path := "user://display_test.json"
	DirAccess.remove_absolute(path)
	_check(settings.load_shadows(path) == settings.AUTO, "sans fichier : ombres selon le profil")
	_check(settings.PRESETS.keys().all(func(k: String) -> bool: return settings.has_shadows(k)),
			"ombres par défaut dans tous les profils")
	settings.save_choice("minimal", path, settings.ON)
	_check(settings.load_choice(path) == "minimal" and settings.load_shadows(path) == settings.ON,
			"profil et ombres gardés ensemble")
	for broken: String in ['{"quality":"leger"}', '{"quality":"leger","shadows":3}',
			'{"quality":"leger","shadows":"peut-être"}', '{"quality":"le', "[1]", ""]:
		var file := FileAccess.open(path, FileAccess.WRITE)
		file.store_string(broken)
		file.close()
		_check(settings.load_shadows(path) == settings.AUTO, "fichier « %s » : ombres en auto" % broken)
		_check(settings.PRESETS.has(settings.load_choice(path)), "fichier « %s » : profil valide" % broken)
	DirAccess.remove_absolute(path)
	for key: String in settings.PRESETS:
		var choice: String = settings.AUTO
		var usual: bool = settings.has_shadows(key)
		choice = settings.toggle_shadows(key, choice)
		_check(settings.has_shadows(key, choice) != usual, "profil %s : le bouton change les ombres" % key)
		choice = settings.toggle_shadows(key, choice)
		_check(choice == settings.AUTO, "profil %s : deux appuis reviennent à l'habitude" % key)
		var off: Dictionary = settings.resolve(key, settings.OFF)
		_check(not off.shadows and off.keys() == settings.PRESETS[key].keys(),
				"profil %s : ombres coupées au choix" % key)
	_check(settings.PRESETS.normal.shadows, "le choix ne modifie pas les profils")
	_check(settings.PRESETS.normal.msaa == ProjectSettings.get_setting(
			"rendering/anti_aliasing/quality/msaa_3d"), "normal : lissage du projet")

	var island: GDScript = load("res://src/world/island_view.gd")
	var ambience_script: GDScript = load("res://src/view/ambience.gd")
	var weather: RefCounted = load("res://src/world/weather.gd").new()
	weather.setup(ISLAND, 0)
	var sights := {"jour": 11.0, "nuit": 0.5}
	var seen := {} # par moment : brume avec le profil normal, et lumière avec ombres
	for key: String in settings.PRESETS:
		for choice: String in [settings.ON, settings.OFF]:
			var view: Node3D = island.new()
			view.display = settings.resolve(key, choice)
			root.add_child(view)
			view.build(data)
			var ambience: Node3D = ambience_script.new()
			root.add_child(ambience)
			ambience.setup(data, view, weather)
			for sight: String in sights:
				for rain: float in [0.0, 1.0]:
					var night := 1.0 if sight == "nuit" else 0.0
					ambience.freeze({"hour": sights[sight], "night": night, "rain": rain,
							"fog": rain * 0.3, "cloud": rain, "kind": "clair"})
					ambience.update(0.0, 1.0, Vector3.ZERO, Vector3.ZERO)
					var label := "%s, ombres %s, %s, pluie %.0f" % [key, choice, sight, rain]
					_check(view.sun.shadow_enabled == (choice == settings.ON), label + " : ombres")
					var env: Environment = view.environment
					var at := sight + str(rain)
					if not seen.has(at):
						seen[at] = [env.fog_density, env.ambient_light_energy]
					_check(env.fog_density == seen[at][0], label + " : même brouillard et même nuit")
					if choice == settings.OFF:
						_check(env.ambient_light_energy > seen[at][1], label + " : clarté compensée")
			ambience.free()
			view.free()


## Les deux boutons de l'écran de départ.
func _display_buttons() -> void:
	var settings: GDScript = load("res://src/view/display_settings.gd")
	var main: Node = load("res://src/main.gd").new()
	var box := VBoxContainer.new()
	main._add_display_buttons(box)
	var buttons := box.find_children("*", "Button", true, false)
	_check(buttons.size() == 2 and buttons[1].visible, "boutons « Affichage » et « Ombres »")
	var display: Button = buttons[0]
	var shade: Button = buttons[1]
	_check(display.text == "Affichage : normal" and shade.text == "Ombres : oui", "textes de départ")
	shade.pressed.emit()
	_check(shade.text == "Ombres : non" and main.shadows == settings.OFF, "ombres coupées")
	shade.pressed.emit()
	for k in settings.PRESETS.size() - 1:
		display.pressed.emit()
	_check(main.quality == "minimal" and shade.text == "Ombres : oui", "minimal : avec ombres")
	shade.pressed.emit()
	_check(shade.text == "Ombres : non" and main.shadows == settings.OFF, "minimal : ombres coupées")
	shade.pressed.emit()
	_check(shade.text == "Ombres : oui" and main.shadows == settings.AUTO, "minimal : ombres remises")
	box.free()
	main.free()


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
	await _falls(client, view, player)
	await _armor(client, view, player)
	# Repères : boussole (nord vers -Z), et aucune annonce à l'ouverture (la cloche du château la remplace).
	var compass: Control = hud._compass
	compass.point(Vector3.FORWARD, Vector3(0, 0, 100), false)
	_check(is_zero_approx(compass.bearing) and is_zero_approx(compass.castle)
			and is_equal_approx(compass.x_of(0.0), compass.size.x * 0.5), "boussole au nord")
	compass.point(Vector3.RIGHT, Vector3(100, 0, 0), false)
	_check(is_equal_approx(compass.bearing, 90.0) and is_equal_approx(compass.castle, 270.0),
			"boussole à l'est : %.0f, %.0f" % [compass.bearing, compass.castle])
	var shown: String = hud._banner.text
	hud._on_gates()
	_check(hud._banner.text == shown and not shown.begins_with("Les portes"), "l'ouverture des portes s'affiche encore")
	# En selle : le rappel pour descendre s'efface, et revient à la montée suivante.
	var rider: Dictionary = client.me.duplicate()
	rider.mount = "horse"
	hud._update_mount(rider, Vector3.ZERO, 0.1)
	_check(hud._mount_label.visible, "en selle : pas de rappel pour descendre")
	hud._update_mount(rider, Vector3.ZERO, hud.DISMOUNT_SECONDS)
	_check(not hud._mount_label.visible, "en selle : le rappel pour descendre reste affiché")
	rider.mount = ""
	hud._update_mount(rider, Vector3.ZERO, 0.1)
	rider.mount = "horse"
	hud._update_mount(rider, Vector3.ZERO, 0.1)
	_check(hud._mount_label.visible and hud._mount_label.modulate.a == 1.0,
			"remonté en selle : pas de rappel")
	# Le mot d'un dragon s'affiche sous le panneau de soin, pas dessus ; un mort revenu ne relit pas un vieux mot.
	client.me.heal_left = 1.0
	hud._say(client.data.dragon.kind, "word")
	await _wait(0.1)
	_check(hud._heal_box.visible and hud._said_label.visible, "ni soin ni mot à l'écran")
	_check(not hud._heal_box.get_global_rect().intersects(hud._said_label.get_global_rect()), "le mot du dragon cache le panneau de soin")
	client.me.heal_left = 0.0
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
		var gear: Dictionary = (player.body() as BodyRig).gear
		for part: String in gear:
			if gear[part][0].mesh != null:
				pieces[part] = gear[part][0].mesh
		if level == 0:
			_check(pieces.is_empty(), "armure retirée du joueur")
		else:
			_check(pieces.has("torso") and pieces.has("head"), "armure niveau %d du joueur" % level)
		var other: MeshInstance3D = view._fighters[2]._torso
		var worn: Array = [other.mesh, view._fighters[2]._rig.gear.torso[0].mesh]
		_check(not seen.has(worn), "buste distinct au niveau %d" % level)
		seen[worn] = true
	_check(player.is_ancestor_of((player.body() as BodyRig).gear.torso[0]), "armure accrochée au joueur")


## Un habitant tombe du côté où le coup le pousse ; un coup sans auteur le fait sursauter.
func _falls(client, view: Node3D, player: FakePlayer) -> void:
	var ways: Dictionary = load("res://src/view/collapse.gd").WAYS
	var sides := {"back": Vector3(0, 0, -1.5), "front": Vector3(0, 0, 1.5), "side": Vector3(1.5, 0, 0)} # d'où vient le coup
	var id := 900
	for way: String in sides:
		id += 1
		client.creatures[id] = {"id": id, "kind": "bandit", "pos": Vector3(100, 0, 50), "heading": 0.0, "speed": 0.0,
				"weapon": "axe", "armor": 0, "shield": 0}
		await _wait(0.05)
		player.position = client.creatures[id].pos + sides[way]
		var bandit: Node3D = view._creatures.person(id)
		client.fighter_hurt.emit(id, 0, 1.0)
		_check(bandit._hurt > 0.0, "un bandit qui saigne ne sursaute pas")
		client.fighter_hurt.emit(id, client.my_id, 20.0)
		client.creature_slain.emit(id, client.my_id, "bandit")
		client.creatures.erase(id)
		_check(bandit.dying and bandit._collapse._way == ways[way], "un bandit frappé de côté « %s » ne tombe pas de ce côté" % way)
	player.position = Vector3(100, 0, 0)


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
	_check(view._back.visible and view._nock.visible and view._back.get_parent() == player.body().chest,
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

	# Sensation des coups : éclat pour le touché, secousse seulement si j'en suis.
	view.feel = {"shake": 1.0, "stop": true}
	view._shake = 0.0
	view._freeze = 0.0
	view._anim.equipped = "sword" # à distance, pas d'arrêt d'image pour le tireur
	client.fighter_hurt.emit(2, 3, 10.0)
	_check(view._bursts.has(2) and view._shake == 0.0 and view._fighters[2]._kick == "hit",
			"coup entre autres : éclat et recul, sans secousse")
	client.fighter_hurt.emit(2, client.my_id, 10.0)
	var plain: float = view._shake
	client.headshot.emit(2, client.my_id)
	_check(view._shake > plain and plain > 0.0 and view._fighters[2]._kick == "head" and view._freeze > 0.0,
			"mon coup à la tête : plus fort qu'un coup ordinaire")
	view.feel = {"shake": 0.0, "stop": false}
	view._shake = 0.0
	view._freeze = 0.0
	client.fighter_hurt.emit(client.my_id, 2, 10.0)
	_check(view._shake == 0.0 and view._freeze == 0.0 and view._kick == "hit",
			"secousses coupées : il reste le recul et l'éclat")
	await _wait(0.6)
	_check(view._kick == "" and not is_instance_valid(view._bursts[2])
			and player.body().position.is_zero_approx(), "recul et éclat finis")
	var feel_script: GDScript = load("res://src/view/hit_feel.gd")
	var off: Dictionary = feel_script.load_settings(PackedStringArray(["--secousses=0"]), "user://absent.json")
	_check(off.shake == 0.0 and not off.stop, "--secousses=0")

	# La pose d'impact tombe à la fin de l'élan.
	var anim_script: GDScript = load("res://src/view/combat_anim.gd")
	var pose_script: GDScript = load("res://src/view/body_pose.gd")
	var motion_script: GDScript = load("res://src/view/body_motion.gd")
	var rules: GDScript = load("res://src/game/rules.gd")
	for weapon: String in rules.WEAPONS:
		var anim = anim_script.new()
		anim.equip(weapon)
		anim.play_attack(weapon)
		var windup: float = rules.WEAPONS[weapon].windup
		anim.advance(windup)
		if not anim_script.is_ranged(weapon):
			var pose: RefCounted = pose_script.new()
			var motion: RefCounted = motion_script.new()
			motion.fill(pose)
			anim.advance(0.0)
			anim.apply(pose, motion)
			var hit: Array = anim_script.move_of(weapon).hit
			_check((pose.hands[1] as Vector3).is_equal_approx(hit[0]), "impact à la fin de l'élan : %s" % weapon)
		anim.advance(rules.RECOVERY + 0.001)
		_check(anim.attack < 0.0, "retour en %.1f s : %s" % [rules.RECOVERY, weapon])
