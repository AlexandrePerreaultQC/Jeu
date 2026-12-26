extends Node
## Le démarreur du serveur de recherche (docs/serveur.md) : comme boot.gd, monte le dernier
## pack vérifié avant tout, puis ouvre finder_main. AUCUN preload ici. Les packs sont rangés
## à côté du serveur, dans « maj ».

const MAIN := "res://src/net/finder_main.tscn"
const BOOT := "res://src/boot/boot.gd"
const STORE := "maj"


## Le dossier du serveur (identité, réglages, packs).
static func folder() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--dossier="):
			return arg.substr(10)
	return OS.get_executable_path().get_base_dir()


func _ready() -> void:
	# Même avec --sans-maj : le pack déjà vérifié reste monté, on n'en cherche plus d'autre.
	if not OS.has_feature("editor"):
		var boot: GDScript = load(BOOT)
		boot.mount(folder().path_join(STORE), boot.PUBLIC_KEY,
				ProjectSettings.get_setting("application/config/version", ""),
				boot.program_key(), true)
	get_tree().change_scene_to_file.call_deferred(MAIN)
