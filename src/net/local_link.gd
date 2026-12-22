extends RefCounted
## Lien hors ligne : le client parle directement au serveur du même processus.

var _server: RefCounted ## MatchServer
var _id := 0


func _init(server: RefCounted = null, fighter_id := 0) -> void:
	_server = server
	_id = fighter_id


func send(msg: Dictionary) -> void:
	if _server != null:
		_server.receive(_id, msg)


func poll() -> Array[Dictionary]:
	if _server == null:
		return []
	return _server.take_messages(_id)


func close() -> void:
	_server = null
