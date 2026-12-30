extends RefCounted
## Catalogue des maisons où l'on entre. Tout ce qui les distingue est ici : pour en
## changer une ou en ajouter une sorte, il suffit de modifier ce tableau (et, pour une
## nouvelle sorte, de l'indiquer dans IslandGenerator.TIERS).
##
## Une sorte de maison est un style (matières, couleurs, meubles) et une forme (ailes). Les
## formes ajoutées sont dans VARIANTS : « base » désigne le style repris, le reste le remplace.
## Voir docs/monde.md, « Formes de maisons ».
##
## size_min, size_max : longueur, hauteur des murs les plus hauts, profondeur (m)
## wings : ailes rectangulaires [x0, z0, x1, z1, étages, sens du faîte] en parts de la demi-taille
## (-1 à 1, +z : la façade ; faîte 0 : le long de x, 1 : le long de z). La première est le corps
## principal (porte, escalier, feu) ; les ailes se touchent sans se recouvrir et communiquent.
## Absent : un seul rectangle. window_gap : une fenêtre tous les tant de mètres sur chaque mur
## (à la place de front, back, right, left).
## door_at, front, back, right, left : positions sur le mur, en part de sa demi-longueur
## furniture : [sorte, mur d'appui (x, z : -1, 0 ou 1), décalage depuis ce mur, taille, aile (0)]
## Une table n'est jamais contre un mur : avec ses bancs, elle se place depuis le milieu de la pièce
## (Vector2(0, 0)) et l'on en fait le tour (BuildingPlan.ISLANDS, tests/overlap_test.gd).
## above : les meubles de l'étage, au même format
## blocks : lieu à ciel ouvert (ruine, épave, camp), sans toit : ses murs sont ces boîtes
## (format : BuildingPlan._expand), ses meubles se posent au coin (x, z) donné, et « spots »
## sont ses points de butin. outline : contour réel du lieu (sol et « dedans »), sinon tout le rectangle.
## Il faut un passage devant (+z) : les bots entrent par là. floor_color : couleur du sol.
## floor : sol sous les pas (clé de SoundCatalog.STEP_SURFACES)
## hearth_side : mur du feu (1 : fond, 3 : gauche), absent sans âtre ; roof : pente du toit ; knee : toit bombé
## (roof_plan.gd, _strips) ; thick : épaisseur du toit, posé d'autant plus haut que les murs (le chaume), absent sinon
## upstairs : hauteur du plancher de l'étage (voir deck_plan.gd), absent sans étage ;
## stair : entrée de DeckPlan.UPSTAIRS à prendre (à défaut, le nom de la sorte)
## pediment : grande lucarne au-dessus de la porte ; banners : une bannière à chaque pignon de façade
## wall_colors, roof_colors : deux extrêmes entre lesquels chaque maison est tirée
## Habillage (facade_mesh.gd), pour qu'on reconnaisse de loin un hameau pauvre d'un bourg
## riche. facade : « boards » (planches), « logs » (rondins), « timber » (colombages, de la
## teinte « timber ») ou « ashlar » (pierre de taille). cover : « thatch » (chaume), « tiles »
## (tuiles), « slate » (ardoise) ou « shingle » (bardeaux). quoins : pierres d'angle ;
## greenery : lierre et jardinières (home_greenery.gd) ;
## finials : épis dorés ; dormers : lucarnes ; banner : bannière à blason.

const CoastHomes := preload("res://src/world/coast_homes.gd") ## villages côtiers, au format de VARIANTS

const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const STONE_DARK := Color(0.50, 0.47, 0.45)

## Les sortes de base et les lieux, puis les formes dérivées.
static var HOMES: Dictionary = _build()


## Le style d'un bâtiment : celui de sa sorte, changé par son village (« look », town_catalog.gd).
static func style_of(b: Dictionary) -> Dictionary:
	var style: Dictionary = HOMES[b.kind]
	return style.merged(b.look, true) if b.has("look") else style


static func _build() -> Dictionary:
	var out: Dictionary = BASE.duplicate(true)
	var variants := VARIANTS.merged(CoastHomes.HOMES)
	for kind: String in variants:
		var change: Dictionary = variants[kind]
		var spec: Dictionary = out[change.base].duplicate(true)
		if change.has("wings") or change.has("window_gap"):
			for side: String in ["front", "back", "right", "left"]:
				spec.erase(side)
		spec.merge(change.duplicate(true), true)
		out[kind] = spec
	return out


