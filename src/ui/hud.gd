extends CanvasLayer
## Affichage en jeu. Sans client (promenade) : zone, distance au château, touches et carte (M).
## Avec un client : vie, armes, survivants, temps, brume, butin à portée et fin de partie.

signal banner_called ## une grande annonce s'affiche : sound_system.gd la fait sonner

const IslandData := preload("res://src/world/island_data.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Trading := preload("res://src/game/trading.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Compass := preload("res://src/ui/compass.gd")
const RitualPanel := preload("res://src/ui/ritual_panel.gd")
const ModeMenu := preload("res://src/ui/mode_menu.gd")
const SpectatorPanel := preload("res://src/ui/spectator_panel.gd")
const EndStats := preload("res://src/ui/end_stats.gd")
const ChallengePanel := preload("res://src/ui/challenge_panel.gd")
const Crown := preload("res://src/game/crown.gd")
const CONVOY_NEWS := {"start": "Un convoi richement chargé prend la route : voir la carte",
		"arrived": "Le convoi est arrivé à bon port", "lost": "La brume a englouti le convoi",
		"looted": "Le convoi est tombé : son chargement est à terre"}
const Controls := preload("res://src/player/controls.gd")
const Interaction := preload("res://src/player/interaction.gd")

## Repères de chute : distance en mètres -> demi-largeur du trait en pixels.
const DROP_MARKS := {30: 7.0, 50: 5.0}
const DROP_MARK_MIN := 6.0 ## pixels : plus près du réticule, on ne dessine rien

## Rappel des touches, à gauche sous la zone : l'essentiel pendant HELP_SECONDS, tout avec
## la commande « help » (ou avec la carte). Les {action} deviennent les touches choisies
## (controls.gd).
const HELP_SECONDS := 12.0
const HELP_AT := Vector2(20, 112)
const HELP_SHORT_SIZE := 17
const HELP_FULL_SIZE := 15
const HELP_SHORT := "{walk} : marcher\n" \
		+ "%s\n" \
		+ "{map} : carte\n" \
		+ "{help} : toutes les touches"
const WALK_SHORT := "{jump} : sauter"
const MATCH_SHORT := "{attack} : attaquer\n{interact} : prendre, ouvrir"
const HELP := "{forward+}, {left+},\n{back+}, {right+} : marcher\n" \
		+ "{run} : courir\n{jump} : sauter\n" \
		+ "Souris : regarder\nMolette : distance de caméra\n" \
		+ "{fly} : vol libre ({jump} : monter, {crouch} : descendre)\n" \
		+ "{map} : carte — {mute} : couper le son\n{restart} : nouvelle île\n" \
		+ "Échap : libérer la souris\n%s : changer les touches\n" \
		+ "{help} : réduire"
const MATCH_HELP := "{walk} : marcher — {run} : courir\n" \
		+ "{jump} : sauter — {crouch} : s'accroupir\n" \
		+ "{attack} : attaquer\n" \
		+ "{block+} (maintenu) : bloquer, parer\n" \
		+ "{roll+} : rouler\n" \
		+ "Arc : maintenir {attack}, relâcher\n" \
		+ "Arc : {block+} pour viser\n" \
		+ "{swap+}, {slot1}, {slot2} : armes\n" \
		+ "{interact} : prendre, ouvrir\n" \
		+ "{mount} : monter à cheval, descendre\n" \
		+ "{trade} : échanger avec un marchand\n" \
		+ "{talk} : paroles des habitants\n" \
		+ "{heal} : se soigner\n%s\n" \
		+ "{map} : carte — Molette : distance de caméra\n" \
		+ "%s — {mute} : couper le son\n" \
		+ "Échap : libérer la souris\n" \
		+ "%s : changer les touches\n" \
		+ "{help} : réduire"
## Coup porté sur un mini-boss de hors de son repaire (BossCatalog.OUTSIDE_FACTOR).
const WARDED := "Protégé : avancez dans son repaire pour le blesser vraiment"
## Sous les emplacements, instrument en main : des lignes courtes, pas plus larges qu'eux.
const SONG_PLAYING := "« %s »\n%s : arrêter"
const SONG_IDLE := "%s : jouer\n(on vous entend de loin)"
## Pourquoi un soin n'a pas commencé (MatchSim._heal_refusal).
const HEAL_REFUSALS := {"full": "Vie déjà pleine", "empty": "Aucun soin de ce type",
		"healing": "Soin déjà en cours", "busy": "Impossible pendant ce geste"}
const DIN_NEAR := 45.0    ## plus près, inutile d'indiquer un combat de boss
const DIN_REPEAT := 12.0  ## secondes entre deux indications
const DIN_WAYS: Array[String] = ["au nord", "au nord-est", "à l'est", "au sud-est", "au sud",
		"au sud-ouest", "à l'ouest", "au nord-ouest"]
const HIDDEN_COLOR := Color(0.72, 0.92, 0.55)
const FEED_SECONDS := 7.0
const FEED_LINES := 5
const END_DELAY := 1.0 ## secondes avant de pouvoir changer de mode à l'écran de fin

const PANEL := Color(0.06, 0.08, 0.11, 0.72)
const TEXT := Color(0.96, 0.95, 0.90)
const MIST_TEXT := Color(0.82, 0.70, 1.0)
const DANGER := Color(1.0, 0.45, 0.35)
const GOLD := Color(1.0, 0.82, 0.30)
const THEFT := Color(1.0, 0.58, 0.32)
const HEALTH := Color(0.35, 0.80, 0.35)
const STAMINA := Color(0.96, 0.82, 0.18)
const FADED := Color(0.62, 0.61, 0.58)
const HORSE := Color(0.62, 0.42, 0.22)
const STAMINA_LOW := Color(0.88, 0.50, 0.12) ## plus assez pour une roulade
const TIRED_SECONDS := 0.8
const CALL_SECONDS := 1.2
const BANNER_SECONDS := 5.0

signal mode_chosen(mode: String) ## à l'écran de fin
signal watch_requested          ## bouton « Regarder la partie »
signal challenges_requested     ## bouton « Défis »

var can_choose := false ## hors ligne : on peut changer de mode à la fin
var restart_help := "{restart} : nouvelle partie" ## dans le rappel des touches
var replay_hint := "{restart} : rejouer" ## à l'écran de fin (en réseau : la salle, main.gd)
var _controls_seen := -1 ## Controls.revision du texte d'aide affiché
var extra_choices: Array = [] ## à l'écran de fin, après les modes : des [clé, nom]
var _din_told := -INF
var training := false   ## entraînement : ni aide des touches, ni compteurs de partie
var show_results := false ## mort et spectateur : l'écran de fin est demandé
var records_text := ""    ## records personnels, hors ligne (records.gd)
var new_records := PackedStringArray()
var new_challenges: Array = []  ## clés des défis accomplis pendant cette partie

const RITUAL_BROKEN := {"hit": "Coup reçu : le rituel est interrompu (jetons gardés)",
		"moved": "Vous avez bougé : le rituel est interrompu",
		"closed": "La brume finale ferme les églises"}

var _ally_rows := {}    ## id -> {panel, bar, label}
var _column: VBoxContainer
var _vitals: PanelContainer
var _arms: VBoxContainer
var _spectate: SpectatorPanel
var _watch_button: Button
var _end_since := 0      ## instant d'apparition de l'écran de fin
var _data: IslandData
var _player: Node3D
var _client: MatchClient
var _info: Label
var _help: Label
var _help_full := false  ## toutes les touches, et non l'essentiel
var _map_root: Control
var _map: TextureRect
var _circles: Control
var _marker: Polygon2D
var _age := 0.0

# Partie
var _game: Control          ## tout ce qui disparaît à la fin
var _status: Label
var _mist_label: Label
var _top_panel: PanelContainer ## fond des annonces du haut
var _edge_label: Label
var _gates_label: Label
var _wanted_label: Label
var _health_bar: ProgressBar
var _health_label: Label
var _armor_label: Label
var _boots_label: Label
var _stamina_bar: ProgressBar
var _stamina_label: Label
var _stealth_label: Label
var _horse_bar: ProgressBar  ## vie de la monture
var _horse_label: Label
var _mount_label: Label      ## invitation à monter
var _trade_panel: PanelContainer
var _trade_title: Label
var _trade_lines: Array[Label] = []
var _tired := 0.0
var _call_label: Label
var _call_time := 0.0
var _compass: Compass
var _banner: Label         ## grandes annonces : ouverture du château
var _banner_time := 0.0
var _warned := false       ## ouverture prochaine déjà annoncée
var _crown_told := false   ## l'état de la couronne au départ a été annoncé
var _heal_label: Label
var _slot_bars: Array[ProgressBar] = []
var _stowed_total := 0.0   ## plus long délai vu pour l'ensemble rangé
var _slot_panels: Array[PanelContainer] = []
var _slot_labels: Array[Label] = []
var _ammo_label: Label
var _heal_box: VBoxContainer
var _heal_bar: ProgressBar
var _pickup_label: Label
var _crosshair: Control
var _feed: VBoxContainer
var _flash: ColorRect
var _end: ColorRect
var _end_title: Label
var _end_detail: Label
var _end_stats: EndStats
var _ritual: RitualPanel
var _death_rank := 0
var _killer := ""
var _hit_marker := 0.0


## `map` peut être null si la vue de l'île n'est pas disponible ; `client` null = promenade.
func setup(data: IslandData, player: Node3D, map: Image, client: MatchClient = null) -> void:
	_data = data
	_player = player
	_client = client
	_info = _label(22)
	_info.position = Vector2(20, 16)
	_info.visible = not training # la leçon prend sa place
	add_child(_info)
	_compass = Compass.new()
	add_child(_compass)
	_anchor(_compass, Vector2(0.5, 0), Vector2(0, 8))
	_help = _label(HELP_SHORT_SIZE)
	_help.visible = not training
	_help.position = HELP_AT
	_help.add_theme_stylebox_override("normal", _style(PANEL))
	_fill_help()
	add_child(_help)
	if client != null:
		_build_game()
	_build_map(map)
	move_child(_help, -1) # le rappel des touches reste lisible par-dessus la carte
	if client != null:
		_build_end()
		client.fighter_died.connect(_on_died)
		client.fighter_hurt.connect(_on_hurt)
		client.gates_opened.connect(_on_gates)
		client.match_over.connect(_on_over)
		client.crown_passed.connect(_on_crown)
		client.convoy_news.connect(func(state: String) -> void:
			_announce(CONVOY_NEWS[state], GOLD)
			if state == "start":
				_show_banner(CONVOY_NEWS[state]))
		client.convoy_attacked.connect(func() -> void:
			_announce("Les gardes du convoi vous attaquent", THEFT))
		client.fighter_left.connect(func(_id: int, who: String) -> void:
			_announce("%s est parti : un bot prend sa place" % who, FADED))
		client.fighter_blocked.connect(_on_blocked)
		client.too_tired.connect(_on_tired)
		client.fighter_revived.connect(_on_revived)
		client.ritual_broken.connect(func(why: String) -> void:
			_announce(RITUAL_BROKEN.get(why, "Le rituel est interrompu"), DANGER))
		client.traded.connect(func() -> void: _announce("Échange conclu", GOLD))
		client.crime_seen.connect(_on_crime)
		client.creature_slain.connect(_on_creature_slain)
		client.boss_din.connect(_on_din)
		client.forgiven.connect(func() -> void: _announce("Les gardes vous ont oublié", GOLD))
		client.headshot.connect(_on_headshot)
		client.heal_interrupted.connect(_call.bind("Soin interrompu", DANGER))
		client.heal_refused.connect(_on_heal_refused)
		client.boss_warded.connect(func() -> void: _call(WARDED, TEXT))
		client.boss_yielded.connect(func() -> void: _announce(Catalog.CASTLE.yield_announce, GOLD))


func _label(font_size: int, color := Color.WHITE) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("outline_size", 6)
	return label


# --- Construction ------------------------------------------------------------

func _style(color: Color, border := Color(0, 0, 0, 0)) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_content_margin_all(10)
	if border.a > 0.0:
		style.border_color = border
		style.set_border_width_all(3)
	# Coins coupés : même esprit que les facettes.
	style.set_corner_radius_all(8)
	style.corner_detail = 1
	return style


func _bar(color: Color, size: Vector2) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.show_percentage = false
	bar.step = 0.0
	bar.custom_minimum_size = size
	var back := _style(Color(0, 0, 0, 0.6))
	var fill := _style(color)
	back.set_content_margin_all(0)
	fill.set_content_margin_all(0)
	bar.add_theme_stylebox_override("background", back)
	bar.add_theme_stylebox_override("fill", fill)
	return bar


## Ancre un bloc à un bord de l'écran ; il grandit vers l'intérieur.
func _anchor(node: Control, anchor: Vector2, offset: Vector2) -> void:
	node.anchor_left = anchor.x
	node.anchor_right = anchor.x
	node.anchor_top = anchor.y
	node.anchor_bottom = anchor.y
	node.offset_left = offset.x
	node.offset_right = offset.x
	node.offset_top = offset.y
	node.offset_bottom = offset.y
	const GROW := [Control.GROW_DIRECTION_END, Control.GROW_DIRECTION_BOTH, Control.GROW_DIRECTION_BEGIN]
	node.grow_horizontal = GROW[roundi(anchor.x * 2.0)]
	node.grow_vertical = GROW[roundi(anchor.y * 2.0)]


func _box(parent: Control, separation := 4) -> VBoxContainer:
	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", separation)
	parent.add_child(box)
	return box


func _centered(parent: Control, font_size: int, color := TEXT) -> Label:
	var label := _label(font_size, color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parent.add_child(label)
	return label


func _full(node: Control, parent: Node) -> void:
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	node.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parent.add_child(node)


func _build_game() -> void:
	_flash = ColorRect.new()
	_flash.color = Color(0.8, 0.05, 0.02, 0.0)
	_full(_flash, self)
	move_child(_flash, 0)
	_game = Control.new()
	_full(_game, self)

	_top_panel = PanelContainer.new() # lisible sur un ciel clair comme sur la plage
	_top_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_top_panel.add_theme_stylebox_override("panel", _style(PANEL))
	_game.add_child(_top_panel)
	_anchor(_top_panel, Vector2(0.5, 0), Vector2(0, 28 + Compass.SIZE.y))
	var top := _box(_top_panel, 0)
	_status = _centered(top, 30)
	_mist_label = _centered(top, 21, MIST_TEXT)
	_edge_label = _centered(top, 21)
	_gates_label = _centered(top, 17)
	_wanted_label = _centered(top, 21, DANGER)

	_ritual = RitualPanel.new()
	_game.add_child(_ritual)
	_anchor(_ritual, Vector2(0.5, 0.74), Vector2.ZERO)

	_column = _box(_game, 8) # l'allié au-dessus de ma vie
	_anchor(_column, Vector2(0, 1), Vector2(20, -20))
	_vitals = PanelContainer.new()
	_vitals.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vitals.add_theme_stylebox_override("panel", _style(PANEL))
	_column.add_child(_vitals)
	var left := _box(_vitals)
	_stealth_label = _label(22, TEXT)
	left.add_child(_stealth_label)
	_horse_bar = _bar(HORSE, Vector2(300, 22))
	left.add_child(_horse_bar)
	_horse_label = _label(16, TEXT)
	_horse_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_horse_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_full(_horse_label, _horse_bar)
	_armor_label = _label(19, TEXT)
	left.add_child(_armor_label)
	_boots_label = _label(19, TEXT)
	left.add_child(_boots_label)
	_health_bar = _bar(HEALTH, Vector2(300, 30))
	left.add_child(_health_bar)
	_health_label = _label(20, TEXT)
	_health_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_health_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_full(_health_label, _health_bar)
	_stamina_bar = _bar(STAMINA, Vector2(300, 18))
	_stamina_bar.max_value = Rules.MAX_STAMINA
	left.add_child(_stamina_bar)
	_stamina_label = _label(14, TEXT)
	_stamina_label.text = "Endurance"
	_stamina_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stamina_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_full(_stamina_label, _stamina_bar)

	var arms := _box(_game)
	_arms = arms
	_anchor(arms, Vector2(1, 1), Vector2(-20, -20))
	for i in 2:
		var panel := PanelContainer.new()
		panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		panel.custom_minimum_size = Vector2(280, 0)
		arms.add_child(panel)
		var content := _box(panel, 2)
		var label := _label(22, TEXT)
		content.add_child(label)
		var wait := _bar(Color(0.55, 0.72, 0.95), Vector2(0, 6))
		wait.visible = false
		content.add_child(wait)
		_slot_panels.append(panel)
		_slot_labels.append(label)
		_slot_bars.append(wait)
	_ammo_label = _label(20, TEXT)
	_ammo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	arms.add_child(_ammo_label)

	_heal_box = _box(_game)
	_anchor(_heal_box, Vector2(0.5, 0.5), Vector2(0, 150))
	_heal_label = _centered(_heal_box, 20)
	_heal_bar = _bar(Color(0.95, 0.93, 0.85), Vector2(320, 14))
	_heal_box.add_child(_heal_bar)

	_call_label = _label(44, GOLD)
	_call_label.add_theme_constant_override("outline_size", 10)
	_call_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_call_label.visible = false
	_game.add_child(_call_label)
	_anchor(_call_label, Vector2(0.5, 0.5), Vector2(0, -170))

	_banner = _label(48, GOLD)
	_banner.add_theme_constant_override("outline_size", 12)
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.visible = false
	_game.add_child(_banner)
	_anchor(_banner, Vector2(0.5, 0.5), Vector2(0, -100))

	_pickup_label = _label(24, GOLD)
	_pickup_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_game.add_child(_pickup_label)
	_anchor(_pickup_label, Vector2(0.5, 0.5), Vector2(0, 100))

	_mount_label = _label(24, GOLD)
	_mount_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_game.add_child(_mount_label)
	_anchor(_mount_label, Vector2(0.5, 0.5), Vector2(0, 134))

	_trade_panel = PanelContainer.new()
	_trade_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_trade_panel.add_theme_stylebox_override("panel", _style(PANEL, GOLD))
	_trade_panel.custom_minimum_size = Vector2(620, 0)
	_trade_panel.visible = false
	_game.add_child(_trade_panel)
	_anchor(_trade_panel, Vector2(0.5, 0.5), Vector2(0, 175))
	var stall := _box(_trade_panel, 6)
	_trade_title = _centered(stall, 22, GOLD)
	for k in Trading.DEALS:
		var line := _label(20, TEXT)
		stall.add_child(line)
		_trade_lines.append(line)

	_crosshair = Control.new()
	_full(_crosshair, _game)
	_crosshair.draw.connect(_draw_crosshair)

	_feed = _box(_game, 2)
	_anchor(_feed, Vector2(1, 0), Vector2(-20, 14))

	_spectate = SpectatorPanel.new()
	_game.add_child(_spectate)
	_anchor(_spectate, Vector2(0.5, 1), Vector2(0, -24))
	_spectate.visible = false


func _build_end() -> void:
	_end = ColorRect.new()
	_end.color = Color(0.03, 0.04, 0.07, 0.62)
	_full(_end, self)
	_end.mouse_filter = Control.MOUSE_FILTER_STOP # un clic à côté ne reprend pas la souris
	_end.visible = false
	var box := _box(_end, 10)
	_anchor(box, Vector2(0.5, 0.5), Vector2.ZERO)
	_end_title = _centered(box, 84)
	_end_title.add_theme_constant_override("outline_size", 14)
	_end_detail = _centered(box, 24)
	_end_stats = EndStats.new()
	box.add_child(_end_stats)
	_watch_button = Button.new()
	_watch_button.text = "V · Regarder la partie"
	_watch_button.add_theme_font_size_override("font_size", 22)
	_watch_button.custom_minimum_size = Vector2(300, 44)
	_watch_button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_watch_button.focus_mode = Control.FOCUS_NONE
	_watch_button.pressed.connect(func() -> void:
		if can_watch():
			watch_requested.emit())
	var buttons := HBoxContainer.new() # côte à côte : la place manque en hauteur
	buttons.mouse_filter = Control.MOUSE_FILTER_IGNORE
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 16)
	box.add_child(buttons)
	buttons.add_child(_watch_button)
	var challenges := Button.new()
	challenges.text = ChallengePanel.BUTTON_TEXT
	challenges.add_theme_font_size_override("font_size", 22)
	challenges.custom_minimum_size = Vector2(200, 44)
	challenges.focus_mode = Control.FOCUS_NONE
	challenges.pressed.connect(challenges_requested.emit)
	buttons.add_child(challenges)
	_centered(box, 26, GOLD).text = Controls.fill(replay_hint)
	if can_choose:
		_centered(box, 20).text = "Ou changer de mode :"
		var choice := ModeMenu.new()
		choice.delay = END_DELAY
		box.add_child(choice)
		choice.setup(22, 300.0, true, extra_choices)
		choice.chosen.connect(mode_chosen.emit)


func _build_map(map: Image) -> void:
	_map_root = ColorRect.new()
	(_map_root as ColorRect).color = Color(0, 0, 0, 0.6)
	_map_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_map_root.visible = false
	add_child(_map_root)
	if map == null:
		var missing := _label(24)
		missing.text = "Carte indisponible"
		missing.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
		_map_root.add_child(missing)
		return
	_map = TextureRect.new()
	_map.texture = ImageTexture.create_from_image(map)
	_map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map.stretch_mode = TextureRect.STRETCH_SCALE
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map.clip_contents = true
	_map_root.add_child(_map)
	if _client != null:
		_circles = Control.new()
		_full(_circles, _map)
		_circles.draw.connect(_draw_circles)
		var legend := _label(18, MIST_TEXT)
		legend.text = "Trait plein : bord de la brume — pointillés : prochain cercle"
		legend.visible = not training
		_map_root.add_child(legend)
		_anchor(legend, Vector2(0.5, 0), Vector2(0, 4))
	_marker = Polygon2D.new()
	# Flèche pointant vers le haut (nord, -Z).
	_marker.polygon = PackedVector2Array([Vector2(0, -13), Vector2(9, 10),
			Vector2(0, 5), Vector2(-9, 10)])
	_marker.color = Color(1.0, 0.92, 0.2)
	var outline := Line2D.new()
	outline.points = _marker.polygon
	outline.closed = true
	outline.width = 2.0
	outline.default_color = Color.BLACK
	_marker.add_child(outline)
	_map.add_child(_marker)


func _draw_circles() -> void:
	var side := _circles.size.x
	var centre := _circles.size * 0.5
	var scale_px := side / (IslandData.HALF * 2.0)
	var radius: float = float(_client.mist.radius) * scale_px
	var next: float = float(_client.mist.next_radius) * scale_px
	# Voile violet sur tout ce qui est dans la brume : un anneau très épais.
	_circles.draw_arc(centre, radius + side * 0.5, 0.0, TAU, 128, Color(0.42, 0.25, 0.62, 0.55), side)
	_circles.draw_arc(centre, maxf(radius, 1.0), 0.0, TAU, 128, Color(0.85, 0.70, 1.0), 3.0, true)
	if absf(next - radius) > 1.0:
		var dashes := 48
		for k in dashes:
			var a := k * TAU / dashes
			_circles.draw_arc(centre, maxf(next, 1.0), a, a + TAU / dashes * 0.6, 4, Color.WHITE, 2.5, true)
	for church: Dictionary in _data.churches:
		var spot: Vector2 = (church.pos + Vector2.ONE * IslandData.HALF) * scale_px
		for line: Array in [[Color.BLACK, 8.0, 1.5], [Color.WHITE, 4.0, 0.0]]:
			var long: float = 10.0 + line[2]
			_circles.draw_line(spot + Vector2(0, -long), spot + Vector2(0, long), line[0], line[1])
			_circles.draw_line(spot + Vector2(-long * 0.7, -long * 0.3),
					spot + Vector2(long * 0.7, -long * 0.3), line[0], line[1])
	_draw_allies()
	_draw_convoy(scale_px)
	for mark: Dictionary in _client.crowns:
		var at := (Vector2(mark.pos.x, mark.pos.z) + Vector2.ONE * IslandData.HALF) \
				/ (IslandData.HALF * 2.0) * side
		Compass.draw_crown(_circles, at, 1.6)


## Sur la carte : le convoi (carré doré) et le trait jusqu'au bourg où il va.
func _draw_convoy(scale_px: float) -> void:
	if _client.convoy.is_empty():
		return
	var half := Vector2.ONE * IslandData.HALF
	var at := (Vector2(_client.convoy.pos.x, _client.convoy.pos.z) + half) * scale_px
	var to: Vector2 = (_client.convoy.to + half) * scale_px
	_circles.draw_dashed_line(at, to, GOLD, 2.0, 8.0)
	_circles.draw_arc(to, 7.0, 0.0, TAU, 24, GOLD, 2.5, true)
	_circles.draw_rect(Rect2(at - Vector2.ONE * 8.0, Vector2.ONE * 16.0), Color.BLACK)
	_circles.draw_rect(Rect2(at - Vector2.ONE * 5.5, Vector2.ONE * 11.0), GOLD)


## Sur la carte : un rond à la couleur de l'équipe pour chaque allié debout.
func _draw_allies() -> void:
	for mate: Dictionary in _client.allies.values():
		if mate.alive:
			var at := (Vector2(mate.pos.x, mate.pos.z) + Vector2.ONE * IslandData.HALF) \
					/ (IslandData.HALF * 2.0) * _circles.size.x
			# L'anneau reste visible autour de ma flèche quand l'allié est tout près.
			_circles.draw_arc(at, 15.0, 0.0, TAU, 32, Color.BLACK, 6.0, true)
			_circles.draw_arc(at, 15.0, 0.0, TAU, 32, Rules.ALLY_COLOR, 3.0, true)
			_circles.draw_circle(at, 6.0, Color.BLACK)
			_circles.draw_circle(at, 4.5, Rules.ALLY_COLOR)


func _draw_crosshair() -> void:
	var centre := _crosshair.size * 0.5
	var aiming: bool = is_instance_valid(_player) and _player.get("aiming") == true
	if aiming: # réticule fin : un point cerclé
		_crosshair.draw_circle(centre, 2.6, Color(0, 0, 0, 0.8))
		_crosshair.draw_circle(centre, 1.4, Color.WHITE)
		_crosshair.draw_arc(centre, 13.0, 0.0, TAU, 40, Color(0, 0, 0, 0.6), 3.0, true)
		_crosshair.draw_arc(centre, 13.0, 0.0, TAU, 40, Color.WHITE, 1.2, true)
	for dir: Vector2 in ([] if aiming else [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]):
		_crosshair.draw_line(centre + dir * 4.0, centre + dir * 12.0, Color(0, 0, 0, 0.7), 4.0)
		_crosshair.draw_line(centre + dir * 5.0, centre + dir * 11.0, Color.WHITE, 2.0)
	_draw_bow(centre, aiming)
	if _hit_marker > 0.0:
		for dir: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
			_crosshair.draw_line(centre + dir * 7.0, centre + dir * 16.0, DANGER, 3.0, true)


## Arme de tir : repères de chute à 30 et 50 m quand on vise ou qu'on bande, et
## jauge de puissance de l'arc.
func _draw_bow(centre: Vector2, aiming: bool) -> void:
	if _client == null:
		return
	var me: Dictionary = _client.me
	var weapons: Array = me.weapons
	var weapon: String = weapons[clampi(me.slot, 0, weapons.size() - 1)]
	var draw: float = me.get("draw", -1.0)
	if weapon == "" or not Rules.can_aim(weapon) or (draw < 0.0 and not aiming):
		return
	var power := Rules.draw_power(draw) if draw >= 0.0 else 1.0
	var camera := get_viewport().get_camera_3d()
	var fov := camera.fov if camera != null else 70.0
	var focal := _crosshair.size.y * 0.5 / tan(deg_to_rad(fov) * 0.5)
	var back := 0.0
	if camera != null and is_instance_valid(_player):
		back = camera_setback(camera, _player.global_position)
	for mark: Array in drop_marks(weapon, power, focal, back):
		var at := centre + Vector2(0, mark[1])
		var half: float = DROP_MARKS[mark[0]]
		_crosshair.draw_line(at - Vector2(half + 1.0, 0), at + Vector2(half + 1.0, 0),
				Color(0, 0, 0, 0.75), 4.0)
		_crosshair.draw_line(at - Vector2(half, 0), at + Vector2(half, 0), Color.WHITE, 2.0)
		_crosshair.draw_string_outline(ThemeDB.fallback_font, at + Vector2(half + 5.0, 5.0),
				"%d m" % mark[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, 4, Color(0, 0, 0, 0.8))
		_crosshair.draw_string(ThemeDB.fallback_font, at + Vector2(half + 5.0, 5.0),
				"%d m" % mark[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color.WHITE)
	if draw >= 0.0 and Rules.can_draw(weapon):
		# Arc de cercle à gauche, qui monte ; doré à pleine puissance.
		var color := GOLD if power >= 1.0 else Color.WHITE
		_crosshair.draw_arc(centre, 26.0, PI * 0.7, PI * 1.3, 24, Color(0, 0, 0, 0.6), 7.0, true)
		if power > 0.0:
			_crosshair.draw_arc(centre, 26.0, PI * 0.7, PI * (0.7 + 0.6 * power), 24, color,
					5.0 if power >= 1.0 else 4.0, true)


## [[distance, pixels sous le réticule]] : où tombe le trait aux distances repérées.
static func drop_marks(weapon: String, power: float, focal: float, back := 0.0) -> Array:
	var shot := Rules.shot(weapon, power)
	var out := []
	for dist: int in DROP_MARKS:
		if dist > float(shot.range):
			continue
		var pixels := mark_pixels(dist, shot.speed, focal, back)
		if pixels > DROP_MARK_MIN:
			out.append([dist, pixels])
	return out


## Écart à l'écran entre le réticule et le point qu'atteint le trait à « dist » mètres
## du tireur, vu d'une caméra placée « back » mètres derrière lui.
static func mark_pixels(dist: float, speed: float, focal: float, back: float) -> float:
	var below := Rules.ARROW_GRAVITY * dist / (2.0 * speed * speed) - Rules.zero_angle(speed)
	return tan(below) * focal * dist / (dist + back)


## Recul horizontal de la caméra derrière le tireur, le long de son regard.
static func camera_setback(camera: Camera3D, feet: Vector3) -> float:
	var forward := -camera.global_basis.z
	var flat := Vector2(forward.x, forward.z).normalized()
	var to := feet - camera.global_position
	return maxf(Vector2(to.x, to.z).dot(flat), 0.0)


# --- Événements --------------------------------------------------------------

func _who(id: int) -> String:
	if id == _client.my_id:
		return "Vous"
	if _client.is_ally(id):
		return "Votre allié" if Rules.MODES[_client.mode].team_size == 2 else "Un allié"
	var creature := _client.creature_title(id)
	if creature != "":
		return creature
	return _client.names.get(id, "Combattant %d" % id)


## Un combattant en complément : son nom, ou « le combattant 7 ».
func _of(id: int) -> String:
	return _client.names[id] if _client.names.has(id) else "le " + _client.title(id)


func _cause_name(cause: String) -> String:
	return Rules.cause(cause).get("name", cause)


func _on_died(id: int, by: int, cause: String, rank: int) -> void:
	var text: String
	var color := TEXT
	if cause == "mist" or by == 0:
		text = "Vous avez péri dans la brume" if id == _client.my_id \
				else "%s a péri dans la brume" % _who(id)
	elif id == _client.my_id:
		text = "%s vous a éliminé (%s)" % [_who(by), _cause_name(cause)]
	elif by == _client.my_id:
		text = "Vous avez éliminé %s (%s)" % [_of(id), _cause_name(cause)]
		color = GOLD
	elif _client.is_ally(id):
		text = "%s a éliminé %s (%s)" % [_who(by),
				"votre allié" if Rules.MODES[_client.mode].team_size == 2 else "un allié", _cause_name(cause)]
		color = DANGER
	else:
		text = "%s a éliminé %s (%s)" % [_who(by), _of(id), _cause_name(cause)]
	if id == _client.my_id:
		_death_rank = rank
		_killer = text
		color = DANGER
	_announce(text, color)


func _on_revived(id: int, by: int) -> void:
	if id == _client.my_id:
		_death_rank = 0
		_killer = ""
		show_results = false
		_announce("Un allié vous a ramené à l'église", GOLD)
	elif _client.is_ally(id):
		_announce("Votre allié est revenu à l'église" if by != _client.my_id \
				else "Vous avez ramené votre allié", GOLD)


func _on_hurt(id: int, by: int, amount: float) -> void:
	if id == _client.my_id:
		_flash.color.a = clampf(0.08 + amount / 150.0, _flash.color.a, 0.35)
	elif by == _client.my_id:
		_hit_marker = 0.25


func _on_blocked(id: int, by: int, parry: bool, broken: bool) -> void:
	var mine := id == _client.my_id
	if not mine and by != _client.my_id:
		return
	if parry:
		_call("Parade !" if mine else "Votre coup est paré !", GOLD if mine else DANGER)
	elif broken:
		_call("Garde brisée !", DANGER if mine else GOLD)


func _on_crime(crime: String) -> void:
	_call("Vol repéré !" if crime == "theft" else "Agression repérée !", DANGER)


func _on_heal_refused(why: String) -> void:
	_call(HEAL_REFUSALS.get(why, "Soin impossible"), TEXT)


## Le texte du rappel : court ou complet.
func _fill_help() -> void:
	var text: String = HELP if _client == null \
			else match_help(restart_help)
	if _client == null:
		text = text % Controls.MENU_LABEL
	if not _help_full:
		text = HELP_SHORT % (WALK_SHORT if _client == null else MATCH_SHORT)
	_controls_seen = Controls.revision
	_help.text = Controls.fill(text)
	_help.add_theme_font_size_override("font_size", HELP_FULL_SIZE if _help_full else HELP_SHORT_SIZE)
	_help.size = Vector2.ZERO # reprend la taille du texte


## Rappel des touches en partie ; les soins viennent des données (Rules.CONSUMABLES).
static func match_help(restart := "{restart} : nouvelle partie") -> String:
	var lines := PackedStringArray()
	var last := ""
	for kind: String in Rules.CONSUMABLES:
		last = Controls.label(Controls.SUPPLY_PREFIX + kind)
		lines.append("%s : %s" % [last, String(Rules.CONSUMABLES[kind].name).to_lower()])
	var supplies := "%s\n%s tenu + %s à %s : jeter" % [" — ".join(lines), Controls.label("drop"),
			Controls.label("slot1"), last]
	return Controls.fill(MATCH_HELP % [supplies, restart, Controls.MENU_LABEL])


func _on_tired() -> void:
	_tired = TIRED_SECONDS


func _on_headshot(id: int, by: int) -> void:
	var mine := id == _client.my_id
	if not mine and by != _client.my_id:
		return
	_call("Tête !", DANGER if mine else GOLD)


## Tintement bref, fabriqué ici : aucun fichier son.
static func ding(pitch := 1318.0, seconds := 0.22, decay := 18.0) -> AudioStreamWAV:
	const MIX := 22050
	var data := PackedByteArray()
	data.resize(int(MIX * seconds) * 2)
	@warning_ignore("integer_division")
	for i in data.size() / 2:
		var t := float(i) / MIX
		var wave := sin(TAU * pitch * t) * 0.6 + sin(TAU * pitch * 1.5 * t) * 0.4
		data.encode_s16(i * 2, int(wave * exp(-t * decay) * minf(t * 400.0, 1.0) * 28000.0))
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = MIX
	sound.data = data
	return sound


func _call(text: String, color: Color) -> void:
	_call_label.text = text
	_call_label.add_theme_color_override("font_color", color)
	_call_time = CALL_SECONDS


func _on_gates() -> void:
	_announce("Les portes du château s'ouvrent !", GOLD)
	_warned = true
	# Sans appel de cor : l'ouverture des portes a son propre son (game_sounds.gd).
	_show_banner("Les portes du château s'ouvrent !\n%s" % Catalog.CASTLE.announce, false)


func _on_creature_slain(_id: int, _by: int, kind: String) -> void:
	var text: String = Catalog.KINDS[kind].get("fallen", "")
	if text != "":
		_announce(text, GOLD)
		_show_banner(text)


## Un combat de boss au loin : où aller pour s'en mêler.
func _on_din(_id: int, pos: Vector3, kind: String) -> void:
	var text := din_hint(_player.global_position, pos, Catalog.KINDS[kind].name)
	if text == "" or _client.time - _din_told < DIN_REPEAT:
		return
	_din_told = _client.time
	_announce(text, THEFT)


## "" tout près : on voit déjà le combat.
static func din_hint(from: Vector3, to: Vector3, who: String) -> String:
	var way := Vector2(to.x - from.x, to.z - from.z)
	if way.length() < DIN_NEAR:
		return ""
	var sector := posmod(roundi(atan2(way.x, -way.y) / (PI * 0.25)), 8)
	return "On se bat contre %s %s, à %d m" % [who, DIN_WAYS[sector], roundi(way.length() / 10.0) * 10]


## call : la faire sonner (signal banner_called).
func _show_banner(text: String, call := true) -> void:
	_banner.text = text
	_banner_time = BANNER_SECONDS
	if call:
		banner_called.emit()


## Au premier instantané : dire si je porte la couronne.
func _tell_crown() -> void:
	if _crown_told or _client.time <= 0.0:
		return
	_crown_told = true
	if _client.me.get("crown", false):
		_announce(Crown.MY_CROWN, GOLD)
		_show_banner(Crown.MY_CROWN)


func _on_crown(id: int, from: int) -> void:
	if id == _client.my_id:
		_announce(Crown.MY_CROWN, GOLD)
		_show_banner(Crown.MY_CROWN)
	elif id == 0:
		_announce("La couronne a disparu" if from != _client.my_id else "Votre couronne est perdue", TEXT)
	else:
		_announce("%s prend la couronne" % _who(id), GOLD)


## Annonce anticipée, une seule fois : peu de temps ou peu de survivants avant l'ouverture.
func _update_banner(delta: float) -> void:
	if training: # ni survivants à compter, ni château qui s'ouvre
		return
	if not _warned and not _client.gates_open:
		var survivors := Rules.gate_survivors(_client.settings)
		if survivors > 0 and _client.alive <= survivors + Rules.GATE_WARNING_SURVIVORS - Rules.GATE_SURVIVORS:
			_warned = true
			_show_banner("Plus que %d survivants : le château va s'ouvrir" % _client.alive)
		elif _client.time >= Rules.gate_after(_client.settings) - Rules.GATE_WARNING_SECONDS:
			_warned = true
			_show_banner("Le château s'ouvre dans %s" % _clock(Rules.gate_after(_client.settings) - _client.time))
	_banner_time = maxf(_banner_time - delta, 0.0)
	_banner.visible = _banner_time > 0.0
	_banner.modulate.a = clampf(_banner_time, 0.0, 1.0)


func _on_over(_winner_id: int) -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE # même si l'on venait de demander à regarder
	_show_end()


## Un mot dans le fil des annonces, pour qui n'est pas le HUD.
func tell(text: String) -> void:
	_announce(text, TEXT)


func _announce(text: String, color: Color) -> void:
	var label := _label(19, color)
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	label.set_meta("age", 0.0)
	_feed.add_child(label)
	while _feed.get_child_count() > FEED_LINES:
		var old := _feed.get_child(0)
		_feed.remove_child(old)
		old.queue_free()


func _show_end() -> void:
	var won := _client.won()
	var rank: int = _client.me.rank
	var size: int = Rules.MODES[_client.mode].team_size
	if rank <= 0:
		rank = 1 if won else _death_rank
	if rank <= 0:
		rank = (_client.alive if size == 1 else _client.teams) + 1
	_end_title.text = "VICTOIRE" if won else "DÉFAITE"
	_end_title.add_theme_color_override("font_color", GOLD if won else DANGER)
	var kills: int = _client.me.kills
	var lines := "Rang %d sur %d — %d %s" % [rank, ceili(float(_client.fighter_count) / size), kills,
			"élimination" if kills < 2 else "éliminations"]
	if won and not _client.me.alive:
		lines += "\nVotre allié a remporté la partie pour vous deux" if size == 2 \
				else "\nVotre équipe a remporté la partie"
	if not won:
		if _killer != "":
			lines += "\n" + _killer
		if _client.winner_id != 0:
			lines += "\n" + _winners(size)
	_end_detail.text = lines
	_end_stats.fill(_client.stats, records_text, new_records, new_challenges)
	if not _end.visible:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE # les boutons
	_watch_button.visible = _client.winner_id == 0 and not _client.me.alive
	if _end_since == 0:
		_end_since = Time.get_ticks_msec()
	_end.visible = true
	_help.visible = false
	_game.visible = false
	_spectate.visible = false
	_map_root.visible = false


## « Gagnant : combattant 7 », ou les membres de l'équipe gagnante.
func _winners(size: int) -> String:
	if size == 1 or _client.winner_team < 0:
		return "Gagnant : %s" % _client.title(_client.winner_id)
	var ids := PackedStringArray()
	var named := PackedStringArray()
	for id in range(_client.winner_team * size + 1, mini((_client.winner_team + 1) * size, _client.fighter_count) + 1):
		ids.append(str(id))
		named.append(_client.title(id))
	if ids.size() > 0 and Array(named).any(func(n: String) -> bool: return not n.begins_with("combattant ")):
		return "Gagnants : %s" % (" et " if size == 2 else ", ").join(named)
	return "Gagnants : le %s des combattants %s" % [Rules.MODES[_client.mode].team,
			" et ".join(ids) if size == 2 else ", ".join(ids)]


## Mort, et le serveur me fait regarder quelqu'un (l'allié, ou un autre à ma demande).
func _spectating() -> bool:
	return not _client.me.alive and _client.winner_id == 0 and not _client.watch.is_empty() \
			and not show_results


## L'écran de fin est affiché.
func at_end() -> bool:
	return _end != null and _end.visible


## « Regarder la partie » est-il possible ? Pas avant END_DELAY : V sert aussi à bloquer,
## et l'on peut mourir en pleine action.
func can_watch() -> bool:
	return _end != null and _client.winner_id == 0 and (not _end.visible
			or Time.get_ticks_msec() - _end_since >= END_DELAY * 1000.0)


## Une petite barre par coéquipier : vie, distance, arme ; « à terre » s'il est mort.
func _update_allies(p: Vector3) -> void:
	var bearings := PackedFloat32Array()
	for id in _ally_rows.keys():
		if not _client.allies.has(id):
			_ally_rows[id].panel.queue_free()
			_ally_rows.erase(id)
	for id: int in _client.allies:
		var mate: Dictionary = _client.allies[id]
		if not _ally_rows.has(id):
			_ally_rows[id] = _ally_row()
		var row: Dictionary = _ally_rows[id]
		var to: Vector3 = mate.pos - p
		var held: String = mate.weapons[clampi(mate.slot, 0, 1)]
		row.bar.value = mate.hp if mate.alive else 0.0
		row.health.visible = not row.compact
		row.health.text = "Vie : %d / %d" % [ceili(mate.hp), roundi(Rules.MAX_HP)] if mate.alive \
				else "à terre"
		var line := "Allié — à %d m — %s" % [roundi(Vector2(to.x, to.z).length()),
				Rules.WEAPONS[held if held != "" else "fists"].name]
		if not mate.alive:
			line = "Allié — à terre"
		elif not _client.me.alive:
			line = "Allié — %s" % Rules.WEAPONS[held if held != "" else "fists"].name
		row.title.text = line
		row.title.add_theme_color_override("font_color", Rules.ALLY_COLOR if mate.alive else FADED)
		if mate.alive and _client.me.alive:
			bearings.append(Compass.bearing_of(to))
	_compass.allies = bearings


func _ally_row() -> Dictionary:
	var panel := PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var compact: bool = Rules.MODES[_client.mode].team_size > 2 # jusqu'à 7 barres : serrées
	panel.add_theme_stylebox_override("panel", _style(PANEL, Rules.ALLY_COLOR))
	_column.add_child(panel)
	_column.move_child(panel, _vitals.get_index())
	var box := _box(panel, 0 if compact else 2)
	var title := _label(13 if compact else 17, Rules.ALLY_COLOR)
	box.add_child(title)
	var bar := _bar(Rules.ALLY_COLOR.darkened(0.35), Vector2(220, 6) if compact else Vector2(300, 18))
	bar.max_value = Rules.MAX_HP
	box.add_child(bar)
	var health := _label(14, TEXT)
	health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	health.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_full(health, bar)
	return {"compact": compact, "panel": panel, "title": title, "bar": bar, "health": health}


# --- Mise à jour -------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if Controls.hit(event, "map"):
		_map_root.visible = not _map_root.visible
	if Controls.hit(event, "help") and not training:
		_help_full = not _help_full
		_fill_help()


func _process(delta: float) -> void:
	if _data == null or not is_instance_valid(_player):
		return
	_age += delta
	if _controls_seen != Controls.revision: # touches changées en partie
		_fill_help()
	# Le rappel s'efface après quelques secondes ; la carte ou F1 le font revenir.
	_help.modulate.a = 1.0 if _map_root.visible or _help_full else clampf(HELP_SECONDS - _age, 0.0, 1.0)
	var p := _player.global_position
	var zone := _data.zone_name(p.x, p.z)
	for lair in _data.lairs + _data.caves:
		if Vector2(p.x, p.z).distance_to(lair.pos) < float(lair.clear):
			zone = "%s — %s" % [lair.spec.name, zone]
	for place in _data.places: # le nom du lieu où l'on se trouve
		var spec: Dictionary = PlaceCatalog.PLACES[place.kind]
		if Vector2(p.x, p.z).distance_to(place.pos) < float(spec.clear):
			zone = "%s — %s" % [spec.name, zone]
	var text := "%s\nChâteau : %d m\nÎle n° %d" % [zone,
			roundi(Vector2(p.x, p.z).length()), _data.seed_value]
	if _player.flying:
		text += "\nVol libre"
	elif _player.swimming:
		text += "\nÀ la nage"
	_info.text = text
	var camera := get_viewport().get_camera_3d()
	var look := -camera.global_basis.z if camera != null \
			else Vector3.FORWARD.rotated(Vector3.UP, _player.heading)
	_compass.visible = not _map_root.visible and (_end == null or not _end.visible)
	var bearings := PackedFloat32Array()
	if _client != null:
		for mark: Dictionary in _client.crowns:
			bearings.append(Compass.bearing_of(mark.pos - p))
	_compass.crowns = bearings
	_compass.point(look, p, _client != null and _client.gates_open)
	if _client != null:
		_update_game(delta, p)
	if _map_root.visible and _map != null:
		var view := _map_root.size
		# Tant que le rappel des touches est affiché, la carte lui laisse le côté gauche.
		var reserved := _help.position.x + _help.size.x if _help.visible and _help.modulate.a > 0.0 else 0.0
		var side := minf(view.x - reserved, view.y) - 60.0
		_map.size = Vector2(side, side)
		_map.position = Vector2(reserved + (view.x - reserved - side) * 0.5, (view.y - side) * 0.5)
		var rel := (Vector2(p.x, p.z) + Vector2.ONE * IslandData.HALF) / (IslandData.HALF * 2.0)
		_marker.position = rel * side
		_marker.rotation = -float(_player.heading)
		_marker.visible = _client == null or _client.me.alive
		if _circles != null:
			_circles.queue_redraw()


func _update_game(delta: float, p: Vector3) -> void:
	_flash.color.a = move_toward(_flash.color.a, 0.0, delta * 0.9)
	_hit_marker = maxf(_hit_marker - delta, 0.0)
	for label: Label in _feed.get_children():
		var age: float = label.get_meta("age") + delta
		label.set_meta("age", age)
		label.modulate.a = clampf(FEED_SECONDS - age, 0.0, 1.0)
		if age >= FEED_SECONDS:
			label.queue_free()
	var me: Dictionary = _client.me
	var spectating := _spectating()
	if (not me.alive and not spectating) or _client.winner_id != 0:
		_show_end() # rang et gagnant peuvent arriver après la mort
		return
	_end.visible = false
	_help.visible = not spectating and not training
	_game.visible = not _map_root.visible
	_spectate.visible = spectating
	for node: Control in [_vitals, _arms, _crosshair]:
		node.visible = not spectating
	_update_allies(p)
	_update_status(p)
	_ritual.visible = not spectating
	_ritual.show_state(me, _client.rituals, p, Rules.MODES[_client.mode].team_size > 1,
			_client.allies.values().any(func(a: Dictionary) -> bool: return not a.alive))
	if spectating: # plus rien à moi à afficher
		_wanted_label.visible = false
		_spectate.show_watch(_client.watch, _who(_client.watch.id), can_choose)
		for node: Control in [_heal_box, _call_label, _banner, _pickup_label, _mount_label, _trade_panel]:
			node.visible = false
		return
	_update_gear(me)
	_update_stealth(me)
	_update_stamina(delta, me)
	_tell_crown()
	_update_banner(delta)
	_call_time = maxf(_call_time - delta, 0.0)
	_call_label.visible = _call_time > 0.0
	_call_label.modulate.a = clampf(_call_time * 3.0, 0.0, 1.0)
	_update_mount(me, p)
	_update_trade(me)
	_update_pickup(me, p)
	_crosshair.queue_redraw()


static func _clock(seconds: float) -> String:
	var s := maxi(ceili(seconds), 0)
	@warning_ignore("integer_division")
	return "%d:%02d" % [s / 60, s % 60]


func _update_status(p: Vector3) -> void:
	_wanted_label.visible = _client.me.get("wanted", false)
	_wanted_label.text = "RECHERCHÉ — sans nouveau crime, les gardes vous oublient dans %s" \
			% _clock(_client.me.get("wanted_left", 0.0))
	for label: Label in [_status, _mist_label, _edge_label, _gates_label]:
		label.visible = not training
	_top_panel.visible = not training or _wanted_label.visible
	if training:
		return
	var rules: Dictionary = Rules.MODES[_client.mode]
	_status.text = "%s : %d    %s" % [rules.left,
			_client.alive if rules.team_size == 1 else _client.teams, _clock(floorf(_client.time))]
	var mist: Dictionary = _client.mist
	var line: String
	var truce := MatchSettings.value(_client.settings, "truce")
	if _client.time < truce:
		line = "Trêve : %d s — aucun dégât entre combattants" % ceili(truce - _client.time)
	elif mist.shrinking:
		line = "La brume avance — encore %s" % _clock(mist.left)
	elif mist.left > 0.0:
		line = "Brume immobile — prochaine phase dans %s" % _clock(mist.left)
	else:
		line = "La brume a tout recouvert"
	_mist_label.text = line
	var out: float = Vector2(p.x, p.z).length() - float(mist.radius)
	if out > 0.0:
		_edge_label.text = "DANS LA BRUME — zone sûre à %d m (%d PV/s)" % [ceili(out), roundi(mist.damage)]
		_edge_label.add_theme_color_override("font_color", DANGER)
	else:
		_edge_label.text = "Bord de la brume à %d m" % floori(-out)
		_edge_label.add_theme_color_override("font_color", TEXT)
	if _client.gates_open:
		_gates_label.text = "Portes du château : OUVERTES"
		_gates_label.add_theme_color_override("font_color", GOLD)
	else:
		var survivors := Rules.gate_survivors(_client.settings)
		var when := "%s de jeu" % _clock(Rules.gate_after(_client.settings))
		if survivors > 0:
			when = "%d survivants ou à %s" % [survivors, when]
		_gates_label.text = "Portes fermées — ouverture à " + when


func _update_gear(me: Dictionary) -> void:
	var hp: float = me.hp
	_health_bar.max_value = Rules.MAX_HP
	_health_bar.value = hp
	_health_label.text = "Vie : %d / %d" % [ceili(hp), roundi(Rules.MAX_HP)]
	var fill := HEALTH if hp > 50.0 else (Color(0.90, 0.62, 0.15) if hp > 25.0 else Color(0.85, 0.18, 0.12))
	(_health_bar.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = fill
	var boots: int = me.get("boots", 0)
	_boots_label.text = "Bottes : aucune" if boots <= 0 else "%s (+%d %% de vitesse)" \
			% [Rules.BOOT_NAMES[clampi(boots, 1, 3)], roundi((Rules.boot_pace(boots) - 1.0) * 100.0)]
	var armor: int = me.armor
	_armor_label.text = "Armure : aucune" if armor <= 0 else "Armure : niveau %d (-%d %% de dégâts)" \
			% [armor, roundi((1.0 - Rules.ARMOR_FACTOR[clampi(armor, 0, 3)]) * 100.0)]
	var weapons: Array = me.weapons
	var shield: int = me.get("shield", 0)
	var stowed: float = me.get("stowed_cooldown", 0.0)
	_stowed_total = 0.0 if stowed <= 0.0 else maxf(_stowed_total, stowed)
	var shield_shown := shield <= 0
	for i in 2:
		var held: String = weapons[i]
		var active: bool = me.slot == i
		var title: String = "%d · %s" % [i + 1, Rules.WEAPONS[held].name if held != "" else
				("Poings" if active else "vide")]
		if shield > 0 and (held != "" or active) \
				and Rules.usable_shield(held if held != "" else "fists", shield) > 0:
			title += "\n+ %s" % Rules.SHIELD_NAMES[shield]
			shield_shown = true
		var waiting := not active and held != "" and stowed > 0.05
		if waiting:
			title += "\nprêt dans %s s" % ("%.1f" % stowed).replace(".", ",")
		_slot_labels[i].text = title
		_slot_labels[i].add_theme_color_override("font_color", GOLD if active else TEXT)
		_slot_bars[i].visible = waiting
		if waiting:
			_slot_bars[i].max_value = _stowed_total
			_slot_bars[i].value = _stowed_total - stowed
		_slot_panels[i].add_theme_stylebox_override("panel",
				_style(PANEL, GOLD if active else Color(0, 0, 0, 0)))
	var current: String = weapons[clampi(me.slot, 0, 1)]
	var head := "Flèches : %d" % me.arrows
	if Rules.is_instrument(current): # instrument en main : l'air à la place des flèches
		head = SONG_PLAYING % [Tunes.TUNES[me.air].name, Controls.label("attack")] \
				if me.has("air") else SONG_IDLE % Controls.label("attack")
		head += "\n" # une ligne vide avant le sac
	_ammo_label.text = "%s\n%s" % [head, bag_text(me.get("supplies", {}))]
	if current != "" and float(Rules.WEAPONS[current].speed) > 0.0 and int(me.arrows) == 0:
		_ammo_label.text = "Sans flèche : coups de poing !\n" + _ammo_label.text
	if not shield_shown:
		_ammo_label.text = "%s au dos\n%s" % [Rules.SHIELD_NAMES[shield], _ammo_label.text]
	_heal_box.visible = me.heal_left > 0.0
	var kind: String = me.get("heal_item", "")
	if not Rules.CONSUMABLES.has(kind):
		kind = "bandage"
	var item: Dictionary = Rules.CONSUMABLES[kind]
	_heal_label.text = "%s : +%d PV… (frapper, rouler ou être touché annule)" % [item.name,
			roundi(item.heal)]
	_heal_bar.max_value = item.seconds
	_heal_bar.value = float(item.seconds) - float(me.heal_left)


## « Caché » ou « Visible », comme le serveur en juge.
func _update_stealth(me: Dictionary) -> void:
	var hidden: bool = me.get("hidden", false)
	var text := "Caché" if hidden else "Visible"
	if me.get("crouched", false):
		text += " · accroupi"
	_stealth_label.text = text
	_stealth_label.add_theme_color_override("font_color", HIDDEN_COLOR if hidden else TEXT)


## Le sac : places prises, puis une ligne par sorte avec sa touche.
static func bag_text(supplies: Dictionary) -> String:
	var lines := "Sac : %d / %d    %s : se soigner" % [Rules.bag_count(supplies), Rules.BAG_SIZE,
			Controls.label("heal")]
	var last := ""
	for kind: String in Rules.CONSUMABLES:
		last = Controls.label(Controls.SUPPLY_PREFIX + kind)
		lines += "\n%s · %s × %d" % [last, Rules.CONSUMABLES[kind].name, supplies.get(kind, 0)]
	return lines + "\n%s + %s à %s : jeter" % [Controls.label("drop"), Controls.label("slot1"), last]


## Jaune, orange quand une roulade n'est plus possible, clignotante après un geste refusé.
func _update_stamina(delta: float, me: Dictionary) -> void:
	var value: float = me.get("stamina", Rules.MAX_STAMINA)
	_stamina_bar.value = value
	_tired = maxf(_tired - delta, 0.0)
	var fill := STAMINA if value >= Rules.ROLL_COST else STAMINA_LOW
	var back := Color(0, 0, 0, 0.6)
	if _tired > 0.0 and int(_tired * 10.0) % 2 == 1:
		fill = Color.WHITE
		back = Color(0.85, 0.15, 0.1)
	(_stamina_bar.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = fill
	(_stamina_bar.get_theme_stylebox("background") as StyleBoxFlat).bg_color = back
	_stamina_label.text = "Trop fatigué !" if _tired > 0.0 else "Endurance"


## Les échanges du marchand voisin, ou l'invitation à les voir.
func _update_trade(me: Dictionary) -> void:
	var trade: Dictionary = me.get("trade", {})
	var open: bool = not trade.is_empty() and _player.get("trading") == true
	_trade_panel.visible = open
	if trade.is_empty():
		return
	if not open:
		var offer := "%s : échanger avec %s" % [Controls.label("trade"),
				Catalog.KINDS[trade.kind].name]
		_mount_label.text = offer if not _mount_label.visible else _mount_label.text + "\n" + offer
		_mount_label.visible = true
		return
	_mount_label.visible = false
	_trade_title.text = "%s — %s : fermer" % [Catalog.title(trade.kind), Controls.label("trade")]
	for k in _trade_lines.size():
		var line := _trade_lines[k]
		line.visible = k < trade.deals.size()
		if not line.visible:
			continue
		var deal: Dictionary = trade.deals[k]
		var why := Trading.problem(deal, me)
		line.text = "%s · Donner %s  →  recevoir %s%s" % [Controls.label(Controls.numbered()[k]),
				Trading.label(deal.give),
				Trading.label(deal.get), "" if why == "" else "  (%s)" % why]
		line.add_theme_color_override("font_color", TEXT if why == "" else FADED)


## Vie de la monture et comment en descendre ; près d'une monture, l'invitation à monter,
## seulement si la touche le ferait vraiment maintenant (interaction.gd).
func _update_mount(me: Dictionary, p: Vector3) -> void:
	var kind: String = me.get("mount", "")
	_horse_bar.visible = kind != ""
	var key := Controls.label("mount")
	if kind != "":
		var full: float = Catalog.KINDS[kind].hp
		_horse_bar.max_value = full
		_horse_bar.value = me.mount_hp
		_horse_label.text = "%s : %d / %d" % [Catalog.title(kind), ceili(me.mount_hp), roundi(full)]
		_mount_label.visible = true
		_mount_label.text = "%s : descendre" % key
		return
	var near: String = me.get("mount_near", "")
	var taking: bool = Controls.share_key("mount", "interact") and (Interaction.can_pick(me, _client.loot.values(), p)
			or (_player.has_method("interact_action") and _player.interact_action() != "mount"))
	_mount_label.visible = near != "" and not taking
	if _mount_label.visible:
		_mount_label.text = "%s : monter %s" % [key, Catalog.KINDS[near].name]


## L'objet que « ramasser » prendra ; à défaut, le plus proche à portée et pourquoi
## il reste au sol.
func _update_pickup(me: Dictionary, p: Vector3) -> void:
	if me.get("mount", "") != "" or _trade_panel.visible: # en selle, on ne ramasse rien
		_pickup_label.visible = false
		return
	var chest: Dictionary = me.get("chest_near", {})
	var key := Controls.label("interact")
	if not chest.is_empty(): # la touche ouvre le coffre avant de ramasser
		_pickup_label.visible = true
		_pickup_label.text = "%s : %s" % [key,
				"voler dans le coffre" if chest.owned else "ouvrir le coffre"]
		_pickup_label.add_theme_color_override("font_color", THEFT if chest.owned else GOLD)
		return
	var shield: int = me.get("shield", 0)
	var supplies: Dictionary = me.get("supplies", {})
	var best := Rules.nearest_pickup(p, _client.loot.values(), me.armor, supplies, me.arrows,
			shield, me.get("boots", 0))
	var takes := not best.is_empty()
	if not takes:
		var near := INF
		for item: Dictionary in _client.loot.values():
			var d := p.distance_squared_to(item.pos)
			if d < near and Rules.in_reach(p, item.pos):
				near = d
				best = item
	_pickup_label.visible = not best.is_empty()
	if best.is_empty():
		return
	var name_text: String
	var note := ""
	if Rules.CONSUMABLES.has(best.kind):
		var item: Dictionary = Rules.CONSUMABLES[best.kind]
		name_text = item.name if int(best.amount) <= 1 else "%s (%d)" % [item.name, best.amount]
		if Rules.bag_room(supplies, best.kind) <= 0:
			note = " — sac plein (%s + chiffre : jeter)" % Controls.label("drop") if Rules.bag_count(supplies) >= Rules.BAG_SIZE \
					else " — vous en avez assez"
	else:
		match best.kind:
			"weapon":
				name_text = Rules.WEAPONS[best.item].name
				if int(best.amount) > 0:
					name_text += " (+%d flèches)" % best.amount
				var weapons: Array = me.weapons
				if weapons[0] != "" and weapons[1] != "" and weapons[me.slot] != best.item:
					note = " — remplace %s" % Rules.WEAPONS[weapons[me.slot]].name
			"armor":
				name_text = "Armure niveau %d" % best.amount
				if int(best.amount) <= int(me.armor):
					note = " — pas meilleure que la vôtre"
			"boots":
				name_text = Rules.BOOT_NAMES[clampi(best.amount, 1, 3)]
				if int(best.amount) <= int(me.get("boots", 0)):
					note = " — pas meilleures que les vôtres"
			"shield":
				name_text = Rules.SHIELD_NAMES[clampi(best.amount, 1, 3)]
				if int(best.amount) <= shield:
					note = " — pas meilleur que le vôtre"
			"soul":
				name_text = "Jeton d'âme" if int(best.amount) <= 1 else "Jetons d'âmes (%d)" % best.amount
			_:
				name_text = "Flèches (%d)" % best.amount
				if int(me.arrows) >= Rules.MAX_ARROWS:
					note = " — carquois plein"
	var owned: bool = best.get("owner", -1) >= 0
	var verb := "voler" if owned else "prendre"
	_pickup_label.text = "%s%s%s" % ["%s : %s " % [key, verb] if takes else "", name_text, note]
	_pickup_label.add_theme_color_override("font_color", THEFT if owned and takes else GOLD)
