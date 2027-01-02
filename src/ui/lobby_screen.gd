extends CanvasLayer
## Écrans du jeu en réseau : saisie (héberger ou rejoindre), puis salle d'attente.
## Que de l'affichage : les choix partent par les signaux (main.gd).

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Rules := preload("res://src/game/rules.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const SettingsPanel := preload("res://src/ui/match_settings_panel.gd")
const Language := preload("res://src/text/language.gd")
const Names := preload("res://src/net/names.gd")

signal submitted(host: bool, name: String, address: String, port: int, code: String)
signal address_typed(text: String) ## l'hôte donne l'adresse que les autres doivent viser
signal mode_chosen(mode: String)
signal start_requested
signal kick_requested(id: int) ## l'hôte retire ce joueur
signal wardrobe_requested
signal settings_requested ## l'hôte ouvre les réglages de partie
signal left ## « Retour » ou « Quitter la salle »

const PREFS := "user://reseau.json"
const BACK := MenuTheme.BACK
const TEXT := MenuTheme.TEXT
const FADED := MenuTheme.FADED
const GOLD := MenuTheme.GOLD
const DANGER := MenuTheme.DANGER
const WIDTH := 560.0
const ROW_HEIGHT := 32.0  ## une ligne de joueur
const NAME_WIDTH := 385.0 ## fixe : un nom qui change ne déplace rien
const TYPED_HINT := "Adresse publique (ou Radmin), puis Entrée"
const LEAST_ROWS := 2     ## sur un écran trop petit
const SEEN_ROWS := 5      ## lignes visibles ; le reste défile, les boutons restent à l'écran
## Dans la salle, tout tient dans un cadre à gauche : le navire et le groupe se voient à côté.
const MODE_COLUMNS := 3   ## boutons de mode par ligne
const DOCK_WIDTH := 540.0 ## largeur utile du cadre
const DOCK_MARGIN := 24.0 ## entre le cadre et le bord de l'écran
const DOCK_FRAME := 28.0  ## marge intérieure du cadre, de chaque côté
const GAP := 10           ## entre deux lignes
const EDGE_GAP := 8.0     ## au moins, au-dessus et au-dessous des écrans
const CONFIRM_MS := 3000  ## délai pour confirmer la sortie de la salle par un second Échap

var save_prefs := false ## écrire le nom et l'adresse saisis (le jeu, pas un test)

## Une scène se voit derrière la salle (le navire) : le fond devient transparent.
var scenery := false:
	set(value):
		scenery = value
		_back.color = Color(BACK, 0.0) if scenery and _docked else BACK

var _back := ColorRect.new()
var _centre := CenterContainer.new()
var _frame := PanelContainer.new()
var _docked := false
var _scroll := ScrollContainer.new()
var _box: VBoxContainer          ## défile si l'écran est trop petit
var _foot := VBoxContainer.new() ## toujours à l'écran : lancer, sortir
var _leave: Button               ## dans la salle, le bouton qui en sort
var _confirm_until := 0
var _name_field: LineEdit
var _address_field: LineEdit
var _code_field: LineEdit
var _typed_code := ""    ## gardés pour les rendre après un échec
var _typed_address := ""
## La salle affichée, mise à jour sur place ({} hors de la salle) : ses boutons restent les
## mêmes d'une annonce à l'autre, sinon un clic pendant un changement serait perdu.
var _room := {}


func _init() -> void:
	layer = 8
	_back.color = BACK
	_back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_back.theme = MenuTheme.theme()
	add_child(_back)
	_centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_back.add_child(_centre)
	_centre.add_child(_frame)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", GAP)
	_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_foot.add_theme_constant_override("separation", GAP)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", GAP)
	_frame.add_child(column)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(_scroll)
	_scroll.add_child(_box)
	column.add_child(_foot)
	for part: Control in [_box, _foot]:
		part.minimum_size_changed.connect(_fit)
	_back.resized.connect(_fit)
	_dock(false)


## docked : le cadre à gauche de la salle ; sinon, l'écran centré des saisies.
func _dock(docked: bool) -> void:
	_docked = docked
	scenery = scenery
	var style: StyleBox = StyleBoxEmpty.new()
	if docked:
		style = MenuTheme.box(MenuTheme.FRAME, MenuTheme.EDGE, 2, MenuTheme.CUT * 2)
		style.set_content_margin_all(16)
		style.content_margin_left = DOCK_FRAME
		style.content_margin_right = DOCK_FRAME
	_frame.add_theme_stylebox_override("panel", style)
	_centre.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE if docked else Control.PRESET_FULL_RECT)
	_frame.custom_minimum_size.x = DOCK_WIDTH + 2.0 * DOCK_FRAME if docked else 0.0
	if docked:
		_centre.offset_left = DOCK_MARGIN
		_centre.offset_right = DOCK_MARGIN + DOCK_WIDTH + 2.0 * DOCK_FRAME


