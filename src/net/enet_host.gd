extends RefCounted
## Lien réseau du côté serveur, et garde-barrière : tailles, formes et fréquences des
## messages, nombre de connexions, pairs expulsés. listen(), poll() jusqu'au départ,
## begin(), puis poll() avant chaque tic et flush() après. La salle d'attente (room.gd)
## s'appuie dessus.

const NetRules := preload("res://src/net/net_rules.gd")
const Codec := preload("res://src/net/codec.gd")
const Secure := preload("res://src/net/secure.gd")
const Wire := preload("res://src/net/wire.gd")
const Rules := preload("res://src/game/rules.gd")

var per_address := NetRules.PER_ADDRESS ## connexions au plus depuis une même adresse
var server: RefCounted   ## MatchServer, fixé par begin()
var kicked := 0          ## pairs expulsés depuis l'ouverture
var bind_ip := "*"       ## "0.0.0.0" : IPv4 seulement

var _peer: ENetMultiplayerPeer
var _max := 0
var _order: Array[int] = [] ## pairs en attente, dans l'ordre d'arrivée
var _fighters := {}         ## pair -> numéro de combattant
var _gates := {}            ## pair -> {tokens, strikes, at, since, address, heard, signs}
var _now := 0
var _pinged_at := 0
var _number := 0            ## dernier instantané envoyé (Wire.cut)
var _beacon: Secure.Beacon  ## sert le certificat ; null sans chiffrement


## spare : connexions en plus de max_humans, pour refuser proprement.
## identity (Secure.identity) : la liaison est alors chiffrée (DTLS), et le certificat
## est servi sur le port suivant ; vide, tout passe en clair (tests, serveur sans salle).
func listen(port: int, max_humans: int, spare := NetRules.SPARE, identity := {}) -> Error:
	_peer = ENetMultiplayerPeer.new()
	_max = max_humans
	_peer.set_bind_ip(bind_ip)
	var err := _peer.create_server(port, max_humans + spare)
	if err != OK:
		_peer = null
		return err
	_peer.host.channel_limit(NetRules.CHANNELS)
	if not identity.is_empty():
		err = _peer.host.dtls_server_setup(TLSOptions.server(identity.key, identity.cert))
		if err == OK:
			_beacon = Secure.Beacon.new()
			err = _beacon.listen(port + NetRules.CERT_PORT_OFFSET, identity.pem, bind_ip)
		if err != OK:
			close()
			return err
	_peer.peer_connected.connect(_on_connected)
	_peer.peer_disconnected.connect(_on_disconnected)
	_now = Time.get_ticks_msec()
	return OK


## Joueurs connectés, avant ou pendant la partie.
func humans() -> int:
	return _order.size() if server == null else _fighters.size()


## La partie commence : les joueurs présents deviennent les combattants 1, 2…
## server.start() doit avoir reçu humans().
func begin(match_server: RefCounted) -> void:
	server = match_server
	for k in _order.size():
		_fighters[_order[k]] = k + 1
	_order.clear()


func _on_connected(id: int) -> void:
	# Le numéro est choisi par le client, et un négatif voudrait dire « tous les autres ».
	if id < 2:
		_peer.disconnect_peer(id, true)
		return
	var peer := _peer.get_peer(id)
	Wire.tune(peer)
	var address := peer.get_remote_address()
	var same := 0
	for gate: Dictionary in _gates.values():
		same += int(gate.address == address)
	if same >= per_address:
		kick(id)
		return
	_gates[id] = {"tokens": NetRules.BURST, "strikes": 0.0, "at": _now, "since": _now,
			"address": address, "heard": _now, "signs": false}
	_accept(id)


func _accept(id: int) -> void:
	if server != null or _order.size() >= _max:
		kick(id) # arrivée tardive refusée
		return
	_order.append(id)


func _on_disconnected(id: int) -> void:
	if _gates.erase(id):
		_left(id)


func _left(id: int) -> void:
	_order.erase(id)
	if _fighters.has(id):
		server.sim.drop_human(_fighters[id])
		_fighters.erase(id)


## Coupe tout de suite : ses messages en attente sont ignorés.
func kick(id: int) -> void:
	_on_disconnected(id)
	_peer.disconnect_peer(id, true)


func _excuse_stall(seconds: float) -> void:
	server.sim.excuse_stall(seconds)


