extends RefCounted
## Lien réseau du côté serveur. listen(), poll() jusqu'au départ, begin(), puis
## poll() avant chaque tic et flush() après.

const MAX_PACKET := 1024 ## les messages d'un joueur sont petits
const UNRELIABLE_MAX := 1350 ## au-delà de la MTU, un paquet fragmenté se perd trop souvent
const SPARE := 8        ## places en plus, pour refuser proprement les retardataires

var server: RefCounted   ## MatchServer, fixé par begin()

var _peer: ENetMultiplayerPeer
var _max := 0
var _order: Array[int] = [] ## pairs en attente, dans l'ordre d'arrivée
var _fighters := {}         ## pair -> numéro de combattant


func listen(port: int, max_humans: int) -> Error:
	_peer = ENetMultiplayerPeer.new()
	_max = max_humans
	var err := _peer.create_server(port, max_humans + SPARE)
	if err != OK:
		_peer = null
		return err
	_peer.peer_connected.connect(_on_connected)
	_peer.peer_disconnected.connect(_on_disconnected)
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
	if server != null or _order.size() >= _max:
		_peer.disconnect_peer(id) # arrivée tardive refusée
		return
	_order.append(id)


func _on_disconnected(id: int) -> void:
	_order.erase(id)
	if _fighters.has(id):
		server.sim.drop_human(_fighters[id])
		_fighters.erase(id)


func poll() -> void:
	if _peer == null:
		return
	_peer.poll()
	while _peer.get_available_packet_count() > 0:
		var from := _peer.get_packet_peer()
		var bytes := _peer.get_packet()
		if not _fighters.has(from) or bytes.size() < 8 or bytes.size() > MAX_PACKET \
				or bytes.decode_u32(0) & 0xff != TYPE_DICTIONARY:
			continue
		var msg: Variant = bytes_to_var(bytes)
		if typeof(msg) == TYPE_DICTIONARY:
			server.receive(_fighters[from], msg)


func flush() -> void:
	if _peer == null or server == null:
		return
	for id: int in _fighters:
		for msg: Dictionary in server.take_messages(_fighters[id]):
			var bytes := var_to_bytes(msg)
			# Les gros instantanés partent sur leur propre canal : ils ne
			# retardent pas les événements.
			var snap: bool = msg.k == "snap"
			_peer.set_target_peer(id)
			_peer.transfer_channel = 1 if snap else 0
			_peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_UNRELIABLE \
					if snap and bytes.size() <= UNRELIABLE_MAX else MultiplayerPeer.TRANSFER_MODE_RELIABLE
			_peer.put_packet(bytes)
	_peer.poll() # envoie tout de suite


func close() -> void:
	if _peer != null:
		_peer.close()
		_peer = null
