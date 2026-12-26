extends Node
## Le démarreur (docs/mise-a-jour.md) : avant tout, monte le pack de données téléchargé, puis
## ouvre le jeu. Il fait partie du programme, qu'un pack ne remplace pas : AUCUN preload ici
## (un script chargé avant le montage resterait l'ancien), et changer ce fichier oblige à
## augmenter « application/config/program » dans project.godot.
## user://maj : <version>.pck, <version>.json (l'annonce), <version>.sig ; « essai » (pack dont
## le démarrage n'est pas confirmé), « mauvais » (dernier pack qui a échoué).

## Clé publique (PEM) de celui qui publie. Sans elle, aucune mise à jour n'est acceptée.
const PUBLIC_KEY := """-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEArL4gVu3rtoxRO53FC2xe
NaKxmQr4USFHe7HfKTZc2Fi90tZ3zfBF+IXc2KJ+68oxA4kskXY0sJTyjmpA3+ii
Bdr6Q7s6soCLgWHx9KYuVAdMf4OgYqI1eutezOIH7FHxtwHF/+Vh0e2pEtx1occP
JyV1YdnqAJKwNwapIt4RuU39Kv/nZXAQ3gI0xIqbeJ0jLf0rdMPKFFmtN3zItuvV
gFzJX6owLWAm9DEBctdIVJ6bTsSyLJsvhrX4O6HcbPc6+rAgEZO3gAT/vvM1vTxW
Hxv1X2dO8lCqt4D9qew0s578mrFSeRH4/KmNjcQ2HgIolXLNGcWiBUTo1wO/XM2/
1gqhsoGqpfSq5quhOTfJInz1lG4PpKzAMxUCh/4BnBBY0X/cSqrSVWRy/Y/Rrw7D
wqwTLjyIqMGiStm27UcDdPR9F9h8VeI7vyGlKhKaagXEjTb4dqJskeZ+HzAMZz7Y
rBxBGeXA+hi7nDCj6Purwk4wUoUQ7/X/KpBh12fAz+rVAgMBAAE=
-----END PUBLIC KEY-----
"""
const GAME := "res://src/main.tscn"
const FOLDER := "user://maj"
const TRIAL := "essai"
const BAD := "mauvais"
const FEED_MAX := 8192
const SIGNATURE_MAX := 1024


func _ready() -> void:
	if not OS.has_feature("editor"): # dans le projet, les fichiers du dépôt priment
		mount(FOLDER, PUBLIC_KEY, ProjectSettings.get_setting("application/config/version", ""),
				program_key())
	get_tree().change_scene_to_file.call_deferred(GAME)


## Ce qu'un pack exige du programme : la version de Godot et la génération du programme.
static func program_key() -> String:
	var engine := Engine.get_version_info()
	return "%d.%d.%d/%d" % [engine.major, engine.minor, engine.patch,
			ProjectSettings.get_setting("application/config/program", 1)]


## Monte le meilleur pack vérifié, s'il y en a un. Rend sa version, "" pour la version de base.
## serveur : n'efface rien (l'autre processus lit peut-être son pack) et n'écarte que la
## version qui a échoué, pas les plus anciennes (voir pick).
static func mount(folder: String, public_key: String, base: String, key: String,
		server := false) -> String:
	if FileAccess.file_exists(folder.path_join(TRIAL)): # le démarrage précédent a échoué
		var failed := _text(folder.path_join(TRIAL))
		if newer(failed, bad(folder)) or bad(folder) == "":
			_write(folder.path_join(BAD), failed)
		DirAccess.remove_absolute(folder.path_join(TRIAL))
	var version := pick(folder, public_key, base, key, server)
	if not server:
		_clean(folder, version)
	if version == "":
		return ""
	_write(folder.path_join(TRIAL), version) # effacé par confirm(), une fois le jeu affiché
	if ProjectSettings.load_resource_pack(folder.path_join(version + ".pck"), true):
		return version
	confirm(folder)
	return ""


## La version la plus récente dont l'annonce est signée et le pack intact ; jamais plus
## ancienne que le programme, ni qu'un pack qui a échoué.
static func pick(folder: String, public_key: String, base: String, key: String,
		only_bad := false) -> String:
	var best := ""
	var failed := bad(folder)
	var floor_version := base if only_bad or failed == "" or newer(base, failed) else failed
	for name in _files(folder):
		var version := name.trim_suffix(".json")
		if name.ends_with(".json") and newer(version, floor_version) and version != failed \
				and (best == "" or newer(version, best)) \
				and _whole(folder, version, public_key, key):
			best = version
	return best


