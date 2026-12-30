extends CanvasLayer
## Page « Réglages de partie » : une ligne par entrée de MatchSettings.SETTINGS, rien à
## ajouter ici pour un nouveau réglage. Chaque changement est enregistré dans le fichier.
## Les réglages valent à partir de la partie suivante.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Language := preload("res://src/text/language.gd")
const Rank := preload("res://src/game/rank.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")

signal changed(settings: Dictionary)
signal closed

const BUTTON_TEXT := "Réglages de partie"
const BACK := MenuTheme.VEIL
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED
const GOLD := MenuTheme.GOLD
const COLUMNS := 2
const WIDTH := 580.0 ## d'une colonne

var values := MatchSettings.defaults()
var path := ""        ## fichier écrit à chaque changement ; "" : rien sur le disque (tests)
var controls := {}    ## clé -> Range ou OptionButton
var elo := Rank.START ## cote montrée sous le titre
var _rank_line: Label
var _labels := {}     ## clé -> Label de la valeur
var _file_line: Label


func _init() -> void:
	layer = 9
	visible = false
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.theme = MenuTheme.theme()
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	centre.add_child(MenuTheme.frame(box))
	_label(box, BUTTON_TEXT, MenuTheme.TITLE_FONT, TEXT).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label(box, "Appliqués à la partie suivante. En réseau, ceux de l'hôte valent pour tous.",
			18, FADED).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_rank_line = _label(box, "", 18, GOLD)
	_rank_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var grid := GridContainer.new()
	grid.columns = COLUMNS
	grid.add_theme_constant_override("h_separation", 40)
	grid.add_theme_constant_override("v_separation", 0)
	box.add_child(grid)
	for entry in MatchSettings.SETTINGS:
		_add_row(grid, entry)
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 16)
	box.add_child(buttons)
	for line: Array in [["Par défaut", reset], ["Fermer (Échap)", close]]:
		var button := Button.new()
		button.text = line[0]
		button.custom_minimum_size = MenuTheme.BACK_SIZE
		button.add_theme_font_size_override("font_size", MenuTheme.BUTTON_FONT)
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(line[1])
		buttons.add_child(button)
	_file_line = _label(box, "", 15, FADED)
	_file_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_file_line.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	_file_line.custom_minimum_size.x = WIDTH * COLUMNS


func open(settings: Dictionary) -> void:
	values = MatchSettings.clean(settings)
	for key: String in controls:
		_show_value(key)
	_rank_line.text = Rank.line(elo)
	_dim_bot_sliders()
	_file_line.text = "" if path == "" else Language.t("Fichier (modifiable à la main) : ") \
			+ ProjectSettings.globalize_path(path)
	visible = true


func close() -> void:
	if visible:
		visible = false
		closed.emit()


func reset() -> void:
	values = MatchSettings.defaults()
	for key: String in controls:
		_show_value(key)
	_keep()


func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func _add_row(grid: GridContainer, entry: Dictionary) -> void:
	var row := VBoxContainer.new()
	row.add_theme_constant_override("separation", 0)
	row.custom_minimum_size.x = WIDTH
	grid.add_child(row)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	row.add_child(top)
	_label(top, entry.name, 19, TEXT).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var key: String = entry.key
	if entry.has("choices"):
		var list := OptionButton.new()
		for choice: String in entry.choices:
			list.add_item(Language.t(choice))
		list.custom_minimum_size.x = 220
		list.focus_mode = Control.FOCUS_NONE
		list.item_selected.connect(func(index: int) -> void: _set_value(key, index))
		top.add_child(list)
		controls[key] = list
	else:
		_labels[key] = _label(top, "", 19, GOLD)
		var slider := HSlider.new()
		slider.min_value = entry.min
		slider.max_value = entry.max
		slider.step = entry.step
		slider.scrollable = false
		slider.focus_mode = Control.FOCUS_NONE
		slider.value_changed.connect(func(value: float) -> void: _set_value(key, roundi(value)))
		row.add_child(slider)
		controls[key] = slider
	_label(row, "%s %s" % [Language.t(entry.help), "" if entry.has("choices")
			else Language.t("(%d à %d)") % [entry.min, entry.max]], 14, FADED)


func _set_value(key: String, value: int) -> void:
	if values[key] == value:
		return
	values[key] = value
	_show_value(key)
	if key == "bot_level":
		var preset := MatchSettings.level_preset(value)
		for other: String in preset:
			values[other] = preset[other]
			_show_value(other)
		if value == BotLevels.RANKED: # les réglages reviennent à l'origine
			values = MatchSettings.clean(values)
			for other: String in controls:
				_show_value(other)
	_keep()


## Quand la cote décide, les curseurs des bots sont éteints.
func _dim_bot_sliders() -> void:
	var free: bool = values.bot_level < BotLevels.LEVELS.size()
	for key: String in ["bot_skill", "bot_damage"]:
		var slider := controls[key] as HSlider
		slider.editable = free
		slider.modulate.a = 1.0 if free else 0.35


func _show_value(key: String) -> void:
	if key == "bot_level" and controls.has("bot_damage"):
		_dim_bot_sliders()
	var control: Control = controls[key]
	if control is OptionButton:
		(control as OptionButton).select(values[key])
		return
	(control as HSlider).set_value_no_signal(values[key])
	for entry in MatchSettings.SETTINGS:
		if entry.key == key:
			_labels[key].text = "%d%s" % [values[key], Language.t(entry.unit)]


func _keep() -> void:
	if path != "" and not MatchSettings.save(values, path):
		_file_line.text = Language.t("Impossible d'écrire ") + ProjectSettings.globalize_path(path)
	changed.emit(values.duplicate())


static func _label(parent: Node, text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label
