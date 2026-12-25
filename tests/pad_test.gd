extends SceneTree
## Manette : détection, boutons, sticks, menus et clavier à l'écran.

const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const Gamepad := preload("res://src/player/gamepad.gd")
const Trading := preload("res://src/game/trading.gd")
const Player := preload("res://src/player/player.gd")
const ControlsPanel := preload("res://src/ui/controls_panel.gd")
const Hud := preload("res://src/ui/hud.gd")

var _failures := 0
var _checks := 0
var _pad: Gamepad
var _asked: Array = []


func _init() -> void:
	await process_frame
	_test_rules()
	_pad = Gamepad.new()
	root.add_child(_pad)
	await _test_detection()
	await _test_player()
	await _test_menu()
	await _test_keyboard()
	await _test_controls_screen()
	_pad.queue_free()
	await process_frame
	_check(not Controls.pad_active, "sans le nœud, retour au clavier")
	print("RÉSUMÉ pad : %d vérifications, %d échecs" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", what)


func _button(index: int, pressed: bool) -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = index as JoyButton
	event.pressed = pressed
	Input.parse_input_event(event)
	await _frames()


func _tap(index: int) -> void:
	await _button(index, true)
	await _button(index, false)


func _axis(axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)
	await _frames()


func _frames(count := 3) -> void:
	for k in count:
		await process_frame


func _test_rules() -> void:
	_check(Pad.DEALS.size() == Trading.DEALS, "un bouton par échange")
	for action: String in Pad.BUTTONS:
		_check(Controls.table().has(action), "action inconnue : %s" % action)
		for other: String in Pad.BUTTONS:
			if other <= action or [action, other] in Pad.SHARED or [other, action] in Pad.SHARED:
				continue
			_check(str(Pad.BUTTONS[action]) != str(Pad.BUTTONS[other]), "%s et %s ont le même bouton" % [action, other])
	for action: String in Controls.table():
		if not action in ["forward", "back", "left", "right"]:
			_check(Pad.BUTTONS.has(action), "%s sans bouton" % action)
	for brand: String in Pad.NAMES:
		for bound: Variant in Pad.BUTTONS.values():
			for button: int in (bound if bound is Array else [bound]):
				_check(Pad.name_of(button, brand) != "?", "bouton %d sans nom (%s)" % [button, brand])
	_check(Pad.brand_of("Sony DualSense Wireless Controller") == "playstation", "marque PlayStation")
	_check(Pad.brand_of("Xbox Series Controller") == "xbox" and Pad.brand_of("Truc") == "xbox", "marque Xbox")
	_check(Pad.shape(Vector2(0.1, 0.1)) == Vector2.ZERO, "stick au repos")
	_check(is_equal_approx(Pad.shape(Vector2(0, -1)).y, -1.0), "stick à fond")


func _test_detection() -> void:
	var before := Controls.label("jump")
	Input.joy_connection_changed.emit(0, true)
	_check(Controls.pad_active and _pad._toast.visible, "branchée : détectée et annoncée")
	_check(Controls.label("jump") == "A" and Controls.label("slot2") == "RB + Y", "les aides montrent ses boutons")
	_check(Hud.match_help().contains("RT") and not Hud.match_help().contains("{"), "aide de partie à la manette")
	Input.joy_connection_changed.emit(0, false)
	_check(not Controls.pad_active and Controls.label("jump") == before, "débranchée : retour au clavier")
	await _axis(JOY_AXIS_LEFT_X, 0.1)
	_check(not Controls.pad_active, "un stick qui tremble ne compte pas")
	await _tap(JOY_BUTTON_Y)
	_check(Controls.pad_active, "un appui suffit")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.pressed = true
	Input.parse_input_event(key)
	await _frames()
	_check(not Controls.pad_active, "une touche : retour au clavier")
	key = key.duplicate()
	key.pressed = false
	Input.parse_input_event(key)
	await _axis(JOY_AXIS_TRIGGER_RIGHT, 0.9)
	_check(Controls.pad_active and Controls.held("attack"), "gâchette tirée : attaquer")
	await _axis(JOY_AXIS_TRIGGER_RIGHT, 0.4)
	_check(Controls.held("attack"), "gâchette un peu relâchée : encore tirée")
	await _axis(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	_check(not Controls.held("attack"), "gâchette relâchée")


func _test_player() -> void:
	_pad.menu.free_pointer = func() -> bool: return false # en jeu
	var player := Player.new()
	player.local_control = true
	player.allow_fly = false
	root.add_child(player)
	player.action_requested.connect(func(kind: String, number: int) -> void: _asked.append([kind, number]))
	await _frames()
	var press := func(index: int) -> void:
		var event := InputEventJoypadButton.new()
		event.button_index = index as JoyButton
		event.pressed = true
		player._press(event, true)
	press.call(JOY_BUTTON_Y)
	press.call(JOY_BUTTON_LEFT_SHOULDER)
	press.call(JOY_BUTTON_DPAD_UP)
	_check(_asked == [["swap", 0], ["heal", 0], ["heal", 1]], "arme, soin, bandage : %s" % str(_asked))
	_asked.clear()
	await _button(Pad.MODIFIER, true)
	press.call(JOY_BUTTON_DPAD_UP)
	press.call(JOY_BUTTON_Y)
	_check(_asked == [["drop", 2], ["drop", 1]], "RB tenu : jeter : %s" % str(_asked))
	await _button(Pad.MODIFIER, false)
	_asked.clear()
	player.combat = {"trade": {"deals": [{}, {}]}} # sans rendre la main : le reste de l'état manque
	press.call(JOY_BUTTON_DPAD_DOWN)
	_check(player.trading, "croix bas : étal ouvert")
	press.call(JOY_BUTTON_DPAD_LEFT)
	press.call(JOY_BUTTON_DPAD_RIGHT) # pas de troisième échange
	_check(_asked == [["trade", 1]], "étal : second échange : %s" % str(_asked))
	press.call(JOY_BUTTON_DPAD_DOWN)
	_check(not player.trading, "croix bas : étal fermé")
	player.combat = {}
	await _axis(JOY_AXIS_LEFT_Y, -1.0)
	player._read_keyboard()
	_check(player.move_dir.length() > 0.9, "stick gauche : marcher")
	press.call(JOY_BUTTON_LEFT_STICK)
	player._read_keyboard()
	_check(player._pad_run, "clic du stick : courir")
	await _axis(JOY_AXIS_LEFT_Y, 0.0)
	player._read_keyboard()
	_check(not player._pad_run, "stick relâché : on ne court plus")
	player.queue_free()
	await _frames()


func _test_menu() -> void:
	_pad.menu.free_pointer = func() -> bool: return true
	var screen := Control.new()
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var main := Node3D.new() # comme src/main.tscn
	var layer := CanvasLayer.new()
	root.add_child(main)
	main.add_child(layer)
	layer.add_child(screen)
	var pressed: Array = []
	var places := {"haut": Vector2(100, 100), "bas": Vector2(100, 200), "droite": Vector2(400, 200)}
	var made := {}
	for name: String in places:
		var button := Button.new()
		button.position = places[name]
		button.size = Vector2(150, 40)
		button.pressed.connect(func() -> void: pressed.append(name))
		screen.add_child(button)
		made[name] = button
	var bar := HSlider.new()
	bar.position = Vector2(100, 300)
	bar.size = Vector2(200, 30)
	screen.add_child(bar)
	await _frames()
	_check(_pad.menu.current == made.haut, "le premier bouton est choisi")
	await _tap(JOY_BUTTON_DPAD_DOWN)
	_check(_pad.menu.current == made.bas, "croix bas : le bouton dessous")
	await _tap(JOY_BUTTON_DPAD_RIGHT)
	await _tap(JOY_BUTTON_A)
	_check(pressed == ["droite"], "A presse une seule fois : %s" % str(pressed))
	await _tap(JOY_BUTTON_DPAD_LEFT)
	await _tap(JOY_BUTTON_DPAD_DOWN)
	_check(_pad.menu.current == bar, "la barre est choisie")
	await _tap(JOY_BUTTON_DPAD_RIGHT)
	_check(bar.value > 0.0, "croix droite : la barre monte")
	await _axis(JOY_AXIS_LEFT_Y, -1.0)
	await _axis(JOY_AXIS_LEFT_Y, 0.0)
	_check(_pad.menu.current == made.bas, "stick : un seul pas")
	var cover := ColorRect.new() # un écran par-dessus, avec son bouton
	cover.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var only := Button.new()
	only.position = Vector2(600, 400)
	only.size = Vector2(100, 40)
	cover.add_child(only)
	screen.add_child(cover)
	await _frames()
	_check(_pad.menu.current == only, "ce qui est couvert ne se choisit pas")
	var closed := [0]
	var catcher := _Catcher.new()
	catcher.heard = func(event: InputEvent) -> void:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			closed[0] += 1
	screen.add_child(catcher)
	await _tap(JOY_BUTTON_B)
	_check(closed[0] == 1 and Controls.pad_active, "B vaut Échap, et l'on reste à la manette")
	main.queue_free()
	await _frames()


class _Catcher extends Node:
	var heard: Callable

	func _unhandled_input(event: InputEvent) -> void:
		heard.call(event)


func _test_keyboard() -> void:
	var field := LineEdit.new()
	field.position = Vector2(100, 100)
	field.size = Vector2(300, 40)
	field.max_length = 3
	var told: Array = []
	field.text_changed.connect(func(text: String) -> void: told.append(text))
	root.add_child(field)
	await _frames()
	await _tap(JOY_BUTTON_A)
	_check(_pad.menu.keyboard.visible, "A sur une saisie : clavier à l'écran")
	await _tap(JOY_BUTTON_A)
	_check(field.text == "1" and told == ["1"], "une lettre écrite : %s" % field.text)
	for letter in "234":
		_pad.menu.keyboard.write(letter)
	_check(field.text == "123", "la longueur permise est respectée : %s" % field.text)
	await _tap(JOY_BUTTON_X)
	_check(field.text == "12", "X efface")
	await _tap(JOY_BUTTON_B)
	_check(not _pad.menu.keyboard.visible, "B ferme le clavier")
	field.queue_free()
	await _frames()


func _test_controls_screen() -> void:
	var panel := ControlsPanel.new()
	root.add_child(panel)
	panel.open()
	await _frames()
	_check(panel._pads.jump.text == "A" and panel.buttons.jump[0].text != "A", "l'écran montre les deux")
	await _tap(JOY_BUTTON_START)
	_check(not panel.visible, "Menu ferme l'écran des commandes")
	panel.queue_free()
	await _frames()
