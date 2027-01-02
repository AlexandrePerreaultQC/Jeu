extends Control
## Clavier à l'écran, pour écrire à la manette : un nom, un code d'invitation, une adresse.
## pad_menu.gd l'ouvre sur une saisie et y promène son cadre.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const Language := preload("res://src/text/language.gd")

const ROWS: Array[String] = ["1234567890", "azertyuiop", "qsdfghjklm", "wxcvbn.:-_"]
const KEY_SIZE := Vector2(64, 56)

var field: Control ## LineEdit ou TextEdit
var _shown: Label
var _keys: Array[Button] = []
var _capitals := false
var _hint: Label


func _init() -> void:
	visible = false
	show_behind_parent = true # le cadre du choix passe devant
	mouse_filter = Control.MOUSE_FILTER_STOP
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = MenuTheme.theme()
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.6)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var centre := CenterContainer.new()
	centre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(centre)
	var page := VBoxContainer.new()
	page.add_theme_constant_override("separation", 8)
	centre.add_child(MenuTheme.frame(page))
	_shown = MenuTheme.label(26, MenuTheme.GOLD)
	_shown.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_shown.clip_text = true
	_shown.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	page.add_child(_shown)
	for letters in ROWS:
		var row := _row(page)
		for letter in letters:
			var key := _key(row, letter, KEY_SIZE.x)
			key.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
			key.pressed.connect(func() -> void: write(key.text))
			_keys.append(key)
	var foot := _row(page)
	_key(foot, "Majuscules", 180.0).pressed.connect(_switch_capitals)
	_key(foot, "Espace", 180.0).pressed.connect(write.bind(" "))
	_key(foot, "Effacer", 150.0).pressed.connect(erase)
	_key(foot, "Terminé", 180.0).pressed.connect(close)
	_hint = MenuTheme.label(16, MenuTheme.FADED)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	page.add_child(_hint)


func _row(page: Control) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 6)
	page.add_child(row)
	return row


func _key(row: Control, text: String, width: float) -> Button:
	var key := Button.new()
	key.text = text
	key.custom_minimum_size = Vector2(width, KEY_SIZE.y)
	key.focus_mode = Control.FOCUS_NONE # la saisie garde le curseur
	row.add_child(key)
	return key


func open(on: Control) -> void:
	field = on
	field.grab_focus()
	if field is LineEdit: # « Effacer » part de la fin du texte déjà écrit
		field.caret_column = field.text.length()
	_hint.text = Language.t("%s : effacer — %s : terminer") % [Controls.pad_name(Pad.ERASE), Controls.pad_name(Pad.CANCEL)]
	visible = true
	_show()


func close() -> void:
	visible = false
	if is_instance_valid(field):
		field.release_focus() # sinon la saisie garderait le prochain « Échap »
	field = null


func write(text: String) -> void:
	if not is_instance_valid(field):
		close()
		return
	field.insert_text_at_caret(text)
	_tell()


func erase() -> void:
	if not is_instance_valid(field):
		close()
		return
	if field is TextEdit:
		field.backspace()
	elif field.caret_column > 0:
		field.delete_char_at_caret()
	_tell()


## Écrire par code ne prévient pas l'écran : on le fait comme le clavier.
func _tell() -> void:
	if field is LineEdit:
		field.text_changed.emit(field.text)
	_show()


func _switch_capitals() -> void:
	_capitals = not _capitals
	for key in _keys:
		key.text = key.text.to_upper() if _capitals else key.text.to_lower()


func _show() -> void:
	_shown.text = field.text + "|"
