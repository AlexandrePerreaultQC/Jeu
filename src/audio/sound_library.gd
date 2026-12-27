extends RefCounted
## Les sons, préparés une seule fois : nom -> variantes (AudioStreamWAV). Un enregistrement
## (assets/sounds/<nom>_<variante>.wav, voir docs/sons.md) passe avant la recette ; sans
## fichier, le son est synthétisé. La préparation
## tourne dans un fil à part pour ne pas retarder le jeu ; tant qu'un son n'est pas prêt,
## il est simplement muet.

const Catalog := preload("res://src/audio/sound_catalog.gd")
const Synth := preload("res://src/audio/synth.gd")

const FOLDER := "res://assets/sounds" ## enregistrements, importés en QOA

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
				made.append(make(name, k))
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


static func file_path(name: String, variant: int) -> String:
	return "%s/%s_%d.wav" % [FOLDER, name, variant]


## Une variante : son enregistrement, sinon sa synthèse.
static func make(name: String, variant: int) -> AudioStreamWAV:
	var recipe := Catalog.recipe(name, variant)
	var sound := recording(file_path(name, variant))
	if sound == null:
		return Synth.stream(recipe, name, variant)
	if recipe.get("loop", false):
		sound.loop_mode = AudioStreamWAV.LOOP_FORWARD
		# En échantillons : la taille de « data » ne les donne pas en QOA.
		sound.loop_end = roundi(sound.get_length() * sound.mix_rate)
	return sound


## L'enregistrement importé en QOA (seul embarqué à l'export), ou null s'il manque. Avant le
## premier import du projet, le fichier source est lu directement.
static func recording(path: String) -> AudioStreamWAV:
	var sound: AudioStreamWAV = null
	if ResourceLoader.exists(path):
		sound = load(path) as AudioStreamWAV
	if sound == null and FileAccess.file_exists(path):
		sound = AudioStreamWAV.load_from_file(path, {"compress/mode": 2})
	return sound
