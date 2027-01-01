extends "res://tests/run_tests.gd"
## Mise à jour automatique (docs/mise-a-jour.md) : annonce signée, téléchargement, remplacement.
## godot --headless --path . -s tests/update_test.gd

const Feed := preload("res://src/update/update_feed.gd")
const Boot := preload("res://src/boot/boot.gd")
const Version := preload("res://src/update/version.gd")
const Resume := preload("res://src/update/resume.gd")
const FinderServer := preload("res://src/net/finder_server.gd")
const Updater := preload("res://src/update/updater.gd")
const UpdatePanel := preload("res://src/ui/update_panel.gd")
const SignRelease := preload("res://tools/sign_release.gd")

const FOLDER := "user://essai_maj"
const PORT := 47811
const NEW := "LE NOUVEAU JEU"

## Sans réseau : les notes du serveur ne partent nulle part.
class Quiet extends FinderServer:
	func _put(_peer_id: int, _msg: Dictionary) -> void:
		pass


var _key: CryptoKey
var _public := ""
var _files := {} ## chemin -> octets, servis par _serve()
var _server := TCPServer.new()
var _problems: Array[String] = []
var _mute: StreamPeerTCP ## réponse commencée, jamais finie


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
	_test_boot()
	_test_sign()
	_restore_version()
	_test_rejoin()
	var idle := Updater.new()
	_expect(not idle.usable(), "active sans adresse ni clé")
	idle.free()
	_expect(_server.listen(PORT, "127.0.0.1") == OK, "port d'essai pris")
	await _test_install()
	await _test_data()
	_server.stop()
	_clean()
	_expect(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ update_test : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)


func _clean(folder := FOLDER) -> void:
	if DirAccess.dir_exists_absolute(folder):
		for sub in DirAccess.get_directories_at(folder):
			_clean(folder.path_join(sub))
		for name in DirAccess.get_files_at(folder):
			DirAccess.remove_absolute(folder.path_join(name))
		DirAccess.remove_absolute(folder)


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
	# Les clés et les packs ont été faits dans une seule image, plus longue que FEED_TIMEOUT sous Windows :
	# la minuterie d'une demande partie juste après la compterait et expirerait aussitôt (2 images ne suffisent pas).
	for k in 5:
		await process_frame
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
	_test_restart()


## Le programme neuf prend la place s'il démarre ; sinon l'ancien revient.
func _test_restart() -> void:
	if OS.has_feature("windows"):
		return # les programmes d'essai sont des scripts Unix
	var program := ProjectSettings.globalize_path(FOLDER + "/lance")
	for case: Array in [["#!/bin/sh\nexec sleep 6\n", "", true], ["#!/bin/sh\nexit 0\n", "", true],
			["#!/bin/sh\nexit 3\n", Updater.RESTORED, true], ["#!/bin/sh\nexit 3\n", Updater.STUCK, false]]:
		var updater := Updater.new()
		updater.program = program
		updater._replaced = true
		_script(program, case[0])
		if case[2]:
			_script(program + ".ancien", "l'ancien")
		var said := updater.restart()
		_expect(said == case[1], "démarrage « %s » : « %s »" % [case[0], said])
		var kept: String = "l'ancien" if said == Updater.RESTORED else case[0]
		_expect(FileAccess.get_file_as_string(program) == kept, "mauvais programme en place : %s" % case[0])
		updater.clean()
		_expect(not FileAccess.file_exists(program + ".nouveau"), "programme refusé laissé")
		updater.free()


func _script(path: String, text: String) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(text)
	FileAccess.set_unix_permissions(path, 0x1C0 as FileAccess.UnixPermissionFlags)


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
			if path == "/muet":
				_mute = peer
				peer.put_data("HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\ndebut".to_utf8_buffer())
				continue
			peer.put_data(("HTTP/1.1 %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % [
					"200 OK" if _files.has(path) else "404 Not Found", body.size()]).to_utf8_buffer() + body)
			peer.disconnect_from_host()
		await process_frame


## Une annonce avec pack de données, telle que sign_release.gd l'écrit.
func _data_announce(version: String, pack: PackedByteArray, url := "https://exemple.invalid/d.pck",
		key := "") -> PackedByteArray:
	return JSON.stringify({"version": version, "notes": "Neuf", "packages": {"Windows": {
			"url": "https://exemple.invalid/jeu.zip", "size": 10, "sha256": "a".repeat(64), "file": "jeu.exe",
			"data": {"url": url, "size": pack.size(), "sha256": Feed.digest(pack).hex_encode(),
			"program": Boot.program_key() if key == "" else key}}}}).to_utf8_buffer()


func _stored(folder: String, version: String, content := "PACK", key := "") -> void:
	var pack := content.to_utf8_buffer()
	var raw := _data_announce(version, pack, "https://exemple.invalid/d.pck", key)
	_expect(Boot.store(folder, version, pack, raw, _sign(raw)), "pack non rangé")


