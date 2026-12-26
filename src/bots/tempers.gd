extends RefCounted
## Tempéraments des bots : ce que chacun fait volontiers. Données seulement ; tactics.gd les
## applique. Un tempérament de plus est une entrée de plus. L'habileté (bot_skill) est à part :
## elle règle la qualité des gestes, le tempérament règle les choix.
##
## share : poids au tirage ; ambush, flank : chance, par adversaire, de l'attendre dans une
## cachette ou de le prendre à revers ; outnumbered : PV sous lesquels il rompt face à
## plusieurs ; pinned : PV sous lesquels il se met à l'abri d'un tireur auquel il ne peut
## répondre ; low : secondes caché après une fuite.
const TEMPERS := {
	"bold": {"share": 0.35, "ambush": 0.10, "flank": 0.40, "outnumbered": 35.0, "pinned": 25.0, "low": 4.0},
	"sly": {"share": 0.35, "ambush": 0.70, "flank": 0.90, "outnumbered": 60.0, "pinned": 60.0, "low": 8.0},
	"careful": {"share": 0.30, "ambush": 0.40, "flank": 0.60, "outnumbered": 75.0, "pinned": 70.0, "low": 11.0},
}


static func draw(rng: RandomNumberGenerator) -> String:
	var total := 0.0
	for key: String in TEMPERS:
		total += TEMPERS[key].share
	var left := rng.randf() * total
	for key: String in TEMPERS:
		left -= TEMPERS[key].share
		if left <= 0.0:
			return key
	return TEMPERS.keys()[-1]
