extends Node
## Le son du jeu, d'un seul bloc pour main.gd : fabrication des sons, lecteurs, bruits de
## la partie, clic des boutons. Rien ici ne touche à la partie ; le serveur n'en a pas.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const Library := preload("res://src/audio/sound_library.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")
const TalkVoice := preload("res://src/audio/talk_voice.gd")
const Settings := preload("res://src/audio/sound_settings.gd")
const Surface := preload("res://src/audio/surface.gd")
const GameSounds := preload("res://src/audio/game_sounds.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const MusicLibrary := preload("res://src/audio/music_library.gd")
const MusicSounds := preload("res://src/audio/music_sounds.gd")
const MusicDirector := preload("res://src/audio/music_director.gd")
const AmbientSounds := preload("res://src/audio/ambient_sounds.gd")
const CaveDrips := preload("res://src/audio/cave_drips.gd")

const EARS := 1.6 ## hauteur des oreilles au-dessus des pieds

var library := Library.new()
var player: SoundPlayer
var talk := TalkVoice.new() ## les voix des habitants
var values := Settings.defaults() ## volumes (sound_settings.gd)
var keep_saves := false           ## écrire sur le disque : le jeu, pas un test
var path := Settings.PATH
var _unsaved := false
var game: GameSounds
var ambient: AmbientSounds
var drips: CaveDrips             ## gouttes des cavernes
var music: MusicSounds          ## null sans partie
var tunes := MusicLibrary.new() ## les airs fabriqués, gardés d'une île à l'autre
var director: MusicDirector     ## la musique d'accompagnement, menu compris

var _body: Node3D
var _client: MatchClient
var _ears: AudioListener3D


## Avant add_child : « save » autorise la lecture et l'écriture du réglage.
func configure(save: bool) -> void:
	keep_saves = save
	if save:
		values = Settings.load_settings()


func _ready() -> void:
	Settings.apply(values)
	library.start()
	player = SoundPlayer.new()
	add_child(player)
	player.setup(library)
	talk.setup(player)
	director = MusicDirector.new()
	add_child(director)
	director.setup(tunes)
	get_tree().node_added.connect(_on_node_added)


func _exit_tree() -> void:
	save()
	library.finish(true)
	tunes.finish()


## S'entend tout de suite ; l'écriture attend save() (curseur relâché, écran fermé).
func set_values(chosen: Dictionary) -> void:
	values = Settings.clean(chosen)
	Settings.apply(values)
	_unsaved = true


func save() -> void:
	if _unsaved and keep_saves:
		Settings.save_settings(values, path)
		_unsaved = false


## Coupe ou rétablit le son. Rend vrai s'il est maintenant coupé.
func toggle_mute() -> bool:
	var chosen := values.duplicate()
	chosen.muted = not chosen.muted
	set_values(chosen)
	save()
	return values.muted


## Une île est à l'écran. client et ambience sont null en promenade ou sans relief.
func attach(data: IslandData, client: MatchClient, body: Node3D, sky: Node = null) -> void:
	detach()
	_body = body
	_client = client
	var surface := Surface.new()
	surface.setup(data)
	# Les oreilles sont sur mon personnage, pas sur la caméra, quelques mètres derrière.
	_ears = AudioListener3D.new()
	add_child(_ears)
	_follow_ears()
	game = GameSounds.new()
	add_child(game)
	game.setup(client, body, player, surface)
	if MatchSettings.value(data.settings, "powers") != 0:
		game.altars = AltarPlan.make(data)
	if client != null:
		music = MusicSounds.new()
		add_child(music)
		music.setup(client, body, tunes)
		music.occluder = surface.walled
		director.sounds = music
	director.watch(client, sky)
	ambient = AmbientSounds.new()
	add_child(ambient)
	ambient.setup(data, client, body, surface, library, sky)
	drips = CaveDrips.new()
	add_child(drips)
	drips.setup(data, player)


## La salle d'attente en mer (voyage_view.gd) : le vent et les vagues, sous la musique du menu.
func sail(data: IslandData, ship: Node3D, sky: Node) -> void:
	detach()
	var surface := Surface.new()
	surface.setup(data)
	ambient = AmbientSounds.new()
	add_child(ambient)
	ambient.setup(data, null, ship, surface, library, sky)


func detach() -> void:
	if director != null:
		director.leave()
	for node: Node in [game, ambient, drips, music, _ears]:
		if node != null:
			remove_child(node)
			node.queue_free()
	game = null
	ambient = null
	drips = null
	music = null
	_ears = null
	_body = null
	_client = null
	talk.clear()
	if player != null:
		player.stop_all()


func _process(delta: float) -> void:
	_follow_ears()
	talk.tick(delta)
	if music != null:
		music.listener = player.listener


## Mort, on entend d'où l'on regarde (la caméra).
func _follow_ears() -> void:
	var camera := get_viewport().get_camera_3d()
	var alive: bool = _client == null or _client.me.alive
	if _ears != null and is_instance_valid(_body) and _body.is_inside_tree() and alive:
		_ears.global_position = _body.global_position + Vector3.UP * EARS
		if camera != null:
			_ears.global_basis = camera.global_basis
		if not _ears.is_current():
			_ears.make_current()
		player.listener = _ears.global_position
	else:
		if _ears != null and _ears.is_current():
			_ears.clear_current()
		if camera != null:
			player.listener = camera.global_position


## Un habitant parle (speech_view.gd) : sa voix, syllabe après syllabe (talk_voice.gd).
func speak(voice: Dictionary) -> void:
	talk.start(voice)


## Des oiseaux s'envolent (wildlife_view.gd) : entendu à portée seulement.
func flush(pos: Vector3, _kind := "") -> void:
	player.play(Catalog.EVENTS.takeoff, pos)


## Un coup de marteau à l'enclume (work_view.gd).
func anvil(pos: Vector3) -> void:
	player.play(Catalog.EVENTS.anvil, pos)


## La sélection change sur l'écran de départ (main_menu.gd).
func hover() -> void:
	player.play_own(Catalog.EVENTS.hover)


## Grande annonce à l'écran (hud.gd).
func announce() -> void:
	player.play_own(Catalog.EVENTS.banner)


func _on_node_added(node: Node) -> void:
	if node is BaseButton:
		(node as BaseButton).pressed.connect(_on_click)


func _on_click() -> void:
	player.play_own(Catalog.EVENTS.click)
