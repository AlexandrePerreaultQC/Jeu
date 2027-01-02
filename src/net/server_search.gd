extends Node
## Essaie en même temps les serveurs connus (server_list.gd), par de vraies liaisons : le
## premier qui répond dans l'ordre de préférence est gardé, les autres fermés. Aucun écran.

const FinderClient := preload("res://src/net/finder_client.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const ServerList := preload("res://src/net/server_list.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const NetLog := preload("res://src/net/net_log.gd")

const NONE := "Aucun serveur ne répond : vérifiez votre Internet et demandez à la personne " \
		+ "qui l'héberge s'il est allumé"

signal changed ## un serveur a répondu, ou abandonné

var candidates: Array[Dictionary] = []
var clients: Array = [] ## par candidat : FinderClient, ou null une fois abandonné
var _why := ""          ## première raison donnée par un serveur qui refuse
var _changed_key := ""  ## serveur dont l'identité a changé
var _name := ""
var _look := ""
var _keep := false
var _started := false
var _closed := false
var _began := 0
var _first := 0         ## instant de la première réponse
var _seen := ""


## La lecture de la liste (« url », "" : sans réseau), puis les essais.
func start(player_name: String, look: String, keep: bool, url: String,
		custom := "", choice := "") -> void:
	_name = player_name
	_look = look
	_keep = keep
	var entries: Array = await ServerList.fetch(self, url)
	if not _closed:
		try(ServerList.candidates(entries, custom, choice))


func try(list: Array[Dictionary]) -> void:
	candidates = list
	NetLog.step(NetLog.SEARCH % list.size())
	for c in candidates:
		clients.append(FinderClient.open(c.address, c.port, _name, _look,
				_keep and not c.local, c.print))
		if clients.back() != null:
			clients.back().server_name = c.name
	_began = Time.get_ticks_msec()
	_started = true


func available() -> Array[int]:
	var out: Array[int] = []
	for k in clients.size():
		if clients[k] != null and clients[k].state != "" and not clients[k].over():
			out.append(k)
	return out


## Le mieux classé des serveurs ouverts, -1 tant qu'un mieux classé peut encore répondre.
func winner() -> int:
	var open := available()
	if open.is_empty():
		return -1
	var waiting := range(open[0]).any(func(k: int) -> bool: return clients[k] != null)
	return -1 if waiting and Time.get_ticks_msec() - _first < FinderRules.PROBE_GRACE_MS \
			else open[0]


func done() -> bool:
	var open := available()
	return _started and range(clients.size()).all(func(k: int) -> bool:
		return clients[k] == null or k in open)


## Pourquoi aucun n'est ouvert.
func reason() -> String:
	return _why if _why != "" else NONE


func changed_key() -> String:
	return _changed_key


## Le client du serveur « index », les autres fermés. Autre nom : liaison refaite.
func take(index: int, player_name := "") -> FinderClient:
	var made: FinderClient = clients[index]
	clients[index] = null
	if player_name != "" and player_name != _name:
		var c := candidates[index]
		made.close()
		made = FinderClient.open(c.address, c.port, player_name, _look,
				_keep and not c.local, c.print)
		if made != null:
			made.server_name = c.name
	close()
	return made


func close() -> void:
	_closed = true
	for k in clients.size():
		_drop(k)


func _drop(k: int) -> void:
	if clients[k] != null:
		clients[k].close()
		clients[k] = null


func _process(_delta: float) -> void:
	if not _started or _closed:
		return
	var late := Time.get_ticks_msec() - _began > FinderRules.PROBE_MS
	for k in clients.size():
		var client: FinderClient = clients[k]
		if client == null:
			continue
		client.update()
		if client.over():
			if _why == "" and client.changed_print:
				# « oublier » n'aide que si l'empreinte exigée était la nôtre, pas la liste
				var pinned: bool = client.can_forget()
				_why = client.lost_why if pinned else FinderClient.WRONG_PRINT
				_changed_key = client.server_key if pinned else ""
			elif _why == "" and NetRules.REFUSALS.has(client.refused):
				_why = NetRules.REFUSALS[client.refused]
			_drop(k)
		elif late and client.state == "":
			NetLog.failure(NetLog.SILENT % client.log_id)
			_drop(k)
	var open := available()
	if _first == 0 and not open.is_empty():
		_first = Time.get_ticks_msec()
	var now := "%s %s %d" % [open, done(), winner()]
	if now != _seen:
		_seen = now
		if done() and open.is_empty():
			NetLog.failure(NetLog.NO_SERVER % reason())
		changed.emit()


func _exit_tree() -> void:
	close()
