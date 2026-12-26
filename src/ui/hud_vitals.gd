extends PanelContainer
## Bas gauche de l'écran de partie, sans cadre : armure, bouclier, bottes et discrétion en une
## rangée d'icônes, puis la monture, la vie en gros chiffre et deux barres fines. hud.gd lit stealth_label et stamina_bar.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")
const Style := preload("res://src/ui/hud_style.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Language := preload("res://src/text/language.gd")

const WIDTH := 420.0
const ICON := 24.0
const TIRED_SECONDS := 0.8

var stealth_label: Label
var stamina_bar: ProgressBar

var _armor: Array   ## [Icon, Label]
var _shield: Array
var _boots: Array
var _eye: Icons.Icon
var _horse_row: HBoxContainer
var _horse_bar: ProgressBar
var _horse_label: Label
var _health_bar: ProgressBar
var _health_label: Label
var _stamina_label: Label
var _tired := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", StyleBoxEmpty.new()) # posé sur le jeu, sans cadre
	custom_minimum_size.x = WIDTH
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 5)
	add_child(column)

	var gear := _row(column, 14)
	_armor = _chip(gear, "armor")
	_shield = _chip(gear, "shield")
	_boots = _chip(gear, "boots")
	var sight := _row(gear, 6)
	sight.size_flags_horizontal = Control.SIZE_EXPAND | Control.SIZE_SHRINK_END
	_eye = Icons.Icon.new("eye_open", ICON)
	sight.add_child(_eye)
	stealth_label = Style.label(19)
	sight.add_child(stealth_label)

	_stamina_label = Style.label(17, MenuTheme.WARNING)
	_stamina_label.visible = false
	column.add_child(_stamina_label)

	_horse_row = _row(column, 8)
	_horse_row.add_child(Icons.Icon.new("horse", ICON, MenuTheme.HORSE.lightened(0.35)))
	_horse_bar = _bar_in(_horse_row, MenuTheme.HORSE, 18)
	_horse_label = _inside(_horse_bar, 16)
	_horse_row.visible = false

	var life := _row(column, 12)
	_health_label = Style.label(48, MenuTheme.TEXT, true)
	_health_label.custom_minimum_size.x = 70
	_health_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	life.add_child(_health_label)
	var bars := VBoxContainer.new()
	bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bars.add_theme_constant_override("separation", 6)
	bars.alignment = BoxContainer.ALIGNMENT_CENTER
	bars.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	life.add_child(bars)
	_health_bar = _bar_in(bars, MenuTheme.TEXT, 13)
	_health_bar.max_value = Rules.MAX_HP
	stamina_bar = _bar_in(bars, Style.ACCENT, 7)
	stamina_bar.max_value = Rules.MAX_STAMINA


func _row(parent: Control, separation: int) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", separation)
	parent.add_child(row)
	return row


func _chip(parent: Control, icon: String) -> Array:
	var row := _row(parent, 4)
	var image := Icons.Icon.new(icon, ICON - 2.0)
	row.add_child(image)
	var text := Style.label(18)
	row.add_child(text)
	return [image, text]


func _bar_in(parent: Control, color: Color, height: float) -> ProgressBar:
	var bar := Style.bar(color, Vector2(0, height))
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	parent.add_child(bar)
	return bar


func _inside(bar: ProgressBar, font_size: int) -> Label:
	var label := Style.label(font_size)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bar.add_child(label)
	return label


## Grisée avec un tiret quand on n'a rien.
func _set_chip(chip: Array, icon: String, text: String) -> void:
	var owned := text != ""
	(chip[0] as Icons.Icon).set_icon(icon, MenuTheme.TEXT if owned else Color(MenuTheme.FADED, 0.35))
	(chip[1] as Label).text = text if owned else "—"
	MenuTheme.tint(chip[1], MenuTheme.TEXT if owned else Color(MenuTheme.FADED, 0.6))


## me : MatchClient.me.
func show_gear(me: Dictionary) -> void:
	var hp: float = me.hp
	_health_bar.value = hp
	_health_label.text = str(ceili(hp))
	MenuTheme.tint(_health_label, MenuTheme.TEXT if hp > 25.0 else MenuTheme.DANGER)
	_fill(_health_bar, MenuTheme.TEXT if hp > 50.0
			else (MenuTheme.HEALTH_HURT if hp > 25.0 else MenuTheme.HEALTH_LOW))
	var armor: int = me.armor
	_set_chip(_armor, "armor", "" if armor <= 0 else "%d · -%d %%" % [armor,
			roundi((1.0 - Rules.ARMOR_FACTOR[clampi(armor, 0, 3)]) * 100.0)])
	var shield: int = me.get("shield", 0)
	_set_chip(_shield, "shield", "" if shield <= 0 else str(shield))
	var boots: int = me.get("boots", 0)
	_set_chip(_boots, "boots", "" if boots <= 0 else "%d · +%d %%" % [boots,
			roundi((Rules.boot_pace(boots) - 1.0) * 100.0)])


## « Caché » ou « Visible », comme le serveur en juge.
func show_stealth(me: Dictionary) -> void:
	var hidden: bool = me.get("hidden", false)
	var text := Language.t("Caché") if hidden else Language.t("Visible")
	if me.get("crouched", false):
		text += Language.t(" · accroupi")
	stealth_label.text = text
	var color := MenuTheme.HIDDEN if hidden else MenuTheme.TEXT
	MenuTheme.tint(stealth_label, color)
	_eye.set_icon("eye_closed" if hidden else "eye_open", color)


## Jaune, orange quand une roulade n'est plus possible, clignotante après un geste refusé.
func show_stamina(delta: float, me: Dictionary) -> void:
	var value: float = me.get("stamina", Rules.MAX_STAMINA)
	stamina_bar.value = value
	_tired = maxf(_tired - delta, 0.0)
	var fill := Style.ACCENT if value >= Rules.ROLL_COST else MenuTheme.STAMINA_LOW
	var back := Style.BAR_BACK
	if _tired > 0.0 and int(_tired * 10.0) % 2 == 1:
		fill = Color.WHITE
		back = MenuTheme.STAMINA_ALARM
	_fill(stamina_bar, fill)
	_fill(stamina_bar, back, "background")
	_stamina_label.text = Language.t("Trop fatigué !") if _tired > 0.0 else ""
	_stamina_label.visible = _tired > 0.0


func tired() -> void:
	_tired = TIRED_SECONDS


func show_mount(me: Dictionary) -> void:
	var kind: String = me.get("mount", "")
	_horse_row.visible = kind != ""
	if kind == "":
		return
	var full: float = Catalog.KINDS[kind].hp
	_horse_bar.max_value = full
	_horse_bar.value = me.mount_hp
	_horse_label.text = Language.t("%s : %d / %d") % [Catalog.title(kind), ceili(me.mount_hp), roundi(full)]


func _fill(bar: ProgressBar, color: Color, part := "fill") -> void:
	var style := bar.get_theme_stylebox(part) as StyleBoxFlat
	if style.bg_color != color:
		style.bg_color = color
