extends VBoxContainer
## Statistiques de l'écran de fin, sur deux colonnes, et records personnels. La liste et les
## formats viennent de stats.gd : rien à changer ici pour une statistique de plus.

const Stats := preload("res://src/game/stats.gd")
const Challenges := preload("res://src/game/challenges.gd")
const Language := preload("res://src/text/language.gd")

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED
const GOLD := MenuTheme.GOLD
const COLUMNS := 2
const COLUMN_WIDTH := 300.0
const FONT := 20
const NAMED := 2 ## défis accomplis nommés, les autres sont seulement comptés

var _panel: PanelContainer
var _values := {} ## clé -> Label
var _news: Label
var _records: Label
var _feats: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	_panel = PanelContainer.new()
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_panel.add_theme_stylebox_override("panel",
			MenuTheme.panel(MenuTheme.EDGE, MenuTheme.PANEL, Vector2(18, 10)))
	add_child(_panel)
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 48)
	_panel.add_child(columns)
	var keys := Stats.shown()
	var rows := ceili(float(keys.size()) / COLUMNS)
	var grid: GridContainer
	for i in keys.size():
		if i % rows == 0:
			grid = GridContainer.new()
			grid.columns = 2
			grid.custom_minimum_size.x = COLUMN_WIDTH
			columns.add_child(grid)
		var label := _label(FONT, FADED)
		label.text = Stats.STATS[keys[i]].label
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(label)
		var value := _label(FONT, TEXT)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		grid.add_child(value)
		_values[keys[i]] = value
	_news = _label(26, GOLD)
	_news.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_news)
	_feats = _label(24, GOLD)
	_feats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_feats)
	_records = _label(17, FADED)
	_records.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_records)


func _label(font_size: int, color: Color) -> Label:
	return MenuTheme.label(font_size, color, 4)


## stats : voir Stats.report ({} : rien reçu) ; records : texte ; news : records battus ;
## done : clés des défis accomplis pendant cette partie.
func fill(stats: Dictionary, records: String, news: PackedStringArray, done: Array = []) -> void:
	_feats.text = challenge_line(done)
	_feats.visible = not done.is_empty()
	_panel.visible = not stats.is_empty()
	for key: String in _values:
		_values[key].text = Stats.text(key, float(stats.get(key, 0.0)))
	_news.text = Language.t("Nouveau record : %s !") % Language.t(" et ").join(PackedStringArray(
			Array(news).map(func(n: String) -> String: return Language.t(n))))
	_news.visible = not news.is_empty()
	_records.text = records
	_records.visible = records != ""


static func challenge_line(done: Array) -> String:
	if done.is_empty():
		return ""
	var names := PackedStringArray()
	for key: String in done.slice(0, NAMED):
		names.append(Language.t(Challenges.LIST[key].title))
	var line := (Language.t("Défis accomplis : %s") if done.size() > 1
			else Language.t("Défi accompli : %s")) % ", ".join(names)
	if done.size() > NAMED:
		line += (Language.t(" et %d autres") if done.size() > NAMED + 1
				else Language.t(" et %d autre")) % (done.size() - NAMED)
	return line
