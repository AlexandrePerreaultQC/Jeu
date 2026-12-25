extends RefCounted
## Les sons fabriqués, une seule fois : nom -> variantes (AudioStreamWAV). La synthèse
## tourne dans un fil à part pour ne pas retarder le jeu ; tant qu'un son n'est pas prêt,
## il est simplement muet.

const Catalog := preload("res://src/audio/sound_catalog.gd")
const Synth := preload("res://src/audio/synth.gd")

var build_msec := 0 ## durée de la dernière fabrication

var _sounds := {}
var _lock := Mutex.new()
var _thread: Thread
var _stop := false


func start() -> void:
	if _thread == null:
		_thread = Thread.new()
		_thread.start(build, Thread.PRIORITY_LOW)


## Attend la fin (ou l'interrompt, à la fermeture du jeu).
func finish(stop := false) -> void:
	if _thread != null:
		_stop = stop
		_thread.wait_to_finish()
		_thread = null


## Fabrique tout, ici et maintenant (tests et outils).
func build() -> void:
	var from := Time.get_ticks_msec()
	# Les sons brefs d'abord (boutons, pas), les longues ambiances ensuite.
	for table: Dictionary in [Catalog.SOUNDS, Catalog.LOOPS]:
		for name: String in table:
			var made: Array[AudioStreamWAV] = []
			for k in int(table[name].get("variants", 1)):
				if _stop:
					return
				made.append(Synth.stream(Catalog.recipe(name, k), name, k))
			_lock.lock()
			_sounds[name] = made
			_lock.unlock()
	build_msec = Time.get_ticks_msec() - from


## Les variantes d'un son, ou un tableau vide s'il n'est pas (encore) fabriqué.
func get_variants(name: String) -> Array:
	_lock.lock()
	var found: Array = _sounds.get(name, [])
	_lock.unlock()
	return found
