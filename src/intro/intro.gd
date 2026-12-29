extends CanvasLayer
## La vidéo d'intro, jouée en direct avec les modèles du jeu : c'est elle que l'on filme
## (tools/filmer_intro.sh). Au lancement, le jeu passe ce film (opening.gd), prêt tout de suite.
## Le scénario est dans film.gd, le plateau dans stage.gd. Échap, Entrée, Espace ou un clic
## la passe. finished : terminée ou passée.

signal finished

const Film := preload("res://src/intro/film.gd")
const Stage := preload("res://src/intro/stage.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Titles := preload("res://src/intro/titles.gd")
const Noises := preload("res://src/intro/noises.gd")
const Library := preload("res://src/audio/sound_library.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")
const Paint := preload("res://shaders/cartoon.gdshader")

const VOLUME := -2.0 ## dB, avant le réglage « Musique » du joueur

var stage := Stage.new()
var _paint := ShaderMaterial.new()
var _titles := Titles.new()
var _music := AudioStreamPlayer.new()
var _noises: Noises ## null : la musique seule
var _shot := -1
var _t := 0.0
var _playing := false


func _init() -> void:
	layer = 20
	_paint.shader = Paint
	var canvas := ColorRect.new()
	canvas.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	canvas.material = _paint
	add_child(canvas)
	add_child(_titles)
	add_child(_music)
	add_child(stage)


## Sans textes ni titre : pour filmer (tools/film_intro.gd).
func bare() -> void:
	_titles.visible = false


func play(data: IslandData, display: Dictionary, library: Library = null) -> void:
	prepare(data, display, library)
	begin()


## display : DisplaySettings.resolve(…) ; data : Film.ISLAND, déjà générée ; library : les
## sons fabriqués du jeu, pour les bruitages. Long : le plateau se construit d'un coup.
func prepare(data: IslandData, display: Dictionary, library: Library = null) -> void:
	stage.setup(data, display)
	if library != null:
		_noises = Noises.new()
		add_child(_noises)
		_noises.setup(library)
		stage.noise.connect(_noises.hear)
	_music.stream = load(Film.MUSIC)
	_music.volume_db = VOLUME
	_music.bus = SoundSettings.MUSIC


## Montre un plan sans le jouer : ce qu'il charge ne fera plus d'accroc.
func rehearse(shot: int) -> void:
	stage.start(Film.SHOTS[shot], true)


func begin() -> void:
	_music.play()
	_playing = true
	_next()


func _process(delta: float) -> void:
	if _playing:
		advance(delta)


func advance(delta: float) -> void:
	_t += delta
	var over := _t - float(Film.SHOTS[_shot].seconds)
	if over >= 0.0: # le reste passe au plan suivant, pour rester calé sur la musique
		_next()
		if not _playing:
			return
		_t = over
		delta = over
	stage.advance(delta)
	if _noises != null:
		_noises.advance(delta, stage.camera.global_position)
	_dress()


func _unhandled_input(event: InputEvent) -> void:
	if _playing and Titles.skips(event):
		get_viewport().set_input_as_handled()
		stop()


func stop() -> void:
	_playing = false
	_music.stop()
	if _noises != null:
		_noises.stop()
	finished.emit()


func _next() -> void:
	_shot += 1
	_t = 0.0
	if _shot >= Film.SHOTS.size():
		stop()
		return
	var shot: Dictionary = Film.SHOTS[_shot]
	if _noises != null:
		_noises.start(shot)
	stage.start(shot)
	_dress()


## Ce qui se pose sur l'image : iris, phrase et titre.
func _dress() -> void:
	var shot: Dictionary = Film.SHOTS[_shot]
	var left := float(shot.seconds) - _t
	var iris := 1.0
	if shot.get("iris", false):
		iris = smoothstep(0.0, 1.0, minf(_t, left) / Film.IRIS_SECONDS)
	_paint.set_shader_parameter("iris", iris)
	_titles.pose(shot, _t)
