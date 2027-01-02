extends RefCounted
## La partie suivante, préparée dans un fil pendant l'écran de départ ou de fin : au moment de lancer,
## l'île, sa carte et la partie sont souvent déjà prêtes. Une seule d'avance.

const LoadSteps := preload("res://src/game/load_steps.gd")

var steps := LoadSteps.new() ## où en est la partie préparée ; take() et discard() n'y touchent pas

var _thread: Thread
var _stop := []             ## rempli dès que le fil n'est plus attendu
var _leaving: Array[Thread] = [] ## abandonnés, encore en train de finir
var _done := {}             ## le résultat, une fois regardé par peek()
var _key := [] ## ce dont la partie préparée dépend (mode, couronne)


func pending() -> bool:
	return _thread != null or not _done.is_empty()


## build : rend {data, map, server}. Sans effet si une partie est déjà en préparation.
## stop : liste que « build » consulte ; dès qu'elle n'est plus vide, il s'arrête.
## progress : ce que « build » remplit en avançant.
func prepare(key: Array, build: Callable, stop := [], progress := LoadSteps.new()) -> void:
	_reap()
	if not pending():
		_key = key
		_stop = stop
		steps = progress
		_thread = Thread.new()
		_thread.start(build, Thread.PRIORITY_LOW) # l'écran montré reste fluide


## Comme take(), mais finish(résultat préparé) achève toujours la partie dans un autre fil.
func take_then(finish: Callable) -> Thread:
	return take([RefCounted.new()], finish) # une clé que rien n'égale


## Le fil à attendre pour lancer la partie, null si rien n'a été préparé. Si la clé a changé,
## rehost(résultat préparé) refait la partie sur la même île, sans bloquer l'image.
func take(key: Array, rehost: Callable) -> Thread:
	var out := _thread
	if out == null and not _done.is_empty():
		var made := _done
		out = Thread.new()
		out.start(func() -> Dictionary: return made)
	_thread = null
	_done = {}
	if out == null or key == _key:
		return out
	var again := Thread.new()
	again.start(func() -> Dictionary: return rehost.call(out.wait_to_finish()))
	return again


## Le résultat s'il est prêt (il n'est rendu qu'une fois), sinon {} sans attendre.
func collect() -> Dictionary:
	var out := peek()
	_done = {}
	return out


## Le même résultat, sans le prendre : il reste à venir chercher.
func peek() -> Dictionary:
	if _thread != null and not _thread.is_alive():
		_done = _thread.wait_to_finish()
		_thread = null
	return _done


## Abandonne la préparation, sans attendre.
func discard() -> void:
	_done = {}
	if _thread != null:
		_stop.append(true)
		_leaving.append(_thread)
		_thread = null
	_reap()


## En quittant le jeu : abandonne et attend la fin des fils.
func close() -> void:
	discard()
	for old in _leaving:
		old.wait_to_finish()
	_leaving.clear()


func _reap() -> void:
	for old: Thread in _leaving.duplicate():
		if not old.is_alive():
			old.wait_to_finish()
			_leaving.erase(old)
