extends CanvasLayer
## « Une nouvelle version est prête » : mettre à jour, ou plus tard. Le travail se fait dans
## src/update/updater.gd.

const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Updater := preload("res://src/update/updater.gd")

const WIDTH := 640.0
const DOWNLOADING := "Téléchargement…"
const RESTARTING := "Mise à jour : le jeu redémarre…"
const CALM := "Le jeu redémarrera tout seul. Vos réglages et vos records sont gardés."
const ONLINE := "Pour jouer en ligne, tout le monde doit avoir la dernière version. Le jeu redémarrera tout seul."

var _updater: Updater
var _title: Label
var _notes: Label
var _state: Label
var _bar: ProgressBar
var _go: Button
var _later: Button
var _only_leave := false ## le programme sur le disque n'est plus le nôtre : jouer planterait


func _init() -> void:
	layer = 9 # comme les autres écrans du menu
	visible = false


func setup(updater: Updater) -> void:
	_updater = updater
	updater.finished.connect(_on_finished)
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
	_title = _line(page, MenuTheme.TITLE_FONT, MenuTheme.TEXT)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_notes = _line(page, 20, MenuTheme.TEXT)
	_notes.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_bar = MenuTheme.bar(MenuTheme.GOLD, Vector2(WIDTH, 18))
	_bar.max_value = 1.0
	page.add_child(_bar)
	_state = _line(page, 18, MenuTheme.FADED)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	page.add_child(row)
	_go = _button(row, "Mettre à jour", _start)
	_later = _button(row, "Plus tard", close)


func _line(parent: Control, font_size: int, color: Color) -> Label:
	var label := MenuTheme.label(font_size, color, 0)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = WIDTH
	parent.add_child(label)
	return label


func _button(parent: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", 22)
	button.custom_minimum_size = Vector2(235, 48)
	button.pressed.connect(action)
	parent.add_child(button)
	return button


## online : le joueur voulait jouer en ligne, ce qui demande la dernière version.
func open(update: Dictionary, online := false) -> void:
	_title.text = Language.t("Version %s disponible") % update.version
	_notes.text = update.notes
	_notes.visible = update.notes != ""
	_state.text = ONLINE if online else CALM
	_bar.visible = _updater.data_only() # les données se téléchargent d'office
	_go.visible = not _updater.data_only()
	_later.visible = true
	_later.disabled = false
	if _bar.visible:
		_state.text = DOWNLOADING
	visible = true
	(_later if _bar.visible else _go).grab_focus()


## Juste avant le redémarrage.
func restarting(update: Dictionary) -> void:
	_title.text = Language.t("Version %s disponible") % update.version
	_notes.text = update.notes
	_notes.visible = update.notes != ""
	_state.text = RESTARTING
	_bar.visible = false
	_go.visible = false
	_later.visible = false
	_later.disabled = true # ni Échap
	visible = true


## Le programme neuf n'a pas démarré : on reste sur celui-ci, ou on ne peut que quitter.
func failed(problem: String, only_leave := false) -> void:
	_only_leave = only_leave
	_state.text = problem
	_later.text = "Quitter" if only_leave else "Plus tard"
	visible = true
	_go.visible = false
	_later.visible = true
	_later.disabled = false
	_later.grab_focus()


func close() -> void:
	if _only_leave:
		get_tree().quit()
		return
	visible = false


func _start() -> void:
	_go.disabled = true
	_later.disabled = true
	_bar.visible = true
	_state.text = DOWNLOADING
	_updater.install()


func _process(_delta: float) -> void:
	if visible and _bar.visible:
		_bar.value = _updater.progress()


func _on_finished(problem: String) -> void:
	_go.disabled = false
	_later.disabled = false
	_bar.visible = false
	if problem != "":
		_state.text = problem


func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		if not _later.disabled:
			close()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		get_viewport().set_input_as_handled()
