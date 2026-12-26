extends VBoxContainer
## Bas droite de l'écran de partie : les deux cases d'arme, les flèches (ou l'air de
## l'instrument en main) et le sac de soins en petites cases « touche, icône, nombre ».

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")
const Rules := preload("res://src/game/rules.gd")
const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const Language := preload("res://src/text/language.gd")

const WIDTH := 400.0
const GAP := 8
const SLOT := Vector2((WIDTH - GAP) / 2.0, 108)
## Sous les emplacements, instrument en main : des lignes courtes, pas plus larges qu'eux.
const SONG_PLAYING := "« %s »\n%s : arrêter"
const SONG_IDLE := "%s : jouer\n(on vous entend de loin)"
const HEADER := "Sac : %d / %d    %s : se soigner"
const DROP := "\n%s + %s à %s : jeter"
const PAD_DROP := "%s tenu + %s, %s ou une touche fléchée : jeter" ## à la manette

var _stowed_total := 0.0 ## plus long délai vu pour l'ensemble rangé
var _slots: Array[Dictionary] = [] ## {panel, key, icon, name, extra, wait}
var _styles := {} ## en main ou non -> StyleBox
var _ammo_icon: Icons.Icon
var _ammo_label: Label
var _warning: Label   ## sans flèche, bouclier au dos
var _bag_label: Label
var _cells := {} ## sorte de soin -> {key, icon, count}
var _drop_label: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size.x = WIDTH
	add_theme_constant_override("separation", 6)
	_styles[true] = MenuTheme.panel(MenuTheme.GOLD, MenuTheme.GAME_PANEL, Vector2(8, 5))
	_styles[false] = MenuTheme.panel(Color(MenuTheme.EDGE, 0.7), MenuTheme.GAME_PANEL, Vector2(8, 5))
	_warning = MenuTheme.label(16, MenuTheme.WARNING)
	_warning.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_warning.add_theme_stylebox_override("normal",
			MenuTheme.panel(Color(MenuTheme.WARNING, 0.7), MenuTheme.GAME_PANEL, Vector2(10, 3)))
	_warning.size_flags_horizontal = Control.SIZE_SHRINK_END
	_warning.visible = false
	add_child(_warning)
	var cards := _row(self, GAP)
	for i in 2:
		_slots.append(_slot(cards))
	var bag := MenuTheme.holder(MenuTheme.panel(Color(MenuTheme.EDGE, 0.7), MenuTheme.GAME_PANEL,
			Vector2(10, 6)))
	add_child(bag)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 4)
	bag.add_child(column)
	var ammo := _row(column, 8)
	_ammo_icon = Icons.Icon.new("arrow", 24.0)
	ammo.add_child(_ammo_icon)
	_ammo_label = MenuTheme.label(19)
	ammo.add_child(_ammo_label)
	_bag_label = MenuTheme.label(15, MenuTheme.FADED)
	column.add_child(_bag_label)
	var row := _row(column, 6)
	for kind: String in Rules.CONSUMABLES:
		_cells[kind] = _cell(row, kind)
	_drop_label = MenuTheme.label(13, Color(MenuTheme.FADED, 0.8), 3)
	column.add_child(_drop_label)


func _row(parent: Control, separation: int) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", separation)
	parent.add_child(row)
	return row


func _slot(parent: Control) -> Dictionary:
	var panel := MenuTheme.holder(_styles[false])
	panel.custom_minimum_size = SLOT
	parent.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 1)
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	panel.add_child(column)
	var top := _row(column, 0)
	var key := MenuTheme.label(16, MenuTheme.FADED)
	key.custom_minimum_size.x = 30
	key.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	top.add_child(key)
	var icon := Icons.Icon.new("", 44.0)
	icon.size_flags_horizontal = Control.SIZE_EXPAND | Control.SIZE_SHRINK_CENTER
	top.add_child(icon)
	var balance := Control.new() # l'icône reste au milieu, malgré le numéro à gauche
	balance.mouse_filter = Control.MOUSE_FILTER_IGNORE
	balance.custom_minimum_size.x = 30
	top.add_child(balance)
	var name_label := _centered(column, 18)
	var extra := _centered(column, 14)
	var wait := MenuTheme.bar(MenuTheme.COOLDOWN, Vector2(0, 5))
	wait.visible = false
	column.add_child(wait)
	return {"panel": panel, "key": key, "icon": icon, "name": name_label, "extra": extra,
			"wait": wait, "active": false}


func _centered(parent: Control, font_size: int) -> Label:
	var label := MenuTheme.label(font_size)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.clip_text = true
	parent.add_child(label)
	return label


func _cell(parent: Control, kind: String) -> Dictionary:
	var panel := MenuTheme.holder(MenuTheme.panel(Color.TRANSPARENT, MenuTheme.PANEL, Vector2(8, 3)))
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(panel)
	var row := _row(panel, 6)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var key := MenuTheme.label(14, MenuTheme.FADED, 3)
	row.add_child(key)
	var icon := Icons.Icon.new(kind, 24.0)
	row.add_child(icon)
	var count := MenuTheme.label(19)
	row.add_child(count)
	return {"key": key, "icon": icon, "count": count}


