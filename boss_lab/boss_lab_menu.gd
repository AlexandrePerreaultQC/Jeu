extends CanvasLayer
## Choisir l'équipement puis le boss. Souris, clavier ou manette (pad_menu.gd).

signal fight(config: Dictionary)

const Lab := preload("res://boss_lab/boss_lab_rules.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")

var config := Lab.default_config()
var buttons := {} ## sorte de boss -> Button


func _init() -> void:
	layer = 8
	var back := ColorRect.new()
	back.color = MenuTheme.BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scroll.follow_focus = true
	add_child(scroll)
	var centre := CenterContainer.new()
	centre.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	centre.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.add_child(centre)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	box.custom_minimum_size.x = 640
	centre.add_child(box)
	_title(box, "Essai des boss", 48)
	var armed := Lab.weapons()
	var names := armed.map(func(k: String) -> String: return Rules.WEAPONS[k].name)
	_choice(box, "Arme", "weapon", armed, names)
	_choice(box, "Seconde arme", "spare", armed, names)
	var armors := range(Rules.ARMOR_FACTOR.size())
	_choice(box, "Armure", "armor", armors, armors.map(func(n: int) -> String:
		return "Aucune" if n == 0 else "Niveau %d" % n))
	var shields := range(Rules.SHIELD_NAMES.size())
	_choice(box, "Bouclier", "shield", shields, shields.map(func(n: int) -> String:
		return "Aucun" if n == 0 else Rules.SHIELD_NAMES[n]))
	_title(box, "Combattre", 30)
	for kind in Lab.bosses():
		var name_text: String = Catalog.KINDS[kind].name
		var button := _button(box, name_text.left(1).to_upper() + name_text.substr(1))
		button.pressed.connect(func() -> void:
			config.kind = kind
			fight.emit(config.duplicate()))
		buttons[kind] = button
	_button(box, "Quitter").pressed.connect(func() -> void: get_tree().quit())


func _title(box: Container, text: String, size: int) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", MenuTheme.GOLD)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(label)


func _button(box: Container, text: String) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", 24)
	button.focus_mode = Control.FOCUS_NONE
	box.add_child(button)
	return button


func _choice(box: Container, title: String, key: String, values: Array, names: Array) -> void:
	var row := HBoxContainer.new()
	box.add_child(row)
	var label := Label.new()
	label.text = title
	label.custom_minimum_size.x = 220
	label.add_theme_font_size_override("font_size", 24)
	row.add_child(label)
	var list := OptionButton.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_font_size_override("font_size", 24)
	list.focus_mode = Control.FOCUS_NONE
	for text: String in names:
		list.add_item(text)
	list.select(values.find(config[key]))
	list.item_selected.connect(func(at: int) -> void: config[key] = values[at])
	row.add_child(list)
