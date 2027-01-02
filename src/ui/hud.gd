extends CanvasLayer
## Affichage en jeu. Sans client (promenade) : zone, distance au château, touches et carte (M).
## Avec un client : vie, armes, survivants, temps, brume, butin à portée et fin de partie.

signal banner_called ## une grande annonce s'affiche : sound_system.gd la fait sonner

const IslandData := preload("res://src/world/island_data.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Rules := preload("res://src/game/rules.gd")
const Techniques := preload("res://src/game/techniques.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Trading := preload("res://src/game/trading.gd")
const METEOR_NEWS := "Une météorite tombe du ciel près du plus grand tueur !"
const METEOR_HUNTED := "La météorite tombe près de VOUS : écartez-vous !"
const METEOR_LANDED := "Une idole d'obsidienne sort du cratère !"
const METEOR_COLOR := Color(1.0, 0.5, 0.1)
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")
const SpyglassView := preload("res://src/ui/spyglass_view.gd")
const MapMarks := preload("res://src/ui/map_marks.gd")
const Vitals := preload("res://src/ui/hud_vitals.gd")
const Arms := preload("res://src/ui/hud_arms.gd")
const TopBlock := preload("res://src/ui/hud_top.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Compass := preload("res://src/ui/compass.gd")
const Style := preload("res://src/ui/hud_style.gd")
const Minimap := preload("res://src/ui/minimap.gd")
const RitualPanel := preload("res://src/ui/ritual_panel.gd")
const PowerPanel := preload("res://src/ui/power_panel.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const ModeMenu := preload("res://src/ui/mode_menu.gd")
const SpectatorPanel := preload("res://src/ui/spectator_panel.gd")
const EndStats := preload("res://src/ui/end_stats.gd")
const ChallengePanel := preload("res://src/ui/challenge_panel.gd")
const Crown := preload("res://src/game/crown.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const CONVOY_NEWS := {"start": "Un convoi richement chargé prend la route : voir la carte",
		"arrived": "Le convoi est arrivé à bon port", "lost": "La brume a englouti le convoi",
		"looted": "Le convoi est tombé : son chargement est à terre"}
## Le boss caché (MatchClient.dragon_news) : nouvelle -> [texte, grande annonce ?].
const DRAGON_NEWS := {"echo_wake": ["L'écho se brise : quelque chose s'éveille sous la pierre", false],
		"dragon_gate": ["La glace se fend : le sentier de la montagne est ouvert", true],
		"egg": ["La coquille se fissure…", false],
		"dragon_cry": ["Un cri déchire le ciel : un dragon s'est éveillé sur la montagne !", true]}
const ECHO_NEWS := "Un écho répond : %d sur %d"
const SAID := "« %s ! »"   ## ce que crie un dragon (DRAGON_VOICES), écrit en bas de l'écran
const SAID_SECONDS := 1.8
const SAID_NEAR := 70.0    ## m : de plus loin, ses mots de combat ne s'écrivent pas
const GUST_HINT := "Rafale : abritez-vous derrière une colonne"
const GUST_HINT_EVERY := 14.0 ## s
const Controls := preload("res://src/player/controls.gd")
const Interaction := preload("res://src/player/interaction.gd")
const Language := preload("res://src/text/language.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")
const AimName := preload("res://src/ui/aim_name.gd")
const SimGround := preload("res://src/game/sim_ground.gd")

## Repères de chute : distance en mètres -> demi-largeur du trait en pixels.
const DROP_MARKS := {30: 7.0, 50: 5.0}
const DROP_MARK_MIN := 6.0 ## pixels : plus près du réticule, on ne dessine rien

## Rappel des touches, à gauche sous la zone : l'essentiel pendant HELP_SECONDS, tout avec
## la commande « help » (ou avec la carte). Les {action} deviennent les touches choisies
## (controls.gd).
const HELP_SECONDS := 12.0
const CORNER_AT := Vector2(14, 12)
const HELP_SHORT_SIZE := 16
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
## Les mêmes à la manette (pad_rules.gd).
const PAD_HELP := "{walk} : marcher\n{run} : courir\n{jump} : sauter\n" \
		+ "Stick droit : regarder\n" \
		+ "{drop} tenu + stick droit : distance de caméra\n" \
		+ "{fly} : vol libre ({jump} : monter, {crouch} : descendre)\n" \
		+ "{map} : carte — {mute} : couper le son\n{restart} : nouvelle île\n" \
		+ "{menu} : toutes les commandes\n{help} : réduire"
const PAD_MATCH_HELP := "{walk} : marcher — {run} : courir\n" \
		+ "Stick droit : regarder\n" \
		+ "{jump} : sauter — {crouch} : s'accroupir\n" \
		+ "{attack} : attaquer — {roll} : rouler\n" \
		+ "{block} (maintenu) : bloquer, parer, viser\n" \
		+ "Arc : maintenir {attack}, relâcher\n" \
		+ "{swap} : changer d'arme\n" \
		+ "{interact} : prendre, ouvrir, monter à cheval\n" \
		+ "{trade} : échanger avec un marchand\n" \
		+ "{heal} : se soigner\n%s\n" \
		+ "{map} : carte\n" \
		+ "{drop} tenu + stick droit : distance de caméra\n" \
		+ "%s\n{talk} : paroles des habitants\n{mute} : couper le son\n" \
		+ "{menu} : toutes les commandes\n{help} : réduire"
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
		+ "Échap : menu\n" \
		+ "%s : changer les touches\n" \
		+ "{help} : réduire"
## Coup porté sur un mini-boss de hors de son repaire (BossCatalog.OUTSIDE_FACTOR).
const WARDED := "Protégé : avancez dans son repaire pour le blesser vraiment"
## Pourquoi un soin n'a pas commencé (MatchSim._heal_refusal).
const HEAL_REFUSALS := {"full": "Vie déjà pleine", "empty": "Aucun soin de ce type",
		"healing": "Soin déjà en cours", "busy": "Impossible pendant ce geste"}
const DIN_NEAR := 45.0    ## plus près, inutile d'indiquer un combat de boss
const DIN_REPEAT := 12.0  ## secondes entre deux indications
const DIN_WAYS: Array[String] = ["au nord", "au nord-est", "à l'est", "au sud-est", "au sud",
		"au sud-ouest", "à l'ouest", "au nord-ouest"]
const FEED_SECONDS := 7.0
const AIMED_DROP := 34.0    ## px sous le réticule : le nom de celui qu'on vise
const FEED_LINES := 5
const END_DELAY := 1.0 ## secondes avant de pouvoir changer de mode à l'écran de fin

const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED
const GOLD := MenuTheme.GOLD
const DANGER := MenuTheme.DANGER
const THEFT := MenuTheme.THEFT
const MIST_TEXT := MenuTheme.MIST
const FEED_WIDTH := 480.0   ## une nouvelle plus longue passe à la ligne
const BANNER_WIDTH := 780.0
const BANNER_TOP := 104.0   ## sous la boussole, au-dessus du réticule
const CALL_SECONDS := 1.2
const BANNER_SECONDS := 5.0
const DISMOUNT_SECONDS := 6.0 ## rappel « descendre », compté depuis la montée en selle

signal mode_chosen(mode: String) ## à l'écran de fin
signal watch_requested          ## bouton « Regarder la partie »
signal challenges_requested     ## bouton « Défis »

var can_choose := false ## hors ligne : on peut changer de mode à la fin
var restart_help := "{restart} : nouvelle partie" ## dans le rappel des touches
var replay_hint := "{restart} : rejouer" ## à l'écran de fin (en réseau : la salle, main.gd)
var _controls_seen := -1 ## Controls.revision du texte d'aide affiché
var extra_choices: Array = [] ## à l'écran de fin, après les modes : des [clé, nom]
var _din_told := -INF
var _gust_told := -INF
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
var _vitals: Vitals
var _arms: Arms
var _spectate: SpectatorPanel
var _watch_button: Button
var _end_since := 0      ## instant d'apparition de l'écran de fin
var _data: IslandData
var _player: Node3D
var _client: MatchClient
var _info: Label
var _corner: PanelContainer ## zone, château et rappel des touches ; en partie, avec F1 ou la carte
var _hint: Label           ## « F1 : touches · Échap : menu », au début
var _minimap: Minimap
var _help_box: VBoxContainer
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
var _scope: Control
var _top: TopBlock
var _wanted_label: Label
var _stamina_bar: ProgressBar
var _stealth_label: Label
var _mount_label: Label      ## invitation à monter
var _saddle_time := 0.0      ## secondes en selle
var _trade_panel: PanelContainer
var _trade_title: Label
var _trade_lines: Array[Label] = []
var _call_label: Label
var _call_time := 0.0
var _said_label: Label
var ground: SimGround    ## les cachettes, pour ne jamais nommer un combattant caché (aim_name.gd)
var _aim_name := AimName.new()
var _aimed_label: Label
var _said_time := 0.0
var _compass: Compass
var _had_wings := false      ## les ailes de brume sont déjà annoncées
var _banner: Label         ## grandes annonces
var _banner_time := 0.0
var _warned := false       ## ouverture prochaine déjà annoncée
var _crown_told := false   ## l'état de la couronne au départ a été annoncé
var _heal_label: Label
var _heal_box: PanelContainer
var _heal_bar: ProgressBar
var _pickup_label: Label
var _crosshair: Control
var _crosshair_alive := false ## le réticule changeait à l'image d'avant
var _feed: VBoxContainer
var _flash: ColorRect
var _end: ColorRect
var _end_title: Label
var _end_detail: Label
var _end_stats: EndStats
var _ritual: RitualPanel
var _powers: PowerPanel
var _altars: Array[Dictionary] = []
var _death_rank := 0
var _killer := ""
var _hit_marker := 0.0


## `map` peut être null si la vue de l'île n'est pas disponible ; `client` null = promenade.
func setup(data: IslandData, player: Node3D, map: Image, client: MatchClient = null) -> void:
	_data = data
	_player = player
	_client = client
	_build_corner()
	_compass = Compass.new()
	add_child(_compass)
	_anchor(_compass, Vector2(0.5, 0), Vector2(0, 16))
	if client != null:
		_build_game()
		_minimap.setup(map, client, data)
	_build_map(map)
	move_child(_corner, -1) # le rappel des touches reste lisible par-dessus la carte
	if client != null:
		_build_end()
		client.fighter_died.connect(_on_died)
		client.fighter_hurt.connect(_on_hurt)
		client.gates_opened.connect(_on_gates)
		client.match_over.connect(_on_over)
		client.crown_passed.connect(_on_crown)
		client.pinged.connect(func(by: int, pos: Vector3) -> void:
			if by != client.my_id:
				_announce(Language.t("Repère d'un allié à %d m") % roundi(Vector2(
						pos.x - _player.global_position.x, pos.z - _player.global_position.z).length()),
						PingRules.COLOR))
		client.convoy_news.connect(func(state: String) -> void:
			_announce(CONVOY_NEWS[state], GOLD)
			if state == "start":
				_show_banner(CONVOY_NEWS[state]))
		client.meteor_called.connect(func(_pos: Vector3, _seconds: float, hunter: int) -> void:
			var text := METEOR_HUNTED if hunter == client.my_id else METEOR_NEWS
			_announce(text, DANGER)
			_show_banner(text))
		client.meteor_hit.connect(func(_pos: Vector3) -> void:
			_announce(METEOR_LANDED, METEOR_COLOR)
			_show_banner(METEOR_LANDED))
		client.convoy_attacked.connect(func() -> void:
			_announce("Les gardes du convoi vous attaquent", THEFT))
		client.fighter_left.connect(func(_id: int, who: String) -> void:
			_announce(Language.t("%s est parti : un bot prend sa place") % who, FADED))
		client.fighter_blocked.connect(_on_blocked)
		client.too_tired.connect(_on_tired)
		client.fighter_revived.connect(_on_revived)
		client.ritual_broken.connect(func(why: String) -> void:
			_announce(RITUAL_BROKEN.get(why, "Le rituel est interrompu"), DANGER))
		client.power_gained.connect(func(id: int, key: String) -> void:
			if id == client.my_id:
				_powers.gain(key))
		client.traded.connect(func() -> void: _announce("Échange conclu", GOLD))
		client.crime_seen.connect(_on_crime)
		client.creature_slain.connect(_on_creature_slain)
		client.dragon_news.connect(_on_dragon_news)
		client.boss_din.connect(_on_din)
		client.boss_warned.connect(_on_boss_warned)
		client.forgiven.connect(func() -> void: _announce("Les gardes vous ont oublié", GOLD))
		client.headshot.connect(_on_headshot)
		client.technique.connect(_on_technique)
		client.heal_interrupted.connect(_call.bind("Soin interrompu", DANGER))
		client.heal_refused.connect(_on_heal_refused)
		client.boss_warded.connect(func() -> void: _call(WARDED, TEXT))
		client.boss_yielded.connect(func() -> void: _announce(Catalog.CASTLE.yield_announce, GOLD))


func _label(font_size: int, color := TEXT) -> Label:
	return Style.label(font_size, color)


## Haut gauche : la zone et le château, puis le rappel des touches, qui s'efface.
func _build_corner() -> void:
	_corner = MenuTheme.holder(Style.plate(Style.PLATE_ACTIVE, Color.TRANSPARENT, Vector2(14, 10)))
	_corner.position = CORNER_AT
	_corner.visible = not training # la leçon prend sa place
	add_child(_corner)
	var column := _box(_corner, 6)
	var where := HBoxContainer.new()
	where.mouse_filter = Control.MOUSE_FILTER_IGNORE
	where.add_theme_constant_override("separation", 10)
	column.add_child(where)
	var castle := Icons.Icon.new("gate", 26.0, GOLD)
	castle.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	where.add_child(castle)
	_info = _label(18)
	_info.visible = not training
	where.add_child(_info)
	_help_box = _box(column, 6)
	var line := ColorRect.new()
	line.color = Color(MenuTheme.EDGE, 0.7)
	line.custom_minimum_size.y = 2
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_help_box.add_child(line)
	_help = _label(HELP_SHORT_SIZE, FADED)
	_help.visible = not training
	_help_box.add_child(_help)
	_fill_help()


# --- Construction ------------------------------------------------------------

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
	_flash.color = Color(MenuTheme.HURT_FLASH, 0.0)
	_full(_flash, self)
	move_child(_flash, 0)
	_game = Control.new()
	_scope = SpyglassView.new()
	_scope.visible = false
	_game.add_child(_scope)
	_game.theme = Style.theme()
	_full(_game, self)

	_minimap = Minimap.new()
	_game.add_child(_minimap)
	_anchor(_minimap, Vector2(1, 0), Vector2(-Style.MARGIN, Style.MARGIN))

	_top = TopBlock.new() # sous la mini-carte
	_game.add_child(_top)
	_anchor(_top, Vector2(1, 0), Vector2(-Style.MARGIN, Style.MARGIN + Style.MAP_SIZE + 10.0))
	_status = _top.status
	_wanted_label = _top.wanted

	_powers = PowerPanel.new()
	_full(_powers, _game)
	_altars = AltarPlan.make(_data)
	_ritual = RitualPanel.new()
	_game.add_child(_ritual)
	_anchor(_ritual, Vector2(0.5, 0.74), Vector2.ZERO)

	_column = _box(_game, 6) # l'allié au-dessus de ma vie
	_anchor(_column, Vector2(0, 1), Vector2(Style.MARGIN, -Style.MARGIN))
	_vitals = Vitals.new()
	_column.add_child(_vitals)
	_stealth_label = _vitals.stealth_label
	_stamina_bar = _vitals.stamina_bar

	_arms = Arms.new()
	_game.add_child(_arms)
	_anchor(_arms, Vector2(1, 1), Vector2(-Style.MARGIN, -Style.MARGIN))

	_heal_box = _floating(Vector2(0, 205))
	var heal := _box(_heal_box, 4)
	_heal_label = _centered(heal, 18)
	_heal_bar = MenuTheme.bar(MenuTheme.HEALING, Vector2(320, 12))
	heal.add_child(_heal_bar)

	_call_label = _announcement(32, Vector2(0, -62))
	_banner = _announcement(30, Vector2.ZERO)
	_anchor(_banner, Vector2(0.5, 0), Vector2(0, BANNER_TOP))
	_pickup_label = _announcement(22, Vector2(0, 92))
	_mount_label = _announcement(22, Vector2(0, 144))
	_said_label = _announcement(24, Vector2(0, 258)) # sous le panneau de soin

	_aimed_label = _announcement(20, Vector2(0, AIMED_DROP))

	_trade_panel = _floating(Vector2(0, 205))
	_trade_panel.add_theme_stylebox_override("panel",
			Style.plate(Color(MenuTheme.BACK, 0.9), GOLD, Vector2(18, 10)))
	_trade_panel.custom_minimum_size = Vector2(620, 0)
	var stall := _box(_trade_panel, 6)
	_trade_title = _centered(stall, 21, GOLD)
	for k in Trading.DEALS:
		var line := _label(19)
		stall.add_child(line)
		_trade_lines.append(line)

	_crosshair = Control.new()
	_full(_crosshair, _game)
	_crosshair.draw.connect(_draw_crosshair)

	_feed = _box(_game, 3) # en haut à gauche, sous le rappel des touches quand il est là
	_feed.position = Vector2(Style.MARGIN, Style.MARGIN)

	_hint = _label(18, FADED)
	_game.add_child(_hint)
	_anchor(_hint, Vector2(0.5, 1), Vector2(0, -8))

	_spectate = SpectatorPanel.new()
	_game.add_child(_spectate)
	_anchor(_spectate, Vector2(0.5, 1), Vector2(0, -14))
	_spectate.visible = false


## Un panneau caché, centré à « offset » du milieu de l'écran.
func _floating(offset: Vector2) -> PanelContainer:
	var panel := MenuTheme.holder(Style.plate(Style.PLATE_ACTIVE))
	panel.visible = false
	_game.add_child(panel)
	_anchor(panel, Vector2(0.5, 0.5), offset)
	return panel


## Un texte sur son propre panneau, serré autour de lui : annonces et invites.
func _announcement(font_size: int, offset: Vector2) -> Label:
	var label := _label(font_size, GOLD)
	label.add_theme_stylebox_override("normal",
			Style.plate(Style.PLATE, Color.TRANSPARENT, Vector2(18, 3)))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.visible = false
	_game.add_child(label)
	_anchor(label, Vector2(0.5, 0.5), offset)
	return label


func _build_end() -> void:
	_end = ColorRect.new()
	_end.color = MenuTheme.DIM
	_end.theme = MenuTheme.theme()
	_full(_end, self)
	_end.mouse_filter = Control.MOUSE_FILTER_STOP # un clic à côté ne reprend pas la souris
	_end.visible = false
	var centre := CenterContainer.new()
	_full(centre, _end)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	box.custom_minimum_size.x = 760
	centre.add_child(MenuTheme.frame(box))
	_end_title = _centered(box, 72)
	_end_title.add_theme_constant_override("outline_size", 14)
	_end_detail = _centered(box, 22)
	_end_stats = EndStats.new()
	box.add_child(_end_stats)
	_watch_button = Button.new()
	_watch_button.text = "V · Regarder la partie"
	_watch_button.add_theme_font_size_override("font_size", MenuTheme.BUTTON_FONT)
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
	challenges.add_theme_font_size_override("font_size", MenuTheme.BUTTON_FONT)
	challenges.custom_minimum_size = Vector2(200, 44)
	challenges.focus_mode = Control.FOCUS_NONE
	challenges.pressed.connect(challenges_requested.emit)
	buttons.add_child(challenges)
	_centered(box, 26, GOLD).text = Controls.fill(Language.t(replay_hint))
	if can_choose:
		_centered(box, 20).text = "Ou changer de mode :"
		var choice := ModeMenu.new()
		choice.delay = END_DELAY
		box.add_child(choice)
		choice.setup(22, 300.0, true, extra_choices)
		choice.chosen.connect(mode_chosen.emit)


func _build_map(map: Image) -> void:
	_map_root = ColorRect.new()
	(_map_root as ColorRect).color = MenuTheme.DIM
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
		legend.add_theme_stylebox_override("normal", MenuTheme.panel())
		legend.text = "Trait plein : bord de la brume — pointillés : prochain cercle"
		legend.visible = not training
		_map_root.add_child(legend)
		_anchor(legend, Vector2(0.5, 0), Vector2(0, 4))
	_marker = Polygon2D.new()
	# Flèche pointant vers le haut (nord, -Z).
	_marker.polygon = PackedVector2Array([Vector2(0, -13), Vector2(9, 10),
			Vector2(0, 5), Vector2(-9, 10)])
	_marker.color = MenuTheme.GOLD_LIGHT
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
	_circles.draw_arc(centre, radius + side * 0.5, 0.0, TAU, 128, MenuTheme.MIST_VEIL, side)
	_circles.draw_arc(centre, maxf(radius, 1.0), 0.0, TAU, 128, MIST_TEXT, 3.0, true)
	if absf(next - radius) > 1.0:
		var dashes := 48
		for k in dashes:
			var a := k * TAU / dashes
			_circles.draw_arc(centre, maxf(next, 1.0), a, a + TAU / dashes * 0.6, 4, Color.WHITE, 2.5, true)
	MapMarks.caves(_circles, _data, side)
	for church: Dictionary in _data.churches:
		var spot: Vector2 = (church.pos + Vector2.ONE * IslandData.HALF) * scale_px
		for line: Array in [[Color.BLACK, 8.0, 1.5], [Color.WHITE, 4.0, 0.0]]:
			var long: float = 10.0 + line[2]
			_circles.draw_line(spot + Vector2(0, -long), spot + Vector2(0, long), line[0], line[1])
			_circles.draw_line(spot + Vector2(-long * 0.7, -long * 0.3),
					spot + Vector2(long * 0.7, -long * 0.3), line[0], line[1])
	_draw_allies()
	_draw_convoy(scale_px)
	_draw_meteor(scale_px)
	for mark: Dictionary in _client.pings:
		var spot := (Vector2(mark.pos.x, mark.pos.z) + Vector2.ONE * IslandData.HALF) * scale_px
		_circles.draw_arc(spot, 11.0, 0.0, TAU, 24, Color.BLACK, 6.0, true)
		_circles.draw_arc(spot, 11.0, 0.0, TAU, 24, PingRules.COLOR, 3.0, true)
		_circles.draw_circle(spot, 3.5, PingRules.COLOR)
	for mark: Dictionary in _client.crowns:
		var at := (Vector2(mark.pos.x, mark.pos.z) + Vector2.ONE * IslandData.HALF) \
				/ (IslandData.HALF * 2.0) * side
		Compass.draw_crown(_circles, at, 1.6)


## Sur la carte : le point d'impact de la météorite, puis son cratère.
func _draw_meteor(scale_px: float) -> void:
	if _client.meteor.is_empty():
		return
	var pos: Vector3 = _client.meteor.pos
	var at := (Vector2(pos.x, pos.z) + Vector2.ONE * IslandData.HALF) * scale_px
	_circles.draw_circle(at, 9.0, Color.BLACK)
	_circles.draw_circle(at, 6.5, METEOR_COLOR)
	if float(_client.meteor.left) > 0.0:
		_circles.draw_arc(at, 15.0, 0.0, TAU, 24, DANGER, 3.0, true)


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
	var draw: float = me.get("draw_seen", me.get("draw", -1.0))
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
		return Language.t("Vous")
	if _client.is_ally(id):
		return Language.t("Votre allié") if Rules.MODES[_client.mode].team_size == 2 else Language.t("Un allié")
	var creature := _client.creature_title(id)
	if creature != "":
		return creature
	return _client.names.get(id, Language.t("Combattant %d") % id)


## Un combattant en complément : son nom, ou « le combattant 7 ».
func _of(id: int) -> String:
	return _client.names[id] if _client.names.has(id) else Language.t("le combattant %d") % id


func _cause_name(cause: String) -> String:
	return Language.t(Rules.cause(cause).get("name", cause))


func _on_died(id: int, by: int, cause: String, rank: int) -> void:
	var text: String
	var color := TEXT
	if cause == "mist" or by == 0:
		text = Language.t("Vous avez péri dans la brume") if id == _client.my_id \
				else Language.t("%s a péri dans la brume") % _who(id)
	elif id == _client.my_id:
		text = Language.t("%s vous a éliminé (%s)") % [_who(by), _cause_name(cause)]
	elif by == _client.my_id:
		text = Language.t("Vous avez éliminé %s (%s)") % [_of(id), _cause_name(cause)]
		color = GOLD
	elif _client.is_ally(id):
		text = (Language.t("%s a éliminé votre allié (%s)") if Rules.MODES[_client.mode].team_size == 2 \
				else Language.t("%s a éliminé un allié (%s)")) % [_who(by), _cause_name(cause)]
		color = DANGER
	else:
		text = Language.t("%s a éliminé %s (%s)") % [_who(by), _of(id), _cause_name(cause)]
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
	var text: String
	if _client != null:
		text = match_help(restart_help)
		if Rules.MODES[_client.mode].team_size > 1:
			text += "\n" + Language.t("{ping} : repère d'équipe")
	elif Controls.pad_active:
		text = Language.t(PAD_HELP)
	else:
		text = Language.t(HELP) % Controls.MENU_LABEL
	if not _help_full:
		text = Language.t(HELP_SHORT) % Language.t(WALK_SHORT if _client == null else MATCH_SHORT)
	_controls_seen = Controls.revision
	_help.text = Controls.fill(text)
	_help.add_theme_font_size_override("font_size", HELP_FULL_SIZE if _help_full else HELP_SHORT_SIZE)
	if _corner != null:
		_corner.reset_size() # reprend la taille du texte


## Rappel des touches en partie ; les soins viennent des données (Rules.CONSUMABLES).
static func match_help(restart := "{restart} : nouvelle partie") -> String:
	var lines := PackedStringArray()
	var last := ""
	for kind: String in Rules.CONSUMABLES:
		last = Controls.label(Controls.SUPPLY_PREFIX + kind)
		lines.append(Language.t("%s : %s") % [last, Language.t(Rules.CONSUMABLES[kind].name).to_lower()])
	if Controls.pad_active:
		return Controls.fill(Language.t(PAD_MATCH_HELP) % ["%s\n%s" % [" — ".join(lines), Arms.drop_line()],
				Language.t(restart)])
	var supplies := Language.t("%s\n%s tenu + %s à %s : jeter") % [" — ".join(lines), Controls.label("drop"),
			Controls.label("slot1"), last]
	return Controls.fill(Language.t(MATCH_HELP) % [supplies, Language.t(restart), Controls.MENU_LABEL])


func _on_tired() -> void:
	_vitals.tired()


func _on_headshot(id: int, by: int) -> void:
	var mine := id == _client.my_id
	if not mine and by != _client.my_id:
		return
	_call("Tête !", DANGER if mine else GOLD)


## Suit « Tête ! » : la technique, plus rare à lire, la remplace.
func _on_technique(id: int, by: int, key: String) -> void:
	var mine := id == _client.my_id
	if not mine and by != _client.my_id:
		return
	_call(Techniques.TECHNIQUES[key].label, DANGER if mine else GOLD)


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
	MenuTheme.tint(_call_label, color)
	_call_time = CALL_SECONDS


## Aucune annonce : c'est la grosse cloche du château qui le dit (game_sounds.gd).
func _on_gates() -> void:
	_warned = true


func _on_creature_slain(_id: int, _by: int, kind: String) -> void:
	var text: String = Catalog.KINDS[kind].get("fallen", "")
	if text != "":
		_announce(text, GOLD)
		_show_banner(text)


## Succès acquis en pleine partie (les autres sont annoncés à l'écran de fin).
func announce_challenges(done: Array) -> void:
	if not done.is_empty():
		_announce(EndStats.challenge_line(done), GOLD)


## L'île générée ici n'est pas celle de l'hôte (MatchClient.island_matches).
func warn_island() -> void:
	_announce(Language.t("Votre île diffère de celle de l'hôte : mettez le jeu à jour"), DANGER)


func _on_dragon_news(what: String, info: Dictionary) -> void:
	if what == "echo" and info.ok and int(info.n) < DragonCatalog.ECHOES.size():
		_announce(Language.t(ECHO_NEWS) % [info.n, DragonCatalog.ECHOES.size()], GOLD)
	if DRAGON_NEWS.has(what):
		_announce(DRAGON_NEWS[what][0], GOLD)
		if DRAGON_NEWS[what][1]:
			_show_banner(DRAGON_NEWS[what][0])
	if Sounds.VOICE_NEWS.has(what):
		_say(_client.data.dragon.get("kind", ""), Sounds.VOICE_NEWS[what])


## Le mot qu'un dragon crie en préparant son attaque.
func _on_boss_warned(id: int, move: String, _zones: Array, _seconds: float) -> void:
	var info: Dictionary = _client.creatures.get(id, {})
	var what: String = Sounds.MOVE_SOUNDS.get(move, {}).get("shout", "")
	if what != "" and not info.is_empty() and _player.global_position.distance_to(info.pos) <= SAID_NEAR:
		_say(info.kind, what)


func _say(kind: String, what: String) -> void:
	var word: String = Sounds.DRAGON_VOICES.get(kind, {}).get(what, ["", ""])[1]
	if word != "":
		_said_label.text = Language.t(SAID) % word
		_said_time = SAID_SECONDS


## Une rafale de la montagne arrive sur le joueur (main.gd le dit) : un conseil, de temps en temps.
func tell_gust() -> void:
	if _client.time - _gust_told >= GUST_HINT_EVERY:
		_gust_told = _client.time
		_call(GUST_HINT, DANGER)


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
	return Language.t("On se bat contre %s %s, à %d m") % [Language.t(who), Language.t(DIN_WAYS[sector]),
			roundi(way.length() / 10.0) * 10]


## call : la faire sonner (signal banner_called).
func _show_banner(text: String, call := true) -> void:
	_banner.text = text
	# Trop longue pour une ligne (en anglais surtout) : elle passe à la suivante.
	var wide := ThemeDB.fallback_font.get_multiline_string_size(Language.t(text),
			HORIZONTAL_ALIGNMENT_LEFT, -1, _banner.get_theme_font_size("font_size")).x > BANNER_WIDTH
	_banner.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if wide else TextServer.AUTOWRAP_OFF
	_banner.custom_minimum_size.x = BANNER_WIDTH if wide else 0.0
	_banner_time = BANNER_SECONDS
	if call:
		banner_called.emit()


## Les ailes reçues : dire une fois comment s'en servir.
func _tell_wings() -> void:
	var have: bool = _client.me.get("glide", false)
	if have and not _had_wings:
		_show_banner(Language.t("Ailes de brume : en tombant de haut, tenez %s pour planer") % Controls.label("jump"))
	_had_wings = have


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
		_announce(Language.t("%s prend la couronne") % _who(id), GOLD)


## Annonce anticipée, une seule fois : peu de temps ou peu de survivants avant l'ouverture.
func _update_banner(delta: float) -> void:
	if training: # ni survivants à compter, ni château qui s'ouvre
		return
	if not _warned and not _client.gates_open:
		var survivors := Rules.gate_survivors(_client.settings)
		if survivors > 0 and _client.alive <= survivors + Rules.GATE_WARNING_SURVIVORS - Rules.GATE_SURVIVORS:
			_warned = true
			_show_banner(Language.t("Plus que %d survivants : le château va s'ouvrir") % _client.alive)
		elif _client.time >= Rules.gate_after(_client.settings) - Rules.GATE_WARNING_SECONDS:
			_warned = true
			_show_banner(Language.t("Le château s'ouvre dans %s") % _clock(Rules.gate_after(_client.settings) - _client.time))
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
	var line := MenuTheme.holder(Style.plate(Color(0, 0, 0, 0.3), Color.TRANSPARENT, Vector2(10, 1)))
	line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var label := _label(19, color)
	label.text = text
	if ThemeDB.fallback_font.get_string_size(Language.t(text), HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x > FEED_WIDTH:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.custom_minimum_size.x = FEED_WIDTH
	line.add_child(label)
	line.set_meta("age", 0.0)
	_feed.add_child(line)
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
	_end_title.text = Language.t("VICTOIRE") if won else Language.t("DÉFAITE")
	MenuTheme.tint(_end_title, GOLD if won else DANGER)
	var kills: int = _client.me.kills
	var lines := Language.t("Rang %d sur %d — %d %s") % [rank,
			ceili(float(_client.fighter_count) / size), kills,
			Language.t("élimination") if _one(kills) else Language.t("éliminations")]
	if won and not _client.me.alive:
		lines += Language.t("\nVotre allié a remporté la partie pour vous deux") if size == 2 \
				else Language.t("\nVotre équipe a remporté la partie")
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
	_corner.visible = false
	_game.visible = false
	_spectate.visible = false
	_map_root.visible = false


## Le singulier : « 0 élimination » en français, « 0 eliminations » en anglais.
static func _one(count: int) -> bool:
	return count == 1 or (count == 0 and Language.current == Language.DEFAULT)


## « Gagnant : combattant 7 », ou les membres de l'équipe gagnante.
func _winners(size: int) -> String:
	if size == 1 or _client.winner_team < 0:
		return Language.t("Gagnant : %s") % _client.title(_client.winner_id)
	var ids := PackedStringArray()
	var named := PackedStringArray()
	for id in range(_client.winner_team * size + 1, mini((_client.winner_team + 1) * size, _client.fighter_count) + 1):
		ids.append(str(id))
		named.append(_client.title(id))
	var link := Language.t(" et ") if size == 2 else ", "
	if Array(ids).any(func(id: String) -> bool: return _client.names.has(id.to_int())):
		return Language.t("Gagnants : %s") % link.join(named)
	return Language.t("Gagnants : le %s des combattants %s") % [
			Language.t(Rules.MODES[_client.mode].team), link.join(ids)]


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


## Sous le réticule : le nom de celui qu'on vise, en rose pour un allié.
func _update_aimed(delta: float) -> void:
	var id := 0
	if _player.has_method("aimed_fighter"):
		id = _aim_name.follow(delta, _player.aimed_fighter(AimName.REACH), _client, ground, _player.eye())
	_aimed_label.visible = id != 0
	if id != 0:
		_aimed_label.text = _client.title(id)
		MenuTheme.tint(_aimed_label, Rules.ALLY_COLOR if _client.is_ally(id) else TEXT)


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
		row.health.text = Language.t("Vie : %d / %d") % [ceili(mate.hp), roundi(Rules.MAX_HP)] if mate.alive \
				else Language.t("à terre")
		var who: String = _client.names.get(id, Language.t("Allié"))
		var line := Language.t("%s — à %d m — %s") % [who, roundi(Vector2(to.x, to.z).length()),
				Language.t(Rules.WEAPONS[held if held != "" else "fists"].name)]
		if not mate.alive:
			line = Language.t("%s — à terre") % who
		elif not _client.me.alive:
			line = "%s — %s" % [who, Language.t(Rules.WEAPONS[held if held != "" else "fists"].name)]
		row.title.text = line
		MenuTheme.tint(row.title, Rules.ALLY_COLOR if mate.alive else FADED)
		row.icon.set_icon(held if held != "" else "fists", Rules.ALLY_COLOR if mate.alive else FADED)
		if mate.alive and _client.me.alive:
			bearings.append(Compass.bearing_of(to))
	_compass.allies = bearings


func _ally_row() -> Dictionary:
	var compact: bool = Rules.MODES[_client.mode].team_size > 2 # jusqu'à 7 barres : serrées
	var panel := MenuTheme.holder(Style.plate(Style.PLATE, Color.TRANSPARENT,
			Vector2(10, 3) if compact else Vector2(12, 8)))
	_column.add_child(panel)
	_column.move_child(panel, _vitals.get_index())
	var box := _box(panel, 0 if compact else 3)
	var head := HBoxContainer.new()
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_theme_constant_override("separation", 8)
	box.add_child(head)
	var icon := Icons.Icon.new("fists", 16.0 if compact else 22.0, Rules.ALLY_COLOR)
	head.add_child(icon)
	var title := _label(13 if compact else 16, Rules.ALLY_COLOR)
	head.add_child(title)
	var bar := MenuTheme.bar(Rules.ALLY_COLOR.darkened(0.35), 
			Vector2(220, 6) if compact else Vector2(Vitals.WIDTH - 24.0, 18))
	bar.max_value = Rules.MAX_HP
	box.add_child(bar)
	var health := _label(14)
	health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	health.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_full(health, bar)
	return {"compact": compact, "panel": panel, "title": title, "bar": bar, "health": health, "icon": icon}


# --- Mise à jour -------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if Controls.hit(event, "map"):
		toggle_map()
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
	var asked := _map_root.visible or _help_full
	var shown := 1.0 if asked else clampf(HELP_SECONDS - _age, 0.0, 1.0)
	if _client != null:
		shown = 1.0 if asked else 0.0
		if _corner.visible != (asked and not training and not at_end()):
			_corner.visible = asked and not training and not at_end()
	_help_box.modulate.a = shown
	if _help_box.visible != (_help.visible and shown > 0.0):
		_help_box.visible = _help.visible and shown > 0.0
		_corner.reset_size()
	if _feed != null:
		_feed.position.y = _corner.position.y + _corner.size.y + 8.0 if _corner.visible else float(Style.MARGIN)
	var p := _player.global_position
	var zone := Language.t(_data.zone_name(p.x, p.z))
	for lair in _data.lairs + _data.caves:
		if Vector2(p.x, p.z).distance_to(lair.pos) < float(lair.clear):
			zone = "%s — %s" % [Language.t(lair.spec.name), zone]
	for place in _data.places: # le nom du lieu où l'on se trouve
		var spec: Dictionary = PlaceCatalog.PLACES[place.kind]
		if Vector2(p.x, p.z).distance_to(place.pos) < float(spec.clear):
			zone = "%s — %s" % [Language.t(spec.name), zone]
	var text := Language.t("%s\nChâteau : %d m\nÎle n° %d") % [zone,
			roundi(Vector2(p.x, p.z).length()), _data.seed_value]
	if _player.flying:
		text += Language.t("\nVol libre")
	elif _player.swimming:
		text += Language.t("\nÀ la nage")
	if _info.text != text:
		_info.text = text
		_corner.reset_size.call_deferred() # le bloc ne reste pas à sa plus grande largeur
	var camera := get_viewport().get_camera_3d()
	var look := -camera.global_basis.z if camera != null \
			else Vector3.FORWARD.rotated(Vector3.UP, _player.heading)
	_compass.visible = not _map_root.visible and (_end == null or not _end.visible)
	var bearings := PackedFloat32Array()
	if _client != null:
		for mark: Dictionary in _client.crowns:
			bearings.append(Compass.bearing_of(mark.pos - p))
	_compass.crowns = bearings
	var marked := PackedFloat32Array()
	if _client != null:
		for mark: Dictionary in _client.pings:
			marked.append(Compass.bearing_of(mark.pos - p))
	# La météorite, tant qu'elle tombe : un repère de plus sur la boussole.
	if _client != null and float(_client.meteor.get("left", 0.0)) > 0.0:
		marked.append(Compass.bearing_of(_client.meteor.pos - p))
	_compass.pings = marked
	_compass.point(look, p, _client != null and _client.gates_open)
	if _client != null:
		_update_game(delta, p)
	if _map_root.visible and _map != null:
		var view := _map_root.size
		# Tant que le rappel des touches est affiché, la carte lui laisse le côté gauche.
		var reserved := _corner.position.x + _corner.size.x if _corner.visible and _help_box.visible else 0.0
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
	for line: Control in _feed.get_children():
		var age: float = line.get_meta("age") + delta
		line.set_meta("age", age)
		line.modulate.a = clampf(FEED_SECONDS - age, 0.0, 1.0)
		if age >= FEED_SECONDS:
			line.queue_free()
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
	_minimap.point(p, float(_player.heading))
	_hint.text = Controls.fill(Language.t("{help} : touches  ·  %s : menu")) \
			% (Controls.menu_label() if Controls.pad_active else Language.t("Échap"))
	_hint.visible = not training and not spectating and _age < Style.HINT_SECONDS
	_update_allies(p)
	_update_status(p)
	_powers.visible = not spectating
	var near: int = me.get("altar_near", -1)
	_powers.show_state(me, _altars[near].power if near >= 0 and near < _altars.size() else "")
	_ritual.visible = not spectating
	_ritual.show_state(me, _client.rituals, p, Rules.MODES[_client.mode].team_size > 1,
			_client.allies.values().any(func(a: Dictionary) -> bool: return not a.alive))
	_said_time = maxf(_said_time - delta, 0.0)
	if spectating: # plus rien à moi à afficher
		_wanted_label.visible = false
		_spectate.show_watch(_client.watch, _who(_client.watch.id), can_choose)
		for node: Control in [_heal_box, _call_label, _said_label, _banner, _pickup_label, _mount_label, _trade_panel, _aimed_label]:
			node.visible = false
		return
	_update_gear(me)
	_vitals.show_stealth(me)
	_vitals.show_stamina(delta, me)
	_tell_crown()
	_tell_wings()
	_update_banner(delta)
	_call_time = maxf(_call_time - delta, 0.0)
	_call_label.visible = _call_time > 0.0
	_call_label.modulate.a = clampf(_call_time * 3.0, 0.0, 1.0)
	_said_label.visible = _said_time > 0.0
	_said_label.modulate.a = clampf(_said_time * 3.0, 0.0, 1.0)
	_update_aimed(delta)
	_update_mount(me, p, delta)
	_update_trade(me)
	_update_pickup(me, p)
	# Au repos, le réticule ne change pas : on ne le redessine qu'en visant ou en touchant.
	_scope.visible = _player.get("scoping") == true
	var alive: bool = _hit_marker > 0.0 or _player.get("aiming") == true or float(me.get("draw_seen", me.get("draw", -1.0))) >= 0.0
	if alive or _crosshair_alive:
		_crosshair.queue_redraw()
	_crosshair_alive = alive


## La carte, comme avec la touche M.
func toggle_map() -> void:
	_map_root.visible = not _map_root.visible


static func clock_text(seconds: float) -> String:
	return _clock(floorf(seconds))


static func _clock(seconds: float) -> String:
	var s := maxi(ceili(seconds), 0)
	@warning_ignore("integer_division")
	return "%d:%02d" % [s / 60, s % 60]


func _update_status(p: Vector3) -> void:
	_top.show_match(_client, Vector2(p.x, p.z).length(), training, _clock)


func _update_gear(me: Dictionary) -> void:
	_vitals.show_gear(me)
	_arms.show_arms(me)
	_heal_box.visible = me.heal_left > 0.0
	if not _heal_box.visible:
		return
	var kind: String = me.get("heal_item", "")
	if not Rules.CONSUMABLES.has(kind):
		kind = "bandage"
	var item: Dictionary = Rules.CONSUMABLES[kind]
	_heal_label.text = Language.t("%s : +%d PV… (frapper, rouler ou être touché annule)") % [
			Language.t(item.name), roundi(item.heal)]
	_heal_bar.max_value = item.seconds
	_heal_bar.value = float(item.seconds) - float(me.heal_left)


## Le sac en texte : places prises, puis une ligne par sorte avec sa touche.
static func bag_text(supplies: Dictionary) -> String:
	var lines := Arms.bag_header(supplies)
	for kind: String in Rules.CONSUMABLES:
		lines += "\n%s · %s × %d" % [Controls.label(Controls.SUPPLY_PREFIX + kind),
				Language.t(Rules.CONSUMABLES[kind].name), supplies.get(kind, 0)]
	return lines + Arms.drop_line()


## Les échanges du marchand voisin, ou l'invitation à les voir.
func _update_trade(me: Dictionary) -> void:
	var trade: Dictionary = me.get("trade", {})
	var open: bool = not trade.is_empty() and _player.get("trading") == true
	_trade_panel.visible = open
	if trade.is_empty():
		return
	if not open:
		var offer := Language.t("%s : échanger avec %s") % [Controls.label("trade"),
				Language.t(Catalog.KINDS[trade.kind].name)]
		_mount_label.text = offer if not _mount_label.visible else _mount_label.text + "\n" + offer
		_mount_label.visible = true
		_mount_label.modulate.a = 1.0
		return
	_mount_label.visible = false
	_trade_title.text = Language.t("%s — %s : fermer") % [Catalog.title(trade.kind), Controls.label("trade")]
	for k in _trade_lines.size():
		var line := _trade_lines[k]
		line.visible = k < trade.deals.size()
		if not line.visible:
			continue
		var deal: Dictionary = trade.deals[k]
		var why := Trading.problem(deal, me)
		line.text = Language.t("%s · Donner %s  →  recevoir %s%s") % [Controls.deal_label(k),
				Trading.label(deal.give),
				Trading.label(deal.get), "" if why == "" else "  (%s)" % why]
		MenuTheme.tint(line, TEXT if why == "" else FADED)


## Vie de la monture et, au début, comment en descendre ; près d'une monture, l'invitation à monter,
## seulement si la touche le ferait vraiment maintenant (interaction.gd).
func _update_mount(me: Dictionary, p: Vector3, delta: float) -> void:
	var kind: String = me.get("mount", "")
	_vitals.show_mount(me)
	var key := Controls.label("mount")
	_mount_label.modulate.a = 1.0
	if kind != "" or me.has("aboard"):
		_saddle_time += delta
		_mount_label.visible = _saddle_time < DISMOUNT_SECONDS
		_mount_label.modulate.a = clampf(DISMOUNT_SECONDS - _saddle_time, 0.0, 1.0)
		_mount_label.text = Language.t("%s : descendre") % key
		return
	_saddle_time = 0.0
	var near: String = me.get("mount_near", "")
	var taking: bool = Controls.share_key("mount", "interact") and (Interaction.can_pick(me, _client.loot.values(), p)
			or (_player.has_method("interact_action") and _player.interact_action() != "mount"))
	_mount_label.visible = near != "" and not taking
	if _mount_label.visible:
		var verb := "%s : conduire %s" if Catalog.KINDS[near].has("drive") else "%s : monter %s"
		if me.get("board", false):
			verb = "%s : embarquer dans %s"
		_mount_label.text = Language.t(verb) % [key, Language.t(Catalog.KINDS[near].name)]


## L'objet que « ramasser » prendra ; à défaut, le plus proche à portée et pourquoi
## il reste au sol.
func _update_pickup(me: Dictionary, p: Vector3) -> void:
	if me.get("mount", "") != "" or me.has("aboard") or _trade_panel.visible: # en selle, on ne ramasse rien
		_pickup_label.visible = false
		return
	var chest: Dictionary = me.get("chest_near", {})
	var key := Controls.label("interact")
	if not chest.is_empty(): # la touche ouvre le coffre avant de ramasser
		_pickup_label.visible = true
		_pickup_label.text = Language.t("%s : %s") % [key,
				Language.t("voler dans le coffre") if chest.owned else Language.t("ouvrir le coffre")]
		MenuTheme.tint(_pickup_label, THEFT if chest.owned else GOLD)
		return
	var shield: int = me.get("shield", 0)
	var supplies: Dictionary = me.get("supplies", {})
	var best := Rules.nearest_pickup(p, _client.loot.values(), me.armor, supplies, me.arrows,
			shield, me.get("boots", 0))
	var takes := not best.is_empty()
	# Ce qu'on vise passe devant s'il sert ; sinon, faute d'objet utile à prendre, on lit son nom.
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		var eye := camera.global_position
		var forward := -camera.global_basis.z
		var aimed := {}
		if int(me.get("altar_near", -1)) < 0:
			aimed = Rules.aimed_pickup(_client.loot.values(), eye, forward, p, me)
		if not aimed.is_empty():
			best = aimed
			takes = true
		elif not takes:
			best = Rules.aimed_item(_client.loot.values(), eye, forward, p)
	if best.is_empty():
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
		name_text = Language.t(item.name) if int(best.amount) <= 1 \
				else "%s (%d)" % [Language.t(item.name), best.amount]
		var out := Rules.swap_out(supplies, best.kind)
		if out != "":
			note = Language.t(" — remplace %s") % Language.t(Rules.CONSUMABLES[out].name)
		elif Rules.bag_room(supplies, best.kind) <= 0:
			note = Arms.full_bag_note() \
					if Rules.bag_count(supplies) >= Rules.BAG_SIZE else Language.t(" — vous en avez assez")
	else:
		match best.kind:
			"weapon":
				name_text = Language.t(Rules.WEAPONS[best.item].name)
				if int(best.amount) > 0:
					name_text += Language.t(" (+%d flèches)") % best.amount
				var weapons: Array = me.weapons
				if weapons[0] != "" and weapons[1] != "" and weapons[me.slot] != best.item:
					note = Language.t(" — remplace %s") % Language.t(Rules.WEAPONS[weapons[me.slot]].name)
			"armor":
				name_text = Language.t("Armure niveau %d") % best.amount
				if int(best.amount) <= int(me.armor):
					note = Language.t(" — pas meilleure que la vôtre")
			"boots":
				name_text = Language.t(Rules.BOOT_NAMES[clampi(best.amount, 1, 3)])
				if int(best.amount) <= int(me.get("boots", 0)):
					note = Language.t(" — pas meilleures que les vôtres")
			"shield":
				name_text = Language.t(Rules.SHIELD_NAMES[clampi(best.amount, 1, Rules.SHIELD_NAMES.size() - 1)])
				if int(best.amount) <= shield:
					note = Language.t(" — pas meilleur que le vôtre")
			"soul":
				name_text = Language.t("Jeton d'âme") if int(best.amount) <= 1 \
						else Language.t("Jetons d'âmes (%d)") % best.amount
			_:
				name_text = Language.t("Flèches (%d)") % best.amount
				if int(me.arrows) >= Rules.MAX_ARROWS:
					note = Language.t(" — carquois plein")
	var owned: bool = best.get("owner", -1) >= 0
	var verb := Language.t("voler") if owned else Language.t("prendre")
	_pickup_label.text = "%s%s%s" % [Language.t("%s : %s ") % [key, verb] if takes else "", name_text, note]
	MenuTheme.tint(_pickup_label, THEFT if owned and takes else GOLD)
