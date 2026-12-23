extends Node3D
## Point d'entrée : génère une île dans un fil à part, puis y lance la partie.
## Sans option : partie hors ligne contre 49 bots. Options après « -- » :
## --seed=N, --promenade (l'île seule), --connect=adresse:port (en réseau), --mode=duo
## (clés de Rules.MODES), --training (l'entraînement). Lancé sans option, le jeu demande d'abord le mode.

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Player := preload("res://src/player/player.gd")
const Hud := preload("res://src/ui/hud.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const MatchView := preload("res://src/view/match_view.gd")
const Ambience := preload("res://src/view/ambience.gd")
const Weather := preload("res://src/world/weather.gd")
const ModeMenu := preload("res://src/ui/mode_menu.gd")
const Crown := preload("res://src/game/crown.gd")
const Spectator := preload("res://src/player/spectator.gd")
const Records := preload("res://src/game/records.gd")
const NextMatch := preload("res://src/game/next_match.gd")
const Challenges := preload("res://src/game/challenges.gd")
const ChallengePanel := preload("res://src/ui/challenge_panel.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Wardrobe := preload("res://src/ui/wardrobe.gd")
const TrainingServer := preload("res://src/training/training_server.gd")
const TrainingPanel := preload("res://src/ui/training_panel.gd")
const TrainingMemory := preload("res://src/training/training_memory.gd")
const SoundSystem := preload("res://src/audio/sound_system.gd")
const SoundPanel := preload("res://src/ui/sound_panel.gd")
const VIEW_PATH := "res://src/world/island_view.gd"
const MAX_TICKS := 3 ## tics de serveur par image, au plus
const CONFIRM_MS := 2000 ## délai du second appui sur R en pleine partie
const OFFLINE_DELAY := 0.07 ## retard d'affichage hors ligne : un peu plus d'un tic

enum Mode { OFFLINE, WALK, ONLINE }

var data: IslandData
var player: Player
var mode := Mode.OFFLINE
var match_mode := Rules.DEFAULT_MODE ## hors ligne : clé de Rules.MODES
var ask_mode := false ## montrer l'écran de départ (les outils peuvent le demander)
var _menu: CanvasLayer
var training := false ## entraînement (docs/entrainement.md), hors ligne seulement
var first_time := false ## tout premier lancement : l'entraînement est mis en avant
var _training_panel: TrainingPanel
var crown_memory := "" ## qui a gagné la partie précédente (crown.gd)
var _keep_saves := false ## écrire sur le disque (couronne, records) : le jeu, pas un test
var records := {}         ## records personnels (records.gd)
var _recorded := false    ## la partie en cours y est déjà comptée
var challenges := Challenges.empty() ## avancement des défis (challenges.gd)
var _challenge_panel: ChallengePanel
var look := Cosmetics.default_look() ## ma tenue, mon blason, mon cheval
var _wardrobe: Wardrobe
var _next := NextMatch.new() ## la partie suivante, préparée d'avance
var server: MatchServer ## hors ligne seulement
var client: MatchClient
var _link: RefCounted
var _match_view: Node3D
var _spectator: Spectator ## regarder la partie après la mort
var _ambience: Ambience
var _sound: SoundSystem
var _sound_panel: SoundPanel
var _clock := 0.0 ## temps affiché : celui du serveur, lissé ; en promenade, le temps écoulé
var _late := 0.0
var _loading_label: Label
var _view: Node3D
var _hud: CanvasLayer
var _loading: CanvasLayer
var _thread: Thread
var _view_script: GDScript
var _rng := RandomNumberGenerator.new()
var _notice: Label
var _confirm_until := 0


func _ready() -> void:
	_rng.randomize()
	_sound = SoundSystem.new() # avant les écrans : leurs boutons cliquent
	_sound.configure(get_tree().current_scene == self)
	add_child(_sound)
	if ResourceLoader.exists(VIEW_PATH):
		var script: GDScript = load(VIEW_PATH)
		if script.can_instantiate():
			_view_script = script
	_build_loading_screen()
	_build_notice()
	_challenge_panel = ChallengePanel.new()
	add_child(_challenge_panel)
	_wardrobe = Wardrobe.new()
	add_child(_wardrobe)
	_wardrobe.changed.connect(_on_look_changed)
	_sound_panel = SoundPanel.new()
	add_child(_sound_panel)
	_sound_panel.changed.connect(_sound.set_values)
	var seed_value := _random_seed()
	var address := ""
	var asked := false ## une option de la ligne de commande a déjà tout décidé
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed=") and arg.substr(7).is_valid_int():
			seed_value = arg.substr(7).to_int()
			asked = true
		elif arg.begins_with("--mode=") and Rules.MODES.has(arg.substr(7)):
			match_mode = arg.substr(7)
			asked = true
		elif arg == "--training":
			training = true
			asked = true
		elif arg == "--promenade":
			mode = Mode.WALK
		elif arg.begins_with("--connect="):
			mode = Mode.ONLINE
			address = arg.substr(10)
	# Un outil ou un test qui charge la scène lui-même n'a pas d'écran à passer.
	ask_mode = ask_mode or (not asked and mode == Mode.OFFLINE and get_tree().current_scene == self)
	_keep_saves = get_tree().current_scene == self
	if _keep_saves:
		crown_memory = Crown.load_memory()
		records = Records.load_records()
		challenges = Challenges.load_state()
		look = Cosmetics.load_look()
		first_time = not TrainingMemory.seen()
	if mode == Mode.ONLINE:
		_connect(address)
	elif ask_mode:
		_show_menu(seed_value)
	else:
		new_island(seed_value)


func _connect(address: String) -> void:
	var cut := address.rfind(":")
	var host := address.substr(0, cut) if cut >= 0 else address
	var port := address.substr(cut + 1).to_int() if cut >= 0 else 7777
	var link := EnetLink.new()
	_link = link
	client = MatchClient.new()
	client.setup(link, null)
	client.my_look = Cosmetics.encode(look)
	_loading.visible = true
	_loading_label.text = "Connexion à %s:%d…" % [host, port]
	if link.connect_to(host, port) != OK:
		_loading_label.text = "Connexion impossible"


## Écran de départ hors ligne.
func _show_menu(seed_value: int) -> void:
	_loading.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_menu = CanvasLayer.new()
	_menu.layer = 8
	add_child(_menu)
	var back := ColorRect.new()
	back.color = Color(0.07, 0.11, 0.16)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_menu.add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_menu.add_child(centre)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 28)
	centre.add_child(box)
	for line: Array in [["Battle royale sur l'île", 56], ["Choisissez votre mode de jeu", 26]]:
		var label := Label.new()
		label.text = line[0]
		label.add_theme_font_size_override("font_size", line[1])
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		box.add_child(label)
	var choice := ModeMenu.new()
	box.add_child(choice)
	choice.setup(30, 420.0, false, [[TrainingServer.MODE, "Entraînement"]])
	if first_time:
		_put_forward(box, choice.buttons[TrainingServer.MODE])
	choice.chosen.connect(func(key: String) -> void:
		_menu.queue_free()
		_menu = null
		first_time = false
		if _keep_saves:
			TrainingMemory.mark_seen()
		training = key == TrainingServer.MODE
		if not training:
			match_mode = key
		new_island(seed_value))
	var dress := Button.new()
	dress.text = Wardrobe.BUTTON_TEXT
	dress.add_theme_font_size_override("font_size", 24)
	dress.custom_minimum_size = Vector2(420, 52)
	dress.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	dress.focus_mode = Control.FOCUS_NONE
	dress.pressed.connect(_show_wardrobe)
	box.add_child(dress)
	var list := Button.new()
	list.text = ChallengePanel.BUTTON_TEXT
	list.add_theme_font_size_override("font_size", 24)
	list.custom_minimum_size = Vector2(420, 52)
	list.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	list.focus_mode = Control.FOCUS_NONE
	list.pressed.connect(_show_challenges)
	box.add_child(list)
	var volume := Button.new()
	volume.text = SoundPanel.BUTTON_TEXT
	volume.add_theme_font_size_override("font_size", 24)
	volume.custom_minimum_size = Vector2(420, 52)
	volume.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	volume.focus_mode = Control.FOCUS_NONE
	volume.pressed.connect(_show_sound)
	box.add_child(volume)


func _show_sound() -> void:
	_sound_panel.open(_sound.values)


func _show_wardrobe() -> void:
	_wardrobe.open(look)


func _on_look_changed(chosen: Dictionary) -> void:
	look = chosen
	if _keep_saves:
		Cosmetics.save_look(look)


## Au tout premier lancement : le bouton de l'entraînement en doré, avec un mot.
func _put_forward(box: VBoxContainer, button: Button) -> void:
	for state: String in ["font_color", "font_hover_color", "font_pressed_color"]:
		button.add_theme_color_override(state, Color(1.0, 0.82, 0.30))
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.20, 0.17, 0.08)
	style.border_color = Color(1.0, 0.82, 0.30)
	style.set_border_width_all(3)
	style.set_corner_radius_all(4)
	button.add_theme_stylebox_override("normal", style)
	var hint := Label.new()
	hint.text = "Première fois ? L'entraînement montre tout en quelques minutes (touche 3)."
	hint.add_theme_font_size_override("font_size", 22)
	hint.add_theme_color_override("font_color", Color(1.0, 0.82, 0.30))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(hint)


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
	_next.discard()
	_leave_island()
	var match_seed := _random_seed() if mode == Mode.OFFLINE else 0
	_thread = Thread.new()
	_thread.start(_generate.bind(seed_value, match_seed,
			TrainingServer.MODE if training else match_mode, crown_memory))


