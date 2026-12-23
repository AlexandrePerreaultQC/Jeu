extends VBoxContainer
## Choix du mode de jeu, construit depuis Rules.MODES : à la souris, ou avec les touches
## 1, 2… dans l'ordre des modes. Sert à l'écran de départ et à l'écran de fin.

const Rules := preload("res://src/game/rules.gd")

signal chosen(mode: String)

## Secondes sans effet après l'apparition : 1 et 2 servent aussi à changer d'arme, et l'on
## peut mourir en pleine action.
var delay := 0.0
var _shown_at := 0


## font_size : taille des boutons ; « row » : côte à côte plutôt que l'un sous l'autre.
func setup(font_size: int, width: float, row := false) -> void:
	var holder: BoxContainer = HBoxContainer.new() if row else VBoxContainer.new()
	holder.add_theme_constant_override("separation", 16)
	holder.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(holder)
	visibility_changed.connect(_on_shown)
	var number := 1
	for key: String in Rules.MODES:
		var button := Button.new()
		button.text = "%d · %s" % [number, Rules.MODES[key].name]
		button.add_theme_font_size_override("font_size", font_size)
		button.custom_minimum_size = Vector2(width, font_size * 2.2)
		button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		button.focus_mode = Control.FOCUS_NONE # la barre d'espace ne doit rien choisir
		button.pressed.connect(_choose.bind(key))
		holder.add_child(button)
		number += 1


func _on_shown() -> void:
	if is_visible_in_tree():
		_shown_at = Time.get_ticks_msec()


func _choose(key: String) -> void:
	if Time.get_ticks_msec() - _shown_at >= delay * 1000.0:
		chosen.emit(key)


func _unhandled_input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not (event is InputEventKey and event.pressed and not event.echo):
		return
	# Touche physique : sur un clavier AZERTY, la rangée des chiffres n'en écrit pas.
	var number: int = event.physical_keycode - KEY_1
	if number < 0 or number >= Rules.MODES.size():
		number = event.keycode - KEY_KP_1
	if number >= 0 and number < Rules.MODES.size():
		get_viewport().set_input_as_handled()
		_choose(Rules.MODES.keys()[number])
