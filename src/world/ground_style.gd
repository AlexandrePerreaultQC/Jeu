extends RefCounted
## Réglages du sol : couleurs, facettes et petits détails. Rien ici ne touche à la
## simulation ni aux collisions, sauf les pavés des bourgs (paved) : aucune plante où se
## cacher n'y pousse, et les pas y sonnent sur la pierre.

const IslandData := preload("res://src/world/island_data.gd")

# Couleurs. Le soleil et le ciel les éclaircissent d'un bon tiers à l'écran : les tenir
# un peu plus sombres que ce qu'on veut voir.
const SAND := Color(0.62, 0.58, 0.5)
const SAND_WET := Color(0.45, 0.42, 0.37)
const SEABED := Color(0.56, 0.55, 0.40)
const GRASS := Color(0.29, 0.42, 0.31)
const GRASS_HIGH := Color(0.42, 0.46, 0.33)
const FOREST := Color(0.13, 0.28, 0.23)
const ROCK := Color(0.4, 0.43, 0.47)
const SNOW := Color(0.77, 0.81, 0.87)
const DIRT := Color(0.45, 0.38, 0.31)
const BANK := Color(0.48, 0.40, 0.26)
const PAVING := Color(0.45, 0.47, 0.48)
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

const SQUARE_RADIUS := 13.0   ## place pavée autour du puits d'un bourg de l'arrière-pays
const TOWN_PAVING_INSET := 3.0 ## la haute ville est pavée jusqu'à tant de mètres de son bord

# Petites choses posées au sol près du joueur (ground_details.gd ; modèles 125.1 et, à la plage, 125.3). Toutes basses (moins de
# 25 cm) et sans collision : elles ne cachent personne et ne gênent aucun pas.
const LAWN_SLOPE := 0.75 ## plus raide, le shader montre la roche : aucun brin (voir rock_up)
const DETAIL_RANGE := 45.0 ## au-delà, rien n'est dessiné
const DETAIL_CHUNK := 24.0 ## côté d'un morceau, calculé d'un coup
## on : sorte de sol ; things : leurs modèles (view/nature_looks.gd), l'un ou l'autre au hasard ; size : leur échelle, de la plus
## petite à la plus grande ; every : un essai tous les tant de m², ou bien under : au pied de ces arbres, « each » chacun en
## moyenne, à « within » mètres du tronc ; shore : seulement là où l'on touche la plage (vrai), ou ailleurs (faux) ; cluster : tant
## de choses groupées dans un rayon « spread » ; tint : multiplie leur couleur ; earthy : de la teinte de l'herbe où elles poussent ;
## extra : pas en affichage léger.
const DETAILS: Array[Dictionary] = [
	{"on": KIND_GRASS, "shore": false, "things": ["touffe"], "every": 14.0, "size": [0.7, 1.0], "earthy": true},
	{"on": KIND_GRASS, "shore": false, "things": ["bruyere"], "every": 70.0, "size": [0.75, 1.0]},
	{"on": KIND_GRASS, "shore": false, "things": ["bruyere"], "every": 240.0, "size": [0.75, 1.0], "cluster": 5, "spread": 1.3, "extra": true},
	{"on": KIND_GRASS, "shore": false, "things": ["fougerette"], "every": 60.0, "size": [0.7, 1.0], "extra": true},
	{"on": KIND_GRASS, "shore": false, "things": ["ardoise", "ardoises"], "every": 110.0, "size": [0.7, 1.2]},
	{"on": KIND_GRASS, "things": ["champignons"], "under": ["oak", "giant", "birch", "maple"], "each": 0.22, "within": [0.9, 2.6],
			"size": [0.8, 1.2], "extra": true},
	{"on": KIND_GRASS, "things": ["pommes_de_pin"], "under": ["pine"], "each": 1.6, "within": [0.6, 2.8], "size": [0.8, 1.2], "extra": true},
	{"on": KIND_GRASS, "shore": true, "things": ["touffe"], "every": 22.0, "size": [0.7, 1.0], "earthy": true},
	{"on": KIND_GRASS, "shore": true, "things": ["armerie", "oyat"], "every": 18.0, "size": [0.7, 1.0]},
	{"on": KIND_GRASS, "shore": true, "things": ["galet", "galets"], "every": 150.0, "size": [0.7, 1.2]},
	{"on": KIND_SAND, "things": ["galets", "galet"], "every": 26.0, "size": [0.6, 1.2]},
	{"on": KIND_SAND, "things": ["coquillages"], "every": 42.0, "size": [0.8, 1.2]},
	{"on": KIND_SAND, "things": ["oyat"], "every": 55.0, "size": [0.7, 1.0]},
	{"on": KIND_SAND, "things": ["armerie"], "every": 110.0, "size": [0.7, 1.0], "extra": true},
	{"on": KIND_SAND, "things": ["bois_flotte"], "every": 190.0, "size": [0.7, 1.4]},
	{"on": KIND_SAND, "things": ["etoile_de_mer"], "every": 230.0, "size": [0.8, 1.2]},
	{"on": KIND_SAND, "things": ["crabe"], "every": 420.0, "size": [0.8, 1.1], "extra": true},
	{"on": KIND_DIRT, "things": ["galets"], "every": 40.0, "size": [0.6, 1.0], "tint": Color(0.95, 0.80, 0.64)},
	{"on": KIND_DIRT, "shore": false, "things": ["ardoises"], "every": 60.0, "size": [0.5, 0.9]},
	{"on": KIND_ROCK, "things": ["ardoises", "ardoise"], "every": 14.0, "size": [0.7, 1.2]},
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
