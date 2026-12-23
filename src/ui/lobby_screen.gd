extends CanvasLayer
## Écrans du jeu en réseau : saisie (héberger ou rejoindre), puis salle d'attente.
## Que de l'affichage : les choix partent par les signaux (main.gd).

const NetRules := preload("res://src/net/net_rules.gd")
const Rules := preload("res://src/game/rules.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const LocalFile := preload("res://src/game/local_file.gd")

signal submitted(host: bool, name: String, address: String, port: int)
signal mode_chosen(mode: String)
signal start_requested
signal wardrobe_requested
signal left ## « Retour » ou « Quitter la salle »

const PREFS := "user://reseau.json"
const BACK := Color(0.07, 0.11, 0.16)
const TEXT := Color(0.96, 0.95, 0.90)
const FADED := Color(0.72, 0.71, 0.68)
const GOLD := Color(1.0, 0.82, 0.30)
const DANGER := Color(1.0, 0.45, 0.35)
const WIDTH := 560.0

var save_prefs := false ## écrire le nom et l'adresse saisis (le jeu, pas un test)

var _box: VBoxContainer
var _name_field: LineEdit
var _address_field: LineEdit


func _init() -> void:
	layer = 8
	var back := ColorRect.new()
	back.color = BACK
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back.add_child(centre)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 12)
	centre.add_child(_box)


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


static func load_prefs() -> Dictionary:
	var read: Variant = LocalFile.read(PREFS, 1024)
	var prefs := {"name": "", "address": ""}
	if typeof(read) == TYPE_DICTIONARY:
		for key: String in prefs:
			if typeof(read.get(key)) == TYPE_STRING:
				prefs[key] = read[key]
	return prefs


## Saisie avant d'héberger (host) ou de rejoindre.
func show_form(host: bool, error := "") -> void:
	_clear()
	var prefs := load_prefs()
	_line("Héberger une partie" if host else "Rejoindre une partie", 44, TEXT)
	_line("Votre nom", 20, FADED)
	_name_field = _field(prefs.name, NetRules.NAME_DEFAULT, NetRules.NAME_MAX)
	_line("Port (%d en principe)" % NetRules.DEFAULT_PORT if host
			else "Adresse de l'hôte (celle qu'il voit sur son écran)", 20, FADED)
	_address_field = _field(str(NetRules.DEFAULT_PORT) if host else prefs.address,
			str(NetRules.DEFAULT_PORT) if host else "192.168.1.20:%d" % NetRules.DEFAULT_PORT, 110)
	var go := _button("Créer la salle" if host else "Se connecter")
	go.pressed.connect(submit.bind(host))
	for field: LineEdit in [_name_field, _address_field]:
		field.text_submitted.connect(func(_text: String) -> void: submit(host))
	_button("Retour").pressed.connect(left.emit)
	if error != "":
		_line(error, 22, DANGER)


func submit(host: bool) -> void:
	var name := _name_field.text
	var target: Array = ["", _address_field.text.to_int()] if host \
			else parse_address(_address_field.text)
	if target.is_empty() or target[1] <= 1023 or target[1] > 65535:
		show_form(host, "Port invalide (1024 à 65535)" if host else "Adresse invalide")
		return
	if save_prefs:
		var prefs := load_prefs()
		prefs.name = name
		if not host:
			prefs.address = _address_field.text
		LocalFile.write(PREFS, prefs)
	submitted.emit(host, name, target[0], target[1])


func show_waiting(text: String) -> void:
	_clear()
	_line(text, 30, TEXT)
	_button("Annuler").pressed.connect(left.emit)


## players : {name, look} ; me : ma place ; port > 0 : je suis l'hôte.
func show_room(players: Array, me: int, mode: String, port: int) -> void:
	_clear()
	var host := port > 0
	_line("Salle d'attente", 40, TEXT)
	if host:
		var addresses := local_addresses()
		_line("Les autres joueurs rejoignent : %s" % (" ou ".join(Array(addresses).map(
				func(a: String) -> String: return "%s:%d" % [a, port]))
				if not addresses.is_empty() else "aucune adresse de réseau local trouvée (port %d)" % port),
				24, GOLD)
	var size: int = Rules.MODES[mode].team_size
	_line("Mode : %s — %d joueur(s) sur %d, %d bot(s)" % [Rules.MODES[mode].name, players.size(),
			NetRules.MAX_PLAYERS, Rules.FIGHTERS - players.size()], 22, FADED)
	var list := GridContainer.new()
	list.columns = 2 if players.size() > 8 else 1
	list.add_theme_constant_override("h_separation", 40)
	list.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_box.add_child(list)
	for k in players.size():
		var look := Cosmetics.decode(players[k].look)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		list.add_child(row)
		var colour := ColorRect.new()
		colour.color = Cosmetics.OUTFITS[look.outfit].tunic
		colour.custom_minimum_size = Vector2(20, 20)
		colour.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(colour)
		var text := Label.new()
		@warning_ignore("integer_division")
		text.text = "%s%s%s — %s, %s" % ["Duo %d · " % (k / size + 1) if size > 1 else "",
				players[k].name, " (vous)" if k == me else "",
				Cosmetics.OUTFITS[look.outfit].name, Cosmetics.CRESTS[look.crest].name.to_lower()]
		text.add_theme_font_size_override("font_size", 20)
		text.add_theme_color_override("font_color", GOLD if k == me else TEXT)
		row.add_child(text)
	if host:
		var modes := HBoxContainer.new()
		modes.alignment = BoxContainer.ALIGNMENT_CENTER
		modes.add_theme_constant_override("separation", 12)
		_box.add_child(modes)
		for key: String in Rules.MODES:
			var button := _button(Rules.MODES[key].name, modes, 270.0)
			button.toggle_mode = true
			button.button_pressed = key == mode
			button.pressed.connect(mode_chosen.emit.bind(key))
		_button("Lancer la partie").pressed.connect(start_requested.emit)
	else:
		_line("L'hôte lance la partie.", 22, FADED)
	_button("Personnaliser").pressed.connect(wardrobe_requested.emit)
	_button("Fermer la salle" if host else "Quitter la salle").pressed.connect(left.emit)


func _clear() -> void:
	for child in _box.get_children():
		_box.remove_child(child)
		child.queue_free()


func _line(text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_box.add_child(label)
	return label


func _field(text: String, hint: String, length: int) -> LineEdit:
	var field := LineEdit.new()
	field.text = text
	field.placeholder_text = hint
	field.max_length = length
	field.add_theme_font_size_override("font_size", 24)
	field.custom_minimum_size = Vector2(WIDTH, 48)
	field.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_box.add_child(field)
	return field


func _button(text: String, parent: Node = null, width := WIDTH) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", 24)
	button.custom_minimum_size = Vector2(width, 46)
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.focus_mode = Control.FOCUS_NONE
	(_box if parent == null else parent).add_child(button)
	return button
