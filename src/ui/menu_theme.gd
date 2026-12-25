extends RefCounted
## Style commun des menus et de l'écran de partie : couleurs et un seul Theme. Coins taillés d'un seul
## coup (facettes nettes), couleurs unies. Police par défaut du moteur, graissée pour le titre.

const KEY_HINTS := "raccourcis" ## groupe des raccourcis clavier écrits sur les boutons, cachés à la manette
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
const WARNING := Color(1.0, 0.62, 0.35)
const GOLD_PANEL := Color(0.24, 0.19, 0.07) ## case mise en avant (choix conseillé, défi accompli)

# Couleurs qui ont un sens propre à l'écran de partie.
const MIST := Color(0.82, 0.70, 1.0)              ## la brume : texte, bord sur la carte
const MIST_VEIL := Color(0.42, 0.25, 0.62, 0.55)  ## ce qu'elle couvre sur la carte
const THEFT := Color(1.0, 0.58, 0.32)             ## vol, crime
const HEALTH := Color(0.35, 0.80, 0.35)
const HEALTH_HURT := Color(0.90, 0.62, 0.15)      ## vie à la moitié ou moins
const HEALTH_LOW := Color(0.85, 0.18, 0.12)       ## au quart ou moins
const STAMINA := Color(0.96, 0.82, 0.18)
const STAMINA_LOW := Color(0.88, 0.50, 0.12)      ## plus assez pour une roulade
const STAMINA_ALARM := Color(0.85, 0.15, 0.1)     ## geste refusé : la barre clignote
const HORSE := Color(0.62, 0.42, 0.22)
const HIDDEN := Color(0.72, 0.92, 0.55)           ## caché des regards
const COOLDOWN := Color(0.55, 0.72, 0.95)         ## arme rangée qui n'est pas prête
const HEALING := Color(0.95, 0.93, 0.85)
const HURT_FLASH := Color(0.8, 0.05, 0.02)
const TRACK := Color(0, 0, 0, 0.6)                ## fond des barres
const OUTLINE := Color(0, 0, 0, 0.85)             ## contour des textes et des repères
const DIM := Color(BACK, 0.66)                    ## l'île assombrie (fin, carte)

# Mêmes mesures sur tous les écrans secondaires.
const TITLE_FONT := 40
const BUTTON_FONT := 24
const BACK_SIZE := Vector2(300, 48) ## bouton « Retour » ou « Fermer »
const HUD_CUT := 8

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


## Bloc posé sur le jeu (écran de partie) : mêmes facettes que les boutons.
static func panel(border := Color(EDGE, 0.7), fill := GAME_PANEL, margin := Vector2(12, 8)) -> StyleBoxFlat:
	var style := box(fill, border, 2, HUD_CUT)
	style.content_margin_left = margin.x
	style.content_margin_right = margin.x
	style.content_margin_top = margin.y
	style.content_margin_bottom = margin.y
	return style


## Un panneau posé sur le jeu, qui ne prend pas la souris.
static func holder(style := panel()) -> PanelContainer:
	var box_node := PanelContainer.new()
	box_node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box_node.add_theme_stylebox_override("panel", style)
	return box_node


## Barre à facettes : fond sombre et remplissage uni (chaque barre a ses deux styles).
static func bar(color: Color, size: Vector2) -> ProgressBar:
	var node := ProgressBar.new()
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	node.show_percentage = false
	node.step = 0.0
	node.custom_minimum_size = size
	for part: Array in [["background", TRACK], ["fill", color]]:
		var style := box(part[1], Color.TRANSPARENT, 0, 4)
		style.set_content_margin_all(0)
		node.add_theme_stylebox_override(part[0], style)
	return node


## Texte de l'écran de partie : contour sombre, lisible même hors d'un panneau.
static func label(font_size: int, color := TEXT, outline := 5) -> Label:
	var node := Label.new()
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	node.add_theme_font_size_override("font_size", font_size)
	node.add_theme_color_override("font_color", color)
	node.add_theme_color_override("font_outline_color", OUTLINE)
	node.add_theme_constant_override("outline_size", outline)
	return node


## Change la couleur d'un texte seulement si elle diffère : sans effet à chaque image.
static func tint(node: Control, color: Color) -> void:
	if node.get_theme_color("font_color") != color:
		node.add_theme_color_override("font_color", color)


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