## Tout ce qui tient dans l'écran se voit ; au-delà, le haut défile et le bas reste en place.
func _fit() -> void:
	_foot.visible = _foot.get_child_count() > 0
	var taken := _frame.get_theme_stylebox("panel").get_minimum_size().y + 2.0 * EDGE_GAP
	if _foot.visible:
		taken += _foot.get_combined_minimum_size().y + GAP
	var room := maxf(_back.size.y - taken, 0.0)
	var needed := _box.get_combined_minimum_size().y
	if _room.has("seats"): # la place réservée aux joueurs cède d'abord
		var seats: Control = _room.seats
		var others := needed - seats.custom_minimum_size.y
		seats.custom_minimum_size.y = clampf(room - others, LEAST_ROWS * _room.row_height, SEEN_ROWS * _room.row_height)
		needed = others + seats.custom_minimum_size.y
	_scroll.custom_minimum_size.y = minf(room, needed)


## Part de la largeur de l'écran que prend le cadre de la salle, 0 sans lui.
func panel_share() -> float:
	return _centre.offset_right / maxf(_back.size.x, 1.0) if _docked else 0.0


## Largeur d'un bouton ou d'un champ, « parts » par ligne.
func _wide(parts := 1, gap := 10.0) -> float:
	return floorf(((DOCK_WIDTH if _docked else WIDTH) - gap * (parts - 1)) / parts) # au point près : rien ne déborde


## Adresses de cet ordinateur sur le réseau local, à donner aux autres joueurs.
static func local_addresses() -> PackedStringArray:
	var found := PackedStringArray()
	for address: String in IP.get_local_addresses():
		var parts := address.split(".")
		if parts.size() == 4 and (parts[0] == "10" or (parts[0] == "192" and parts[1] == "168")
				or (parts[0] == "172" and parts[1].to_int() >= 16 and parts[1].to_int() <= 31)):
			found.append(address)
	if found.is_empty(): # réseau privé virtuel ou autre : tout ce qui n'est pas local
		for address: String in IP.get_local_addresses():
			if address.split(".").size() == 4 and not address.begins_with("127.") \
					and not address.begins_with("169.254."):
				found.append(address)
	return found


## « 192.168.1.5 » ou « 192.168.1.5:7777 » -> [hôte, port] ; [] si ce n'en est pas une.
static func parse_address(text: String) -> Array:
	var parts := text.strip_edges().split(":")
	if parts.size() > 2 or parts[0] == "" or parts[0].length() > 100 or parts[0].contains(" "):
		return []
	var port := NetRules.DEFAULT_PORT
	if parts.size() == 2:
		if not parts[1].is_valid_int():
			return []
		port = parts[1].to_int()
	return [parts[0], port] if port > 0 and port < 65536 else []


## L'adresse facultative à côté d'un code : [hôte, port] ; "" ou un port absent (0) sont
## ceux du code ; [] si ce n'est pas une adresse.
static func parse_override(text: String) -> Array:
	if text.strip_edges() == "":
		return ["", 0]
	var target := parse_address(text)
	if not target.is_empty() and not text.contains(":"):
		target[1] = 0
	return target