## Les packs d'essai ont été montés sur res:// puis effacés : la suite (main.tscn) doit
## retrouver un version.gd lisible.
func _restore_version() -> void:
	_real_pack(Version.VERSION)
	DirAccess.copy_absolute(FOLDER + "/vrai.pck", FOLDER + "/reste.pck")
	_expect(ProjectSettings.load_resource_pack(FOLDER + "/reste.pck"), "version.gd non remis")


## La publication refuse un pack qui n'apporte pas la version annoncée.
func _test_sign() -> void:
	var path := ProjectSettings.globalize_path(FOLDER + "/vrai.pck")
	_real_pack("0.2.0", true)
	_expect(SignRelease.pack_version(path) == "0.2.0", "version du pack mal lue")
	FileAccess.open(path, FileAccess.WRITE).store_string("pas un pack")
	_expect(SignRelease.pack_version(path) == "", "pack illisible accepté")
	# Le programme de l'annonce doit contenir le jeu : un .pck à côté ne serait pas installé.
	for case: Array in [["programme", "GDPC", true], ["programme", "", false]]:
		var archive := FOLDER.path_join("programme.zip")
		var zip := ZIPPacker.new()
		zip.open(archive)
		zip.start_file("Jeu.exe")
		zip.write_file((case[0] + case[1]).to_ascii_buffer())
		zip.close_file()
		zip.close()
		_expect(SignRelease.embeds_game(archive, "Jeu.exe") == case[2], "programme sans le jeu mal reconnu")


## Le choix du démarreur : signé, intact, plus récent, pour ce programme, et pas déjà fautif.
func _test_boot() -> void:
	_expect(Version.VERSION == ProjectSettings.get_setting("application/config/version"),
			"src/update/version.gd et project.godot ne disent pas la même version")
	_expect(not FileAccess.get_file_as_string("res://src/boot/boot.gd").contains("preload(\"res://"),
			"le démarreur précharge un script du jeu")
	var folder := FOLDER + "/demarreur"
	var key := Boot.program_key()
	var pick := func(base: String) -> String: return Boot.pick(folder, _public, base, key)
	_stored(folder, "0.2.0")
	_stored(folder, "0.3.0")
	_expect(pick.call("0.1.0") == "0.3.0", "le pack le plus récent n'est pas choisi")
	_expect(pick.call("0.3.0") == "" and pick.call("0.4.0") == "", "retour en arrière")
	FileAccess.open(folder + "/0.3.0.pck", FileAccess.WRITE).store_string("PACX")
	_expect(pick.call("0.1.0") == "0.2.0", "pack modifié monté")
	_stored(folder, "0.3.0")
	var other := _data_announce("0.3.0", "PACK".to_utf8_buffer())
	FileAccess.open(folder + "/0.3.0.sig", FileAccess.WRITE).store_buffer(
			_sign(other, Crypto.new().generate_rsa(2048)))
	_expect(pick.call("0.1.0") == "0.2.0", "annonce d'un autre signataire acceptée")
	_stored(folder, "0.3.0", "PACK", "9.9.9/1")
	_expect(pick.call("0.1.0") == "0.2.0", "pack d'un autre programme monté")
	for part: String in [".json", ".sig", ".pck"]: # une vieille annonce renommée
		DirAccess.copy_absolute(folder + "/0.2.0" + part, folder + "/0.8.0" + part)
	_expect(pick.call("0.1.0") == "0.2.0", "version renommée acceptée")
	# Un démarrage jamais confirmé : la base revient, et ce pack n'est plus repris.
	_clean(folder)
	_stored(folder, "0.2.0", "pas un pack")
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "", "pack illisible monté")
	_expect(not FileAccess.file_exists(folder + "/essai") and Boot.bad(folder) == "0.2.0"
			and pick.call("0.1.0") == "", "pack illisible repris sans fin")
	_clean(folder)
	# Des données qui ne sont pas à la version annoncée : écartées aussitôt.
	_store_pack(folder, "0.2.0", _real_pack("0.1.5"))
	Boot.mount(folder, _public, "0.1.0", key)
	_expect(Boot.bad(folder) == "0.2.0" and pick.call("0.1.0") == "",
			"pack d'une autre version repris sans fin")
	_clean(folder)
	_store_pack(folder, "0.2.0", _real_pack("0.2.0"))
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "0.2.0"
			and FileAccess.get_file_as_string("res://essai_maj_temoin.txt") == "monté", "pack non monté")
	Boot.confirm(folder)
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "0.2.0", "pack confirmé abandonné")
	Boot.release(folder) # fermé avant la confirmation
	_expect(not FileAccess.file_exists(folder + "/essai"), "essai gardé à la fermeture normale")
	_test_instances(folder, key)
	# Deux démarrages jamais confirmés : la base revient, et ce pack n'est plus repris.
	Boot.confirm(folder)
	Boot.mount(folder, _public, "0.1.0", key)
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "0.2.0", "écarté après un seul échec")
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "", "pack fautif remonté")
	_expect(Boot.bad(folder) == "0.2.0" and not FileAccess.file_exists(folder + "/0.2.0.pck"),
			"pack fautif gardé")
	_stored(folder, "0.2.0")
	_expect(pick.call("0.1.0") == "", "version fautive reprise")
	_stored(folder, "0.2.1")
	_expect(pick.call("0.1.0") == "0.2.1", "le correctif d'une version fautive est refusé")
	# Le serveur : après une version fautive, la dernière bonne reste ; rien n'est effacé.
	_clean(folder)
	_stored(folder, "0.2.0")
	_stored(folder, "0.3.0")
	Boot._write(folder + "/mauvais", "0.4.0")
	_stored(folder, "0.4.0")
	_expect(Boot.pick(folder, _public, "0.1.0", key, true) == "0.3.0", "dernière bonne version perdue")
	_expect(Boot.pick(folder, _public, "0.1.0", key) == "", "le jeu reprend une version d'avant")
	Boot.mount(folder, _public, "0.1.0", key, true)
	_expect(FileAccess.file_exists(folder + "/0.2.0.pck"), "le serveur a effacé un pack")