func _leave_island() -> void:
	_challenge_panel.close()
	_wardrobe.close()
	_sound_panel.close()
	_free_island()
	_loading.visible = true
	_loading_label.text = "Génération de l'île…"
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Une île au hasard : celle préparée pendant l'écran de fin, s'il y en a une.
func _next_island() -> void:
	if _thread != null:
		return
	if not _next.pending():
		new_island(_random_seed())
		return
	_leave_island()
	var wanted := TrainingServer.MODE if training else match_mode
	_thread = _next.take([wanted, crown_memory],
			_rehost.bind(_random_seed(), wanted, crown_memory))


## Exécuté dans le fil : le mode ou la couronne ont changé depuis la préparation.
func _rehost(prepared: Dictionary, match_seed: int, rules_mode: String, crowned: String) -> Dictionary:
	prepared.server = _host(prepared.data, match_seed, rules_mode, crowned)
	return prepared


func _host(island: IslandData, match_seed: int, rules_mode: String, crowned: String) -> MatchServer:
	var host: MatchServer = TrainingServer.new() if rules_mode == TrainingServer.MODE \
			else MatchServer.new()
	host.start(island, match_seed, 1, rules_mode, crowned)
	return host


## Exécuté dans le fil : aucune manipulation de la scène ici.
func _generate(seed_value: int, match_seed: int, rules_mode: String, crowned: String) -> Dictionary:
	var island := IslandGenerator.generate(seed_value)
	var map: Image = null
	if _view_script != null:
		map = _view_script.map_image(island)
	var host: MatchServer = null
	if match_seed != 0:
		host = _host(island, match_seed, rules_mode, crowned)
	return {"data": island, "map": map, "server": host}


