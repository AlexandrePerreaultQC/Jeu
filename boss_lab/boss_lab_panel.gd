extends CanvasLayer
## Pendant le combat : « recommencer » et « changer de boss » ; à la fin, les mêmes en grand.

signal again
signal back

const Controls := preload("res://src/player/controls.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")

var _corner := VBoxContainer.new()
var _end := CenterContainer.new()
var _verdict := Label.new()
var _keyed: Array = [] ## [bouton, texte avec sa touche]
var _server: RefCounted
var _shown := ""


func setup(server: RefCounted) -> void:
	_server = server
	layer = 6
	_corner.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_corner.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_corner.offset_left = -16.0
	_corner.offset_right = -16.0
	_corner.offset_top = 16.0
	add_child(_corner)
	_buttons(_corner, 16)
	_end.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_end.visible = false
	add_child(_end)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 16)
	_end.add_child(box)
	_verdict.add_theme_font_size_override("font_size", 56)
	_verdict.add_theme_color_override("font_outline_color", Color.BLACK)
	_verdict.add_theme_constant_override("outline_size", 8)
	_verdict.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_verdict)
	_buttons(box, 28)


func ended() -> bool:
	return _end.visible


func _buttons(box: Container, size: int) -> void:
	for spec: Array in [["{restart} · Recommencer", again], ["{lesson_quit} · Changer de boss", back]]:
		var button := Button.new()
		button.add_theme_font_size_override("font_size", size)
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect((spec[1] as Signal).emit)
		box.add_child(button)
		_keyed.append([button, spec[0]])


func _process(_delta: float) -> void:
	if _server == null:
		return
	for entry: Array in _keyed:
		(entry[0] as Button).text = Controls.fill(entry[1])
	var outcome: String = _server.outcome()
	if outcome == _shown:
		return
	_shown = outcome
	_verdict.text = "Boss vaincu !" if outcome == "won" else "Vous êtes tombé"
	_end.visible = true
	_corner.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _unhandled_input(event: InputEvent) -> void:
	if Controls.hit(event, "lesson_quit"):
		get_viewport().set_input_as_handled() # avant : partir retire ce nœud
		back.emit()
