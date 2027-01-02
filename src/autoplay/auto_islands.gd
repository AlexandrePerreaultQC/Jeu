extends RefCounted
## Les îles des joueurs automatiques : une seule par graine, partagée par tous ceux du
## processus, même répartis dans plusieurs parties. Générée à côté, une à la fois : le réseau
## continue d'être lu pendant ce temps.
## Interface : fetch(graine, réglages) rend [IslandData, SimGround], ou [] tant qu'elle n'est
## pas prête ; update() à chaque image ; keep_only(clés) oublie les autres ; close().

const IslandGenerator := preload("res://src/world/island_generator.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")

var _made := {}   ## clé -> [IslandData, SimGround]
var _queue := {}  ## clé -> [graine, réglages]
var _thread: Thread
var _building := ""
var _stop := []


## Seule la taille de la carte change l'île (isle.gd).
static func key(seed_value: int, settings: Dictionary) -> String:
	return "%d/%d" % [seed_value, MatchSettings.value(settings, "map_size")]


func fetch(seed_value: int, settings: Dictionary) -> Array:
	var name := key(seed_value, settings)
	if _made.has(name):
		return _made[name]
	if name != _building:
		_queue[name] = [seed_value, settings.duplicate()]
	return []


func update() -> void:
	if _thread != null and not _thread.is_alive():
		_made[_building] = _thread.wait_to_finish()
		_thread = null
		_building = ""
	if _thread == null and not _queue.is_empty():
		_building = _queue.keys()[0]
		var wanted: Array = _queue[_building]
		_queue.erase(_building)
		_thread = Thread.new()
		_thread.start(_build.bind(wanted[0], wanted[1], _stop))


func keep_only(keys: Dictionary) -> void:
	for name: String in _made.keys():
		if not keys.has(name):
			_made.erase(name)
	for name: String in _queue.keys():
		if not keys.has(name):
			_queue.erase(name)


func close() -> void:
	_stop.append(true)
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null
	_made.clear()
	_queue.clear()


static func _build(seed_value: int, settings: Dictionary, stop: Array) -> Array:
	var data := IslandGenerator.generate(seed_value, settings, stop)
	if data == null:
		return []
	var ground := SimGround.new()
	ground.setup(data)
	return [data, ground]
