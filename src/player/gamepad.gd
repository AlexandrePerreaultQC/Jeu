extends CanvasLayer
## La manette : reconnue dès qu'on la branche, ou qu'on s'en sert. Ce nœud dit à Controls
## avec quoi l'on joue, change les gâchettes en boutons, et confie les menus à pad_menu.gd.
## En partie, player.gd et les autres lisent les boutons par Controls, comme les touches.
## Boutons, sensibilité et noms : pad_rules.gd.

const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const PadMenu := preload("res://src/ui/pad_menu.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Language := preload("res://src/text/language.gd")

const TRIGGERS := {JOY_AXIS_TRIGGER_LEFT: Pad.LT, JOY_AXIS_TRIGGER_RIGHT: Pad.RT}
const STICKS: Array[JoyAxis] = [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y, JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]
const MINE := "manette" ## marque les évènements fabriqués ici
const TOAST_SECONDS := 4.0

var menu := PadMenu.new()
var _pulled := {} ## "manette:axe" -> gâchette enfoncée
var _toast := MenuTheme.label(22, MenuTheme.GOLD)
var _toast_left := 0.0


func _init() -> void:
	layer = 60 # au-dessus de tous les écrans : le repère du choix s'y dessine
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(menu)
	_toast.add_theme_stylebox_override("normal", MenuTheme.panel(MenuTheme.GOLD, MenuTheme.FRAME))
	_toast.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_toast.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_toast.offset_top = -150
	_toast.offset_bottom = -106
	_toast.visible = false
	add_child(_toast)


func _ready() -> void:
	Input.joy_connection_changed.connect(_on_connection)
	for device in Input.get_connected_joypads(): # déjà branchée au lancement
		_on_connection(device, true)
		break


func _exit_tree() -> void:
	Controls.use_pad(false)


## Branchée : on joue avec, tout de suite. Débranchée : retour au clavier.
func _on_connection(device: int, connected: bool) -> void:
	if connected:
		_wake(device)
		var joy_name := Input.get_joy_name(device)
		_say(Language.t("Manette détectée : %s") % joy_name if joy_name != "" else Language.t("Manette détectée"))
		return
	for key: String in _pulled.keys():
		if key.begins_with("%d:" % device):
			_pulled.erase(key)
	if device == Controls.pad_device and Controls.pad_active:
		Controls.use_pad(false)
		_say(Language.t("Manette débranchée"))


func _wake(device: int) -> void:
	Controls.use_pad(true, device, Pad.brand_of(Input.get_joy_name(device)))


func _say(text: String) -> void:
	_toast.text = text
	_toast.visible = true
	_toast_left = TOAST_SECONDS


func _process(delta: float) -> void:
	_toast_left -= delta
	_toast.visible = _toast_left > 0.0
	for hint in get_tree().get_nodes_in_group(MenuTheme.KEY_HINTS): # « 1 », « P », « Échap »
		(hint as CanvasItem).visible = not Controls.pad_active
	menu.advance(delta)


func _input(event: InputEvent) -> void:
	if event.has_meta(MINE):
		if event is InputEventJoypadButton:
			_press(event)
		return
	if event is InputEventJoypadMotion:
		_move(event)
	elif event is InputEventJoypadButton:
		_wake(event.device)
		_press(event)
	elif (event is InputEventKey and event.pressed) \
			or (event is InputEventMouseButton and event.pressed) \
			or (event is InputEventMouseMotion and event.screen_relative.length() > Pad.MOUSE_WAKE):
		Controls.use_pad(false)


func _move(event: InputEventJoypadMotion) -> void:
	if TRIGGERS.has(event.axis):
		var key := "%d:%d" % [event.device, event.axis]
		var before: bool = _pulled.get(key, false)
		var now := event.axis_value > (Pad.RELEASE if before else Pad.PRESS)
		if now != before:
			_pulled[key] = now
			if now:
				_wake(event.device)
			var button := InputEventJoypadButton.new()
			button.device = event.device
			button.button_index = TRIGGERS[event.axis] as JoyButton
			button.pressed = now
			_send(button)
	elif event.axis in STICKS and absf(event.axis_value) > Pad.WAKE:
		_wake(event.device)
	# Godot ferait aussi bouger le choix d'un écran avec le stick : pad_menu.gd s'en charge.
	get_viewport().set_input_as_handled()


func _press(event: InputEventJoypadButton) -> void:
	if event.button_index == Pad.MENU and not Controls.pad_down(Pad.MODIFIER):
		get_viewport().set_input_as_handled()
		if event.pressed:
			_tap(Controls.MENU_KEY)
	elif menu.takes(event.button_index):
		get_viewport().set_input_as_handled()
		if event.pressed and menu.press(event.button_index):
			_tap(Controls.CANCEL_KEY)


## Une touche du clavier, enfoncée puis relâchée : les écrans la connaissent déjà.
func _tap(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		_send(event)


func _send(event: InputEvent) -> void:
	event.set_meta(MINE, true)
	Input.parse_input_event(event)
