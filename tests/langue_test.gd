extends "res://tests/run_tests.gd"
## Langues (docs/langues.md) : tout texte affiché a sa traduction, avec les mêmes trous.
## godot --headless --path . -s tests/langue_test.gd

const Language := preload("res://src/text/language.gd")
const Characters := preload("res://src/dialogue/characters.gd") # prénoms : dans toutes les langues
const Sounds := preload("res://src/audio/sound_catalog.gd") # langue des dragons : la même pour tous
const FinderRules := preload("res://src/net/finder_rules.gd")
const MainMenu := preload("res://src/ui/main_menu.gd")

const TEMP := "user://langue_essai.json"
const SOURCES := "res://src"
const SKIPPED_FOLDERS: Array[String] = ["res://src/text"]
## Fichiers sans aucun texte pour le joueur (journal du serveur, noms d'os ou de nœuds).
const SKIPPED_FILES: Array[String] = ["res://src/net/server_main.gd",
		"res://src/net/finder_main.gd", "res://src/net/finder_server.gd", "res://src/net/server_update.gd",
		"res://src/report/bug_report.gd", "res://src/net/net_log.gd",
		"res://src/autoplay/auto_fluidity.gd"]  # bilan d'outil d'essai, jamais à l'écran du joueur
## Chaînes qui ressemblent à du texte mais que le joueur ne lit jamais.
const NOT_SHOWN: Array[String] = [
		"Langue / Language : ", "island_view.gd absent ou invalide : l'île n'est pas affichée.",
		"Battle royale sur l'ile", "votre allié", "hôte", "Button", "Label", "Master", "Appoint",
		"Vitres", "Halos", "Taches", "Torches", "Braseros", "Flammes", "Mer", "Riviere",
		"Sillages", "Soleil", "Relief", "Eau", "Battant", "Vegetation",
		"faune ajoutée", "Nettete", "Prechauffage", "partie", "sol", "île", "réglages", "réseau", "mode de jeu", "Condition de leçon inconnue : "]