func _process(delta: float) -> void:
	_update_ambience(delta)
	if _notice.visible and Time.get_ticks_msec() > _confirm_until:
		_notice.visible = false
	if _thread != null:
		if not _thread.is_alive():
			var result: Dictionary = _thread.wait_to_finish()
			_thread = null
			server = result.server
			_show_island(result.data, result.map)
		elif mode == Mode.ONLINE:
			client.update(delta) # la partie a commencé : on vide la file
		return
	if mode == Mode.ONLINE and data == null:
		client.update(delta)
		if client.my_id != 0:
			new_island(client.island_seed)
		elif (_link as EnetLink).failed:
			_loading_label.text = "Connexion impossible"
	if server != null:
		_late = minf(_late + delta, Rules.TICK * MAX_TICKS)
		while _late >= Rules.TICK:
			_late -= Rules.TICK
			server.tick()


## Heure et météo suivent le temps du serveur, sans à-coups entre deux instantanés.
func _update_ambience(delta: float) -> void:
	if _ambience == null or player == null:
		return
	_clock += delta
	if client != null and client.winner_id == 0 and absf(client.time - _clock) > 0.5:
		_clock = client.time
	var camera := get_viewport().get_camera_3d()
	_ambience.update(_clock, delta, player.global_position,
			camera.global_position if camera != null else player.global_position)


func _physics_process(delta: float) -> void:
	if client == null or player == null:
		return
	var me: Dictionary = client.me
	player.controls_enabled = me.alive and client.winner_id == 0 and not (training
			and (server as TrainingServer).lesson_state().finished)
	player.healing = me.heal_left > 0.0
	player.combat = me.duplicate()
	var seen := client.bodies()
	player.targets = seen # avant aim_direction() : la visée s'y règle
	if player.controls_enabled:
		client.send_move(player.move_dir, player.wants_run, player.aim_direction(),
				player.wants_attack, player.global_position,
				player.wants_block, player.crouching)
	var near := PackedVector3Array()
	if player.controls_enabled:
		for at in seen:
			if player.global_position.distance_squared_to(at) < 9.0:
				near.append(at)
	player.blockers = near
	client.update(delta)
	_spectator.follow(delta)
	if _view.has_method("set_open_chests"):
		_view.set_open_chests(client.open_chests)
	if mode == Mode.ONLINE and (_link as EnetLink).failed and client.winner_id == 0:
		_loading.visible = true
		_loading_label.text = "Connexion perdue"


