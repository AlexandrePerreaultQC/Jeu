extends SceneTree
## L'écran de départ vu par un nouvel arrivant : le nom demandé avant de jouer avec des amis, un mot sous chaque
## choix, et tout tient à l'écran.
## godot --headless --path . -s tests/menu_test.gd

const MainMenu := preload("res://src/ui/main_menu.gd")
const PadKeyboard := preload("res://src/ui/pad_keyboard.gd")
const Language := preload("res://src/text/language.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SCREEN := Vector2i(1280, 720) ## la plus petite taille prévue

var _errors := ErrorCounter.new()
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _check(ok: bool, message: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _run() -> void:
	var screen := SubViewport.new()
	screen.size = SCREEN
	root.add_child(screen)
	await process_frame
	for language: String in Language.LANGUAGES:
		Language.apply(language)
		await _friends(screen, "")
		await _friends(screen, "Zoé")
	await _pad(screen)
	print("RÉSUMÉ menu : %d échec(s), %d erreur(s)" % [_failures, _errors.count])
	quit(1 if _failures > 0 or _errors.count > 0 else 0)


func _friends(screen: SubViewport, known: String) -> void:
	var kept := [known]
	var went := [0]
	var note := "Le plus simple : rien à régler. Entre amis, l'un crée un groupe et donne son code."
	var menu := MainMenu.new()
	screen.add_child(menu)
	var go := func() -> void: went[0] += 1
	menu.setup([], [["Trouver une partie", "", go, note], ["Héberger en réseau", "H", go, note],
			["Rejoindre une partie", "N", go, note]], [])
	menu.ask_name(known, func(name: String) -> void: kept[0] = name)
	menu.show_page("friends")
	for k in 3:
		await process_frame
	var page: VBoxContainer = menu._pages.friends
	var field: LineEdit = page.find_children("*", "LineEdit", true, false)[0]
	_check(field.text == known, "nom déjà connu non repris : « %s »" % field.text)
	_check(field.has_focus() == (known == ""), "le champ du nom est choisi d'abord seulement s'il est vide")
	if not field.has_focus():
		field.grab_focus()
	field.edit()
	field.clear()
	await _type(screen, KEY_N, "n")
	menu._go.friends.mouse_entered.emit() # la souris effleure un bouton pendant la saisie
	await _type(screen, KEY_H, "h")
	_check(field.text == "nh" and kept[0] == "nh", "saisie interrompue : « %s », gardé « %s »" % [field.text, kept[0]])
	_check(went[0] == 0, "un raccourci est parti pendant la saisie")
	await _type(screen, KEY_ESCAPE if known == "" else KEY_ENTER, "")
	var chosen := screen.gui_get_focus_owner() as Button
	_check(chosen != null and chosen.text == "Trouver une partie", "Entrée ou Échap mène au premier choix")
	menu._go.friends.release_focus()
	menu._go.friends.mouse_entered.emit()
	_check(menu._go.friends.has_focus(), "hors saisie, le survol choisit")
	var notes := page.get_children().filter(func(n: Node) -> bool: return n is Label and n.text == note)
	_check(notes.size() == 3, "un mot sous chaque choix : %d" % notes.size())
	for node: Node in page.get_children():
		var box := (node as Control).get_global_rect()
		_check(Rect2(Vector2.ZERO, SCREEN).encloses(box), "%s hors de l'écran : %s" % [node, box])
	menu.free()


## À la manette, « Effacer » part de la fin du nom déjà écrit.
func _pad(screen: SubViewport) -> void:
	var field := LineEdit.new()
	field.text = "Zoé"
	var keyboard := PadKeyboard.new()
	screen.add_child(field)
	screen.add_child(keyboard)
	await process_frame
	keyboard.open(field)
	keyboard.erase()
	keyboard.write("a")
	_check(field.text == "Zoa", "clavier à l'écran : « %s »" % field.text)
	keyboard.free()
	field.free()


func _type(screen: SubViewport, key: Key, letter: String) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.unicode = letter.unicode_at(0) if down and letter != "" else 0
		event.pressed = down
		screen.push_input(event)
	for k in 3:
		await process_frame
