extends Node
## Cherche une version plus récente, la télécharge, la vérifie et remplace le jeu
## (docs/mise-a-jour.md). Deux sortes : les données seules (un pack rangé sous user://, monté
## par le démarreur au prochain lancement), prises d'office ; le programme entier, quand Godot
## ou le programme change, seulement avec le oui du joueur.

const Rules := preload("res://src/update/update_rules.gd")
const Feed := preload("res://src/update/update_feed.gd")
const Boot := preload("res://src/boot/boot.gd")
const Version := preload("res://src/update/version.gd")

signal found(update: Dictionary)      ## une version signée et plus récente existe
signal finished(problem: String)      ## "" : prêt à redémarrer ; sinon la raison

const BROKEN := "Le fichier reçu n'est pas le bon : rien n'a été changé"
const UNREACHABLE := "Téléchargement impossible : réessayez plus tard"
const UNWRITABLE := "Impossible d'enregistrer la mise à jour (disque plein ?)"
const LOCKED := "Impossible de remplacer le jeu dans ce dossier : téléchargez-le depuis le site"
const RESTORED := "La nouvelle version n'a pas démarré : l'ancienne a été remise"
const STUCK := "La nouvelle version n'a pas démarré : reprenez le jeu depuis le site"

## Remplaçables par les tests.
var feed_url := Rules.FEED_URL
var public_key := Rules.PUBLIC_KEY
var program := OS.get_executable_path()
var version: String = Version.VERSION
var store := Boot.FOLDER
var program_key := Boot.program_key()
var system := OS.get_name()
var stall_timeout := Rules.STALL_TIMEOUT
var other_systems: Array[String] = [] ## paquets de repli dont le pack convient aussi (serveur)

var update := {}
var ready_data := false ## un pack est rangé : il n'y a plus qu'à redémarrer
var _replaced := false     ## le programme sur le disque n'est plus celui qui tourne
var _feed := PackedByteArray()
var _signature := PackedByteArray()
var _looking := false
var _package: HTTPRequest ## en cours
var _keeping := false     ## le pack reçu se vérifie et se range dans un autre fil


## Le jeu exporté seulement : ni l'éditeur, ni un test, ni sans adresse ou sans clé.
func usable() -> bool:
	return feed_url != "" and public_key != "" and not OS.has_feature("editor")


## Efface l'ancien programme, laissé par la mise à jour précédente.
func clean() -> void:
	for suffix: String in [Rules.OLD_SUFFIX, Rules.NEW_SUFFIX]:
		if FileAccess.file_exists(program + suffix):
			DirAccess.remove_absolute(program + suffix)


## Cherche maintenant, puis de temps en temps tant que le jeu tourne.
func watch() -> void:
	var timer := Timer.new()
	timer.wait_time = Rules.CHECK_EVERY
	timer.autostart = true
	timer.timeout.connect(look)
	add_child(timer)
	look()


func look() -> void:
	if _looking or busy() or ready_data:
		return
	_looking = true
	var raw := await _get_bytes(feed_url, Rules.FEED_MAX)
	var signature := PackedByteArray()
	if not raw.is_empty():
		signature = await _get_bytes(feed_url + Rules.SIGNATURE_SUFFIX, Rules.SIGNATURE_MAX)
	_looking = false
	if raw.is_empty() or busy():
		return
	# Un pack qui a fait échouer le démarrage n'est pas repris.
	var bad := Boot.bad(store)
	var floor_version := bad if Feed.newer(bad, version) else version
	var next := Feed.read(raw, signature, public_key, floor_version, system)
	for other in other_systems:
		if next.is_empty():
			next = Feed.read(raw, signature, public_key, floor_version, other)
	if next.is_empty():
		return
	var known: bool = update.get("version") == next.version
	update = next
	_feed = raw
	_signature = signature
	if data_only() or not known: # le programme entier n'est proposé qu'une fois
		found.emit(update)


## La mise à jour trouvée tient dans un pack que ce programme peut monter.
func data_only() -> bool:
	return not update.is_empty() and not update.get("data", {}).is_empty() \
			and update.data.program == program_key


func busy() -> bool:
	return _package != null or _keeping


