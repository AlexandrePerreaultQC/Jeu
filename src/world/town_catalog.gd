extends RefCounted
## Styles des bourgs et des hautes villes, et la citadelle : plan, matières, couleurs, relief et
## eau. Pour ajouter un style : une entrée dans STYLES et son nom dans ORDER. Que des données ;
## town_plan.gd les bâtit sur l'île, town_mesh.gd les dessine. Longueurs en mètres.
##
## home       : ce que ce style change aux maisons du village (clés de HomeCatalog), sauf aux
##              sortes de « own_look »
## homes      : formes de maisons, à la place de celles de IslandGenerator.TIERS
## bands      : où se dressent les façades, essayées au hasard selon leur poids :
##              {around : [distance au milieu de la place, au moins, au plus]} : un anneau, portes
##              vers la place ; {along : écart au canal, reach} : une rangée de chaque côté du canal.
##              deep : profondeur la plus grande d'une maison de cette bande
## square     : milieu de la place, depuis le centre du village
## belfry     : beffroi. front : distance de sa façade à la place, ou « at » : place fixe
## walls      : couleurs du rempart, des portes, du beffroi et des terrasses
## terraces   : étages de terre, du plus bas au plus haut. row : dernier rang haut (en cases de
##              la grille) sur les côtés ; sum : sur les pans coupés ; rise : hauteur ;
##              stairs : côtés à escalier (0 : +z, 1 : +x, 2 : -z, 3 : -x)
## canal      : x du canal depuis le centre, demi-longueur, bridges : z des ponts
## moat       : douve ronde. radius, width, drop : du sol à l'eau, slope : pente des rives,
##              flat : terrain aplani jusque-là
## water      : couleurs de l'eau (clés de WaterSettings.RIVER)

## Styles par niveau de village : pris à tour de rôle, depuis un rang qui dépend de l'île.
const ORDER := {2: ["timbers"], 3: ["slate", "terraces", "canals"]}
const OWN_LOOK: Array[String] = ["tavern"] ## se reconnaît partout à ses couleurs
const BELFRY := Vector3(6.4, 7.2, 9.6)     ## beffroi : la salle ; sa tour (z = 2,2) monte à 14 m, sous sa flèche

## Style des ouvrages d'une ville (église, beffroi, remparts, portes), selon son niveau : choix d'Alexandre du 29 décembre
## 2026. 1 : bois debout, horloge noire, rempart des brumes ; 2 : pierre claire et tuiles rouges. view/town_works.gd les pose.
const WORKS := {2: 1, 3: 2}
## Ce que ces styles avancent devant les murs de la simulation, et qu'on ne traverse pas : boîtes dans le repère de l'ouvrage.
const PORCHES := {
	"church": {
		1: [AABB(Vector3(-1.62, 0, 7.46), Vector3(0.44, 3.2, 0.44)), AABB(Vector3(1.18, 0, 7.46), Vector3(0.44, 3.2, 0.44)),
				AABB(Vector3(-1.75, 3.2, 6.0), Vector3(3.5, 1.0, 2.1))],
		2: [AABB(Vector3(-2.35, 0, 6.0), Vector3(1.05, 3.9, 0.85)), AABB(Vector3(1.3, 0, 6.0), Vector3(1.05, 3.9, 0.85)),
				AABB(Vector3(-1.3, 3.2, 6.0), Vector3(2.6, 2.2, 0.8))],
	},
}

const CANAL_WATER := {"shallow": Color(0.16, 0.36, 0.38), "deep": Color(0.05, 0.19, 0.24),
		"flow_speed": 0.25, "streaks": 0.08, "wave_slope": 0.12, "source_length": 0.01, "foam_edge": 0.02}

