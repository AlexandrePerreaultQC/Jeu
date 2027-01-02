extends Node3D
## Joue les sons : un nombre fixe de lecteurs réutilisés. Les sons du monde sortent à la
## position de leur source ; quand tout est pris, les plus proches et les plus importants
## passent. Les miens (play_own) n'ont pas de position.

const Catalog := preload("res://src/audio/sound_catalog.gd")
const Library := preload("res://src/audio/sound_library.gd")
const Settings := preload("res://src/audio/sound_settings.gd")

## Chaque son demandé et accepté : pour les tests et la mise au point.
signal played(name: String, pos: Vector3, gain: float, own: bool)

var listener := Vector3.ZERO ## d'où l'on entend : sert à choisir
## (de l'auditeur, à la source) -> vrai s'il y a un mur entre les deux ; vide : pas de murs.
var occluder := Callable()

var _library: Library
var _world: Array[Dictionary] = [] ## {node, name, priority, until}
var _own: Array[Dictionary] = []
var _clock := 0.0
var _rng := RandomNumberGenerator.new()


func setup(library: Library) -> void:
	_library = library
	_rng.randomize() # variante et hauteur : rien qui touche à la partie
	for k in Catalog.VOICES:
		_world.append(_voice(AudioStreamPlayer3D.new()))
	for k in Catalog.UI_VOICES:
		_own.append(_voice(AudioStreamPlayer.new()))


func _voice(node: Node) -> Dictionary:
	node.set("bus", Settings.EFFECTS)
	add_child(node)
	return {"node": node, "name": "", "priority": 0, "until": 0.0}


func _process(delta: float) -> void:
	_clock += delta


## Mêmes variantes et hauteurs d'une fois à l'autre : pour les mesures.
func reseed(number: int) -> void:
	_rng.seed = number


## Un son du monde. gain et reach multiplient le volume et la portée du catalogue.
## tune : facteur de hauteur (la voix d'un habitant). variant : laquelle (-1 : au hasard).
func play(name: String, pos: Vector3, gain := 1.0, reach := 1.0, tune := 1.0, variant := -1) -> bool:
	var entry: Dictionary = Catalog.SOUNDS.get(name, {})
	if entry.is_empty():
		return false
	var span: float = float(entry.range) * reach
	var distance := listener.distance_to(pos)
	if distance >= span or gain <= 0.0:
		return false
	var voice := _pick_world(name, entry, distance)
	if voice.is_empty():
		return false
	# Jugé une fois, au départ du son.
	var walls := Catalog.WALL
	var muffled: bool = occluder.is_valid() and not entry.get("open", false) \
			and occluder.call(listener, pos + Vector3.UP * float(walls.source_height))
	if muffled:
		gain *= float(walls.gain)
	var node: AudioStreamPlayer3D = voice.node
	node.attenuation_filter_cutoff_hz = walls.cutoff if muffled else walls.open_cutoff
	node.position = pos
	node.max_distance = span
	node.unit_size = span * float(entry.get("full", Catalog.FULL_WITHIN))
	# Sans ce plafond, le moteur amplifie tout ce qui est plus près que unit_size.
	node.max_db = float(entry.volume) + linear_to_db(gain)
	if not _start(voice, name, entry, gain, tune, variant):
		return false
	played.emit(name, pos, gain, false)
	return true


## Un son qui m'arrive à moi, ou une annonce : sans position ni atténuation.
func play_own(name: String, gain := 1.0) -> bool:
	var entry: Dictionary = Catalog.SOUNDS.get(name, {})
	if entry.is_empty() or gain <= 0.0:
		return false
	var voice := _pick_own(name, entry)
	if voice.is_empty() or not _start(voice, name, entry, gain):
		return false
	played.emit(name, listener, gain, true)
	return true


## Fait taire un son en cours : il s'efface vite, sans claquer.
func hush(name: String) -> void:
	for voice in _world + _own:
		if voice.name == name and voice.until > _clock:
			voice.name = ""
			voice.until = _clock + float(Catalog.HUSH.seconds)
			voice.fade = create_tween()
			voice.fade.tween_property(voice.node, "volume_db", Catalog.HUSH.volume, Catalog.HUSH.seconds)
			voice.fade.tween_callback(voice.node.stop)


## Lecteurs occupés, en tout ou par un son donné.
func busy(name := "") -> int:
	var count := 0
	for voice in _world + _own:
		if voice.until > _clock and (name == "" or voice.name == name):
			count += 1
	return count


func stop_all() -> void:
	for voice in _world + _own:
		voice.until = 0.0
		voice.node.stop()


func _start(voice: Dictionary, name: String, entry: Dictionary, gain: float, tune := 1.0,
		variant := -1) -> bool:
	var variants := _library.get_variants(name)
	if variants.is_empty(): # pas encore fabriqué
		return false
	var node: Node = voice.node
	if voice.has("fade"): # ce lecteur finissait de se taire
		voice.fade.kill()
		voice.erase("fade")
	var pitch := (1.0 + _rng.randf_range(-1.0, 1.0) * float(entry.get("pitch", 0.0))) * tune
	var chosen := variant % variants.size() if variant >= 0 else _rng.randi_range(0, variants.size() - 1)
	node.set("stream", variants[chosen])
	node.set("volume_db", float(entry.volume) + linear_to_db(gain))
	node.set("pitch_scale", pitch)
	node.call("play")
	voice.name = name
	voice.priority = int(entry.priority)
	voice.until = _clock + float(entry.len) / pitch
	return true


## Un lecteur pour ce son à cette distance, {} s'il doit se taire. La limite par son
## d'abord (le plus lointain cède), puis un lecteur libre, puis le moins important et le
## plus lointain de tous.
func _pick_world(name: String, entry: Dictionary, distance: float) -> Dictionary:
	var free := {}
	var same := 0
	var far_same := {}
	var far_same_d := -1.0
	var worst := {}
	var worst_d := -1.0
	for voice in _world:
		if voice.until <= _clock:
			if free.is_empty():
				free = voice
			continue
		var d := listener.distance_to((voice.node as AudioStreamPlayer3D).position)
		if voice.name == name:
			same += 1
			if d > far_same_d:
				far_same = voice
				far_same_d = d
		if worst.is_empty() or voice.priority < worst.priority \
				or (voice.priority == worst.priority and d > worst_d):
			worst = voice
			worst_d = d
	if same >= int(entry.limit):
		return far_same if distance < far_same_d else {}
	if not free.is_empty():
		return free
	var priority := int(entry.priority)
	if priority > worst.priority or (priority == worst.priority and distance < worst_d):
		return worst
	return {}


func _pick_own(name: String, entry: Dictionary) -> Dictionary:
	var oldest := {}
	var oldest_same := {}
	var same := 0
	for voice in _own:
		if voice.until > _clock and voice.name == name:
			same += 1
			if oldest_same.is_empty() or voice.until < oldest_same.until:
				oldest_same = voice
		if oldest.is_empty() or voice.until < oldest.until:
			oldest = voice
	if same >= int(entry.limit):
		return oldest_same # le plus ancien recommence
	if oldest.until <= _clock or int(entry.priority) >= oldest.priority:
		return oldest
	return {}
