extends RefCounted
## Fait avancer une partie hors ligne sur un autre cœur du processeur (server_thread.gd) : un tic
## peut coûter plus cher qu'une image entière, et l'affichage n'a pas à l'attendre.
## Les messages du joueur partent, dans l'ordre, avant le tic suivant. Ce que le serveur lui
## répond est recopié en entier par le fil de calcul : rien n'est partagé avec l'affichage.
## Même forme de lien que LocalLink (send, poll, close). Sans fil (« threaded » à faux : tests,
## outils, entraînement), tout se passe dans advance(), comme avant.

const Rules := preload("res://src/game/rules.gd")
const ServerThread := preload("res://src/net/server_thread.gd")

var _thread := ServerThread.new()
var _server: RefCounted ## MatchServer
var _id := 0            ## le combattant du joueur
var _max_ticks := 1
var _late := 0.0
var _outbox: Array[Dictionary] = [] ## écrit par le fil de calcul, lu quand il a fini


## max_ticks : tics rattrapés au plus après une image lente.
func _init(server: RefCounted, fighter_id: int, max_ticks: int, on_thread: bool) -> void:
	_server = server
	_id = fighter_id
	_max_ticks = max_ticks
	_thread.threaded = on_thread


## À appeler à chaque image : lance les tics dus.
func advance(delta: float) -> void:
	if _server == null:
		return
	_late = minf(_late + delta, Rules.TICK * _max_ticks)
	if busy():
		return
	var due := 0
	while _late >= Rules.TICK:
		_late -= Rules.TICK
		due += 1
	if due > 0:
		_thread.run(_compute.bind(due))


## Un calcul est-il en cours ? Sinon, le serveur est de nouveau à tout le monde.
func busy() -> bool:
	return _thread.busy()


## Attend la fin du calcul en cours et livre au serveur les messages en attente.
func settle() -> void:
	_thread.settle()


func send(msg: Dictionary) -> void:
	if _server != null: # recopié : l'appelant peut réutiliser le sien
		_thread.later(_server.receive.bind(_id, msg.duplicate(true) if busy() else msg))


func poll() -> Array[Dictionary]:
	if _server == null or busy():
		return []
	var out := _outbox
	_outbox = []
	out.append_array(_server.take_messages(_id))
	return out


func close() -> void:
	settle()
	_server = null


func _compute(ticks: int) -> void:
	for k in ticks:
		_server.tick()
	if _thread.threaded:
		for msg: Dictionary in _server.take_messages(_id):
			_outbox.append(msg.duplicate(true))