const STYLES := {
	# 40.1 : la place aux colombages.
	"timbers": {
		"square": Vector2(5.5, 5.5),
		"bands": [{"around": [13.0, 15.0], "weight": 3.0}, {"around": [29.0, 34.0], "weight": 1.0}],
		"belfry": {"front": [14.0, 22.0]},
		"home": {"facade": "timber", "cover": "tiles", "timber": Color(0.17, 0.11, 0.07),
			"wall_colors": [Color(0.93, 0.87, 0.73), Color(0.88, 0.78, 0.60)],
			"roof_colors": [Color(0.74, 0.27, 0.17), Color(0.60, 0.36, 0.18)]},
		"walls": {"stone": Color(0.72, 0.69, 0.62), "dark": Color(0.52, 0.49, 0.45),
			"roof": Color(0.46, 0.21, 0.16), "banner": Color(0.70, 0.13, 0.13)},
	},
	# 41.1 : la cité d'ardoise.
	"slate": {
		"family": 1,
		"square": Vector2.ZERO,
		"bands": [{"around": [16.0, 18.0], "weight": 2.0}, {"around": [35.0, 39.0], "weight": 1.0}],
		"belfry": {"front": [15.0, 24.0]},
		"home": {"facade": "ashlar", "cover": "slate", "quoins": true,
			"wall_colors": [Color(0.78, 0.75, 0.67), Color(0.67, 0.66, 0.64)],
			"roof_colors": [Color(0.17, 0.25, 0.34), Color(0.22, 0.30, 0.40)]},
		"walls": {"stone": Color(0.68, 0.66, 0.61), "dark": Color(0.50, 0.49, 0.47),
			"roof": Color(0.18, 0.26, 0.35), "banner": Color(0.13, 0.31, 0.52)},
	},
	# 41.2 : la ville en terrasses.
	"terraces": {
		"family": 2,
		"square": Vector2.ZERO,
		"homes": [["manor", 3.0, 2, 6], ["house_two", 4.0, 5, 16], ["house_long", 1.5, 1, 4], ["house", 2.0, 2, 8],
				["tavern", 0.0, 0, 0]],
		"convert": {"tavern": ["manor"]},
		"bands": [{"around": [22.6, 23.6], "deep": 8.2, "weight": 5.0}, {"around": [44.4, 45.4], "deep": 10.4, "weight": 1.0}],
		"belfry": {"at": Vector2(0.0, -7.4)},
		"home": {"facade": "timber", "cover": "tiles", "timber": Color(0.20, 0.11, 0.08), "quoins": false,
			"wall_colors": [Color(0.94, 0.83, 0.64), Color(0.86, 0.68, 0.48)],
			"roof_colors": [Color(0.66, 0.17, 0.12), Color(0.55, 0.21, 0.14)]},
		"walls": {"stone": Color(0.76, 0.64, 0.49), "dark": Color(0.58, 0.47, 0.36),
			"roof": Color(0.62, 0.17, 0.12), "banner": Color(0.60, 0.08, 0.12)},
		"terraces": [{"row": 8, "sum": 12, "rise": 3.2, "stairs": [0, 1, 2, 3]},
				{"row": 3, "sum": 5, "rise": 3.2, "stairs": [0]}],
	},
	# 41.3 : la ville des canaux.
	"canals": {
		"family": 3,
		"others": {"tavern": 2}, # l'auberge des guildes : celle de la baleine est aux rivages
		"square": Vector2(2.0, 0.0),
		"homes": [["estate", 0.0, 1, 1], ["manor_ell", 1.0, 1, 3], ["manor", 3.0, 3, 8], ["house_two", 3.0, 3, 8],
				["house_long", 2.0, 1, 5], ["house_ell_two", 1.0, 1, 3], ["tavern", 0.0, 0, 0]],
		"bands": [{"along": 10.6, "reach": [6.0, 44.0], "deep": 10.4, "weight": 5.0},
				{"around": [16.0, 20.0], "weight": 1.0}, {"around": [34.0, 38.0], "weight": 1.0}],
		"belfry": {"front": [15.0, 26.0]},
		"home": {"facade": "timber", "cover": "tiles", "timber": Color(0.13, 0.11, 0.10), "quoins": false,
			"wall_colors": [Color(0.52, 0.66, 0.64), Color(0.66, 0.60, 0.62)],
			"roof_colors": [Color(0.12, 0.36, 0.35), Color(0.16, 0.44, 0.42)]},
		"walls": {"stone": Color(0.52, 0.56, 0.63), "dark": Color(0.36, 0.40, 0.46),
			"roof": Color(0.12, 0.38, 0.37), "banner": Color(0.15, 0.55, 0.51)},
		"canal": {"x": -14.0, "half": 38.0, "width": 8.4, "drop": 0.75, "deep": 1.9, "bridges": [-24.0, 24.0]},
		"moat": {"radius": 74.0, "width": 9.0, "drop": 0.8, "slope": 0.4, "flat": 86.0},
		"water": CANAL_WATER,
	},
}