func _show_island(island: IslandData, map: Image) -> void:
	data = island
	if _view_script != null:
		_view = _view_script.new()
		add_child(_view)
		_view.build(data)
	else:
		push_warning("island_view.gd absent ou invalide : l'île n'est pas affichée.")
		_view = Node3D.new()
		add_child(_view)
	_add_missing_lights()

	if mode == Mode.OFFLINE:
		_link = LocalLink.new(server, 1)
		client = MatchClient.new()
		client.setup(_link, data)
		client.my_look = Cosmetics.encode(look)
		server.snapshot_ticks = 1
		client.view_delay = OFFLINE_DELAY
		if not training: # ni records, ni défis, ni couronne, ni partie préparée
			_follow_result()
	if client != null:
		client.data = data
		client.update(0.0) # accueil et position de départ

	player = Player.new()
	player.data = data
	player.allow_fly = mode == Mode.WALK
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
		add_child(_match_view)
		_match_view.setup(data, client, player)
		player.action_requested.connect(client.send_action)
		client.position_fixed.connect(_on_position_fixed)
		client.gates_opened.connect(_on_gates_opened)
		if client.gates_open:
			_on_gates_opened()

	if _view_script != null:
		var weather := Weather.new()
		weather.setup(data.seed_value, client.match_seed if client != null else 0)
		_clock = client.time if client != null else 0.0
		_ambience = Ambience.new()
		add_child(_ambience)
		_ambience.setup(data, _view, weather)

	_sound.attach(data, client, player, _ambience)

	_hud = Hud.new()
	_hud.can_choose = mode == Mode.OFFLINE
	_hud.training = training
	_hud.extra_choices = [[TrainingServer.MODE, "Entraînement"]]
	_hud.mode_chosen.connect(_on_mode_chosen)
	_hud.challenges_requested.connect(_show_challenges)
	add_child(_hud)
	_hud.setup(data, player, map, client)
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
	_late = 0.0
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
	_next.prepare([match_mode, crown_memory],
			_generate.bind(_random_seed(), _random_seed(), match_mode, crown_memory))


## Les défis suivent le même sort que les records : une fois par partie finie.
func _record_challenges(rank: int) -> void:
	var update := Challenges.update(challenges, match_mode, Challenges.result(client.stats,
			client.feats, rank, client.won(), client.me.get("crown", false)))
	challenges = update.state
	if _keep_saves:
		Challenges.save_state(challenges)
	_hud.new_challenges = update.done


func _remember_winner(memory: String) -> void:
	crown_memory = memory
	if _keep_saves:
		Crown.save_memory(memory)


## Autre mode (ou l'entraînement) choisi à l'écran de fin.
func _on_mode_chosen(key: String) -> void:
	training = key == TrainingServer.MODE
	if not training:
		match_mode = key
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
	_confirm_until = 0
	_notice.visible = false
	_sound.detach()
	for node: Node in [_training_panel, _spectator, _hud, _ambience, _match_view, player, _view]:
		if node != null:
			remove_child(node)
			node.queue_free()
	_hud = null
	_training_panel = null
	_spectator = null
	_match_view = null
	_ambience = null
	# Hors ligne, la partie disparaît avec l'île ; en réseau, le client reste.
	if mode != Mode.ONLINE:
		client = null
		server = null
		_link = null
	player = null
	_view = null
	data = null


func _build_loading_screen() -> void:
	_loading = CanvasLayer.new()
	_loading.layer = 10
	add_child(_loading)
	var back := ColorRect.new()
	back.color = Color(0.07, 0.11, 0.16)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(back)
	var label := Label.new()
	_loading_label = label
	label.text = "Génération de l'île…"
	label.add_theme_font_size_override("font_size", 42)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(label)


func _build_notice() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 5
	add_child(layer)
	_notice = Label.new()
	_notice.text = "Partie en cours : appuyez encore sur R pour l'abandonner"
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


## R : en pleine partie (vivant, pas de gagnant), il faut appuyer deux fois.
func _restart_pressed() -> void:
	if _thread != null or _menu != null:
		return
	if training: # à l'entraînement, R recommence la leçon
		(server as TrainingServer).restart()
		return
	var playing: bool = mode == Mode.OFFLINE and client != null and client.me.alive \
			and client.winner_id == 0
	if playing and Time.get_ticks_msec() > _confirm_until:
		_confirm_until = Time.get_ticks_msec() + CONFIRM_MS
		_notice.visible = true
		return
	_next_island()


func _unhandled_input(event: InputEvent) -> void:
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
			and (event.keycode == SoundPanel.KEY or event.physical_keycode == SoundPanel.KEY):
		_show_sound()
		return
	if event is InputEventKey and event.pressed and not event.echo \
			and (event.keycode == KEY_R or event.physical_keycode == KEY_R) \
			and mode != Mode.ONLINE:
		_restart_pressed()


func _exit_tree() -> void:
	_next.discard()
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
	if _link != null:
		_link.close()
