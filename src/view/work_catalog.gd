extends RefCounted
## L'allure de chaque poste de travail (work_view.gd, resident_view.gd). Ajouter un métier :
## une entrée dans JOBS (creatures/routine_catalog.gd), son lieu dans world/work_spots.gd et
## une entrée ici. Les outils et ce qui est posé : tools/concepts/ia/habitants/outils.py.
##
## prop : ce qui est posé au sol, à sa hauteur, à « ahead » mètres devant lui ; tilts : cela penche avec
## le sol. mark : le point qu'il frappe, dans le repère de ce qui est posé (étincelles et son) ; ses
## mains suivent s'il s'est arrêté un peu à côté.
## gaze : son regard, vers le bas (rad). tool : ce que tient sa main droite ; elbow : vers où pointe son
## coude ; « low » et « high », deux poses : hand, weapon (inclinaison de l'outil, rad) et lean (buste).
## left : sa main gauche, qui ne bouge pas : at, elbow, tool, et to, le point que touche ce qu'elle
## tient. Les mains sont dans le repère du modèle. beat : secondes par coup (0 : lent balancement) ;
## impact : part du battement où l'outil touche, -1 : jamais.
const WORK := {
	"forge": {"prop": "poste_forge", "ahead": 0.62, "mark": Vector3(0.07, 0.815, 0.0), "beat": 1.3, "impact": 0.62,
			"tool": "marteau_forge", "elbow": Vector3(0.6, -0.9, 0.3), "gaze": -0.50,
			"low": {"hand": Vector3(0.07, 0.93, -0.278), "weapon": -0.10, "lean": -0.30},
			"high": {"hand": Vector3(0.33, 1.50, -0.25), "weapon": 1.15, "lean": -0.10},
			"left": {"tool": "tenailles_forge", "at": Vector3(-0.19, 0.925, -0.315), "to": Vector3(0.07, 0.809, -0.62), "elbow": Vector3(-0.8, -0.5, 0.6)}},
	"shore": {"prop": "poste_peche", "ahead": -0.1, "tilts": true, "beat": 0.0, "impact": -1.0,
			"tool": "canne_peche", "elbow": Vector3(0.6, -0.8, 0.5), "gaze": -0.12,
			"low": {"hand": Vector3(0.27, 1.08, -0.33), "weapon": 0.28, "lean": -0.02},
			"high": {"hand": Vector3(0.27, 1.12, -0.33), "weapon": 0.36, "lean": 0.0},
			"left": {"at": Vector3(-0.26, 0.97, -0.10), "elbow": Vector3(-1.0, 0.0, 0.5)}},
}
const EASE := 0.4      ## secondes pour prendre l'outil et pour le poser
const GAP := 0.12      ## de combien, au plus, ses mains suivent le point qu'il frappe (m)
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


## De combien le point qu'il frappe est ailleurs que prévu ; at : où il est, dans le repère du modèle.
static func gap(entry: Dictionary, at: Vector3) -> Vector3:
	return Vector3.ZERO if not entry.has("mark") else (at - (entry.mark as Vector3) + Vector3(0, 0, entry.ahead)).limit_length(GAP)
