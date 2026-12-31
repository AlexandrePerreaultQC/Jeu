extends SceneTree
## Commandes : table, conflits, fichier, E selon la situation, aides et écran « Contrôles ».

const Controls := preload("res://src/player/controls.gd")
const Interaction := preload("res://src/player/interaction.gd")
const Player := preload("res://src/player/player.gd")
const ControlsPanel := preload("res://src/ui/controls_panel.gd")
const Hud := preload("res://src/ui/hud.gd")
const MouseSettings := preload("res://src/player/mouse_settings.gd")
const MouseRow := preload("res://src/ui/mouse_row.gd")
const Lessons := preload("res://src/training/lessons.gd")

const PATH := "user://controls_test.json"

var _failures := 0
var _checks := 0


func _init() -> void:
	await process_frame
	_test_defaults()
	_test_conflicts()
	_test_file()
	_test_shared_key()
	_test_rebound_player()
	_test_help()
	_test_mouse()
	await _test_panel()
	DirAccess.remove_absolute(PATH)
	Controls.reset()
	print("RÉSUMÉ controls : %d vérifications, %d échecs" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", what)


func _key(place: Key, letter := KEY_NONE, location := KEY_LOCATION_UNSPECIFIED) -> InputEventKey:
	var event := InputEventKey.new()
	event.physical_keycode = place
	event.keycode = letter
	event.location = location
	event.pressed = true
	return event


func _click(index: MouseButton) -> InputEventMouseButton:
	var event := InputEventMouseButton.new()
	event.button_index = index
	event.pressed = true
	return event


func _test_defaults() -> void:
	Controls.reset()
	for action: String in Controls.table():
		_check(Controls.conflicts(action).is_empty(),
				"%s en conflit : %s" % [action, Controls.conflicts(action)])
		for slot in Controls.SLOTS:
			_check(Controls.is_valid(Controls.binding(action, slot)), "%s : défaut illisible" % action)
	_check(Controls.hit(_key(KEY_E), "interact") and Controls.hit(_key(KEY_E), "mount"),
			"E : prendre et monter")
	_check(not Controls.hit(_key(KEY_F), "mount"), "F monte encore")
	_check(Controls.hit(_key(KEY_W), "forward") and Controls.hit(_key(KEY_UP), "forward"), "avancer")
	_check(Controls.hit(_key(KEY_CTRL, KEY_NONE, KEY_LOCATION_LEFT), "roll"), "Ctrl gauche : rouler")
	_check(not Controls.hit(_key(KEY_CTRL, KEY_NONE, KEY_LOCATION_RIGHT), "roll"),
			"Ctrl droit fait rouler")
	_check(Controls.hit(_click(MOUSE_BUTTON_XBUTTON1), "roll")
			and Controls.hit(_click(MOUSE_BUTTON_XBUTTON2), "roll"), "boutons latéraux")
	_check(Controls.hit(_click(MOUSE_BUTTON_LEFT), "attack"), "clic gauche")
	# M : la lettre (AZERTY, à la place du point-virgule) ou la place QWERTY.
	_check(Controls.hit(_key(KEY_SEMICOLON, KEY_M), "map") and Controls.hit(_key(KEY_M), "map"), "carte")
	_check(not Controls.hit(_key(KEY_SEMICOLON, KEY_M), "forward"), "place confondue")


func _test_mouse() -> void:
	var base := MouseSettings.turn(Vector2(100, 0)).x
	_check(is_equal_approx(base, 0.25), "souris à 100 %% : %s" % base)
	var row := MouseRow.new()
	root.add_child(row)
	row.slider.value = 200
	_check(is_equal_approx(MouseSettings.turn(Vector2(100, 0)).x, base * 2.0), "souris deux fois plus vive")
	MouseSettings.save(PATH)
	MouseSettings.percent = 50
	MouseSettings.load_saved(PATH)
	_check(MouseSettings.percent == 200, "sensibilité gardée : %d" % MouseSettings.percent)
	for bad: Variant in ["vite", -5, null, INF, NAN, []]:
		_check(MouseSettings.clean(bad) == MouseSettings.DEFAULT, "sensibilité abîmée : %s" % [bad])
	_check(MouseSettings.clean(0) == MouseSettings.RANGE.x and MouseSettings.clean(9999) == MouseSettings.RANGE.y, "bornes de la souris")
	MouseSettings.load_saved("user://absent.json")
	_check(MouseSettings.percent == MouseSettings.DEFAULT, "sensibilité sans fichier")
	row.free()


func _test_conflicts() -> void:
	Controls.reset()
	var moved := Controls.assign("jump", 0, "k:%d" % KEY_C)
	_check(moved == PackedStringArray(["crouch"]), "conflit non signalé : %s" % moved)
	_check(Controls.binding("crouch", 0) == "k:%d" % KEY_SPACE, "pas d'échange")
	_check(Controls.conflicts("jump").is_empty() and Controls.conflicts("crouch").is_empty(),
			"conflit restant")
	# F sert au pouvoir en partie et au vol en promenade : les deux le cèdent.
	_check(Controls.assign("mount", 0, "k:%d" % KEY_F) == PackedStringArray(["power", "fly"]),
			"F repris au pouvoir et au vol")
	_check(not "interact" in Controls.assign("mount", 0, "k:%d" % KEY_E)
			and Controls.label("interact") == "E", "E partagé avec ramasser")
	Controls.assign("interact", 0, "m:8")
	_check(Controls.binding("roll", 1) == "k:%d" % KEY_E or Controls.binding("roll", 1) == "",
			"bouton latéral pris à rouler")
	_check(not Controls.share_key("interact", "roll"), "bouton latéral en double")
	# Déplacer « ramasser » ou « monter » ne donne E à personne tant que l'autre le garde.
	for move: Array in [["interact", KEY_H], ["interact", KEY_C], ["interact", KEY_T], ["mount", KEY_C]]:
		Controls.reset()
		Controls.assign(move[0], 0, "k:%d" % move[1])
		for action: String in Controls.table():
			if not action in ["interact", "mount"]:
				_check(Controls.binding(action, 0) != "k:%d" % KEY_E,
						"%s mis sur une autre touche : %s reçoit E" % [move[0], action])
	Controls.reset()
	_check(Controls.binding("jump", 0) == "k:%d" % KEY_SPACE, "par défaut")


func _test_file() -> void:
	Controls.reset()
	Controls.assign("interact", 0, "k:%d" % KEY_X)
	Controls.save(PATH)
	Controls.reset()
	Controls.load_saved(PATH)
	_check(Controls.hit(_key(KEY_X), "interact") and not Controls.hit(_key(KEY_E), "interact"),
			"choix non relu")
	for text: String in ["", "[1, 2", "[]", "{\"jump\": 5, \"run\": [1, 2], \"map\": [\"k:x\", \"\"],"
			+ " \"mute\": [\"k:%d\", \"\"], \"inconnu\": []}" % KEY_ESCAPE]:
		var file := FileAccess.open(PATH, FileAccess.WRITE)
		file.store_string(text)
		file.close()
		Controls.load_saved(PATH)
		for action: String in ["jump", "run", "map", "mute", "interact"]:
			_check(Controls.binding(action, 0) == Controls.defaults(action)[0],
					"fichier abîmé, %s : %s" % [action, text])


## Un joueur et les gestes qu'il demande à chaque appui.
func _presses(me: Dictionary, pickable: bool, keys: Array) -> Array:
	var player := Player.new()
	root.add_child(player)
	player.set_physics_process(false)
	player.combat = me
	player.pickable = pickable
	var asked: Array = []
	player.action_requested.connect(func(action: String, _v: int) -> void: asked.append(action))
	for key: Key in keys:
		player._unhandled_input(_key(key))
	player.free()
	return asked


func _test_shared_key() -> void:
	Controls.reset()
	var horse := {"mount": "", "mount_near": "horse", "chest_near": {}, "trade": {}}
	var riding := {"mount": "horse", "mount_near": "", "chest_near": {}, "trade": {}}
	_check(_presses(horse, false, [KEY_E]) == ["mount"], "E près d'un cheval : monter")
	_check(_presses(horse, true, [KEY_E]) == ["pickup"], "E avec du butin : prendre, sans monter")
	_check(_presses(riding, false, [KEY_E]) == ["mount"], "E en selle : descendre")
	_check(_presses({"mount": "", "mount_near": ""}, false, [KEY_E]) == ["pickup"], "E sans rien")
	# Le butin vient d'être pris : un second appui immédiat ne met pas en selle.
	var player := Player.new()
	root.add_child(player)
	player.set_physics_process(false)
	player.combat = horse
	player.pickable = true
	player._unhandled_input(_key(KEY_E))
	player.pickable = false
	_check(player.interact_action() == "pickup", "monté juste après avoir ramassé")
	player.combat = {} # le pas physique seul fait passer le temps
	player._physics_process(Interaction.MOUNT_HOLD + 0.1)
	player.combat = horse
	_check(player.interact_action() == "mount", "on ne peut plus monter")
	player.free()
	# Sur deux touches séparées, chacune fait son geste, butin ou non.
	Controls.assign("mount", 0, "k:%d" % KEY_F)
	_check(_presses(horse, true, [KEY_F]) == ["mount"], "F choisi : monter")
	_check(_presses(horse, false, [KEY_E]) == ["pickup"], "E seul ne monte plus")
	var me := {"mount": "", "chest_near": {"owned": false}, "armor": 0, "arrows": 0}
	_check(Interaction.can_pick(me, [], Vector3.ZERO), "coffre")
	me.chest_near = {}
	_check(not Interaction.can_pick(me, [], Vector3.ZERO), "rien à prendre")
	var arrows := {"kind": "arrows", "item": "", "amount": 5, "pos": Vector3(0.5, 0, 0), "owner": -1}
	_check(Interaction.can_pick(me, [arrows], Vector3.ZERO), "objet à portée")
	Controls.reset()


func _test_rebound_player() -> void:
	Controls.reset()
	Controls.assign("heal", 0, "k:%d" % KEY_X)
	Controls.assign("slot1", 0, "m:8")
	_check(_presses({"mount": ""}, false, [KEY_X, KEY_H]) == ["heal"], "soin sur la touche choisie")
	Controls.assign("drop", 0, "k:%d" % KEY_J)
	_check(Controls.labels("slot1") == "Bouton latéral 1", Controls.labels("slot1"))
	Controls.reset()


func _test_help() -> void:
	Controls.reset()
	var help := Hud.match_help()
	_check(help.contains("E : monter à cheval") and help.contains("W A S D : marcher")
			and not help.contains("{"), help)
	Controls.assign("mount", 0, "k:%d" % KEY_X)
	Controls.assign("heal", 0, "k:%d" % KEY_Z)
	help = Hud.match_help()
	_check(help.contains("X : monter à cheval") and help.contains("Z : se soigner"), help)
	_check(Hud.bag_text({}).contains("Z : se soigner"), "sac : ancienne touche")
	Controls.reset()
	for lesson: Dictionary in Lessons.LESSONS:
		_check(not Controls.fill(lesson.keys).contains("{"), "%s : %s" % [lesson.key, lesson.keys])


func _test_panel() -> void:
	Controls.reset()
	var panel := ControlsPanel.new()
	root.add_child(panel)
	panel.open()
	await process_frame
	_check(panel.buttons.size() == Controls.table().size(), "une action manque à l'écran")
	var send := func(event: InputEvent) -> void:
		Input.parse_input_event(event)
		Input.flush_buffered_events()
	panel.listen("jump", 0)
	send.call(_key(KEY_X))
	_check(panel.buttons.jump[0].text == "X" and Controls.label("jump") == "X", "touche non prise")
	panel.listen("jump", 1)
	send.call(_click(MOUSE_BUTTON_RIGHT))
	_check(Controls.binding("jump", 1) == "m:2" and Controls.binding("block", 0) == "",
			"bouton de souris : échange")
	panel.listen("jump", 0)
	send.call(_key(KEY_ESCAPE))
	_check(panel.visible and Controls.label("jump") == "X", "Échap n'annule pas")
	panel.listen("jump", 1)
	send.call(_key(KEY_DELETE))
	_check(Controls.binding("jump", 1) == "", "Suppr ne vide pas")
	panel.restore()
	_check(Controls.label("jump") == "Space" or Controls.label("jump") == "Espace", "par défaut")
	send.call(_key(KEY_ESCAPE))
	_check(not panel.visible, "Échap ne ferme pas")
	panel.free()