## 42.2 : la citadelle noire, au milieu de l'île. Repère du château (sans rotation).
## moat     : douve carrée. half : du centre à son milieu ; corner : rayon des coins ; le reste
##            comme les douves des villes
## bridge   : un pont devant chacune des quatre portes, au niveau de la cour (rise)
## towers   : tours rondes [face, corner] ; radius, top : haut du mur, roof : la flèche
## donjon   : corps de logis derrière la salle du trône ; spire : sa haute tour, r et top
## braziers : devant chaque porte, écart au milieu et distance au centre
## crags    : rochers noirs de la rive
const CITADEL := {
	"walls": {"stone": Color(0.24, 0.26, 0.34), "dark": Color(0.13, 0.14, 0.19),
		"roof": Color(0.10, 0.11, 0.17), "banner": Color(0.47, 0.05, 0.11), "rock": Color(0.17, 0.17, 0.21)},
	"paving": Color(0.36, 0.37, 0.42),
	"moat": {"half": 80.0, "corner": 10.0, "width": 10.0, "drop": 3.2, "slope": 0.7, "flat": 100.0},
	"water": {"shallow": Color(0.30, 0.09, 0.07), "deep": Color(0.11, 0.03, 0.03),
		"flow_speed": 0.2, "streaks": 0.08, "wave_slope": 0.12, "source_length": 0.01, "foam_edge": 0.02},
	"bridge": {"length": 24.0, "rise": 0.05},
	"towers": {"corner": {"radius": 6.0, "top": 21.0},
		"gate": {"radius": 3.6, "top": 17.5, "x": 7.0}},
	"donjon": {"pos": Vector2(0, -25.5), "size": Vector3(20, 25, 7)},
	"braziers": {"size": Vector3(1.3, 1.5, 1.3), "x": 7.5, "out": 62.6},
	"ravens": {"x": 7.6, "out": 67.5}, # deux corbeaux de pierre devant chaque porte
	"crags": {"count": 28, "out": [87.5, 93.0], "axis": 12.0, "size": [3.5, 7.0], "high": [4.0, 9.0]},
}

const RAIL := 0.9          ## parapet au bord d'une terrasse
const STAIR_HALF := 4.0    ## demi-largeur d'un escalier de terrasse
const STAIR_STEP := 0.16   ## hauteur de ses marches
## Dans un village à relief ou à eau, les chemins sont retracés en deçà de « inner », et font le
## tour des terrasses à « ring » du centre.
const STREETS := {"inner": 48.0, "ring": 40.5, "town": 56.0}


static func style_for(seed_value: int, tier: int, rank: int) -> String:
	var list: Array = ORDER.get(tier, [])
	return "" if list.is_empty() else list[posmod(rank + seed_value, list.size())]


static func porches(b: Dictionary) -> Array:
	return PORCHES[b.kind][b.work] if PORCHES.has(b.kind) else []


## Le style d'un village ({} sans style).
static func of(village: Dictionary) -> Dictionary:
	return STYLES.get(village.get("style", ""), {})
