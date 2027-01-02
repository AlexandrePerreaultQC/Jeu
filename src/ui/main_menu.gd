extends CanvasLayer
## Écran de départ : fond 3D (menu_backdrop.gd), titre, colonne de boutons et sous-pages.
## Il ne fait qu'afficher : chaque bouton émet un signal ou appelle ce que main.gd lui donne.
## Souris, ou flèches et Entrée ; Échap revient à la page principale. Les raccourcis
## affichés à droite des boutons sont traités par mode_menu.gd (chiffres) et main.gd.

const ModeMenu := preload("res://src/ui/mode_menu.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Backdrop := preload("res://src/ui/menu_backdrop.gd")
const Rules := preload("res://src/game/rules.gd")
const Version := preload("res://src/update/version.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Language := preload("res://src/text/language.gd")

signal chosen(mode: String)
signal hovered ## la sélection change : petit son

const WIDTH := 460.0
const HEIGHT := 45.0
const PLAY_HEIGHT := 72.0
const FONT := 24
const PLAY_FONT := 40
const MARGIN := 80
const NOTE_FONT := 18
const LOGO := preload("res://assets/logo/marque.png") ## la marque du studio, en bas à droite
const LOGO_WIDTH := 230.0
const LOGO_FADE := 0.85
const HOVER_SCALE := 1.035
const PRESS_SCALE := 0.97

var backdrop: Backdrop
var modes: ModeMenu
var options: VBoxContainer ## page « Options » : main.gd y ajoute ses boutons
var _root := Control.new()
var _pages := {}   ## nom -> VBoxContainer
var _first := {}   ## nom -> Control choisi à l'ouverture de la page
var _go := {}      ## nom -> premier Button de la page
var _backs := {}   ## nom de sous-page -> Button « Retour »
var _page := "main"
var _last: Button  ## dernier bouton choisi, rendu après un écran ouvert par-dessus
var _covers: Array[CanvasLayer] = []


func _init() -> void:
	layer = 8
	_root.theme = MenuTheme.theme()
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	backdrop = Backdrop.new()
	add_child(backdrop)
	add_child(_root)
	_build_shade()
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	margin.add_theme_constant_override("margin_left", MARGIN)
	margin.add_theme_constant_override("margin_top", 24)
	margin.add_theme_constant_override("margin_bottom", 44)
	_root.add_child(margin)
	var column := VBoxContainer.new()
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 18)
	column.custom_minimum_size.x = WIDTH
	margin.add_child(column)
	column.add_child(title())
	for name: String in ["main", "friends", "options"]:
		var page := VBoxContainer.new()
		page.add_theme_constant_override("separation", 9)
		page.visible = name == "main"
		column.add_child(page)
		_pages[name] = page
	options = _pages.options
	var version := Label.new()
	version.text = Language.t("Version %s · réseau %d") % [
			Version.VERSION, NetRules.PROTOCOL]
	version.add_theme_font_size_override("font_size", 16)
	version.add_theme_color_override("font_color", MenuTheme.FADED)
	version.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	version.position = Vector2(MARGIN, -34)
	version.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_root.add_child(version)
	_build_logo()


## entries, friends : des [texte, raccourci, Callable], et pour friends un mot d'explication ; extras : les
## choix de partie ajoutés aux modes de Rules (voir mode_menu.gd).
func setup(entries: Array, friends: Array, extras: Array) -> void:
	var page: VBoxContainer = _pages.main
	modes = ModeMenu.new()
	page.add_child(modes)
	modes.setup(FONT, WIDTH, false, extras)
	modes.chosen.connect(chosen.emit)
	var holder: BoxContainer = modes.buttons.values()[0].get_parent()
	holder.add_theme_constant_override("separation", 9)
	var number := 1
	var line: Control = null ## la rangée des équipes de 3 et plus
	var plain := 0           ## modes à bouton entier
	for key: String in modes.buttons:
		var button: Button = modes.buttons[key]
		var first := number == 1
		var compact: bool = Rules.MODES.get(key, {}).get("compact", false)
		if first:
			button.text = "JOUER"
		elif compact:
			line = button.get_parent()
			button.text = str(Rules.MODES[key].short)
			button.tooltip_text = Language.t("Équipes : touche %d") % number
		elif Rules.MODES.has(key):
			button.text = Language.t("Jouer en %s") % Language.t(Rules.MODES[key].name).to_lower()
		else:
			button.text = button.text.get_slice(" · ", 1)
		var size := button.custom_minimum_size
		_dress(button, "" if compact else str(number), first)
		if compact:
			button.custom_minimum_size = Vector2(size.x, HEIGHT)
			button.alignment = HORIZONTAL_ALIGNMENT_CENTER
		plain += int(Rules.MODES.has(key) and not compact)
		number += 1
	_first.main = modes.buttons.values()[0]
	# Les équipes après les modes, puis « Jouer avec des amis », avant l'entraînement.
	if line != null:
		holder.move_child(line, plain)
	var with_friends := _button(holder, "Jouer avec des amis", "", show_page.bind("friends"))
	holder.move_child(with_friends, plain + int(line != null))
	for entry: Array in entries:
		_button(page, entry[0], entry[1], entry[2])
	_button(page, "Options : affichage, son, langue", "", show_page.bind("options"))
	for entry: Array in friends:
		var button := _button(_pages.friends, entry[0], entry[1], entry[2])
		_word(_pages.friends, entry[3], NOTE_FONT, MenuTheme.FADED)
		if not _first.has("friends"):
			_first.friends = button
			_go.friends = button
	for name: String in ["friends", "options"]:
		var back := _button(_pages[name], "Retour", "Échap", show_page.bind("main"))
		_backs[name] = back
		if not _first.has(name):
			_first[name] = back
	_focus(_first.main)


## Ajoute un bouton à la page « Options » (« Retour » reste en dernier).
func add_option(text: String, hint: String, action: Callable) -> Button:
	var button := _button(options, text, hint, action)
	options.move_child(_backs.options, -1)
	if _first.options == _backs.options:
		_first.options = button
	return button


## Habille les boutons ajoutés tels quels à la page « Options » (les rangées de main.gd).
func dress_options() -> void:
	for row: Node in options.get_children():
		if not row is HBoxContainer:
			continue
		(row as HBoxContainer).size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		var shown := row.get_children().filter(func(b: Button) -> bool: return b.visible)
		var gap: int = row.get_theme_constant("separation")
		for button: Button in row.get_children():
			_dress(button, "", false)
			button.custom_minimum_size.x = (WIDTH - gap * (shown.size() - 1)) / shown.size()
	options.move_child(_backs.options, -1)


## Au tout premier lancement : ce choix en doré, avec un mot.
func put_forward(key: String, hint: String) -> void:
	var button: Button = modes.buttons[key]
	for state: String in ["font_color", "font_focus_color"]:
		button.add_theme_color_override(state, MenuTheme.GOLD)
	button.add_theme_stylebox_override("normal",
			MenuTheme.box(MenuTheme.GOLD_PANEL, MenuTheme.GOLD, 3))
	_word(_pages.main, hint, NOTE_FONT, MenuTheme.GOLD)


## En tête de « Jouer avec des amis » : sans ce champ, tout le monde s'appellerait pareil. kept reçoit chaque frappe.
func ask_name(name: String, kept: Callable) -> void:
	var page: VBoxContainer = _pages.friends
	var label := _word(page, "Votre nom, montré aux autres", NOTE_FONT, MenuTheme.TEXT)
	var field := LineEdit.new()
	field.text = name
	field.placeholder_text = NetRules.NAME_DEFAULT
	field.max_length = NetRules.NAME_MAX
	field.custom_minimum_size = Vector2(WIDTH, HEIGHT)
	field.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	field.add_theme_font_size_override("font_size", FONT)
	field.text_changed.connect(kept)
	field.editing_toggled.connect(func(typing: bool) -> void: # Entrée ou Échap : au premier choix
		if not typing and field.has_focus():
			_focus(_go.friends))
	page.add_child(field)
	page.move_child(label, 0)
	page.move_child(field, 1)
	if name == "": # à remplir d'abord ; ensuite, droit au but
		_first.friends = field


func _word(parent: Control, text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = WIDTH
	label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	parent.add_child(label)
	return label


## Écrans qui s'ouvrent par-dessus : la colonne s'efface (et ses touches avec elle).
func cover(panels: Array[CanvasLayer]) -> void:
	_covers = panels
	for panel in panels:
		panel.visibility_changed.connect(_on_covered)


func show_page(name: String) -> void:
	var from := _page
	if from == "main": # avant de cacher la page : un bouton caché perd le choix
		_last = get_viewport().gui_get_focus_owner() as Button
	_page = name
	for key: String in _pages:
		_pages[key].visible = key == name
	var target: Control = _first[name]
	if name == "main" and from != "main" and _last != null:
		target = _last
	_focus(target)


func _on_covered() -> void:
	var covered := _covers.any(func(p: CanvasLayer) -> bool: return p.visible)
	if covered and _root.visible:
		_last = get_viewport().gui_get_focus_owner() as Button
	var back := not covered and not _root.visible
	_root.visible = not covered
	if back:
		_focus(_last if _last != null and _last.is_visible_in_tree() else _first[_page])


func _focus(button: Control) -> void:
	if button != null and button.is_inside_tree():
		button.grab_focus.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if _root.visible and _page != "main" and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		show_page("main")


func _button(parent: Control, text: String, hint: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.pressed.connect(action)
	parent.add_child(button)
	_dress(button, hint, false)
	return button


func _dress(button: Button, hint: String, main_one: bool) -> void:
	button.focus_mode = Control.FOCUS_ALL
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size = Vector2(WIDTH, PLAY_HEIGHT if main_one else HEIGHT)
	button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	button.add_theme_font_size_override("font_size", PLAY_FONT if main_one else FONT)
	if main_one:
		button.add_theme_stylebox_override("normal",
				MenuTheme.box(MenuTheme.GOLD, MenuTheme.GOLD_DARK, 3, 16))
		button.add_theme_stylebox_override("hover",
				MenuTheme.box(MenuTheme.GOLD_LIGHT, Color.WHITE, 3, 16))
		button.add_theme_stylebox_override("pressed",
				MenuTheme.box(MenuTheme.GOLD_DARK, MenuTheme.GOLD, 3, 16))
		var ring := MenuTheme.box(Color.TRANSPARENT, Color.WHITE, 3, 16)
		ring.draw_center = false
		button.add_theme_stylebox_override("focus", ring)
		for state: String in ["font_color", "font_hover_color", "font_focus_color",
				"font_pressed_color", "font_hover_pressed_color"]:
			button.add_theme_color_override(state, MenuTheme.INK)
	if hint != "":
		var key := Label.new()
		key.text = hint
		key.add_theme_font_size_override("font_size", 16)
		key.add_theme_color_override("font_color",
				MenuTheme.INK if main_one else MenuTheme.FADED)
		key.mouse_filter = Control.MOUSE_FILTER_IGNORE
		key.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
		key.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		key.offset_right = -18
		key.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		key.add_to_group(MenuTheme.KEY_HINTS)
		button.add_child(key)
	button.mouse_entered.connect(func() -> void:
		# Pas pendant une saisie : la suite du nom partirait dans les raccourcis du menu.
		if not button.get_viewport().gui_get_focus_owner() is LineEdit:
			button.grab_focus())
	button.focus_entered.connect(func() -> void:
		_grow(button, HOVER_SCALE)
		hovered.emit())
	button.focus_exited.connect(_grow.bind(button, 1.0))
	button.button_down.connect(_grow.bind(button, PRESS_SCALE))
	button.button_up.connect(func() -> void:
		_grow(button, HOVER_SCALE if button.has_focus() else 1.0))


func _grow(button: Button, to: float) -> void:
	if not button.is_inside_tree():
		return
	button.pivot_offset = Vector2(0, button.size.y * 0.5) # grandit vers la droite
	button.create_tween().tween_property(button, "scale", Vector2.ONE * to, 0.09)


## Voile sombre à gauche : la colonne reste lisible quel que soit le fond.
func _build_shade() -> void:
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.34, 0.62])
	gradient.colors = PackedColorArray([Color(MenuTheme.BACK, 0.92), Color(MenuTheme.BACK, 0.6),
			Color(MenuTheme.BACK, 0.0)])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	var shade := TextureRect.new()
	shade.texture = texture
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.add_child(shade)


func _build_logo() -> void:
	var logo := TextureRect.new()
	logo.texture = LOGO
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.modulate.a = LOGO_FADE
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	var height := LOGO_WIDTH * LOGO.get_height() / LOGO.get_width()
	logo.offset_left = -LOGO_WIDTH - 34.0
	logo.offset_top = -height - 26.0
	logo.offset_right = -34.0
	logo.offset_bottom = -26.0
	_root.add_child(logo)


## Le titre du jeu, aussi pour la vidéo d'intro (intro.gd).
static func title(size := 1.0) -> VBoxContainer:
	var made := VBoxContainer.new()
	made.add_theme_constant_override("separation", -8)
	for line: Array in [["BATTLE ROYALE", 66, MenuTheme.TEXT, 2], ["SUR L'ÎLE", 46, MenuTheme.GOLD, 12]]:
		var font := FontVariation.new()
		font.base_font = ThemeDB.fallback_font
		font.variation_embolden = 1.1
		font.spacing_glyph = line[3]
		var label := Label.new()
		label.text = line[0]
		label.add_theme_font_override("font", font)
		label.add_theme_font_size_override("font_size", roundi(line[1] * size))
		label.add_theme_color_override("font_color", line[2])
		label.add_theme_color_override("font_outline_color", MenuTheme.INK)
		label.add_theme_constant_override("outline_size", 10)
		label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.45))
		label.add_theme_constant_override("shadow_offset_y", 7)
		made.add_child(label)
	return made
