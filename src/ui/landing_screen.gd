extends CanvasLayer
## La carte où l'on choisit sa plage, puis le bandeau de l'arrivée en barque (landing.gd).
## Souris : un clic sur une plage. Clavier : flèches ou 1 à 8, Espace pour passer la barque.
## Manette : ce sont des boutons ordinaires (pad_menu.gd).

const MatchClient := preload("res://src/net/match_client.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MapMarks := preload("res://src/ui/map_marks.gd")
const Beaches := preload("res://src/game/beaches.gd")
const Departures := preload("res://src/game/departures.gd")
const Rules := preload("res://src/game/rules.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Language := preload("res://src/text/language.gd")

const BUTTON := Vector2(214, 62)
const VEIL := 0.28       ## opacité du fond d'un cadre : on voit la côte dessous
const VEIL_HOVER := 0.1  ## sous la souris, presque rien
const OUTLINE := 7       ## contour sombre des lettres, lisibles sur le sable comme sur la mer
const NAMES_SHOWN := 1 ## alliés nommés sur une plage, au-delà : « +3 »

var buttons: Array[Button] = []
var skip_button := Button.new()
var kit_button := Button.new()
var unlocked: Array[String] = [Departures.DEFAULT] ## départs permis (departures.gd)
var kit := Departures.DEFAULT
var keep_saves := false ## retenir le choix d'une partie à l'autre
var blocked := false ## un autre écran est par-dessus : le clavier n'est pas pour nous

var _client: MatchClient
var _beaches: Array[Dictionary] = []
var _root := Control.new()
var _back := ColorRect.new()
var _map := TextureRect.new()
var _title := MenuTheme.label(34, MenuTheme.GOLD)
var _timer := MenuTheme.label(28)
var _hint := MenuTheme.label(20, MenuTheme.FADED)
var _seen: Dictionary = {}
var _left := 0.0
var _was_shown := false
var _kit_sent := false


func _init() -> void:
	layer = 5


func setup(data: IslandData, map: Image, client: MatchClient) -> void:
	_client = client
	_beaches = Beaches.list(data)
	_root.theme = MenuTheme.theme()
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP # un clic à côté ne reprend pas la souris
	_root.visible = false
	add_child(_root)
	_back.color = MenuTheme.BACK
	_back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_back)
	if map != null:
		_map.texture = ImageTexture.create_from_image(map)
	_map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map.draw.connect(func() -> void: MapMarks.caves(_map, data, _map.size.x))
	_back.add_child(_map)
	for label: Label in [_title, _timer, _hint]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_root.add_child(label)
	for k in _beaches.size():
		var button := Button.new()
		button.focus_mode = Control.FOCUS_NONE
		button.size = BUTTON
		button.custom_minimum_size = BUTTON
		button.clip_text = true
		button.add_theme_font_size_override("font_size", 16)
		button.add_theme_constant_override("outline_size", OUTLINE)
		button.add_theme_color_override("font_outline_color", MenuTheme.OUTLINE)
		for tint: String in ["font_color", "font_hover_color", "font_pressed_color"]:
			button.add_theme_color_override(tint, MenuTheme.TEXT)
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		button.pressed.connect(choose.bind(k))
		_back.add_child(button)
		buttons.append(button)
	skip_button.focus_mode = Control.FOCUS_NONE
	skip_button.custom_minimum_size = Vector2(300, 48)
	skip_button.pressed.connect(func() -> void: _client.send_skip())
	_root.add_child(skip_button)
	kit_button.focus_mode = Control.FOCUS_NONE
	kit_button.custom_minimum_size = Vector2(280, 56)
	kit_button.position = Vector2(12, 12)
	kit_button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	kit_button.pressed.connect(next_kit)
	_root.add_child(kit_button)
	_show_kit()


## Les départs permis et celui d'avant, avant la première image.
func offer(allowed: Array[String], wanted: String) -> void:
	unlocked = allowed
	kit = wanted if wanted in allowed else Departures.DEFAULT
	_show_kit()


## Passe au départ permis suivant.
func next_kit() -> void:
	if _client.landing.get("phase") != "choose":
		return
	kit = unlocked[posmod(unlocked.find(kit) + 1, unlocked.size())]
	_client.send_kit(kit)
	if keep_saves:
		Departures.save_choice(kit)
	_show_kit()


func _show_kit() -> void:
	var name: String = Language.t(Departures.LIST[kit].name)
	kit_button.text = Language.t("Départ : %s") % name + "\n" + (Language.t("Clic ou T : changer")
			if unlocked.size() > 1 else Language.t("Défis : d'autres à débloquer"))


func choose(beach: int) -> void:
	if _client.landing.get("phase") == "choose":
		_client.send_beach(beach)


## La phase est-elle en cours ?
func active() -> bool:
	return _client != null and not _client.landing.is_empty()


func _process(delta: float) -> void:
	if _client == null:
		return
	var state := _client.landing
	_root.visible = not state.is_empty()
	if state.is_empty():
		if _was_shown:
			_was_shown = false
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		return
	_was_shown = true
	if not blocked:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if not is_same(state, _seen):
		_seen = state
		_left = state.left
	_left = maxf(_left - delta, 0.0)
	var choosing: bool = state.phase == "choose"
	_back.visible = choosing
	_title.visible = choosing
	kit_button.visible = choosing
	if choosing and not _kit_sent:
		_kit_sent = true
		_client.send_kit(kit)
	var skippable: bool = not choosing and not state.get("fixed", false)
	skip_button.visible = skippable
	_hint.visible = choosing or skippable
	var view := _root.size
	_place(_title, 6.0, view)
	_place(_timer, 50.0 if choosing else 24.0, view)
	_place(_hint, view.y - 34.0, view)
	if choosing:
		_show_choice(state, view)
	else:
		_timer.text = Language.t("Débarquement dans %d s") % ceili(_left)
		skip_button.disabled = state.skipped
		skip_button.text = Language.t("En attente des autres joueurs…" if state.skipped
				else "Passer la traversée")
		skip_button.size = skip_button.custom_minimum_size
		skip_button.position = Vector2((view.x - skip_button.size.x) * 0.5, view.y - 100.0)
		_hint.text = Language.t("Espace : passer")


func _place(label: Label, y: float, view: Vector2) -> void:
	label.position = Vector2(0, y)
	label.size = Vector2(view.x, 0)


func _show_choice(state: Dictionary, view: Vector2) -> void:
	_title.text = Language.t("Choisissez votre plage")
	_timer.text = Language.t("Départ dans %d s") % ceili(_left)
	_hint.text = Language.t("Clic, flèches, 1 à 8 ou manette : choisir — on peut changer jusqu'au départ")
	var side := minf(view.x - BUTTON.x, view.y - 130.0) - 30.0
	var corner := Vector2((view.x - side) * 0.5, 100.0)
	_map.position = corner
	_map.size = Vector2(side, side)
	for k in buttons.size():
		var rel: Vector2 = (_beaches[k].pos + Vector2.ONE * IslandData.HALF) / (IslandData.HALF * 2.0)
		var at := corner + rel * side - BUTTON * 0.5
		buttons[k].position = at.clamp(Vector2(4, 90), view - BUTTON - Vector2(4, 36))
		var names := PackedStringArray()
		if state.mine == k:
			names.append(Language.t("Vous"))
		# Les amis par leur nom, les alliés bots comptés.
		var allies := 0
		var others := 0
		for id: int in state.allies:
			if state.allies[id] == k:
				allies += 1
				if _client.names.has(id) and names.size() <= NAMES_SHOWN:
					names.append(_client.names[id])
				else:
					others += 1
		if others > 0:
			names.append(Language.t("alliés : %d") % others)
		var second := str(state.counts[k])
		if not names.is_empty():
			second += " — " + ", ".join(names)
		buttons[k].text = "%s\n%s" % [Language.t(_beaches[k].name), second]
		var mine: bool = state.mine == k
		var ally: bool = allies > 0
		var fill := MenuTheme.GOLD_PANEL if mine else MenuTheme.PANEL
		var edge := MenuTheme.GOLD if mine else (Rules.ALLY_COLOR if ally else MenuTheme.EDGE)
		buttons[k].add_theme_stylebox_override("normal", MenuTheme.box(Color(fill, VEIL), edge))
		for state_name: String in ["hover", "pressed"]:
			buttons[k].add_theme_stylebox_override(state_name,
					MenuTheme.box(Color(fill, VEIL_HOVER), MenuTheme.GOLD))


func _input(event: InputEvent) -> void:
	if blocked or not active() or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var key: int = event.physical_keycode
	if _client.landing.phase == "sail":
		if key in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER] and not event.alt_pressed: # Alt+Entrée : plein écran
			_client.send_skip()
			get_viewport().set_input_as_handled()
		return
	var mine: int = _client.landing.mine
	var wanted := -1
	if key == KEY_T:
		next_kit()
		get_viewport().set_input_as_handled()
		return
	if key >= KEY_1 and key < KEY_1 + buttons.size():
		wanted = key - KEY_1
	elif key in [KEY_RIGHT, KEY_DOWN]:
		wanted = posmod(mine + 1, buttons.size())
	elif key in [KEY_LEFT, KEY_UP]:
		wanted = posmod(maxi(mine, 0) - 1, buttons.size())
	if wanted >= 0:
		choose(wanted)
		get_viewport().set_input_as_handled()
