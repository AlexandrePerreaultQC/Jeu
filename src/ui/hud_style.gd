extends RefCounted
## L'affichage en partie « Discret » : presque pas de cadres, des chiffres nets posés sur le jeu.
## Toutes ses mesures et couleurs sont ici ; les blocs (hud_*.gd, minimap.gd) s'en servent.
## Police : Barlow Condensed (SIL OFL, assets/fonts/), la police du moteur pour le reste.

const MenuTheme := preload("res://src/ui/menu_theme.gd")

const FONT_REGULAR := "res://assets/fonts/barlow-condensed-latin-600-normal.woff2"
const FONT_STRONG := "res://assets/fonts/barlow-condensed-latin-800-normal.woff2"

const ACCENT := Color("6ee1f0")             ## bleu givre (Brume nordique) : case en main, endurance
const PLATE := Color(0.02, 0.04, 0.07, 0.45)  ## fond léger derrière ce qui doit se lire
const PLATE_ACTIVE := Color(0.02, 0.04, 0.07, 0.68)
const KEY_CAP := Color(0.05, 0.08, 0.12, 0.92) ## pastille d'une touche
const SHADE := Color(0, 0, 0, 0.85)           ## contour des textes posés sur le décor
const VEIL := Color(0.03, 0.05, 0.08, 0.34) ## sous le texte posé sur le décor
const BAR_BACK := Color(0, 0, 0, 0.45)
const OUTLINE := 5
const RADIUS := 12
const MARGIN := 28       ## du bord de l'écran

const MAP_SIZE := 224.0      ## diamètre de la mini-carte, en points
const MAP_RANGE := 220.0     ## mètres visibles du centre au bord
const TOP_WIDTH := 300.0     ## bloc des survivants, sous la mini-carte
const GATES_SECONDS := 20.0  ## au début, rappel de l'ouverture du château
const HINT_SECONDS := 12.0   ## « F1 : touches · Échap : menu »
const SLOT := Vector2(150, 108)

static var _fonts := {} ## chemin -> Font
static var _theme: Theme


static func font(strong := false) -> Font:
	var path := FONT_STRONG if strong else FONT_REGULAR
	if not _fonts.has(path):
		var file: FontFile
		if ResourceLoader.exists(path):
			file = load(path)
		else: # sans cache d'import (tests)
			file = FontFile.new()
			file.load_dynamic_font(path)
		file.fallbacks = [ThemeDB.fallback_font]
		_fonts[path] = file
	return _fonts[path]


## Le thème des menus, avec la police de l'affichage.
static func theme() -> Theme:
	if _theme == null:
		_theme = MenuTheme.theme().duplicate()
		_theme.default_font = font()
	return _theme


static func label(font_size: int, color := MenuTheme.TEXT, strong := false) -> Label:
	var node := MenuTheme.label(font_size, color, OUTLINE)
	node.add_theme_color_override("font_outline_color", SHADE)
	node.add_theme_font_override("font", font(strong))
	return node


## Fond arrondi sans bordure ; « under » : un trait de couleur dessous.
static func plate(fill := PLATE, under := Color.TRANSPARENT, margin := Vector2(12, 6)) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(RADIUS)
	if under.a > 0.0:
		style.border_color = under
		style.border_width_bottom = 4
	style.content_margin_left = margin.x
	style.content_margin_right = margin.x
	style.content_margin_top = margin.y
	style.content_margin_bottom = margin.y
	return style


## Le fond d'une touche à presser, écrite seule : une petite pastille sombre au bord clair.
static func key_cap() -> StyleBoxFlat:
	var style := plate(KEY_CAP, Color.TRANSPARENT, Vector2(7, 0))
	style.set_corner_radius_all(6)
	style.set_border_width_all(1)
	style.border_color = Color(MenuTheme.TEXT, 0.45)
	return style


static func bar(color: Color, size: Vector2) -> ProgressBar:
	var node := MenuTheme.bar(color, size)
	(node.get_theme_stylebox("background") as StyleBoxFlat).bg_color = BAR_BACK
	return node