## Le jeu a démarré : le pack est bon.
static func confirm(folder := FOLDER) -> void:
	if FileAccess.file_exists(folder.path_join(TRIAL)):
		DirAccess.remove_absolute(folder.path_join(TRIAL))


static func bad(folder := FOLDER) -> String:
	return _text(folder.path_join(BAD))


## Range un pack vérifié ; l'annonce en dernier, pour qu'une coupure ne laisse rien de montable.
static func store(folder: String, version: String, pack: PackedByteArray, feed: PackedByteArray,
		signature: PackedByteArray) -> bool:
	DirAccess.make_dir_recursive_absolute(folder)
	for part: Array in [[".pck", pack], [".sig", signature], [".json", feed]]:
		var path := folder.path_join(version + part[0])
		var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
		if file == null or not file.store_buffer(part[1]):
			return false
		file.close()
		if FileAccess.get_file_as_bytes(path + ".tmp").size() != part[1].size() \
				or DirAccess.rename_absolute(path + ".tmp", path) != OK:
			return false
	return true


static func signed(raw: PackedByteArray, signature: PackedByteArray, public_key: String) -> bool:
	if public_key == "" or signature.is_empty() or signature.size() > SIGNATURE_MAX:
		return false
	var key := CryptoKey.new()
	if key.load_from_string(public_key, true) != OK:
		return false
	return Crypto.new().verify(HashingContext.HASH_SHA256, digest(raw), signature, key)


static func digest(bytes: PackedByteArray) -> PackedByteArray:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(bytes)
	return context.finish()


## « 0.10.0 » est plus récente que « 0.9.3 » ; une version mal écrite ne l'est jamais.
static func newer(version: String, current: String) -> bool:
	var a := _numbers(version)
	var b := _numbers(current)
	return not a.is_empty() and not b.is_empty() and a > b


static func _numbers(version: String) -> Array:
	var parts := version.split(".")
	if parts.size() != 3:
		return []
	var out: Array = []
	for part in parts:
		if not part.is_valid_int() or part.length() > 6 or part.to_int() < 0:
			return []
		out.append(part.to_int())
	return out


## Tout est revérifié à chaque démarrage : signature, version, programme, taille, empreinte.
static func _whole(folder: String, version: String, public_key: String, key: String) -> bool:
	var path := folder.path_join(version)
	var raw := _bytes(path + ".json", FEED_MAX)
	if raw.is_empty() or not signed(raw, _bytes(path + ".sig", SIGNATURE_MAX), public_key):
		return false
	var feed: Variant = JSON.parse_string(raw.get_string_from_utf8())
	if typeof(feed) != TYPE_DICTIONARY or feed.get("version") != version \
			or typeof(feed.get("packages")) != TYPE_DICTIONARY:
		return false
	for package: Variant in feed.packages.values():
		var data: Variant = package.get("data") if typeof(package) == TYPE_DICTIONARY else null
		if typeof(data) != TYPE_DICTIONARY or data.get("program") != key \
				or typeof(data.get("size")) != TYPE_FLOAT or typeof(data.get("sha256")) != TYPE_STRING:
			continue
		var file := FileAccess.open(path + ".pck", FileAccess.READ)
		if file != null and file.get_length() == int(data.size) \
				and FileAccess.get_sha256(path + ".pck") == (data.sha256 as String).to_lower():
			return true
	return false


## Ne reste que le pack monté.
static func _clean(folder: String, keep: String) -> void:
	for name in _files(folder):
		if name != BAD and (keep == "" or not name.begins_with(keep + ".") or name.ends_with(".tmp")):
			DirAccess.remove_absolute(folder.path_join(name))


## Sans le dossier (premier lancement), rien, et pas d'erreur au journal.
static func _files(folder: String) -> PackedStringArray:
	return DirAccess.get_files_at(folder) if DirAccess.dir_exists_absolute(folder) \
			else PackedStringArray()


static func _bytes(path: String, limit: int) -> PackedByteArray:
	var file := FileAccess.open(path, FileAccess.READ)
	return PackedByteArray() if file == null or file.get_length() > limit \
			else file.get_buffer(file.get_length())


static func _text(path: String) -> String:
	return _bytes(path, 32).get_string_from_utf8()


static func _write(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(text)
