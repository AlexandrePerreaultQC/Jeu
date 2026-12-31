extends VBoxContainer
## « Sensibilité de la souris : 100 % » et son curseur, dans les options du menu et de la pause.
## À effet immédiat (mouse_settings.gd).

const MouseSettings := preload("res://src/player/mouse_settings.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Language := preload("res://src/text/language.gd")

const TEXT := "Sensibilité de la souris : %d %%"
const FONT := 22
const WIDTH := 420.0

var slider := HSlider.new()
var keeps := false ## garder le choix (pas les outils ni les tests)
var _title := Label.new()


func _init() -> void:
	size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	custom_minimum_size.x = WIDTH
	add_theme_constant_override("separation", 0)
	_title.add_theme_font_size_override("font_size", FONT)
	_title.add_theme_color_override("font_color", MenuTheme.TEXT)
	add_child(_title)
	slider.min_value = MouseSettings.RANGE.x
	slider.max_value = MouseSettings.RANGE.y
	slider.step = MouseSettings.STEP
	slider.custom_minimum_size.y = 28
	slider.focus_mode = Control.FOCUS_NONE
	slider.set_value_no_signal(MouseSettings.percent)
	slider.value_changed.connect(func(value: float) -> void:
		MouseSettings.percent = MouseSettings.clean(value)
		_show())
	slider.drag_ended.connect(func(_moved: bool) -> void: _keep())
	add_child(slider)
	_show()


func _exit_tree() -> void:
	_keep()


func _show() -> void:
	_title.text = Language.t(TEXT) % MouseSettings.percent


func _keep() -> void:
	if keeps:
		MouseSettings.save()
