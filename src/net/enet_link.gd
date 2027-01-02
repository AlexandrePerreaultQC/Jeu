extends RefCounted
## Lien réseau du côté client : ENet, paquets var_to_bytes, jamais d'objets. Avec un code
## d'invitation : d'abord le certificat de l'hôte (secure.gd), puis la liaison chiffrée.

const NetRules := preload("res://src/net/net_rules.gd")
const Secure := preload("res://src/net/secure.gd")
const Wire := preload("res://src/net/wire.gd")

var failed := false ## connexion refusée ou perdue
var why := ""       ## précision sur l'échec, pour l'écran
var seen_print: PackedByteArray ## empreinte du certificat accepté
var changed_print := false      ## le serveur a présenté une autre empreinte que celle retenue

var _peer: ENetMultiplayerPeer
var _fetch: Secure.Fetch
var _address := ""
var _port := 0
var _until := 0     ## instant d'abandon tant que la liaison n'est pas ouverte
var _opened := false
var _certificate: X509Certificate ## null en clair
var _pinned := false
var _attempt_until := 0
var _retry_at := 0 ## > 0 : liaison abandonnée, à recommencer à cet instant
var retries := 0 ## liaisons recommencées avant d'aboutir
var _pinged_at := 0
var _sent_at := 0 ## dernier envoi ; 0 : rien encore, l'hôte n'attend pas de signe
var _pieces := Wire.Pieces.new()
var _waiting: Array[Dictionary] = [] ## gestes faits avant d'être connecté


## En clair, sans code (serveur sans salle, tests).
func connect_to(address: String, port: int) -> Error:
	failed = false
	why = ""
	_address = address
	_port = port
	_until = Time.get_ticks_msec() + NetRules.CONNECT_MS
	return _open()


## invite : Invite.decode(code). « address » remplace celle du code (réseau local, Radmin).
func connect_invite(invite: Dictionary, address := "", port := 0) -> Error:
	failed = false
	why = ""
	_address = address if address != "" else str(invite.address)
	_port = port if port > 0 else int(invite.port)
	if _address == "":
		failed = true
		return ERR_INVALID_PARAMETER
	_until = Time.get_ticks_msec() + NetRules.CONNECT_MS
	_fetch = Secure.Fetch.new()
	_fetch.trust_first = invite.get("trust_first", false)
	_pinned = invite.get("pinned", false)
	var err := _fetch.start(_address, _port + NetRules.CERT_PORT_OFFSET, invite.print)
	if err != OK:
		_fetch = null
		failed = true
	return err


func _open() -> Error:
	_pieces = Wire.Pieces.new() # un autre hôte recommence ses numéros
	_peer = ENetMultiplayerPeer.new()
	_attempt_until = Time.get_ticks_msec() + NetRules.ATTEMPT_MS
	var err := _peer.create_client(_address, _port)
	if err == OK and _certificate != null:
		err = _peer.host.dtls_client_setup(NetRules.CERT_NAME,
				TLSOptions.client(_certificate, NetRules.CERT_NAME))
	if err != OK:
		_peer = null
		failed = true
	else:
		# Bâtir l'île fige l'invité : mêmes délais de silence que chez l'hôte.
		_peer.get_peer(MultiplayerPeer.TARGET_PEER_SERVER).set_timeout(
				0, NetRules.TIMEOUT_MIN_MS, NetRules.TIMEOUT_MAX_MS)
	return err


func is_open() -> bool:
	return _peer != null and _peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED


func send(msg: Dictionary) -> void:
	if not is_open():
		if str(msg.get("k")) == "act" and (_peer != null or _fetch != null or _retry_at > 0):
			_waiting.append(msg)
		return
	_sent_at = Time.get_ticks_msec()
	var move := str(msg.get("k")) in ["move", "here"]
	_peer.set_target_peer(MultiplayerPeer.TARGET_PEER_SERVER)
	# Les positions ont leur canal : un geste à renvoyer ne les retient pas.
	_peer.transfer_channel = 1 if move else 0
	_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED if move \
			else MultiplayerPeer.TRANSFER_MODE_RELIABLE
	_peer.put_packet(var_to_bytes(msg))


func poll() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var now := Time.get_ticks_msec()
	if _fetch != null:
		_fetch.poll(now)
		if _pinned and _fetch.wrong and _fetch.certificate == null:
			changed_print = true
			_fail("L'identité du serveur a changé")
			return out
		if _fetch.certificate != null:
			seen_print = _fetch.seen
			_certificate = _fetch.certificate
			_fetch.close()
			_fetch = null
			_until = now + NetRules.CONNECT_MS
			_open()
		elif now > _until:
			_fail("Ce code ne correspond pas à la salle de cet hôte" if _fetch.wrong
					else "Hôte injoignable : salle fermée, port non ouvert ou pare-feu")
		return out
	if _retry_at > 0:
		if now > _until:
			_fail("Hôte injoignable : salle fermée, port non ouvert ou pare-feu")
		elif now >= _retry_at:
			_retry_at = 0
			_open() # un paquet perdu ou dans le désordre peut faire échouer le chiffrement
		return out
	if _peer == null:
		return out
	# Un chiffrement refusé éteint la liaison : ne plus la relever.
	if _peer.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED:
		_peer.poll()
	while _peer.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED \
			and _peer.get_available_packet_count() > 0:
		var bytes := _pieces.take(_peer.get_packet())
		if bytes.is_empty():
			continue
		var msg: Variant = Wire.unpack(bytes)
		if typeof(msg) == TYPE_DICTIONARY:
			out.append(msg)
	var down := _peer.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED
	if is_open():
		if now - _pinged_at >= NetRules.PING_MS:
			_pinged_at = now
			_peer.get_peer(MultiplayerPeer.TARGET_PEER_SERVER).ping()
		if not _opened:
			_opened = true
			Wire.tune(_peer.get_peer(MultiplayerPeer.TARGET_PEER_SERVER)) # une fois reliés
		for msg in _waiting:
			send(msg)
		_waiting.clear()
		if _sent_at > 0 and now - _sent_at >= NetRules.SIGN_MS:
			send({"k": "here"})
	elif _opened:
		if down:
			_fail("")
	elif now > _until:
		_fail("Hôte injoignable : salle fermée, port non ouvert ou pare-feu")
	elif down or now > _attempt_until:
		retries += 1
		_peer.close()
		_peer = null
		_retry_at = now + NetRules.RETRY_MS
	return out


func _fail(reason: String) -> void:
	why = reason
	failed = true
	close()


func close() -> void:
	_retry_at = 0
	if _fetch != null:
		_fetch.close()
		_fetch = null
	if _peer != null:
		_peer.close()
		_peer = null
