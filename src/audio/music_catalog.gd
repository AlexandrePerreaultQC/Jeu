extends RefCounted
## Les morceaux enregistrés (assets/music/, sources dans docs/credits.md) et quand ils
## jouent. Changer une musique = changer une ligne ici. Aucun nœud.

const DIR := "res://assets/music/"

## Situation -> {tracks : fichiers joués tour à tour, loop : faux = une seule fois,
## volume : dB, fade : secondes de fondu à l'entrée, fallback : air de tunes.gd fabriqué si
## le fichier manque}. Un seul fichier : il tourne en boucle. Plusieurs : ils s'enchaînent
## (chain) ou changent à chaque retour de la situation.
const MOODS := {
	"menu": {"tracks": ["menu"], "fallback": 2},
	"day": {"tracks": ["day_meadow", "day_harvest"], "chain": true, "volume": -3.0, "fade": 4.0,
			"fallback": 6},
	"night": {"tracks": ["night"], "volume": -3.0, "fade": 4.0, "fallback": 2},
	"combat": {"tracks": ["combat_1", "combat_2"], "fade": 0.6, "fallback": 5},
	"boss": {"tracks": ["boss"], "fade": 0.8, "fallback": 5},
	"dragon": {"tracks": ["dragon"], "fade": 0.8, "fallback": 5},
	"final": {"tracks": ["final"], "fallback": 3},
	"victory": {"tracks": ["victory"], "loop": false, "fade": 0.2, "fallback": 0},
	"defeat": {"tracks": ["defeat"], "loop": false, "fade": 0.4, "fallback": 2},
}

## Musique propre à un boss (type de creature_catalog.gd -> fichier). Elle remplace celle de la
## situation « boss » ou « dragon » ; un boss sans entrée garde le morceau de la situation.
const BOSS_TRACKS := {
	"troll": "boss_troll",
	"troll_epaves": "boss_troll",
	"troll_clochers": "boss_troll",
	"sorcerer": "boss_sorcerer",
	"sorcerer_raven": "boss_sorcerer",
	"cursed_knight": "boss_cursed_knight",
	"knight_thorns": "boss_cursed_knight",
	"knight_swords": "boss_cursed_knight",
	"magma_golem": "boss_magma_golem",
	"mist_dragon": "boss_mist_dragon",
	"aurora_dragon": "boss_mist_dragon",
	"hill_dragon": "boss_mist_dragon",
	"lord": "boss_lord",
}
const BOSS_MOODS := ["boss", "dragon"] ## les situations qui ont un boss pour thème

## Enregistrements des airs du musicien et du luth, dans l'ordre de Tunes.TUNES.
const TUNE_FILES: Array[String] = ["tavern_inn", "tavern_dance", "tavern_lament",
		"tavern_market", "lute_bard", "lute_rejoicing", "lute_feast"]

const VOLUME := -9.0          ## dB de toute la musique d'accompagnement, sous les effets
const FADE := 2.0             ## secondes, sauf « fade » de la situation
const COMBAT_HOLD := 9.0      ## secondes de musique de combat après le dernier coup
const BOSS_NEAR := 32.0       ## mètres : un boss aussi proche, et en plein combat, s'entend
const DRAGON_NEAR := 60.0
const BOSS_HOLD := 4.0        ## secondes gardées quand le boss lâche un instant sa cible
const DUCK_WITHIN := 30.0     ## mètres d'un musicien : la musique d'accompagnement se tait
const NIGHT_FROM := 0.6       ## part de nuit à partir de laquelle la nuit s'entend
const FOES := ["hunter", "guard", "defend", "escort"] ## tempéraments qui font un combat


static func path(track: String) -> String:
	return DIR + track + ".ogg"


## Les morceaux d'une situation ; theme : le type du boss combattu, "" sinon.
static func tracks(situation: String, theme := "") -> Array:
	if situation in BOSS_MOODS and BOSS_TRACKS.has(theme):
		return [BOSS_TRACKS[theme]]
	return MOODS[situation].tracks


## Le morceau enregistré, ou null s'il manque.
static func recording(track: String, loop: bool) -> AudioStream:
	if not ResourceLoader.exists(path(track)):
		return null
	var sound := load(path(track)) as AudioStreamOggVorbis
	if sound != null:
		sound.loop = loop
	return sound


## La situation, d'après ce qu'on sait. facts : playing (une île et une partie), landing,
## over, won, alive, dragon, boss, combat, final, night.
static func mood(facts: Dictionary) -> String:
	if not facts.get("playing", false):
		return "day" if facts.get("island", false) else "menu"
	if facts.get("won", false):
		return "victory"
	if facts.get("over", false) or not facts.get("alive", true):
		return "defeat"
	if facts.get("landing", false):
		return "menu"
	for key: String in ["dragon", "boss", "combat", "final"]:
		if facts.get(key, false):
			return key
	return "night" if facts.get("night", 0.0) >= NIGHT_FROM else "day"
