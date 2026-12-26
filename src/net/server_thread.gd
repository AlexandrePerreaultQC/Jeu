extends RefCounted
## Fait travailler un MatchServer sur un autre cœur du processeur. Pendant un calcul (busy()),
## personne d'autre ne le touche : ce qu'on veut lui dire passe par later(), qui attend son
## tour. Sans fil (« threaded » à faux), tout se passe tout de suite.

const NO_TASK := -1

var threaded := false
var _task := NO_TASK
var _done := Callable()
var _waiting: Array[Callable] = []


## Lance « work » ; « done » suit sur le fil principal, avant les appels en attente.
func run(work: Callable, done := Callable()) -> void:
	settle()
	_done = done
	if threaded:
		_task = WorkerThreadPool.add_task(work, true, "Partie")
	else:
		work.call()
		_finish()


## Un calcul est-il en cours ? Sinon, le serveur est de nouveau à tout le monde.
func busy() -> bool:
	if _task != NO_TASK and WorkerThreadPool.is_task_completed(_task):
		settle()
	return _task != NO_TASK


## Attend la fin du calcul en cours, s'il y en a un.
func settle() -> void:
	if _task == NO_TASK:
		return
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = NO_TASK
	_finish()


## Tout de suite si le serveur est libre, sinon dès la fin du calcul, dans l'ordre.
func later(action: Callable) -> void:
	if busy():
		_waiting.append(action)
	else:
		action.call()


func _finish() -> void:
	var done := _done
	_done = Callable()
	if done.is_valid():
		done.call()
	var actions := _waiting
	_waiting = []
	for action in actions:
		if action.is_valid(): # la partie a pu se terminer avec ce calcul
			action.call()
