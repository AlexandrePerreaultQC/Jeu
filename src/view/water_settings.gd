extends RefCounted
## Réglages de l'eau (water_view.gd, shaders/sea, river, wake). Affichage seul : le niveau
## de la mer, les rivières et la nage sont ceux de la simulation. Chaque clé est le nom d'un
## uniform : en ajouter une ici suffit à régler le shader. Longueurs en mètres.

## Communs à la mer et aux rivières.
const COMMON := {
	"foam_color": Color(0.93, 0.97, 0.97),
	"foam_cell": 0.85,       # taille des éclats d'écume
	"detail_near": 45.0,     # au-delà, les facettes s'aplanissent peu à peu…
	"detail_far": 270.0,     # … et disparaissent
	"glint_sharp": 140.0,    # reflet de l'astre : plus grand = plus serré
	"glint_power": 1.3,
	"glint_path": 0.8,       # colonne de reflets vers l'astre, jusqu'à l'horizon
	"reflect_min": 0.04,     # part du ciel reflétée vue de dessus
	"reflect_max": 0.42,     # et au ras de l'eau
	"ripple_cell": 1.1,      # rides de pluie : une par case
	"ripple_range": 45.0,
}

const SEA := {
	"shallow": Color(0.36, 0.83, 0.76),
	"middle": Color(0.10, 0.54, 0.69),
	"deep": Color(0.045, 0.23, 0.43),
	"middle_depth": 2.8,     # profondeur de la couleur du milieu
	"deep_depth": 11.0,
	"facet_size": 3.6,
	"wave_height": 0.20,     # houle dessinée : la surface ne bouge pas
	"wave_tone": 0.32,       # crêtes plus claires, creux plus sombres
	"wave_speed": 1.0,
	"foam_edge": 0.26,       # profondeur sous laquelle le bord est blanc
	"surf_depth": 1.7,       # les rouleaux naissent à cette profondeur…
	"surf_gap": 0.85,        # … à cet écart de profondeur les uns des autres
	"surf_speed": 0.20,
}

const RIVER := {
	"shallow": Color(0.33, 0.61, 0.62),
	"deep": Color(0.10, 0.34, 0.50),
	"full_depth": 0.95,
	"facet_size": 1.7,
	"wave_height": 0.075,
	"wave_tone": 0.30,
	"flow_speed": 1.7,       # mètres par seconde
	"foam_edge": 0.05,
	"streaks": 0.13,         # part des cases qui portent un filet d'écume
	"streak_tone": 0.34,
	"rapids": 0.11,           # part d'écume de l'eau vive dans les fortes pentes
}

## Écume autour des piles de pont.
const WAKE := {
	"foam_color": Color(0.93, 0.97, 0.97),
	"foam_cell": 0.55,
	"flow_speed": 1.7,
}

const PIER_AT := 0.55        ## place des piles, en part de la demi-longueur du pont
const PIER_HALF := 0.3       ## demi-épaisseur d'une pile
const WAKE_SIDE := 1.5       ## l'écume déborde d'autant sur les côtés…
const WAKE_UP := 0.9         ## … en amont…
const WAKE_DOWN := 4.5       ## … et traîne d'autant en aval
const RIVER_MARGIN := 2.4    ## le ruban s'enfonce d'autant dans les berges
