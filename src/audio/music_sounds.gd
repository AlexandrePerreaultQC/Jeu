extends Node3D
## La musique qu'on entend : un lecteur par musicien ou joueur en train de jouer, à sa
## place, étouffé par les murs comme les autres sons. Ne lit que MatchClient.

const MatchClient := preload("res://src/net/match_client.gd")
const Library := preload("res://src/audio/music_library.gd")
const Recordings := preload("res://src/audio/music_catalog.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const Settings := preload("res://src/audio/sound_settings.gd")
const Rules := preload("res://src/game/rules.gd")

const VOLUME := -5.0    ## dB, tout près
const VOICES := 4       ## airs à la fois, les plus proches
const FULL_WITHIN := 0.12 ## plein volume jusqu'à cette part de la portée
const WALL_CHECK := 0.2 ## secondes entre deux jugements des murs

var listener := Vector3.ZERO
var occluder := Callable() ## (auditeur, source) -> vrai s'il y a un mur entre les deux

var _client: MatchClient
var _body: Node3D
var _library: Library
var _players := {}      ## numéro -> {node, tune, since}
var _check := 0.0


func setup(client: MatchClient, body: Node3D, library: Library) -> void:
	_client = client
	_body = body
	_library = library


## Les airs qui sonnent en ce moment : numéro -> lecteur.
func playing() -> Dictionary:
	return _players


## Mètres jusqu'au musicien le plus proche qu'on entend, INF sans personne.
func nearest() -> float:
	var best := INF
	for voice: Dictionary in _players.values():
		best = minf(best, listener.distance_to(voice.node.position))
	return best


func _process(delta: float) -> void:
	if _client == null:
		return
	var heard := _heard()
	for id: int in _players.keys():
		var voice: Dictionary = _players[id]
		if not heard.has(id) or heard[id].tune != voice.tune or heard[id].since != voice.since:
			voice.node.stop() # la musique s'arrête net
			voice.node.queue_free()
			_players.erase(id)
	_check -= delta
	for id: int in heard:
		var info: Dictionary = heard[id]
		if _players.has(id):
			_players[id].node.position = info.pos
			if _check <= 0.0:
				_muffle(_players[id].node, info.pos)
			continue
		var sound: AudioStream = Recordings.recording(Recordings.TUNE_FILES[info.tune], true) \
				if info.tune < Recordings.TUNE_FILES.size() else null
		if sound == null:
			sound = _library.stream(info.tune) # fichier manquant : cordes de synthèse
		if sound == null: # pas encore fabriqué : au prochain tour
			continue
		var node := _voice(sound, info.pos)
		# Tous l'entendent au même point : d'après l'heure de la partie.
		node.play(fposmod(_client.time - info.since, sound.get_length()))
		_players[id] = {"node": node, "tune": info.tune, "since": info.since}
	if _check <= 0.0:
		_check = WALL_CHECK


## Ceux qui jouent à portée d'oreille, les plus proches d'abord : numéro -> {pos, tune, since}.
func _heard() -> Dictionary:
	var found: Array[Array] = []
	var me: Dictionary = _client.me
	if me.has("air") and me.alive and is_instance_valid(_body):
		found.append([0.0, _client.my_id, {"pos": _body.global_position, "tune": me.air, "since": me.air_t}])
	for table: Dictionary in [_client.fighters, _client.creatures]:
		for id: int in table:
			var info: Dictionary = table[id]
			if id == _client.my_id or not info.has("air"):
				continue
			var gap := listener.distance_to(info.pos)
			if gap < Rules.MUSIC_RANGE:
				found.append([gap, id, {"pos": info.pos, "tune": info.air, "since": info.air_t}])
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out := {}
	for line in found.slice(0, VOICES):
		out[line[1]] = line[2]
	return out


func _voice(sound: AudioStream, pos: Vector3) -> AudioStreamPlayer3D:
	var node := AudioStreamPlayer3D.new()
	node.stream = sound
	node.bus = Settings.EFFECTS
	node.position = pos
	node.max_distance = Rules.MUSIC_RANGE
	node.unit_size = Rules.MUSIC_RANGE * FULL_WITHIN
	add_child(node)
	_muffle(node, pos)
	return node


func _muffle(node: AudioStreamPlayer3D, pos: Vector3) -> void:
	var walls := Catalog.WALL
	var muffled: bool = occluder.is_valid() \
			and occluder.call(listener, pos + Vector3.UP * float(walls.source_height))
	var gain := VOLUME + (linear_to_db(float(walls.gain)) if muffled else 0.0)
	node.attenuation_filter_cutoff_hz = walls.cutoff if muffled else walls.open_cutoff
	node.volume_db = gain
	node.max_db = gain
