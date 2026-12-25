extends "res://tests/run_tests.gd"
## Mise à jour automatique (docs/mise-a-jour.md) : annonce signée, téléchargement, remplacement.
## godot --headless --path . -s tests/update_test.gd

const Feed := preload("res://src/update/update_feed.gd")
const Updater := preload("res://src/update/updater.gd")
const UpdatePanel := preload("res://src/ui/update_panel.gd")

const FOLDER := "user://essai_maj"
const PORT := 47811
const NEW := "LE NOUVEAU JEU"

var _key: CryptoKey
var _public := ""
var _files := {} ## chemin -> octets, servis par _serve()
var _server := TCPServer.new()
var _problems: Array[String] = []


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_key = Crypto.new().generate_rsa(2048)
	_public = _key.save_to_string(true)
	_clean()
	DirAccess.make_dir_recursive_absolute(FOLDER)
	_test_versions()
	_test_feed()
	var idle := Updater.new()
	_expect(not idle.usable(), "active sans adresse ni clé")
	idle.free()
	_expect(_server.listen(PORT, "127.0.0.1") == OK, "port d'essai pris")
	await _test_install()
	_server.stop()
	_clean()
	_expect(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ update_test : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)


func _clean() -> void:
	if DirAccess.dir_exists_absolute(FOLDER):
		for name in DirAccess.get_files_at(FOLDER):
			DirAccess.remove_absolute(FOLDER.path_join(name))
		DirAccess.remove_absolute(FOLDER)


func _test_versions() -> void:
	_expect(Feed.newer("0.10.0", "0.9.3") and Feed.newer("1.0.0", "0.99.99"), "ordre des versions")
	for bad: String in ["0.1.0", "0.0.9", "", "2", "1.0", "a.b.c", "1.0.-1", "9999999.0.0", "1.0.0.0"]:
		_expect(not Feed.newer(bad, "0.1.0"), "version « %s » prise pour plus récente" % bad)


func _announce(changes := {}) -> PackedByteArray:
	var package := {"url": "https://exemple.invalid/jeu.zip", "size": 10, "sha256": "a".repeat(64), "file": "jeu.exe"}
	package.merge(changes, true)
	return JSON.stringify({"version": changes.get("version", "0.2.0"), "notes": "Neuf",
			"packages": {"Windows": package}}).to_utf8_buffer()


func _sign(raw: PackedByteArray, key := _key) -> PackedByteArray:
	return Crypto.new().sign(HashingContext.HASH_SHA256, Feed.digest(raw), key)


func _test_feed() -> void:
	var raw := _announce()
	var good := _sign(raw)
	_expect(Feed.read(raw, good, _public, "0.1.0", "Windows").get("version") == "0.2.0", "bonne annonce refusée")
	_expect(Feed.read(raw, good, _public, "0.2.0", "Windows").is_empty(), "même version proposée")
	_expect(Feed.read(raw, good, _public, "0.1.0", "Linux").is_empty(), "paquet d'un autre système")
	_expect(Feed.read(raw, good, "", "0.1.0", "Windows").is_empty(), "acceptée sans clé")
	_expect(Feed.read(raw, PackedByteArray(), _public, "0.1.0", "Windows").is_empty(), "acceptée sans signature")
	var other := Crypto.new().generate_rsa(2048)
	_expect(Feed.read(raw, _sign(raw, other), _public, "0.1.0", "Windows").is_empty(), "signée par un autre")
	var changed := raw.duplicate()
	changed[changed.size() - 5] ^= 1
	_expect(Feed.read(changed, good, _public, "0.1.0", "Windows").is_empty(), "annonce modifiée acceptée")
	for bad: Dictionary in [{"url": "http://exemple.invalid/x"}, {"url": 3}, {"size": -1}, {"size": 1.0e12},
			{"sha256": "abc"}, {"file": ""}, {"version": "0.0.1"}]:
		var odd := _announce(bad)
		_expect(Feed.read(odd, _sign(odd), _public, "0.1.0", "Windows").is_empty(), "acceptée : %s" % bad)


