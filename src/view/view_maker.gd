extends RefCounted
## Construit le décor d'une île dans un fil, sans figer l'image : l'écran de départ
## reste fluide pendant ce temps. Une seule construction à la fois dans tout le jeu, car les modèles déjà
## dépliés sont communs : avant de construire un décor sur place, appeler settle().
##
## Le fil confie des travaux à l'affichage, que l'image suivante exécute. Attendre le fil sans plus rien
## dessiner bloquerait donc tout : settle() les exécute elle-même. Et derrière un écran de chargement, où rien
## d'autre ne presse, serve() les exécute au fur et à mesure : le fil n'attend plus l'image suivante à chacun.

const IslandData := preload("res://src/world/island_data.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const LoadSteps := preload("res://src/game/load_steps.gd")
const TURN_MS := 1
const NAP_US := 100 ## entre deux services : le fil attend chacun, et il en demande des milliers

static var _running: Array[Thread] = []
static var _lane := Mutex.new()

var island: IslandData ## celle dont le décor est en train ou fait
var _view: Node3D
var _thread: Thread
var _stop := []
var _steps := LoadSteps.new()


## Une construction est-elle en cours, ici ou ailleurs ?
static func working() -> bool:
	_reap()
	return not _running.is_empty()


## Attend la fin de toutes les constructions.
static func settle() -> void:
	while working():
		serve(TURN_MS)


## Aide les constructions en cours pendant ce temps au plus.
static func serve(ms: int) -> void:
	var end := Time.get_ticks_msec() + ms
	while working() and Time.get_ticks_msec() < end:
		RenderingServer.force_sync()
		OS.delay_usec(NAP_US)


## view : une vue neuve (island_view.gd), hors de la scène, son affichage déjà choisi.
func start(view: Node3D, data: IslandData) -> void:
	drop()
	island = data
	_view = view
	_stop = []
	_steps = LoadSteps.new()
	ChestView.prepare()
	_thread = Thread.new()
	_running.append(_thread)
	_thread.start(_build.bind(view, data, _stop, _steps.tell.bind("view")), Thread.PRIORITY_LOW)


static func _build(view: Node3D, data: IslandData, stop: Array, tell: Callable) -> void:
	_lane.lock()
	view.build(data, stop, tell)
	_lane.unlock()


func busy() -> bool:
	return _thread != null and _thread.is_alive()


## Part faite du décor de cette île, de 0 à 1 ; 0 s'il est abandonné, d'une autre île, ou qu'on ne sait pas encore laquelle.
func share(data: IslandData) -> float:
	return _steps.of("view") if data != null and _view != null and _stop.is_empty() and is_same(island, data) else 0.0


## Le décor en train ou fait est-il celui de cette île, avec cet affichage ?
func holds(data: IslandData, display: Dictionary) -> bool:
	return _view != null and _stop.is_empty() and is_same(island, data) and _view.display == display


## Le décor de cette île, en attendant sa fin s'il le faut ; null, et tout est jeté, si ce n'est pas le bon.
func take(data: IslandData, display: Dictionary) -> Node3D:
	if not holds(data, display):
		drop()
		return null
	settle()
	var out := _view
	_view = null
	_thread = null
	island = null
	return out


## Demande d'arrêter, sans attendre.
func cancel() -> void:
	if _stop.is_empty(): # une seule fois : l'autre fil lit ce tableau
		_stop.append(true)


func drop() -> void:
	if _view == null:
		return
	cancel()
	settle()
	_view.free()
	_view = null
	_thread = null
	island = null


static func _reap() -> void:
	for thread: Thread in _running.duplicate():
		if not thread.is_alive():
			thread.wait_to_finish()
			_running.erase(thread)
