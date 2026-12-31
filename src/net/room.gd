extends "res://src/net/enet_host.gd"
## La salle d'attente du joueur qui héberge, puis la partie qu'elle lance, puis de nouveau
## la salle (docs/reseau.md). L'hôte est un membre comme les autres, relié sans réseau
## (LOCAL, voir local_link()) ; lui seul choisit le mode et lance la partie.
## poll() à chaque image ; quand « state » passe à STARTING, préparer un MatchServer avec
## humans() joueurs et appeler begin() ; puis tick() à 20/s tant que ready_to_tick().
## « thread.threaded » (le jeu seulement) : les tics se calculent sur un autre cœur ; attendre
## alors que busy() soit faux avant le tic suivant.

const Isle := preload("res://src/net/isle.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Names := preload("res://src/net/names.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const ServerThread := preload("res://src/net/server_thread.gd")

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
var fighters := Rules.FIGHTERS ## combattants réglés par l'hôte, pour l'affichage de la salle
## {id, peer, name, look, fighter, ready, wanted : profil demandé [nom, tenue], changed_at}
var members: Array[Dictionary] = []
var isle := {}                      ## l'île de la prochaine partie (isle.gd), annoncée à tous
var crowned: Array[int] = []        ## pairs de l'équipe gagnante précédente (couronne)
var secret := ""                    ## secret du code d'invitation ; "" : entrée libre
var max_waiting := NetRules.MAX_WAITING

var thread := ServerThread.new()    ## tout accès à « server » en cours de partie passe par lui

var _local: HostLink
var _rng := RandomNumberGenerator.new()
var _waiting := {}   ## pair -> instant de connexion, pas encore présenté
var _count := 0      ## joueurs annoncés au lancement
var _begun_at := 0
var _end_left := 0.0
var _noted := false  ## le gagnant de cette partie est retenu
var _last_id := 0    ## numéro du dernier membre entré (jamais réutilisé)
var _dirty := false  ## la salle a changé depuis la dernière annonce
var _announced_at := -NetRules.ANNOUNCE_MS
var _bad := {}       ## adresse -> {count, until} : mauvais secrets
var _expelled := {}  ## adresses expulsées, jusqu'à la fermeture de la salle


## invite : {secret, identity} pour une salle chiffrée et fermée par un code.
func open(port := NetRules.DEFAULT_PORT, invite := {}) -> Error:
	secret = invite.get("secret", "")
	_expelled.clear()
	_rng.randomize()
	return listen(port, NetRules.MAX_PLAYERS - 1, NetRules.SPARE, invite.get("identity", {}))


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
	if _waiting.size() >= max_waiting:
		kick(_waiting.keys()[0]) # le plus ancien : un vrai joueur se présente tout de suite
	_waiting[id] = _now


func _blocked(address: String) -> bool:
	var seen: Dictionary = _bad.get(address, {})
	return not seen.is_empty() and seen.count >= NetRules.BAD_CODES and _now < seen.until


## Le secret du code, comparé sans indice de durée ; les échecs sont comptés par adresse.
func _right_secret(from: int, key: Variant) -> bool:
	var address: String = _gates[from].address
	if _blocked(address):
		return false # réessayer ne prolonge pas le blocage
	if typeof(key) == TYPE_STRING and Secure.same(secret, key):
		return true
	var seen: Dictionary = _bad.get(address, {"count": 0, "until": 0})
	if _now >= seen.until:
		seen.count = 0
	seen.count += 1
	seen.until = _now + NetRules.BLOCK_MS
	_bad[address] = seen
	return false


func poll(now := -1) -> void:
	busy() # un tic fini part tout de suite
	super.poll(now)
	for id: int in _waiting.keys():
		if _now - _waiting[id] > NetRules.HELLO_MS:
			kick(id)
	if state == State.LOBBY:
		_apply_profiles()
		if _dirty and _now - _announced_at >= NetRules.ANNOUNCE_MS:
			_send_lobby()


func _excuse_stall(seconds: float) -> void:
	thread.later(server.sim.excuse_stall.bind(seconds))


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
		thread.later(server.sim.drop_human.bind(m.fighter)) # un bot prend sa place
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
		"kick":
			if from == LOCAL and typeof(msg.get("id")) == TYPE_INT:
				expel(msg.id)
		"start":
			if from == LOCAL:
				start()
		"ready":
			if state == State.LOADING:
				m.ready = true
		_:
			if (state == State.LOADING or state == State.PLAYING) and m.fighter > 0:
				# L'hôte réutilise ses messages ; ceux du réseau sont déjà à nous.
				thread.later(server.receive.bind(m.fighter,
						msg.duplicate(true) if from == LOCAL and thread.threaded else msg))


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
	if not m.is_empty():
		if state == State.LOBBY:
			m.wanted = [msg.name, look] # appliqué par poll(), pas trop souvent
		return
	if from != LOCAL and not _waiting.has(from):
		return # déjà refusé
	_waiting.erase(from)
	var why := ""
	# Le secret d'abord : sans lui, on n'apprend rien de la salle.
	if from != LOCAL and secret != "" and not _right_secret(from, msg.get("key")):
		why = "blocked" if _blocked(_gates[from].address) else "code"
	elif from != LOCAL and _expelled.has(_gates[from].address):
		why = "kicked" # ceux de cette adresse déjà dans la salle y restent
	elif version != NetRules.PROTOCOL:
		why = "version"
	elif state != State.LOBBY:
		why = "running"
	elif members.size() >= NetRules.MAX_PLAYERS:
		why = "full"
	if why != "":
		_send(from, {"k": "refused", "why": why})
		_peer.get_peer(from).peer_disconnect_later() # après l'envoi
		return
	_last_id += 1
	var added := {"id": _last_id, "peer": from, "name": Names.clean(msg.name, _names_but(from)),
			"look": Cosmetics.encode(Cosmetics.allowed(Cosmetics.decode(look))), "fighter": 0, "ready": false,
			"wanted": [], "changed_at": -NetRules.PROFILE_MS}
	if from == LOCAL:
		members.push_front(added)
	else:
		members.append(added)
	_announce()


## Les noms des autres membres.
func _names_but(peer: int) -> Array:
	return members.filter(func(o: Dictionary) -> bool: return o.peer != peer) \
			.map(func(o: Dictionary) -> String: return o.name)


## Les changements de nom ou de tenue demandés ; le dernier attend son tour.
func _apply_profiles(now_all := false) -> void:
	for m in members:
		if m.wanted.is_empty() or (not now_all and _now - m.changed_at < NetRules.PROFILE_MS):
			continue
		var name := Names.clean(m.wanted[0], _names_but(m.peer))
		var code := Cosmetics.encode(Cosmetics.allowed(Cosmetics.decode(m.wanted[1])))
		m.wanted = []
		if name != m.name or code != m.look:
			m.name = name
			m.look = code
			m.changed_at = _now
			_announce()


## L'hôte retire un joueur de la salle (numéro « id » de l'annonce).
func expel(id: int) -> void:
	if state != State.LOBBY:
		return
	for m in members:
		if m.id == id and m.peer != LOCAL:
			var peer: int = m.peer
			var address: String = _gates[peer].address
			if not (address.begins_with("127.") or address.ends_with("::1")): # la machine de l'hôte
				_expelled[address] = true
			_send(peer, {"k": "refused", "why": "kicked"})
			_left(peer)
			_peer.get_peer(peer).peer_disconnect_later() # après l'envoi
			return


## La salle a changé : annoncée au prochain poll(), avec les autres changements.
func _announce() -> void:
	_dirty = true


## L'état de la salle, envoyé à chacun.
func _send_lobby() -> void:
	_dirty = false
	_announced_at = _now
	var ids: Array = members.map(func(m: Dictionary) -> int: return m.id)
	var names: Array = members.map(func(m: Dictionary) -> String: return m.name)
	var looks: Array = members.map(func(m: Dictionary) -> String: return m.look)
	for k in members.size():
		_send(members[k].peer, {"k": "lobby", "ids": ids, "names": names, "looks": looks,
				"you": k, "mode": mode, "fighters": fighters, "isle": isle})


## L'hôte a changé le nombre de joueurs : la salle l'annonce.
func set_fighters(count: int) -> void:
	if count != fighters:
		fighters = count
		_announce()


## L'île de la prochaine partie est choisie : chacun peut la générer pendant l'attente.
func set_isle(next: Dictionary) -> void:
	if next != isle:
		isle = next
		_announce()


func start() -> void:
	if state != State.LOBBY or members.is_empty():
		return
	_apply_profiles(true)
	if _dirty:
		_send_lobby() # avant l'accueil : après lui, l'invité croirait la partie finie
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
	for step: Array in NetRules.HOSTED_SNAPSHOTS:
		if _count - 1 <= int(step[0]):
			server.snapshot_ticks = step[1]
			break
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
	_give_crowns()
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


## « count » tics de partie, à la suite ; après la victoire, retour à la salle au bout d'un moment.
func tick(count := 1) -> void:
	thread.settle() # le tic précédent a pu finir la partie
	if not ready_to_tick():
		return
	thread.run(_compute.bind(server, count), _after_tick.bind(count))


func _compute(game: RefCounted, count: int) -> void:
	for k in count:
		game.tick()


## Le tic lancé est-il encore en calcul ?
func busy() -> bool:
	return thread.busy()


func _after_tick(count: int) -> void:
	flush()
	if server.sim.winner_id != 0:
		if not _noted:
			_noted = true
			_note_winners()
		_end_left -= Rules.TICK * count
		if _end_left <= 0.0:
			finish()


## Les joueurs de l'équipe gagnante sont couronnés, même tombés avant la fin ; pas leurs
## alliés bots.
func _note_winners() -> void:
	var team: Array = server.sim.members(server.sim.winner_team)
	var ids := team.map(func(f: RefCounted) -> int: return f.id)
	crowned.clear()
	for m in members:
		if m.fighter in ids:
			crowned.append(m.peer)


## Les gagnants encore là.
func _give_crowns() -> void:
	var ids := []
	for m in members:
		if m.peer in crowned:
			ids.append(m.fighter)
	if not ids.is_empty():
		server.sim.crown.give(server.sim, ids)


## Fin de la partie (ou abandon par l'hôte) : tout le monde revient dans la salle.
func finish() -> void:
	thread.settle()
	if state == State.LOBBY:
		return
	flush()
	state = State.LOBBY
	server = null
	_fighters.clear()
	for m in members:
		m.fighter = 0
		m.ready = false
	if not isle.is_empty(): # une autre île à chaque partie
		isle = {"seed": _rng.randi_range(1, Isle.LAST_SEED), "size": isle.size}
	_send_lobby() # tout de suite : l'hôte peut relancer dans la foulée


func _collect() -> void:
	if server == null or _local == null or busy():
		return
	var m := member(LOCAL)
	if not m.is_empty() and m.fighter > 0:
		for msg: Dictionary in server.take_messages(m.fighter):
			# Les autres messages deviennent des octets ; ceux-ci seraient partagés avec le calcul.
			_local.inbox.append(msg.duplicate(true) if thread.threaded else msg)


func _send(peer: int, msg: Dictionary) -> void:
	if peer == LOCAL:
		if _local != null:
			_local.inbox.append(msg)
	elif _peer != null and _gates.has(peer):
		_put(peer, msg) # part au prochain poll() ou flush()


## L'hôte s'en va : chacun est prévenu avant la coupure.
func close() -> void:
	thread.settle()
	if _peer != null:
		for m in members:
			_send(m.peer, {"k": "closed"})
		for id: int in _gates.keys():
			_peer.get_peer(id).peer_disconnect_later()
		_peer.host.flush()
	members.clear()
	_waiting.clear()
	_fighters.clear()
	server = null
	state = State.LOBBY
	# Chacun doit avoir reçu « fermé » avant que la liaison chiffrée soit détruite : sinon
	# l'invité ne voit qu'une coupure.
	var until := Time.get_ticks_msec() + NetRules.CLOSE_MS
	while _peer != null and not _gates.is_empty() and Time.get_ticks_msec() < until:
		_peer.poll()
		OS.delay_msec(10)
	if _local != null:
		_local.room = null
	super.close()
