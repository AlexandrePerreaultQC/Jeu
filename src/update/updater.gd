extends Node
## Cherche une version plus récente, la télécharge, la vérifie et remplace le jeu
## (docs/mise-a-jour.md). Rien ne se fait sans le oui du joueur, hors la recherche.

const Rules := preload("res://src/update/update_rules.gd")
const Feed := preload("res://src/update/update_feed.gd")

signal found(update: Dictionary)      ## une version signée et plus récente existe
signal finished(problem: String)      ## "" : prêt à redémarrer ; sinon la raison

const BROKEN := "Le fichier reçu n'est pas le bon : rien n'a été changé"
const UNREACHABLE := "Téléchargement impossible : réessayez plus tard"
const LOCKED := "Impossible de remplacer le jeu dans ce dossier : téléchargez-le depuis le site"

## Remplaçables par les tests.
var feed_url := Rules.FEED_URL
var public_key := Rules.PUBLIC_KEY
var program := OS.get_executable_path()
var version: String = ProjectSettings.get_setting("application/config/version", "0.0.0")
var system := OS.get_name()

var update := {}
var _package: HTTPRequest ## en cours


## Le jeu exporté seulement : ni l'éditeur, ni un test, ni sans adresse ou sans clé.
func usable() -> bool:
	return feed_url != "" and public_key != "" and not OS.has_feature("editor")


## Efface l'ancien programme, laissé par la mise à jour précédente.
func clean() -> void:
	for suffix: String in [Rules.OLD_SUFFIX, Rules.NEW_SUFFIX]:
		if FileAccess.file_exists(program + suffix):
			DirAccess.remove_absolute(program + suffix)


func look() -> void:
	var raw := await _get_bytes(feed_url, Rules.FEED_MAX)
	if raw.is_empty():
		return
	var signature := await _get_bytes(feed_url + Rules.SIGNATURE_SUFFIX, Rules.SIGNATURE_MAX)
	update = Feed.read(raw, signature, public_key, version, system)
	if not update.is_empty():
		found.emit(update)


## Télécharge et met en place « update ». finished() dit la suite.
func install() -> void:
	if update.is_empty() or _package != null:
		return
	var draft := program + Rules.NEW_SUFFIX
	var probe := FileAccess.open(draft, FileAccess.WRITE) # avant de tout télécharger
	if probe == null:
		finished.emit(LOCKED)
		return
	probe.close()
	_package = HTTPRequest.new()
	_package.max_redirects = Rules.REDIRECTS
	_package.body_size_limit = update.size
	_package.use_threads = true
	add_child(_package)
	var bytes := PackedByteArray()
	if _package.request(update.url) == OK:
		var answer: Array = await _package.request_completed
		if answer[0] == HTTPRequest.RESULT_SUCCESS and answer[1] == 200:
			bytes = answer[3]
	_package.queue_free()
	_package = null
	var problem := UNREACHABLE if bytes.is_empty() else _replace(bytes, draft)
	if problem != "" and FileAccess.file_exists(draft):
		DirAccess.remove_absolute(draft)
	finished.emit(problem)


## Part téléchargée, de 0 à 1.
func progress() -> float:
	return 0.0 if _package == null else clampf(float(_package.get_downloaded_bytes()) / update.size, 0.0, 1.0)


## Relance le jeu à jour ; à l'appelant de quitter ensuite.
func restart() -> void:
	OS.create_process(program, [])


## Le programme en marche se renomme, même sous Windows ; il ne s'efface qu'au lancement suivant.
func _replace(bytes: PackedByteArray, draft: String) -> String:
	if bytes.size() != update.size or Feed.digest(bytes).hex_encode() != update.sha256:
		return BROKEN
	var inside := _unpack(bytes, update.file)
	if inside.is_empty():
		return BROKEN
	var file := FileAccess.open(draft, FileAccess.WRITE)
	if file == null or not file.store_buffer(inside):
		return LOCKED
	file.close()
	if FileAccess.get_file_as_bytes(draft).size() != inside.size(): # disque plein
		return LOCKED
	var old := program + Rules.OLD_SUFFIX
	if FileAccess.file_exists(old):
		DirAccess.remove_absolute(old)
	if DirAccess.rename_absolute(program, old) != OK:
		return LOCKED
	if DirAccess.rename_absolute(draft, program) != OK:
		DirAccess.rename_absolute(old, program)
		return LOCKED
	return ""


## Le seul fichier voulu de l'archive : son nom n'y sert jamais de chemin d'écriture.
func _unpack(bytes: PackedByteArray, wanted: String) -> PackedByteArray:
	var path := program + Rules.NEW_SUFFIX # déjà à nous, réécrit ensuite
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null or not file.store_buffer(bytes):
		return PackedByteArray()
	file.close()
	var zip := ZIPReader.new()
	if zip.open(path) != OK:
		return PackedByteArray()
	var out := zip.read_file(wanted) if wanted in zip.get_files() else PackedByteArray()
	zip.close()
	return out


func _get_bytes(url: String, limit: int) -> PackedByteArray:
	var request := HTTPRequest.new()
	request.timeout = Rules.FEED_TIMEOUT
	request.max_redirects = Rules.REDIRECTS
	request.body_size_limit = limit
	add_child(request)
	var out := PackedByteArray()
	if request.request(url) == OK:
		var answer: Array = await request.request_completed
		if answer[0] == HTTPRequest.RESULT_SUCCESS and answer[1] == 200:
			out = answer[3]
	request.queue_free()
	return out
