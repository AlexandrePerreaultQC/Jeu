extends RefCounted
## Réglages du sol : couleurs, facettes et petits détails. Rien ici ne touche à la
## simulation ni aux collisions, sauf les pavés des bourgs (paved) : aucune plante où se
## cacher n'y pousse, et les pas y sonnent sur la pierre.

const IslandData := preload("res://src/world/island_data.gd")

# Couleurs. Le soleil et le ciel les éclaircissent d'un bon tiers à l'écran : les tenir
# un peu plus sombres que ce qu'on veut voir.
const SAND := Color(0.72, 0.61, 0.43)
const SAND_WET := Color(0.56, 0.45, 0.30)
const SEABED := Color(0.56, 0.55, 0.40)
const GRASS := Color(0.35, 0.48, 0.23)
const GRASS_HIGH := Color(0.46, 0.51, 0.25)
const FOREST := Color(0.21, 0.37, 0.18)
const ROCK := Color(0.50, 0.44, 0.39)
const SNOW := Color(0.90, 0.92, 0.95)
const DIRT := Color(0.58, 0.43, 0.27)
const BANK := Color(0.48, 0.40, 0.26)
const PAVING := Color(0.55, 0.50, 0.43)
const SOIL := Color(0.44, 0.30, 0.18)

# Sorte de sol, rangée dans l'alpha de la couleur des sommets (le sol est opaque) : le
# shader y choisit son grain.
const KIND_SAND := 0.0
const KIND_ROCK := 0.25
const KIND_PAVING := 0.5
const KIND_DIRT := 0.75
const KIND_GRASS := 1.0

const ROCK_SLOPE := 0.76      ## en dessous (composante verticale de la normale) : roche
const SHORE_LINE := 0.075     ## part vers l'intérieur où finit le sable
const SHORE_WOBBLE := 0.014   ## irrégularité de cette limite
const SHORE_DRY := 0.022      ## largeur de la bande d'herbe sèche au bord du sable
const WET_HEIGHT := 0.9       ## sous cette altitude, le sable est mouillé
## Écart de clarté entre deux facettes voisines du relief, par sorte de sol (sable, roche,
## pavés, terre, herbe) : la roche garde ses éclats, l'herbe et le sable restent doux.
const FACET_TONE: Array[float] = [0.05, 0.11, 0.07, 0.05, 0.045]

# Chemins : le shader du sol les découpe d'après la distance au milieu du chemin (mètres),
# bousculée par du bruit pour que le bord ne suive pas la grille du relief.
const ROAD_HALF := 3.3        ## demi-largeur d'un chemin de terre
const ROAD_FAR := 12.0        ## distance rangée loin de tout chemin
const ROAD_SOFT := 0.25       ## demi-largeur du fondu au bord
const ROAD_JAG := [1.7, 0.7]  ## avancées et reculs du bord : grands, petits
## Grandes taches douces : teinte qui multiplie l'herbe par endroits, et sa force.
const PATCH_TINT := Color(1.14, 1.03, 0.74)
const PATCH_STRENGTH := 0.55
const PATCH_TONE := 0.09      ## écart de clarté des taches moyennes
## Le sol éclairci la nuit (et à demi au crépuscule) : sans cela, les verts et les sables
## assombris cacheraient mieux un combattant qu'avant.
const NIGHT_LIFT := 0.33

# Grain dessiné par le shader, dans l'ordre des sortes (sable, roche, pavés, terre, herbe) :
# côté d'une petite facette en mètres, écart de clarté, écart de teinte, inclinaison de la
# normale (la facette accroche plus ou moins la lumière).
const GRAIN_SIZE: Array[float] = [0.9, 2.3, 1.5, 0.8, 1.1]
const GRAIN_TONE: Array[float] = [0.035, 0.075, 0.06, 0.06, 0.06]
const GRAIN_TINT: Array[float] = [0.02, 0.03, 0.02, 0.035, 0.07]
const GRAIN_TILT: Array[float] = [0.04, 0.34, 0.08, 0.06, 0.08]

# Pavés dessinés par le shader sur les sols pavés (bourgs riches, places, cour).
const COBBLE_SIZE := Vector2(0.85, 0.6) ## mètres
const COBBLE_TONE := 0.11     ## écart de clarté d'un pavé à l'autre
const COBBLE_JOINT := 0.24    ## assombrissement des joints
const SQUARE_RADIUS := 10.0   ## place pavée autour du puits d'un bourg de l'arrière-pays
const TOWN_PAVING_INSET := 3.0 ## la haute ville est pavée jusqu'à tant de mètres de son bord