static func load_prefs() -> Dictionary:
	var read: Variant = LocalFile.read(PREFS, 1024)
	var prefs := {"name": ""}
	if typeof(read) == TYPE_DICTIONARY:
		for key: String in prefs:
			if typeof(read.get(key)) == TYPE_STRING:
				prefs[key] = read[key]
	return prefs


static func save_name(name: String) -> void:
	var prefs := load_prefs()
	prefs.name = name
	LocalFile.write(PREFS, prefs)


## Saisie avant d'héberger (host) ou de rejoindre.
func show_form(host: bool, error := "") -> void:
	_clear()
	var prefs := load_prefs()
	_line("Héberger une partie" if host else "Rejoindre une partie", MenuTheme.TITLE_FONT, TEXT)
	_line("Votre nom", 20, FADED)
	_name_field = _field(prefs.name, NetRules.NAME_DEFAULT, NetRules.NAME_MAX)
	_code_field = null
	if not host:
		_line("Code d'invitation de l'hôte", 20, FADED)
		_code_field = _field(_typed_code, "XXXXX-XXXXX-…", 100)
		_button("Coller le code").pressed.connect(func() -> void:
			_code_field.text = DisplayServer.clipboard_get().strip_edges().left(100))
	_line(Language.t("Port (%d en principe)") % NetRules.DEFAULT_PORT if host
			else "Adresse (laisser vide, sauf même réseau ou Radmin VPN)", 20, FADED)
	# Jamais l'adresse d'une autre soirée : elle remplacerait celle du code.
	_address_field = _field(str(NetRules.DEFAULT_PORT) if host
			else (_typed_address if error != "" else ""),
			str(NetRules.DEFAULT_PORT) if host else "vide : celle du code", 110)
	var go := _button("Créer la salle" if host else "Rejoindre")
	go.pressed.connect(submit.bind(host))
	for field: LineEdit in [_name_field, _address_field, _code_field]:
		if field != null:
			field.text_submitted.connect(func(_text: String) -> void: submit(host))
	_button("Retour", _foot).pressed.connect(left.emit)
	if error != "":
		_line(error, 22, DANGER)


func submit(host: bool) -> void:
	var name := _name_field.text
	var code := "" if host else _code_field.text.strip_edges()
	if not host:
		_typed_code = code
		_typed_address = _address_field.text
	var target: Array = ["", _address_field.text.to_int()] if host \
			else parse_override(_address_field.text)
	if host and (target[1] <= 1023 or target[1] >= 65535):
		show_form(host, "Port invalide (1024 à 65534)")
		return
	if not host and (code == "" or target.is_empty()):
		show_form(host, "Collez le code d'invitation de l'hôte" if code == "" else "Adresse invalide")
		return
	if save_prefs:
		save_name(name)
	submitted.emit(host, name, target[0], target[1], code)


func show_waiting(text: String) -> void:
	_clear()
	_line(text, 30, TEXT)
	_button("Annuler").pressed.connect(left.emit)


