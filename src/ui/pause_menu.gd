extends CanvasLayer
## Menu en cours de partie (Échap, ou Menu à la manette) : la partie continue derrière, assombrie.
## Il ne fait que demander : main.gd branche les signaux. « options » reçoit les boutons
## d'affichage de main.gd, comme la page Options de l'écran de départ.

const Style := preload("res://src/ui/hud_style.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Language := preload("res://src/text/language.gd")

signal resumed
signal map_requested
signal controls_requested
signal sound_requested
signal quit_requested

const WIDTH := 640.0
const ENTRY := 52.0
const QUIT := "Quitter la partie"
const CONFIRM := "Confirmer : quitter la partie"

var options := VBoxContainer.new()
var _stats: Label
var _resume: Button
var _quit: Button


func _init() -> void:
	layer = 6 # au-dessus de l'affichage, sous les écrans qu'il ouvre
	visible = false
	var back := ColorRect.new()
	back.color = Color(MenuTheme.BACK, 0.76)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.theme = Style.theme()
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 4)
	column.custom_minimum_size.x = WIDTH
	centre.add_child(column)
	var title := Style.label(30, MenuTheme.FADED, true)
	title.text = "Menu"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	_resume = _entry(column, "Reprendre", resumed.emit)
	_entry(column, "Carte", map_requested.emit)
	_entry(column, "Contrôles", controls_requested.emit)
	_entry(column, "Son", sound_requested.emit)
	options.add_theme_constant_override("separation", 6)
	column.add_child(options)
	_quit = _entry(column, QUIT, _on_quit)
	_stats = Style.label(20, MenuTheme.FADED)
	_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_stats)


## Un grand texte sans cadre, doré quand on le survole ou le choisit.
func _entry(parent: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE # la barre d'espace ne doit rien choisir
	button.custom_minimum_size = Vector2(WIDTH, ENTRY)
	button.add_theme_font_override("font", Style.font(true))
	button.add_theme_font_size_override("font_size", 38)
	for state: String in ["normal", "focus", "disabled"]:
		button.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	button.add_theme_stylebox_override("hover", Style.plate(Color(1, 1, 1, 0.08)))
	button.add_theme_stylebox_override("pressed", Style.plate(Color(1, 1, 1, 0.14)))
	for state: String in ["font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, Style.ACCENT)
	button.pressed.connect(action)
	parent.add_child(button)
	return button


func open() -> void:
	_quit.text = QUIT
	_quit.remove_theme_color_override("font_color")
	visible = true


func close() -> void:
	visible = false


## En bas : où en est ma partie.
func show_stats(survivors: int, kills: int, clock: String) -> void:
	_stats.text = Language.t("%d survivants · %d éliminations · %s") % [survivors, kills, clock]


## Quitter demande un second appui.
func _on_quit() -> void:
	if _quit.text != CONFIRM:
		_quit.text = CONFIRM
		_quit.add_theme_color_override("font_color", MenuTheme.DANGER)
		return
	quit_requested.emit()
