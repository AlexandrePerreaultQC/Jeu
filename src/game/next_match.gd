extends RefCounted
## La partie suivante, préparée dans un fil pendant l'écran de fin : au moment de relancer,
## l'île, sa carte et la partie sont souvent déjà prêtes. Une seule d'avance.

var _thread: Thread
var _key := [] ## ce dont la partie préparée dépend (mode, couronne)


func pending() -> bool:
	return _thread != null


## build : rend {data, map, server}. Sans effet si une partie est déjà en préparation.
func prepare(key: Array, build: Callable) -> void:
	if _thread == null:
		_key = key
		_thread = Thread.new()
		_thread.start(build)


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


## Abandonne la préparation. Attend la fin du fil.
func discard() -> void:
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