# Petits objets posés au sol près du joueur (ground_details.gd). Tous bas (moins de
# 25 cm) et sans collision : ils ne cachent personne et ne gênent aucun pas.
# on : sorte de sol ; shape : « pebble », « shell », « tuft » ou « flower » ;
# every : un essai tous les tant de m² ; size : rayon (ou hauteur) du plus petit au plus grand.
const DETAIL_RANGE := 45.0 ## au-delà, rien n'est dessiné
const DETAIL_CHUNK := 24.0 ## côté d'un morceau, un seul appel de dessin
## every : un essai tous les tant de m² ; « extra » : pas en affichage léger ; « cluster » :
## tant d'objets groupés dans un rayon « spread ».
const DETAILS: Array[Dictionary] = [
	{"on": KIND_GRASS, "shape": "flower", "every": 130.0, "size": [0.10, 0.17], "extra": true,
			"cluster": 7, "spread": 0.9,
			"colors": [Color(0.93, 0.91, 0.82), Color(0.95, 0.80, 0.24), Color(0.66, 0.52, 0.84),
					Color(0.92, 0.55, 0.50)]},
	{"on": KIND_GRASS, "shape": "tuft", "every": 26.0, "size": [0.10, 0.22], "extra": true,
			"cluster": 4, "spread": 0.45,
			"colors": [Color(0.30, 0.47, 0.18), Color(0.41, 0.54, 0.22), Color(0.55, 0.56, 0.26)]},
	{"on": KIND_DIRT, "shape": "pebble", "every": 20.0, "size": [0.03, 0.08], "extra": true,
			"cluster": 4, "spread": 0.5,
			"colors": [Color(0.52, 0.43, 0.32), Color(0.66, 0.58, 0.45)]},
	{"on": KIND_SAND, "shape": "pebble", "every": 40.0, "size": [0.03, 0.08], "extra": true,
			"cluster": 5, "spread": 0.7,
			"colors": [Color(0.60, 0.55, 0.47), Color(0.75, 0.69, 0.58)]},
	{"on": KIND_SAND, "shape": "pebble", "every": 9.0, "size": [0.05, 0.16],
			"colors": [Color(0.55, 0.50, 0.44), Color(0.66, 0.60, 0.50), Color(0.45, 0.40, 0.35)]},
	{"on": KIND_SAND, "shape": "shell", "every": 16.0, "size": [0.06, 0.11],
			"colors": [Color(0.86, 0.82, 0.74), Color(0.80, 0.60, 0.50)]},
	{"on": KIND_SAND, "shape": "tuft", "every": 45.0, "size": [0.12, 0.22],
			"colors": [Color(0.56, 0.55, 0.30), Color(0.66, 0.58, 0.34)]},
	{"on": KIND_GRASS, "shape": "tuft", "every": 7.0, "size": [0.10, 0.20],
			"colors": [Color(0.32, 0.50, 0.19), Color(0.43, 0.56, 0.23), Color(0.52, 0.55, 0.26)]},
	{"on": KIND_GRASS, "shape": "flower", "every": 28.0, "size": [0.10, 0.18],
			"colors": [Color(0.93, 0.91, 0.82), Color(0.95, 0.80, 0.24), Color(0.66, 0.52, 0.84)]},
	{"on": KIND_GRASS, "shape": "pebble", "every": 90.0, "size": [0.08, 0.20],
			"colors": [Color(0.50, 0.47, 0.42)]},
	{"on": KIND_DIRT, "shape": "pebble", "every": 14.0, "size": [0.04, 0.12],
			"colors": [Color(0.50, 0.40, 0.30), Color(0.60, 0.52, 0.40)]},
	{"on": KIND_ROCK, "shape": "pebble", "every": 12.0, "size": [0.10, 0.25],
			"colors": [Color(0.42, 0.38, 0.35), Color(0.55, 0.50, 0.44)]},
]


## Herbe rase autour du joueur, sauf en affichage léger : des touffes toutes pareilles, de la
## couleur du sol sous elles. every : une touffe tous les tant de m² au plus épais ; bare : part
## des prés laissée rase, par taches de « patch » mètres ; tip : ce que gagne le bout du brin.
const LAWN := {"every": 0.6, "bare": 0.28, "patch": 9.0, "blades": 20, "spread": 0.75,
		"height": [0.11, 0.27], "width": 0.032, "range": 38.0, "tip": Color(1.50, 1.38, 1.05),
		"foot": 0.80}


## Ce point (ou à moins de margin) est-il sur les pavés de ce village : la haute ville
## entière, la place du puits d'un bourg de l'arrière-pays ?
static func paved(village: Dictionary, p: Vector2, margin := 0.0) -> bool:
	if village.tier == 3:
		return p.distance_to(village.pos) < float(village.radius) - TOWN_PAVING_INSET + margin
	return village.tier == 2 \
			and p.distance_to(village.pos + IslandData.WELL_OFFSET) < SQUARE_RADIUS + margin
