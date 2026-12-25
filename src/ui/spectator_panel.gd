extends VBoxContainer
## Bas de l'écran pendant qu'on regarde un autre combattant : qui, sa vie, son arme et les
## touches. Les survivants restent affichés en haut.

const Controls := preload("res://src/player/controls.gd")
const Rules := preload("res://src/game/rules.gd")
const Language := preload("res://src/text/language.gd")

const TEXT := Color(0.96, 0.95, 0.90)
const BAR_SIZE := Vector2(320, 22)

var _title: Label
var _bar: ProgressBar
var _health: Label
var _gear: Label
var _keys: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	_title = _line(34)
	_bar = ProgressBar.new()
	_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bar.show_percentage = false
	_bar.max_value = Rules.MAX_HP
	_bar.custom_minimum_size = BAR_SIZE
	_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	for part: Array in [["background", Color(0, 0, 0, 0.6)], ["fill", Color(0.35, 0.80, 0.35)]]:
		var style := StyleBoxFlat.new()
		style.bg_color = part[1]
		_bar.add_theme_stylebox_override(part[0], style)
	add_child(_bar)
	_health = Label.new()
	_health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_health.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_health.add_theme_font_size_override("font_size", 16)
	_health.add_theme_color_override("font_outline_color", Color.BLACK)
	_health.add_theme_constant_override("outline_size", 5)
	_health.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_bar.add_child(_health)
	_gear = _line(20)
	_keys = _line(18)


func _line(font_size: int) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", TEXT)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("outline_size", 6)
	add_child(label)
	return label


## watch : voir MatchClient.watch ; name_text : nom affiché ; restart : R est disponible.
func show_watch(watch: Dictionary, name_text: String, restart: bool) -> void:
	var ally: bool = watch.ally
	_title.text = Language.t("Votre allié se bat encore") if ally \
			else Language.t("Vous regardez : %s") % name_text
	_title.add_theme_color_override("font_color", Rules.ALLY_COLOR if ally else TEXT)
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
