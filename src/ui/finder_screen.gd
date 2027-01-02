extends "res://src/ui/lobby_screen.gd"
## « Trouver une partie » : choix du serveur (automatique, liste ou adresse), recherche,
## groupe et attente. Même forme que lobby_screen.gd pour main.gd (show_form, show_room).

const FinderClient := preload("res://src/net/finder_client.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const ServerList := preload("res://src/net/server_list.gd")
const ServerSearch := preload("res://src/net/server_search.gd")
const NetLog := preload("res://src/net/net_log.gd")

signal opened(client: RefCounted) ## la liaison est lancée : à main.gd de la faire vivre
signal released ## la liaison en cours est abandonnée pour en choisir une autre
signal report_requested ## « Signaler le problème » : à main.gd d'ouvrir le rapport

const SERVER_PREFS := "user://recherche.json"
const LIST_HEIGHT := 280.0
const GROUP_HEIGHT := 125.0 ## quatre noms
const BAD_ADDRESS := "Adresse invalide : recopiez celle que l'hôte vous a donnée"
const FOUND_HEIGHT := 160.0 ## serveurs ouverts, sur « Changer de serveur »
const COLUMNS := 2
const LIST_GAP := 14.0

var client: FinderClient
var look := Callable() ## la tenue du moment (Cosmetics.encode)
var list_url := ServerList.url() ## "" : ne rien lire sur Internet
var search: ServerSearch ## serveurs en cours d'essai, null sinon
var _choosing := false   ## « Changer de serveur » : le joueur choisit

var _server_field: LineEdit
var _join_field: LineEdit
var _layout := ""
var _count: Label
var _timer: Label
var _list: GridContainer
var _note: Label


## Adresse mémorisée, sinon le fichier à côté du jeu, sinon le défaut.
static func server_address() -> String:
	var read: Variant = LocalFile.read(SERVER_PREFS, 1024).get("server")
	if typeof(read) == TYPE_STRING and read != "":
		return read
	var beside := OS.get_executable_path().get_base_dir().path_join(FinderRules.ADDRESS_FILE)
	if FileAccess.file_exists(beside):
		var file := FileAccess.open(beside, FileAccess.READ)
		if file != null and file.get_length() <= 256:
			return file.get_line().strip_edges()
	return FinderRules.DEFAULT_SERVER


## Le serveur officiel choisi la dernière fois, "" aucun.
static func saved_choice() -> String:
	var read: Variant = LocalFile.read(SERVER_PREFS, 1024).get("choice")
	return read.uri_decode() if typeof(read) == TYPE_STRING else ""


## Sans erreur : cherche et rejoint un serveur sans rien demander.
func show_form(_host: bool, error := "") -> void:
	if error == "":
		client = null
		_search(false)
		return
	var changed := client != null and client.changed_print and client.can_forget()
	var key := client.server_key if client != null else ""
	client = null
	_show_closed(error, key if changed else "")


func _start(title: String) -> void:
	_stop_search()
	_layout = ""
	_clear()
	_server_field = null
	_line(title, MenuTheme.TITLE_FONT, TEXT)


func _search(choosing: bool) -> void:
	_start("Changer de serveur" if choosing else "Trouver une partie")
	_choosing = choosing
	if choosing:
		_line("Votre nom", 20, FADED)
		_name_field = _field(load_prefs().name, NetRules.NAME_DEFAULT, NetRules.NAME_MAX)
	_line("Recherche d'un serveur…", 26, TEXT).name = "status"
	if choosing:
		var found := VBoxContainer.new()
		found.name = "found"
		found.add_theme_constant_override("separation", 8)
		var scroll := ScrollContainer.new() # jusqu'à 17 serveurs : le reste défile
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		scroll.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		scroll.custom_minimum_size = Vector2(_wide(), FOUND_HEIGHT)
		_box.add_child(scroll)
		scroll.add_child(found)
		_button("Réessayer").pressed.connect(func() -> void:
			_save_name()
			_search(true))
		_button("Adresse personnalisée").pressed.connect(show_custom)
	else:
		_button("Changer de serveur").pressed.connect(show_choices)
	_button("Retour", _foot).pressed.connect(left.emit)
	search = ServerSearch.new()
	add_child(search)
	search.changed.connect(_on_search_changed)
	search.start(load_prefs().name, _look(), save_prefs, list_url, server_address(),
			saved_choice())


## « Changer de serveur » : les serveurs ouverts, puis l'adresse personnalisée.
func show_choices() -> void:
	if client != null:
		client = null
		released.emit()
	_search(true)


func _on_search_changed() -> void:
	if search == null:
		return
	if not _choosing:
		var best := search.winner()
		if best >= 0:
			_adopt(best)
		elif search.done():
			var reason := search.reason()
			var key := search.changed_key()
			_show_closed(reason, key)
		return
	var found := _box.find_child("found", true, false)
	for child in found.get_children():
		found.remove_child(child)
		child.queue_free()
	var open := search.available()
	for k: int in open:
		_button(search.candidates[k].name, found).pressed.connect(func() -> void: _choose(k))
	var status: Label = _box.get_node("status")
	status.visible = open.is_empty() or not search.done()
	if search.done() and open.is_empty():
		_wrap(status)
		status.text = search.reason()


func _choose(index: int) -> void:
	_save_name()
	var picked: Dictionary = search.candidates[index]
	if save_prefs:
		var custom: bool = picked.name == FinderRules.CUSTOM_NAME
		var typed: Variant = LocalFile.read(SERVER_PREFS, 1024).get("server", "")
		LocalFile.write(SERVER_PREFS, {"server": "%s:%d" % [picked.address, picked.port]
				if custom else typed, "choice": "" if custom else picked.name.uri_encode()})
	var made := search.take(index, _name_field.text)
	_join(made)


func _adopt(index: int) -> void:
	_join(search.take(index))


func _join(made: FinderClient) -> void:
	_stop_search()
	if made == null:
		show_form(false, BAD_ADDRESS)
		return
	client = made
	_layout = ""
	if client.state == "": # liaison refaite (nom changé) : pas encore à l'accueil
		_start("Connexion au serveur…")
		_button("Annuler").pressed.connect(left.emit)
	opened.emit(client)
	if client.state != "":
		client.lobby_changed.emit() # déjà à l'accueil : main.gd montre la salle


func _show_closed(why: String, changed_key: String) -> void:
	NetLog.failure(NetLog.SHOWN % why)
	_start("Trouver une partie")
	var line := _line(why, 24, DANGER)
	_wrap(line)
	_button("Réessayer").pressed.connect(func() -> void: _search(false))
	_button("Changer de serveur").pressed.connect(show_choices)
	_button("Signaler le problème").pressed.connect(report_requested.emit)
	_button("Retour", _foot).pressed.connect(left.emit)
	if changed_key != "":
		_button("Le serveur a été réinstallé : oublier l'ancienne identité").pressed.connect(
				func() -> void:
					FinderClient.forget(changed_key)
					_search(false))


## « Adresse personnalisée » : la saisie à la main.
func show_custom() -> void:
	_start("Adresse personnalisée")
	_line("Votre nom", 20, FADED)
	_name_field = _field(load_prefs().name, NetRules.NAME_DEFAULT, NetRules.NAME_MAX)
	_line("Adresse du serveur", 20, FADED)
	var known := server_address()
	_server_field = _field("" if ServerList.is_private(known) else known,
			"exemple : 203.0.113.5", 110)
	_button("Se connecter").pressed.connect(connect_to_server)
	for field: LineEdit in [_name_field, _server_field]:
		field.text_submitted.connect(func(_text: String) -> void: connect_to_server())
	_button("Retour", _foot).pressed.connect(show_choices)


func connect_to_server() -> void:
	var typed := _server_field.text.strip_edges()
	if parse_address(typed).is_empty():
		show_form(false, "Saisissez l'adresse du serveur")
		return
	if save_prefs:
		_save_name()
		LocalFile.write(SERVER_PREFS, {"server": typed})
	connect_to(typed, _name_field.text)


## Liaison directe à une adresse connue (saisie, ou reprise après une mise à jour).
func connect_to(address: String, player_name := "") -> void:
	var target := parse_address(address)
	if target.is_empty():
		show_form(false, BAD_ADDRESS)
		return
	_stop_search()
	var local: bool = target[0] == FinderRules.LOCAL_ADDRESS
	var entry := ServerList.entry_at(target[0], target[1])
	var made := FinderClient.open(target[0], target[1],
			player_name if player_name != "" else load_prefs().name, _look(),
			save_prefs and not local, entry.get("print", PackedByteArray()))
	if made == null:
		show_form(false, BAD_ADDRESS)
		return
	made.server_name = entry.get("name", "")
	client = made
	_start("Connexion au serveur…")
	_button("Annuler").pressed.connect(left.emit)
	opened.emit(client)


func _look() -> String:
	return look.call() if look.is_valid() else ""


func _save_name() -> void:
	if save_prefs and is_instance_valid(_name_field):
		var prefs := load_prefs()
		prefs.name = _name_field.text
		LocalFile.write(PREFS, prefs)


func _stop_search() -> void:
	if search != null:
		search.close()
		search.queue_free()
		search = null


func show_room(players: Array, me: int, mode: String, _port: int,
		_fighters := Rules.FIGHTERS) -> void:
	if client == null:
		return
	var waiting := client.state != "home"
	var layout := "%s %s %s %d" % [client.state, client.code, client.leader,
			int(client.code != "" and not waiting)]
	if layout != _layout:
		_layout = layout
		_build(waiting)
	_note.text = client.note
	if waiting:
		_count.text = Language.t("%s — %d joueurs sur %d") % [Language.t(Rules.MODES[mode].name), players.size(),
				client.fighters]
		if client.state == "queued":
			_count.text = "Serveur chargé : en attente d'une place"
	var team := client.team_ids() # les autres joueurs ne sont que comptés
	_list.columns = COLUMNS if team.size() > 4 else 1
	for child in _list.get_children():
		_list.remove_child(child)
		child.queue_free()
	for k in players.size():
		if k != me and not players[k].id in team:
			continue
		var label := Label.new()
		label.text = Names.shown(players[k].name) + (Language.t(" (vous)") if k == me else "")
		label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		label.add_theme_font_size_override("font_size", 18)
		label.add_theme_color_override("font_color", GOLD if k == me else TEXT)
		label.custom_minimum_size.x = _wide(COLUMNS, LIST_GAP) - 6.0 # la barre de défilement
		label.clip_text = true
		_list.add_child(label)


func _build(waiting: bool) -> void:
	_clear()
	_dock(true)
	_join_field = null
	var title := "Recherche d'une partie" if waiting else "Trouver une partie"
	if client.state == "starting":
		title = "La partie commence…"
	_line(title, MenuTheme.TITLE_FONT, TEXT)
	if client.server_name != "":
		_line(Language.t("Serveur : %s") % Language.t(client.server_name), 20, FADED)
	if client.code != "":
		_line(Language.t("Code du groupe : %s") % client.code, 30, GOLD)
		if not waiting:
			_button("Copier le code").pressed.connect(func() -> void:
				DisplayServer.clipboard_set(client.code))
	_count = _line("", 22, FADED)
	_timer = _line("", 20, FADED)
	_count.visible = waiting # vides hors de l'attente : la place va aux boutons
	_timer.visible = waiting
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	scroll.custom_minimum_size = Vector2(0, LIST_HEIGHT if waiting else GROUP_HEIGHT)
	_box.add_child(scroll)
	scroll.visible = waiting or client.code != "" # seul à l'accueil : rien à lister
	_list = GridContainer.new()
	_list.add_theme_constant_override("h_separation", int(LIST_GAP))
	scroll.add_child(_list)
	if not waiting:
		if client.leader:
			_line("Chercher une partie", 22, FADED)
			var grid := GridContainer.new()
			grid.columns = FinderRules.MODE_COLUMNS
			grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
			grid.add_theme_constant_override("h_separation", 10)
			grid.add_theme_constant_override("v_separation", 8)
			_box.add_child(grid)
			for key: String in Rules.MODES:
				if Rules.MODES[key].get("finder", false):
					_button(Rules.MODES[key].short, grid, _wide(FinderRules.MODE_COLUMNS)) \
							.pressed.connect(func() -> void: client.search(key))
		else:
			_line("Le chef du groupe lance la recherche.", 22, FADED)
		if client.code == "":
			_button("Créer un groupe").pressed.connect(func() -> void: client.create_group())
			var row := _row()
			_join_field = LineEdit.new()
			_join_field.placeholder_text = "Code d'un ami"
			_join_field.max_length = 16
			_join_field.custom_minimum_size = Vector2(_wide(2), 46)
			_join_field.add_theme_font_size_override("font_size", 24)
			row.add_child(_join_field)
			_join_field.text_submitted.connect(func(text: String) -> void: client.join_group(text))
			_button("Rejoindre le groupe", row, _wide(2)).pressed.connect(
					func() -> void: client.join_group(_join_field.text))
		else:
			_button("Quitter le groupe").pressed.connect(func() -> void: client.leave_group())
		var bottom := _row(_foot) # côte à côte : tout doit tenir à l'écran
		_button("Tenue", bottom, _wide(3)).pressed.connect(wardrobe_requested.emit)
		_button("Serveurs", bottom, _wide(3)).pressed.connect(show_choices)
		_button("Quitter", bottom, _wide(3)).pressed.connect(left.emit)
	elif client.state != "starting":
		if client.leader:
			_button("Annuler la recherche").pressed.connect(func() -> void: client.cancel())
		if client.code != "":
			_button("Quitter le groupe").pressed.connect(func() -> void: client.leave_group())
		_button("Quitter le serveur", _foot).pressed.connect(left.emit)
	_note = _line("", 20, DANGER)
	_wrap(_note)


func _row(parent: Node = _box) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	parent.add_child(row)
	return row


func _process(_delta: float) -> void:
	if client == null or client.state != "room" or not is_instance_valid(_timer):
		return
	var seconds := maxi(ceili((client.start_in_ms - Time.get_ticks_msec()) / 1000.0), 0)
	_timer.text = Language.t("Départ dans %d s au plus") % seconds
