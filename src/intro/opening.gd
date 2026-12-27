extends CanvasLayer
## La vidéo d'intro au lancement du jeu : prépare l'île du tournage derrière un écran noir,
## joue intro.gd, puis dit finished (terminée ou passée). On peut passer dès l'attente.
## Aussi le réglage « au démarrage : oui / non », gardé dans user://.

signal finished

const Film := preload("res://src/intro/film.gd")
const Intro := preload("res://src/intro/intro.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Language := preload("res://src/text/language.gd")
const Library := preload("res://src/audio/sound_library.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")

const PATH := "user://intro.json"
const MAX_BYTES := 256
const SKIP_ARGUMENT := "--sans-intro" ## ligne de commande : droit à l'écran de départ
const SETTLE := 3 ## images : un temps d'arrêt compté dans la vidéo la décalerait de sa musique
const BACK := Color(0.02, 0.03, 0.05)

var _display: Dictionary
var _library: Library
var _intro: Intro
var _thread := Thread.new()
var _stop := []      ## non vide : la génération s'interrompt
var _rehearsed := -1 ## dernier plan montré une fois derrière l'écran noir
var _over := false


static func enabled(path := PATH) -> bool:
	return LocalFile.read(path, MAX_BYTES).get("play") != false


static func set_enabled(play: bool, path := PATH) -> void:
	LocalFile.write(path, {"play": play})


static func label(play: bool) -> String:
	return Language.t("Vidéo d'intro au démarrage : ") + Language.t("oui" if play else "non")


## display : DisplaySettings.resolve(…) ; library : les sons du jeu.
func setup(display: Dictionary, library: Library) -> void:
	_display = display
	_library = library


func _ready() -> void:
	layer = 30 # au-dessus de la vidéo, le temps de la préparer
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var wait := MenuTheme.label(26, MenuTheme.FADED)
	wait.text = "La vidéo se prépare…"
	wait.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	wait.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	wait.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(wait)
	add_child(Intro.skip_label())
	_thread.start(func() -> RefCounted: return IslandGenerator.generate(Film.ISLAND, {}, _stop))


func _process(_delta: float) -> void:
	if _thread.is_started():
		if _thread.is_alive():
			return
		var data: RefCounted = _thread.wait_to_finish()
		if not _over:
			_intro = Intro.new()
			_intro.finished.connect(_finish)
			get_parent().add_child(_intro)
			_intro.prepare(data, _display, _library)
	if _over:
		queue_free()
	elif visible: # chaque plan une fois, caché : les modèles sont chargés avant la musique
		_rehearsed += 1
		if _rehearsed < Film.SHOTS.size():
			_intro.rehearse(_rehearsed)
		elif _rehearsed >= Film.SHOTS.size() + SETTLE:
			visible = false
			_intro.begin()


func _unhandled_input(event: InputEvent) -> void:
	if visible and not _over and Intro.skips(event):
		get_viewport().set_input_as_handled()
		_finish()


## Le fil de génération finit seul, caché : l'écran de départ ne l'attend pas.
func _finish() -> void:
	if _over:
		return
	_over = true
	_stop.append(true)
	visible = false
	if _intro != null:
		_intro.queue_free()
	finished.emit()


func _exit_tree() -> void:
	_stop.append(true)
	if _thread.is_started():
		_thread.wait_to_finish()
