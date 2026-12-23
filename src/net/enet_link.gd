extends RefCounted
## Lien réseau du côté client : ENet, paquets var_to_bytes, jamais d'objets.

const NetRules := preload("res://src/net/net_rules.gd")

var failed := false ## connexion refusée ou perdue

var _peer: ENetMultiplayerPeer
var _waiting: Array[Dictionary] = [] ## gestes faits avant d'être connecté


func connect_to(address: String, port: int) -> Error:
	_peer = ENetMultiplayerPeer.new()
	failed = false
	var err := _peer.create_client(address, port)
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
		if str(msg.get("k")) == "act" and _peer != null:
			_waiting.append(msg)
		return
	_peer.set_target_peer(MultiplayerPeer.TARGET_PEER_SERVER)
	_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED \
			if str(msg.get("k")) == "move" else MultiplayerPeer.TRANSFER_MODE_RELIABLE
	_peer.put_packet(var_to_bytes(msg))


func poll() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _peer == null:
		return out
	_peer.poll()
	while _peer.get_available_packet_count() > 0:
		var msg: Variant = bytes_to_var(_peer.get_packet())
		if typeof(msg) == TYPE_DICTIONARY:
			out.append(msg)
	if _peer.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED:
		failed = true
		_peer = null
	elif is_open():
		for msg in _waiting:
			send(msg)
		_waiting.clear()
	return out


func close() -> void:
	if _peer != null:
		_peer.close()
		_peer = null
