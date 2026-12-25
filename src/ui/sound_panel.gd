extends CanvasLayer
## Écran « Son », par-dessus l'écran de départ : un curseur par bus et la coupure du son.
## La liste vient de sound_settings.gd. Touche O ou Échap pour fermer.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Settings := preload("res://src/audio/sound_settings.gd")

signal changed(values: Dictionary) ## à chaque mouvement d'un curseur
signal settled ## curseur relâché, coupure choisie ou écran fermé : on peut écrire

const KEY := KEY_O
const BUTTON_TEXT := "O · Son"
const MUTE_TEXT := "Couper le son"
const MUTED_TEXT := "Son coupé : rétablir"
const WIDTH := 640.0

const BACK := MenuTheme.VEIL
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED

var values := Settings.defaults()
var sliders := {} ## clé -> HSlider
var mute: Button
var _shares := {} ## clé -> Label « 80 % »


func _init() -> void:
	layer = 9 # au-dessus de l'écran de départ, sous le chargement
	visible = false


func _ready() -> void:
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	back.theme = MenuTheme.theme()
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	var page := VBoxContainer.new()
	page.add_theme_constant_override("separation", 28)
	page.custom_minimum_size.x = WIDTH
	centre.add_child(MenuTheme.frame(page))
	var title := _label(page, MenuTheme.TITLE_FONT, TEXT)
	title.text = "Son"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for key: String in Settings.SLIDERS:
		_build_slider(page, key)
	mute = Button.new()
	mute.toggle_mode = true
	mute.add_theme_font_size_override("font_size", 24)
	mute.custom_minimum_size = Vector2(300, 48)
	mute.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	mute.focus_mode = Control.FOCUS_NONE
	mute.toggled.connect(func(on: bool) -> void:
		_set_value("muted", on)
		settled.emit())
	page.add_child(mute)
	var shut := Button.new()
	shut.text = "O · Retour"
	shut.add_theme_font_size_override("font_size", MenuTheme.BUTTON_FONT)
	shut.custom_minimum_size = MenuTheme.BACK_SIZE
	shut.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	shut.focus_mode = Control.FOCUS_NONE
	shut.pressed.connect(close)
	page.add_child(shut)


func _label(parent: Control, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label


func _build_slider(parent: Control, key: String) -> void:
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 20)
	parent.add_child(line)
	var name_label := _label(line, 26, TEXT)
	name_label.text = Settings.SLIDERS[key].name
	name_label.custom_minimum_size.x = 170
	var slider := HSlider.new()
	slider.max_value = 1.0
	slider.step = 0.05
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.custom_minimum_size.y = 32
	slider.focus_mode = Control.FOCUS_NONE
	slider.value_changed.connect(func(value: float) -> void: _set_value(key, value))
	slider.drag_ended.connect(func(_moved: bool) -> void: settled.emit())
	line.add_child(slider)
	var share := _label(line, 22, FADED)
	share.custom_minimum_size.x = 80
	share.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	sliders[key] = slider
	_shares[key] = share


func open(current: Dictionary) -> void:
	values = Settings.clean(current)
	for key: String in sliders:
		(sliders[key] as HSlider).set_value_no_signal(values[key])
	mute.set_pressed_no_signal(values.muted)
	_show_values()
	visible = true
	get_parent().move_child(self, -1) # reçoit les touches avant le reste


func close() -> void:
	visible = false
	settled.emit()


func _set_value(key: String, value: Variant) -> void:
	values[key] = value
	_show_values()
	changed.emit(values.duplicate())


func _show_values() -> void:
	mute.text = MUTED_TEXT if values.muted else MUTE_TEXT
	for key: String in _shares:
		(_shares[key] as Label).text = "%d %%" % roundi(float(values[key]) * 100.0)


## Ouvert, l'écran garde les touches pour lui : ni choix de mode, ni nouvelle partie.
func _input(event: InputEvent) -> void:
	if not visible or not event is InputEventKey:
		return
	if event.pressed and not event.echo and (event.physical_keycode == KEY
			or event.keycode == KEY or event.keycode == KEY_ESCAPE):
		close()
	get_viewport().set_input_as_handled()
