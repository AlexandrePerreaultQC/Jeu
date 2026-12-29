extends RefCounted
## La partie suivante, préparée dans un fil pendant l'écran de départ ou de fin : au moment de lancer,
## l'île, sa carte et la partie sont souvent déjà prêtes. Une seule d'avance.

var _thread: Thread
var _stop := []             ## rempli dès que le fil n'est plus attendu
var _leaving: Array[Thread] = [] ## abandonnés, encore en train de finir
var _key := [] ## ce dont la partie préparée dépend (mode, couronne)


func pending() -> bool:
	return _thread != null


## build : rend {data, map, server}. Sans effet si une partie est déjà en préparation.
## stop : liste que « build » consulte ; dès qu'elle n'est plus vide, il s'arrête.
func prepare(key: Array, build: Callable, stop := []) -> void:
	_reap()
	if _thread == null:
		_key = key
		_stop = stop
		_thread = Thread.new()
		_thread.start(build, Thread.PRIORITY_LOW) # l'écran montré reste fluide


## Comme take(), mais finish(résultat préparé) achève toujours la partie dans un autre fil.
func take_then(finish: Callable) -> Thread:
	return take([RefCounted.new()], finish) # une clé que rien n'égale


## Le fil à attendre pour lancer la partie, null si rien n'a été préparé. Si la clé a changé,
## rehost(résultat préparé) refait la partie sur la même île, sans bloquer l'image.
func take(key: Array, rehost: Callable) -> Thread:
	var out := _thread
	_thread = null
	if out == null or key == _key:
		return out
	var again := Thread.new()
	again.start(func() -> Dictionary: return rehost.call(out.wait_to_finish()))
	return again


## Le résultat s'il est prêt (il n'est rendu qu'une fois), sinon {} sans attendre.
func collect() -> Dictionary:
	if _thread == null or _thread.is_alive():
		return {}
	var out: Dictionary = _thread.wait_to_finish()
	_thread = null
	return out


## Abandonne la préparation, sans attendre.
func discard() -> void:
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
