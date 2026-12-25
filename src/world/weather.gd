extends RefCounted
## Heure et météo d'une partie. Tout découle de deux numéros et du temps écoulé : le
## serveur, les bots et chaque joueur obtiennent la même chose sans rien s'envoyer.

const MatchSettings := preload("res://src/game/match_settings.gd")
const DAY_SECONDS := 840.0    ## durée d'un jour complet, par défaut
const FIRST_HOUR := 8.0       ## la partie commence entre 8 h et 11 h
const LAST_HOUR := 11.0
const DAWN := 5.5
const DUSK := 20.0
const TWILIGHT := 1.5         ## heures entre le plein jour et la pleine nuit
const BLEND := 25.0           ## secondes pour passer d'un temps à l'autre
const PLANNED := 7200.0

## part : chance d'être tiré ; le reste va de 0 à 1.
const KINDS := {
	"clair": {"part": 0.40, "rain": 0.0, "fog": 0.0, "cloud": 0.12},
	"nuages": {"part": 0.20, "rain": 0.0, "fog": 0.08, "cloud": 0.7},
	"pluie": {"part": 0.22, "rain": 0.6, "fog": 0.25, "cloud": 0.9},
	"averse": {"part": 0.08, "rain": 1.0, "fog": 0.4, "cloud": 1.0},
	"brouillard": {"part": 0.10, "rain": 0.0, "fog": 1.0, "cloud": 0.6},
}
## Part de la portée de vue des bots perdue dans chaque condition pleine.
const NIGHT_BLIND := 0.5
const FOG_BLIND := 0.4
const RAIN_BLIND := 0.2
const LEAST_SIGHT := 0.35

var start_hour := 9.0
var day_seconds := DAY_SECONDS
var spells: Array[Dictionary] = [] ## {from, kind}


func setup(island_seed: int, match_seed: int, settings := {}) -> void:
	day_seconds = MatchSettings.value(settings, "day_minutes") * 60.0
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([island_seed, match_seed, "meteo"])
	start_hour = rng.randf_range(FIRST_HOUR, LAST_HOUR)
	spells.clear()
	var t := 0.0
	var last := ""
	while t < PLANNED:
		var kind := ""
		# Jamais deux fois le même temps de suite ; on débarque toujours au sec.
		while kind == "" or kind == last or (t == 0.0 and KINDS[kind].rain > 0.0):
			kind = _draw(rng)
		spells.append({"from": t, "kind": kind})
		last = kind
		t += rng.randf_range(100.0, 220.0)
	# Temps imposé : les numéros de la liste suivent l'ordre de KINDS.
	var forced := MatchSettings.value(settings, "weather")
	if forced > 0:
		spells = [{"from": 0.0, "kind": KINDS.keys()[forced - 1]}]


static func _draw(rng: RandomNumberGenerator) -> String:
	var r := rng.randf()
	for kind: String in KINDS:
		r -= KINDS[kind].part
		if r < 0.0:
			return kind
	return "clair"


func hour_at(time: float) -> float:
	return fposmod(start_hour + time * 24.0 / day_seconds, 24.0)


## 0 en plein jour, 1 en pleine nuit.
static func night_at_hour(hour: float) -> float:
	var h := hour if hour > 12.0 else hour + 24.0
	return smoothstep(DUSK - TWILIGHT * 0.5, DUSK + TWILIGHT * 0.5, h) \
			* (1.0 - smoothstep(24.0 + DAWN - TWILIGHT * 0.5, 24.0 + DAWN + TWILIGHT * 0.5, h))


## {hour, night, rain, fog, cloud, kind}
func at(time: float) -> Dictionary:
	var k := 0
	while k + 1 < spells.size() and spells[k + 1].from <= time:
		k += 1
	var now: Dictionary = KINDS[spells[k].kind]
	var before: Dictionary = KINDS[spells[maxi(k - 1, 0)].kind]
	var t := smoothstep(0.0, BLEND, time - spells[k].from)
	var hour := hour_at(time)
	return {"hour": hour, "night": night_at_hour(hour), "kind": spells[k].kind,
			"rain": lerpf(before.rain, now.rain, t), "fog": lerpf(before.fog, now.fog, t),
			"cloud": lerpf(before.cloud, now.cloud, t)}


## Part de la portée de vue normale qui reste à un bot.
static func sight(sky: Dictionary) -> float:
	return maxf((1.0 - NIGHT_BLIND * sky.night) * (1.0 - FOG_BLIND * sky.fog)
			* (1.0 - RAIN_BLIND * sky.rain), LEAST_SIGHT)
