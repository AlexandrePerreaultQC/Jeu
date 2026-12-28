extends CanvasLayer
## La vidéo d'intro, jouée en direct avec les modèles du jeu : elle suit donc leurs progrès.
## Le scénario est dans film.gd, le plateau dans stage.gd. Échap, Entrée, Espace ou un clic
## la passe. finished : terminée ou passée.

signal finished

const Film := preload("res://src/intro/film.gd")
const Stage := preload("res://src/intro/stage.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const MainMenu := preload("res://src/ui/main_menu.gd")
const Noises := preload("res://src/intro/noises.gd")
const Library := preload("res://src/audio/sound_library.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")
const Paint := preload("res://shaders/cartoon.gdshader")

const SKIP_KEYS: Array[Key] = [KEY_ESCAPE, KEY_ENTER, KEY_SPACE]
const VOLUME := -2.0 ## dB, avant le réglage « Musique » du joueur
const POP := 0.35   ## le titre saute à l'écran, en secondes

var stage := Stage.new()
var _paint := ShaderMaterial.new()
var _caption := MenuTheme.label(34, MenuTheme.TEXT, 10)
var _title: Control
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
	_caption.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_caption.offset_top = -160
	_caption.offset_bottom = -92
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_caption)
	add_child(skip_label())
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	centre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(centre)
	_title = MainMenu.title(1.7)
	centre.add_child(_title)
	for line: Label in _title.get_children():
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.visible = false
	add_child(_music)
	add_child(stage)


## « Échap : passer », en bas à droite ; aussi pendant l'attente (opening.gd).
static func skip_label() -> Label:
	var made := MenuTheme.label(16, MenuTheme.FADED)
	made.text = "Échap : passer"
	made.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	made.offset_top = -46
	made.offset_right = -40
	made.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return made


## Cet évènement passe-t-il la vidéo ?
static func skips(event: InputEvent) -> bool:
	return (event is InputEventKey and event.pressed and event.keycode in SKIP_KEYS) \
			or ((event is InputEventJoypadButton or event is InputEventMouseButton) and event.pressed)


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
	if _playing and skips(event):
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
	_caption.text = shot.get("caption", "")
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
	_caption.modulate.a = clampf(minf(_t, left) / Film.CAPTION_SECONDS, 0.0, 1.0)
	var since := _t - float(shot.get("title", INF))
	_title.visible = since > 0.0 and left > Film.IRIS_SECONDS
	if _title.visible:
		_title.pivot_offset = _title.size * 0.5
		var k := minf(since / POP, 1.0)
		_title.scale = Vector2.ONE * (k + 0.25 * sin(k * PI)) # dépasse, puis revient