## players : {id, name, look} ; me : ma place ; port > 0 : je suis l'hôte.
func show_room(players: Array, me: int, mode: String, port: int,
		fighters := Rules.FIGHTERS) -> void:
	var host := port > 0
	if _room.is_empty() or _room.host != host:
		_build_room(host)
	if host:
		var addresses := local_addresses()
		_room.address.text = Language.t("Même réseau : ils ajoutent l'adresse %s") % (
				Language.t(" ou ").join(Array(addresses).map(
				func(a: String) -> String: return "%s:%d" % [a, port]))
				if not addresses.is_empty()
				else Language.t("aucune adresse de réseau local trouvée (port %d)") % port)
		for key: String in _room.modes:
			_room.modes[key].set_pressed_no_signal(key == mode)
	var size: int = Rules.MODES[mode].team_size
	_room.mode.text = Language.t("Mode : %s — %d joueur(s) sur %d, %d bot(s)") % [
			Language.t(Rules.MODES[mode].name),
			players.size(), NetRules.MAX_PLAYERS, maxi(fighters - players.size(), 0)]
	var rows: Dictionary = _room.rows
	var present := players.map(func(p: Dictionary) -> int: return p.id)
	for id: int in rows.keys():
		if not id in present:
			_room.list.remove_child(rows[id].row)
			rows[id].row.queue_free()
			rows.erase(id)
	for k in players.size():
		var id: int = players[k].id
		if not rows.has(id):
			rows[id] = _build_row(id, host and k != me)
		var row: Dictionary = rows[id]
		_room.list.move_child(row.row, k)
		var look := Cosmetics.decode(players[k].look)
		row.colour.color = Cosmetics.OUTFITS[look.outfit].tunic
		@warning_ignore("integer_division")
		row.text.text = "%s%s%s — %s, %s" % ["%s %d · " % [Language.t(Rules.MODES[mode].team).capitalize(), k / size + 1] if size > 1 else "",
				Names.shown(players[k].name), Language.t(" (vous)") if k == me else "",
				Language.t(Cosmetics.OUTFITS[look.outfit].name),
				Language.t(Cosmetics.CRESTS[look.crest].name).to_lower()]
		row.text.add_theme_color_override("font_color", GOLD if k == me else TEXT)


func _build_room(host: bool) -> void:
	_clear()
	_dock(true)
	_room = {"host": host, "rows": {}, "modes": {}}
	_line("Salle d'attente", MenuTheme.TITLE_FONT, TEXT)
	if host:
		_build_invite()
	_room.mode = _line("", 20, FADED)
	var list := VBoxContainer.new()
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	# Place réservée : les arrivées et les départs ne déplacent pas les boutons du bas.
	_room.row_height = ROW_HEIGHT + list.get_theme_constant("separation")
	scroll.custom_minimum_size.y = SEEN_ROWS * _room.row_height
	_room.seats = scroll
	_box.add_child(scroll)
	scroll.add_child(list)
	_room.list = list
	if host:
		var modes := GridContainer.new()
		modes.columns = MODE_COLUMNS
		modes.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		modes.add_theme_constant_override("h_separation", 10)
		modes.add_theme_constant_override("v_separation", 8)
		_box.add_child(modes)
		for key: String in Rules.MODES:
			var button := _button(Rules.MODES[key].short, modes, _wide(MODE_COLUMNS))
			button.toggle_mode = true
			button.pressed.connect(mode_chosen.emit.bind(key))
			_room.modes[key] = button
		_button("Lancer la partie", _foot).pressed.connect(start_requested.emit)
	else:
		_line("L'hôte lance la partie.", 22, FADED)
	if host: # côte à côte : tout doit tenir à l'écran
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 10)
		_foot.add_child(row)
		_button("Personnaliser", row, _wide(2)).pressed.connect(wardrobe_requested.emit)
		_button(SettingsPanel.BUTTON_TEXT, row, _wide(2)).pressed.connect(settings_requested.emit)
	else:
		_button("Personnaliser", _foot).pressed.connect(wardrobe_requested.emit)
	_leave = _button(_leave_text(), _foot)
	_leave.pressed.connect(left.emit)


func _leave_text() -> String:
	return "Fermer la salle" if _room.host else "Quitter la salle"


## Chez l'hôte : le code à copier, l'état de la box et, au besoin, l'adresse à saisir.
func _build_invite() -> void:
	var code := LineEdit.new()
	code.editable = false
	code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	code.custom_minimum_size = Vector2(_wide(), 46)
	code.add_theme_font_size_override("font_size", 19)
	code.add_theme_color_override("font_uneditable_color", GOLD)
	_box.add_child(code)
	_room.code = code
	_room.copy = _button("Copier le code")
	_room.copy.pressed.connect(func() -> void:
		DisplayServer.clipboard_set(code.text)
		_room.copy.text = "Code copié")
	_room.status = _line("", 18, FADED)
	_wrap(_room.status)
	_room.typed = _field("", TYPED_HINT, 40)
	_room.typed.visible = false
	_room.typed.text_submitted.connect(address_typed.emit)
	_room.typed.focus_exited.connect(func() -> void: address_typed.emit(_room.typed.text))
	_room.address = _line("", 18, FADED)
	_wrap(_room.address)


