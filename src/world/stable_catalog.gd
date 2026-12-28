extends RefCounted
## Les écuries : tout ce qui se règle. Le bâtiment (murs, stalles, foin) est l'entrée
## « stable » de home_catalog.gd ; stable_plan.gd les pose, population.gd y met les chevaux.

const KIND := "stable"
## Emplacements essayés près d'une ferme : [position (repère de la ferme), rotation]. La porte
## regarde la cour.
const FARM_SPOTS := [[Vector2(33, 0), -PI * 0.5], [Vector2(-32, 1), PI * 0.5], [Vector2(32, -13), -PI * 0.5],
		[Vector2(-32, 14), PI * 0.5], [Vector2(-31, -14), PI * 0.5], [Vector2(32, 14), -PI * 0.5],
		[Vector2(0, -34), 0.0], [Vector2(36, 0), -PI * 0.5], [Vector2(-36, 0), PI * 0.5]]
## Aucun ne convient (bois, chemin d'un départ) : tout le tour de la ferme, à ces distances (m).
const FARM_OUT := [30.0, 34.0, 38.0, 42.0, 44.0]
## Près d'un village : distances essayées (m) au-delà de son rayon, porte vers le puits.
const VILLAGE_OUT := [-6.0, 4.0, 14.0, 26.0, 40.0]
const VILLAGE_TURNS := 24    ## directions essayées à chaque distance
const MARGIN := 2.0          ## m libres tout autour : on en fait le tour, aucun chemin n'est coupé
const FRONT := 4.0           ## m libres de plus devant la porte, où attendent les chevaux
const BUILDING_GAP := 3.0    ## m de tout bâtiment ou décor
const ROAD_GAP := 5.0
const RIVER_GAP := 6.0
const SPREAD := 1.4          ## dénivelé toléré (m) avant d'aplanir
const WAY_REACH := 200.0     ## m : longueur des chemins départ-butin qu'on laisse libres
const SKIRT := 6.0           ## talus autour du replat
## Chevaux attachés devant : les barres (repère de l'écurie), et [au moins, au plus].
const HITCH := [Vector2(-3.6, 3.9), Vector2(3.6, 3.9)]
const HORSES := [1, 2]
## Recul (m) de chaque monture devant sa barre : assez pour brouter sans y passer la tête (test « races »).
const BACK := {"pony": 1.5, "horse": 1.9, "courser": 1.95, "warhorse": 2.1}
const TETHER := 0.0          ## promenade (m) d'un cheval attaché
## Les meilleures montures ne se trouvent que dans les écuries les plus proches du centre
## (le château) : aucune en liberté (creature_catalog.gd, WILDLIFE).
const BEST := ["courser", "warhorse"]
const BEST_STABLES := 3
## Les autres écuries : la monture de la zone (« inland » jusqu'à « to »).
const MOUNTS := [
	{"to": 0.27, "kinds": ["pony"]},
	{"to": 1.0, "kinds": ["horse"]},
]


static func mounts(inland: float) -> Array:
	for line: Dictionary in MOUNTS:
		if inland <= line.to:
			return line.kinds
	return MOUNTS[-1].kinds


## Les numéros des écuries qui ont les meilleures montures.
static func best(stables: Array) -> Array:
	var order := range(stables.size())
	order.sort_custom(func(a: int, b: int) -> bool:
		return stables[a].pos.length_squared() < stables[b].pos.length_squared())
	return order.slice(0, BEST_STABLES)
