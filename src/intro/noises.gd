extends Node3D
## Les bruitages de la vidéo : ceux du jeu (src/audio/), placés là où les acteurs agissent.
## Le plateau (stage.gd) dit quoi et où ; « air » d'un plan est son ambiance en boucle.

const Library := preload("res://src/audio/sound_library.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const Settings := preload("res://src/audio/sound_settings.gd")

const GAIN := 1.5         ## par rapport au jeu : la musique est par-dessus
const REACH := 1.6        ## la caméra est plus loin que ne l'est un joueur
const AIR_GAIN := 0.8
const AIR_FADE := 0.4     ## secondes

var player := SoundPlayer.new()
var _library: Library
var _air := AudioStreamPlayer.new()
var _air_volume := 0.0
var _age := 0.0


func setup(library: Library) -> void:
	_library = library
	add_child(player)
	player.setup(library)
	_air.bus = Settings.AMBIENCE
	add_child(_air)


## Un plan commence : son ambiance remplace la précédente.
func start(shot: Dictionary) -> void:
	_air.stop()
	_age = 0.0
	var name: String = shot.get("air", "")
	var loops := _library.get_variants(name)
	if loops.is_empty():
		return
	_air_volume = float(Catalog.LOOPS[name].volume) + linear_to_db(AIR_GAIN)
	_air.stream = loops[0]
	_air.volume_db = -80.0
	_air.play()


func advance(delta: float, eye: Vector3) -> void:
	player.listener = eye
	_age += delta
	if _air.playing:
		_air.volume_db = _air_volume + linear_to_db(clampf(_age / AIR_FADE, 0.0001, 1.0))


## Un son sans portée est une annonce : il s'entend partout.
func hear(name: String, at: Vector3, gain: float) -> void:
	if not Catalog.SOUNDS.has(name):
		return
	if float(Catalog.SOUNDS[name].range) <= 0.0:
		player.play_own(name, gain * GAIN)
	else:
		player.play(name, at, gain * GAIN, REACH)


func stop() -> void:
	player.stop_all()
	_air.stop()
