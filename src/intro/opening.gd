extends CanvasLayer
## La vidéo d'intro au lancement du jeu : un film tourné d'avance (tools/filmer_intro.sh), qui
## démarre donc tout de suite. La musique, la phrase et le titre sont posés par-dessus : ils
## suivent les réglages et la langue du joueur. finished : terminée ou passée.
## Aussi le réglage « au démarrage : oui / non », gardé dans user://.

signal finished

const Film := preload("res://src/intro/film.gd")
const Titles := preload("res://src/intro/titles.gd")
const Language := preload("res://src/text/language.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")

const PATH := "user://intro.json"
const MAX_BYTES := 256
const SKIP_ARGUMENT := "--sans-intro" ## ligne de commande : droit à l'écran de départ
const VOLUME := -2.0 ## dB de la musique, avant le réglage du joueur
const RATIO := 16.0 / 9.0
const BACK := Color.BLACK

var _video := VideoStreamPlayer.new()
var _music := AudioStreamPlayer.new()
var _titles := Titles.new()
var _over := false

static var shown := false ## une fois par lancement : changer de langue recharge la scène


static func enabled(path := PATH) -> bool:
	return LocalFile.read(path, MAX_BYTES).get("play") != false


static func set_enabled(play: bool, path := PATH) -> void:
	LocalFile.write(path, {"play": play})


static func label(play: bool) -> String:
	return Language.t("Vidéo d'intro au démarrage : ") + Language.t("oui" if play else "non")


func _init() -> void:
	layer = 30
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE # un clic passe la vidéo
	add_child(back)
	var frame := AspectRatioContainer.new() # écran plus large ou plus haut : bandes noires
	frame.ratio = RATIO
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(frame)
	_video.expand = true
	_video.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_video.bus = SoundSettings.EFFECTS
	frame.add_child(_video)
	add_child(_titles)
	add_child(_music)


func _ready() -> void:
	shown = true
	_video.stream = load(Film.REEL)
	_video.finished.connect(_finish)
	_music.stream = load(Film.MUSIC)
	_music.volume_db = VOLUME
	_music.bus = SoundSettings.MUSIC
	_video.play()
	if not _video.is_playing(): # film absent ou illisible : le jeu continue sans lui
		_finish.call_deferred()
		return
	_music.play()


func _process(_delta: float) -> void:
	var now := Film.at(_video.stream_position)
	_titles.pose(now[0], now[1])


func _unhandled_input(event: InputEvent) -> void:
	if not _over and Titles.skips(event):
		get_viewport().set_input_as_handled()
		_finish()


func _finish() -> void:
	if _over:
		return
	_over = true
	finished.emit()
	queue_free()
