extends RefCounted
## Liste des serveurs officiels (docs/serveur.md) : {"format": 1, "serveurs": [{"nom",
## "adresse", "port", "empreinte" facultative}]}. Des données seulement, lues avec méfiance :
## un fichier dont un champ est mauvais est refusé en entier. Lue sur le site du jeu, sinon
## la dernière lecture réussie, sinon la copie livrée avec le jeu.

const FinderRules := preload("res://src/net/finder_rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const UpdateRules := preload("res://src/update/update_rules.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")

## Port du serveur cherché sur ce PC (les tests en choisissent un autre).
static var local_port := NetRules.DEFAULT_PORT
## Liste privée (serveur_prive.json) ; "" (éditeur, tests) : aucune, comme url().
static var private_path := "" if OS.has_feature("editor") else FinderRules.LIST_PRIVATE


## Où elle est publiée ; "" (éditeur, tests) : ne rien lire sur Internet.
static func url() -> String:
	if UpdateRules.FEED_URL == "" or OS.has_feature("editor"):
		return ""
	return UpdateRules.FEED_URL.get_base_dir().path_join(FinderRules.LIST_FILE)


## {"ok": bool, "entries": [{name, address, port, print}]}
static func parse(raw: PackedByteArray) -> Dictionary:
	var bad := {"ok": false, "entries": []}
	if raw.is_empty() or raw.size() > FinderRules.LIST_MAX_BYTES or raw.has(0):
		return bad
	var json := JSON.new()
	if json.parse(raw.get_string_from_utf8()) != OK or typeof(json.data) != TYPE_DICTIONARY:
		return bad
	var format: Variant = json.data.get("format")
	var servers: Variant = json.data.get("serveurs")
	if typeof(format) != TYPE_FLOAT or format != float(FinderRules.LIST_FORMAT) \
			or typeof(servers) != TYPE_ARRAY or servers.size() > FinderRules.LIST_MAX_SERVERS:
		return bad
	var named := RegEx.create_from_string(FinderRules.LIST_NAME)
	var addressed := RegEx.create_from_string(FinderRules.LIST_ADDRESS)
	var printed := RegEx.create_from_string(FinderRules.LIST_PRINT)
	var entries: Array[Dictionary] = []
	for item: Variant in servers:
		if typeof(item) != TYPE_DICTIONARY:
			return bad
		var name: Variant = item.get("nom")
		var address: Variant = item.get("adresse")
		var port: Variant = item.get("port")
		var print: Variant = item.get("empreinte", "")
		if typeof(name) != TYPE_STRING or named.search(name) == null \
				or typeof(address) != TYPE_STRING \
				or (address != "" and addressed.search(address) == null) \
				or typeof(port) != TYPE_FLOAT or port != floorf(port) or port < 1.0 or port > 65534.0 \
				or typeof(print) != TYPE_STRING or (print != "" and printed.search(print) == null):
			return bad
		entries.append({"name": name, "address": address, "port": int(port),
				"print": (print as String).hex_decode()})
	return {"ok": true, "entries": entries}


static func _file(path: String) -> PackedByteArray:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > FinderRules.LIST_MAX_BYTES:
		return PackedByteArray()
	return file.get_buffer(file.get_length())


## Les serveurs de la liste privée, [] sans elle. Leur adresse ne doit apparaître à aucun
## écran, journal ni message.
static func private_entries() -> Array:
	return parse(_file(private_path)).entries.filter(
			func(e: Dictionary) -> bool: return e.address != "")


## Vrai si cette saisie (« hôte » ou « hôte:port ») désigne un serveur privé.
static func is_private(text: String) -> bool:
	var typed := LobbyScreen.parse_address(text)
	return not typed.is_empty() and private_entries().any(func(e: Dictionary) -> bool:
		return (e.address as String).nocasecmp_to(typed[0]) == 0)


## L'empreinte livrée avec le jeu pour ce serveur privé (ses deux ports), vide sinon. Elle
## l'emporte sur celle retenue d'une visite passée à la même adresse.
static func shipped_print(address: String, port: int) -> PackedByteArray:
	for e: Dictionary in private_entries():
		if (e.address as String).nocasecmp_to(address) == 0 and not (e.print as PackedByteArray) \
				.is_empty() and port in [e.port, e.port + NetRules.PAIR_OFFSET]:
			return e.print
	return PackedByteArray()


## Sans réseau : les serveurs privés, puis le cache, sinon la copie livrée.
static func stored(cache := FinderRules.LIST_CACHE) -> Array:
	var read := parse(_file(cache))
	return private_entries() + (read.entries if read.ok
			else parse(_file(FinderRules.LIST_EMBEDDED)).entries)


## Lecture HTTPS, sans redirection ; « from » vide ou autre que https : sans réseau.
## « host » porte la requête (un nœud dans l'arbre). Une bonne lecture remplit le cache.
static func fetch(host: Node, from: String, cache := FinderRules.LIST_CACHE) -> Array:
	if not from.begins_with("https://"):
		return stored(cache)
	var request := HTTPRequest.new()
	request.timeout = FinderRules.LIST_TIMEOUT
	request.max_redirects = 0
	request.body_size_limit = FinderRules.LIST_MAX_BYTES
	host.add_child(request)
	var raw := PackedByteArray()
	if request.request(from) == OK:
		var answer: Array = await request.request_completed
		if answer[0] == HTTPRequest.RESULT_SUCCESS and answer[1] == 200:
			raw = answer[3]
	request.queue_free()
	return keep(raw, cache)


## Ce qui a été reçu : gardé s'il est bon, sinon le repli.
static func keep(raw: PackedByteArray, cache := FinderRules.LIST_CACHE) -> Array:
	var read := parse(raw)
	if not read.ok:
		return stored(cache)
	var file := FileAccess.open(cache, FileAccess.WRITE)
	if file != null:
		file.store_buffer(raw) # le reçu seulement : rien de privé dans le cache
	return private_entries() + read.entries


## L'entrée de cette adresse dans la liste gardée ({} : aucune).
static func entry_at(address: String, port: int, entries: Array = stored()) -> Dictionary:
	if address == FinderRules.LOCAL_ADDRESS:
		return {"name": FinderRules.LOCAL_NAME}
	for entry: Dictionary in entries:
		if entry.address == address and entry.port == port:
			return entry
	return {}


## Les serveurs à essayer, le préféré d'abord : ce PC, l'adresse saisie (« custom »), le
## serveur choisi la dernière fois (« choice »), puis le reste de la liste.
static func candidates(entries: Array, custom := "", choice := "") -> Array[Dictionary]:
	var out: Array[Dictionary] = [{"name": FinderRules.LOCAL_NAME,
			"address": FinderRules.LOCAL_ADDRESS, "port": local_port,
			"print": PackedByteArray(), "local": true}]
	var listed := entries.filter(func(e: Dictionary) -> bool: return e.address != "")
	var chosen := listed.filter(func(e: Dictionary) -> bool: return e.name == choice)
	var wanted: Array = chosen.duplicate() # un choix explicite passe avant le fichier du jeu
	var typed := LobbyScreen.parse_address(custom)
	if not typed.is_empty():
		var known := entry_at(typed[0], typed[1], listed)
		wanted.append(known if known.has("address") else {"name": FinderRules.CUSTOM_NAME,
				"address": typed[0], "port": typed[1], "print": PackedByteArray()})
	for entry: Dictionary in wanted + listed:
		if not out.any(func(o: Dictionary) -> bool:
				return o.address == entry.address and o.port == entry.port):
			out.append(entry.merged({"local": false}))
	return out
