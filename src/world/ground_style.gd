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
const SNOW := Color(0.77, 0.81, 0.87)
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
const SHORE_HEIGHT := 4.5     ## au-dessus de cette altitude, plus de sable
const SHORE_DRY := 0.022      ## largeur de la bande d'herbe sèche au bord du sable
const WET_HEIGHT := 0.9       ## sous cette altitude, le sable est mouillé
## Matières rangées dans CUSTOM0 (r, v, b, a) pour ground_common.gdshaderinc ; ce qui reste
## est de l'herbe, et de la roche ou de la neige selon la pente et l'altitude.
const LAYERS: Array[float] = [KIND_SAND, KIND_DIRT, KIND_PAVING, KIND_ROCK]
## Roche des pentes et neige des sommets, dessinées par le shader du sol (mêmes noms).
const CLIFFS := {
	"rock_color": ROCK, "snow_color": SNOW,
	"rock_up": Vector2(0.72, 0.82),    ## composante verticale de la normale : tout roche, tout herbe
	"rock_height": Vector2(78.0, 96.0), ## altitude : l'herbe s'arrête, tout est roche
	"snow_height": Vector2(94.0, 108.0),
	"snow_up": Vector2(0.50, 0.64),
}

# Chemins : le shader du sol les découpe d'après la distance au milieu du chemin (mètres),
# bousculée par du bruit pour que le bord ne suive pas la grille du relief.
const ROAD_HALF := 3.3        ## demi-largeur d'un chemin de terre
const ROAD_FAR := 12.0        ## distance rangée loin de tout chemin
const ROAD_SOFT := 0.25       ## demi-largeur du fondu au bord
const ROAD_JAG := [1.7, 0.7]  ## avancées et reculs du bord : grands, petits
## Le sol éclairci la nuit (et à demi au crépuscule) : sans cela, les verts et les sables
## assombris cacheraient mieux un combattant qu'avant.
const NIGHT_LIFT := 0.33

const SQUARE_RADIUS := 10.0   ## place pavée autour du puits d'un bourg de l'arrière-pays
const TOWN_PAVING_INSET := 3.0 ## la haute ville est pavée jusqu'à tant de mètres de son bord

# Petits objets posés au sol près du joueur (ground_details.gd). Tous bas (moins de
# 25 cm) et sans collision : ils ne cachent personne et ne gênent aucun pas.
# on : sorte de sol ; shape : « pebble », « shell », « tuft » ou « flower » ;
# every : un essai tous les tant de m² ; size : rayon (ou hauteur) du plus petit au plus grand.
const LAWN_SLOPE := 0.75 ## plus raide, le shader montre la roche : aucun brin (voir rock_up)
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


## Herbe rase autour du joueur, sauf en affichage léger : des touffes de vrais brins (modèle
## « herbe » de decor.gd) de la couleur du sol sous elles (blades.gdshader). every : une touffe
## tous les tant de m² ; range : portée ; size : de la plus petite à la plus grande.
const LAWN := {"every": 0.6, "range": 38.0, "size": [0.85, 1.35]}


## Ce point (ou à moins de margin) est-il sur les pavés de ce village : la haute ville
## entière, la place du puits d'un bourg de l'arrière-pays ?
static func paved(village: Dictionary, p: Vector2, margin := 0.0) -> bool:
	if village.tier == 3:
		return p.distance_to(village.pos) < float(village.radius) - TOWN_PAVING_INSET + margin
	return village.tier == 2 \
			and p.distance_to(village.pos + IslandData.WELL_OFFSET) < SQUARE_RADIUS + margin


## Part vers l'intérieur où le sable finit au point p (noise : grain du point, de 0 à 1).
static func shore_at(p: Vector2, noise: float) -> float:
	return SHORE_LINE + SHORE_WOBBLE * (sin(p.x * 0.093 + p.y * 0.041) + sin(p.y * 0.117 - p.x * 0.067) + noise - 0.5)


static func grain(p: Vector2) -> float:
	return fposmod(sin(p.x * 12.9898 + p.y * 78.233) * 43758.5453, 1.0)
