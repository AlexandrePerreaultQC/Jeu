extends RefCounted
## Les airs (tunes.gd) fabriqués en sons : des cordes pincées (Karplus-Strong), sans aucun
## fichier. Rien n'est calculé au démarrage : un air est fabriqué dans un fil à part la
## première fois qu'on l'entend, puis gardé.

const Synth := preload("res://src/audio/synth.gd")
const Tunes := preload("res://src/audio/tunes.gd")

const RATE := 22050
const RING := 1.7        ## secondes pour qu'une corde libre perde 60 dB
const TAIL := 0.9        ## une note résonne encore d'autant après sa durée
const LONGEST := 2.2     ## secondes, au plus, par note
const RELEASE := 0.12    ## la fin d'une note est fondue
const BASS_GAIN := 0.55
const COURSE := 1.004    ## le luth a des cordes doubles, à peine désaccordées
const BODY := [[190.0, 2.0, 0.5], [430.0, 3.0, 0.3], [1900.0, 2.0, 0.12]] ## la caisse
const LOUDNESS := 0.12   ## niveau efficace d'une boucle
const KNEE := 0.55       ## au-dessus, les crêtes sont arrondies sans dépasser Synth.TOP
const SOFTNESS := 0.36   ## du pincement : 1 = claquant, 0,1 = feutré

var _streams := {}       ## numéro d'air -> AudioStreamWAV
var _tasks := {}         ## numéro d'air -> tâche en cours
var _lock := Mutex.new()


## Le son d'un air s'il est prêt, sinon null (et sa fabrication est lancée).
func stream(tune: int) -> AudioStreamWAV:
	_lock.lock()
	var found: AudioStreamWAV = _streams.get(tune)
	_lock.unlock()
	if found == null and not _tasks.has(tune):
		_tasks[tune] = WorkerThreadPool.add_task(_build.bind(tune))
	return found


## Attend les fabrications en cours (fermeture du jeu, tests).
func finish() -> void:
	for tune: int in _tasks:
		WorkerThreadPool.wait_for_task_completion(_tasks[tune])
	_tasks.clear()


func _build(tune: int) -> void:
	var made := Synth.wav(render(tune), RATE, true)
	_lock.lock()
	_streams[tune] = made
	_lock.unlock()


## Les échantillons d'une boucle. Les résonances des dernières notes débordent sur le
## début : la boucle se referme sans saut.
static func render(tune: int) -> PackedFloat32Array:
	var entry: Dictionary = Tunes.TUNES[tune]
	var beat := 60.0 / float(entry.bpm)
	var out := PackedFloat32Array()
	out.resize(roundi(Tunes.seconds(tune) * RATE))
	var cache := {}
	for voice: Array in [[entry.melody, 1.0], [entry.bass, BASS_GAIN]]:
		for note: Vector3 in Tunes.notes(voice[0]):
			if note.x <= 0.0:
				continue
			var count := int(minf(note.z * beat + TAIL, LONGEST) * RATE)
			var key := Vector2(note.x, count)
			if not cache.has(key):
				cache[key] = _pluck(note.x, count)
			var gain: float = voice[1] * (1.0 if is_equal_approx(note.y, floorf(note.y)) else 0.85)
			var at := roundi(note.y * beat * RATE)
			var sound: PackedFloat32Array = cache[key]
			for i in sound.size():
				out[(at + i) % out.size()] += sound[i] * gain
	_level(out)
	return out


## Niveau efficace voulu ; les pincements trop vifs sont arrondis sous Synth.TOP.
static func _level(samples: PackedFloat32Array) -> void:
	var sum := 0.0
	for v in samples:
		sum += v * v
	if sum <= 0.0:
		return
	var gain := LOUDNESS / sqrt(sum / samples.size())
	var room := Synth.TOP - KNEE
	for i in samples.size():
		var v := samples[i] * gain
		var over := absf(v) - KNEE
		if over > 0.0:
			v = signf(v) * (KNEE + room * tanh(over / room))
		samples[i] = v


## Une corde pincée, et sa jumelle.
static func _pluck(freq: float, count: int) -> PackedFloat32Array:
	var out := _string(freq, count)
	var twin := _string(freq * COURSE, count)
	for i in count:
		out[i] += twin[i] * 0.5
	var body := Synth._resonate(out, BODY, RATE, 1.0)
	var fade := int(RELEASE * RATE)
	var attack := int(0.004 * RATE)
	for i in count:
		var v := out[i] + body[i]
		if i < attack:
			v *= float(i) / attack
		if i > count - fade:
			v *= float(count - 1 - i) / fade
		out[i] = v
	return out


static func _string(freq: float, count: int) -> PackedFloat32Array:
	var period := RATE / freq
	var first := ceili(period) + 2
	var out := PackedFloat32Array()
	out.resize(count)
	# Le pincement : un bruit adouci, tiré de la hauteur seule, pris à un cinquième de la corde.
	var rng := RandomNumberGenerator.new()
	rng.seed = int(freq * 100.0)
	var soft := 0.0
	var softer := 0.0
	var noise := PackedFloat32Array()
	noise.resize(first)
	for i in first:
		soft += SOFTNESS * (rng.randf() * 2.0 - 1.0 - soft)
		softer += SOFTNESS * (soft - softer)
		noise[i] = softer
	var pick := int(period * 0.2)
	var mean := 0.0
	for i in first:
		out[i] = noise[i] - noise[(i + first - pick) % first]
		mean += out[i] / first
	for i in first:
		out[i] -= mean
	var keep := pow(0.001, period / (RATE * RING)) * 0.5
	var back := period - 0.5 # la moyenne de deux échantillons ajoute un demi-retard
	for i in range(first, count):
		var p := i - back
		var j := int(p)
		var f := p - j
		out[i] = keep * (out[j] * (1.0 - f) + out[j + 1] * f + out[j - 1] * (1.0 - f) + out[j] * f)
	return out
