extends VBoxContainer
## Choix du mode de jeu, construit depuis Rules.MODES : à la souris, ou avec les touches
## 1, 2… dans l'ordre des modes, puis des choix ajoutés (« extras »). Sert à l'écran de
## départ, à l'écran de fin et à la fin de l'entraînement.

const Rules := preload("res://src/game/rules.gd")
const Language := preload("res://src/text/language.gd")

signal chosen(mode: String)

## Secondes sans effet après l'apparition : 1 et 2 servent aussi à changer d'arme, et l'on
## peut mourir en pleine action.
var delay := 0.0
var buttons := {} ## clé -> Button, dans l'ordre des touches
var _shown_at := 0


## font_size : taille des boutons ; « row » : côte à côte plutôt que l'un sous l'autre.
## « extras » : des [clé, nom] ajoutés après les modes (l'entraînement).
func setup(font_size: int, width: float, row := false, extras: Array = []) -> void:
	var holder: BoxContainer = HBoxContainer.new() if row else VBoxContainer.new()
	holder.add_theme_constant_override("separation", 16)
	holder.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(holder)
	visibility_changed.connect(_on_shown)
	# Les modes « compacts » viennent en dernier, côte à côte : les touches gardent 1, 2
	# pour les premiers modes et la suivante pour les choix ajoutés.
	var choices: Array = []
	var compact: Array = []
	for key: String in Rules.MODES:
		if Rules.MODES[key].get("compact", false):
			compact.append([key, Rules.MODES[key].short])
		else:
			choices.append([key, Rules.MODES[key].name])
	for choice: Array in choices + extras:
		_add(holder, choice, font_size, width)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 8)
	line.alignment = BoxContainer.ALIGNMENT_CENTER
	line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN if not row else Control.SIZE_SHRINK_CENTER
	holder.add_child(line)
	var each := 130.0 if row else (width - 8.0 * (compact.size() - 1)) / compact.size()
	for choice: Array in compact:
		_add(line, choice, font_size if row else font_size - 4, each)


func _add(holder: BoxContainer, choice: Array, font_size: int, width: float) -> void:
	var button := Button.new()
	button.text = "%d · %s" % [buttons.size() + 1, Language.t(choice[1])]
	button.add_theme_font_size_override("font_size", font_size)
	button.custom_minimum_size = Vector2(width, font_size * 2.2)
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.focus_mode = Control.FOCUS_NONE # la barre d'espace ne doit rien choisir
	button.pressed.connect(_choose.bind(choice[0]))
	holder.add_child(button)
	buttons[choice[0]] = button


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
	if number < 0 or number >= buttons.size():
		number = event.keycode - KEY_KP_1
	if number >= 0 and number < buttons.size():
		get_viewport().set_input_as_handled()
		_choose(buttons.keys()[number])
