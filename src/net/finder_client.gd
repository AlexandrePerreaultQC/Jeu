extends "res://src/net/room_client.gd"
## Le côté joueur d'un serveur de recherche : même lien et mêmes messages de partie qu'une
## salle d'hôte, plus les groupes et la recherche. Retient l'empreinte du serveur.

const FinderRules := preload("res://src/net/finder_rules.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const UpdateRules := preload("res://src/update/update_rules.gd")
const NetLog := preload("res://src/net/net_log.gd")
const ServerList := preload("res://src/net/server_list.gd")

## Phrases d'échec montrées à l'écran : chacune dit quoi faire.
const CHANGED_SINCE_VISIT := "Refusé : ce serveur n'a plus la même identité qu'à votre " \
		+ "dernière visite. Vérifiez auprès de la personne qui l'héberge."
const WRONG_PRINT := "Ce serveur n'a pas la bonne identité : mettez le jeu à jour, sinon " \
		+ "prévenez la personne qui l'héberge"
const UNREACHABLE := "Serveur injoignable : vérifiez votre Internet et demandez à la " \
		+ "personne qui l'héberge s'il est allumé"
const CUT_OFF := "Connexion perdue : vérifiez votre Internet, puis réessayez"
const STOPPED := "Le serveur s'est arrêté : réessayez dans quelques minutes"

static var _opened_links := 0

var state := ""        ## "" (pas encore reçu), "home", "queued", "room", "starting"
var code := ""         ## code de mon groupe, "" seul
var friends: Array = [] ## numéros de mon groupe, moi compris, le chef d'abord
var leader := true
var note := ""         ## dernier avertissement du serveur (texte)
var start_in_ms := 0   ## instant du départ au plus tard
var server_key := ""   ## « adresse:port »
var server_name := ""  ## nom montré au joueur, "" inconnu
var _expected := PackedByteArray() ## empreinte annoncée par la liste des serveurs
var changed_print := false
var _shipped := PackedByteArray() ## empreinte livrée avec le jeu (serveur privé)
var _shut := false ## le serveur a annoncé son arrêt
var remember := true   ## écrire les empreintes (le jeu, pas un test)
var rejoin := ""       ## code du groupe à retrouver après un redémarrage (mise à jour)
var _rejoin_at := 0
var _rejoin_tries := 0
var _address := ""  ## "" : liaison donnée toute faite (tests), pas d'autre paire à essayer
var _ports: Array[int] = []
var _port_index := 0
var _attempt := 0
var _give_up_at := 0 ## sans réponse à cet instant : essayer l'autre paire
var _move := false
var _search_again := ""
var log_id := 0     ## numéro de cette liaison dans le journal
var _logged := {}   ## ce qui est déjà écrit pour la liaison en cours
var _lines := 0     ## lignes déjà écrites au journal


static func pins(path := FinderRules.PINS) -> Dictionary:
	return LocalFile.read(path, 4096)


static func forget(key: String, path := FinderRules.PINS) -> void:
	var known := pins(path)
	known.erase(key)
	LocalFile.write(path, known)


## Ouvre la liaison chiffrée ; null si l'adresse est invalide.
static func open(address: String, port: int, name: String, look: String,
		keep := true, expected := PackedByteArray()) -> RefCounted:
	var key := "%s:%d" % [address, port]
	var shipped := ServerList.shipped_print(address, port)
	var print := shipped
	if print.is_empty() and keep:
		print = _pinned(key)
	if print.is_empty(): # première connexion : épinglée par la liste, si elle en dit une
		print = expected
	var link := _dial(address, port, print)
	if link == null:
		NetLog.failure(NetLog.BAD_ADDRESS)
		return null
	var client: RefCounted = load("res://src/net/finder_client.gd").new(link, name, look)
	client.server_key = key
	_opened_links += 1
	client.log_id = _opened_links
	NetLog.step(NetLog.DIAL % [client.log_id, port,
			NetLog.FIRST if print.is_empty() else NetLog.KNOWN])
	client.remember = keep
	client._expected = expected
	client._shipped = shipped
	client._address = address
	client._ports.assign([port, port + NetRules.PAIR_OFFSET] if port + NetRules.PAIR_OFFSET
			< 65535 else [port])
	client._give_up_at = Time.get_ticks_msec() + FinderRules.FALLBACK_MS[0]
	return client


static func _pinned(key: String) -> PackedByteArray:
	var known: Variant = pins().get(key, "")
	if typeof(known) == TYPE_STRING and known.length() == NetRules.PRINT_BYTES * 2 \
			and known.is_valid_hex_number():
		return known.hex_decode()
	return PackedByteArray()


## Empreinte connue exigée ; sans empreinte, le premier certificat est accepté.
static func _dial(address: String, port: int, print: PackedByteArray) -> RefCounted:
	var link := EnetLink.new()
	if link.connect_invite({"address": address, "port": port, "print": print,
			"trust_first": print.is_empty(), "pinned": not print.is_empty()}) != OK:
		return null
	return link


## Passe à l'autre paire du même serveur : même identité exigée.
func _switch() -> bool:
	var print := _shipped
	if print.is_empty() and remember:
		print = _pinned(server_key)
	if print.is_empty():
		print = _expected
	var seen: Variant = _link.get("seen_print")
	if print.is_empty() and typeof(seen) == TYPE_PACKED_BYTE_ARRAY:
		print = seen
	var next := (_port_index + 1) % _ports.size()
	var link := _dial(_address, _ports[next], print)
	if link == null:
		return false
	var why: Variant = _link.get("why")
	_step(NetLog.OTHER_PAIR % [log_id, why, _ports[next]])
	_logged.clear()
	_link.close()
	_link = link
	_port_index = next
	_greeted = false
	_shut = false
	state = ""
	code = ""
	lost = false
	lost_why = ""
	return true


## Sans réponse, ou renvoyé par un serveur qui cède sa place.
func _follow_pair() -> void:
	if _move:
		_move = false
		if _ports.size() > 1:
			_attempt = 0
			_give_up_at = Time.get_ticks_msec() + FinderRules.FALLBACK_MS[0]
			_switch()
		return
	if state != "" or refused != "" or _ports.size() < 2 or _link.get("changed_print") == true \
			or _attempt >= FinderRules.FALLBACK_MS.size():
		return
	if lost or Time.get_ticks_msec() >= _give_up_at:
		_attempt += 1
		if _attempt < FinderRules.FALLBACK_MS.size():
			_give_up_at = Time.get_ticks_msec() + FinderRules.FALLBACK_MS[_attempt]
		_switch()


func about_to_start() -> bool:
	return state == "starting"


func update() -> void:
	super.update()
	if _link != null and _address != "":
		_follow_pair()
	_try_search()
	_try_rejoin()
	_log_progress()
	if not lost or _link == null:
		return
	changed_print = _link.changed_print
	_log_loss()
	if changed_print:
		lost_why = CHANGED_SINCE_VISIT if can_forget() else WRONG_PRINT
	elif _shut:
		lost_why = STOPPED
	else: # un motif du lien : jamais joint ; aucun : coupé après la connexion
		lost_why = UNREACHABLE if _link.why != "" else CUT_OFF


## « Oublier l'ancienne identité » n'aide que si l'empreinte exigée était celle retenue ici.
func can_forget() -> bool:
	return _shipped.is_empty() and pins().has(server_key)


## Le serveur peut répéter n'importe quel message : lignes bornées par liaison.
func _step(text: String) -> void:
	if _lines < FinderRules.LINK_LOG_LINES:
		_lines += 1
		NetLog.step(text)


func _failure(text: String) -> void:
	if _lines < FinderRules.LINK_LOG_LINES + FinderRules.LINK_LOG_FAILURES:
		_lines += 1
		NetLog.failure(text)


func _known_state() -> String:
	return state if state in FinderRules.LINK_STATES else "?" if state != "" else ""


func _once(key: String) -> bool:
	if _logged.has(key):
		return false
	_logged[key] = true
	return true


func _log_progress() -> void:
	if _link == null:
		return
	var seen: Variant = _link.get("seen_print")
	if typeof(seen) == TYPE_PACKED_BYTE_ARRAY and not seen.is_empty() and _once("certificate"):
		_step(NetLog.CERTIFICATE % log_id)
	var tries: Variant = _link.get("retries")
	if typeof(tries) == TYPE_INT and tries > 0 and _once("retry %d" % tries):
		_step(NetLog.RETRY % [log_id, tries])
	if _greeted and _once("hello"):
		_step(NetLog.HELLO % [log_id, NetRules.PROTOCOL])


## Avant que « lost_why » ne devienne la phrase de l'écran : la raison exacte du lien.
func _log_loss() -> void:
	if not _once("lost"):
		return
	if changed_print:
		_failure(NetLog.CHANGED % log_id)
	elif lost_why == "":
		_failure(NetLog.CUT % [log_id, _known_state()])
	else:
		_failure(NetLog.NEVER % [log_id, lost_why])


func close() -> void:
	if _link != null:
		_step(NetLog.CLOSED % [log_id, _known_state()])
	super.close()


func _read(msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		return
	match kind:
		"moved":
			var version: Variant = msg.get("v")
			_step(NetLog.MOVED % [log_id, version if typeof(version) == TYPE_INT else -1])
			if typeof(version) != TYPE_INT or version != NetRules.PROTOCOL:
				refused = "version" # la nouvelle version du serveur : mettre le jeu à jour
				return
			_search_again = mode if state == "queued" and code == "" else ""
			rejoin = code if code != "" else rejoin
			_rejoin_at = 0
			_rejoin_tries = 0
			_move = true
		"note":
			var why: Variant = msg.get("why")
			if typeof(why) == TYPE_STRING and FinderRules.NOTES.has(why):
				_step(NetLog.NOTE % [log_id, why])
				note = FinderRules.NOTES[why]
				if rejoin != "" and why in ["no_group", "blocked", "group_full"]:
					if why == "no_group": # serveur plus ancien : au moins un groupe
						create_group()
					rejoin = ""
				lobby_changed.emit()
		"closed":
			_failure(NetLog.SHUTDOWN % log_id)
			_once("lost")
			lost = true
			_shut = true
			lost_why = STOPPED
		"refused":
			super._read(msg)
			_failure(NetLog.REFUSED % [log_id, refused, NetRules.PROTOCOL])
		"welcome":
			_step(NetLog.GAME % log_id)
			super._read(msg)
		_:
			super._read(msg)


## À l'accueil, tout mon groupe ; une fois le mode choisi, le bloc du groupe qui sera dans mon
## équipe (finder_server.gd coupe un groupe trop grand dans cet ordre).
func team_ids() -> Array:
	return friends if state == "home" else _block(friends)


func _read_lobby(msg: Dictionary) -> void:
	var names: Variant = msg.get("names")
	var looks: Variant = msg.get("looks")
	var ids: Variant = msg.get("ids")
	var you: Variant = msg.get("you")
	var wanted: Variant = msg.get("mode")
	var seen: Variant = msg.get("state")
	var group: Variant = msg.get("code")
	var mates: Variant = msg.get("friends")
	var count: Variant = msg.get("fighters")
	var left: Variant = msg.get("left")
	if typeof(names) != TYPE_ARRAY or typeof(looks) != TYPE_ARRAY or typeof(ids) != TYPE_ARRAY \
			or names.size() != looks.size() or names.size() != ids.size() \
			or names.size() > Rules.FIGHTERS or typeof(you) != TYPE_INT \
			or typeof(wanted) != TYPE_STRING or not Rules.MODES.has(wanted) \
			or typeof(seen) != TYPE_STRING or typeof(group) != TYPE_STRING \
			or typeof(mates) != TYPE_ARRAY or typeof(count) != TYPE_INT or typeof(left) != TYPE_INT \
			or not ids.all(func(id: Variant) -> bool: return typeof(id) == TYPE_INT):
		return
	if state == "": # première réponse : la liaison chiffrée est bonne, retenir le serveur
		_keep_print()
	players.clear()
	for k in names.size():
		players.append({"id": ids[k], "name": Names.clean(names[k]),
				"look": Cosmetics.encode(Cosmetics.decode(looks[k]))})
	me = you
	mode = wanted
	if state != seen:
		_step(NetLog.STATE % [log_id, seen if seen in FinderRules.LINK_STATES else "?"])
		note = ""
	state = seen
	code = group.left(FinderRules.CODE_LENGTH)
	leader = msg.get("leader") == true
	friends = mates
	fighters = clampi(count, 2, Rules.FIGHTERS)
	start_in_ms = Time.get_ticks_msec() + clampi(left, 0, 3600) * 1000
	isle = Isle.clean(msg.get("isle"))
	in_match = false
	_pending.clear()
	lobby_changed.emit()


func _keep_print() -> void:
	var print: Variant = _link.get("seen_print") if _link != null else null
	if not remember or typeof(print) != TYPE_PACKED_BYTE_ARRAY or print.is_empty():
		return
	var known := pins()
	known[server_key] = print.hex_encode()
	while known.size() > FinderRules.PINS_KEPT:
		known.erase(known.keys()[0])
	LocalFile.write(FinderRules.PINS, known)


## Joueur seul renvoyé pendant qu'il attendait une place : sa recherche repart.
func _try_search() -> void:
	if _search_again != "" and state == "home":
		var wanted := _search_again
		_search_again = ""
		search(wanted)


## Redemande l'ancien groupe ; le serveur le recrée s'il a disparu avec ses membres. Tant
## que les amis finissent leur partie (« group_busy »), on réessaie.
func _try_rejoin() -> void:
	if rejoin == "" or state != "home":
		return
	if code != "" or _rejoin_tries >= UpdateRules.REJOIN_TRIES: # retrouvé, ou un autre choisi
		rejoin = ""
	elif Time.get_ticks_msec() >= _rejoin_at:
		_rejoin_at = Time.get_ticks_msec() + UpdateRules.REJOIN_EVERY_MS
		_rejoin_tries += 1
		send({"k": "join", "code": rejoin, "back": true})


func search(wanted: String) -> void:
	note = ""
	send({"k": "search", "mode": wanted})


func cancel() -> void:
	send({"k": "cancel"})


func create_group() -> void:
	note = ""
	send({"k": "group"})


func join_group(typed: String) -> void:
	note = ""
	send({"k": "join", "code": typed.strip_edges().to_upper().left(16)})


## Éliminé : quitter la partie pour l'accueil de recherche, groupe gardé.
func go_home() -> void:
	note = ""
	send({"k": "home"})


func leave_group() -> void:
	send({"k": "leave"})
