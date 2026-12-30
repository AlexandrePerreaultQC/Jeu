extends SceneTree
## Prépare l'annonce signée d'une version (docs/mise-a-jour.md).
## Une seule fois : godot --headless --path . -s tools/sign_release.gd -- --new-key=/chemin/cle.pem
## Puis : … -- --key=/chemin/cle.pem --version=0.2.0 --out=build --notes="…" \
##     --package=Windows,build/BattleRoyale.zip,https://…/BattleRoyale.zip,BattleRoyale.exe \
##     --data=build/donnees-0.2.0.pck,https://…/donnees-0.2.0.pck
## --data : le pack fait par « godot --headless --export-pack Windows build/donnees-0.2.0.pck ».
## Sans lui, tout le monde télécharge le programme entier (à faire quand Godot, project.godot,
## export_presets.cfg ou src/boot/ changent, en augmentant config/program).

const Feed := preload("res://src/update/update_feed.gd")
const Rules := preload("res://src/update/update_rules.gd")
const Boot := preload("res://src/boot/boot.gd")
const Version := preload("res://src/update/version.gd")

const PACK_MARK := "GDPC" ## derniers octets d'un programme Godot qui contient son pack

## Lancé dans un projet vide : on n'y voit que ce que le pack apporte.
const PROBE := """extends SceneTree
func _initialize() -> void:
	if ProjectSettings.load_resource_pack(OS.get_cmdline_user_args()[0]) \\
			and ResourceLoader.exists("res://src/main.tscn"):
		var version: GDScript = load("res://src/update/version.gd")
		if version != null:
			print("PACK=", version.get_script_constant_map().get("VERSION", ""))
	quit()
"""


func _initialize() -> void:
	var options := {}
	for arg in OS.get_cmdline_user_args():
		options[arg.get_slice("=", 0).trim_prefix("--")] = arg.substr(arg.find("=") + 1)
	quit(_new_key(options["new-key"]) if options.has("new-key") else _sign(options))


## La clé privée reste hors du dépôt, qui est public.
func _new_key(path: String) -> int:
	var root := ProjectSettings.globalize_path("res://").simplify_path() + "/"
	if not path.is_absolute_path() or FileAccess.file_exists(path) \
			or ProjectSettings.globalize_path(path).simplify_path().begins_with(root):
		printerr("ÉCHEC : donner un chemin complet, hors du dépôt, d'un fichier qui n'existe pas")
		return 1
	var key := Crypto.new().generate_rsa(3072)
	if key.save(path) != OK:
		return 1
	FileAccess.set_unix_permissions(path, FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_WRITE_OWNER)
	print("Clé publique, à recopier dans src/boot/boot.gd :\n" + key.save_to_string(true))
	return 0


func _sign(options: Dictionary) -> int:
	var key := CryptoKey.new()
	var part: PackedStringArray = String(options.get("package", "")).split(",")
	if key.load(options.get("key", "")) != OK or part.size() != 4 or not FileAccess.file_exists(part[1]):
		printerr("ÉCHEC : --key, --version, --out et --package sont nécessaires")
		return 1
	var packed: PackedStringArray = String(options.get("data", "")).split(",", false)
	if not packed.is_empty() and (packed.size() != 2 or not FileAccess.file_exists(packed[0])):
		printerr("ÉCHEC : --data=fichier.pck,https://…")
		return 1
	if options.version != Version.VERSION \
			or options.version != ProjectSettings.get_setting("application/config/version"):
		printerr("ÉCHEC : --version, project.godot et src/update/version.gd doivent concorder")
		return 1
	if not packed.is_empty() and pack_version(packed[0]) != options.version:
		printerr("ÉCHEC : le pack de --data ne contient pas le jeu à la version %s" % options.version)
		return 1
	if part[3].ends_with(".exe") and not embeds_game(part[1], part[3]):
		printerr("ÉCHEC : %s ne contient pas le jeu ; prendre le préréglage « Windows », en un seul fichier" % part[3])
		return 1
	var package := _describe(part[1], part[2])
	package["file"] = part[3]
	if not packed.is_empty():
		package["data"] = _describe(packed[0], packed[1])
		package.data["program"] = Boot.program_key()
	var raw := JSON.stringify({"version": options.version, "notes": options.get("notes", ""),
			"packages": {part[0]: package}}, "\t").to_utf8_buffer()
	var signature := Crypto.new().sign(HashingContext.HASH_SHA256, Feed.digest(raw), key)
	var read := Feed.read(raw, signature, key.save_to_string(true), "0.0.0", part[0])
	if read.is_empty() or (not packed.is_empty() and read.data.is_empty()) \
			or raw.size() > Rules.FEED_MAX:
		printerr("ÉCHEC : le jeu refuserait cette annonce (version, adresse https, taille ?)")
		return 1
	var path := String(options.out).path_join("annonce.json")
	FileAccess.open(path, FileAccess.WRITE).store_buffer(raw)
	FileAccess.open(path + Rules.SIGNATURE_SUFFIX, FileAccess.WRITE).store_buffer(signature)
	print("Écrit : %s et sa signature" % path)
	return 0


## La mise à jour ne remplace que ce fichier : le jeu doit être dedans, pas dans un .pck à côté.
static func embeds_game(archive: String, file: String) -> bool:
	var zip := ZIPReader.new()
	if zip.open(archive) != OK:
		return false
	var program := zip.read_file(file) if zip.file_exists(file) else PackedByteArray()
	zip.close()
	return program.slice(-PACK_MARK.length()).get_string_from_ascii() == PACK_MARK


## La version du jeu que contient un pack, "" si on ne l'y trouve pas.
static func pack_version(pack: String) -> String:
	if not pack.is_absolute_path():
		pack = ProjectSettings.globalize_path("res://").path_join(pack)
	var folder := OS.get_user_data_dir().path_join("sonde-%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(folder)
	var files := {"project.godot": "config_version=5\n", "probe.gd": PROBE}
	for name: String in files:
		var file := FileAccess.open(folder.path_join(name), FileAccess.WRITE)
		file.store_string(files[name])
		file.close()
	var output: Array = []
	OS.execute(OS.get_executable_path(),
			["--headless", "--path", folder, "-s", "probe.gd", "--", pack], output)
	for name in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(name))
	for sub in DirAccess.get_directories_at(folder): # « .godot », s'il a été créé
		for name in DirAccess.get_files_at(folder.path_join(sub)):
			DirAccess.remove_absolute(folder.path_join(sub).path_join(name))
		DirAccess.remove_absolute(folder.path_join(sub))
	DirAccess.remove_absolute(folder)
	for line in "".join(output).split("\n"):
		if line.begins_with("PACK="):
			return line.trim_prefix("PACK=").strip_edges()
	return ""


func _describe(path: String, url: String) -> Dictionary:
	var bytes := FileAccess.get_file_as_bytes(path)
	return {"url": url, "size": bytes.size(), "sha256": Feed.digest(bytes).hex_encode()}
