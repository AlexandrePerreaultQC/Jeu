extends RefCounted
## Joue les voix des habitants, syllabe après syllabe (src/dialogue/voice.gd les calcule).
## Peu de voix à la fois : la plus importante puis la plus proche passent.
##
## Une voix : {id, priority, syllables, where : () -> Vector3 (INF : elle se tait),
## loud : () -> float (facteur de volume)}.

const Rules := preload("res://src/dialogue/voice_rules.gd")
const Voice := preload("res://src/dialogue/voice.gd")
const SoundPlayer := preload("res://src/audio/sound_player.gd")

const SOUND := "talk" ## son du catalogue : une variante par syllabe

var _player: SoundPlayer
var _voices: Array[Dictionary] = [] ## {voice, next, time, end}


func setup(player: SoundPlayer) -> void:
	_player = player


func count() -> int:
	return _voices.size()


func speaking(id: int) -> bool:
	return _voices.any(func(v: Dictionary) -> bool: return v.voice.id == id)


func clear() -> void:
	_voices.clear()


## Vrai si la voix est prise : à portée, et une place pour elle.
func start(voice: Dictionary) -> bool:
	var pos: Vector3 = voice.where.call()
	if pos == Vector3.INF or voice.syllables.is_empty() \
			or _player.listener.distance_to(pos) >= Rules.RANGE:
		return false
	_voices = _voices.filter(func(v: Dictionary) -> bool: return v.voice.id != voice.id)
	if _voices.size() >= Rules.MAX_VOICES:
		var weakest := 0
		for k in range(1, _voices.size()):
			if _beats(_voices[weakest].voice, _voices[k].voice):
				weakest = k
		if not _beats(voice, _voices[weakest].voice):
			return false
		_voices.remove_at(weakest)
	var made := {"voice": voice, "next": 0, "time": 0.0, "end": Voice.seconds(voice.syllables)}
	_voices.append(made)
	_advance(made) # la première syllabe part tout de suite, avec la bulle
	return true


func tick(delta: float) -> void:
	for k in range(_voices.size() - 1, -1, -1):
		var v := _voices[k]
		v.time += delta
		if not v.voice.where.is_valid() or not _advance(v) or v.time >= v.end:
			_voices.remove_at(k)


## a passe-t-elle avant b ?
func _beats(a: Dictionary, b: Dictionary) -> bool:
	if a.priority != b.priority:
		return a.priority > b.priority
	var pa: Vector3 = a.where.call()
	var pb: Vector3 = b.where.call()
	return pb == Vector3.INF or _player.listener.distance_to(pa) < _player.listener.distance_to(pb)


## Joue les syllabes dont l'heure est venue ; faux si la voix doit se taire.
func _advance(v: Dictionary) -> bool:
	var pos: Vector3 = v.voice.where.call()
	if pos == Vector3.INF:
		return false
	var syllables: Array = v.voice.syllables
	while v.next < syllables.size() and float(syllables[v.next].at) <= v.time:
		var s: Dictionary = syllables[v.next]
		v.next += 1
		if v.time - float(s.at) <= Rules.LATE:
			_player.play(SOUND, pos, float(s.gain) * float(v.voice.loud.call()), 1.0, s.pitch, s.sound)
	return true
