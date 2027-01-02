extends "res://src/net/enet_host.gd"
## Serveur de recherche de partie (docs/serveur.md) : joueurs, groupes, salles et parties,
## sans fin. Personne n'y a de pouvoir d'hôte. poll() à chaque image, puis tick_matches().

const Isle := preload("res://src/net/isle.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const FinderMatch := preload("res://src/net/finder_match.gd")
const FinderNames := preload("res://src/net/finder_names.gd")
const Names := preload("res://src/net/names.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")

enum State { WAITING, PREPARING, LOADING, PLAYING }

var log_line := func(text: String) -> void: print(text)
var max_rooms := FinderRules.MAX_ROOMS
var bots_after := FinderRules.BOTS_AFTER_S
var start_after := FinderRules.START_AFTER_S
var settings := MatchSettings.defaults() ## réglages de toutes les parties
var played := 0      ## parties terminées
var idle_match := FinderRules.IDLE_MATCH_S
var max_players := FinderRules.MAX_PLAYERS
var match_script: GDScript = FinderMatch ## remplacé par le test de charge (mesures)
var beach_choice := false ## chacun choisit sa plage avant la partie (finder_main.gd)

var successor := 0   ## protocole de la nouvelle version qui a pris la relève, 0 sinon
var clients := {}    ## pair -> {name, look, group, room, searching, mode, dirty, sent_at, ...}
var groups := {}     ## code -> {code, peers: Array, mode}
var rooms: Array[Dictionary] = [] ## {mode, state, peers, bots, teams: voir pack(), ...}

var _waiting := {}   ## pair -> instant de connexion, pas encore présenté
var _connects := {}  ## adresse -> {count, until}
var _buckets := {}   ## adresse -> {tokens, at}
var _bad := {}       ## adresse -> {count, until}
var _rng := RandomNumberGenerator.new()
var _thread: Thread
var _preparing := {} ## la salle en préparation dans le fil
var _digging := {}   ## l'île (isle.gd, et « data ») que le fil génère d'avance
var _spare := {}     ## île prête d'une salle vidée avant de jouer : la prochaine salle la prend
var _ticked_at := 0
var _purged_at := 0
var _serial := 0       ## numéro d'un joueur dans le journal
var _why := {}         ## pair -> motif d'une coupure décidée ici
var _arrived := 0      ## pair passé par _accept (sinon refusé avant : trop de liaisons)
var _log_tokens := FinderRules.LOG_BURST
var _log_at := Time.get_ticks_msec()
var _log_skipped := 0
var _log_shares := {} ## adresse -> {tokens, at} : avis, refus, groupes, salles


func open(port: int, identity: Dictionary) -> Error:
	_rng.seed = Crypto.new().generate_random_bytes(8).decode_s64(0)
	_ticked_at = Time.get_ticks_msec()
	bind_ip = FinderRules.BIND_IP
	return listen(port, max_players + NetRules.MAX_WAITING, NetRules.SPARE, identity)


## La clé et le certificat du serveur, gardés dans « folder » : créés au premier lancement.
static func identity(folder: String) -> Dictionary:
	var key_path := folder.path_join("serveur.key")
	var cert_path := folder.path_join("serveur.crt")
	var key := CryptoKey.new()
	var cert := X509Certificate.new()
	if FileAccess.file_exists(key_path) or FileAccess.file_exists(cert_path):
		if key.load(key_path) != OK or cert.load(cert_path) != OK:
			return {} # ne jamais écraser une identité que les joueurs ont retenue
	else:
		var made := Secure.identity()
		key = made.key
		cert = made.cert
		if key.save(key_path) != OK or cert.save(cert_path) != OK:
			return {}
		if OS.get_name() != "Windows":
			FileAccess.set_unix_permissions(key_path, FileAccess.UNIX_READ_OWNER
					| FileAccess.UNIX_WRITE_OWNER)
	var pem := cert.save_to_string().to_utf8_buffer()
	return {"key": key, "cert": cert, "pem": pem, "print": Secure.fingerprint(pem)}


## Numéro d'un nom dans les listes : au hasard, il ne dit rien de qui le porte.
func _new_id() -> int:
	return 1 + (Crypto.new().generate_random_bytes(4).decode_u32(0) >> 1)


# --- Journal (docs/serveur.md) : jamais d'adresse ni de code de groupe ----------

static func stamped(text: String) -> String:
	return "%s %s" % [Time.get_datetime_string_from_system(false, true), text]


## Une ligne horodatée, au débit borné : un inconnu ne doit pas remplir le disque.
func say(text: String) -> void:
	var at := Time.get_ticks_msec()
	_log_tokens = minf(_log_tokens + (at - _log_at) / 1000.0 * FinderRules.LOG_RATE,
			FinderRules.LOG_BURST)
	_log_at = at
	if _log_tokens < 1.0:
		_log_skipped += 1
		return
	_log_tokens -= 1.0
	if _log_skipped > 0:
		log_line.call(stamped("%d ligne(s) du journal omise(s) (débit)" % _log_skipped))
		_log_skipped = 0
	log_line.call(stamped(text))


## Les lignes qu'un joueur peut répéter à volonté : chaque adresse a son propre débit, pour
## qu'elle ne prive pas le journal des autres lignes.
func say_for(address: String, text: String) -> void:
	var at := Time.get_ticks_msec()
	var share: Dictionary = _log_shares.get(address,
			{"tokens": FinderRules.LOG_ADDRESS_BURST, "at": at})
	share.tokens = minf(share.tokens + (at - share.at) / 1000.0 * FinderRules.LOG_ADDRESS_RATE,
			FinderRules.LOG_ADDRESS_BURST)
	share.at = at
	_log_shares[address] = share
	if share.tokens < 1.0:
		_log_skipped += 1
		return
	share.tokens -= 1.0
	say(text)


func _say_of(peer: int, text: String) -> void:
	say_for(clients[peer].address, text)


## Un pseudo qui ressemble à une adresse ou contient un code de groupe n'est pas écrit.
func _safe(name: Variant) -> String:
	var clean := Names.clean(name)
	var hidden := RegEx.create_from_string("\\d{1,3}(\\.\\d{1,3}){3}").search(clean) != null \
			or groups.keys().any(func(c: String) -> bool: return clean.to_upper().contains(c))
	return "(pseudo masqué)" if hidden else clean


func _who(peer: int) -> String:
	return "#%d « %s »" % [clients[peer].nr, _safe(clients[peer].name)]


## Où en est un joueur qui s'en va ; en partie, son silence aide à reconnaître une coupure.
func _where(peer: int) -> String:
	var client: Dictionary = clients[peer]
	var room: Variant = client.room
	if room == null:
		return "en recherche, en file" if client.searching else "à l'accueil"
	if room.state == State.WAITING:
		return "en recherche, en salle"
	if room.state != State.PLAYING:
		return "partie en préparation"
	if _can_leave(peer):
		return "en partie, éliminé"
	var quiet: int = (_now - maxi(client.heard_at, room.since)) / 1000
	if quiet < FinderRules.LOG_QUIET_S:
		return "en partie"
	return "en partie, muet depuis %d s : coupure probable" % quiet


# --- Relève par une nouvelle version -------------------------------------------

## La nouvelle version écoute sur l'autre paire de ports : plus aucune salle ne s'ouvre ici,
## qui n'est pas en partie ou en salle y est renvoyé. 0 : reprendre (elle s'est arrêtée).
func retire(protocol: int) -> void:
	successor = protocol


## Plus personne : ce serveur peut s'éteindre.
func drained() -> bool:
	return clients.is_empty() and rooms.is_empty() and _thread == null


func _move(peer: int) -> void:
	_put(peer, {"k": "moved", "v": successor})
	_peer.get_peer(peer).peer_disconnect_later()


# --- Connexions ---------------------------------------------------------------

func _on_connected(id: int) -> void:
	_arrived = 0
	var address := _peer.get_peer(id).get_remote_address() if id >= 2 else ""
	super._on_connected(id)
	if id >= 2 and _arrived != id:
		say_for(address, "Refus : trop de liaisons ouvertes depuis une même adresse")


func kick(id: int) -> void:
	if not _why.has(id):
		_why[id] = "messages hors règles"
	super.kick(id)
	_why.erase(id)


func _accept(id: int) -> void:
	_arrived = id
	var address: String = _gates[id].address
	var seen: Dictionary = _connects.get(address, {"count": 0, "until": 0})
	if _now >= seen.until:
		seen.count = 0
		seen.until = _now + 60000
	seen.count += 1
	_connects[address] = seen
	if seen.count > FinderRules.CONNECTS_PER_MINUTE * _share():
		say_for(address, "Refus : trop de connexions par minute depuis une même adresse")
		kick(id)
		return
	if _waiting.size() >= NetRules.MAX_WAITING:
		_why[_waiting.keys()[0]] = "trop de connexions pas encore présentées"
		kick(_waiting.keys()[0])
	_waiting[id] = _now


## Part des quotas d'une adresse : 1, davantage si « per_address » a été relevé.
func _share() -> float:
	return maxf(float(per_address) / NetRules.PER_ADDRESS, 1.0)


func _allow(id: int) -> bool:
	var address: String = _gates[id].address
	var share := _share()
	var bucket: Dictionary = _buckets.get(address,
			{"tokens": FinderRules.ADDRESS_BURST * share, "at": _now})
	bucket.tokens = minf(bucket.tokens + maxf(_now - bucket.at, 0) / 1000.0
			* FinderRules.ADDRESS_RATE * share, FinderRules.ADDRESS_BURST * share)
	bucket.at = _now
	_buckets[address] = bucket
	if not super._allow(id):
		return false
	if bucket.tokens < 1.0:
		return false
	bucket.tokens -= 1.0
	return true


func _left(id: int) -> void:
	if _waiting.erase(id):
		say("Parti sans être entré : %s" % _why.get(id, "liaison fermée avant la présentation"))
	if not clients.has(id):
		return
	var client: Dictionary = clients[id]
	var who := _who(id)
	var where := _where(id)
	var how := "liaison fermée (voulue ou coupure)"
	if _why.has(id):
		how = "coupé par le serveur : %s" % _why[id]
	elif client.get("moved", false):
		how = "passé à la nouvelle version"
	_leave_room(id)
	_leave_group(id)
	clients.erase(id)
	say("Départ %s : %s ; %s ; après %d s ; connectés : %d" % [who, where, how,
			(_now - client.since) / 1000, clients.size()])


func _message(from: int, msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	if typeof(kind) != TYPE_STRING:
		_strike(from)
		return
	if kind == "hello":
		_hello(from, msg)
		return
	if not clients.has(from):
		_strike(from)
		return
	var client: Dictionary = clients[from]
	client.heard_at = _now
	if client.get("moved", false):
		return
	match kind:
		"search":
			var mode: Variant = msg.get("mode")
			if typeof(mode) == TYPE_STRING and Rules.MODES.get(mode, {}).get("finder", false):
				_search(from, mode)
		"cancel":
			_cancel(from)
		"group":
			_create_group(from)
		"join":
			var code: Variant = msg.get("code")
			if typeof(code) == TYPE_STRING:
				_join_group(from, (code as String).strip_edges().to_upper(), msg.get("back") == true)
		"leave":
			if client.room == null or client.room.state == State.WAITING:
				_leave_room(from)
				_leave_group(from)
				client.dirty = true
		"home": # éliminé : retour à la recherche sans attendre la fin, groupe gardé
			if _can_leave(from):
				_leave_room(from)
				client.active_at = _now
		"ready":
			var room: Variant = client.room
			if room != null and room.state == State.LOADING:
				client.ready = true
		_:
			var room: Variant = client.room
			if room != null and client.fighter > 0 \
					and (room.state == State.LOADING or room.state == State.PLAYING):
				_note_activity(client, msg)
				room.game.receive(client.fighter, msg)


## Retient la dernière fois qu'un joueur a agi (une liaison ouverte ne suffit pas).
func _note_activity(client: Dictionary, msg: Dictionary) -> void:
	var kind: Variant = msg.get("k")
	var acted: bool = typeof(kind) == TYPE_STRING and kind == "act"
	if typeof(kind) == TYPE_STRING and kind == "move":
		var dir: Variant = msg.get("dir")
		var pos: Variant = msg.get("pos")
		acted = (typeof(dir) == TYPE_VECTOR3 and dir != Vector3.ZERO) \
				or msg.get("attack") == true or msg.get("block") == true
		if typeof(pos) == TYPE_VECTOR3 and pos.distance_to(client.get("acted_pos", pos)) > 1.0:
			acted = true
		if typeof(pos) == TYPE_VECTOR3 and (acted or not client.has("acted_pos")):
			client.acted_pos = pos
		# Guetter compte aussi : tourner la visée, s'accroupir ou se relever.
		var aim: Variant = msg.get("aim")
		if typeof(aim) == TYPE_VECTOR3:
			var turned: bool = aim.angle_to(client.get("acted_aim", aim)) > FinderRules.IDLE_AIM_RAD
			if turned or not client.has("acted_aim"):
				client.acted_aim = aim
			acted = acted or turned
		var crouch: Variant = msg.get("crouch")
		if typeof(crouch) == TYPE_BOOL:
			acted = acted or crouch != client.get("acted_crouch", false)
			client.acted_crouch = crouch
	if acted:
		client.acted_at = _now


func _hello(from: int, msg: Dictionary) -> void:
	var version: Variant = msg.get("v")
	var name: Variant = msg.get("name")
	var look: Variant = msg.get("look", "")
	if typeof(version) != TYPE_INT or typeof(name) != TYPE_STRING or typeof(look) != TYPE_STRING:
		if _waiting.has(from):
			say_for(_gates[from].address, "Refus : présentation illisible (version du jeu attendue : %d)" % NetRules.PROTOCOL)
		_strike(from)
		return
	if clients.has(from):
		var known: Dictionary = clients[from]
		# Le nom et la tenue ne changent qu'en dehors d'une salle.
		if known.room == null and _now - known.changed_at >= NetRules.PROFILE_MS:
			known.changed_at = _now
			known.name = Names.clean(name)
			known.look = Cosmetics.encode(Cosmetics.allowed(Cosmetics.decode(look)))
			_dirty_party(from)
		return
	if not _waiting.has(from):
		return
	_waiting.erase(from)
	if successor > 0 and version >= NetRules.PAIRS_SINCE:
		say_for(_gates[from].address, "Arrivée de « %s » renvoyée vers la nouvelle version (reçue %d)" % [_safe(name), version])
		_move(from)
		return
	var why := ""
	if version != NetRules.PROTOCOL:
		why = "version"
	elif clients.size() >= max_players:
		why = "server_full"
	if why != "":
		say_for(_gates[from].address, "Refus de « %s » : %s (version reçue %d, attendue %d ; connectés : %d sur %d)" % [
				_safe(name), "autre version" if why == "version" else "serveur plein", version,
				NetRules.PROTOCOL, clients.size(), max_players])
		_put(from, {"k": "refused", "why": why})
		_peer.get_peer(from).peer_disconnect_later()
		return
	clients[from] = {"id": _new_id(), "joined": 0, "name": Names.clean(name),
			"look": Cosmetics.encode(Cosmetics.allowed(Cosmetics.decode(look))), "address": _gates[from].address,
			"group": "", "room": null, "searching": false, "mode": Rules.DEFAULT_MODE,
			"fighter": 0, "ready": false, "dirty": true, "sent_at": -NetRules.ANNOUNCE_MS,
			"changed_at": _now, "active_at": _now, "since": _now, "heard_at": _now,
			"nr": _serial + 1}
	_serial += 1
	say("Arrivée %s ; connectés : %d" % [_who(from), clients.size()])


# --- Groupes ------------------------------------------------------------------

func _note(peer: int, why: String) -> void:
	_say_of(peer, "Avis à %s : %s" % [_who(peer), FinderRules.NOTES[why]])
	_put(peer, {"k": "note", "why": why})


static func _is_code(code: String) -> bool:
	return code.length() == FinderRules.CODE_LENGTH \
			and range(code.length()).all(func(i: int) -> bool: return code[i] in FinderRules.CODE_LETTERS)


## Les pairs qui jouent ensemble : le groupe, ou soi seul. Le premier est le chef.
func _party(peer: int) -> Array:
	var code: String = clients[peer].group
	return groups[code].peers if code != "" else [peer]


func _dirty_party(peer: int) -> void:
	for other: int in _party(peer):
		clients[other].dirty = true


func _busy(peer: int) -> bool:
	return clients[peer].room != null or clients[peer].searching


func _create_group(peer: int) -> void:
	if clients[peer].group != "" or _busy(peer):
		return
	var code := ""
	while code == "" or groups.has(code):
		code = ""
		for byte in Crypto.new().generate_random_bytes(FinderRules.CODE_LENGTH):
			code += FinderRules.CODE_LETTERS[byte % FinderRules.CODE_LETTERS.length()]
	groups[code] = {"code": code, "peers": [peer]}
	clients[peer].group = code
	clients[peer].dirty = true
	_say_of(peer, "Groupe créé par %s" % _who(peer))


## back : retour après une mise à jour ; le groupe disparu avec ses membres est recréé sous le
## même code. Ce code manqué compte comme un faux : on ne peut pas en sonder à volonté.
func _join_group(peer: int, code: String, back := false) -> void:
	if _busy(peer):
		return
	var address: String = clients[peer].address
	var seen: Dictionary = _bad.get(address, {"count": 0, "until": 0})
	if _now >= seen.until:
		seen.count = 0
	if seen.count >= FinderRules.BAD_JOINS:
		_note(peer, "blocked")
		return
	if not groups.has(code):
		seen.count += 1
		seen.until = _now + NetRules.BLOCK_MS
		_bad[address] = seen
		if back and _is_code(code):
			_leave_group(peer)
			groups[code] = {"code": code, "peers": [peer]}
			clients[peer].group = code
			clients[peer].dirty = true
			_say_of(peer, "Groupe recréé par %s après une mise à jour" % _who(peer))
		else:
			_note(peer, "no_group")
		return
	var group: Dictionary = groups[code]
	if clients[peer].group == code:
		return
	if group.peers.size() >= capacity():
		_note(peer, "group_full")
		return
	if group.peers.any(func(p: int) -> bool: return _busy(p) and not _can_leave(p)):
		_note(peer, "group_busy")
		return
	_leave_group(peer)
	group.peers.append(peer)
	clients[peer].group = code
	_dirty_party(peer)
	_say_of(peer, "%s rejoint le groupe de %s (%d membres)" % [_who(peer), _who(group.peers[0]),
			group.peers.size()])


func _leave_group(peer: int) -> void:
	var code: String = clients[peer].group
	if code == "":
		return
	var group: Dictionary = groups[code]
	group.peers.erase(peer)
	clients[peer].group = ""
	clients[peer].dirty = true
	for other: int in group.peers:
		clients[other].dirty = true
	if group.peers.is_empty():
		groups.erase(code)


# --- Recherche et salles ------------------------------------------------------

## Combattants d'une partie (réglage « players ») : joueurs et places complétées.
func capacity() -> int:
	return MatchSettings.value(settings, "players")


func _search(peer: int, mode: String) -> void:
	var party := _party(peer)
	if party[0] != peer:
		_note(peer, "not_leader")
		return
	if party.any(func(p: int) -> bool: return _busy(p) and not _can_leave(p)):
		if not clients[peer].searching and clients[peer].room == null:
			_note(peer, "friend_busy")
		return
	if party.size() > capacity():
		_note(peer, "too_big")
		return
	for member: int in party: # un ami éliminé qui regarde encore ne retient personne
		if _can_leave(member):
			_leave_room(member)
	for member: int in party:
		clients[member].searching = true
		clients[member].mode = mode
		clients[member].dirty = true
	if not _place(party):
		for member: int in party:
			_note(member, "queued")


## Met le groupe dans la salle d'attente la plus remplie, ou en ouvre une. Faux : attendre.
func _place(party: Array) -> bool:
	var mode: String = clients[party[0]].mode
	var best: Variant = null
	var best_teams: Array = []
	for room in rooms:
		if room.state != State.WAITING or room.mode != mode \
				or room.peers.size() + party.size() > capacity():
			continue
		if best != null and room.peers.size() <= best.peers.size():
			continue
		var teams := _with_party(mode, room.teams, party)
		if not teams.is_empty():
			best = room
			best_teams = teams
	if best == null:
		# Une même adresse ne peut pas ouvrir toutes les salles.
		var limit := FinderRules.ROOMS_PER_ADDRESS
		if rooms.size() + 1 >= max_rooms:
			limit = FinderRules.ROOMS_PER_ADDRESS_FULL
		for member: int in party:
			var mine := rooms.filter(func(r: Dictionary) -> bool: return r.peers.any(
					func(p: int) -> bool: return clients[p].address == clients[member].address))
			if mine.size() >= limit:
				return false
		if rooms.size() >= max_rooms and not _reclaim():
			return false
		best = {"mode": mode, "state": State.WAITING, "peers": [], "bots": [], "teams": [],
				"created": _now, "next_bot": 0, "game": null, "late": 0.0, "since": _now,
				"end_left": NetRules.END_SECONDS, "isle": _next_isle()}
		best_teams = _with_party(mode, [], party) # un groupe tient toujours dans une salle vide
		rooms.append(best)
		_say_of(party[0], "Salle ouverte (%s), %d salle(s)" % [mode, rooms.size()])
	best.teams = best_teams
	for member: int in party:
		clients[member].shown = Names.clean(clients[member].name, _shown(best))
		best.peers.append(member)
		clients[member].room = best
		clients[member].searching = false
		clients[member].joined = _now
	while best.peers.size() + best.bots.size() > capacity():
		best.bots.remove_at(_rng.randi_range(0, best.bots.size() - 1))
	_dirty_room(best)
	return true


## L'île d'une nouvelle salle. Ouvrir et quitter des salles en boucle ne fait rien générer de plus.
func _next_isle() -> Dictionary:
	var out := _spare if not _spare.is_empty() else Isle.draw(_rng, settings)
	_spare = {}
	return out


## Une salle disparaît sans avoir joué : son île, si elle est prête, servira à la suivante.
func _keep_isle(room: Dictionary) -> void:
	if room.isle.has("data") and _spare.is_empty():
		_spare = room.isle


## Pendant que les joueurs attendent, le fil libre génère l'île d'une salle.
func _dig_ahead() -> void:
	if _thread != null or rooms.any(func(r: Dictionary) -> bool: return r.state == State.PREPARING):
		return
	for room in rooms:
		if room.state == State.WAITING and not room.isle.has("data"):
			_digging = room.isle
			_thread = Thread.new()
			_thread.start(IslandGenerator.generate.bind(room.isle.seed, settings.duplicate()), Thread.PRIORITY_LOW)
			return


## Noms affichés dans la salle : même dédoublonnage pour tous, dans l'ordre d'arrivée.
func _shown(room: Dictionary) -> Array:
	var out: Array = room.bots.map(func(b: Dictionary) -> String: return b.name)
	out.append_array(room.peers.map(func(p: int) -> String: return clients[p].shown))
	return out


## Éliminé, ou partie jouée : peut quitter la partie sans rien abandonner.
func _can_leave(peer: int) -> bool:
	var client: Dictionary = clients[peer]
	var room: Variant = client.room
	if room == null or room.state != State.PLAYING or client.fighter <= 0:
		return false
	var sim: RefCounted = room.game.sim
	return sim.winner_id != 0 or not sim.fighters[client.fighter - 1].alive


## Mort ou vainqueur depuis moins que la durée de l'écran de fin : il le regarde encore.
func _sees_end(peer: int) -> bool:
	if not _can_leave(peer):
		return false
	var client: Dictionary = clients[peer]
	if client.get("out_at", 0) == 0:
		client.out_at = _now
	return _now - client.out_at < NetRules.END_SECONDS * 1000.0


## Serveur plein et des gens attendent : ferme une partie où aucun humain ne joue encore.
func _reclaim() -> bool:
	for room: Dictionary in rooms:
		if room.state != State.PLAYING or room.peers.any(func(p: int) -> bool:
				return _sees_end(p) or (not _can_leave(p) and (_now - maxi(
						clients[p].get("acted_at", 0), room.since)) / 1000.0 < idle_match)):
			continue
		var left: Array = room.peers.duplicate()
		_finish(room)
		for peer: int in left:
			_send_state(peer) # avant la note : un nouvel état l'effacerait
			_note(peer, "reclaimed")
		return true
	return false


func _dirty_room(room: Dictionary) -> void:
	for peer: int in room.peers:
		clients[peer].dirty = true


func _cancel(peer: int) -> void:
	var party := _party(peer)
	if party[0] != peer:
		return
	for member: int in party:
		var room: Variant = clients[member].room
		if room == null or room.state == State.WAITING:
			_leave_room(member)


func _leave_room(peer: int) -> void:
	var client: Dictionary = clients[peer]
	client.searching = false
	client.dirty = true
	var room: Variant = client.room
	if room == null:
		return
	client.room = null
	room.peers.erase(peer)
	for team: Array in room.teams:
		for unit: Array in team:
			unit.erase(peer)
	if (room.state == State.LOADING or room.state == State.PLAYING) and client.fighter > 0:
		room.game.sim.drop_human(client.fighter) # sans un mot : la place reste tenue
	client.fighter = 0
	client.ready = false
	if room.state == State.WAITING:
		_dirty_room(room)


func _add_bot(room: Dictionary) -> void:
	room.bots.append({"id": _new_id(), "joined": _now,
			"name": FinderNames.pick_name(_rng, _shown(room)),
			"look": FinderNames.look(_rng)})
	_dirty_room(room)


func _fill(room: Dictionary) -> void:
	var waited: float = (_now - room.created) / 1000.0
	var missing: int = capacity() - room.peers.size() - room.bots.size()
	if waited >= start_after:
		while room.peers.size() + room.bots.size() < capacity():
			_add_bot(room)
		missing = 0
	elif waited >= bots_after and missing > 0 and _now >= room.next_bot:
		_add_bot(room)
		var left := maxf(start_after - FinderRules.RAMP_MARGIN_S - waited, 0.0)
		room.next_bot = _now + int(left / missing * 1000.0
				* _rng.randf_range(FinderRules.BOT_JITTER.x, FinderRules.BOT_JITTER.y))
		missing -= 1
	if missing <= 0:
		room.state = State.PREPARING
		for peer: int in room.peers:
			_send_state(peer)
		_peer.poll()


func _shuffle(list: Array) -> void:
	for k in range(list.size() - 1, 0, -1):
		var j := _rng.randi_range(0, k)
		var swap: Variant = list[k]
		list[k] = list[j]
		list[j] = swap


## Places de chaque équipe d'une partie, dans l'ordre des numéros. La dernière est plus
## petite quand la taille ne divise pas le nombre de combattants (même calcul que MatchSim).
func team_places(mode: String) -> Array[int]:
	var size: int = Rules.MODES[mode].team_size
	var count := clampi(capacity(), 2 * size, Rules.FIGHTERS)
	var out: Array[int] = []
	for first in range(0, count, size):
		out.append(mini(size, count - first))
	return out


## Range des blocs d'amis (tableaux de pairs) dans des équipes de « places » places, sans
## jamais couper un bloc. Les plus gros d'abord, puis l'équipe déjà entamée la plus remplie,
## sinon la plus grande équipe vide : l'équipe incomplète reste aux bots tant que possible.
## Rend, par équipe, ses blocs ; [] si tout ne tient pas.
static func pack(units: Array, places: Array[int]) -> Array:
	var teams: Array = places.map(func(_n: int) -> Array: return [])
	var free := places.duplicate()
	var left := units.duplicate()
	left.sort_custom(func(a: Array, b: Array) -> bool: return a.size() > b.size())
	for unit: Array in left:
		var best := -1
		for t in free.size():
			if free[t] < unit.size():
				continue
			if best < 0:
				best = t
				continue
			var started: bool = not teams[t].is_empty()
			if started != not teams[best].is_empty():
				if started:
					best = t
			elif (free[t] < free[best]) if started else (free[t] > free[best]):
				best = t
		if best < 0:
			return []
		teams[best].append(unit)
		free[best] -= unit.size()
	return teams


## Les équipes d'une salle avec ce groupe en plus ; [] s'il n'y tient pas. Un groupe plus
## grand qu'une équipe est coupé en blocs d'une équipe ; chaque bloc reste ensemble.
func _with_party(mode: String, teams: Array, party: Array) -> Array:
	var size: int = Rules.MODES[mode].team_size
	var units: Array = []
	for team: Array in teams:
		units.append_array(team.filter(func(unit: Array) -> bool: return not unit.is_empty()))
	for k in range(0, party.size(), size):
		units.append(party.slice(k, k + size))
	return pack(units, team_places(mode))


## Tirage des numéros : les équipes entières sont mélangées entre elles, et les places à
## l'intérieur de chacune (un numéro ne dit pas qui est un joueur). « captains » : par
## équipe, le numéro dont la tenue devient celle de l'équipe (le premier ami du plus gros
## bloc, ou une place au hasard dans une équipe sans joueur).
func _seat(room: Dictionary) -> Dictionary:
	var size: int = Rules.MODES[room.mode].team_size
	var places := team_places(room.mode)
	var full: Array = range(places.size()).filter(func(t: int) -> bool: return places[t] == size)
	var order := range(places.size())
	var drawn := full.duplicate()
	_shuffle(drawn)
	for k in full.size():
		order[full[k]] = drawn[k]
	var seats := {} ## numéro -> pair
	var captains := {} ## équipe -> numéro
	for t in room.teams.size():
		var team: int = order[t]
		var numbers := range(team * size + 1, team * size + places[t] + 1)
		_shuffle(numbers)
		# Tirée pour toutes les équipes, sinon une tenue reprise d'une autre place
		# trahirait les équipes qui ont un joueur. La première place servie est la sienne.
		captains[team] = numbers[0]
		var k := 0
		for unit: Array in room.teams[t]:
			for peer: int in unit:
				seats[numbers[k]] = peer
				k += 1
	var count := 0
	for n: int in places:
		count += n
	return {"seats": seats, "count": count, "captains": captains}


func _prepare(room: Dictionary) -> void:
	var seating := _seat(room)
	var count: int = seating.count
	var game: RefCounted = match_script.new()
	game.beach_choice = beach_choice
	game.captains = seating.captains
	room.names = {}
	var spare: Array = room.bots.duplicate()
	_shuffle(spare)
	for id in range(1, count + 1):
		var who: Dictionary
		if seating.seats.has(id):
			var peer: int = seating.seats[id]
			who = clients[peer]
			clients[peer].fighter = id
			game.seats[id] = true
		elif not spare.is_empty():
			who = spare.pop_back()
		else: # parti pendant l'attente, ou équipe à compléter
			who = {"name": FinderNames.pick_name(_rng, room.names.values() + _shown(room)),
					"look": FinderNames.look(_rng)}
		room.names[id] = Names.clean(who.get("shown", who.name), room.names.values())
		game.wardrobe[id] = who.look
	var chosen := settings.duplicate()
	chosen.players = count
	chosen.bot_damage = FinderRules.BOT_DAMAGE
	var seeds := MatchServer.draw_seeds() # secret, public
	_preparing = room
	_thread = Thread.new()
	_thread.start(_generate.bind(game, room.isle, seeds, room.mode, chosen))


## Dans le fil : l'île, si elle n'est pas déjà prête, et la partie, sans toucher au reste du serveur.
static func _generate(game: RefCounted, isle: Dictionary, seeds: Array[int], mode: String,
		chosen: Dictionary) -> RefCounted:
	var island: IslandData = isle.get("data")
	if island == null:
		island = IslandGenerator.generate(isle.seed, chosen)
	island.settings = MatchSettings.clean(chosen)
	game.start(island, seeds[0], game.seats.size(), mode, "", seeds[1])
	game.fixed_damage = true # FinderRules.BOT_DAMAGE, quelle que soit la cote
	return game


func _begin(room: Dictionary, game: RefCounted) -> void:
	room.game = game
	room.state = State.LOADING
	room.since = _now
	var taken: Array = []
	for peer: int in room.peers:
		taken.append(clients[peer].fighter)
		clients[peer].out_at = 0
	for id: int in game.seats:
		if not id in taken: # parti pendant la préparation
			game.sim.drop_human(id)
	# L'accueil d'abord : les noms suivent, sur le même canal fiable.
	_send_match(room)
	for peer: int in room.peers:
		_put(peer, {"k": "names", "all": room.names})
	var humans: int = room.peers.size()
	say("Partie lancée (%s) : %d joueur(s), %d combattants ; %s" % [room.mode, humans,
			game.sim.fighters.size(), " ".join(room.peers.map(
			func(p: int) -> String: return "#%d" % clients[p].nr))])


func _send_match(room: Dictionary) -> void:
	for peer: int in room.peers:
		if clients[peer].fighter > 0:
			for msg: Dictionary in room.game.take_messages(clients[peer].fighter):
				_put(peer, msg)


## Fin d'une partie : chacun revient à l'accueil, groupe gardé ; la salle disparaît.
func _finish(room: Dictionary) -> void:
	_send_match(room)
	rooms.erase(room)
	for peer: int in room.peers:
		var client: Dictionary = clients[peer]
		client.room = null
		client.fighter = 0
		client.ready = false
		client.active_at = _now
		client.dirty = true
	played += 1
	say("Partie terminée, %d salle(s) en cours" % rooms.size())


# --- Boucle -------------------------------------------------------------------

func poll(now := -1) -> void:
	super.poll(now)
	if _peer == null:
		return
	for id: int in _waiting.keys():
		if _now - _waiting[id] > NetRules.HELLO_MS:
			_why[id] = "aucune présentation à temps"
			kick(id)
	if _now - _purged_at >= FinderRules.PURGE_MS:
		_purged_at = _now
		_purge()
	for peer: int in clients.keys():
		if not clients.has(peer):
			continue
		var client: Dictionary = clients[peer]
		if successor > 0 and client.room == null:
			if not client.get("moved", false):
				client.moved = true
				_move(peer)
			continue
		if client.searching and client.room == null and _party(peer)[0] == peer:
			_place(_party(peer))
		if client.room != null or client.searching:
			client.active_at = _now
		elif _now - client.active_at > FinderRules.IDLE_MS:
			_why[peer] = "inactif trop longtemps"
			kick(peer)
	if _thread != null and not _thread.is_alive():
		var made: Variant = _thread.wait_to_finish()
		_thread = null
		if not _digging.is_empty():
			_digging.data = made
			if not rooms.any(func(r: Dictionary) -> bool: return is_same(r.isle, _digging)):
				_keep_isle({"isle": _digging})
			_digging = {}
		else:
			if _preparing in rooms:
				_begin(_preparing, made)
			_preparing = {}
	for room: Dictionary in rooms.duplicate():
		if room.peers.is_empty():
			if room.state != State.PREPARING or _thread == null:
				rooms.erase(room)
				if room.state == State.WAITING:
					_keep_isle(room)
		elif room.state == State.WAITING:
			_fill(room)
		elif room.state == State.PREPARING and _thread == null:
			_prepare(room) # une île à la fois
	_dig_ahead()
	for peer: int in clients:
		var client: Dictionary = clients[peer]
		if client.dirty and not client.get("moved", false) and _now - client.sent_at >= NetRules.ANNOUNCE_MS \
				and (client.room == null or client.room.state == State.WAITING):
			_send_state(peer)


## Oublie les adresses dont les limites sont revenues à zéro.
func _purge() -> void:
	for table: Dictionary in [_connects, _bad]:
		for address: String in table.keys():
			if _now >= table[address].until:
				table.erase(address)
	var full := FinderRules.LOG_ADDRESS_BURST / FinderRules.LOG_ADDRESS_RATE * 1000.0
	for address: String in _log_shares.keys():
		if Time.get_ticks_msec() - _log_shares[address].at >= full:
			_log_shares.erase(address)
	var refill := FinderRules.ADDRESS_BURST / FinderRules.ADDRESS_RATE * 1000.0
	for address: String in _buckets.keys():
		if _now - _buckets[address].at >= refill:
			_buckets.erase(address)


func _send_state(peer: int) -> void:
	var client: Dictionary = clients[peer]
	client.dirty = false
	client.sent_at = _now
	var party := _party(peer)
	var room: Variant = client.room
	var listed: Array = []
	var state := "home"
	var left := 0
	if room != null:
		state = "room" if room.state == State.WAITING else "starting"
		for other: int in room.peers:
			listed.append(clients[other])
		listed.append_array(room.bots)
		listed.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.joined < b.joined)
		left = maxi(ceili(start_after - (_now - room.created) / 1000.0), 0)
	else:
		state = "queued" if client.searching else "home"
		for other: int in party:
			listed.append(clients[other])
	_put(peer, {"k": "lobby", "state": state,
			"ids": listed.map(func(m: Dictionary) -> int: return m.id),
			"names": listed.map(func(m: Dictionary) -> String:
				return m.get("shown", m.name) if room != null else m.name),
			"looks": listed.map(func(m: Dictionary) -> String: return m.look),
			"you": listed.find(client), "mode": client.mode, "fighters": capacity(),
			"friends": party.map(func(p: int) -> int: return clients[p].id),
			"code": client.group, "leader": party[0] == peer, "left": left,
			"isle": {} if room == null else {"seed": room.isle.seed, "size": room.isle.size}})


## Les parties avancent à 20 tics par seconde.
func tick_matches() -> void:
	var now := Time.get_ticks_msec()
	var passed := (now - _ticked_at) / 1000.0
	_ticked_at = now
	var lost := passed - Rules.TICK * NetRules.MAX_TICKS
	for room: Dictionary in rooms.duplicate():
		if room.state == State.LOADING:
			if _now - room.since >= NetRules.READY_MS or room.peers.all(
					func(p: int) -> bool: return clients[p].ready):
				room.state = State.PLAYING
				room.since = _now
			continue
		if room.state != State.PLAYING:
			continue
		var sim: RefCounted = room.game.sim
		if lost > 0.0:
			sim.excuse_stall(lost)
		room.late = minf(room.late + passed, Rules.TICK * NetRules.MAX_TICKS)
		while room.late >= Rules.TICK:
			room.late -= Rules.TICK
			room.game.tick()
			_send_match(room)
			if sim.winner_id != 0:
				room.end_left -= Rules.TICK
		for peer: int in room.peers:
			_sees_end(peer) # date la mort ou la victoire
		if room.end_left <= 0.0 or (_now - room.since) / 1000.0 > FinderRules.MATCH_MAX_S:
			_finish(room)
	if _peer != null:
		_peer.poll()


func flush() -> void:
	if _peer != null:
		_peer.poll()


func close() -> void:
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
	if _peer != null:
		for peer: int in clients:
			_put(peer, {"k": "closed"})
			_peer.get_peer(peer).peer_disconnect_later()
		_peer.host.flush()
		var until := Time.get_ticks_msec() + NetRules.CLOSE_MS
		while not _gates.is_empty() and Time.get_ticks_msec() < until:
			_peer.poll()
			OS.delay_msec(10)
	clients.clear()
	rooms.clear()
	groups.clear()
	super.close()
