extends "res://src/net/enet_host.gd"
## La salle d'attente du joueur qui héberge, puis la partie qu'elle lance, puis de nouveau
## la salle (docs/reseau.md). L'hôte est un membre comme les autres, relié sans réseau
## (LOCAL, voir local_link()) ; lui seul choisit le mode et lance la partie.
## poll() à chaque image ; quand « state » passe à STARTING, préparer un MatchServer avec
## humans() joueurs et appeler begin() ; puis tick() à 20/s tant que ready_to_tick().

const MatchServer := preload("res://src/net/match_server.gd")
const Rules := preload("res://src/game/rules.gd")
const Names := preload("res://src/net/names.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const LOCAL := 1 ## l'hôte (ENet ne donne jamais ce numéro à un client)

enum State { LOBBY, STARTING, LOADING, PLAYING }


## Le bout « client » de l'hôte : même forme que EnetLink.
class HostLink extends RefCounted:
	var failed := false
	var room: RefCounted
	var inbox: Array[Dictionary] = []

	func is_open() -> bool:
		return room != null

	func send(msg: Dictionary) -> void:
		if room != null:
			room._message(1, msg)

	func poll() -> Array[Dictionary]:
		if room != null:
			room._collect()
		var out := inbox
		inbox = []
		return out

	func close() -> void:
		room = null


var state := State.LOBBY
var mode := Rules.DEFAULT_MODE
var members: Array[Dictionary] = [] ## {peer, name, look, fighter, ready}
var crowned := 0                    ## pair du gagnant précédent (couronne), 0 sinon

var _local: HostLink
var _waiting := {}   ## pair -> instant de connexion, pas encore présenté
var _count := 0      ## joueurs annoncés au lancement
var _begun_at := 0
var _end_left := 0.0
var _noted := false  ## le gagnant de cette partie est retenu


func open(port := NetRules.DEFAULT_PORT) -> Error:
	return listen(port, NetRules.MAX_PLAYERS - 1)


func local_link() -> RefCounted:
	_local = HostLink.new()
	_local.room = self
	return _local


## Joueurs de la partie en préparation (au lancement), sinon membres de la salle.
func humans() -> int:
	return members.size() if state == State.LOBBY else _count


func member(peer: int) -> Dictionary:
	for m in members:
		if m.peer == peer:
			return m
	return {}


func _accept(id: int) -> void:
	_waiting[id] = _now


func poll(now := -1) -> void:
	super.poll(now)
	for id: int in _waiting.keys():
		if _now - _waiting[id] > NetRules.HELLO_MS:
			kick(id)


func _left(id: int) -> void:
	_waiting.erase(id)
	var m := member(id)
	if m.is_empty():
		return
	members.erase(m)
	_fighters.erase(id)
	if state == State.LOBBY:
		_announce()
	elif server != null and m.fighter > 0:
		server.sim.drop_human(m.fighter) # un bot prend sa place
		for other in members:
			_send(other.peer, {"k": "left", "id": m.fighter, "name": m.name})


func _message(from: int, msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		return
	if kind == "hello":
		_hello(from, msg)
		return
	var m := member(from)
	if m.is_empty():
		if _gates.has(from):
			_strike(from) # rien avant de se présenter
		return
	match kind:
		"mode":
			var wanted: Variant = msg.get("v")
			if from == LOCAL and state == State.LOBBY and typeof(wanted) == TYPE_STRING \
					and Rules.MODES.has(wanted):
				mode = wanted
				_announce()
		"start":
			if from == LOCAL:
				start()
		"ready":
			if state == State.LOADING:
				m.ready = true
		_:
			if (state == State.LOADING or state == State.PLAYING) and m.fighter > 0:
				server.receive(m.fighter, msg)


## Se présenter, ou changer de nom et de tenue dans la salle.
func _hello(from: int, msg: Dictionary) -> void:
	var version: Variant = msg.get("v")
	var look: Variant = msg.get("look", "")
	if typeof(version) != TYPE_INT or typeof(msg.get("name")) != TYPE_STRING \
			or typeof(look) != TYPE_STRING:
		if _gates.has(from):
			_strike(from)
		return
	var m := member(from)
	var taken := members.filter(func(o: Dictionary) -> bool: return o.peer != from) \
			.map(func(o: Dictionary) -> String: return o.name)
	if not m.is_empty():
		if state == State.LOBBY:
			var name := Names.clean(msg.name, taken)
			var code := Cosmetics.encode(Cosmetics.decode(look))
			if name != m.name or code != m.look:
				m.name = name
				m.look = code
				_announce()
		return
	if from != LOCAL and not _waiting.has(from):
		return # déjà refusé
	_waiting.erase(from)
	var why := ""
	if version != NetRules.PROTOCOL:
		why = "version"
	elif state != State.LOBBY:
		why = "running"
	elif members.size() >= NetRules.MAX_PLAYERS:
		why = "full"
	if why != "":
		_send(from, {"k": "refused", "why": why})
		_peer.get_peer(from).peer_disconnect_later() # après l'envoi
		return
	var added := {"peer": from, "name": Names.clean(msg.name, taken),
			"look": Cosmetics.encode(Cosmetics.decode(look)), "fighter": 0, "ready": false}
	if from == LOCAL:
		members.push_front(added)
	else:
		members.append(added)
	_announce()


## L'état de la salle, envoyé à chacun.
func _announce() -> void:
	var names: Array = members.map(func(m: Dictionary) -> String: return m.name)
	var looks: Array = members.map(func(m: Dictionary) -> String: return m.look)
	for k in members.size():
		_send(members[k].peer, {"k": "lobby", "names": names, "looks": looks, "you": k,
				"mode": mode})


func start() -> void:
	if state != State.LOBBY or members.is_empty():
		return
	for k in members.size():
		members[k].fighter = k + 1
		members[k].ready = false
	_count = members.size()
	state = State.STARTING


## La partie est prête (server.start a reçu humans() et le mode).
func begin(match_server: RefCounted, now := -1) -> void:
	if state != State.STARTING:
		return
	server = match_server
	_noted = false
	_end_left = NetRules.END_SECONDS
	_begun_at = now if now >= 0 else Time.get_ticks_msec()
	_fighters.clear()
	var names := {}
	var present := {}
	for m in members:
		present[m.fighter] = m
		names[m.fighter] = m.name
		if m.peer != LOCAL:
			_fighters[m.peer] = m.fighter
	for id in range(1, _count + 1):
		if not present.has(id): # parti pendant la préparation
			server.sim.drop_human(id)
	var winner := member(crowned)
	if not winner.is_empty():
		server.sim.crown.give(server.sim, [winner.fighter])
	state = State.LOADING
	# L'accueil d'abord : les noms suivent, sur le même canal fiable.
	_collect()
	flush()
	for m in members:
		_send(m.peer, {"k": "names", "all": names})


## Tous ont généré leur île, ou le délai est passé.
func ready_to_tick(now := -1) -> bool:
	if state == State.LOADING:
		var at := now if now >= 0 else Time.get_ticks_msec()
		if at - _begun_at >= NetRules.READY_MS \
				or members.all(func(m: Dictionary) -> bool: return m.ready):
			state = State.PLAYING
	return state == State.PLAYING


## Un tic de partie ; après la victoire, retour à la salle au bout d'un moment.
func tick() -> void:
	if not ready_to_tick():
		return
	server.tick()
	flush()
	if server.sim.winner_id != 0:
		if not _noted:
			_noted = true
			crowned = 0
			for m in members:
				if m.fighter == server.sim.winner_id:
					crowned = m.peer
		_end_left -= Rules.TICK
		if _end_left <= 0.0:
			finish()


## Fin de la partie (ou abandon par l'hôte) : tout le monde revient dans la salle.
func finish() -> void:
	if state == State.LOBBY:
		return
	flush()
	state = State.LOBBY
	server = null
	_fighters.clear()
	for m in members:
		m.fighter = 0
		m.ready = false
	_announce()


func _collect() -> void:
	if server == null or _local == null:
		return
	var m := member(LOCAL)
	if not m.is_empty() and m.fighter > 0:
		_local.inbox.append_array(server.take_messages(m.fighter))


func _send(peer: int, msg: Dictionary) -> void:
	if peer == LOCAL:
		if _local != null:
			_local.inbox.append(msg)
	elif _peer != null and _gates.has(peer):
		_put(peer, msg) # part au prochain poll() ou flush()


## L'hôte s'en va : chacun est prévenu avant la coupure.
func close() -> void:
	if _peer != null:
		for m in members:
			_send(m.peer, {"k": "closed"})
		for id: int in _gates.keys():
			_peer.get_peer(id).peer_disconnect_later()
		_peer.poll()
		_peer.host.flush()
	members.clear()
	_waiting.clear()
	_fighters.clear()
	server = null
	state = State.LOBBY
	if _local != null:
		_local.room = null
	super.close()