## scene : la scène principale en plus (dans ce processus-ci elle remplacerait la vraie).
func _real_pack(version: String, scene := false) -> PackedByteArray:
	var packer := PCKPacker.new()
	packer.pck_start(FOLDER + "/vrai.pck")
	var files := {"res://essai_maj_temoin.txt": "monté", "res://src/update/version.gd": "extends RefCounted\nconst VERSION := \"%s\"\n" % version}
	if scene:
		files["res://src/main.tscn"] = "[gd_scene format=3]\n"
	var index := 0
	for path: String in files:
		index += 1
		var source := FOLDER + "/source%d" % index
		FileAccess.open(source, FileAccess.WRITE).store_string(files[path])
		packer.add_file(path, source)
	packer.flush()
	return FileAccess.get_file_as_bytes(FOLDER + "/vrai.pck")


func _store_pack(folder: String, version: String, pack: PackedByteArray) -> void:
	var raw := _data_announce(version, pack)
	_expect(Boot.store(folder, version, pack, raw, _sign(raw)), "pack non rangé")


## Une autre instance (un processus bien vivant) démarre ou joue : rien n'est écarté ni effacé.
func _test_instances(folder: String, key: String) -> void:
	var alive := 4 if OS.has_feature("windows") else 1
	_stored(folder, "0.1.5")
	Boot._write(folder + "/essai", "0.2.0 %d 1" % alive)
	_expect(Boot.mount(folder, _public, "0.1.0", key) == "0.2.0", "démarrage en cours pris pour un échec")
	_expect(Boot.bad(folder) == "" and Boot._text(folder + "/essai") == "0.2.0 %d 1" % alive
			and FileAccess.file_exists(folder + "/0.1.5.pck"), "l'autre démarrage a été dérangé")
	Boot.confirm(folder)
	Boot._write(folder + "/actif-%d" % alive, "")
	Boot._write(folder + "/actif-999999999", "")
	Boot.mount(folder, _public, "0.1.0", key)
	_expect(FileAccess.file_exists(folder + "/0.1.5.pck")
			and not FileAccess.file_exists(folder + "/actif-999999999"), "pack effacé sous une instance")
	Boot.release(folder)
	DirAccess.remove_absolute(folder + "/actif-%d" % alive)
	Boot.mount(folder, _public, "0.1.0", key)
	_expect(not FileAccess.file_exists(folder + "/0.1.5.pck"), "vieux pack gardé")


## Retour au groupe après un redémarrage : recréé sous le même code, sans permettre de sonder.
func _test_rejoin() -> void:
	var server := Quiet.new()
	for id: int in [1, 2, 3]:
		server.clients[id] = {"nr": id, "name": "Joueur %d" % id, "address": "a%d" % id, "group": "", "room": null, "searching": false,
				"dirty": false}
	server._message(1, {"k": "join", "code": "ABCDEF", "back": true})
	server._message(2, {"k": "join", "code": "ABCDEF", "back": true})
	_expect(server.groups.get("ABCDEF", {}).get("peers") == [1, 2], "groupe non retrouvé")
	server._message(3, {"k": "join", "code": "O0O0O0", "back": true})
	_expect(server.clients[3].group == "" and server._bad["a3"].count == 1, "code impossible créé")
	for i in 20:
		server._message(3, {"k": "join", "code": "BBBB%s%s" % ["ABCDEFGHJKLMNPQRSTUV"[i], "A"], "back": true})
		server._message(3, {"k": "leave"})
	_expect(server._bad["a3"].count == 10, "codes manqués non comptés")
	var path := FOLDER + "/reprise.json"
	Resume.save({"screen": "finder", "group": "ABCDEF"}, path)
	_expect(Resume.take(path).get("group") == "ABCDEF" and Resume.take(path).is_empty(), "reprise")


