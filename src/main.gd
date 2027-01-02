extends Node3D
## Point d'entrée : génère une île dans un fil à part, puis y lance la partie.
## Sans option : partie hors ligne contre 49 bots, ou en réseau depuis l'écran de départ
## (héberger ou rejoindre, docs/reseau.md). Options après « -- » :
## --seed=N, --promenade (l'île seule), --code=… (rejoindre par un code d'invitation),
## --connect=adresse:port (adresse à la place de celle du code), --mode=duo
## (clés de Rules.MODES), --training (l'entraînement complet),
## --tutoriel (le tutoriel de 2 minutes), --langue=en (docs/langues.md). Lancé sans option, le jeu demande d'abord le mode.

const IslandData := preload("res://src/world/island_data.gd")
const IslandStore := preload("res://src/game/island_store.gd")
const LoadSteps := preload("res://src/game/load_steps.gd")
const Player := preload("res://src/player/player.gd")
const Controls := preload("res://src/player/controls.gd")
const Gamepad := preload("res://src/player/gamepad.gd")
const Interaction := preload("res://src/player/interaction.gd")
const ControlsPanel := preload("res://src/ui/controls_panel.gd")
const Hud := preload("res://src/ui/hud.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const SettingsPanel := preload("res://src/ui/match_settings_panel.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchRunner := preload("res://src/net/match_runner.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const LoadingPage := preload("res://src/ui/loading_page.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")
const FinderScreen := preload("res://src/ui/finder_screen.gd")
const Invite := preload("res://src/net/invite.gd")
const Secure := preload("res://src/net/secure.gd")
const PortMapper := preload("res://src/net/port_mapper.gd")
const MatchView := preload("res://src/view/match_view.gd")
const MeteorView := preload("res://src/view/meteor_view.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Sharpness := preload("res://src/view/sharpness.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")
const Decor := preload("res://src/view/decor.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const NatureModel := preload("res://src/view/nature_model.gd")
const Warmup := preload("res://src/view/warmup.gd")
const ViewMaker := preload("res://src/view/view_maker.gd")
const LightsView := preload("res://src/view/lights_view.gd")
const WildlifeView := preload("res://src/view/wildlife_view.gd")
const Weather := preload("res://src/world/weather.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const MainMenu := preload("res://src/ui/main_menu.gd")
const Crown := preload("res://src/game/crown.gd")
const Spectator := preload("res://src/player/spectator.gd")
const Records := preload("res://src/game/records.gd")
const Rank := preload("res://src/game/rank.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")
const NextMatch := preload("res://src/game/next_match.gd")
const Challenges := preload("res://src/game/challenges.gd")
const Departures := preload("res://src/game/departures.gd")
const ChallengePanel := preload("res://src/ui/challenge_panel.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Wardrobe := preload("res://src/ui/wardrobe.gd")
const Fullscreen := preload("res://src/view/fullscreen.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const TrainingServer := preload("res://src/training/training_server.gd")
const TrainingPanel := preload("res://src/ui/training_panel.gd")
const TrainingMemory := preload("res://src/training/training_memory.gd")
const Lessons := preload("res://src/training/lessons.gd")
const SoundSystem := preload("res://src/audio/sound_system.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")
const SoundPanel := preload("res://src/ui/sound_panel.gd")
const TalkSettings := preload("res://src/dialogue/talk_settings.gd")
const BugReport := preload("res://src/report/bug_report.gd")
const BugPanel := preload("res://src/ui/bug_panel.gd")
const Updater := preload("res://src/update/updater.gd")
const UpdatePanel := preload("res://src/ui/update_panel.gd")
const Boot := preload("res://src/boot/boot.gd")
const Resume := preload("res://src/update/resume.gd")
const Language := preload("res://src/text/language.gd")
const Opening := preload("res://src/intro/opening.gd")
const LandingScreen := preload("res://src/ui/landing_screen.gd")
const LandingView := preload("res://src/view/landing_view.gd")
const Isle := preload("res://src/net/isle.gd")
const VoyageView := preload("res://src/view/voyage/voyage_view.gd")
const PauseMenu := preload("res://src/ui/pause_menu.gd")
const MouseSettings := preload("res://src/player/mouse_settings.gd")
const MouseRow := preload("res://src/ui/mouse_row.gd")
const Autoplay := preload("res://src/autoplay/autoplay.gd")
const VIEW_PATH := "res://src/world/island_view.gd"
const MAX_TICKS := NetRules.MAX_TICKS ## tics de serveur par image, au plus
const CONFIRM_MS := 2000 ## délai du second appui sur R en pleine partie
const OFFLINE_DELAY := 0.085 ## retard d'affichage hors ligne : un tic, plus une image lente
const COVERED_FRAMES := 2 ## images de l'écran de chargement avant de bâtir l'île derrière lui
const BOOTED_FRAMES := 10 ## images affichées avant de juger bon le pack monté (boot.gd)

enum Mode { OFFLINE, WALK, ONLINE }

var data: IslandData
var player: Player
var mode := Mode.OFFLINE
var match_mode := Rules.DEFAULT_MODE ## hors ligne : clé de Rules.MODES
var ask_mode := false ## montrer l'écran de départ (les outils peuvent le demander)
var _menu: MainMenu
var _opening: Opening ## la vidéo d'intro, au lancement
## Choisir sa plage avant la partie (docs/arrivee.md) : le jeu seulement, sauf demande
## (tests, outils) ; « --sans-barque » le coupe.
var beach_choice := false
var _landing_screen: LandingScreen
var _landing_view: LandingView
## La salle d'attente sur le navire (docs/lobby-bateau.md) : le jeu ; les tests le demandent.
var sail_lobby := false
var _voyage: VoyageView
## Générer l'île de la partie pendant l'attente dans la salle : le jeu ; les tests le demandent.
var early_island := false
var _sea := NextMatch.new() ## l'île de la prochaine partie, ou du voyage, générée dans un fil
var _sea_isle := {}         ## laquelle (isle.gd) ; {} : au hasard, pour le voyage seulement
var _moored := {}           ## {data, map, view} : cette île, prête ; « view » déjà bâtie après une partie
var _around := {}           ## {data, map} : l'île dont le navire fait le tour
var _built: Node3D          ## vue déjà bâtie de l'île de la partie qui se lance, ou null
var _boarding := 0          ## images d'écran de chargement déjà montrées avant l'embarquement
var training := false ## entraînement (docs/entrainement.md), hors ligne seulement
var course_key := Lessons.FULL ## à l\'entraînement, le parcours (Lessons.COURSES)
var first_time := false ## tout premier lancement : l'entraînement est mis en avant
var _training_panel: TrainingPanel
var crown_memory := "" ## qui a gagné la partie précédente (crown.gd)
var _keep_saves := false ## écrire sur le disque (couronne, records) : le jeu, pas un test
var records := {}         ## records personnels (records.gd)
var elo := Rank.START     ## cote du joueur (rank.gd)
var _elo_before := -1     ## cote à l'entrée de la partie classée en cours ; -1 : aucune
var _recorded := false    ## la partie en cours y est déjà comptée
var challenges := Challenges.empty() ## avancement des défis (challenges.gd)
var _challenge_panel: ChallengePanel
var _boss_news: Array[String] = [] ## succès de boss accomplis pendant cette partie
var look := Cosmetics.default_look() ## ma tenue, mon blason, mon cheval
var _wardrobe: Wardrobe
var quality := DisplaySettings.DEFAULT ## clé de DisplaySettings.PRESETS
var shadows := DisplaySettings.AUTO ## choix des ombres (DisplaySettings.AUTO, ON ou OFF)
var frame_cap := DisplaySettings.DEFAULT_CAP ## images par seconde au plus, 0 : illimité
var vsync := true ## synchro verticale
var _usual_fps := -1 ## images par seconde au plus avant l'attente d'une île (_pace) ; -1 : rien à rétablir
var talk := TalkSettings.DEFAULT ## clé de TalkSettings.MODES
var _next := NextMatch.new() ## la partie suivante, préparée d'avance
var _ahead := ViewMaker.new() ## son décor, construit pendant l'écran de départ ; en réseau, celui de l'île où l'on arrive
var _spare := NextMatch.new() ## l'île du prochain lancement, générée puis rangée (island_store.gd)
var _spare_made := false
var _keep_islands := false    ## ranger des îles sur le disque : le jeu seulement
var _next_seed := 0           ## son île
var _next_settings := {}     ## les réglages avec lesquels elle l'a été
var match_settings := MatchSettings.defaults() ## réglages de la prochaine partie
var _settings_panel: SettingsPanel
var _fullscreen := Fullscreen.new()
var server: MatchServer ## hors ligne seulement
var client: MatchClient
var room: Room          ## en réseau, chez l'hôte seulement
var session: RoomClient ## en réseau, chez tous
var _game := 0           ## numéro (RoomClient.game) de la partie de « client »
var lobby: LobbyScreen
var _room_port := 0
var upnp_enabled := false     ## toucher à la box : le jeu seulement, jamais un test
var upnp_factory := Callable() ## à la place de la classe UPNP (tests, images)
var _mapper: PortMapper       ## ports ouverts sur la box pour la salle
var _closing: Array[PortMapper] = [] ## en train de refermer
var _invite := {}             ## {secret, print, typed, wrong} : de quoi écrire le code
var _arrived := {} ## en réseau, l'île générée (et chez l'hôte la partie) dont le décor se bâtit encore ; {} : aucune
var _start_seed := 1
var _link: RefCounted
var _runner: MatchRunner ## hors ligne : fait avancer « server » et relie le client
## Calculer la partie sur un autre cœur (server_thread.gd) : le jeu seulement. Les
## tests et les outils touchent à « server » entre deux images ; « --sans-fil » le coupe.
var threaded_match := false
var prepare_ahead := false ## générer l'île dès l'écran de départ : le jeu seulement
var warm_views := false ## préparer les silhouettes pendant le chargement (warmup.gd) : le jeu seulement
var _match_view: Node3D
var _island_warning := false ## à dire : l'île générée ici n'est pas celle de l'hôte
var _spectator: Spectator ## regarder la partie après la mort
var _ambience: Ambience
var _lights: LightsView ## fenêtres, torches et feux du soir
var _wildlife: WildlifeView ## oiseaux, fumée, insectes : décor, chez ce joueur seulement
var _sound: SoundSystem
var _sound_panel: SoundPanel
var _bug_panel: BugPanel
var _updater: Updater
var _update_panel: UpdatePanel
var _after_update := {} ## ce que le joueur voulait faire quand la mise à jour s'est imposée
var _restarting := false
var _frames := 0
var _controls_panel: ControlsPanel
var _pause: PauseMenu ## Échap en partie
const CLOCK_JUMP := 0.5 ## s d'écart au serveur : au-delà, l'heure saute ; en deçà, elle le rejoint
const CLOCK_PULL := 1.0 ## part de l'écart rattrapée par seconde
var _clock := 0.0 ## temps affiché : celui du serveur, lissé ; en promenade, le temps écoulé
var _late := 0.0
var _view: Node3D
var _hud: CanvasLayer
var _loading: LoadingPage
var _steps := LoadSteps.new() ## où en est la partie qu'on attend
var _warmup: Warmup ## la dernière étape, tant qu'elle dure
var _made := {} ## hors ligne : l'île et sa partie, prêtes avant leur décor
var _awaited: IslandData ## hors ligne : l'île qu'on attend, si elle était prête d'avance
var _thread: Thread
var _view_script: GDScript
var _rng := RandomNumberGenerator.new()
var _notice: Label
var _waiting_label: Label ## en réseau, tant que tous n'ont pas généré l'île
var _confirm_until := 0


func _ready() -> void:
	if get_tree().current_scene == self and Autoplay.wanted(): # essai du réseau
		set_process(false)
		set_physics_process(false)
		get_tree().change_scene_to_file.call_deferred("res://src/autoplay/autoplay.tscn")
		return
	# Au-delà de 60 images par seconde, mon personnage glisse entre deux pas de physique
	# (player.gd) ; tout le reste s'anime déjà à chaque image.
	get_tree().physics_interpolation = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.randomize()
	_choose_language()
	_sound = SoundSystem.new() # avant les écrans : leurs boutons cliquent
	_sound.configure(get_tree().current_scene == self)
	add_child(_sound)
	if ResourceLoader.exists(VIEW_PATH):
		var script: GDScript = load(VIEW_PATH)
		if script.can_instantiate():
			_view_script = script
	_loading = LoadingPage.new()
	add_child(_loading)
	_build_notice()
	_challenge_panel = ChallengePanel.new()
	add_child(_challenge_panel)
	_wardrobe = Wardrobe.new()
	add_child(_wardrobe)
	_wardrobe.changed.connect(_on_look_changed)
	_sound_panel = SoundPanel.new()
	add_child(_sound_panel)
	_sound_panel.changed.connect(_sound.set_values)
	_sound_panel.settled.connect(_sound.save)
	_bug_panel = BugPanel.new()
	_bug_panel.facts = _bug_facts
	add_child(_bug_panel)
	_updater = Updater.new()
	add_child(_updater)
	_update_panel = UpdatePanel.new()
	add_child(_update_panel)
	_update_panel.setup(_updater)
	_updater.found.connect(_on_update_found)
	_updater.finished.connect(_on_updated)
	_controls_panel = ControlsPanel.new()
	add_child(_controls_panel)
	_controls_panel.closed.connect(_on_controls_closed)
	_build_pause()
	add_child(Gamepad.new())
	_settings_panel = SettingsPanel.new()
	add_child(_settings_panel)
	_settings_panel.changed.connect(_on_settings_changed)
	add_child(_fullscreen) # en dernier : F11 passe avant l'écran des contrôles
	var seed_value := _random_seed()
	var address := ""
	var code := ""
	var asked := false ## une option de la ligne de commande a déjà tout décidé
	beach_choice = beach_choice or (get_tree().current_scene == self
			and not "--sans-barque" in OS.get_cmdline_user_args())
	sail_lobby = sail_lobby or (get_tree().current_scene == self
			and not "--sans-navire" in OS.get_cmdline_user_args())
	early_island = early_island or sail_lobby or get_tree().current_scene == self
	threaded_match = threaded_match or (get_tree().current_scene == self
			and not "--sans-fil" in OS.get_cmdline_user_args())
	if get_tree().current_scene == self: # choix gardé ; l'option ci-dessous l'emporte
		quality = DisplaySettings.load_choice()
		shadows = DisplaySettings.load_shadows()
		frame_cap = DisplaySettings.load_cap()
		vsync = DisplaySettings.load_vsync()
		talk = TalkSettings.load_choice()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed=") and arg.substr(7).is_valid_int():
			seed_value = arg.substr(7).to_int()
			asked = true
		elif arg.begins_with("--mode=") and Rules.MODES.has(arg.substr(7)):
			match_mode = arg.substr(7)
			asked = true
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.substr(12))
		elif arg.begins_with("--ombres="):
			shadows = DisplaySettings.clean_shadows(arg.substr(9))
		elif arg.begins_with("--ips="):
			frame_cap = DisplaySettings.clean_cap(arg.substr(6).to_int())
		elif arg.begins_with("--synchro="):
			vsync = arg.substr(10) != DisplaySettings.OFF
		elif arg == "--training" or arg == "--tutoriel":
			training = true
			course_key = Lessons.FULL if arg == "--training" else Lessons.QUICK
			asked = true
		elif arg == "--promenade":
			mode = Mode.WALK
		elif arg.begins_with("--connect="):
			mode = Mode.ONLINE
			address = arg.substr(10)
		elif arg.begins_with("--code="):
			mode = Mode.ONLINE
			code = arg.substr(7)
	# Un outil ou un test qui charge la scène lui-même n'a pas d'écran à passer.
	ask_mode = ask_mode or (not asked and mode == Mode.OFFLINE and get_tree().current_scene == self)
	_keep_saves = get_tree().current_scene == self
	warm_views = warm_views or _keep_saves
	prepare_ahead = prepare_ahead or _keep_saves
	if _keep_saves:
		DisplaySettings.apply_frames(frame_cap, vsync)
		_fullscreen.restore()
	_controls_panel.keep_saves = _keep_saves
	upnp_enabled = upnp_enabled or _keep_saves
	_keep_islands = _keep_saves and IslandStore.usable()
	if _keep_saves:
		Controls.load_saved()
		_load_match_settings()
		crown_memory = Crown.load_memory()
		records = Records.load_records()
		elo = Rank.load_elo()
		_settings_panel.elo = elo
		challenges = Challenges.load_state()
		look = Cosmetics.first_look()
		MouseSettings.load_saved()
		first_time = not TrainingMemory.seen()
	var crashed := _keep_saves and BugReport.begin()
	_start_seed = seed_value
	if mode == Mode.ONLINE:
		var target := LobbyScreen.parse_override(address)
		if target.is_empty() or (address == "" and code == ""):
			_show_menu(seed_value)
		else:
			var port: int = target[1] if target[1] > 0 or code != "" else NetRules.DEFAULT_PORT
			join_game(LobbyScreen.load_prefs().name, target[0], port, code)
	elif ask_mode:
		seed_value = _spare_seed(seed_value)
		_start_seed = seed_value
		var resume := Resume.take() if _keep_saves else {}
		# Ni après un plantage (elle en est peut-être la cause), ni en revenant d'une mise à jour.
		if _keep_saves and not crashed and resume.is_empty() \
				and Opening.enabled() and not Opening.shown \
				and not Opening.SKIP_ARGUMENT in OS.get_cmdline_user_args():
			await _play_opening(seed_value)
		_welcome(seed_value, resume, crashed)
	else:
		new_island(seed_value)


func _play_opening(seed_value: int) -> void:
	_loading.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	_sound.director.held = true
	_opening = Opening.new()
	add_child(_opening)
	if prepare_ahead: # l'île de la première partie se fait pendant la vidéo
		_prepare_next(seed_value)
	await _opening.finished
	_opening = null
	_sound.director.held = false


func _welcome(seed_value: int, resume: Dictionary, crashed: bool) -> void:
	_show_menu(seed_value)
	if _keep_saves and _updater.usable():
		_updater.clean()
		_updater.watch()
	if crashed and resume.is_empty():
		_bug_panel.open(true)
	_resume(resume)


## Écran de départ (main_menu.gd). Ici, seulement ce que font ses boutons.
func _show_menu(seed_value: int) -> void:
	_loading.visible = false
	if prepare_ahead:
		_prepare_next(seed_value)
		seed_value = _next_seed # déjà en route pendant l'écran de fin : c'est elle qu'on lancera
	_start_seed = seed_value
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_menu = MainMenu.new()
	add_child(_menu)
	_menu.hovered.connect(_sound.hover)
	_menu.setup([
			[_plain(Wardrobe.BUTTON_TEXT, "Personnage"), "P", _show_wardrobe],
			[_plain(ChallengePanel.BUTTON_TEXT), "J", _show_challenges],
			[SettingsPanel.BUTTON_TEXT, "", _show_match_settings],
			[_plain(ControlsPanel.BUTTON_TEXT), Controls.MENU_LABEL, _controls_panel.open]],
			[["Trouver une partie", "", find_game,
					"Le plus simple : rien à régler. Entre amis, l'un crée un groupe et donne son code."],
			["Héberger en réseau", "H", show_network_form.bind(true),
					"La partie tourne sur votre ordinateur, vos amis reçoivent un code."],
			["Rejoindre une partie", "N", show_network_form.bind(false),
					"Avec le code reçu de la personne qui héberge."]],
			[_course_choice(Lessons.QUICK), _course_choice(Lessons.FULL)])
	_menu.ask_name(LobbyScreen.load_prefs().name, func(name: String) -> void:
		if _keep_saves:
			LobbyScreen.save_name(name))
	_menu.add_option(_plain(SoundPanel.BUTTON_TEXT), "O", _show_sound)
	_add_display_buttons(_menu.options)
	_add_frame_buttons(_menu.options)
	_add_mouse_row(_menu.options)
	var speech := _menu.add_option(TalkSettings.label(talk), "", func() -> void:
		talk = TalkSettings.next(talk)
		if _keep_saves:
			TalkSettings.save_choice(talk))
	speech.pressed.connect(func() -> void: speech.text = TalkSettings.label(talk))
	var film := _menu.add_option(Opening.label(Opening.enabled()), "", func() -> void:
		Opening.set_enabled(not Opening.enabled()))
	film.pressed.connect(func() -> void: film.text = Opening.label(Opening.enabled()))
	_menu.add_option(BugPanel.BUTTON_TEXT, "", _bug_panel.open.bind(false))
	# Dans les deux langues : on doit pouvoir revenir en arrière sans lire celle-ci.
	_menu.add_option("Langue / Language : " + Language.LANGUAGES[Language.current].name, "",
			_next_language)
	_menu.dress_options()
	_menu.cover([_challenge_panel, _wardrobe, _sound_panel, _controls_panel, _settings_panel,
			_bug_panel, _update_panel]
			as Array[CanvasLayer])
	if first_time:
		_menu.put_forward(Lessons.COURSES[Lessons.QUICK].mode,
				"Première fois ? Essayez le tutoriel, facultatif.")
	_menu.chosen.connect(func(key: String) -> void:
		_menu.queue_free()
		_menu = null
		first_time = false
		if _keep_saves:
			TrainingMemory.mark_seen()
		_take_choice(key)
		new_island(seed_value))


## Un choix de l'écran de départ ou de fin : un mode de jeu, ou un parcours d'entraînement.
func _take_choice(key: String) -> void:
	var picked := Lessons.course_for(key)
	training = picked != ""
	if training:
		course_key = picked
	else:
		match_mode = key


## Le [clé, nom] d'un parcours, pour les boutons de choix.
func _course_choice(course: String) -> Array:
	return [Lessons.COURSES[course].mode, Lessons.COURSES[course].menu]


## La clé de ce qu'on va jouer.
func _wanted_mode() -> String:
	return Lessons.COURSES[course_key].mode if training else match_mode


## Avant tous les écrans : ils composent leurs textes en se construisant.
func _choose_language() -> void:
	if Language.chosen: # l'écran de départ vient d'être refait par _next_language()
		return
	Language.chosen = true
	if get_tree().current_scene == self:
		Language.apply(Language.load_choice())
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--langue="):
			Language.apply(arg.substr(9))


## Langue suivante, puis l'écran de départ est refait à neuf dans cette langue.
func _next_language() -> void:
	Language.apply(Language.next(Language.current))
	if _keep_saves:
		Language.save_choice(Language.current)
		get_tree().reload_current_scene()


# --- Menu en partie -------------------------------------------------------------

func _build_pause() -> void:
	_pause = PauseMenu.new()
	add_child(_pause)
	_pause.resumed.connect(_close_pause)
	_pause.map_requested.connect(func() -> void:
		_close_pause()
		_hud.toggle_map())
	_pause.controls_requested.connect(_controls_panel.open)
	_pause.sound_requested.connect(_show_sound)
	_pause.quit_requested.connect(_quit_match)


## En pleine partie ou en spectateur, sans autre écran devant.
func _can_pause() -> bool:
	if _pause.visible or _hud == null or client == null or not _hud.visible or _hud.at_end() \
			or _menu != null or (lobby != null and lobby.visible) or _loading.visible:
		return false
	for panel: CanvasLayer in [_wardrobe, _challenge_panel, _sound_panel, _controls_panel,
			_settings_panel, _bug_panel, _update_panel]:
		if panel.visible:
			return false
	return true


func _open_pause() -> void:
	for row: Node in _pause.options.get_children(): # les choix d'affichage du moment
		row.free()
	_add_display_buttons(_pause.options)
	_add_frame_buttons(_pause.options)
	(_pause.options.get_child(-1) as Control).size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_add_mouse_row(_pause.options).size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_update_pause()
	_pause.open()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _close_pause() -> void:
	_pause.close()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _update_pause() -> void:
	_pause.show_stats(client.alive, int(client.me.get("kills", 0)), Hud.clock_text(client.time))


## « Quitter la partie » : en réseau comme un second R ; sinon l'écran de départ.
func _quit_match() -> void:
	_pause.close()
	if mode == Mode.ONLINE:
		_confirm_until = Time.get_ticks_msec() + CONFIRM_MS
		_leave_pressed()
	elif _thread == null and data != null:
		var seed_value := data.seed_value
		_leave_island()
		training = false
		_show_menu(seed_value)


## « P · Personnaliser » devient « Personnaliser » (le raccourci s'affiche à part).
static func _plain(text: String, instead := "") -> String:
	return instead if instead != "" else text.get_slice(" · ", 1)


## « Affichage » (le profil) et, à côté, « Ombres » : gardés ensemble (display_settings.gd).
## « Ombres » reste caché tant qu'on n'a pas le droit de les couper.
func _add_display_buttons(box: VBoxContainer) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	row.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(row)
	var display := Button.new()
	var shade := Button.new()
	for button: Button in [display, shade]:
		button.add_theme_font_size_override("font_size", 24)
		button.focus_mode = Control.FOCUS_NONE
		row.add_child(button)
	display.custom_minimum_size = Vector2(420, 52)
	shade.custom_minimum_size = Vector2(200, 52)
	shade.visible = DisplaySettings.no_shadows_allowed
	var refresh := func() -> void:
		display.text = _quality_text()
		shade.text = _shadows_text()
	refresh.call()
	var keep := func() -> void:
		refresh.call()
		if _keep_saves:
			DisplaySettings.save_choice(quality, DisplaySettings.PATH, shadows)
	display.pressed.connect(func() -> void:
		quality = DisplaySettings.next(quality)
		keep.call())
	shade.pressed.connect(func() -> void:
		shadows = DisplaySettings.toggle_shadows(quality, shadows)
		keep.call())


## « Images par seconde », « Synchro verticale » et « Plein écran » : à effet immédiat.
func _add_frame_buttons(box: Container) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	box.add_child(row)
	var cap := Button.new()
	var sync := Button.new()
	var full := Button.new()
	full.tooltip_text = Fullscreen.LABEL
	for button: Button in [cap, sync, full]:
		row.add_child(button)
	var refresh := func() -> void:
		cap.text = Language.t("Images/s : ") + (Language.t("illimité")
				if frame_cap == DisplaySettings.UNLIMITED else str(frame_cap))
		sync.text = Language.t("Synchro : ") + Language.t(DisplaySettings.ON
				if vsync else DisplaySettings.OFF)
		full.text = Language.t("Plein écran : ") + Language.t(DisplaySettings.ON
				if _fullscreen.on else DisplaySettings.OFF)
	refresh.call()
	_fullscreen.changed.connect(refresh)
	row.tree_exiting.connect(func() -> void: _fullscreen.changed.disconnect(refresh), CONNECT_ONE_SHOT)
	full.pressed.connect(_fullscreen.toggle)
	var keep := func() -> void:
		refresh.call()
		DisplaySettings.apply_frames(frame_cap, vsync)
		if _keep_saves:
			DisplaySettings.save_frames(frame_cap, vsync)
	cap.pressed.connect(func() -> void:
		frame_cap = DisplaySettings.next_cap(frame_cap)
		keep.call())
	sync.pressed.connect(func() -> void:
		vsync = not vsync
		keep.call())


func _add_mouse_row(box: Container) -> MouseRow:
	var row := MouseRow.new()
	row.keeps = _keep_saves
	box.add_child(row)
	return row


func _quality_text() -> String:
	return Language.t("Affichage : ") + Language.t(DisplaySettings.PRESETS[quality].name)


func _shadows_text() -> String:
	return Language.t("Ombres : ") + Language.t(DisplaySettings.ON
			if DisplaySettings.has_shadows(quality, shadows) else DisplaySettings.OFF)


# --- Réseau (docs/reseau.md) -------------------------------------------------

## « Héberger » (host) ou « Rejoindre » : saisie du nom et de l'adresse.
func show_network_form(host: bool) -> void:
	if _must_update({"screen": "host" if host else "join"}):
		return
	_close_menu()
	_open_lobby_screen()
	lobby.show_form(host)


## « Trouver une partie » : un serveur de recherche (docs/serveur.md).
func find_game() -> void:
	if _must_update({"screen": "finder"}):
		return
	_close_menu()
	var screen := FinderScreen.new()
	screen.save_prefs = _keep_saves
	screen.look = func() -> String: return Cosmetics.encode(look)
	screen.left.connect(leave_network)
	screen.wardrobe_requested.connect(_show_wardrobe)
	screen.report_requested.connect(_bug_panel.open.bind(false))
	screen.opened.connect(func(client_link: RoomClient) -> void:
		mode = Mode.ONLINE
		training = false
		_reuse_prepared()
		session = client_link
		session.lobby_changed.connect(_on_lobby_changed, CONNECT_DEFERRED))
	screen.released.connect(func() -> void: # « Changer de serveur »
		if session != null:
			session.close()
			session = null
		_forget_arrival()
		_leave_voyage()
		mode = Mode.OFFLINE)
	lobby = screen
	add_child(screen)
	screen.show_form(false)


func _close_menu() -> void:
	if _menu != null:
		remove_child(_menu)
		_menu.queue_free()
		_menu = null


func _open_lobby_screen() -> void:
	_loading.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if lobby != null:
		lobby.visible = true
		return
	lobby = LobbyScreen.new()
	lobby.save_prefs = _keep_saves
	add_child(lobby)
	lobby.submitted.connect(func(host: bool, name: String, address: String, port: int,
			code: String) -> void:
		if host:
			host_game(name, port)
		else:
			join_game(name, address, port, code))
	lobby.address_typed.connect(_on_address_typed)
	lobby.mode_chosen.connect(func(key: String) -> void: session.send({"k": "mode", "v": key}))
	lobby.start_requested.connect(func() -> void: session.send({"k": "start"}))
	lobby.kick_requested.connect(func(id: int) -> void: session.send({"k": "kick", "id": id}))
	lobby.wardrobe_requested.connect(_show_wardrobe)
	lobby.settings_requested.connect(_show_match_settings)
	lobby.left.connect(leave_network)


## Ouvre la salle sur ce port (chiffrée, fermée par un code), la box avec, et y entre.
func host_game(player_name: String, port := NetRules.DEFAULT_PORT) -> void:
	_close_menu()
	_open_lobby_screen()
	_close_ports()
	var identity := Secure.identity()
	var secret := Invite.new_secret()
	var opened := Room.new()
	opened.thread.threaded = threaded_match
	if opened.open(port, {"secret": secret.hex_encode(), "identity": identity}) != OK:
		lobby.show_form(true, Language.t("Impossible d'ouvrir les ports %d et %d (jeu déjà ouvert ?)")
				% [port, port + NetRules.CERT_PORT_OFFSET])
		return
	room = opened
	_load_match_settings()
	room.set_fighters(MatchSettings.value(match_settings, "players"))
	# L'île déjà préparée dans le menu sert à cette salle, si sa taille convient.
	var isle := Isle.of(_next_seed, _next_settings)
	room.set_isle(isle if _next.pending() and isle.size == MatchSettings.value(match_settings, "map_size")
			else Isle.of(_random_seed(), match_settings))
	_room_port = port
	_invite = {"secret": secret, "print": identity.print, "typed": "", "wrong": ""}
	if upnp_enabled:
		for old in _closing: # sa fermeture ne doit pas emporter la nouvelle ouverture
			old.wait()
		_closing.clear()
		_mapper = PortMapper.new(upnp_factory)
		_mapper.open([port, port + NetRules.CERT_PORT_OFFSET] as Array[int])
	_enter_room(room.local_link(), player_name)
	session.secret = secret.hex_encode()


## Avec un code, l'adresse et le port vides (0) sont ceux du code.
func join_game(player_name: String, address: String, port := NetRules.DEFAULT_PORT,
		code := "") -> void:
	_close_menu()
	_open_lobby_screen()
	var link := EnetLink.new()
	var invite := {}
	var err := OK
	if code != "":
		invite = Invite.decode(code)
		if invite.is_empty():
			lobby.show_form(false, "Code d'invitation incomplet ou mal recopié")
			return
		if address == "" and invite.address == "":
			lobby.show_form(false, "Ce code ne contient pas d'adresse : saisissez celle de l'hôte")
			return
		err = link.connect_invite(invite, address, port)
	else:
		err = link.connect_to(address, port)
	if err != OK:
		lobby.show_form(false, "Connexion impossible : adresse invalide")
		return
	_enter_room(link, player_name)
	session.secret = invite.get("secret", "")
	lobby.show_waiting("Connexion à l'hôte…")


## Le code à donner : adresse saisie par l'hôte, sinon celle de la box, sinon celle de
## Radmin VPN (26.x), sinon celle du réseau local.
func invite_code() -> String:
	if room == null:
		return ""
	return Invite.encode(_invite_address(), _room_port, _invite.secret, _invite.print)


func _invite_address() -> String:
	if _invite.typed != "":
		return _invite.typed
	if _mapper != null and _mapper.ok:
		return _mapper.external
	for found: String in IP.get_local_addresses():
		if found.begins_with(NetRules.RADMIN_PREFIX) and found.count(".") == 3:
			return found
	var local := LobbyScreen.local_addresses()
	return "" if local.is_empty() else local[0]


func _on_address_typed(text: String) -> void:
	if room == null:
		return
	var typed := text.strip_edges()
	var address := typed.trim_suffix(":%d" % _room_port) # « ip:port » collé : le port de la salle
	var valid := address.is_valid_ip_address() and address.count(".") == 3
	_invite.typed = address if valid else ""
	_invite.wrong = "" if valid else typed
	_show_invite()


## Le code, jusqu'où il porte et l'état de la box, sur l'écran de l'hôte. Textes courts :
## tout doit tenir à l'écran.
func _show_invite() -> void:
	if room == null or lobby == null:
		return
	if _mapper != null and not _mapper.done:
		lobby.show_invite("", "Ouverture du port sur votre box…", false)
		return
	var ports := Language.t("%d et %d") % [_room_port, _room_port + NetRules.CERT_PORT_OFFSET]
	var failed := _mapper != null and not _mapper.ok
	var shared := failed and _mapper.why == "private" # double box ou CGNAT : Radmin seulement
	var reach := PortMapper.reach(_invite_address())
	var lines := PackedStringArray()
	var trouble: bool = _invite.wrong != ""
	if trouble:
		lines.append(Language.t("« %s » : adresse mal saisie (ex. 93.184.216.34), pas dans le code.")
				% _invite.wrong)
	if reach == "radmin":
		lines.append(Language.t("Code pour Radmin VPN : vos amis doivent avoir rejoint votre réseau Radmin."))
	elif shared:
		trouble = true
		lines.append(Language.t("RÉSEAU LOCAL SEULEMENT : ce code ne marche pas par Internet."))
		lines.append(Language.t(PortMapper.FAILURES.private) + Language.t(" Utilisez Radmin VPN."))
	else:
		if reach == "local":
			trouble = true
			lines.append(Language.t("RÉSEAU LOCAL SEULEMENT : saisissez votre adresse publique (ou Radmin), "
					+ "puis Entrée."))
		elif _invite.typed == "" and _mapper != null and _mapper.ok:
			lines.append(Language.t("Port ouvert : vos amis peuvent vous rejoindre par Internet."))
		else:
			lines.append(Language.t("Code pour Internet : il marche si les ports UDP %s sont redirigés vers ce PC.")
					% ports)
		if failed:
			trouble = true
			lines.append(Language.t(PortMapper.FAILURES[_mapper.why]))
			lines.append(Language.t("Redirigez les ports UDP %s vers ce PC, ou utilisez Radmin VPN.") % ports)
	lobby.show_invite(invite_code(), "\n".join(lines), trouble,
			failed or reach == "local" or _invite.wrong != "",
			"Adresse Radmin (26.…), puis Entrée" if shared else "")


func _close_ports() -> void:
	if _mapper != null:
		_mapper.close()
		_closing.append(_mapper)
		_mapper = null


func _enter_room(link: RefCounted, player_name: String) -> void:
	mode = Mode.ONLINE
	_reuse_prepared()
	training = false
	session = RoomClient.new(link, player_name, Cosmetics.encode(look))
	# Différé : le message peut arriver au milieu d'une image de jeu.
	session.lobby_changed.connect(_on_lobby_changed, CONNECT_DEFERRED)


## La salle a changé, ou la partie est finie et l'on y revient.
func _on_lobby_changed() -> void:
	if session == null or session.in_match:
		return
	if client != null:
		_leave_match()
	lobby.visible = true
	lobby.show_room(session.players, session.me, session.mode,
			_room_port if room != null else 0, session.fighters)
	_show_invite()
	_show_crew()


## En ligne, la partie préparée dans le menu ne servira pas ; son île, si.
func _reuse_prepared() -> void:
	if early_island and not _sea.pending():
		_sea_isle = Isle.of(_next_seed, _next_settings) if _next.pending() else {}
		var idle := _sea
		_sea = _next
		_next = idle
	_next.discard()


## À chaque image dans la salle : génère l'île de la prochaine partie, et le navire en fait le tour.
func _update_voyage() -> void:
	if not early_island or lobby == null or not lobby.visible or client != null or session.me < 0 \
			or session.in_match or (room != null and room.state != Room.State.LOBBY):
		return
	_dig_island()
	if not sail_lobby or session.about_to_start():
		return
	if _voyage != null:
		_voyage.panel_share = lobby.panel_share()
	var wanted: Dictionary = session.isle
	if _moored.is_empty() or _wardrobe.visible or _settings_panel.visible:
		_stop_boarding()
		return
	# Bâtir une île est long : une seule fois, pour la bonne. Déjà bâtie, elle sert tout de suite.
	if _moored.get("view") == null and not wanted.is_empty() and not Isle.fits(_moored.data, wanted):
		_ahead.cancel()
		_stop_boarding()
		return
	# L'écran de chargement d'abord.
	if _boarding == 0:
		_steps = LoadSteps.new()
		_loading.open("Le navire prend la mer…" if _voyage == null else "Cap sur l'île de la prochaine partie…")
	_boarding += 1
	if _boarding <= COVERED_FRAMES:
		return
	_sink_voyage() # une seule île à la fois en mémoire
	if _view_ready(_moored.data, _moored.get("view")):
		_board()


## Garde un fil au travail tant que l'île de la prochaine partie n'est pas prête.
func _dig_island() -> void:
	var wanted: Dictionary = session.isle
	if _sea.pending() and not wanted.is_empty() and _sea_isle != wanted:
		_sea.discard() # une autre île a été annoncée
	var made := _sea.collect()
	if not made.is_empty():
		if _moored.get("view") != null:
			_moored.view.free()
		_moored = made
	if _sea.pending() or not _at_hand(wanted).is_empty():
		return
	if wanted.is_empty() and (not sail_lobby or _voyage != null or not _moored.is_empty()):
		return
	_sea_isle = wanted
	var isle := wanted if not wanted.is_empty() else Isle.of(_random_seed(), MatchSettings.defaults())
	var stop := []
	var steps := LoadSteps.new()
	_sea.prepare([], _generate.bind(isle.seed, 0, "", "", 1, Isle.settings(isle), 0, stop, "", steps), stop, steps)


## Cette île, si elle est déjà là : {data, map, view (peut-être)}, sinon {}.
func _at_hand(isle: Dictionary) -> Dictionary:
	for place: Dictionary in [_around, _moored]:
		if Isle.fits(place.get("data"), isle):
			return place
	return {}


func _board() -> void:
	var next := _moored
	_moored = {}
	_boarding = 0
	var view: Node3D = next.get("view")
	if view == null:
		view = _ahead.take(next.data, DisplaySettings.resolve(quality, shadows))
	_around = {"data": next.data, "map": next.get("map")}
	_voyage = VoyageView.new()
	add_child(_voyage)
	_voyage.panel_share = lobby.panel_share()
	_voyage.setup(next.data, view)
	_sound.sail(next.data, _voyage.ship, _voyage.sky())
	_loading.visible = false
	_show_crew()


func _show_crew() -> void:
	lobby.scenery = _voyage != null
	if _voyage != null and session.me >= 0:
		_voyage.crew.show_crew(VoyageView.CrewView.aboard(session.players, session.me, session.team_ids()),
				session.players[session.me].id)


## Le navire et son île s'en vont : une partie commence, ou l'on quitte la salle.
func _leave_voyage() -> void:
	_sea.discard()
	if _moored.get("view") != null:
		_moored.view.free()
	_moored = {}
	_stop_boarding()
	_sink_voyage()


## L'embarquement n'aura pas lieu tout de suite : l'écran de chargement s'en va.
func _stop_boarding() -> void:
	if _boarding > 0:
		_loading.visible = false
	_boarding = 0


func _sink_voyage() -> void:
	_around = {}
	if lobby != null:
		lobby.scenery = false
	if _voyage != null:
		_sound.detach()
		remove_child(_voyage)
		_voyage.queue_free()
		_voyage = null


## La vue du navire passe à la partie : même île, déjà bâtie.
func _keep_view(isle: Dictionary) -> void:
	_drop_built()
	if _voyage != null and Isle.fits(_around.get("data"), isle):
		_built = _voyage.release_view()


func _drop_built() -> void:
	if _built != null:
		_built.free()
		_built = null


## Démonte la partie en réseau, sans quitter la salle.
func _leave_match() -> void:
	_forget_arrival()
	client = null
	_link = null
	server = null
	if _thread == null:
		if sail_lobby and _view_script != null and _view != null: # le navire quitte l'île où l'on vient de jouer
			remove_child(_view)
			_moored = {"data": data, "view": _view}
			_view = null
		_free_island()
	_loading.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Quitte la salle ou la partie. Chez l'hôte, la salle ferme pour tout le monde.
func leave_network(why := "") -> void:
	var was_host := room != null
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
	_leave_voyage()
	if session != null:
		session.close()
		session = null
	_settings_panel.close()
	if room != null:
		room.close()
		room = null
	_close_ports()
	client = null
	server = null
	_link = null
	_forget_arrival()
	_free_island()
	_controls_panel.close()
	_challenge_panel.close()
	_wardrobe.close()
	_loading.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	mode = Mode.OFFLINE
	if why != "":
		_open_lobby_screen()
		lobby.show_form(was_host, why)
		return
	if lobby != null:
		remove_child(lobby)
		lobby.queue_free()
		lobby = null
	_show_menu(_start_seed)


## À chaque image en réseau : la salle, puis le passage à la partie.
func _online_process(delta: float) -> void:
	if room != null:
		room.poll()
	if _mapper != null and not _mapper.done and _mapper.poll():
		_show_invite()
	session.update()
	if session.over():
		# Serveur de recherche passé à une version plus récente : la prendre, puis y revenir.
		var back := {}
		if session.refused == "version" and session.has_method("go_home"):
			back = {"screen": "finder", "server": session.server_key,
					"group": session.code if session.code != "" else session.rejoin}
		leave_network(NetRules.REFUSALS[session.refused] if session.refused != ""
				else ("L'hôte a fermé la salle" if session.closed
				else (session.lost_why if session.lost_why != "" else "Connexion perdue ou impossible")))
		if not back.is_empty():
			_update_to(back)
		return
	# Un nouvel accueil (invité figé pendant la fin et la relance) : l'ancienne partie part.
	if client != null and session.game != _game:
		_leave_match()
	if (_thread != null and _thread.is_alive()) or (not _arrived.is_empty() and not _view_ready(_arrived.data, _built)):
		if client != null:
			client.update(delta)
		return
	if _thread != null:
		var result: Dictionary = _thread.wait_to_finish()
		_thread = null
		if room != null and result.server != null:
			if room.state == Room.State.STARTING:
				server = result.server
				room.begin(server)
				_arrived = result
		elif session.in_match and client != null:
			_arrived = result
		else:
			_back_to_lobby()
		return
	if not _arrived.is_empty() and (room == null or room.state == Room.State.LOBBY): # l'hôte attend son accueil, plus bas
		_land()
		return
	_update_voyage()
	if room != null and room.state == Room.State.STARTING:
		var seeds := MatchServer.draw_seeds() # secret, public
		_prepare_online(room.isle.seed, seeds[0], room.mode, room.humans(),
				match_settings.duplicate(), seeds[1])
		return
	if session.in_match and client == null:
		client = MatchClient.new()
		_game = session.game
		var link := session.match_link()
		client.setup(link, null)
		client.my_look = Cosmetics.encode(look)
		client.my_elo = elo
		client.update(0.0)
		if client.my_id == 0:
			client = null
			return
		_link = link
		if room != null:
			_land()
		else:
			_prepare_online(client.island_seed, 0, client.mode, 0, client.settings)
		return
	if room != null and server != null:
		_late = minf(_late + delta, Rules.TICK * MAX_TICKS)
		# Tous les tics dus d'un coup : à moins de 20 images par seconde chez l'hôte, un seul par
		# image ralentirait la partie de tout le monde.
		var due := floori(_late / Rules.TICK)
		if due > 0 and room.state != Room.State.LOBBY and not room.busy():
			_late -= due * Rules.TICK
			room.tick(due)


## Le décor d'une île se bâtit dans un fil : sur place, il figerait l'écran de chargement et, en réseau, la connexion ;
## l'hôte et ses invités se croiraient partis (NetRules.TIMEOUT_MIN_MS). À demander à chaque image : le lance s'il le
## faut, puis dit quand il est prêt et que plus rien n'est en construction. built : ce décor, s'il est déjà bâti, ou null.
func _view_ready(island: IslandData, built: Node3D) -> bool:
	var needed := built == null and _view_script != null
	if needed and _ahead.holds(island, DisplaySettings.resolve(quality, shadows)):
		return not ViewMaker.working()
	_ahead.cancel() # celui d'une autre île, ou d'un autre affichage
	if ViewMaker.working():
		return false
	_ahead.drop()
	if needed:
		_ahead.start(_new_view(), island)
	return not needed


## L'île et son décor sont prêts : y débarquer, sauf si la partie s'est arrêtée entre-temps.
func _land() -> void:
	var isle := _arrived
	_arrived = {}
	if session.in_match and client != null:
		_show_island(isle.data, isle.map)
		session.send({"k": "ready"})
	else:
		_back_to_lobby()


## La partie s'est arrêtée pendant le chargement.
func _back_to_lobby() -> void:
	_drop_built()
	lobby.visible = true
	_loading.visible = false


## Le décor en train ne servira pas, sauf celui de la partie seul encore en attente (retour au menu sans être entré en salle).
func _forget_arrival() -> void:
	_arrived = {}
	if not _ahead.holds(_next.peek().get("data"), DisplaySettings.resolve(quality, shadows)):
		_ahead.cancel()


## Génère l'île (et, chez l'hôte, la partie) dans le fil.
## settings : chez l'hôte les siens, chez l'invité ceux reçus de l'hôte (bornés).
func _prepare_online(seed_value: int, match_seed: int, rules_mode: String, humans: int,
		settings: Dictionary, public_seed := 0) -> void:
	var isle := Isle.of(seed_value, settings)
	var ready := _at_hand(isle)
	_keep_view(isle)
	var finish := _finish_match.bind(match_seed, rules_mode, maxi(humans, 1), settings, public_seed)
	var coming: Thread = _sea.take_then(finish) if ready.is_empty() and _sea_isle == isle else null
	_leave_voyage()
	lobby.visible = false
	_settings_panel.close()
	_controls_panel.close()
	_wardrobe.close()
	_loading.open("Génération de l'île…")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_steps = _sea.steps
	_thread = coming
	if _thread == null:
		_steps = LoadSteps.new()
		_thread = Thread.new()
		if ready.is_empty():
			_thread.start(_generate.bind(seed_value, match_seed, rules_mode, "", maxi(humans, 1),
					settings, public_seed, [], "", _steps))
		else:
			_steps.tell(1.0, "island")
			_thread.start(func() -> Dictionary: return finish.call(ready))


## Exécuté dans le fil : l'île a été générée pendant l'attente ; chez l'hôte, reste la partie.
func _finish_match(prepared: Dictionary, match_seed: int, rules_mode: String, humans: int,
		settings: Dictionary, public_seed: int) -> Dictionary:
	var island: IslandData = prepared.data
	var rules := MatchSettings.clean(settings)
	if island.settings != rules: # le fil qui bâtit son décor les lit peut-être
		island.settings = rules
	var host: MatchServer = null if match_seed == 0 \
			else _host(island, match_seed, rules_mode, "", humans, public_seed)
	return {"data": island, "map": prepared.map, "server": host}


func _load_match_settings() -> void:
	match_settings = MatchSettings.load_settings()


## Depuis l'écran de départ, et chez l'hôte depuis la salle.
func _show_match_settings() -> void:
	if _keep_saves:
		_load_match_settings()
		_settings_panel.path = MatchSettings.active_path()
	_settings_panel.open(match_settings)


func _on_settings_changed(chosen: Dictionary) -> void:
	match_settings = chosen
	if room != null:
		room.set_fighters(MatchSettings.value(chosen, "players"))
		if room.state == Room.State.LOBBY:
			room.set_isle(Isle.of(room.isle.seed, chosen))


func _show_sound() -> void:
	_sound_panel.open(_sound.values)


## En ligne, tous à la même version : une mise à jour en attente passe d'abord. Les données
## seules se prennent d'office puis le jeu revient à « wanted » ; le programme entier est
## redemandé. Sans réseau ou sans annonce, rien n'est demandé.
func _must_update(wanted: Dictionary) -> bool:
	if _updater.update.is_empty():
		return false
	_after_update = wanted
	if _updater.ready_data:
		_apply_update(wanted)
	else:
		_update_panel.open(_updater.update, true)
		if _updater.data_only():
			_updater.install()
	return true


## Cherche la nouvelle version sans attendre la prochaine lecture de l'annonce.
func _update_to(wanted: Dictionary) -> void:
	if _updater.update.is_empty() and _updater.usable():
		await _updater.look()
	_must_update(wanted)


## Données : téléchargées en silence, même en pleine partie. Programme entier : proposé à
## l'écran de départ seulement, jamais par-dessus une partie ou une salle.
func _on_update_found(update: Dictionary) -> void:
	if _updater.data_only():
		_updater.install()
	elif _menu != null and not _bug_panel.visible:
		_update_panel.open(update)


func _on_updated(problem: String) -> void:
	if problem != "" or _updater.ready_data: # données : appliquées dès que possible (_process)
		if not _update_panel.visible:
			_after_update = {}
		return
	# Le programme sur le disque a changé : ne plus rien y lire, repartir aussitôt.
	_update_panel.restarting(_updater.update)
	for k in 2: # le temps qu'il s'affiche (process_frame : vient aussi fenêtre réduite)
		await get_tree().process_frame
	var failure := _updater.restart()
	if failure == "":
		get_tree().quit()
	else:
		_update_panel.failed(failure, failure == Updater.STUCK)


## Un moment où redémarrer ne coupe rien : l'écran de départ sans panneau ouvert, ou
## l'accueil du serveur de recherche (entre deux parties). Jamais en partie, ni dans la salle
## d'un hôte (son code ne survivrait pas), ni pendant une saisie.
func _can_apply() -> bool:
	for panel: CanvasLayer in [_wardrobe, _challenge_panel, _sound_panel, _controls_panel,
			_settings_panel, _bug_panel]:
		if panel.visible:
			return false
	if _menu != null:
		return true
	return session != null and session.has_method("go_home") and not session.in_match \
			and session.state == "home" and lobby != null and lobby.visible


## Quelques secondes : note où l'on est, quitte, relance. « state » vide : le déduire.
func _apply_update(state := {}) -> void:
	if _restarting:
		return
	_restarting = true
	if state.is_empty() and session != null and session.has_method("go_home"):
		state = {"screen": "finder", "server": session.server_key,
				"group": session.code if session.code != "" else session.rejoin}
	if _keep_saves and not state.is_empty():
		Resume.save(state)
	_update_panel.restarting(_updater.update)
	await get_tree().create_timer(1.0).timeout # le temps de le lire
	if session != null:
		session.close() # le serveur nous retire tout de suite du groupe
	_updater.restart()
	get_tree().quit()


## Après le redémarrage : le même écran, le même serveur, le même groupe.
func _resume(state: Dictionary) -> void:
	var play: Variant = state.get("play")
	var screen: Variant = state.get("screen")
	if typeof(play) == TYPE_STRING and (Rules.MODES.has(play) or Lessons.course_for(play) != ""):
		_close_menu()
		_take_choice(play)
		new_island(_start_seed)
	elif screen == "host" or screen == "join":
		show_network_form(screen == "host")
	elif screen == "finder":
		find_game()
		var server_key: Variant = state.get("server")
		if typeof(server_key) != TYPE_STRING or server_key == "":
			return
		lobby.connect_to(server_key)
		var group: Variant = state.get("group")
		if session != null and typeof(group) == TYPE_STRING:
			session.rejoin = group


## La partie en cours, pour un rapport de bogue : ni nom, ni adresse, ni code d'invitation.
func _bug_facts() -> Dictionary:
	return {
		"réseau": NetRules.PROTOCOL,
		"île": data.seed_value if data != null else _start_seed,
		"mode": Mode.keys()[mode],
		"mode de jeu": TrainingServer.MODE if training else match_mode,
		"réglages": match_settings,
		"affichage": quality,
		"langue": Language.current,
	}


func _show_wardrobe() -> void:
	_wardrobe.open(look)


func _on_look_changed(chosen: Dictionary) -> void:
	look = chosen
	if _keep_saves:
		Cosmetics.save_look(look)
	if session != null and not session.in_match:
		session.set_profile(session.players[session.me].name if session.me >= 0 else "",
				Cosmetics.encode(look))


## Quitte l'entraînement pour l'écran de départ.
func _quit_training() -> void:
	if _thread != null or not training:
		return
	var seed_value := data.seed_value
	_leave_island()
	training = false
	_show_menu(seed_value)


func _show_challenges() -> void:
	_challenge_panel.open(challenges)


func _random_seed() -> int:
	return _rng.randi_range(1, 999999)


## Remplace l'île courante par celle de ce numéro. Sans effet si une génération est déjà
## en cours.
func new_island(seed_value: int) -> void:
	if _thread != null:
		return
	if _keep_saves: # le fichier a pu être modifié à la main
		_load_match_settings()
	if mode == Mode.OFFLINE and seed_value == _next_seed and _next_ready():
		_take_next()
		return
	_next.discard()
	_ahead.cancel()
	_leave_island()
	var match_seed := _random_seed() if mode == Mode.OFFLINE else 0
	_steps = LoadSteps.new()
	_awaited = null
	_thread = Thread.new()
	_thread.start(_generate.bind(seed_value, match_seed,
			_wanted_mode(), crown_memory, 1,
			{} if training else match_settings.duplicate(), 0, [], "", _steps))


func _leave_island() -> void:
	_controls_panel.close()
	_challenge_panel.close()
	_wardrobe.close()
	_sound_panel.close()
	_settings_panel.close()
	_free_island()
	_loading.open("Génération de l'île…")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Une île au hasard : celle préparée pendant l'écran de fin, s'il y en a une.
func _next_island() -> void:
	if _thread != null:
		return
	if _updater.ready_data: # la partie est finie : c'est le moment
		_apply_update({"play": _wanted_mode()})
		return
	if _keep_saves:
		_load_match_settings()
	if _next_ready():
		_take_next()
	else:
		new_island(_random_seed())


## Une partie est-elle préparée, avec les réglages qu'il faut ?
func _next_ready() -> bool:
	return _next.pending() and _next_settings == (MatchSettings.defaults() if training else match_settings)


func _take_next() -> void:
	if not _ahead.holds(_ahead.island, DisplaySettings.resolve(quality, shadows)):
		_ahead.cancel() # l'affichage a changé : ne pas attendre l'ancien décor
	_leave_island()
	var wanted := _wanted_mode()
	_steps = _next.steps
	_awaited = _next.peek().get("data")
	_thread = _next.take([wanted, crown_memory],
			_rehost.bind(_random_seed(), wanted, crown_memory))


## Exécuté dans le fil : le mode ou la couronne ont changé depuis la préparation.
func _rehost(prepared: Dictionary, match_seed: int, rules_mode: String, crowned: String) -> Dictionary:
	prepared.server = _host(prepared.data, match_seed, rules_mode, crowned)
	return prepared


func _host(island: IslandData, match_seed: int, rules_mode: String, crowned: String,
		humans := 1, public_seed := 0) -> MatchServer:
	var course := Lessons.course_for(rules_mode)
	var host: MatchServer = TrainingServer.new() if course != "" else MatchServer.new()
	if course != "":
		(host as TrainingServer).course_key = course
	host.beach_choice = beach_choice and course == ""
	host.start(island, match_seed, humans, rules_mode, crowned, public_seed)
	return host


## Exécuté dans le fil : aucune manipulation de la scène ici.
## kept : le fichier où cette île est peut-être déjà rangée (island_store.gd).
func _generate(seed_value: int, match_seed: int, rules_mode: String, crowned: String,
		humans := 1, settings := {}, public_seed := 0, stop := [], kept := "", steps := LoadSteps.new()) -> Dictionary:
	var island := IslandStore.fetch(kept, seed_value, settings, stop, steps.tell.bind("island"))
	if island == null: # abandonnée en route
		return {}
	steps.tell(1.0, "island") # relue du disque, elle n'a rien dit
	# La carte se peint à côté pendant que le serveur se prépare : les deux ne font que lire l'île.
	var painter: Thread = null
	if _view_script != null:
		painter = Thread.new()
		painter.start(Callable(_view_script, "map_image").bind(island))
	var host: MatchServer = null
	if match_seed != 0:
		host = _host(island, match_seed, rules_mode, crowned, humans, public_seed)
	var map: Image = null if painter == null else painter.wait_to_finish()
	steps.tell(1.0, "match")
	return {"data": island, "map": map, "server": host}


## En refermant les commandes, les écrans à boutons gardent la souris.
func _on_controls_closed() -> void:
	if (_hud != null and _hud.at_end()) \
			or _pause.visible \
			or (training and server != null and (server as TrainingServer).lesson_state().finished):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(delta: float) -> void:
	_frames += 1
	if _frames == BOOTED_FRAMES and _keep_saves:
		Boot.confirm()
	if _updater.ready_data and _can_apply():
		_apply_update(_after_update)
	if _restarting:
		return
	if player != null: # en partie, le jeu continue : mon personnage s'arrête
		var landing := client != null and not client.landing.is_empty()
		if _pause.visible:
			if _hud == null or _hud.at_end(): # la partie a fini derrière le menu
				_pause.close()
			elif client != null:
				_update_pause()
		player.input_blocked = _controls_panel.visible or landing or _pause.visible
		if _hud != null:
			_hud.visible = not landing
		if _landing_screen != null:
			_landing_screen.blocked = _controls_panel.visible or _bug_panel.visible
	_update_ambience(delta)
	_work_ahead()
	_pace(_thread != null or not _arrived.is_empty() or _boarding > 0)
	_tell_loading()
	if _notice.visible and Time.get_ticks_msec() > _confirm_until:
		_notice.visible = false
	if mode == Mode.ONLINE:
		if session != null:
			_online_process(delta)
		return
	if _thread != null:
		if _made.is_empty() and not _thread.is_alive():
			_made = _thread.wait_to_finish()
		# Le décor aussi se bâtit dans un fil, ou s'y achève : sur place, il figerait l'écran de chargement.
		if not _made.is_empty() and _view_ready(_made.data, null):
			var result := _made
			_made = {}
			_awaited = null
			_thread = null
			server = result.server
			_show_island(result.data, result.map)
		return
	if _runner != null:
		_runner.advance(delta)


## Dit à l'écran de chargement où en est vraiment la partie.
func _tell_loading() -> void:
	if not _loading.visible:
		return
	var isle: IslandData = _awaited
	var built := _built
	if _boarding > 0:
		isle = _moored.data
		built = _moored.get("view")
	elif not _made.is_empty():
		isle = _made.data
	elif mode == Mode.ONLINE:
		isle = _arrived.get("data")
	_steps.tell(1.0 if built != null else _ahead.share(isle), "view")
	if _boarding > 0 or not _made.is_empty() or not _arrived.is_empty(): # l'île est là, reste son décor
		_steps.tell(1.0, "island")
		_steps.tell(1.0, "match")
	if _boarding > 0: # sur le navire, rien d'autre à préparer
		_steps.tell(1.0, "warm")
	if is_instance_valid(_warmup):
		for step: String in LoadSteps.SHARES:
			_steps.tell(_warmup.share() if step == "warm" else 1.0, step)
	_loading.tell(_steps.total())


## Pendant qu'une île se prépare, l'écran est presque fixe : le dessiner moins souvent laisse le processeur à ce travail.
func _pace(waiting: bool) -> void:
	if waiting and _usual_fps < 0:
		_usual_fps = Engine.max_fps
		Engine.max_fps = DisplaySettings.WAITING_FPS
	elif not waiting and _usual_fps >= 0:
		Engine.max_fps = _usual_fps
		_usual_fps = -1
	if waiting:
		@warning_ignore("integer_division")
		ViewMaker.serve(1000 / DisplaySettings.WAITING_FPS)


## Heure et météo suivent le temps du serveur, sans à-coups entre deux instantanés.
func _update_ambience(delta: float) -> void:
	if _ambience == null or player == null:
		return
	_clock += delta
	if client != null and client.winner_id == 0: # l'écart se rattrape : le vent de la montagne se joue à la demi-seconde
		var late: float = client.time - _clock
		_clock += late * (1.0 if absf(late) > CLOCK_JUMP else minf(delta * CLOCK_PULL, 1.0))
	player.clock = _clock
	var camera := get_viewport().get_camera_3d()
	var eye := camera.global_position if camera != null else player.global_position
	_ambience.update(_clock, delta, player.global_position, eye)
	_lights.update(delta, eye, _ambience.sky_now, _view.environment.fog_density)


func _physics_process(delta: float) -> void:
	if client == null or player == null:
		return
	var landing := not client.landing.is_empty()
	_waiting_label.visible = mode == Mode.ONLINE and client.time <= 0.0 and not landing
	var me: Dictionary = client.me
	# En réseau, rien ne bouge tant que la partie n'a pas commencé : le serveur ramènerait.
	player.controls_enabled = me.alive and client.winner_id == 0 and not _waiting_label.visible \
			and not landing \
			and not (training and (server as TrainingServer).lesson_state().finished)
	player.healing = me.heal_left > 0.0
	player.combat = me.duplicate()
	player.loot_items = client.loot.values()
	player.pickable = Interaction.can_pick(me, player.loot_items, player.global_position)
	var seen := client.bodies()
	player.targets = seen # avant aim_direction() : la visée s'y règle
	if player.controls_enabled:
		client.send_move(player.move_dir, player.wants_run, player.aim_direction(),
				player.wants_attack, player.global_position,
				player.wants_block, player.crouching, player.gliding)
	var near := PackedVector3Array()
	if player.controls_enabled:
		for at in seen:
			if player.global_position.distance_squared_to(at) < 9.0:
				near.append(at)
	player.blockers = near
	if player.controls_enabled and DragonWind.threatens(data.dragon, player.global_position, _clock):
		_hud.tell_gust()
	if _island_warning and player.controls_enabled: # pas sous l'écran d'arrivée, qui le masquerait
		_island_warning = false
		_hud.warn_island()
	client.update(delta)
	_spectator.follow(delta)
	if _view.has_method("set_open_chests"):
		_view.set_open_chests(client.open_chests)


## De quoi lancer vite : le décor de la prochaine partie pendant l'écran de départ, puis l'île du prochain
## lancement.
func _work_ahead() -> void:
	if not prepare_ahead:
		return
	var made := _next.peek()
	if _menu != null and _ahead.busy() and not made.is_empty() \
			and not _ahead.holds(made.data, DisplaySettings.resolve(quality, shadows)):
		_ahead.cancel()
	var free := _opening == null and mode == Mode.OFFLINE and _thread == null and not ViewMaker.working()
	if _menu != null and free and _view_script != null and not made.is_empty() \
			and not _ahead.holds(made.data, DisplaySettings.resolve(quality, shadows)):
		_ahead.start(_new_view(), made.data)
	elif _keep_islands and not _spare_made and free and (_view != null or not made.is_empty()):
		_spare_made = true
		var stop := []
		_spare.prepare([], _make_spare.bind(_random_seed(), match_settings.duplicate(), stop), stop)


## Exécuté dans le fil.
static func _make_spare(seed_value: int, settings: Dictionary, stop: Array) -> Dictionary:
	var island := IslandStore.fetch("", seed_value, settings, stop)
	if island != null:
		IslandStore.keep(IslandStore.SPARE, island)
	return {}


## Au lancement, l'île rangée au lancement précédent s'il y en a une pour ces réglages.
func _spare_seed(otherwise: int) -> int:
	if _keep_islands:
		var kept := IslandStore.peek(IslandStore.SPARE)
		if not kept.is_empty() and IslandStore.holds(IslandStore.SPARE, kept.seed, match_settings):
			return kept.seed
	return otherwise


## L'île à l'écran, avec l'affichage choisi.
func _build_view(island: IslandData) -> Node3D:
	ViewMaker.settle()
	var view := _new_view()
	add_child(view)
	view.build(island)
	return view


## Une fois le décor bâti : build() vide la vue de tout ce qu'elle contenait.
func _sharpen() -> void:
	if _keep_saves and _view_script != null and not _view.has_node(Sharpness.NAME):
		var sharpness := Sharpness.new()
		sharpness.setup(_view.display.scale)
		_view.add_child(sharpness)


## Une vue vide, à l'affichage choisi, et l'écran réglé pour elle.
func _new_view() -> Node3D:
	var view: Node3D = _view_script.new()
	view.display = DisplaySettings.resolve(quality, shadows)
	get_viewport().scaling_3d_scale = view.display.scale
	MistPuffs.share = view.display.puff_share
	Decor.size_people(view.display.people_pictures)
	SiteModel.size_pictures(view.display.place_pictures)
	NatureModel.size_pictures(view.display.place_pictures)
	get_viewport().msaa_3d = view.display.msaa
	return view


func _show_island(island: IslandData, map: Image) -> void:
	data = island
	if _built == null:
		_built = _ahead.take(island, DisplaySettings.resolve(quality, shadows))
	if _built != null:
		_view = _built
		_built = null
		add_child(_view)
	elif _view_script != null:
		_view = _build_view(data)
	else:
		push_warning("island_view.gd absent ou invalide : l'île n'est pas affichée.")
		_view = Node3D.new()
		add_child(_view)
	_sharpen()
	_add_missing_lights()

	if mode == Mode.OFFLINE:
		# L'écran de l'entraînement lit son serveur à chaque image : pas de fil pour lui.
		_runner = MatchRunner.new(server, 1, MAX_TICKS, threaded_match and not training)
		_link = _runner
		client = MatchClient.new()
		client.setup(_link, data)
		client.my_look = Cosmetics.encode(look)
		client.my_elo = 0 if training else elo
		if not training: # avant le premier tic : les bots naissent à la bonne force
			server.declare_elo(1, elo)
		server.snapshot_ticks = 1
		client.view_delay = OFFLINE_DELAY
		client.pace = null
		if not training: # ni records, ni défis, ni couronne, ni partie préparée
			_follow_result()
	elif client != null: # en réseau : les défis seuls
		_follow_online_challenges()
	if client != null:
		client.data = data
		client.update(0.0) # accueil et position de départ
		if not training:
			_follow_rating()


	player = Player.new()
	player.data = data
	player.allow_fly = mode == Mode.WALK
	player.online_camera = client != null and mode != Mode.OFFLINE
	add_child(player)
	player.set_look(look)
	var start := data.spawns[_rng.randi_range(0, data.spawns.size() - 1)]
	if client != null and client.fix_pos != null:
		start = client.fix_pos
	var look := Vector3(0, data.castle_y, 0)
	if training:
		look = (server as TrainingServer).look_at_start()
	player.place(start + Vector3.UP * 0.3, look)

	if client != null:
		_match_view = MatchView.new()
		if training:
			_match_view.bodies = TrainingServer.BODIES
		add_child(_match_view)
		_match_view.setup(data, client, player)
		var meteor_view := MeteorView.new()
		_match_view.add_child(meteor_view)
		meteor_view.setup(data, client)
		_match_view.speech.mode = talk
		_match_view.speech.keep_saves = _keep_saves
		_match_view.speech.spoke.connect(_sound.speak)
		_match_view.work.hammered.connect(_sound.anvil)
		player.action_requested.connect(client.send_action)
		player.ping_requested.connect(client.send_ping)
		client.position_fixed.connect(_on_position_fixed)
		_boss_news.clear()
		if not training:
			client.boss_beaten.connect(_on_boss_beaten)
		client.gates_opened.connect(_on_gates_opened)
		if client.gates_open:
			_on_gates_opened()

	if _view_script != null:
		var weather := Weather.new()
		weather.setup(data.seed_value, client.match_seed if client != null else 0,
				data.settings)
		_clock = client.time if client != null else 0.0
		_ambience = Ambience.new()
		add_child(_ambience)
		_ambience.setup(data, _view, weather)
		_lights = LightsView.new()
		add_child(_lights)
		_lights.setup(data, _view.display)

	_sound.attach(data, client, player, _ambience)

	if _view_script != null:
		_wildlife = WildlifeView.new()
		add_child(_wildlife)
		_wildlife.setup(data, client, player, _ambience, _view.display)
		_wildlife.took_off.connect(_sound.flush)

	_hud = Hud.new()
	_hud.can_choose = mode == Mode.OFFLINE
	_hud.training = training
	if mode == Mode.ONLINE:
		_hud.restart_help = Language.t("{restart} (deux fois) : arrêter la partie") if room != null \
				else Language.t("{restart} (deux fois) : quitter")
		_hud.replay_hint = "{restart} : ramener tout le monde à la salle" if room != null \
				else "Retour à la salle d'attente dans un instant — {restart} : quitter"
	if session != null and session.has_method("go_home"): # serveur de recherche
		_hud.replay_hint = "{restart} : revenir à la recherche de partie (groupe gardé)"
	_hud.extra_choices = [_course_choice(Lessons.FULL)] # une seule entrée : l'écran est chargé
	_hud.mode_chosen.connect(_on_mode_chosen)
	_hud.challenges_requested.connect(_show_challenges)
	_hud.banner_called.connect(_sound.announce)
	add_child(_hud)
	if _match_view != null:
		_hud.ground = _match_view.speech.director.ground
	_hud.setup(data, player, map, client)
	_island_warning = client != null and not client.island_matches()
	if client != null:
		_spectator = Spectator.new()
		add_child(_spectator)
		_spectator.setup(client, player, _hud)
	if training:
		_training_panel = TrainingPanel.new()
		add_child(_training_panel)
		_training_panel.setup(server as TrainingServer, player)
		_training_panel.quit_requested.connect(_quit_training)
		_training_panel.mode_chosen.connect(_on_mode_chosen)
	if client != null:
		_landing_screen = LandingScreen.new()
		add_child(_landing_screen)
		_landing_screen.setup(data, map, client)
		if not training:
			_landing_screen.keep_saves = _keep_saves
			_landing_screen.offer(Departures.unlocked(challenges.done),
					Departures.load_choice() if _keep_saves else Departures.DEFAULT)
		_landing_view = LandingView.new()
		add_child(_landing_view)
		_landing_view.setup(data, client, player)
	_late = 0.0
	if warm_views and client != null:
		_warmup = Warmup.new()
		_view.add_child(_warmup)
		_warmup.setup(get_viewport().get_camera_3d(), data)
		_warmup.finished.connect(_hide_loading)
	else:
		_hide_loading()
	if lobby != null:
		lobby.visible = false


func _hide_loading() -> void:
	_loading.visible = false


## Hors ligne, quand le sort de mon équipe est joué : la prochaine couronne ira au gagnant,
## donc à un bot si nous sommes éliminés, et la partie entre dans les records. Une partie
## abandonnée avant ne change rien.
func _follow_result() -> void:
	_recorded = false
	client.match_over.connect(func(_id: int) -> void:
		_remember_winner(Crown.PLAYER if client.won() else Crown.BOT)
		_record())
	client.fighter_died.connect(func(_id: int, _by: int, _cause: String, _rank: int) -> void:
		if not client.me.alive and not client.allies.values().any(
				func(a: Dictionary) -> bool: return a.alive):
			_remember_winner(Crown.BOT)
			_record())


## En réseau : pas de records ni de couronne, mais les défis avancent, donc les départs.
func _follow_online_challenges() -> void:
	_recorded = false
	var count := func() -> void:
		var rank: int = 1 if client.won() else int(client.me.rank)
		if not _recorded and rank > 0:
			_recorded = true
			_record_challenges(rank)
	client.match_over.connect(func(_id: int) -> void: count.call())
	client.fighter_died.connect(func(_id: int, _by: int, _cause: String, _rank: int) -> void:
		if not client.me.alive and not client.allies.values().any(
				func(a: Dictionary) -> bool: return a.alive):
			count.call())


## Une fois par partie.
func _record() -> void:
	var rank: int = 1 if client.won() else int(client.me.rank)
	if _recorded or rank <= 0:
		return
	_recorded = true
	var result := Records.update(records, match_mode,
			{"rank": rank, "kills": client.me.kills, "won": client.won()})
	records = result.records
	if _keep_saves:
		Records.save_records(records)
	_hud.records_text = Records.summary(records, match_mode)
	_hud.new_records = result.news
	_record_challenges(rank)
	_prepare_next(_random_seed())


## Partie classée, hors ligne ou en réseau : la défaite la plus lourde est inscrite dès
## l'entrée, pour qu'un abandon ne l'efface pas ; le vrai résultat la remplace.
func _follow_rating() -> void:
	_elo_before = -1
	if MatchSettings.value(client.settings, "bot_level") != BotLevels.RANKED:
		return
	_elo_before = elo
	_keep_elo(Rank.after(elo, _teams(), _teams(), 0))
	client.match_over.connect(func(_id: int) -> void: _record_elo())
	client.fighter_died.connect(func(_id: int, _by: int, _cause: String, _rank: int) -> void:
		if not client.me.alive and not client.allies.values().any(
				func(a: Dictionary) -> bool: return a.alive):
			_record_elo())


func _record_elo() -> void:
	var rank: int = 1 if client.won() else int(client.me.rank)
	if _elo_before < 0 or rank <= 0:
		return
	var before := _elo_before
	_elo_before = -1
	_keep_elo(Rank.after(before, rank, _teams(), client.me.kills))
	# Après les records, qui écrivent le même texte.
	(func() -> void: _hud.records_text = "\n".join([_hud.records_text,
			"%s (%+d)" % [Rank.line(elo), elo - before]]).strip_edges()).call_deferred()


func _teams() -> int:
	return ceili(float(client.fighter_count) / Rules.MODES[client.mode].team_size)


func _keep_elo(value: int) -> void:
	elo = value
	_settings_panel.elo = value
	if _keep_saves:
		Rank.save_elo(value)


## Prépare d'avance une partie hors ligne sur cette île.
func _prepare_next(seed_value: int) -> void:
	if _next.pending():
		return
	_next_seed = seed_value
	_next_settings = match_settings.duplicate()
	var stop := []
	var steps := LoadSteps.new()
	_next.prepare([match_mode, crown_memory], _generate.bind(seed_value, _random_seed(), match_mode,
			crown_memory, 1, _next_settings, 0, stop, IslandStore.SPARE if _keep_islands else "", steps), stop, steps)


## Les défis suivent le même sort que les records : une fois par partie finie.
func _record_challenges(rank: int) -> void:
	var update := Challenges.update(challenges, client.mode, Challenges.result(client.stats,
			client.feats, rank, client.won(), client.me.get("crown", false), _teams()))
	challenges = update.state
	if _keep_saves:
		Challenges.save_state(challenges)
	_hud.new_challenges = _boss_news + update.done


## Un succès de boss est acquis sur-le-champ, en ligne aussi, même si la partie est
## abandonnée ensuite.
func _on_boss_beaten(kind: String) -> void:
	var update := Challenges.beat_boss(challenges, kind)
	challenges = update.state
	if _keep_saves:
		Challenges.save_state(challenges)
	_boss_news.append_array(update.done)
	_hud.new_challenges = _boss_news.duplicate()
	_hud.announce_challenges(update.done)


func _remember_winner(memory: String) -> void:
	crown_memory = memory
	if _keep_saves:
		Crown.save_memory(memory)


## Autre mode (ou l'entraînement) choisi à l'écran de fin.
func _on_mode_chosen(key: String) -> void:
	_take_choice(key)
	_next_island()


## Position refusée par le serveur : on replace le joueur sans tourner sa caméra.
func _on_position_fixed(pos: Vector3) -> void:
	player.global_position = pos + Vector3.UP * 0.1
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()


func _on_gates_opened() -> void:
	if _view.has_method("open_gates"):
		_view.open_gates()


## Éclairage de secours, seulement si la vue n'en fournit pas. Libéré avec l'île.
func _add_missing_lights() -> void:
	if _view.find_children("*", "DirectionalLight3D", true, false).is_empty():
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-50, -35, 0)
		sun.shadow_enabled = true
		_view.add_child(sun)
	if _view.find_children("*", "WorldEnvironment", true, false).is_empty():
		var env := Environment.new()
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0.55, 0.72, 0.9)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.6, 0.65, 0.75)
		var world := WorldEnvironment.new()
		world.environment = env
		_view.add_child(world)


func _free_island() -> void:
	_drop_built()
	if _match_view != null:
		talk = _match_view.speech.mode # changé avec B en partie
	_pause.close()
	_confirm_until = 0
	_notice.visible = false
	_waiting_label.visible = false
	_sound.detach()
	for node: Node in [_training_panel, _spectator, _hud, _landing_screen,
			_landing_view, _wildlife, _lights, _ambience, _match_view, player, _view]:
		if node != null:
			remove_child(node)
			node.queue_free()
	_hud = null
	_training_panel = null
	_warmup = null
	_spectator = null
	_landing_screen = null
	_landing_view = null
	_match_view = null
	_ambience = null
	_wildlife = null
	_lights = null
	# Hors ligne, la partie disparaît avec l'île ; en réseau, voir leave_network.
	if mode != Mode.ONLINE:
		client = null
		if _runner != null: # un calcul en cours finit avant que la partie disparaisse
			_runner.close()
			_runner = null
		server = null
		_link = null
	player = null
	_view = null
	data = null


func _build_notice() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 5
	add_child(layer)
	_notice = Label.new()
	_notice.visible = false
	_notice.add_theme_font_size_override("font_size", 28)
	_notice.add_theme_color_override("font_outline_color", Color.BLACK)
	_notice.add_theme_constant_override("outline_size", 6)
	_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_notice.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_notice.offset_top = 160.0
	_notice.offset_bottom = 200.0
	_notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_notice)
	_waiting_label = _notice.duplicate()
	_waiting_label.text = "En attente des autres joueurs…"
	_waiting_label.offset_top = 210.0
	_waiting_label.offset_bottom = 250.0
	layer.add_child(_waiting_label)


## R : en pleine partie (vivant, pas de gagnant), il faut appuyer deux fois.
func _restart_pressed() -> void:
	if _thread != null or not _arrived.is_empty() or _menu != null or (lobby != null and lobby.visible):
		return
	if training: # à l'entraînement, R recommence la leçon
		(server as TrainingServer).restart()
		return
	if mode == Mode.ONLINE:
		_leave_pressed()
		return
	var playing: bool = mode == Mode.OFFLINE and client != null and client.me.alive \
			and client.winner_id == 0
	if playing and Time.get_ticks_msec() > _confirm_until:
		_confirm_until = Time.get_ticks_msec() + CONFIRM_MS
		_notice.text = Language.t("Partie en cours : appuyez encore sur %s pour l'abandonner") \
				% Controls.label("restart")
		_notice.visible = true
		return
	_next_island()


## R en réseau : l'hôte ramène tout le monde à la salle, un joueur quitte la partie ; en
## pleine partie, il faut un second appui.
func _leave_pressed() -> void:
	if client == null or session == null:
		return
	# Serveur de recherche, éliminé ou partie jouée : on reste sur le serveur.
	if session.has_method("go_home") and (client.winner_id != 0
			or not client.me.get("alive", true)):
		session.go_home()
		return
	if client.winner_id == 0 and Time.get_ticks_msec() > _confirm_until:
		_confirm_until = Time.get_ticks_msec() + CONFIRM_MS
		_notice.text = Controls.fill(Language.t(
				"Appuyez encore sur {restart} pour arrêter la partie (retour à la salle)" \
				if room != null else "Appuyez encore sur {restart} pour quitter la partie"))
		_notice.visible = true
		return
	_notice.visible = false
	_confirm_until = 0
	if room != null:
		room.finish()
	else:
		leave_network()


func _toggle_mute() -> void:
	var muted := _sound.toggle_mute()
	if _hud != null:
		_hud.tell("Son coupé" if muted else "Son rétabli")


func _unhandled_input(event: InputEvent) -> void:
	if _opening != null: # la vidéo garde le clavier
		return
	if _settings_panel.visible: # la page garde le clavier
		return
	# Échap (ou Menu à la manette) : ouvre et ferme le menu en partie.
	if event is InputEventKey and event.pressed and not event.echo:
		var key: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		var pad_menu: bool = key == Controls.MENU_KEY and event.has_meta(Gamepad.MINE)
		if _pause.visible and (key == Controls.CANCEL_KEY or pad_menu) and not _controls_panel.visible \
				and not _sound_panel.visible:
			_close_pause()
			return
		if (key == Controls.CANCEL_KEY or pad_menu) and _can_pause():
			_open_pause()
			return
	if _pause.visible:
		return
	# F2 : depuis l'écran de départ comme en partie (le jeu continue derrière).
	if event is InputEventKey and event.pressed and not event.echo and not _loading.visible \
			and (event.keycode == Controls.MENU_KEY or event.physical_keycode == Controls.MENU_KEY) \
			and (lobby == null or not lobby.visible):
		_controls_panel.open()
		return
	if Controls.hit(event, "mute"):
		_toggle_mute()
		return
	# La liste des défis s'ouvre depuis les écrans de départ et de fin seulement.
	if event is InputEventKey and event.pressed and not event.echo \
			and (event.keycode == ChallengePanel.KEY or event.physical_keycode == ChallengePanel.KEY) \
			and (_menu != null or (_hud != null and _hud.at_end())):
		_show_challenges()
		return
	if event is InputEventKey and event.pressed and not event.echo and _menu != null \
			and (event.keycode == Wardrobe.KEY or event.physical_keycode == Wardrobe.KEY):
		_show_wardrobe()
		return
	if event is InputEventKey and event.pressed and not event.echo and _menu != null \
			and (event.keycode == KEY_H or event.keycode == KEY_N):
		show_network_form(event.keycode == KEY_H)
		get_viewport().set_input_as_handled() # la lettre n'entre pas dans le champ
		return
	if event is InputEventKey and event.pressed and not event.echo and _menu != null \
			and (event.keycode == SoundPanel.KEY or event.physical_keycode == SoundPanel.KEY):
		_show_sound()
		return
	if Controls.hit(event, "restart"):
		_restart_pressed()


func _exit_tree() -> void:
	if _keep_saves:
		Boot.release() # fermeture normale : pas un échec de démarrage (boot.gd)
		BugReport.end()
	_pace(false)
	_ahead.drop()
	_next.close()
	_spare.close()
	_leave_voyage()
	_sea.close()
	_close_ports() # en quittant le jeu, la box est refermée avant de partir
	for old in _closing:
		old.wait()
	_closing.clear()
	if _thread != null:
		if _made.is_empty(): # sinon il a déjà fini et rendu son île
			_thread.wait_to_finish()
		_thread = null
	if _link != null:
		_link.close()
	if session != null:
		session.close()
	if room != null:
		room.close()
