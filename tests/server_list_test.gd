extends SceneTree
## Liste des serveurs et choix automatique (docs/serveur.md), sans Internet : un serveur ici.
## godot --headless --path . -s tests/server_list_test.gd -- --port=7880

const ErrorCounter := preload("res://tests/error_counter.gd")
const FinderServer := preload("res://src/net/finder_server.gd")
const FinderClient := preload("res://src/net/finder_client.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const FinderScreen := preload("res://src/ui/finder_screen.gd")
const ServerList := preload("res://src/net/server_list.gd")

const CACHE := "user://liste_essai.json"
const LIMIT_MS := 120000

var _errors := ErrorCounter.new()
var _server := FinderServer.new()
var _failures := 0
var _checks := 0


func _initialize() -> void:
	_run()


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _list(entry := {}, extra := {}) -> PackedByteArray:
	var server := {"nom": "Amérique du Nord", "adresse": "exemple.test", "port": 7777}
	server.merge(entry, true)
	var whole := {"format": 1, "serveurs": [server]}
	whole.merge(extra, true)
	return JSON.stringify(whole).to_utf8_buffer()


func _reading() -> void:
	var good := ServerList.parse(_list({"empreinte": "0011223344556677"}))
	_check(good.ok and good.entries[0].name == "Amérique du Nord" and good.entries[0].port == 7777
			and good.entries[0].print.size() == 8, "liste correcte refusée")
	var bad: Array = [PackedByteArray(), "[]".to_utf8_buffer(), "{".to_utf8_buffer(),
			_list({}, {"format": 2}), _list({}, {"serveurs": {}}), _list({}, {"serveurs": [3]}),
			_list({"nom": ""}), _list({"nom": "10.0.0.1"}), _list({"nom": "a".repeat(33)}),
			_list({"nom": "a\nb"}), _list({"nom": 4}), _list({"adresse": "a b"}),
			_list({"adresse": "http://x"}), _list({"adresse": "-x"}), _list({"port": 0}),
			_list({"port": 70000}), _list({"port": 77.5}), _list({"port": "7777"}),
			_list({"empreinte": "abc"}), _list({"empreinte": "zz".repeat(8)}),
			_list({"empreinte": "-011223344556677"}), _list({"nom": "a\n"}),
			_list({"adresse": "a.test\n"})]
	var many: Array = []
	for k in FinderRules.LIST_MAX_SERVERS + 1:
		many.append({"nom": "S %d" % k, "adresse": "", "port": 7777})
	bad.append(_list({}, {"serveurs": many}))
	bad.append(_list({}, {"x": "a".repeat(FinderRules.LIST_MAX_BYTES)}))
	for k in bad.size():
		_check(not ServerList.parse(bad[k]).ok, "liste piégée %d acceptée" % k)
	for path in [FinderRules.LIST_EMBEDDED, "res://docs/serveurs.exemple.json"]:
		var shipped := ServerList.parse(FileAccess.get_file_as_bytes(path))
		_check(shipped.ok and shipped.entries.size() == 1 and shipped.entries[0].address == "",
				"fichier livré : " + path)
	DirAccess.remove_absolute(CACHE)
	_check(ServerList.stored(CACHE)[0].address == "", "repli sur la copie livrée")
	ServerList.keep(_list(), CACHE)
	_check(ServerList.keep("faux".to_utf8_buffer(), CACHE)[0].address == "exemple.test",
			"repli sur le cache")
	_check(ServerList.url() == "", "un test lirait sur Internet")
	var feed: String = preload("res://src/update/update_rules.gd").FEED_URL
	_check(feed.get_base_dir().path_join(FinderRules.LIST_FILE)
			== "https://brume-nordique.github.io/serveurs.json", "adresse de la liste")
	var order := ServerList.candidates([{"name": "A", "address": "a.test", "port": 7777,
			"print": PackedByteArray()}, {"name": "B", "address": "b.test", "port": 7777,
			"print": PackedByteArray()}, {"name": "Vide", "address": "", "port": 7777,
			"print": PackedByteArray()}], "c.test", "B")
	_check(order.map(func(c: Dictionary) -> String: return c.address)
			== ["127.0.0.1", "b.test", "c.test", "a.test"], "ordre d'essai : %s" % [order])


func _wait(condition: Callable, what: String, ms := 30000) -> void:
	var end := Time.get_ticks_msec() + ms
	while not condition.call():
		if Time.get_ticks_msec() > end:
			_check(false, "trop long : " + what)
			return
		_server.poll()
		await process_frame


func _texts(node: Node) -> Array:
	var out: Array = []
	for child in node.find_children("*", "", true, false):
		if (child is Label or child is Button) and not child.is_queued_for_deletion():
			out.append(child.text)
	return out


func _run() -> void:
	OS.add_logger(_errors)
	var port := 7880
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			port = arg.substr(7).to_int()
	_reading()
	ServerList.local_port = port
	DirAccess.remove_absolute(FinderRules.LIST_CACHE)
	DirAccess.remove_absolute(FinderScreen.SERVER_PREFS)

	# Personne n'écoute : « Aucun serveur ouvert », avec Réessayer.
	var screen := FinderScreen.new()
	var got: Array = []
	screen.opened.connect(func(c: RefCounted) -> void: got.append(c))
	root.add_child(screen)
	screen.show_form(false)
	await _wait(func() -> bool: return "Aucun serveur ouvert" in _texts(screen), "aucun serveur")
	_check("Réessayer" in _texts(screen) and got.is_empty(), "écran sans serveur")

	# Un serveur sur ce PC : rejoint sans rien saisir, son nom montré, jamais l'adresse.
	_server.log_line = func(_text: String) -> void: pass
	DirAccess.make_dir_recursive_absolute("user://liste_test")
	_check(_server.open(port, FinderServer.identity("user://liste_test")) == OK, "serveur")
	screen.show_form(false)
	await _wait(func() -> bool: return not got.is_empty(), "connexion automatique")
	if not got.is_empty():
		var client: RefCounted = got[0]
		_check(client.state == "home" and client.server_name == FinderRules.LOCAL_NAME, "accueil")
		screen.show_room(client.players, client.me, client.mode, 0)
		var shown := " ".join(_texts(screen))
		_check(shown.contains("Serveur sur ce PC") and not shown.contains("127.0.0.1")
				and shown.contains("Changer de serveur"), "accueil : %s" % shown)
		var released := [false]
		screen.released.connect(func() -> void:
			released[0] = true
			client.close())
		screen.show_choices()
		await _wait(func() -> bool: return FinderRules.LOCAL_NAME in _texts(screen), "liste")
		var texts := _texts(screen)
		_check(released[0] and texts.find("Adresse personnalisée")
				> texts.find(FinderRules.LOCAL_NAME), "liste : %s" % [texts])

	# L'empreinte annoncée épingle la première connexion.
	var wrong := FinderClient.open("127.0.0.1", port, "", "", false,
			"0000000000000000".hex_decode())
	await _wait(func() -> bool:
		wrong.update()
		return wrong.over() or wrong.state != "", "empreinte fausse")
	_check(wrong.state == "" and wrong.changed_print, "empreinte de la liste ignorée")
	wrong.close()

	screen.free()
	_server.close()
	_check(_errors.count == 0, "%d erreur(s)" % _errors.count)
	print("RÉSUMÉ : liste des serveurs, %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(0 if _failures == 0 else 1)
