extends CanvasLayer
## Liste des défis, par-dessus l'écran de départ ou de fin. La liste vient de challenges.gd :
## rien à changer ici pour un défi de plus. Touche J ou Échap pour fermer.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Challenges := preload("res://src/game/challenges.gd")
const Language := preload("res://src/text/language.gd")

const KEY := KEY_J           ## ouvre et ferme la liste
const BUTTON_TEXT := "J · Défis"
const COLUMNS := 2
const CARD := Vector2(580, 0)
const TITLE_FONT := 19
const FONT := 15

const BACK := Color(MenuTheme.BACK, 0.96)
const PANEL := Color(0.10, 0.13, 0.18)
const DONE_PANEL := Color(0.17, 0.15, 0.08)
const TEXT := Color(0.96, 0.95, 0.90)
const FADED := Color(0.72, 0.71, 0.68)
const GOLD := Color(1.0, 0.82, 0.30)

var _count: Label
var _scroll: ScrollContainer
var _grid: GridContainer
var _cards := {} ## clé -> {panel, title, progress}


func _init() -> void:
	layer = 9 # au-dessus de l'écran de départ, sous le chargement
	visible = false
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_STOP # rien ne passe à ce qui est dessous
	back.theme = MenuTheme.theme()
	add_child(back)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 16)
	back.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	margin.add_child(box)
	var title := _label(box, 40, TEXT)
	title.text = "Défis"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_count = _label(box, 18, GOLD)
	_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# Une liste qui s'allonge défile à la molette au lieu de sortir de l'écran.
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(_scroll)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER | Control.SIZE_EXPAND
	_grid.add_theme_constant_override("h_separation", 12)
	_grid.add_theme_constant_override("v_separation", 8)
	_scroll.add_child(_grid)
	for key: String in Challenges.LIST:
		_cards[key] = _card(key)
	var shut := Button.new()
	shut.text = "J · Fermer"
	shut.add_theme_font_size_override("font_size", 20)
	shut.custom_minimum_size = Vector2(240, 40)
	shut.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	shut.focus_mode = Control.FOCUS_NONE
	shut.pressed.connect(close)
	box.add_child(shut)


func _label(parent: Control, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label


func _card(key: String) -> Dictionary:
	var panel := PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_PASS # la molette fait défiler
	panel.custom_minimum_size = CARD
	_grid.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	panel.add_child(box)
	var head := HBoxContainer.new()
	box.add_child(head)
	var title := _label(head, TITLE_FONT, TEXT)
	title.text = Challenges.LIST[key].title
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var progress := _label(head, FONT, FADED)
	var text := _label(box, FONT, FADED)
	text.text = Challenges.description(key)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return {"panel": panel, "title": title, "progress": progress}


static func _style(color: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_content_margin_all(8)
	style.set_corner_radius_all(8)
	style.corner_detail = 1
	style.border_color = border
	style.set_border_width_all(2)
	return style


## state : voir Challenges.update.
func open(state: Dictionary) -> void:
	var done := 0
	for key: String in _cards:
		var card: Dictionary = _cards[key]
		var finished := Challenges.is_done(state, key)
		done += int(finished)
		card.panel.add_theme_stylebox_override("panel",
				_style(DONE_PANEL, GOLD) if finished else _style(PANEL, PANEL))
		card.title.add_theme_color_override("font_color", GOLD if finished else TEXT)
		card.progress.add_theme_color_override("font_color", GOLD if finished else FADED)
		card.progress.text = Challenges.progress_text(state, key)
	_count.text = (Language.t("%d accomplis sur %d") if done > 1
			else Language.t("%d accompli sur %d")) % [done, _cards.size()]
	_scroll.scroll_vertical = 0
	visible = true
	get_parent().move_child(self, -1) # reçoit les touches avant le reste


func close() -> void:
	visible = false


## Ouverte, la liste garde les touches pour elle : ni nouvelle partie, ni choix de mode.
func _input(event: InputEvent) -> void:
	if not visible or not event is InputEventKey:
		return
	if event.pressed and not event.echo and (event.physical_keycode == KEY
			or event.keycode == KEY or event.keycode == KEY_ESCAPE):
		close()
	get_viewport().set_input_as_handled()
