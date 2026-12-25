extends RefCounted
## Les airs de musique : des notes, rien d'autre. Ajouter un air = ajouter une entrée à TUNES
## (le son est fabriqué par music_library.gd, le serveur n'en lit que les numéros et la durée).
## Toutes les mélodies ont été composées pour ce jeu.
##
## who : « tavern » (le répertoire du musicien) ou « traveller » (le luth d'un joueur). C'est la clé
## « plays » du musicien (creature_catalog.gd) et de l'instrument (rules.gd).
## bpm : temps par minute. melody, bass : suites « note:durée » en temps (C4 : do du milieu,
## # : dièse, - : silence) ; « | » sépare les mesures, pour la lecture seulement. Les deux voix
## durent le même nombre de temps : l'air se joue en boucle.

const TUNES: Array[Dictionary] = [
	{"name": "La ronde des tonneaux", "who": "tavern", "bpm": 112.0,
		"melody": "D4:1 F4:0.5 G4:0.5 A4:1 A4:1 | C5:1 B4:0.5 A4:0.5 G4:1 E4:1 | F4:1 G4:0.5 A4:0.5 B4:1 G4:1 | A4:1.5 G4:0.5 E4:2 | D5:1 C5:0.5 B4:0.5 A4:1 F4:1 | G4:0.5 A4:0.5 B4:0.5 C5:0.5 D5:1 B4:1 | A4:1 G4:0.5 F4:0.5 E4:1 C4:1 | D4:3 -:1",
		"bass": "D3:2 A3:2 | C3:2 G3:2 | D3:2 G3:2 | A2:2 A3:2 | D3:2 F3:2 | G3:2 G2:2 | A2:2 C3:2 | D3:2 A2:2"},
	{"name": "Le saut du meunier", "who": "tavern", "bpm": 300.0,
		"melody": "G4:2 B4:1 D5:2 B4:1 | C5:2 A4:1 F4:2 A4:1 | G4:2 B4:1 D5:1 E5:1 F5:1 | E5:2 C5:1 D5:3 | F5:2 D5:1 E5:2 C5:1 | D5:2 B4:1 C5:2 A4:1 | B4:1 C5:1 D5:1 C5:1 A4:1 F4:1 | G4:3 G4:2 -:1",
		"bass": "G3:3 D3:3 | F3:3 C3:3 | G3:3 B2:3 | C3:3 D3:3 | D3:3 C3:3 | G3:3 F3:3 | G3:3 F3:3 | G2:3 D3:3"},
	{"name": "La complainte du passeur", "who": "tavern", "bpm": 88.0,
		"melody": "A4:2 B4:1 | C5:2 E5:1 | D5:1 C5:1 B4:1 | A4:3 | E5:2 F#5:1 | G5:1 F#5:1 E5:1 | D5:2 B4:1 | A4:3 | C5:1.5 B4:0.5 A4:1 | G4:2 E4:1 | F#4:1 G4:1 B4:1 | E4:3 | A4:1 C5:1 E5:1 | D5:2 C5:1 | B4:1 A4:1 G4:1 | A4:3",
		"bass": "A2:1 E3:1 A3:1 | C3:1 G3:1 C4:1 | G2:1 D3:1 G3:1 | A2:1 E3:1 A3:1 | C3:1 G3:1 C4:1 | E3:1 B3:1 E4:1 | G2:1 D3:1 G3:1 | A2:1 E3:1 A3:1 | A2:1 E3:1 A3:1 | C3:1 G3:1 C4:1 | D3:1 A3:1 D4:1 | E3:1 B3:1 E3:1 | A2:1 E3:1 A3:1 | D3:1 A3:1 D4:1 | E3:1 B3:1 E3:1 | A2:3"},
	{"name": "Le marché du lundi", "who": "tavern", "bpm": 128.0,
		"melody": "A4:0.5 A4:0.5 F#4:0.5 A4:0.5 D5:1 D5:1 | C5:0.5 B4:0.5 A4:0.5 G4:0.5 A4:2 | A4:0.5 A4:0.5 F#4:0.5 A4:0.5 D5:1 E5:1 | F#5:0.5 E5:0.5 D5:0.5 C5:0.5 D5:2 | G4:1 B4:0.5 D5:0.5 C5:1 E5:1 | D5:0.5 C5:0.5 B4:0.5 A4:0.5 B4:1 G4:1 | F#4:0.5 G4:0.5 A4:0.5 B4:0.5 C5:1 E4:1 | F#4:1 E4:1 D4:2",
		"bass": "D3:1 A3:1 D3:1 A3:1 | C3:1 G3:1 D3:1 A3:1 | D3:1 A3:1 D3:1 A3:1 | D3:1 C3:1 D3:2 | G2:1 D3:1 C3:1 G3:1 | G2:1 D3:1 G2:1 D3:1 | D3:2 C3:2 | D3:1 A2:1 D3:2"},
	{"name": "L'air du voyageur", "who": "traveller", "bpm": 100.0,
		"melody": "D4:1 A4:2 | G4:1 F4:1 E4:1 | F4:1 G4:1 A4:1 | D4:3 | F4:1 C5:2 | B4:1 A4:1 G4:1 | A4:1 F4:1 E4:1 | D4:3",
		"bass": "D3:3 | C3:3 | D3:3 | A2:3 | F3:3 | G3:3 | A2:3 | D3:3"},
	{"name": "La gigue du vagabond", "who": "traveller", "bpm": 280.0,
		"melody": "A4:2 C5:1 E5:2 C5:1 | D5:2 B4:1 G4:3 | A4:2 C5:1 E5:1 F#5:1 G5:1 | E5:3 D5:2 -:1 | C5:2 E5:1 D5:2 B4:1 | C5:1 B4:1 A4:1 G4:2 E4:1 | A4:1 B4:1 C5:1 D5:1 B4:1 G4:1 | A4:3 A4:2 -:1",
		"bass": "A2:3 E3:3 | G2:3 D3:3 | A2:3 C3:3 | C3:3 D3:3 | C3:3 G2:3 | A2:3 E3:3 | A2:3 G2:3 | A2:3 E3:3"},
	{"name": "La veillée au feu", "who": "traveller", "bpm": 76.0,
		"melody": "B4:2 A4:1 G4:1 | D4:3 E4:1 | F4:2 A4:1 C5:1 | B4:4 | D5:2 C5:1 B4:1 | A4:2 F4:1 A4:1 | G4:1 A4:1 B4:1 A4:1 | G4:4",
		"bass": "G2:2 D3:2 | B2:2 G2:2 | F2:2 C3:2 | G2:2 D3:2 | G2:2 D3:2 | F2:2 C3:2 | E3:2 D3:2 | G2:4"},
	# La vidéo d'intro (src/intro/film.gd) : 25 mesures de 4 temps, la durée du film.
	{"name": "Le chant du départ", "who": "intro", "bpm": 136.0,
		"melody": "D4:2 A4:2 | G4:1 F4:1 E4:2 | F4:2 C5:2 | A4:4 | D5:2 C5:1 A4:1 | G4:1 A4:1 F4:2 | D4:0.5 E4:0.5 F4:0.5 G4:0.5 A4:1 D5:1 | C5:0.5 A4:0.5 G4:0.5 E4:0.5 F4:1 A4:1 | D5:0.5 D5:0.5 C5:0.5 A4:0.5 D5:1 F5:1 | E5:0.5 C5:0.5 A4:0.5 G4:0.5 A4:2 | D4:0.5 D4:0.5 F4:0.5 D4:0.5 G#4:1 A4:1 | A#4:0.5 A4:0.5 G4:0.5 E4:0.5 C#4:2 | D4:0.5 D4:0.5 F4:0.5 D4:0.5 A4:1 A#4:1 | A4:0.5 G4:0.5 F4:0.5 E4:0.5 D4:2 | C#4:1 E4:1 A4:2 | F4:2 A4:2 | C5:2 F5:2 | E5:1 D5:1 C5:2 | D5:4 | D5:1 E5:1 F5:1 G5:1 | A5:2 F5:2 | G5:1 F5:1 E5:1 C5:1 | D5:1 A4:1 D5:1 F5:1 | A5:2 G5:1 E5:1 | D5:4",
		"bass": "D3:4 | C3:4 | F3:2 C3:2 | D3:2 A2:2 | A#2:2 F3:2 | C3:2 F3:2 | D3:1 A3:1 D3:1 A3:1 | C3:1 G3:1 F3:1 C3:1 | D3:1 A3:1 A#2:1 F3:1 | C3:1 G3:1 A2:1 E3:1 | D3:0.5 D3:0.5 D3:1 D3:0.5 D3:0.5 D3:1 | G2:1 D3:1 A2:1 E3:1 | D3:0.5 D3:0.5 D3:1 D3:0.5 D3:0.5 D3:1 | G2:1 A2:1 D3:2 | A2:4 | F3:2 C3:2 | A2:2 F3:2 | C3:2 E3:2 | A#2:2 D3:2 | A#2:2 C3:2 | D3:1 A3:1 D3:1 A3:1 | C3:1 G3:1 C3:1 G3:1 | A#2:1 F3:1 A#2:1 F3:1 | A2:1 E3:1 A2:1 C#3:1 | D3:4"},
]

const SEMITONES := {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


## Numéros des airs d'un répertoire.
static func of(who: String) -> PackedInt32Array:
	var out := PackedInt32Array()
	for k in TUNES.size():
		if TUNES[k].who == who:
			out.append(k)
	return out


## [fréquence en Hz (0 : silence), début en temps, durée en temps] pour une voix.
static func notes(voice: String) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var at := 0.0
	for word in voice.split(" ", false):
		if word == "|":
			continue
		var parts := word.split(":")
		var beats := float(parts[1])
		out.append(Vector3(frequency(parts[0]), at, beats))
		at += beats
	return out


## « A4 » : 440 Hz ; « - » : 0.
static func frequency(note: String) -> float:
	if note == "-":
		return 0.0
	var step: int = SEMITONES[note[0]] + (1 if note.contains("#") else 0)
	var octave := int(note.right(1))
	return 440.0 * pow(2.0, (step - 9) / 12.0 + octave - 4)


static func beats(voice: String) -> float:
	var all := notes(voice)
	return 0.0 if all.is_empty() else all[-1].y + all[-1].z


## Durée d'une boucle, en secondes.
static func seconds(tune: int) -> float:
	return beats(TUNES[tune].melody) * 60.0 / float(TUNES[tune].bpm)