## Télécharge d'un petit serveur local : bon fichier, mauvais fichier, absent.
func _test_install() -> void:
	var zip := ZIPPacker.new()
	zip.open(FOLDER + "/jeu.zip")
	zip.start_file("jeu.exe")
	zip.write_file(NEW.to_utf8_buffer())
	zip.close_file()
	zip.close()
	var package := FileAccess.get_file_as_bytes(FOLDER + "/jeu.zip")
	_files["/jeu.zip"] = package
	_files["/annonce.json"] = _announce()
	_files["/annonce.json.sig"] = _sign(_files["/annonce.json"])
	var program := FOLDER + "/jeu"
	FileAccess.open(program, FileAccess.WRITE).store_string("l'ancien")
	var updater := Updater.new()
	updater.program = program
	updater.public_key = _public
	updater.system = "Windows"
	updater.version = "0.1.0"
	updater.feed_url = "http://127.0.0.1:%d/annonce.json" % PORT
	updater.finished.connect(func(problem: String) -> void: _problems.append(problem))
	root.add_child(updater)
	var panel := UpdatePanel.new()
	root.add_child(panel)
	panel.setup(updater)
	updater.found.connect(panel.open)
	updater.look()
	await _serve(func() -> bool: return not updater.update.is_empty())
	_expect(panel.visible and panel._title.text.contains("0.2.0"), "mise à jour non proposée")
	await _test_online(updater.update)

	var target := {"url": "http://127.0.0.1:%d/jeu.zip" % PORT, "size": package.size(),
			"sha256": Feed.digest(package).hex_encode(), "file": "jeu.exe"}
	for wrong: Array in [[{"sha256": "0".repeat(64)}, Updater.BROKEN], [{"file": "autre.exe"}, Updater.BROKEN],
			[{"url": "http://127.0.0.1:%d/rien" % PORT}, Updater.UNREACHABLE]]:
		updater.update = target.merged(wrong[0], true)
		await _install(updater)
		_expect(_problems.back() == wrong[1], "%s : « %s »" % [wrong[0], _problems.back()])
		_expect(FileAccess.get_file_as_string(program) == "l'ancien", "programme touché : %s" % wrong[0])
		_expect(not FileAccess.file_exists(program + ".nouveau"), "reste laissé : %s" % wrong[0])
	updater.update = target
	await _install(updater)
	_expect(_problems.back() == "", "mise à jour échouée : %s" % _problems.back())
	_expect(FileAccess.get_file_as_string(program) == NEW, "programme non remplacé")
	updater.clean()
	_expect(not FileAccess.file_exists(program + ".ancien"), "ancien programme gardé")
	panel.free()
	updater.free()


## Remise à plus tard, elle est redemandée avant de jouer en ligne ; sans elle, rien ne change.
func _test_online(update: Dictionary) -> void:
	var main: Node = load("res://src/main.tscn").instantiate()
	main.ask_mode = true
	root.add_child(main)
	await process_frame
	main._updater.update = update
	for ask: Callable in [main.show_network_form.bind(true), main.show_network_form.bind(false), main.find_game]:
		main._update_panel.close()
		ask.call()
		_expect(main._update_panel.visible and main.lobby == null, "en ligne sans la dernière version")
	main._update_panel.close()
	main._updater.update = {}
	await process_frame # le menu reprend la main
	main.show_network_form(false)
	_expect(not main._update_panel.visible and main.lobby != null, "bloqué sans mise à jour")
	main.queue_free()
	await process_frame


func _install(updater: Updater) -> void:
	var before := _problems.size()
	updater.install()
	await _serve(func() -> bool: return _problems.size() > before)


## Répond aux demandes tant que « done » est faux (10 s au plus).
func _serve(done: Callable) -> void:
	var until := Time.get_ticks_msec() + 10000
	while not done.call() and Time.get_ticks_msec() < until:
		if _server.is_connection_available():
			var peer := _server.take_connection()
			while peer.get_available_bytes() == 0 and Time.get_ticks_msec() < until:
				await process_frame
				peer.poll()
			var path: String = peer.get_utf8_string(peer.get_available_bytes()).get_slice(" ", 1)
			var body: PackedByteArray = _files.get(path, PackedByteArray())
			peer.put_data(("HTTP/1.1 %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % [
					"200 OK" if _files.has(path) else "404 Not Found", body.size()]).to_utf8_buffer() + body)
			peer.disconnect_from_host()
		await process_frame