## Télécharge et met en place « update ». finished() dit la suite.
func install() -> void:
	if update.is_empty() or busy() or ready_data:
		return
	var data := data_only()
	var target: Dictionary = update.data if data else update
	var draft := program + Rules.NEW_SUFFIX
	if not data:
		var probe := FileAccess.open(draft, FileAccess.WRITE) # avant de tout télécharger
		if probe == null:
			finished.emit(LOCKED)
			return
		probe.close()
	_package = HTTPRequest.new()
	_package.max_redirects = Rules.REDIRECTS
	_package.body_size_limit = target.size
	_package.use_threads = true
	add_child(_package)
	var bytes := PackedByteArray()
	var answer: Array = []
	_package.request_completed.connect(func(result: int, code: int, _headers: PackedStringArray,
			body: PackedByteArray) -> void: answer.append_array([result, code, body]))
	if _package.request(target.url) == OK:
		# Pas de durée totale (gros fichier, petite liaison), mais plus rien reçu : abandon.
		var got := -1
		var moved := Time.get_ticks_msec()
		while answer.is_empty() and Time.get_ticks_msec() - moved < stall_timeout * 1000.0:
			await get_tree().process_frame
			if _package.get_downloaded_bytes() != got:
				got = _package.get_downloaded_bytes()
				moved = Time.get_ticks_msec()
		if answer.is_empty():
			_package.cancel_request()
		elif answer[0] == HTTPRequest.RESULT_SUCCESS and answer[1] == 200:
			bytes = answer[2]
	_package.queue_free()
	_package = null
	var problem := UNREACHABLE
	if not bytes.is_empty():
		if data:
			problem = await _keep(bytes)
		else:
			problem = _replace(bytes, draft)
	if problem != "" and not data and FileAccess.file_exists(draft):
		DirAccess.remove_absolute(draft)
	ready_data = data and problem == ""
	finished.emit(problem)


## Part téléchargée, de 0 à 1.
func progress() -> float:
	if _package == null:
		return 1.0 if _keeping else 0.0
	var target: Dictionary = update.data if data_only() else update
	return clampf(float(_package.get_downloaded_bytes()) / target.size, 0.0, 1.0)


## Relance le jeu à jour. "" : à l'appelant de quitter ; sinon la raison de rester. Un programme
## neuf qui ne démarre pas (bloqué par un antivirus, abîmé) rend sa place à l'ancien. L'attente
## bloque exprès : ce processus ne doit rien relire dans un fichier qui n'est plus le sien.
func restart() -> String:
	var pid := OS.create_process(program, [])
	if not _replaced or _started(pid):
		return ""
	_replaced = false
	return RESTORED if _restore() else STUCK


## Encore là après LAUNCH_WATCH, ou déjà refermé normalement par le joueur.
func _started(pid: int) -> bool:
	if pid <= 0:
		return false
	var until := Time.get_ticks_msec() + int(Rules.LAUNCH_WATCH * 1000.0)
	while Time.get_ticks_msec() < until:
		if not OS.is_process_running(pid):
			return OS.get_process_exit_code(pid) == 0
		OS.delay_msec(50)
	return true


func _restore() -> bool:
	var old := program + Rules.OLD_SUFFIX
	if not FileAccess.file_exists(old):
		return false
	var failed := program + Rules.NEW_SUFFIX # effacé tout de suite, ou par clean()
	if FileAccess.file_exists(program) and DirAccess.rename_absolute(program, failed) != OK:
		return false
	if DirAccess.rename_absolute(old, program) != OK:
		if FileAccess.file_exists(failed): # jamais sans aucun programme à ce nom
			DirAccess.rename_absolute(failed, program)
		return false
	if FileAccess.file_exists(failed):
		DirAccess.remove_absolute(failed)
	return true


## Range le pack sous user:// ; rien à côté du programme n'est touché. Empreinte et écriture
## (des dizaines de Mo) dans un autre fil : ni la partie ni le serveur ne figent.
func _keep(bytes: PackedByteArray) -> String:
	_keeping = true
	var out: Array[String] = [UNWRITABLE]
	var job := _verify_and_store.bind(out, bytes, int(update.data.size), str(update.data.sha256),
			store, str(update.version), _feed, _signature)
	var task := WorkerThreadPool.add_task(job)
	while not WorkerThreadPool.is_task_completed(task):
		await get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(task)
	_keeping = false
	return out[0]


## Dans le fil : ne touche à rien du nœud. out[0] reçoit la suite, comme finished().
static func _verify_and_store(out: Array[String], bytes: PackedByteArray, size: int,
		sha256: String, folder: String, wanted: String, feed: PackedByteArray,
		signature: PackedByteArray) -> void:
	if bytes.size() != size or Feed.digest(bytes).hex_encode() != sha256:
		out[0] = BROKEN
	elif Boot.store(folder, wanted, bytes, feed, signature):
		out[0] = ""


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
	_replaced = true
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