const BASE := {
	"hut": {
		"greenery": {"ivy": 0.12, "boxes": 0.15},
		"floor": "wood",
		"size_min": Vector3(7.2, 2.8, 6.2), "size_max": Vector3(7.2, 2.8, 6.2),
		"wall": 0.25, "roof": 0.95, "overhang": 0.6, "thick": 0.6, "post": 0.16, "beam": 0.09,
		"door_at": -0.25, "door_w": 1.5, "door_h": 2.2, "window_h": 0.8,
		"front": [0.55], "back": [], "right": [0.0], "left": [0.25],
		"plinth": false, "hearth_side": 1, "facade": "boards", "cover": "thatch",
		"wall_colors": [WOOD, Color(0.62, 0.47, 0.30)],
		"roof_colors": [Color(0.66, 0.55, 0.35), Color(0.53, 0.45, 0.31)],
		"trim": WOOD_DARK, "map_color": Color(0.60, 0.4725, 0.2175),
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(2.1, 0.55, 1.0)],
			["hearth", Vector2(1, -1), Vector2(-1.3, 0), Vector3(1.1, 1.1, 0.7)],
			["chest", Vector2(-1, 1), Vector2(0, -0.65), Vector3(0.85, 0.55, 0.65)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	# Lieux isolés (place_catalog.gd). « worn » : mousse et volets de travers ; « lamp » : lanterne.
	"cabin": {
		"floor": "wood",
		"size_min": Vector3(5.4, 2.5, 5.2), "size_max": Vector3(6.0, 2.5, 5.6),
		"wall": 0.22, "roof": 0.8, "overhang": 0.45, "post": 0.14, "beam": 0.08,
		"door_at": 0.2, "door_w": 1.4, "door_h": 2.1, "window_h": 0.7,
		"front": [-0.5], "back": [], "right": [0.0], "left": [],
		"plinth": false, "worn": true, "lamp": false, "facade": "logs", "cover": "shingle",
		"wall_colors": [Color(0.40, 0.33, 0.26), Color(0.47, 0.43, 0.36)],
		"roof_colors": [Color(0.35, 0.33, 0.27), Color(0.43, 0.36, 0.27)],
		"trim": Color(0.24, 0.19, 0.14), "map_color": Color(0.38, 0.30, 0.22),
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(2.0, 0.5, 0.9)],
			["bench", Vector2(0, 0), Vector2(0.74, -1.38), Vector3(0.66, 0.45, 0.33)],
			["table", Vector2(0, 0), Vector2(0.7, -0.95), Vector3(0.75, 0.75, 1.1)],
			["bench", Vector2(0, 0), Vector2(0.74, 0.25), Vector3(0.66, 0.45, 0.33)],
			["chest", Vector2(-1, 1), Vector2(0, -0.6), Vector3(0.85, 0.55, 0.6)],
		],
	},
	"sawmill": {
		"floor": "wood",
		"size_min": Vector3(9.0, 3.2, 7.0), "size_max": Vector3(9.8, 3.2, 7.4),
		"wall": 0.28, "roof": 0.7, "overhang": 0.8, "post": 0.2, "beam": 0.12,
		"door_at": 0.0, "door_w": 2.6, "door_h": 2.6, "window_h": 1.1,
		"front": [-0.62, 0.62], "back": [-0.5, 0.5], "right": [0.0], "left": [0.0],
		"plinth": false, "lamp": true, "facade": "boards", "cover": "shingle",
		"wall_colors": [Color(0.60, 0.42, 0.23), Color(0.66, 0.50, 0.30)],
		"roof_colors": [Color(0.34, 0.24, 0.17), Color(0.42, 0.29, 0.19)],
		"trim": WOOD_DARK, "map_color": Color(0.80, 0.58, 0.28),
		"furniture": [
			["table", Vector2(0, 0), Vector2(1.2, -1.65), Vector3(1.1, 0.85, 2.4)], # l'établi : l'allée de la porte reste libre
			["shelf", Vector2(-1, -1), Vector2(0.3, 0), Vector3(1.8, 1.9, 0.45)],
			["chest", Vector2(-1, 1), Vector2(0, -0.75), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"house": {
		"greenery": {"ivy": 0.25, "boxes": 0.6},
		"floor": "wood",
		"size_min": Vector3(9.6, 3.6, 7.6), "size_max": Vector3(9.6, 3.6, 7.6),
		"wall": 0.3, "roof": 0.85, "overhang": 0.45, "post": 0.13, "beam": 0.13,
		"door_at": 0.0, "door_w": 1.6, "door_h": 2.4, "window_h": 0.95,
		"front": [-0.6, 0.6], "back": [-0.6], "right": [0.3], "left": [0.25],
		"plinth": true, "hearth_side": 1, "facade": "timber", "cover": "tiles", "timber": WOOD_DARK,
		"wall_colors": [Color(0.91, 0.84, 0.68), Color(0.86, 0.69, 0.50)],
		"roof_colors": [Color(0.72, 0.31, 0.19), Color(0.55, 0.30, 0.22)],
		"trim": WOOD, "map_color": Color(0.72, 0.31, 0.19),
		"furniture": [
			["hearth", Vector2(1, -1), Vector2(-2.3, 0), Vector3(1.5, 1.3, 0.8)],
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.1, 0.55, 2.1)],
			["bench", Vector2(0, 0), Vector2(-0.55, -1.12), Vector3(1.7, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-0.6, -0.65), Vector3(1.8, 0.8, 1.0)],
			["bench", Vector2(0, 0), Vector2(-0.55, 0.47), Vector3(1.7, 0.45, 0.35)],
			["chest", Vector2(-1, 1), Vector2(0, -0.7), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"manor": {
		"greenery": {"ivy": 0.35, "boxes": 0.45},
		"floor": "wood",
		"size_min": Vector3(12.0, 6.5, 9.6), "size_max": Vector3(12.0, 6.5, 9.6),
		"wall": 0.45, "roof": 0.95, "overhang": 0.45, "verge": 0.16, "post": 0.28, "beam": 0.13,
		"door_at": 0.0, "door_w": 2.0, "door_h": 2.8, "window_h": 1.3,
		"front": [-0.6, 0.6], "back": [-0.6, 0.0], "right": [0.0], "left": [],
		"plinth": true, "upstairs": 3.0, "stair": "manor", "hearth_side": 3,
		"above": [
			["chest", Vector2(0, 1), Vector2(-0.55, -0.7), Vector3(1.1, 0.6, 0.7)],
			["bed", Vector2(1, 1), Vector2(-1.4, -2.3), Vector3(1.3, 0.6, 2.2)],
			["shelf", Vector2(-1, 1), Vector2(0.9, -0.45), Vector3(1.8, 2.1, 0.45)],
			["barrel", Vector2(1, 1), Vector2(-2.35, -0.8), Vector3(0.75, 0.95, 0.75)],
		],
		"facade": "ashlar", "cover": "slate", "quoins": true, "finials": true, "dormers": true,
		"banner": true,
		"wall_colors": [Color(0.82, 0.76, 0.62), Color(0.68, 0.67, 0.68)],
		"roof_colors": [Color(0.26, 0.31, 0.41), Color(0.34, 0.27, 0.38)],
		"trim": STONE_DARK, "map_color": Color(0.26, 0.31, 0.41),
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -1.0), Vector3(0.9, 1.6, 2.0)],
			["bench", Vector2(0, 0), Vector2(-1.25, -1.15), Vector3(3.1, 0.45, 0.38)],
			["table", Vector2(0, 0), Vector2(-1.3, -0.65), Vector3(3.2, 0.8, 1.2)],
			["bench", Vector2(0, 0), Vector2(-1.25, 0.67), Vector3(3.1, 0.45, 0.38)],
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.3, 0.6, 2.2)],
			["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 2.1, 0.45)],
			["chest", Vector2(-1, 1), Vector2(0, -0.8), Vector3(1.2, 0.65, 0.8)],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75)],
		],
	},
	# Lieux à ciel ouvert. Blocs : [matière, x0, z0, x1, z1, haut] (ou bas, haut).
	"ruin_tower": {
		"floor": "stone",
		"size_min": Vector3(9.0, 7.4, 9.0), "size_max": Vector3(9.0, 7.4, 9.0),
		"wall": 0.8, "door_at": 0.0, "door_w": 2.6, "door_h": 3.0,
		"floor_color": Color(0.47, 0.45, 0.40), "map_color": Color(0.55, 0.53, 0.50),
		"blocks": [
			["stone", -4.5, 3.7, -1.3, 4.5, 3.2], ["stone", 1.3, 3.7, 4.5, 4.5, 2.2],
			["stone", -4.5, -4.5, 0.0, -3.7, 6.2], ["stone", 0.0, -4.5, 4.5, -3.7, 4.4],
			["stone", -4.5, -3.7, -3.7, 0.0, 5.2], ["stone", -4.5, 0.0, -3.7, 1.5, 1.2],
			["stone", -4.5, 1.5, -3.7, 3.7, 3.4],
			["stone", 3.7, -3.7, 4.5, -1.0, 3.0], ["stone", 3.7, 1.2, 4.5, 3.7, 1.6],
			["rubble", 2.0, -3.7, 3.7, -2.4, 0.9],
			# Sommets ébréchés : des chicots restés debout.
			["stone", -4.5, -4.5, -3.0, -3.7, 6.2, 7.3], ["stone", -1.9, -4.5, -0.9, -3.7, 6.2, 6.7],
			["stone", 1.2, -4.5, 2.1, -3.7, 4.4, 5.3], ["stone", -4.5, -2.6, -3.7, -1.7, 5.2, 6.1],
			["stone", -4.5, 3.7, -3.4, 4.5, 3.2, 4.3], ["stone", -2.4, 3.7, -1.3, 4.5, 3.2, 3.7],
			["stone", 3.6, 3.7, 4.5, 4.5, 2.2, 2.9], ["stone", 3.7, -3.7, 4.5, -2.5, 3.0, 3.6],
		],
		"furniture": [["chest", Vector2.ZERO, Vector2(-2.9, -3.65), Vector3(1.1, 0.6, 0.7)]],
		"spots": [Vector2(-1.6, -0.5), Vector2(1.6, 0.3), Vector2(0.0, -1.8), Vector2(0.9, 1.5)],
	},
	"ruin_chapel": {
		"floor": "stone",
		"size_min": Vector3(9.0, 5.4, 13.0), "size_max": Vector3(9.0, 5.4, 13.0),
		"wall": 0.7, "door_at": 0.0, "door_w": 2.2, "door_h": 3.0,
		"floor_color": Color(0.52, 0.49, 0.42), "map_color": Color(0.60, 0.57, 0.52),
		"blocks": [
			["stone", -4.5, 5.8, -1.1, 6.5, 4.2], ["stone", 1.1, 5.8, 4.5, 6.5, 3.6],
			["stone", -1.1, 5.8, 1.1, 6.5, 3.0, 3.6],
			["stone", -4.5, -6.5, -1.2, -5.8, 3.6], ["stone", 1.2, -6.5, 4.5, -5.8, 3.0],
			["stone", -1.2, -6.5, 1.2, -5.8, 1.6], ["stone", -1.2, -6.5, -0.7, -5.8, 1.6, 4.6],
			["stone", 0.7, -6.5, 1.2, -5.8, 1.6, 4.6], ["stone", -1.2, -6.5, 1.2, -5.8, 4.6, 5.4],
			["stone", -4.5, -5.8, -3.8, -3.2, 3.8], ["stone", -4.5, -3.2, -3.8, -1.8, 1.1],
			["stone", -4.5, -1.8, -3.8, 0.2, 3.0], ["stone", -4.5, 2.0, -3.8, 5.8, 2.0],
			["stone", 3.8, -5.8, 4.5, -4.0, 2.4], ["stone", 3.8, -4.0, 4.5, -2.6, 1.1],
			["stone", 3.8, -2.6, 4.5, 0.0, 4.6], ["stone", 3.8, 0.0, 4.5, 1.6, 1.1],
			["stone", 3.8, 1.6, 4.5, 3.2, 3.4], ["stone", 3.8, 4.2, 4.5, 5.8, 1.4],
			# Restes du pignon et pierres du haut.
			["stone", -4.5, 5.8, -3.0, 6.5, 4.2, 4.9], ["stone", -2.4, 5.8, -1.6, 6.5, 4.2, 4.5],
			["stone", 1.1, 5.8, 2.2, 6.5, 3.6, 4.3], ["stone", -4.5, -5.8, -3.8, -5.0, 3.8, 4.5],
			["stone", 3.8, -1.6, 4.5, -0.7, 4.6, 5.3],
		],
		"furniture": [
			["altar", Vector2.ZERO, Vector2(-1.0, -5.5), Vector3(2.0, 0.95, 0.8)],
			["chest", Vector2.ZERO, Vector2(1.9, -5.7), Vector3(1.1, 0.6, 0.7)],
			["bench", Vector2.ZERO, Vector2(-3.7, -2.0), Vector3(1.8, 0.45, 0.5)],
			["bench", Vector2.ZERO, Vector2(-3.7, 0.6), Vector3(1.8, 0.45, 0.5)],
			["bench", Vector2.ZERO, Vector2(2.0, -0.8), Vector3(1.8, 0.45, 0.5)],
		],
		"spots": [Vector2(-1.8, -1.0), Vector2(1.6, 1.2), Vector2(0.0, -3.0), Vector2(-0.9, 2.4)],
	},
	# Coque échouée : la poupe crevée (+z) sert d'entrée, la proue pointe vers le large.
	"wreck": {
		"floor": "wood",
		"size_min": Vector3(7.0, 5.6, 15.0), "size_max": Vector3(7.0, 5.6, 15.0),
		"wall": 0.35, "door_at": 0.0, "door_w": 4.0, "door_h": 3.0,
		"floor_color": Color(0.38, 0.27, 0.17), "map_color": Color(0.33, 0.21, 0.12),
		"outline": [Vector2(3.3, 6.7), Vector2(-3.3, 6.7), Vector2(-3.25, -3.0), Vector2(-0.3, -7.3),
				Vector2(0.3, -7.3), Vector2(3.25, -3.0)],
		"blocks": [
			["hull", -3.35, -3.0, -3.0, 6.5, 2.3], ["hull", 3.0, -3.0, 3.35, 0.2, 2.3],
			["hull", 3.0, 1.8, 3.35, 4.5, 2.3], ["hull", 3.0, 4.5, 3.35, 6.5, 1.5],
			["hull", Vector2(-3.17, -3.0), Vector2(-0.2, -7.2), 9, 2.5],
			["hull", Vector2(3.17, -3.0), Vector2(0.2, -7.2), 9, 2.5],
			["beam", -0.25, -7.5, 0.25, -7.0, 3.6],
			["hull", -3.0, 6.15, -2.0, 6.5, 1.4], ["hull", 2.0, 6.15, 3.0, 6.5, 1.9],
			["deck", -3.0, -3.8, 3.0, -2.6, 2.3, 2.5], ["deck", -2.3, -5.0, 2.3, -3.8, 2.3, 2.5],
			["deck", -1.45, -6.0, 1.45, -5.0, 2.3, 2.5],
			["beam", -3.35, -1.5, -3.0, -1.2, 3.2], ["beam", 3.0, -1.5, 3.35, -1.2, 3.0],
			["beam", -3.35, 1.8, -3.0, 2.1, 3.1], ["beam", 3.0, 1.8, 3.35, 2.1, 3.3],
			["beam", -3.35, 4.4, -3.0, 4.7, 2.9],
			["mast", 1.0, -2.2, 1.4, -1.8, 5.6],
		],
		"furniture": [
			["chest", Vector2.ZERO, Vector2(-0.55, -5.0), Vector3(1.1, 0.6, 0.7)],
			["crate", Vector2.ZERO, Vector2(-2.95, 0.3), Vector3(1.0, 0.9, 1.0)],
			["crate", Vector2.ZERO, Vector2(-2.95, 1.45), Vector3(0.75, 0.65, 0.75)],
			["crate", Vector2.ZERO, Vector2(1.95, -2.9), Vector3(1.0, 0.9, 0.9)],
			["barrel", Vector2.ZERO, Vector2(2.25, 3.0), Vector3(0.7, 0.9, 0.7)],
		],
		"spots": [Vector2(-1.2, 0.0), Vector2(1.2, 1.4), Vector2(0.0, -2.6), Vector2(-0.6, 3.0)],
	},
	# Bivouac de chasseur : une tente, un petit feu, une caisse et un coffre.
	"hunter_camp": {
		"floor": "earth",
		"size_min": Vector3(7.2, 3.0, 7.2), "size_max": Vector3(7.2, 3.0, 7.2),
		"wall": 0.3, "door_at": 0.0, "door_w": 4.0, "door_h": 2.4,
		"floor_color": Color(0.40, 0.36, 0.20), "map_color": Color(0.20, 0.34, 0.14),
		"blocks": [
			["tent", -3.0, -3.0, -0.4, -1.0],
			["wood", -3.0, 0.4, -2.7, 2.6, 0.9],
		],
		"furniture": [
			["campfire", Vector2.ZERO, Vector2(1.05, 0.15), Vector3(0.9, 0.4, 0.9)],
			["chest", Vector2.ZERO, Vector2(0.95, -2.9), Vector3(0.9, 0.55, 0.6)],
			["crate", Vector2.ZERO, Vector2(2.15, -2.95), Vector3(0.7, 0.6, 0.7)],
		],
		"spots": [Vector2(-1.1, 0.4), Vector2(0.2, -1.0), Vector2(-0.6, 1.3)],
	},
	# Un campement à ciel ouvert : une tente, un feu, un coffre.
	"outpost": {
		"floor": "earth",
		"size_min": Vector3(8.0, 3.0, 8.0), "size_max": Vector3(8.0, 3.0, 8.0),
		"wall": 0.3, "door_at": 0.0, "door_w": 4.0, "door_h": 2.4,
		"floor_color": Color(0.48, 0.38, 0.24), "map_color": Color(0.16, 0.45, 0.55),
		"blocks": [
			["tent", -3.6, -3.6, -0.6, -1.4],
			["wood", 3.3, -3.4, 3.6, 0.4, 1.1], ["wood", -3.6, 1.6, -3.3, 3.4, 1.1],
		],
		"furniture": [
			["campfire", Vector2.ZERO, Vector2(1.05, 0.85), Vector3(1.1, 0.45, 1.1)],
			["chest", Vector2.ZERO, Vector2(0.45, -3.75), Vector3(1.1, 0.6, 0.7)],
			["crate", Vector2.ZERO, Vector2(2.0, -3.8), Vector3(0.8, 0.7, 0.8)],
		],
		"spots": [Vector2(-1.4, 0.2), Vector2(0.6, -1.2), Vector2(-0.8, 1.5)],
	},
	# Palissade ouverte sur le devant, trois tentes contre elle, un feu et un fanion.
	"bandit_camp": {
		"floor": "earth",
		"size_min": Vector3(14.0, 6.0, 13.0), "size_max": Vector3(14.0, 6.0, 13.0),
		"wall": 0.35, "door_at": 0.0, "door_w": 4.4, "door_h": 3.0,
		"floor_color": Color(0.46, 0.36, 0.23), "map_color": Color(0.55, 0.16, 0.12),
		"blocks": [
			["wood", -7.0, 6.15, -2.2, 6.5, 2.2], ["wood", 2.2, 6.15, 7.0, 6.5, 2.2],
			["wood", -7.0, -2.2, -6.65, 6.15, 2.2], ["wood", -7.0, -6.5, -6.65, -5.0, 1.3],
			["wood", 6.65, -6.5, 7.0, 2.4, 2.2], ["wood", 6.65, 4.6, 7.0, 6.15, 1.6],
			["wood", -4.0, -6.5, 6.65, -6.15, 2.2],
			["tent", -6.4, -1.4, -3.9, 1.8], ["tent", 4.0, -3.4, 6.4, -0.2],
			["tent", -3.6, -5.9, -0.4, -3.7],
			["flagpole", -2.5, 6.2, -2.2, 6.5, 6.0],
		],
		"furniture": [
			["campfire", Vector2.ZERO, Vector2(1.9, 0.3), Vector3(1.2, 0.45, 1.2)],
			["chest", Vector2.ZERO, Vector2(1.8, -6.1), Vector3(1.2, 0.65, 0.8)],
			["crate", Vector2.ZERO, Vector2(-6.65, 2.95), Vector3(0.9, 0.9, 0.9)],
			["crate", Vector2.ZERO, Vector2(5.15, 3.15), Vector3(0.9, 0.7, 0.9)],
			["barrel", Vector2.ZERO, Vector2(3.93, -6.1), Vector3(0.75, 0.95, 0.75)],
		],
		"spots": [Vector2(-1.8, -1.0), Vector2(1.8, -1.6), Vector2(0.0, -2.8), Vector2(-1.8, 2.2)],
	},
}

