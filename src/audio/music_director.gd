extends Node
## La musique d'accompagnement : choisit la situation (music_catalog.gd) et passe d'un
## morceau à l'autre en fondu. Ne lit que MatchClient ; la musique des musiciens et des luths
## est à part (music_sounds.gd) et fait taire celle-ci quand on est près.

const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/audio/music_catalog.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const Library := preload("res://src/audio/music_library.gd")
const MusicSounds := preload("res://src/audio/music_sounds.gd")
const Settings := preload("res://src/audio/sound_settings.gd")

const SILENT := -60.0

var held := false       ## muette : la vidéo d'intro a sa musique
var mood := ""          ## situation en cours
var sounds: MusicSounds ## les musiciens audibles, ou null

var _client: MatchClient
var _island := false
var _sky: Node
var _library: Library
var _players: Array[AudioStreamPlayer] = []
var _active := 0        ## celui des deux lecteurs qui porte la situation
var _turns := {}        ## situation -> rang du prochain morceau
var _fight := 0.0       ## secondes de combat restantes
var _waiting := false   ## l'air de repli n'est pas encore fabriqué
var _ducked := false


func setup(library: Library) -> void:
	_library = library
	for k in 2:
		var player := AudioStreamPlayer.new()
		player.bus = Settings.MUSIC
		player.volume_db = SILENT
		player.finished.connect(_on_finished.bind(k))
		add_child(player)
		_players.append(player)


## Une île est à l'écran ; client est null en promenade.
func watch(client: MatchClient, sky: Node) -> void:
	_island = true
	_client = client
	_sky = sky
	_fight = 0.0
	if client != null:
		client.fighter_hurt.connect(func(id: int, by: int, _amount: float) -> void: _blow(id, by))
		client.fighter_blocked.connect(func(id: int, by: int, _parry: bool, _broken: bool) -> void:
			_blow(id, by))


func leave() -> void:
	_island = false
	_client = null
	_sky = null
	sounds = null
	_fight = 0.0


## Le lecteur de la situation en cours.
func current() -> AudioStreamPlayer:
	return _players[_active]


func _exit_tree() -> void:
	for player in _players:
		player.stop()


## Un coup entre moi et un ennemi.
func _blow(id: int, by: int) -> void:
	var other := by if id == _client.my_id else id
	if (id != _client.my_id and by != _client.my_id) or other == _client.my_id:
		return
	var beast: Dictionary = _client.creatures.get(other, {})
	if _client.fighters.has(other) or (not beast.is_empty()
			and Creatures.KINDS[beast.kind].temper in Catalog.FOES):
		_fight = Catalog.COMBAT_HOLD


func _facts() -> Dictionary:
	var facts := {"island": _island, "playing": _client != null, "combat": _fight > 0.0}
	if is_instance_valid(_sky):
		facts.night = (_sky.get("sky_now") as Dictionary).get("night", 0.0)
	if _client == null:
		return facts
	var me: Dictionary = _client.me
	facts.over = _client.winner_id != 0
	facts.won = _client.won()
	facts.alive = me.alive
	facts.landing = not _client.landing.is_empty()
	facts.final = _client.gates_open
	var here := get_viewport().get_camera_3d()
	if here == null:
		return facts
	for beast: Dictionary in _client.creatures.values():
		var stats: Dictionary = Creatures.KINDS[beast.kind]
		if not stats.get("boss", false) or beast.get("wake", 1.0) <= 0.0: # il dort encore
			continue
		var gap: float = here.global_position.distance_to(beast.pos)
		if stats.get("view", "") == "dragon":
			facts.dragon = facts.get("dragon", false) or gap < Catalog.DRAGON_NEAR
		elif gap < Catalog.BOSS_NEAR:
			facts.boss = true
	return facts


func _process(delta: float) -> void:
	if held:
		return
	_fight = maxf(_fight - delta, 0.0)
	var wanted := Catalog.mood(_facts())
	if wanted != mood:
		_switch(wanted)
	elif _waiting:
		_start()
	_ducked = sounds != null and not mood in ["combat", "boss", "dragon"] \
			and sounds.nearest() < Catalog.DUCK_WITHIN
	var fade: float = Catalog.MOODS[mood].get("fade", Catalog.FADE)
	for k in 2:
		var player := _players[k]
		if not player.playing:
			continue
		var target := SILENT
		if k == _active and not _ducked:
			target = Catalog.VOLUME + float(Catalog.MOODS[mood].get("volume", 0.0))
		# Fondu en amplitude : régulier à l'oreille, à l'entrée comme à la sortie.
		var level := move_toward(db_to_linear(player.volume_db), db_to_linear(target),
				delta / fade * db_to_linear(Catalog.VOLUME))
		player.volume_db = maxf(linear_to_db(maxf(level, 0.00001)), SILENT)
		if k != _active and player.volume_db <= SILENT:
			player.stop()


func _switch(wanted: String) -> void:
	mood = wanted
	_active = 1 - _active
	_players[_active].stop()
	_start()


## Lance le morceau suivant de la situation sur le lecteur actif.
func _start() -> void:
	var entry: Dictionary = Catalog.MOODS[mood]
	var tracks: Array = entry.tracks
	var turn: int = _turns.get(mood, 0)
	var loop: bool = entry.get("loop", true) and not (entry.get("chain", false) and tracks.size() > 1)
	var sound: AudioStream = Catalog.recording(tracks[turn % tracks.size()], loop)
	if sound == null:
		sound = _library.stream(entry.fallback) # fabriqué à part : null au premier essai
	_waiting = sound == null
	if _waiting:
		return
	_turns[mood] = turn + 1
	var player := _players[_active]
	player.stream = sound
	player.volume_db = SILENT
	player.play()


func _on_finished(which: int) -> void:
	if which == _active and Catalog.MOODS[mood].get("loop", true):
		_start()
