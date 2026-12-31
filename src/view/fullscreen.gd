extends Node
## Plein écran, choisi dans les options ou avec F11 (Alt+Entrée aussi), partout : menus et partie.
## Le choix reste dans display.json, à côté de la qualité (display_settings.gd). Sorti du plein écran, le jeu
## retrouve sa fenêtre comme elle était, agrandie ou non.

signal changed

const DisplaySettings := preload("res://src/view/display_settings.gd")
const LocalFile := preload("res://src/game/local_file.gd")

const KEY := KEY_F11
const LABEL := "F11"
const SAVED := "fullscreen"                          ## clé de display.json
const ON_SCREEN := DisplayServer.WINDOW_MODE_FULLSCREEN ## sans changer la résolution : Alt+Tab reste vif
const WINDOWED := DisplayServer.WINDOW_MODE_MAXIMIZED   ## s'il n'y a pas de fenêtre à retrouver

var on := false
var keeps := false                                   ## garder le choix (pas les outils ni les tests)
var path := DisplaySettings.PATH
var _before := WINDOWED


func _init() -> void:
	name = "Plein_ecran"
	process_mode = Node.PROCESS_MODE_ALWAYS


## Au lancement : le choix gardé.
func restore() -> void:
	keeps = true
	if load_choice(path):
		_show(true)


func toggle() -> void:
	_show(not on)
	if keeps:
		var data := LocalFile.read(path, DisplaySettings.MAX_BYTES)
		data[SAVED] = on
		LocalFile.write(path, data)


static func load_choice(from := DisplaySettings.PATH) -> bool:
	var value: Variant = LocalFile.read(from, DisplaySettings.MAX_BYTES).get(SAVED)
	return value if typeof(value) == TYPE_BOOL else false


func _show(full: bool) -> void:
	on = full
	if full:
		_before = DisplayServer.window_get_mode()
	DisplayServer.window_set_mode(ON_SCREEN if full else _before)
	changed.emit()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and _is_mine(event):
		toggle()
		get_viewport().set_input_as_handled()


static func _is_mine(event: InputEventKey) -> bool:
	return event.keycode == KEY or event.alt_pressed and event.keycode == KEY_ENTER
