extends CanvasLayer
## Écran « Contrôles » : les actions de controls.gd, leurs touches, et comment les changer.
## Cliquer sur une touche, puis appuyer sur la nouvelle touche ou le nouveau bouton de
## souris. Échap annule, Suppr vide la case. F2 ou Échap ferment l'écran. À droite, les
## boutons de la manette (pad_rules.gd), qui ne se changent pas ici.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const Language := preload("res://src/text/language.gd")

signal closed

const BUTTON_TEXT := "%s · Contrôles" % Controls.MENU_LABEL
const HINT := "Cliquez sur une touche pour la changer. Une touche déjà prise est échangée."
const WAITING := "%s : appuyez sur une touche ou un bouton de souris (Échap : annuler, Suppr : vider)"
## Colonnes de l'écran : les groupes de chacune, dans l'ordre.
const COLUMNS := [["move", "fight"], ["act", "other"]]
const ROW_HEIGHT := 29.0
const NAME_WIDTH := 270.0
const KEY_WIDTH := 150.0
const PAD_WIDTH := 170.0 ## le bouton de manette, montré seulement

const BACK := MenuTheme.FRAME
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED
const GOLD := MenuTheme.GOLD
const WARNING := MenuTheme.DANGER

var keep_saves := false ## écrire user://controls.json : le jeu, pas un test
var buttons := {}       ## action -> [Button, Button]
var _names := {}        ## action -> Label
var _pads := {}         ## action -> Label, son bouton de manette
var _seen := -1         ## Controls.revision affichée
var _status: Label
var _action := ""       ## en attente d'une touche pour cette action ; "" : aucune
var _slot := 0
var _mouse_before := Input.MOUSE_MODE_VISIBLE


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
	page.add_theme_constant_override("separation", 6)
	centre.add_child(page)
	_label(page, MenuTheme.TITLE_FONT, TEXT, "Contrôles").horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status = _label(page, 20, FADED, HINT)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 48)
	page.add_child(columns)
	for groups: Array in COLUMNS:
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 2)
		columns.add_child(column)
		for group: String in groups:
			_label(column, 22, GOLD, Controls.GROUPS[group])
			for action: String in Controls.table():
				if Controls.table()[action].group == group:
					_build_row(column, action)
	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_theme_constant_override("separation", 20)
	page.add_child(foot)
	for spec: Array in [["Par défaut", restore], [Language.t("%s · Retour") % Controls.MENU_LABEL, close]]:
		var button := _button(foot, spec[0], MenuTheme.BUTTON_FONT, spec[1])
		button.custom_minimum_size = MenuTheme.BACK_SIZE
	_show_keys()


func _label(parent: Control, font_size: int, color: Color, text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label


func _button(parent: Control, text: String, font_size: int, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", font_size)
	button.focus_mode = Control.FOCUS_NONE # Espace ne doit rien presser : on veut la choisir
	button.pressed.connect(action)
	parent.add_child(button)
	return button


func _build_row(parent: Control, action: String) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	parent.add_child(row)
	var name_label := _label(row, 18, TEXT, Controls.action_name(action))
	name_label.custom_minimum_size.x = NAME_WIDTH
	_names[action] = name_label
	buttons[action] = []
	for slot in Controls.SLOTS:
		var button := _button(row, "", 17, listen.bind(action, slot))
		button.custom_minimum_size = Vector2(KEY_WIDTH, ROW_HEIGHT)
		button.clip_text = true
		buttons[action].append(button)
	_pads[action] = _label(row, 17, FADED, "")
	_pads[action].custom_minimum_size.x = PAD_WIDTH
	_pads[action].clip_text = true


func open() -> void:
	_action = ""
	_mouse_before = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_say(HINT, FADED)
	_show_keys()
	visible = true
	get_parent().move_child(self, -1) # reçoit les touches avant le reste


func close() -> void:
	if not visible:
		return
	_action = ""
	visible = false
	Input.mouse_mode = _mouse_before
	closed.emit()


## Attend la prochaine touche pour cette case.
func listen(action: String, slot: int) -> void:
	_action = action
	_slot = slot
	_show_keys()
	_say(Language.t(WAITING) % Controls.action_name(action), GOLD)


func restore() -> void:
	_action = ""
	Controls.reset()
	_keep()
	_show_keys()
	_say("Touches par défaut rétablies.", GOLD)


func _assign(code: String) -> void:
	var action := _action
	var slot := _slot
	_action = ""
	var moved := Controls.assign(action, slot, code)
	_keep()
	_show_keys()
	if moved.is_empty():
		_say(HINT, FADED)
		return
	var told := PackedStringArray()
	for other in moved:
		told.append(Language.t("« %s » : %s") % [Controls.action_name(other), Controls.labels(other)])
	_say(Language.t("%s était déjà prise. Maintenant, %s.") % [Controls.code_name(code), ", ".join(told)],
			WARNING)


func _keep() -> void:
	if keep_saves:
		Controls.save()


func _say(text: String, color: Color) -> void:
	_status.text = text
	_status.add_theme_color_override("font_color", color)


## Une action sans touche ou en conflit (fichier modifié à la main) est en rouge.
func _show_keys() -> void:
	_seen = Controls.revision
	for action: String in buttons:
		var none := range(Controls.SLOTS).all(func(k: int) -> bool: return Controls.binding(action, k) == "")
		var wrong := none or not Controls.conflicts(action).is_empty()
		(_names[action] as Label).add_theme_color_override("font_color",
				WARNING if wrong else TEXT)
		var stick: bool = Controls.table()[action].group == "move" and not Pad.BUTTONS.has(action)
		_pads[action].text = Language.t(Pad.WALK) if stick else Controls.pad_label(action)
		_pads[action].add_theme_color_override("font_color", GOLD if Controls.pad_active else FADED)
		for slot in Controls.SLOTS:
			var button: Button = buttons[action][slot]
			var waiting := action == _action and slot == _slot
			button.text = "…" if waiting else Controls.code_name(Controls.binding(action, slot))
			button.add_theme_color_override("font_color", GOLD if waiting else TEXT)


## Une manette branchée pendant qu'on regarde : ses boutons prennent leur couleur.
func _process(_delta: float) -> void:
	if visible and _seen != Controls.revision:
		_show_keys()


## Ouvert, l'écran garde le clavier pour lui ; en attente d'une touche, la souris aussi.
func _input(event: InputEvent) -> void:
	if not visible:
		return
	if _action != "":
		if event is InputEventKey:
			get_viewport().set_input_as_handled()
			if not event.pressed or event.echo:
				return
			if event.physical_keycode == Controls.CANCEL_KEY or event.keycode == Controls.CANCEL_KEY:
				_action = ""
				_show_keys()
				_say(HINT, FADED)
			elif event.physical_keycode == KEY_DELETE or event.keycode == KEY_DELETE:
				_assign("")
			elif Controls.code_of(event) != "":
				_assign(Controls.code_of(event))
		elif event is InputEventMouseButton:
			get_viewport().set_input_as_handled()
			if event.pressed and Controls.code_of(event) != "": # la molette ne se choisit pas
				_assign(Controls.code_of(event))
		return
	if not event is InputEventKey:
		return
	get_viewport().set_input_as_handled()
	if event.pressed and not event.echo and (event.physical_keycode == Controls.CANCEL_KEY
			or event.keycode == Controls.CANCEL_KEY or event.physical_keycode == Controls.MENU_KEY
			or event.keycode == Controls.MENU_KEY):
		close()
