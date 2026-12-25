extends "res://tests/run_tests.gd"
## Journal des plantages et rapport de bogue (docs/bogues.md).
## godot --headless --path . -s tests/bug_test.gd

const BugReport := preload("res://src/report/bug_report.gd")
const BugPanel := preload("res://src/ui/bug_panel.gd")

const FOLDER := "user://essai_bogue"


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
