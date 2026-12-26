extends "res://src/net/room_client.gd"
## Le côté joueur d'un serveur de recherche : même lien et mêmes messages de partie qu'une
## salle d'hôte, plus les groupes et la recherche. Retient l'empreinte du serveur.

const FinderRules := preload("res://src/net/finder_rules.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const UpdateRules := preload("res://src/update/update_rules.gd")

var state := ""        ## "" (pas encore reçu), "home", "queued", "room", "starting"
var code := ""         ## code de mon groupe, "" seul
var leader := true
var friends: Array = []
var note := ""         ## dernier avertissement du serveur (texte)
var start_in_ms := 0   ## instant du départ au plus tard
var server_key := ""   ## « adresse:port »
var changed_print := false
var remember := true   ## écrire les empreintes (le jeu, pas un test)
var rejoin := ""       ## code du groupe à retrouver après un redémarrage (mise à jour)
var _rejoin_at := 0
var _rejoin_tries := 0


static func pins(path := FinderRules.PINS) -> Dictionary:
	return LocalFile.read(path, 4096)


static func forget(key: String, path := FinderRules.PINS) -> void:
	var known := pins(path)
	known.erase(key)
	LocalFile.write(path, known)


## Ouvre la liaison chiffrée ; null si l'adresse est invalide.
static func open(address: String, port: int, name: String, look: String,
		keep := true) -> RefCounted:
	var key := "%s:%d" % [address, port]
	var known: Variant = pins().get(key, "") if keep else ""
	var print := PackedByteArray()
	if typeof(known) == TYPE_STRING and known.length() == NetRules.PRINT_BYTES * 2 \
			and known.is_valid_hex_number():
		print = known.hex_decode()
	var link := EnetLink.new()
	if link.connect_invite({"address": address, "port": port, "print": print,
			"trust_first": print.is_empty(), "pinned": not print.is_empty()}) != OK:
		return null
	var client: RefCounted = load("res://src/net/finder_client.gd").new(link, name, look)
	client.server_key = key
	client.remember = keep
	return client


func update() -> void:
	super.update()
	_try_rejoin()
	if not lost or _link == null:
		return
	changed_print = _link.changed_print
	if changed_print:
		lost_why = "Refusé : ce serveur n'a plus la même identité qu'à votre dernière visite. " \
				+ "Vérifiez auprès de la personne qui l'héberge."
	elif lost_why != "":
		lost_why = "Serveur injoignable : éteint, port non ouvert ou pare-feu"


func _read(msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		return
	match kind:
		"note":
			var why: Variant = msg.get("why")
			if typeof(why) == TYPE_STRING and FinderRules.NOTES.has(why):
				note = FinderRules.NOTES[why]
				if rejoin != "" and why in ["no_group", "blocked", "group_full"]:
					if why == "no_group": # serveur plus ancien : au moins un groupe
						create_group()
					rejoin = ""
				lobby_changed.emit()
		"closed":
			lost = true
			lost_why = "Le serveur s'est arrêté"
		_:
			super._read(msg)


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
		note = ""
	state = seen
	code = group.left(FinderRules.CODE_LENGTH)
	leader = msg.get("leader") == true
	friends = mates
	fighters = clampi(count, 2, Rules.FIGHTERS)
	start_in_ms = Time.get_ticks_msec() + clampi(left, 0, 3600) * 1000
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