## now : horloge en millisecondes (les tests peuvent l'imposer).
func poll(now := -1) -> void:
	if _peer == null:
		return
	var at := now if now >= 0 else Time.get_ticks_msec()
	# Le serveur a gelé : les joueurs ont continué d'avancer pendant ce temps.
	var lost := (at - _now) / 1000.0 - Rules.TICK * NetRules.MAX_TICKS
	if server != null and lost > 0.0:
		_excuse_stall(lost)
	_now = at
	if _beacon != null:
		_beacon.poll(_now)
	if _now - _pinged_at >= NetRules.PING_MS:
		_pinged_at = _now
		for id: int in _gates:
			_peer.get_peer(id).ping()
	_peer.poll()
	var read := 0
	while read < NetRules.MAX_PER_POLL and _peer.get_available_packet_count() > 0:
		read += 1
		var from := _peer.get_packet_peer()
		var bytes := _peer.get_packet()
		if not _gates.has(from):
			continue
		if bytes.size() > NetRules.MAX_PACKET: # le jeu n'en envoie jamais : sans sursis
			kicked += 1
			kick(from)
			continue
		_gates[from].heard = _now
		if not _allow(from):
			continue
		var msg := Codec.read(bytes)
		if msg.is_empty():
			_strike(from)
		elif typeof(msg.get("k")) == TYPE_STRING and msg.k == "here": # un simple signe de vie
			_gates[from].signs = true
		else:
			_message(from, msg)


## Seau à jetons : « RATE » messages par seconde, « BURST » d'avance.
func _allow(id: int) -> bool:
	var gate: Dictionary = _gates[id]
	var passed: float = maxf(_now - gate.at, 0) / 1000.0
	gate.at = _now
	gate.tokens = minf(gate.tokens + passed * NetRules.RATE, NetRules.BURST)
	gate.strikes = maxf(gate.strikes - passed * NetRules.FORGIVEN, 0.0)
	if gate.tokens < 1.0:
		_strike(id)
		return false
	gate.tokens -= 1.0
	return true


func _strike(id: int) -> void:
	var gate: Dictionary = _gates[id]
	gate.strikes += 1.0
	if gate.strikes > NetRules.STRIKES:
		kicked += 1
		kick(id)


func _message(from: int, msg: Dictionary) -> void:
	if _fighters.has(from):
		server.receive(_fighters[from], msg)


func flush() -> void:
	if _peer == null or server == null:
		return
	for id: int in _fighters:
		for msg: Dictionary in server.take_messages(_fighters[id]):
			_put(id, msg)
	_peer.poll() # envoie tout de suite


func _put(id: int, msg: Dictionary) -> void:
	# Coupé, mais pas encore signalé (plusieurs départs dans la même image).
	if _peer.get_peer(id).get_state() != ENetPacketPeer.STATE_CONNECTED:
		return
	_peer.set_target_peer(id)
	# Les instantanés partent sur leur propre canal et sans renvoi : une perte ne retarde ni
	# les événements ni les instantanés suivants. Le premier et le dernier, que rien ne
	# remplacerait, sont fiables.
	if msg.k == "snap":
		var replaced: bool = msg.time > 0.0 and msg.teams > 1
		if replaced and _holds_back(id):
			return
		var small := Wire.pack(msg)
		if replaced and small.size() <= NetRules.PIECE_BYTES * NetRules.MAX_PIECES:
			_number += 1
			_peer.transfer_channel = 1
			_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_UNRELIABLE
			for part in Wire.cut(small, _number):
				_peer.put_packet(part)
			return
		_send_sure(small, 1)
	else:
		_send_sure(Wire.pack(msg), 0)


## Cet invité ne lit plus : lui laisser de la place. Un jeu plus ancien ne fait jamais signe, même
## quand tout va bien (un mort n'envoie rien) : rien n'est alors retenu.
func _holds_back(id: int) -> bool:
	var gate: Dictionary = _gates.get(id, {})
	return gate.get("signs", false) and _now - gate.heard > NetRules.QUIET_MS


func _send_sure(bytes: PackedByteArray, channel: int) -> void:
	_peer.transfer_channel = channel
	_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_RELIABLE
	_peer.put_packet(bytes)


func close() -> void:
	if _peer != null:
		_peer.close()
		_peer = null
	if _beacon != null:
		_beacon.close()
		_beacon = null
	_gates.clear()
