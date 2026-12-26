extends RefCounted
## Fait avancer une partie hors ligne sur un autre cœur du processeur : un tic peut coûter plus
## cher qu'une image entière, et l'affichage n'a pas à l'attendre.
## Pendant un calcul (busy()), personne d'autre ne touche au serveur : les messages du joueur
## attendent dans la boîte et partent, dans l'ordre, avant le tic suivant. Ce que le serveur
## lui répond est recopié en entier par le fil de calcul : rien n'est partagé avec l'affichage.
## Même forme de lien que LocalLink (send, poll, close). Sans fil (« threaded » à faux : tests,
## outils, entraînement), tout se passe dans advance(), comme avant.

const Rules := preload("res://src/game/rules.gd")

const NO_TASK := -1

var threaded := false
var _server: RefCounted ## MatchServer
var _id := 0            ## le combattant du joueur
var _max_ticks := 1
var _late := 0.0
var _task := NO_TASK
var _inbox: Array[Dictionary] = []  ## du joueur vers le serveur, pendant un calcul
var _outbox: Array[Dictionary] = [] ## écrit par le fil de calcul, lu quand il a fini


## max_ticks : tics rattrapés au plus après une image lente.
func _init(server: RefCounted, fighter_id: int, max_ticks: int, on_thread: bool) -> void:
	_server = server
	_id = fighter_id
	_max_ticks = max_ticks
	threaded = on_thread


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
	if due == 0:
		return
	if threaded:
		_task = WorkerThreadPool.add_task(_compute.bind(due), true, "Partie")
	else:
		for k in due:
			_server.tick()


## Un calcul est-il en cours ? Sinon, le serveur est de nouveau à tout le monde.
func busy() -> bool:
	if _task != NO_TASK and WorkerThreadPool.is_task_completed(_task):
		settle()
	return _task != NO_TASK


## Attend la fin du calcul en cours et livre au serveur les messages en attente.
func settle() -> void:
	if _task != NO_TASK:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = NO_TASK
	for msg in _inbox:
		_server.receive(_id, msg)
	_inbox.clear()


func send(msg: Dictionary) -> void:
	if _server == null:
		return
	if busy():
		_inbox.append(msg.duplicate(true)) # l'appelant peut réutiliser le sien
	else:
		_server.receive(_id, msg)


func poll() -> Array[Dictionary]:
	if _server == null or busy():
		return []
	var out := _outbox
	_outbox = []
	out.append_array(_server.take_messages(_id))
	return out


func close() -> void:
	if _server != null:
		settle()
	_server = null


## Exécuté dans le fil de calcul.
func _compute(ticks: int) -> void:
	for k in ticks:
		_server.tick()
	for msg: Dictionary in _server.take_messages(_id):
		_outbox.append(msg.duplicate(true))