## « code » vide : pas encore connu. « trouble » : statut en rouge. « ask » : montrer le
## champ d'adresse, avec « hint » s'il diffère de l'habituel.
func show_invite(code: String, status: String, trouble: bool, ask := false, hint := "") -> void:
	if _room.is_empty() or not _room.host:
		return
	if _room.code.text != code:
		_room.code.text = code
		_room.copy.text = "Copier le code"
	_room.code.placeholder_text = "Préparation du code…"
	_room.copy.disabled = code == ""
	_room.status.text = status
	_room.status.add_theme_color_override("font_color", DANGER if trouble else FADED)
	_room.typed.placeholder_text = hint if hint != "" else TYPED_HINT
	_room.typed.visible = ask or _room.typed.text != ""


## La ligne d'un joueur ; « id » ne change pas tant qu'il est là.
func _build_row(id: int, can_kick: bool) -> Dictionary:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.custom_minimum_size.y = ROW_HEIGHT
	_room.list.add_child(row)
	var colour := ColorRect.new()
	colour.custom_minimum_size = Vector2(20, 20)
	colour.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(colour)
	var text := Label.new()
	text.custom_minimum_size.x = NAME_WIDTH
	text.clip_text = true
	text.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	text.add_theme_font_size_override("font_size", 18)
	row.add_child(text)
	if can_kick:
		var kick := Button.new()
		kick.text = "Expulser"
		kick.add_theme_font_size_override("font_size", 16)
		kick.focus_mode = Control.FOCUS_NONE
		kick.pressed.connect(kick_requested.emit.bind(id))
		row.add_child(kick)
	return {"row": row, "colour": colour, "text": text}


## Échap (ou B à la manette) : comme « Retour ». Dans la salle d'un hôte, il en faut deux : en sortir par
## mégarde la fermerait pour tout le monde.
func _unhandled_input(event: InputEvent) -> void:
	if not visible or not event.is_action_pressed("ui_cancel"):
		return
	get_viewport().set_input_as_handled()
	if _room.is_empty() or Time.get_ticks_msec() < _confirm_until:
		left.emit()
		return
	_confirm_until = Time.get_ticks_msec() + CONFIRM_MS
	var button := _leave
	button.text = "Encore une fois : fermer la salle" if _room.host else "Encore une fois : quitter la salle"
	await get_tree().create_timer(CONFIRM_MS / 1000.0).timeout
	if is_instance_valid(button) and button == _leave and Time.get_ticks_msec() >= _confirm_until:
		button.text = _leave_text()


func _clear() -> void:
	_room = {}
	_leave = null
	_confirm_until = 0
	_dock(false)
	for part: Control in [_box, _foot]:
		for child in part.get_children():
			part.remove_child(child)
			child.queue_free()
	_scroll.scroll_vertical = 0
	_fit()
	_fit.call_deferred() # un écran refait à la même taille ne prévient pas


func _line(text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_box.add_child(label)
	return label


## Une phrase longue passe à la ligne au lieu d'élargir l'écran.
func _wrap(label: Label) -> void:
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = _wide()


func _field(text: String, hint: String, length: int) -> LineEdit:
	var field := LineEdit.new()
	field.text = text
	field.placeholder_text = hint
	field.max_length = length
	field.add_theme_font_size_override("font_size", 24)
	field.custom_minimum_size = Vector2(_wide(), 48)
	field.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_box.add_child(field)
	return field


func _button(text: String, parent: Node = null, width := 0.0) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", 24)
	button.custom_minimum_size = Vector2(width if width > 0.0 else _wide(), 46)
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.focus_mode = Control.FOCUS_NONE
	(_box if parent == null else parent).add_child(button)
	return button
