extends RefCounted
## La voix d'une réplique : une suite de syllabes, calculée sans hasard global. Le même
## habitant disant la même réplique a toujours la même voix. On part de la réplique
## française (la clé) : la voix est la même quelle que soit la langue affichée.

const Rules := preload("res://src/dialogue/voice_rules.gd")
const Characters := preload("res://src/dialogue/characters.gd")


static func emotion(situation: String) -> String:
	return Rules.SITUATION_EMOTIONS.get(situation, Rules.DEFAULT_EMOTION)


## who : Characters.of() ; line : la réplique ; shown : secondes d'affichage de la bulle.
## Rend des syllabes {at (s), length (s), pitch, gain, sound (n° dans SYLLABLES)}.
static func of(who: Dictionary, line: String, situation: String, shown: float) -> Array[Dictionary]:
	var feeling: Dictionary = Rules.EMOTIONS[emotion(situation)]
	var character: Dictionary = Characters.TRAITS[who.trait]
	var base: float = float(who.pitch) * float(feeling.pitch) \
			* (1.0 + Rules.NAME_PITCH * _spread([who.name, "pitch"]))
	var pace: float = float(character.pace) * float(feeling.pace) \
			* (1.0 + Rules.NAME_PACE * _spread([who.name, "pace"]))
	var out: Array[Dictionary] = []
	var at := 0.0
	var previous := -1
	for phrase: Dictionary in _phrases(line):
		var exclaimed: bool = phrase.mark == "!"
		var count: int = phrase.count
		var ending: Array = Rules.ENDINGS[phrase.mark]
		for k in count:
			var roll := [line, who.name, out.size()]
			var pitch := base * (1.0 - Rules.DECLINE * float(k) / count) \
					* (1.0 + float(character.lilt) * _spread(roll)) \
					* (1.0 + float(feeling.shake) * (1.0 if k % 2 == 0 else -1.0))
			var gain: float = float(feeling.gain) * (1.0 if k == 0 else 0.9)
			var speed := pace
			var from_end := count - 1 - k
			if from_end < ending.size():
				# La fin suit sa propre courbe, sans la descente ni le hasard : on l'entend.
				pitch = base * float(ending[ending.size() - 1 - from_end])
			if exclaimed:
				pitch *= float(Rules.EXCLAIM.pitch)
				gain *= float(Rules.EXCLAIM.gain)
				speed *= float(Rules.EXCLAIM.pace)
			elif phrase.mark == "…":
				speed *= Rules.TRAILING_PACE
			pitch = clampf(pitch, Rules.PITCH_MIN, Rules.PITCH_MAX)
			var sound := posmod(hash(roll), Rules.SYLLABLES.size())
			if sound == previous:
				sound = (sound + 1) % Rules.SYLLABLES.size()
			previous = sound
			out.append({"at": at, "length": Rules.SYLLABLE_SECONDS / pitch, "pitch": pitch,
					"gain": minf(gain, 1.0), "sound": sound})
			at += Rules.STEP / speed
		at += float(Rules.PAUSES[phrase.mark])
	# Trop long : tout se resserre.
	var limit := minf(Rules.MAX_SECONDS, shown - Rules.BUBBLE_MARGIN)
	var last: Dictionary = out[-1]
	if float(last.at) + float(last.length) > limit:
		var squeeze := (limit - float(last.length)) / float(last.at)
		for syllable in out:
			syllable.at *= squeeze
	return out


## Fin de la dernière syllabe (s).
static func seconds(syllables: Array) -> float:
	return 0.0 if syllables.is_empty() else float(syllables[-1].at) + float(syllables[-1].length)


## Un nombre entre -1 et 1.
static func _spread(key: Array) -> float:
	return float(posmod(hash(key), 2001)) / 1000.0 - 1.0


## Les membres de phrase : {count (syllabes), mark (ponctuation qui le termine)}.
static func _phrases(line: String) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var signs := 0
	var mark := ""
	for c: String in line.replace("...", "…") + " ":
		if Rules.PAUSES.has(c):
			# « ?! » : la question l'emporte.
			if mark != "?":
				mark = c
		elif c.to_lower() != c.to_upper() or c.is_valid_int(): # une lettre ou un chiffre
			if mark != "" and signs > 0:
				found.append({"signs": signs, "mark": mark})
				signs = 0
			mark = ""
			signs += 1
	if signs > 0 or found.is_empty():
		found.append({"signs": signs, "mark": mark if mark != "" else "."})
	var total := 0
	for phrase in found:
		phrase.count = maxi(roundi(float(phrase.signs) / Rules.SIGNS_PER_SYLLABLE), 1)
		total += phrase.count
	if found.size() == 1:
		found[0].count = maxi(found[0].count, Rules.MIN_SYLLABLES)
	# Trop de syllabes : on en retire au membre le plus long.
	while total > Rules.MAX_SYLLABLES:
		var longest := found[0]
		for phrase in found:
			if phrase.count > longest.count:
				longest = phrase
		if longest.count <= 1:
			found.pop_back()
		else:
			longest.count -= 1
		total -= 1
	return found
