extends PanelContainer
## Bas de l'écran pendant qu'on regarde un autre combattant : qui, sa vie, son arme et les
## touches. Les survivants restent affichés en haut.

const Controls := preload("res://src/player/controls.gd")
const Rules := preload("res://src/game/rules.gd")
const Language := preload("res://src/text/language.gd")

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const BAR_SIZE := Vector2(320, 22)

var _column: VBoxContainer
var _title: Label
var _bar: ProgressBar
var _health: Label
var _gear: Label
var _keys: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", MenuTheme.panel(Color(MenuTheme.EDGE, 0.7),
			MenuTheme.GAME_PANEL, Vector2(22, 8)))
	_column = VBoxContainer.new()
	_column.add_theme_constant_override("separation", 4)
	add_child(_column)
	_title = _line(28)
	_bar = MenuTheme.bar(MenuTheme.HEALTH, BAR_SIZE)
	_bar.max_value = Rules.MAX_HP
	_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_column.add_child(_bar)
	_health = MenuTheme.label(16)
	_health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_health.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_health.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_bar.add_child(_health)
	_gear = _line(19)
	_keys = _line(16)
	_keys.add_theme_color_override("font_color", MenuTheme.FADED)


func _line(font_size: int) -> Label:
	var label := MenuTheme.label(font_size)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_column.add_child(label)
	return label


## watch : voir MatchClient.watch ; name_text : nom affiché ; restart : R est disponible.
func show_watch(watch: Dictionary, name_text: String, restart: bool) -> void:
	var ally: bool = watch.ally
	_title.text = Language.t("Votre allié se bat encore") if ally \
			else Language.t("Vous regardez : %s") % name_text
	MenuTheme.tint(_title, Rules.ALLY_COLOR if ally else MenuTheme.TEXT)
	_bar.value = watch.hp
	_health.text = Language.t("Vie : %d / %d") % [ceili(watch.hp), roundi(Rules.MAX_HP)]
	var armor: int = watch.armor
	_gear.text = "%s%s — %d %s" % [Language.t(Rules.WEAPONS[watch.weapon].name),
			("" if armor <= 0 else Language.t(" — armure %d") % armor)
			+ ("" if int(watch.get("boots", 0)) <= 0 else Language.t(" — bottes %d") % watch.boots),
			watch.kills,
			Language.t("élimination") if watch.kills == 1
					or (watch.kills == 0 and Language.current == Language.DEFAULT) else Language.t("éliminations")]
	var keys := PackedStringArray()
	if not ally:
		keys.append(Language.t("%s ou %s : changer de combattant") % [Controls.label("attack"),
				Controls.label("block")])
		keys.append(Language.t("%s : mes résultats") % Controls.label("watch"))
	if restart:
		keys.append(Language.t("%s : nouvelle partie") % Controls.label("restart"))
	_keys.text = " — ".join(keys)
	_keys.visible = not keys.is_empty()