## Les formes. Ajouter une maison = ajouter une entrée ici, puis la citer dans
## IslandGenerator.TIERS. Les meubles d'une aile attachée à gauche laissent libre le coin avant
## gauche du corps principal (le passage).
const VARIANTS := {
	# La taverne : une par haute ville. « stage » : estrade basse, on y monte sans buter ;
	# « crew » : qui s'y tient ([sorte d'habitant, mur d'appui, décalage]) ; « sign » : enseigne
	# sur la rue ; « lived » : jamais abandonnée.
	"tavern": {
		"base": "house",
		"size_min": Vector3(12.0, 4.3, 9.6), "size_max": Vector3(12.0, 4.3, 9.6), # tient dans le plus petit manoir (« convert »)
		"door_at": 0.0, "door_w": 2.0, "door_h": 2.7,
		"front": [-0.66, -0.34, 0.34, 0.66], "back": [-0.66, 0.5], "right": [], "left": [0.6],
		"hearth_side": 3, "lived": true, "sign": true,
		"wall_colors": [Color(0.93, 0.74, 0.42), Color(0.86, 0.62, 0.36)],
		"roof_colors": [Color(0.44, 0.17, 0.13), Color(0.34, 0.20, 0.13)],
		"map_color": Color(0.90, 0.60, 0.12),
		"stage": [Vector2(0, -1), Vector2(-1.7, 0.0), Vector3(3.4, 0.25, 1.4)],
		"crew": [
			["musician", Vector2(0, -1), Vector2(0.0, 0.75)],
			["patron", Vector2(0, -1), Vector2(-1.9, 3.0)],
			["patron", Vector2(0, -1), Vector2(1.8, 3.4)],
		],
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -1.4), Vector3(0.9, 1.4, 1.8)],
			["counter", Vector2(1, 0), Vector2(-1.45, -2.2), Vector3(0.6, 1.05, 3.4)],
			["shelf", Vector2(1, 0), Vector2(-0.45, -0.4), Vector3(0.45, 1.9, 1.6)],
			["barrel", Vector2(1, 0), Vector2(-0.75, -2.1), Vector3(0.75, 0.95, 0.75)],
			["barrel", Vector2(1, 0), Vector2(-0.75, -1.25), Vector3(0.75, 0.95, 0.75)],
			["chest", Vector2(1, -1), Vector2(-1.2, 0), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(-1, -1), Vector2(0, 0), Vector3(0.75, 0.95, 0.75)],
			# Trois tables et leurs bancs autour de la salle ; le milieu, devant l'estrade, reste libre.
			["bench", Vector2(0, 0), Vector2(-3.8, -3.27), Vector3(1.4, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-3.8, -2.8), Vector3(1.4, 0.75, 0.9)],
			["bench", Vector2(0, 0), Vector2(-3.8, -1.78), Vector3(1.4, 0.45, 0.35)],
			["bench", Vector2(0, 0), Vector2(-3.8, 1.18), Vector3(1.4, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-3.8, 1.65), Vector3(1.4, 0.75, 0.9)],
			["bench", Vector2(0, 0), Vector2(-3.8, 2.67), Vector3(1.4, 0.45, 0.35)],
			["bench", Vector2(0, 0), Vector2(1.85, 1.18), Vector3(1.4, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(1.85, 1.65), Vector3(1.4, 0.75, 0.9)],
			["bench", Vector2(0, 0), Vector2(1.85, 2.67), Vector3(1.4, 0.45, 0.35)],
		],
	},
	# Hameaux : la chaumière longue et la chaumière en L.
	"hut_long": {
		"base": "hut",
		"size_min": Vector3(11.4, 2.8, 6.2), "size_max": Vector3(11.4, 2.8, 6.2),
		"door_at": -0.15, "front": [-0.72, 0.3, 0.7], "back": [-0.5, 0.45], "right": [0.0], "left": [0.0],
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(2.1, 0.55, 1.0)],
			["hearth", Vector2(0, -1), Vector2(-0.55, 0), Vector3(1.1, 1.1, 0.7)],
			["bench", Vector2(0, 0), Vector2(0.55, -0.8), Vector3(1.3, 0.45, 0.33)],
			["table", Vector2(0, 0), Vector2(0.5, -0.35), Vector3(1.4, 0.75, 0.8)],
			["bench", Vector2(0, 0), Vector2(0.55, 0.57), Vector3(1.3, 0.45, 0.33)],
			["shelf", Vector2(1, -1), Vector2(-1.7, 0), Vector3(1.5, 1.7, 0.4)],
			["chest", Vector2(1, 1), Vector2(-0.85, -0.65), Vector3(0.85, 0.55, 0.65)],
			["barrel", Vector2(-1, 1), Vector2(0, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"hut_ell": {
		"base": "hut",
		"size_min": Vector3(10.0, 2.8, 10.4), "size_max": Vector3(10.0, 2.8, 10.4),
		"wings": [[-1.0, -1.0, 1.0, 0.14, 1, 0], [-1.0, 0.14, 0.1, 1.0, 1, 1]],
		"door_at": 0.0, "window_gap": 3.2,
		"furniture": [
			["hearth", Vector2(1, -1), Vector2(-2.0, 0), Vector3(1.1, 1.1, 0.7)],
			["barrel", Vector2(-1, -1), Vector2(0, 0), Vector3(0.7, 0.9, 0.7)],
			["chest", Vector2(1, -1), Vector2(-0.85, 0), Vector3(0.85, 0.55, 0.65)],
			["bed", Vector2(-1, 1), Vector2(0, -2.1), Vector3(1.0, 0.55, 2.1), 1],
		],
	},
	# Bourgs : maison longue, en L, à étage, en L à étage.
	"house_long": {
		"base": "house",
		"size_min": Vector3(13.2, 3.5, 7.2), "size_max": Vector3(13.2, 3.5, 7.2),
		"door_at": 0.1, "front": [-0.72, -0.32, 0.55], "back": [-0.6, 0.0, 0.6], "right": [0.0], "left": [0.0],
		"furniture": [
			["hearth", Vector2(0, -1), Vector2(-0.75, 0), Vector3(1.5, 1.3, 0.8)],
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.1, 0.55, 2.1)],
			["bench", Vector2(0, 0), Vector2(-0.3, -0.97), Vector3(1.7, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-0.35, -0.5), Vector3(1.8, 0.8, 1.0)],
			["bench", Vector2(0, 0), Vector2(-0.3, 0.62), Vector3(1.7, 0.45, 0.35)],
			["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 1.9, 0.45)],
			["bed", Vector2(-1, 1), Vector2(0, -2.1), Vector3(1.1, 0.55, 2.1)],
			["chest", Vector2(1, 1), Vector2(-1.1, -0.7), Vector3(1.1, 0.6, 0.7)],
		],
	},
	"house_ell": {
		"base": "house",
		"size_min": Vector3(12.0, 3.5, 12.0), "size_max": Vector3(12.0, 3.5, 12.0),
		"wings": [[-1.0, -1.0, 1.0, 0.14, 1, 0], [-1.0, 0.14, -0.05, 1.0, 1, 1]],
		"door_at": 0.0, "window_gap": 3.2,
		"furniture": [
			["hearth", Vector2(1, -1), Vector2(-2.6, 0), Vector3(1.5, 1.3, 0.8)],
			["barrel", Vector2(-1, -1), Vector2(0, 0), Vector3(0.7, 0.9, 0.7)],
			["bench", Vector2(0, 0), Vector2(-0.85, -0.97), Vector3(1.7, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-0.9, -0.5), Vector3(1.8, 0.8, 1.0)],
			["bench", Vector2(0, 0), Vector2(-0.85, 0.62), Vector3(1.7, 0.45, 0.35)],
			["chest", Vector2(1, 1), Vector2(-1.1, -0.7), Vector3(1.1, 0.6, 0.7)],
			["bed", Vector2(-1, 1), Vector2(0, -2.1), Vector3(1.1, 0.55, 2.1), 1],
			["shelf", Vector2(1, 1), Vector2(-0.45, -1.8), Vector3(0.45, 1.9, 1.8), 1],
		],
	},
	"house_two": {
		"base": "house",
		"size_min": Vector3(10.0, 6.1, 7.8), "size_max": Vector3(10.0, 6.1, 7.8),
		"upstairs": 3.0, "stair": "timber", "hearth_side": 3,
		"front": [-0.6, 0.6], "back": [0.0], "right": [0.3], "left": [-0.4],
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -0.3), Vector3(0.8, 1.3, 1.5)],
			["bench", Vector2(0, 0), Vector2(-0.65, -0.67), Vector3(1.6, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-0.7, -0.2), Vector3(1.7, 0.8, 1.0)],
			["bench", Vector2(0, 0), Vector2(-0.65, 0.92), Vector3(1.6, 0.45, 0.35)],
			["chest", Vector2(-1, 1), Vector2(0, -0.7), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
		"above": [
			["chest", Vector2(0, 1), Vector2(-0.55, -0.7), Vector3(1.1, 0.6, 0.7)],
			["bed", Vector2(1, 1), Vector2(-1.1, -2.1), Vector3(1.1, 0.55, 2.1)],
			["shelf", Vector2(-1, 1), Vector2(1.1, -0.45), Vector3(1.5, 1.8, 0.45)],
			["barrel", Vector2(-1, 1), Vector2(0, -0.75), Vector3(0.7, 0.9, 0.7)],
		],
	},
	"house_ell_two": {
		"base": "house",
		"size_min": Vector3(12.2, 6.1, 12.0), "size_max": Vector3(12.2, 6.1, 12.0),
		"wings": [[-1.0, -1.0, 1.0, 0.14, 2, 0], [-1.0, 0.14, -0.05, 1.0, 2, 1]],
		"upstairs": 3.0, "stair": "timber", "hearth_side": 2, "door_at": 0.0, "window_gap": 3.2,
		"furniture": [
			["hearth", Vector2(1, -1), Vector2(-0.8, 1.7), Vector3(0.8, 1.3, 1.5)],
			["bench", Vector2(0, 0), Vector2(-0.55, -0.37), Vector3(1.5, 0.45, 0.35)],
			["table", Vector2(0, 0), Vector2(-0.6, 0.1), Vector3(1.6, 0.8, 0.9)],
			["bench", Vector2(0, 0), Vector2(-0.55, 1.12), Vector3(1.5, 0.45, 0.35)],
			["chest", Vector2(1, 1), Vector2(-1.1, -0.7), Vector3(1.1, 0.6, 0.7)],
			["bed", Vector2(-1, 1), Vector2(0, -2.1), Vector3(1.1, 0.55, 2.1), 1],
			["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7), 1],
		],
		"above": [
			["chest", Vector2(-1, 0), Vector2(0, -0.2), Vector3(0.65, 0.55, 1.1)],
			["bed", Vector2(1, 1), Vector2(-1.1, -2.1), Vector3(1.1, 0.55, 2.1)],
			["barrel", Vector2(1, -1), Vector2(-0.75, 1.6), Vector3(0.7, 0.9, 0.7)],
			["bed", Vector2(-1, 1), Vector2(0, -2.1), Vector3(1.1, 0.55, 2.1), 1],
			["shelf", Vector2(1, 1), Vector2(-0.45, -1.7), Vector3(0.45, 1.8, 1.5), 1],
		],
	},
	# Hautes villes : manoir en L et grande demeure à cour.
	"manor_ell": {
		"base": "manor",
		"size_min": Vector3(13.6, 6.6, 13.6), "size_max": Vector3(13.6, 6.6, 13.6),
		"wings": [[-1.0, -1.0, 1.0, 0.14, 2, 0], [-1.0, 0.14, -0.1, 1.0, 2, 1]],
		"hearth_side": 2, "door_at": 0.0, "window_gap": 3.4, "banners": true,
		"furniture": [
			["hearth", Vector2(1, 0), Vector2(-0.9, -0.5), Vector3(0.9, 1.6, 1.8)],
			["bench", Vector2(0, 0), Vector2(-1.05, -0.5), Vector3(2.5, 0.45, 0.38)],
			["table", Vector2(0, 0), Vector2(-1.1, 0.0), Vector3(2.6, 0.8, 1.1)],
			["bench", Vector2(0, 0), Vector2(-1.05, 1.22), Vector3(2.5, 0.45, 0.38)],
			["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 2.1, 0.45)],
			["chest", Vector2(1, 1), Vector2(-1.2, -0.8), Vector3(1.2, 0.65, 0.8)],
			["bed", Vector2(-1, 1), Vector2(0, -2.2), Vector3(1.3, 0.6, 2.2), 1],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75), 1],
		],
		"above": [
			["chest", Vector2(-1, 0), Vector2(0, -0.2), Vector3(0.65, 0.55, 1.1)],
			["bed", Vector2(1, 1), Vector2(-1.3, -2.2), Vector3(1.3, 0.6, 2.2)],
			["barrel", Vector2(1, -1), Vector2(-0.8, 1.6), Vector3(0.75, 0.95, 0.75)],
			["bed", Vector2(-1, 1), Vector2(0, -2.2), Vector3(1.3, 0.6, 2.2), 1],
			["shelf", Vector2(1, 1), Vector2(-0.45, -2.0), Vector3(0.45, 2.1, 1.8), 1],
		],
	},
	"estate": {
		"base": "manor",
		"size_min": Vector3(18.0, 6.8, 14.0), "size_max": Vector3(18.0, 6.8, 14.0),
		"wings": [[-1.0, -1.0, 1.0, 0.1, 2, 0], [-1.0, 0.1, -0.36, 1.0, 2, 1], [0.36, 0.1, 1.0, 1.0, 2, 1]],
		"door_at": 0.0, "door_w": 2.4, "door_h": 2.9, "window_gap": 3.6, "banners": true, "pediment": true,
		"wall_colors": [Color(0.90, 0.85, 0.72), Color(0.80, 0.74, 0.66)],
		"roof_colors": [Color(0.22, 0.27, 0.40), Color(0.42, 0.20, 0.22)],
		"map_color": Color(0.48, 0.30, 0.52),
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -1.0), Vector3(0.9, 1.6, 2.0)],
			["bench", Vector2(0, 0), Vector2(-1.55, -0.55), Vector3(3.1, 0.45, 0.38)],
			["table", Vector2(0, 0), Vector2(-1.6, -0.05), Vector3(3.2, 0.8, 1.2)],
			["bench", Vector2(0, 0), Vector2(-1.55, 1.27), Vector3(3.1, 0.45, 0.38)],
			["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 2.1, 0.45)],
			["chest", Vector2(1, -1), Vector2(-0.8, 1.0), Vector3(0.8, 0.65, 1.2)],
			["bed", Vector2(-1, 1), Vector2(0, -2.2), Vector3(1.3, 0.6, 2.2), 1],
			["bench", Vector2(0, 0), Vector2(-0.98, -0.85), Vector3(0.33, 0.45, 1.7), 2],
			["table", Vector2(0, 0), Vector2(-0.55, -0.9), Vector3(1.1, 0.8, 1.8), 2],
			["bench", Vector2(0, 0), Vector2(0.65, -0.85), Vector3(0.33, 0.45, 1.7), 2],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75), 2],
		],
		"above": [
			["chest", Vector2(-1, 0), Vector2(0, 0.5), Vector3(0.65, 0.55, 1.1)],
			["bed", Vector2(1, -1), Vector2(-1.3, 1.6), Vector3(1.3, 0.6, 2.2)],
			["shelf", Vector2(-1, -1), Vector2(0, 2.0), Vector3(0.45, 2.1, 1.8)],
			["bed", Vector2(-1, 1), Vector2(0, -2.2), Vector3(1.3, 0.6, 2.2), 1],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75), 1],
			["bed", Vector2(1, 1), Vector2(-1.3, -2.2), Vector3(1.3, 0.6, 2.2), 2],
			["barrel", Vector2(-1, 1), Vector2(0, -0.8), Vector3(0.75, 0.95, 0.75), 2],
		],
	},
	# Les fermes (maquette 45.1) : la maison à colombages à étage et la grange rouge.
	# Un seul coffre par ferme (celui du lieu, au rez-de-chaussée).
	"farm_house": {"base": "house_two",
			"above": [
				["bed", Vector2(1, 1), Vector2(-1.1, -2.1), Vector3(1.1, 0.55, 2.1)],
				["shelf", Vector2(-1, 1), Vector2(1.1, -0.45), Vector3(1.5, 1.8, 0.45)],
				["barrel", Vector2(-1, 1), Vector2(0, -0.75), Vector3(0.7, 0.9, 0.7)],
			],
			"wall_colors": [Color(0.90, 0.83, 0.69), Color(0.86, 0.79, 0.62)],
			"roof_colors": [Color(0.62, 0.28, 0.18), Color(0.54, 0.29, 0.20)]},
	"farm_barn": {"base": "house_long", "facade": "boards", "cover": "shingle",
			"furniture": [
				["bench", Vector2(0, 0), Vector2(1.9, -1.17), Vector3(1.7, 0.45, 0.35)],
				["table", Vector2(0, 0), Vector2(1.85, -0.7), Vector3(1.8, 0.8, 1.0)],
				["bench", Vector2(0, 0), Vector2(1.9, 0.42), Vector3(1.7, 0.45, 0.35)],
				["shelf", Vector2(1, -1), Vector2(-1.9, 0), Vector3(1.8, 1.9, 0.45)],
				["barrel", Vector2(-1, -1), Vector2(0.2, 0.2), Vector3(0.7, 0.9, 0.7)],
				["barrel", Vector2(1, 1), Vector2(-0.75, -0.75), Vector3(0.7, 0.9, 0.7)],
			],
			"wall_colors": [Color(0.55, 0.20, 0.14), Color(0.48, 0.19, 0.14)],
			"roof_colors": [Color(0.30, 0.22, 0.18), Color(0.36, 0.27, 0.21)],
			"trim": Color(0.29, 0.18, 0.10)},
	# Les écuries (stable_catalog.gd) : large porte, quatre stalles au fond, du foin, et deux
	# piquets devant (« hitch ») où les chevaux sont attachés.
	"stable": {"base": "farm_barn", "floor": "earth", "hearth_side": 0, "greenery": {}, "hitch": true,
			"size_min": Vector3(11.0, 3.4, 7.0), "size_max": Vector3(11.0, 3.4, 7.0),
			"door_at": 0.0, "door_w": 2.6, "door_h": 2.7,
			"front": [-0.62, 0.62], "back": [], "right": [0.0], "left": [0.0],
			"cover": "thatch",
			"furniture": [
				["partition", Vector2(0, -1), Vector2(-2.66, 0), Vector3(0.12, 1.4, 1.6)],
				["partition", Vector2(0, -1), Vector2(-0.06, 0), Vector3(0.12, 1.4, 1.6)],
				["partition", Vector2(0, -1), Vector2(2.54, 0), Vector3(0.12, 1.4, 1.6)],
				["bales", Vector2(0, -1), Vector2(-4.7, 0), Vector3(1.6, 0.6, 0.8)],
				["litter", Vector2(0, -1), Vector2(-2.1, 0), Vector3(1.5, 0.35, 0.8)],
				["bales", Vector2(0, -1), Vector2(3.1, 0), Vector3(1.6, 0.6, 0.8)],
				["trough", Vector2(-1, 0), Vector2(0, -0.8), Vector3(0.5, 0.6, 1.6)],
				["heap", Vector2(1, 1), Vector2(-1.15, -1.15), Vector3(1.1, 1.0, 1.1)],
			],
			"wall_colors": [Color(0.52, 0.36, 0.20), Color(0.45, 0.31, 0.18)],
			"roof_colors": [Color(0.70, 0.56, 0.28), Color(0.60, 0.48, 0.26)],
			"map_color": Color(0.78, 0.45, 0.16)},
}
