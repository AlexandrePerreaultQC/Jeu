extends RefCounted
## Journal des plantages et rapport de bogue (docs/bogues.md). Tout reste sur cet
## ordinateur : le jeu n'envoie rien, c'est le joueur qui transmet le fichier. Aucun nœud.

const Version := preload("res://src/update/version.gd")
const LocalFile := preload("res://src/game/local_file.gd")

const FOLDER := "user://signalements"
const LOGS := "user://logs"             ## tenus par Godot, pile d'appels d'un plantage comprise
const MARK := "user://session.json"     ## « en cours » tant que le jeu n'a pas été fermé
const MAX_BYTES := 1024
const LOG_TAIL := 12000                 ## derniers signes gardés de chaque journal
const WORDS_MAX := 2000                 ## signes de la description
const KEPT := 20                        ## rapports gardés, les plus récents


## Au lancement. Vrai si la fois d'avant ne s'est pas terminée normalement.
static func begin(path := MARK) -> bool:
	var crashed: bool = LocalFile.read(path, MAX_BYTES).get("running") == true
	LocalFile.write(path, {"running": true})
	return crashed


## En quittant normalement.
static func end(path := MARK) -> void:
	LocalFile.write(path, {"running": false})


## Écrit un rapport et rend son chemin, "" en cas d'échec. « facts » : nom -> valeur.
static func write(words: String, facts: Dictionary, folder := FOLDER, logs := LOGS) -> String:
	DirAccess.make_dir_recursive_absolute(folder)
	_forget_old(folder)
	var stamp := Time.get_datetime_string_from_system().replace("T", "_").replace(":", "-")
	var path := folder.path_join("rapport_%s.txt" % stamp)
	var again := 2
	while FileAccess.file_exists(path): # deux rapports dans la même seconde
		path = folder.path_join("rapport_%s_%02d.txt" % [stamp, again])
		again += 1
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return ""
	file.store_string(compose(words, facts, _last_logs(logs)))
	file.close()
	return path


static func compose(words: String, facts: Dictionary, logs: Array) -> String:
	var lines := PackedStringArray(["== Description ==", words.left(WORDS_MAX), "", "== Jeu =="])
	for key: String in facts:
		lines.append("%s : %s" % [key, facts[key]])
	for log: String in logs:
		lines.append_array(["", "== Journal ==", log])
	return scrub("\n".join(lines))


## Ce que tout rapport contient ; main.gd y ajoute la partie en cours.
static func machine_facts() -> Dictionary:
	return {
		"version": Version.VERSION,
		"date": Time.get_datetime_string_from_system(),
		"système": "%s %s" % [OS.get_name(), OS.get_version()],
		"processeur": "%s (%d)" % [OS.get_processor_name(), OS.get_processor_count()],
		"carte graphique": RenderingServer.get_video_adapter_name(),
		"pilote": " ".join(OS.get_video_adapter_driver_info()),
		"mémoire (Mo)": int(OS.get_memory_info().get("physical", 0)) / 1048576,
		"écran": str(DisplayServer.screen_get_size()),
		"images par seconde": Engine.get_frames_per_second(),
	}


## Ni nom de session, ni dossier personnel, ni adresse réseau : le rapport va circuler.
static func scrub(text: String, home := "", user := "") -> String:
	if home == "":
		home = OS.get_environment("USERPROFILE" if OS.get_name() == "Windows" else "HOME")
	if user == "":
		user = OS.get_environment("USERNAME" if OS.get_name() == "Windows" else "USER")
	for path: String in [home, home.replace("\\", "/")]:
		if path.length() > 1:
			text = text.replacen(path, "<dossier>")
	if user.length() > 2:
		text = text.replacen(user, "<nom>")
	text = RegEx.create_from_string("\\b\\d{1,3}(\\.\\d{1,3}){3}\\b").sub(text, "<adresse>", true)
	return RegEx.create_from_string("(?i)\\b(?:[0-9a-f]{1,4}:){3,7}[0-9a-f:]*[0-9a-f]\\b|(?i)\\b[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*::[0-9a-f:]*") \
			.sub(text, "<adresse>", true)


## La fin des deux derniers journaux : celui-ci et celui d'avant, où est le plantage.
static func _last_logs(folder: String) -> Array:
	if not DirAccess.dir_exists_absolute(folder):
		return []
	var names := Array(DirAccess.get_files_at(folder)).filter(
			func(name: String) -> bool: return name.ends_with(".log"))
	names.sort_custom(func(a: String, b: String) -> bool:
		return FileAccess.get_modified_time(folder.path_join(a)) \
				> FileAccess.get_modified_time(folder.path_join(b)))
	return names.slice(0, 2).map(func(name: String) -> String:
		return FileAccess.get_file_as_string(folder.path_join(name)).right(LOG_TAIL))


static func _forget_old(folder: String) -> void:
	var names := Array(DirAccess.get_files_at(folder)).filter(func(name: String) -> bool:
		return name.begins_with("rapport_") and name.ends_with(".txt"))
	names.sort()
	for name: String in names.slice(0, maxi(names.size() - KEPT + 1, 0)):
		DirAccess.remove_absolute(folder.path_join(name))
