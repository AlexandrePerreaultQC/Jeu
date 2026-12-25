extends RefCounted
## Style commun des menus et de l'écran de partie : couleurs et un seul Theme. Coins taillés d'un seul
## coup (facettes nettes), couleurs unies. Police par défaut du moteur, graissée pour le titre.

const BACK := Color(0.055, 0.095, 0.145)
const PANEL := Color(0.095, 0.150, 0.215)
const HOVER := Color(0.150, 0.230, 0.320)
const EDGE := Color(0.33, 0.45, 0.58)
const TEXT := Color(0.96, 0.95, 0.90)
const FADED := Color(0.70, 0.74, 0.78)
const GOLD := Color(1.0, 0.80, 0.28)
const GOLD_LIGHT := Color(1.0, 0.89, 0.52)
const GOLD_DARK := Color(0.62, 0.43, 0.10)
const DANGER := Color(1.0, 0.45, 0.35)
const DONE := Color(0.45, 0.90, 0.40)
const GAME_PANEL := Color(BACK, 0.74) ## blocs posés sur le jeu (écran de partie, leçon)
const INK := Color(0.13, 0.09, 0.03)
const CUT := 10 ## coin taillé, en points
const VEIL := Color(BACK, 0.55)  ## écrans ouverts sur le menu : l'île reste visible autour
const FRAME := Color(BACK, 0.93) ## cadre qui porte leur contenu

static var _theme: Theme


static func box(fill: Color, border: Color, width := 2, cut := CUT) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(width)
	style.border_width_bottom = width + 2 if width > 0 else 0
	style.set_corner_radius_all(cut)
	style.corner_detail = 1
	style.content_margin_left = 18
	style.content_margin_right = 18
	style.content_margin_top = 6
	style.content_margin_bottom = 6
	return style


## Cadre autour du contenu d'un écran secondaire.
static func frame(content: Control) -> PanelContainer:
	var panel := PanelContainer.new()
	var style := box(FRAME, EDGE, 2, CUT * 2)
	style.set_content_margin_all(8)
	style.content_margin_left = 28
	style.content_margin_right = 28
	panel.add_theme_stylebox_override("panel", style)
	panel.add_child(content)
	return panel


static func theme() -> Theme:
	if _theme != null:
		return _theme
	_theme = Theme.new()
	for type: String in ["Button", "OptionButton"]:
		_theme.set_stylebox("normal", type, box(PANEL, EDGE))
		_theme.set_stylebox("hover", type, box(HOVER, GOLD))
		_theme.set_stylebox("pressed", type, box(BACK, GOLD))
		_theme.set_stylebox("hover_pressed", type, box(HOVER, GOLD))
		_theme.set_stylebox("disabled", type, box(BACK, PANEL))
		var ring := box(Color.TRANSPARENT, GOLD, 3)
		ring.draw_center = false
		_theme.set_stylebox("focus", type, ring)
		for state: String in ["font_color", "font_focus_color"]:
			_theme.set_color(state, type, TEXT)
		for state: String in ["font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
			_theme.set_color(state, type, GOLD_LIGHT)
	_theme.set_stylebox("normal", "LineEdit", box(BACK, EDGE, 2, 6))
	var typing := box(Color.TRANSPARENT, GOLD, 2, 6)
	typing.draw_center = false
	_theme.set_stylebox("focus", "LineEdit", typing)
	_theme.set_color("font_color", "Label", TEXT)
	for part: Array in [["slider", PANEL], ["grabber_area", GOLD_DARK],
			["grabber_area_highlight", GOLD]]:
		var bar := box(part[1], EDGE, 0, 4)
		bar.set_content_margin_all(4)
		_theme.set_stylebox(part[0], "HSlider", bar)
	return _theme
