extends CanvasLayer
## Écran « Signaler un bogue » : une description, puis un fichier (src/report/bug_report.gd).
## Le joueur relit le rapport entier, puis l'envoie d'un bouton (src/report/bug_sender.gd) ; sans
## adresse de relais, il transmet le fichier lui-même. Échap pour fermer.

const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const BugReport := preload("res://src/report/bug_report.gd")
const BugSender := preload("res://src/report/bug_sender.gd")

const BUTTON_TEXT := "Signaler un bogue"
const INTRO := "Que s'est-il passé ? Que faisiez-vous juste avant ?"
const CRASHED := "Le jeu s'est arrêté sans prévenir la dernière fois. Un rapport aiderait à corriger le problème."
const PRIVACY := "Rien n'est envoyé : le jeu écrit un fichier texte, à transmettre vous-même. Il contient votre description, la version, votre matériel et les derniers messages du jeu."
const PRIVACY_SEND := "Vous relirez le rapport avant de l'envoyer. Il contient votre description, la version, votre matériel et les derniers messages du jeu, sans votre nom ni votre adresse Internet."
const REVIEW := "Voici tout ce qui sera envoyé :"
const SENT := "Merci ! Le rapport est bien arrivé."
const WIDTH := 760.0

## Rend ce qu'il faut écrire en plus du matériel (main.gd).
var facts := Callable()
var folder := BugReport.FOLDER

var _intro: Label
var _words: TextEdit
var _review: TextEdit ## le rapport tel qu'il partira
var _create: Button
var _send: Button
var sender := BugSender.new()
var _done: Label
var _open: Button
var _written := ""


func _init() -> void:
	layer = 9 # comme les autres écrans du menu
	visible = false


func _ready() -> void:
	add_child(sender)
	sender.finished.connect(_on_sent)
	var back := ColorRect.new()
	back.color = MenuTheme.VEIL
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.theme = MenuTheme.theme()
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	var page := VBoxContainer.new()
	page.add_theme_constant_override("separation", 18)
	centre.add_child(MenuTheme.frame(page))
	var title := _line(page, MenuTheme.TITLE_FONT, MenuTheme.TEXT)
	title.text = BUTTON_TEXT
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_intro = _line(page, 22, MenuTheme.TEXT)
	_words = _area(page, 190, 20)
	_review = _area(page, 330, 15)
	_review.editable = false
	_line(page, 17, MenuTheme.FADED).text = PRIVACY_SEND if sender.usable() else PRIVACY
	_done = _line(page, 19, MenuTheme.DONE)
	_done.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	page.add_child(row)
	_create = _button(row, "Créer le rapport", create)
	_send = _button(row, "Envoyer", send)
	_open = _button(row, "Ouvrir le dossier", func() -> void:
		OS.shell_show_in_file_manager(ProjectSettings.globalize_path(_written)))
	_button(row, "Retour", close)


func _line(parent: Control, font_size: int, color: Color) -> Label:
	var label := MenuTheme.label(font_size, color, 0)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = WIDTH
	parent.add_child(label)
	return label


func _area(parent: Control, height: float, font_size: int) -> TextEdit:
	var area := TextEdit.new()
	area.custom_minimum_size = Vector2(WIDTH, height)
	area.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	area.add_theme_font_size_override("font_size", font_size)
	parent.add_child(area)
	return area


func _button(parent: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", 22)
	button.custom_minimum_size = Vector2(235, 48)
	button.pressed.connect(action)
	parent.add_child(button)
	return button


func open(crashed := false) -> void:
	_intro.text = CRASHED if crashed else INTRO
	_written = ""
	_done.text = ""
	_open.disabled = true
	_show_step(false)
	visible = true
	_words.grab_focus()


## Avant : écrire. Après : relire et envoyer.
func _show_step(reviewing: bool) -> void:
	_words.visible = not reviewing
	_create.visible = not reviewing
	_review.visible = reviewing
	_send.visible = reviewing
	_send.disabled = false


func close() -> void:
	visible = false


func create() -> void:
	var all := BugReport.machine_facts()
	if facts.is_valid():
		all.merge(facts.call())
	_written = BugReport.write(_words.text, all, folder)
	_open.disabled = _written == ""
	_done.text = Language.t("Impossible d'écrire le rapport") if _written == "" \
			else Language.t("Rapport écrit : %s") % _written.get_file()
	if _written == "":
		return
	_words.text = ""
	if sender.usable():
		_intro.text = REVIEW
		_review.text = FileAccess.get_file_as_string(_written)
		_done.text = ""
		_show_step(true)


func send() -> void:
	_send.disabled = true
	_done.text = Language.t("Envoi…")
	sender.send(_review.text)


func _on_sent(problem: String) -> void:
	_done.text = Language.t(SENT if problem == "" else problem)
	_send.disabled = problem == "" # reçu : pas deux fois


## Ouvert, l'écran garde les touches pour lui (on y écrit).
func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		get_viewport().set_input_as_handled()
