extends RefCounted
## L'allure de chaque poste de travail (work_view.gd, resident_view.gd). Ajouter un métier :
## une entrée dans JOBS (creatures/routine_catalog.gd), son lieu dans world/work_spots.gd et
## une entrée ici.
##
## prop : ce qui est posé au sol, à « ahead » mètres devant le poste ; tool : ce qu'il tient.
## hands [droite, gauche], weapon (inclinaison de l'outil, rad) et lean (buste) : deux poses,
## « low » et « high ». beat : secondes par coup (0 : lent balancement) ; impact : part du
## battement où l'outil touche (étincelles et son), -1 : jamais.
const WORK := {
	"forge": {"prop": "forge", "ahead": 0.75, "tool": "hammer", "beat": 1.3, "impact": 0.62,
			"low": {"hands": [Vector3(0.22, 1.02, -0.50), Vector3(-0.16, 1.0, -0.46)], "weapon": -0.25,
					"lean": -0.24},
			"high": {"hands": [Vector3(0.38, 1.55, -0.12), Vector3(-0.16, 1.0, -0.46)], "weapon": 1.35,
					"lean": -0.05}},
	"shore": {"prop": "basket", "ahead": -0.1, "tool": "rod", "beat": 0.0, "impact": -1.0,
			"low": {"hands": [Vector3(0.18, 1.10, -0.38), Vector3(-0.02, 0.98, -0.26)], "weapon": 0.28,
					"lean": -0.08},
			"high": {"hands": [Vector3(0.18, 1.14, -0.38), Vector3(-0.02, 0.98, -0.26)], "weapon": 0.36,
					"lean": -0.08}},
}
const SWAY_SPEED := 1.3 ## rad/s du balancement quand « beat » vaut 0


## Part de la pose haute à cet instant : 0 à 1.
static func lift(entry: Dictionary, clock: float) -> float:
	var beat: float = entry.beat
	if beat <= 0.0:
		return 0.5 + 0.5 * sin(clock * SWAY_SPEED)
	# Lever lent, frappe sèche.
	var at := fposmod(clock / beat, 1.0)
	var top: float = entry.impact - 0.14
	return smoothstep(0.0, top, at) if at < top else 1.0 - smoothstep(top, entry.impact, at)