## Textes courts en minuscules, que la recherche ne reconnaît pas d'elle-même.
const ALSO_SHOWN: Array[String] = [
		"J · Fermer", "O · Son", "O · Retour", "P · Personnaliser", "P · Retour",
		"{restart} : rejouer", "{jump} : sauter",
		"{attack} : attaquer\n{interact} : prendre, ouvrir", "Courir, galoper",
		"S'accroupir (vol : descendre)", "Attaquer, tirer", "Bloquer, viser", "Ramasser, ouvrir",
		"Verr. maj", "normal", "oui", "non"]


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_test_choice()
	_test_tables()
	_test_nothing_missing()
	await _test_menu()
	Language.apply(Language.DEFAULT)
	DirAccess.remove_absolute(TEMP)
	_expect(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ langue_test : %d échec(s)" % _failures)
	quit(1 if _failures > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)


func _test_choice() -> void:
	for bad: Variant in [null, 3, "", "xx", []]:
		_expect(Language.clean(bad) == Language.DEFAULT, "langue %s acceptée" % str(bad))
	Language.save_choice("en", TEMP)
	_expect(Language.load_choice(TEMP) == "en", "langue non gardée")
	_expect(Language.next("fr") == "en" and Language.next("en") == "fr", "tour des langues")
	Language.apply("en")
	_expect(Language.t("JOUER") == "PLAY" and Language.decimal(1.5) == "1.5", "anglais non appliqué")
	Language.apply("fr")
	_expect(Language.t("JOUER") == "JOUER" and Language.decimal(1.5) == "1,5", "français non rétabli")


## Une phrase n'a qu'une traduction, avec les mêmes trous (%d, {touche}) que l'originale.
func _test_tables() -> void:
	var order := RegEx.create_from_string("%[-+0-9.]*[a-z%]")
	var keys := RegEx.create_from_string("\\{[a-z0-9_+]+\\}")
	for key: String in Language.LANGUAGES:
		var seen := {}
		for source: GDScript in Language.LANGUAGES[key].tables:
			for french: String in source.TEXTS:
				var other: String = source.TEXTS[french]
				_expect(not seen.has(french), "%s : traduit deux fois : %s" % [key, french])
				seen[french] = true
				_expect(other != "", "%s : traduction vide : %s" % [key, french])
				_expect(_all(order, french) == _all(order, other), "%s : trous différents : %s" % [key, french])
				var a := _all(keys, french)
				var b := _all(keys, other)
				a.sort()
				b.sort()
				_expect(a == b, "%s : touches différentes : %s" % [key, french])


func _all(regex: RegEx, text: String) -> Array:
	return regex.search_all(text).map(func(m: RegExMatch) -> String: return m.get_string())


func _test_nothing_missing() -> void:
	var texts := {} # phrase -> où
	for path in _scripts(SOURCES):
		for text in shown_texts(FileAccess.get_file_as_string(path)):
			if not texts.has(text):
				texts[text] = path
	for text in ALSO_SHOWN:
		texts[text] = "ALSO_SHOWN"
	_expect(texts.size() > 300, "la recherche de textes ne trouve presque rien (%d)" % texts.size())
	for key: String in Language.LANGUAGES:
		if key == Language.DEFAULT:
			continue
		var words := Language.table(key)
		var names := Characters.NAMES + FinderRules.FIRST_NAMES + FinderRules.NICKNAMES + FinderRules.ADJECTIVES
		for voice: Dictionary in Sounds.DRAGON_VOICES.values():
			for said: Array in voice.values():
				names.append(said[1])
		for text: String in texts:
			if not words.has(text) and not text in NOT_SHOWN and not text in names:
				_fail("%s : sans traduction (%s) : %s" % [key, texts[text], text.c_escape()])


func _scripts(folder: String) -> Array[String]:
	var out: Array[String] = []
	if folder in SKIPPED_FOLDERS:
		return out
	for name in DirAccess.get_directories_at(folder):
		out.append_array(_scripts(folder.path_join(name)))
	for name in DirAccess.get_files_at(folder):
		if name.ends_with(".gd") and not folder.path_join(name) in SKIPPED_FILES:
			out.append(folder.path_join(name))
	return out


## Les chaînes d'un script qui sont du texte : passées à Language.t(), ou avec un accent, un
## guillemet, deux mots qui se suivent, ou une majuscule suivie de minuscules et d'une espace.
## « "a" + "b" » compte pour une seule chaîne.
static func shown_texts(code: String) -> Array[String]:
	var string := "\"(?:[^\"\\\\\\n]|\\\\.)*\""
	var pieces := RegEx.create_from_string("(?m)#[^\\n]*|(Language\\.t\\(\\s*)?(%s(?:\\s*\\\\?\\s*\\+\\s*\\\\?\\s*%s)*)"
			% [string, string])
	var glue := RegEx.create_from_string("\"\\s*\\\\?\\s*\\+\\s*\\\\?\\s*\"")
	var human := RegEx.create_from_string("[À-ÖØ-öø-ÿŒœ«»…]|[A-Za-z]{2,}[ '][a-zA-Z]|^[A-Z][a-z]{2,}( |$)")
	var machine := RegEx.create_from_string("^(res|user)://|^[A-Z][a-z]+[A-Z][A-Za-z]*$")
	var out: Array[String] = []
	for found in pieces.search_all(code):
		var raw := found.get_string(2)
		if raw == "":
			continue
		var joined := glue.sub(raw, "", true)
		var text := joined.substr(1, joined.length() - 2).c_unescape()
		if found.get_string(1) != "" or (human.search(text) != null and machine.search(text) == null):
			out.append(text)
	return out


func _test_menu() -> void:
	Language.apply("en")
	var menu := MainMenu.new()
	root.add_child(menu)
	menu.setup([], [], [])
	await process_frame
	var play: Button = menu.modes.buttons.values()[0]
	_expect(play.tr(play.text) == "PLAY", "bouton JOUER non traduit : " + play.text)
	menu.free()
