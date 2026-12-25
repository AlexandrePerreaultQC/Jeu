extends "res://tests/run_tests.gd"
## Journal des plantages et rapport de bogue (docs/bogues.md).
## godot --headless --path . -s tests/bug_test.gd

const BugReport := preload("res://src/report/bug_report.gd")
const BugPanel := preload("res://src/ui/bug_panel.gd")
const BugSender := preload("res://src/report/bug_sender.gd")

const FOLDER := "user://essai_bogue"
const PORT := 28731


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_clean()
	_test_mark()
	_test_scrub()
	_test_files()
	await _test_panel()
	await _test_send()
	_clean()
	_expect(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ bug_test : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)


func _clean() -> void:
	for sub: String in ["/logs", ""]:
		if not DirAccess.dir_exists_absolute(FOLDER + sub):
			continue
		for name in DirAccess.get_files_at(FOLDER + sub):
			DirAccess.remove_absolute((FOLDER + sub).path_join(name))
		DirAccess.remove_absolute(FOLDER + sub)


func _test_mark() -> void:
	DirAccess.make_dir_recursive_absolute(FOLDER + "/logs")
	var mark := FOLDER + "/session.json"
	_expect(not BugReport.begin(mark), "premier lancement pris pour un plantage")
	_expect(BugReport.begin(mark), "plantage non vu")
	BugReport.end(mark)
	_expect(not BugReport.begin(mark), "fermeture normale prise pour un plantage")
	DirAccess.remove_absolute(mark)


func _test_scrub() -> void:
	var text := BugReport.scrub("C:\\Users\\Zoltan\\jeu et C:/Users/Zoltan/x, zoltan, 93.184.216.34:7777, "
			+ "fe80::1c2:3f, 2001:db8:0:0:1:2:3:4, 12:34:56, version 0.1.0, main.gd:12", "C:\\Users\\Zoltan", "Zoltan")
	for secret: String in ["oltan", "93.184", "fe80", "2001:db8"]:
		_expect(not text.contains(secret), "reste dans le rapport : %s (%s)" % [secret, text])
	for kept: String in ["12:34:56", "0.1.0", "main.gd:12", ":7777"]:
		_expect(text.contains(kept), "effacé à tort : %s (%s)" % [kept, text])


func _test_files() -> void:
	var log := FileAccess.open(FOLDER + "/logs/godot.log", FileAccess.WRITE)
	log.store_string("x".repeat(BugReport.LOG_TAIL) + "FIN DU JOURNAL")
	log.close()
	var path := ""
	for k in BugReport.KEPT + 3: # dans la même seconde : des noms libérés resservent
		path = BugReport.write("é".repeat(BugReport.WORDS_MAX * 2), {"île": 7}, FOLDER, FOLDER + "/logs")
	var text := FileAccess.get_file_as_string(path)
	_expect(text.contains("île : 7") and text.contains("FIN DU JOURNAL"), "rapport incomplet")
	_expect(text.length() < BugReport.WORDS_MAX + BugReport.LOG_TAIL + 200, "rapport trop long")
	_expect(DirAccess.get_files_at(FOLDER).size() == BugReport.KEPT, "vieux rapports non retirés")


func _test_panel() -> void:
	var panel := BugPanel.new()
	panel.folder = FOLDER
	panel.facts = func() -> Dictionary: return {"mode": "essai"}
	root.add_child(panel)
	await process_frame
	panel.open(true)
	panel._words.text = "Le troll vole"
	panel.create()
	_expect(panel._written != "" and not panel._open.disabled, "l'écran n'a rien écrit")
	var text := FileAccess.get_file_as_string(panel._written)
	_expect(text.contains("Le troll vole") and text.contains("mode : essai"), "description perdue")
	panel.close()
	panel.free()


## Relire, envoyer, et ce que dit l'écran selon la réponse du relais.
func _test_send() -> void:
	var server := TCPServer.new()
	_expect(server.listen(PORT, "127.0.0.1") == OK, "port d'essai pris")
	var panel := BugPanel.new()
	panel.folder = FOLDER
	panel.sender.url = "http://127.0.0.1:%d/" % PORT
	root.add_child(panel)
	await process_frame
	for case: Array in [[429, BugSender.TOO_MANY], [502, BugSender.FAILED], [201, BugPanel.SENT]]:
		panel.open()
		_expect(not panel._send.visible, "envoyer sans avoir relu")
		panel._words.text = "Le troll vole"
		panel.create()
		_expect(panel._review.visible and panel._review.text == FileAccess.get_file_as_string(panel._written),
				"le rapport relu n'est pas le fichier")
		_expect(not server.is_connection_available(), "parti sans accord")
		panel.send()
		panel.send() # un second appui ne compte pas
		var got := await _answer(server, case[0])
		_expect(got.begins_with("POST / ") and got.contains("Le troll vole"), "rapport mal envoyé : %s" % got.left(80))
		await _until(func() -> bool: return not panel.sender.busy())
		_expect(panel._done.text == case[1], "réponse %d : « %s »" % [case[0], panel._done.text])
		_expect(panel._send.disabled == (case[0] == 201), "bouton après la réponse %d" % case[0])
	await create_timer(0.2).timeout
	_expect(not server.is_connection_available(), "envoyé deux fois")
	panel.free()
	server.stop()
	var idle := BugPanel.new() # sans relais : comme avant, un fichier
	idle.folder = FOLDER
	root.add_child(idle)
	if not idle.sender.usable():
		idle.open()
		idle.create()
		_expect(not idle._send.visible and idle._done.text.contains(".txt"), "sans relais, le fichier suffit")
	idle.free()


func _until(done: Callable) -> void:
	var limit := Time.get_ticks_msec() + 10000
	while not done.call() and Time.get_ticks_msec() < limit:
		await process_frame


## Lit une demande entière et y répond.
func _answer(server: TCPServer, code: int) -> String:
	await _until(server.is_connection_available)
	var peer := server.take_connection()
	if peer == null:
		return ""
	var got := [PackedByteArray()]
	await _until(func() -> bool:
		peer.poll()
		if peer.get_available_bytes() > 0:
			got[0] += peer.get_data(peer.get_available_bytes())[1]
		var text: String = got[0].get_string_from_utf8()
		var head := text.find("\r\n\r\n")
		return head >= 0 and got[0].size() >= head + 4 + text.get_slice("Content-Length: ", 1).to_int())
	peer.put_data(("HTTP/1.1 %d X\r\nContent-Length: 0\r\nConnection: close\r\n\r\n" % code).to_utf8_buffer())
	await process_frame
	peer.disconnect_from_host()
	return got[0].get_string_from_utf8()