## Le sac : places prises et touche de soin.
static func bag_header(supplies: Dictionary) -> String:
	return Language.t(HEADER) % [Rules.bag_count(supplies), Rules.BAG_SIZE, Controls.label("heal")]


## La ligne « jeter » : la touche de jet et un chiffre.
static func drop_line() -> String:
	if Controls.pad_active:
		return Language.t(PAD_DROP) % [Controls.label("drop"),
				Controls.pad_name(Pad.BUTTONS.slot1[1]), Controls.pad_name(Pad.BUTTONS.slot2[1])]
	var last := ""
	for kind: String in Rules.CONSUMABLES:
		last = Controls.label(Controls.SUPPLY_PREFIX + kind)
	return Language.t(DROP) % [Controls.label("drop"), Controls.label("slot1"), last]


## Après le nom d'un soin par terre, le sac plein.
static func full_bag_note() -> String:
	var text := " — sac plein (%s + touche fléchée : jeter)" if Controls.pad_active else " — sac plein (%s + chiffre : jeter)"
	return Language.t(text) % Controls.label("drop")


## me : MatchClient.me.
func show_arms(me: Dictionary) -> void:
	var weapons: Array = me.weapons
	var shield: int = me.get("shield", 0)
	var stowed: float = me.get("stowed_cooldown", 0.0)
	_stowed_total = 0.0 if stowed <= 0.0 else maxf(_stowed_total, stowed)
	var shield_shown := shield <= 0
	for i in 2:
		var card := _slots[i]
		var held: String = weapons[i]
		var active: bool = me.slot == i
		var shown := held if held != "" else ("fists" if active else "")
		card.key.text = str(i + 1)
		if Controls.pad_active: # un seul bouton passe de l'une à l'autre
			card.key.text = "" if active else Controls.label("swap")
		card.name.text = Language.t(Rules.WEAPONS[shown].name) if shown != "" else Language.t("vide")
		card.icon.set_icon(shown, MenuTheme.GOLD if active else MenuTheme.TEXT)
		MenuTheme.tint(card.name, MenuTheme.GOLD if active else
				(MenuTheme.TEXT if held != "" else MenuTheme.FADED))
		var extra := ""
		if shield > 0 and shown != "" and Rules.usable_shield(shown, shield) > 0:
			extra = "+ %s" % Language.t(Rules.SHIELD_NAMES[shield])
			shield_shown = true
		var waiting := not active and held != "" and stowed > 0.05
		if waiting: # prend la place du bouclier le temps qu'il faut
			extra = Language.t("prêt dans %s s") % Language.decimal(stowed)
		card.extra.text = extra
		card.extra.visible = extra != ""
		MenuTheme.tint(card.extra, MenuTheme.COOLDOWN if waiting else MenuTheme.TEXT)
		card.wait.visible = waiting
		if waiting:
			card.wait.max_value = _stowed_total
			card.wait.value = _stowed_total - stowed
		if card.active != active:
			card.active = active
			card.panel.add_theme_stylebox_override("panel", _styles[active])
	var current: String = weapons[clampi(me.slot, 0, 1)]
	var instrument := Rules.is_instrument(current) # instrument en main : l'air à la place des flèches
	if instrument:
		_ammo_label.text = Language.t(SONG_PLAYING) % [Language.t(Tunes.TUNES[me.air].name),
				Controls.label("attack")] if me.has("air") else Language.t(SONG_IDLE) % Controls.label("attack")
	elif not Rules.scope(current).is_empty():
		_ammo_label.text = Language.t("%s : regarder") % Controls.label("block")
	else:
		_ammo_label.text = Language.t("Flèches : %d") % me.arrows
	_ammo_icon.set_icon(current if instrument or not Rules.scope(current).is_empty() else "arrow", MenuTheme.TEXT)
	var warnings := PackedStringArray()
	if current != "" and float(Rules.WEAPONS[current].speed) > 0.0 and int(me.arrows) == 0:
		warnings.append(Language.t("Sans flèche : coups de poing !\n").strip_edges())
	if not shield_shown:
		warnings.append(Language.t("%s au dos") % Language.t(Rules.SHIELD_NAMES[shield]))
	_warning.text = "\n".join(warnings)
	_warning.visible = not warnings.is_empty()
	var supplies: Dictionary = me.get("supplies", {})
	_bag_label.text = bag_header(supplies)
	for kind: String in _cells:
		var cell: Dictionary = _cells[kind]
		var count: int = supplies.get(kind, 0)
		cell.key.text = Controls.short_label(Controls.SUPPLY_PREFIX + kind)
		cell.count.text = str(count)
		MenuTheme.tint(cell.count, MenuTheme.TEXT if count > 0 else MenuTheme.FADED)
		cell.icon.set_icon(kind, MenuTheme.TEXT if count > 0 else Color(MenuTheme.FADED, 0.35))
	_drop_label.text = drop_line().strip_edges()
