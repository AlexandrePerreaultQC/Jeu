extends SceneTree
## L'essai des boss : absent du jeu des joueurs, et chaque boss du catalogue s'y combat.
## godot --headless --path . -s tests/boss_lab_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Lab := preload("res://boss_lab/boss_lab_rules.gd")
const LabServer := preload("res://boss_lab/boss_lab_server.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")
const FOLDER := "boss_lab"

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _entry: Node
var _step := 0
var _frames := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_test_export()
	_test_fights()
	_entry = (load("res://boss_lab/boss_lab.tscn") as PackedScene).instantiate()
	root.add_child(_entry)


## L'écran entier : choisir, combattre, recommencer, changer de boss.
func _process(_delta: float) -> bool:
	_frames += 1
	if _frames > 20000:
		_check(false, "l'écran n'avance plus (étape %d)" % _step)
		return _end()
	if _entry == null or _entry.game == null or _entry.game.lab_menu == null:
		return false
	var game: Node = _entry.game
	var fighting: bool = game.player != null and game.lab_panel != null
	match _step:
		0:
			_check(game.lab_menu.visible and game.server == null, "au départ, le menu seul")
			_check(game.lab_menu.buttons.keys() == Array(Lab.bosses()), "un bouton par boss")
			_check(not game._keep_saves, "l'essai n'écrit aucune sauvegarde")
			game.lab_menu.buttons[Lab.bosses()[-1]].pressed.emit()
			_step = 1
		1:
			if fighting:
				_check(game.server.sim.foe.kind == Lab.bosses()[-1], "le boss choisi")
				game.server.sim.outcome = "lost"
				_step = 2
		2:
			if game.lab_panel.ended():
				game._restart_pressed()
				_step = 3
		3:
			if fighting:
				_check(game.server.outcome() == "", "recommencer refait le combat")
				game.lab_panel.back.emit()
				_check(game.lab_menu.visible and game.server == null and game.player == null,
						"changer de boss ramène au menu")
				return _end()
	return false


func _end() -> bool:
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return true


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + message)


func _test_export() -> void:
	var presets := ConfigFile.new()
	_check(presets.load("res://export_presets.cfg") == OK, "export_presets.cfg lisible")
	var files := DirAccess.get_files_at("res://" + FOLDER)
	_check(not files.is_empty(), "le dossier de l'essai existe")
	var tools := 0
	for section in presets.get_sections():
		if section.ends_with(".options"):
			continue
		var name: String = presets.get_value(section, "name")
		var lab: bool = "essai_boss" in str(presets.get_value(section, "custom_features", "")).split(",")
		var excluded: PackedStringArray = str(presets.get_value(section, "exclude_filter", "")).split(",")
		var included: String = presets.get_value(section, "include_filter", "")
		tools += int(lab)
		for file in files:
			var path := FOLDER + "/" + file
			var out := Array(excluded).any(func(mask: String) -> bool:
					return path.match(mask.strip_edges()))
			_check(out != lab, "%s : %s %s" % [name, path, "manque" if lab else "doit être exclu"])
		if not lab:
			_check(not "boss_lab" in included, name + " : rien de l'essai ajouté à la main")
	_check(tools == 1, "un seul préréglage d'essai")
	# Rien dans le jeu ne mène à l'essai : ni chargement, ni drapeau.
	for path in _sources("res://src"):
		_check(not "boss_lab" in FileAccess.get_file_as_string(path), path + " cite l'essai")
	for line in FileAccess.get_file_as_string("res://project.godot").split("\n"):
		if "boss_lab" in line:
			_check(line.begins_with("run/main_scene.essai_boss="),
					"project.godot : l'essai n'est lancé que par son export")


func _sources(folder: String) -> PackedStringArray:
	var out := PackedStringArray()
	for file in DirAccess.get_files_at(folder):
		if file.get_extension() in ["gd", "tscn"]:
			out.append(folder + "/" + file)
	for sub in DirAccess.get_directories_at(folder):
		out.append_array(_sources(folder + "/" + sub))
	return out


func _test_fights() -> void:
	var data := IslandGenerator.generate(Lab.ISLAND)
	_check(Lab.bosses().size() >= 4, "les boss du catalogue")
	# La charrette n'a pas de place au départ : elle éprouve le cas d'un boss sans lieu.
	var kinds: Array[String] = Lab.bosses()
	kinds.append("cart")
	for kind in kinds:
		var server := LabServer.new()
		server.config = Lab.default_config()
		server.config.kind = kind
		server.config.weapon = "axe"
		server.start(data, 7, 1)
		var sim := server.sim
		var f := sim.fighters[0]
		var foe: RefCounted = sim.foe
		_check(foe != null and foe.kind == kind and foe.alive, kind + " : présent")
		_check(f.weapons[0] == "axe" and f.armor == Lab.ARMOR and f.arrows > 0, kind + " : armé")
		var gap: float = Vector2(f.pos.x - foe.pos.x, f.pos.z - foe.pos.z).length()
		_check(gap > 2.0 and gap < 40.0, "%s : devant lui (%.1f m)" % [kind, gap])
		# Immobile, il se fait attaquer et perd ; la partie s'arrête alors.
		if kind != "cart":
			for tick in 2400:
				server.tick()
				if server.outcome() != "":
					break
			_check(server.outcome() == "lost", "%s : il attaque (%s)" % [kind, server.outcome()])
			var stopped: int = sim.tick
			server.tick()
			_check(sim.tick == stopped, kind + " : le combat fini s'arrête")
	var won := LabServer.new()
	won.start(data, 7, 1)
	won.sim.foe.alive = false
	won.tick()
	_check(won.outcome() == "won", "boss abattu : victoire")
