extends RefCounted
## Ce qu'on faisait avant le redémarrage d'une mise à jour, pour y revenir : lu une fois.

const LocalFile := preload("res://src/game/local_file.gd")
const Rules := preload("res://src/update/update_rules.gd")

const PATH := "user://reprise.json"


static func save(state: Dictionary, path := PATH) -> void:
	var kept := state.duplicate()
	kept["at"] = int(Time.get_unix_time_from_system())
	LocalFile.write(path, kept)


## {} s'il n'y a rien, ou si c'est trop vieux (le jeu n'a pas redémarré tout de suite).
static func take(path := PATH) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var read: Variant = LocalFile.read(path, 1024)
	DirAccess.remove_absolute(path)
	if typeof(read) != TYPE_DICTIONARY:
		return {}
	var at: Variant = read.get("at")
	if typeof(at) != TYPE_FLOAT or Time.get_unix_time_from_system() - at > Rules.RESUME_S:
		return {}
	return read