## Le pack seul : pris d'office, rangé sous user://, sans toucher au programme.
func _test_data() -> void:
	var pack := "LES NOUVELLES DONNEES".to_utf8_buffer()
	_files["/d.pck"] = pack
	var raw := _data_announce("0.2.0", pack)
	_files["/annonce.json"] = raw
	_files["/annonce.json.sig"] = _sign(raw)
	var read := Feed.read(raw, _sign(raw), _public, "0.1.0", "Windows")
	_expect(read.data.get("program") == Boot.program_key() and read.url.ends_with("jeu.zip"),
			"annonce à pack mal lue")
	var program := FOLDER + "/jeu"
	FileAccess.open(program, FileAccess.WRITE).store_string("l'ancien")
	var updater := Updater.new()
	updater.program = program
	updater.store = FOLDER + "/maj"
	updater.public_key = _public
	updater.system = "Windows"
	updater.version = "0.1.0"
	updater.feed_url = "http://127.0.0.1:%d/annonce.json" % PORT
	updater.finished.connect(func(problem: String) -> void: _problems.append(problem))
	root.add_child(updater)
	updater.look()
	await _serve(func() -> bool: return not updater.update.is_empty())
	_expect(updater.data_only(), "pack non reconnu")
	updater.update.data.url = "http://127.0.0.1:%d/d.pck" % PORT # l'annonce exige https
	updater.update.data.sha256 = "0".repeat(64)
	await _install(updater)
	_expect(_problems.back() == Updater.BROKEN and not updater.ready_data
			and not DirAccess.dir_exists_absolute(updater.store), "pack faux rangé")
	updater.update.data.sha256 = Feed.digest(pack).hex_encode()
	updater.stall_timeout = 0.5
	updater.update.data.url = "http://127.0.0.1:%d/muet" % PORT
	await _install(updater)
	_expect(_problems.back() == Updater.UNREACHABLE and not updater.busy(), "téléchargement muet sans fin")
	_mute = null
	updater.update.data.url = "http://127.0.0.1:%d/d.pck" % PORT
	# Empreinte et écriture hors du fil du jeu : des images passent pendant qu'elles durent.
	var big := PackedByteArray()
	big.resize(28 * 1024 * 1024)
	var kept: Dictionary = updater.update.data.duplicate()
	updater.update.data.merge({"size": big.size(), "sha256": Feed.digest(big).hex_encode()}, true)
	var frames := [0]
	var count := func() -> void: frames[0] += int(updater.busy())
	process_frame.connect(count)
	_expect(await updater._keep(big) == "", "gros pack non rangé")
	process_frame.disconnect(count)
	_expect(frames[0] >= 3, "le jeu fige pendant l'empreinte et l'écriture du pack (%d image(s))" % frames[0])
	_clean(updater.store)
	updater.update.data = kept
	await _install(updater)
	_expect(_problems.back() == "" and updater.ready_data, "pack non pris : %s" % _problems.back())
	_expect(Boot.pick(updater.store, _public, "0.1.0", Boot.program_key()) == "0.2.0",
			"le démarreur refuse le pack rangé")
	_expect(FileAccess.get_file_as_string(program) == "l'ancien"
			and not FileAccess.file_exists(program + ".nouveau"), "programme touché")
	# Un autre programme (Godot changé) : il faut tout télécharger, avec le oui du joueur.
	updater.ready_data = false
	updater.program_key = "9.9.9/1"
	_expect(not updater.data_only(), "pack proposé à un programme qui ne peut le monter")
	updater.program_key = Boot.program_key()
	Boot._write(updater.store + "/mauvais", "0.2.0")
	updater.update = {}
	updater.look()
	await _serve(func() -> bool: return not updater._looking)
	_expect(updater.update.is_empty(), "pack fautif reproposé")
	# Le serveur n'a pas de paquet à lui : le pack du jeu lui convient.
	DirAccess.remove_absolute(updater.store + "/mauvais")
	updater.system = "Serveur"
	updater.look()
	await _serve(func() -> bool: return not updater._looking)
	_expect(updater.update.is_empty(), "paquet inconnu accepté")
	updater.other_systems.assign(["Windows"])
	updater.look()
	await _serve(func() -> bool: return not updater._looking)
	_expect(updater.data_only(), "pack du jeu refusé au serveur")
	updater.free()
