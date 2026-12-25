extends RefCounted
## La voix des habitants, un charabia fabriqué par le code : tous ses réglages. La suite de
## syllabes d'une réplique se calcule dans voice.gd, elle se joue dans src/audio/talk_voice.gd.

const MAX_VOICES := 2        ## habitants qu'on entend parler à la fois, au plus
const OVERLAP := 2           ## syllabes d'une même voix qui peuvent se chevaucher
const VOLUME := -16.0        ## décibels, sous les pas et les armes
const RANGE := 18.0          ## portée (m)
const PRIORITY := -1         ## sous tous les autres sons : la voix cède toujours sa place
const FIGHT_GAIN := 0.35     ## volume d'une voix (hors cri) pendant que je me bats
const LATE := 0.2            ## après un à-coup, une syllabe en retard de plus est sautée

# --- Les syllabes, fabriquées une fois -----------------------------------------------
const SYLLABLE_SECONDS := 0.16
const F0 := 165.0            ## hauteur de base (Hz), avant celle de chacun
const PEAK := 0.45
const VOWEL_AT := 0.02       ## la voyelle entre après l'attaque de la consonne
## Voyelle -> résonances [Hz, finesse, gain].
const VOWELS := {
	"a": [[730.0, 5.0], [1090.0, 6.0, 0.6]],
	"e": [[500.0, 5.0], [1750.0, 7.0, 0.45]],
	"i": [[320.0, 4.0], [2200.0, 8.0, 0.35]],
	"o": [[480.0, 5.0], [850.0, 6.0, 0.6]],
	"u": [[340.0, 4.0], [750.0, 6.0, 0.5]],
}
## Consonne -> attaque douce (une couche de synth.gd).
const ONSETS := {
	"m": {"src": "tri", "f": 165.0, "len": 0.05, "lp": 380.0, "a": 0.012, "r": 0.015, "gain": 0.6},
	"n": {"src": "tri", "f": 165.0, "len": 0.045, "lp": 650.0, "a": 0.01, "r": 0.015, "gain": 0.5},
	"b": {"src": "sine", "f": [230.0, 120.0], "len": 0.035, "a": 0.005, "r": 0.015, "gain": 0.6},
	"d": {"len": 0.025, "bp": [[1900.0, 2.0]], "a": 0.004, "r": 0.012, "gain": 0.4},
	"g": {"len": 0.03, "bp": [[1100.0, 2.5]], "a": 0.005, "r": 0.014, "gain": 0.45},
	"l": {"src": "tri", "f": 165.0, "len": 0.05, "lp": [500.0, 1500.0], "a": 0.015, "r": 0.02, "gain": 0.45},
	"v": {"len": 0.05, "hp": 1400.0, "lp": 4000.0, "a": 0.02, "r": 0.02, "gain": 0.12},
}
## Les syllabes du charabia : [consonne, voyelle].
const SYLLABLES: Array = [["m", "a"], ["b", "o"], ["l", "i"], ["n", "e"], ["d", "a"], ["v", "u"],
		["g", "o"], ["m", "i"], ["l", "a"], ["b", "e"], ["n", "o"], ["d", "u"]]

# --- La mélodie d'une réplique -------------------------------------------------------
const SIGNS_PER_SYLLABLE := 3.2
const MIN_SYLLABLES := 2
const MAX_SYLLABLES := 14
const STEP := 0.17           ## secondes entre deux syllabes, au débit 1
const MAX_SECONDS := 2.6     ## la voix ne dure jamais plus
const BUBBLE_MARGIN := 0.4   ## ... et finit au moins ceci avant que la bulle s'efface
const DECLINE := 0.07        ## la hauteur descend d'autant au fil d'un membre de phrase
const NAME_PITCH := 0.05     ## part de hauteur propre au prénom
const NAME_PACE := 0.1       ## part de débit propre au prénom
const PITCH_MIN := 0.6
const PITCH_MAX := 2.6
## Ponctuation -> silence après (s).
const PAUSES := {",": 0.13, ";": 0.16, ":": 0.16, ".": 0.2, "?": 0.22, "!": 0.2, "…": 0.34}
## Fin d'un membre de phrase : facteurs de hauteur de ses dernières syllabes.
const ENDINGS := {
	"?": [1.12, 1.35],
	"!": [1.08, 0.96],
	".": [0.96, 0.88],
	"…": [0.95, 0.9],
	",": [1.02, 1.05],
	";": [1.02, 1.05],
	":": [1.02, 1.05],
}
## Un membre qui finit par « ! » : plus fort, plus vif, plus haut.
const EXCLAIM := {"gain": 1.2, "pace": 1.15, "pitch": 1.06}
const TRAILING_PACE := 0.8   ## « … » : la voix traîne

## Émotion -> hauteur, débit, volume (part de VOLUME, 1 au plus), tremblement de hauteur.
const EMOTIONS := {
	"calm": {"pitch": 1.0, "pace": 1.0, "gain": 0.7, "shake": 0.0},
	"joy": {"pitch": 1.06, "pace": 1.1, "gain": 0.8, "shake": 0.03},
	"cry": {"pitch": 1.18, "pace": 1.15, "gain": 1.0, "shake": 0.0},
	"fear": {"pitch": 1.14, "pace": 1.25, "gain": 0.75, "shake": 0.09},
	"anger": {"pitch": 0.9, "pace": 1.05, "gain": 0.95, "shake": 0.0},
}
const DEFAULT_EMOTION := "calm"
## Situation (talk_rules.gd) -> émotion. Les autres sont calmes.
const SITUATION_EMOTIONS := {
	"theft": "cry", "assault": "cry", "wanted": "cry",
	"warn_chest": "anger", "warn_weapon": "anger",
	"fear": "fear", "fight": "fear", "mist": "fear",
	"welcome": "joy", "hail": "joy", "after_trade": "joy", "crown": "joy", "music": "joy",
}

# --- La bulle pendant qu'on parle ------------------------------------------------------
const BOUNCE_PIXELS := 3.0   ## petit saut de la bulle à chaque syllabe
const BOUNCE_SECONDS := 0.12


## Les couches de synth.gd de la syllabe n° k.
static func layers(k: int) -> Array:
	var parts: Array = SYLLABLES[k % SYLLABLES.size()]
	var formants: Array = VOWELS[parts[1]]
	var span := SYLLABLE_SECONDS - VOWEL_AT
	return [
		ONSETS[parts[0]],
		{"src": "saw", "f": F0, "at": VOWEL_AT, "len": span, "bp": formants, "a": 0.02, "r": 0.06},
		{"src": "tri", "f": F0, "at": VOWEL_AT, "len": span, "lp": 900.0, "a": 0.02, "r": 0.06, "gain": 0.4},
	]
