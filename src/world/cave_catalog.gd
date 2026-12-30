extends RefCounted
## Grottes creusées dans des montagnes, en plus de la caverne du troll (lair_catalog.gd) : des
## réseaux de galeries, de salles et d'embranchements. Que des données.
## Ajouter une grotte : une entrée dans CAVES. Ajouter un tracé : une entrée dans LAYOUTS.
## cave_net.gd calcule leur forme, cave_plan.gd les place, cave_loot.gd les remplit,
## cave_net_mesh.gd les dessine.
##
## CAVES. count : nombre visé par île (un échec de placement est toléré)
## zones   : bandes « inland » (0 rivage, 1 centre), prises à tour de rôle
## layouts : tracés possibles (LAYOUTS), du préféré au plus facile à loger
## must    : bande « inland » élargie pour la première, si ses zones n'ont pas de place : on
##           veut en trouver une sur chaque île
## theme   : son allure (lair_themes.gd) : abris, étais, ouvrage des entrées
## floor   : couleur du sol. sign : ce qui signale l'entrée (cave_net_mesh.gd « SIGNS »)
## crew    : par niveau de secteur (1 côte, 2 arrière-pays, 3 hautes terres), ses monstres
##           [sorte (creature_catalog.gd), nombre, où : rôle d'une salle, ou « patrol » : la
##           bande fait le tour des salles]

const Rules := preload("res://src/game/rules.gd")

## Tracés, en cases de 4 m, le long des axes et des diagonales seulement (c'est ce qui garantit
## une galerie praticable) ; chaque île les tourne et les retourne.
## rooms  : nom -> [centre, demi-côtés, hauteur (m), rôle]. Rôles : hall (la salle du
##          milieu, en premier), store (butin), den (repaire).
## ways   : galeries, d'un point à l'autre. Écart entre deux axes : 4 cases ; entre un axe et
##          le bord d'une salle : 3.
## mouths : entrées [point, direction vers dehors].
## boulders : rochers à couvert dans les salles.
const LAYOUTS := {
	# Trois entrées, une boucle au levant et une crypte au sud.
	"warren": {
		"rooms": {
			"hall": [Vector2i(0, 0), Vector2i(3, 2), 7.5, "hall"],
			"den": [Vector2i(-7, -6), Vector2i(2, 2), 6.5, "den"],
			"nook": [Vector2i(7, -8), Vector2i(2, 1), 5.5, "store"],
			"store": [Vector2i(7, 7), Vector2i(2, 2), 6.5, "store"],
			"crypt": [Vector2i(-7, 8), Vector2i(2, 2), 6.0, "den"],
		},
		"ways": [
			[Vector2i(-11, 3), Vector2i(-8, 3), Vector2i(-5, 0), Vector2i(-3, 0)],
			[Vector2i(3, 0), Vector2i(6, 0), Vector2i(8, -2), Vector2i(11, -2)],
			[Vector2i(0, -2), Vector2i(0, -6), Vector2i(-5, -6)],
			[Vector2i(0, -6), Vector2i(2, -8), Vector2i(5, -8)],
			[Vector2i(0, 2), Vector2i(0, 5), Vector2i(2, 7), Vector2i(5, 7)],
			[Vector2i(8, 5), Vector2i(8, -2)],
			[Vector2i(0, 5), Vector2i(-3, 8), Vector2i(-5, 8)],
			[Vector2i(-7, 10), Vector2i(-7, 12)],
		],
		"mouths": [[Vector2i(-11, 3), Vector2i(-1, 0)], [Vector2i(11, -2), Vector2i(1, 0)],
				[Vector2i(-7, 12), Vector2i(0, 1)]],
		"boulders": [Vector2(-1.4, -0.9), Vector2(1.6, 1.0)],
	},
	# On traverse, ou l'on se perd dans les deux boucles.
	"passage": {
		"rooms": {
			"hall": [Vector2i(0, 0), Vector2i(2, 2), 7.0, "hall"],
			"nook": [Vector2i(5, -7), Vector2i(2, 1), 5.5, "store"],
			"pit": [Vector2i(-5, 6), Vector2i(2, 2), 6.0, "store"],
		},
		"ways": [
			[Vector2i(-9, -2), Vector2i(-6, -2), Vector2i(-4, 0), Vector2i(-2, 0)],
			[Vector2i(2, 0), Vector2i(4, 0), Vector2i(6, 2), Vector2i(9, 2)],
			[Vector2i(0, -2), Vector2i(0, -5), Vector2i(2, -7), Vector2i(3, -7)],
			[Vector2i(5, -6), Vector2i(5, -1), Vector2i(4, 0)],
			[Vector2i(0, 2), Vector2i(0, 4), Vector2i(-2, 6), Vector2i(-3, 6)],
			[Vector2i(-5, 4), Vector2i(-5, 1), Vector2i(-4, 0)],
		],
		"mouths": [[Vector2i(-9, -2), Vector2i(-1, 0)], [Vector2i(9, 2), Vector2i(1, 0)]],
		"boulders": [Vector2(0.9, -0.9)],
	},
	# Une grande salle à l'écart, deux entrées en équerre.
	"elbow": {
		"rooms": {
			"hall": [Vector2i(3, 0), Vector2i(3, 3), 8.0, "hall"],
			"den": [Vector2i(-5, -6), Vector2i(2, 2), 6.0, "store"],
			"pit": [Vector2i(-3, 6), Vector2i(2, 1), 5.5, "store"],
		},
		"ways": [
			[Vector2i(-9, 1), Vector2i(-6, 1), Vector2i(-5, 0), Vector2i(0, 0)],
			[Vector2i(-5, -4), Vector2i(-5, 0)],
			[Vector2i(3, -3), Vector2i(3, -7), Vector2i(4, -8), Vector2i(4, -10)],
			[Vector2i(-3, -6), Vector2i(3, -6)],
			[Vector2i(3, 3), Vector2i(3, 5), Vector2i(2, 6), Vector2i(-1, 6)],
			[Vector2i(-5, 6), Vector2i(-6, 5), Vector2i(-6, 1)],
		],
		"mouths": [[Vector2i(-9, 1), Vector2i(-1, 0)], [Vector2i(4, -10), Vector2i(0, -1)]],
		"boulders": [Vector2(1.6, 1.4), Vector2(4.4, -1.4)],
	},
}

const CAVES := {
	"goblin_warren": {
		"name": "Terrier des gobelins", "theme": "mine", "count": 2, "zones": [[0.16, 0.50], [0.50, 0.92]],
		"must": [0.10, 0.95], "layouts": ["warren", "elbow", "passage"], "floor": Color(0.38, 0.32, 0.25), "sign": "skulls",
		"crew": {
			1: [["goblin", 4, "hall"], ["goblin", 4, "patrol"]],
			2: [["goblin", 4, "hall"], ["goblin", 6, "patrol"], ["goblin_archer", 2, "hall"], ["goblin", 2, "store"]],
			3: [["goblin_chief", 1, "hall"], ["goblin", 4, "hall"], ["goblin", 6, "patrol"],
					["goblin_archer", 4, "store"]]},
	},
	"bat_tunnel": {
		"name": "Boyau des chauves-souris", "theme": "crystals", "count": 1, "zones": [[0.13, 0.40]],
		"layouts": ["passage"], "floor": Color(0.38, 0.34, 0.31), "sign": "",
		"crew": {1: [["bat", 6, "hall"]], 2: [["bat", 8, "hall"], ["spider", 2, "store"]],
				3: [["bat", 8, "hall"], ["spider", 4, "store"]]},
	},
	"spider_den": {
		"name": "Antre des araignées", "theme": "temple", "count": 1, "zones": [[0.30, 0.90]],
		"layouts": ["elbow"], "floor": Color(0.36, 0.33, 0.28), "sign": "webs",
		"crew": {1: [["spider", 4, "hall"]], 2: [["spider", 4, "hall"], ["spider", 2, "store"]],
				3: [["brood_spider", 1, "hall"], ["spider", 4, "hall"], ["spider", 2, "store"]]},
	},
}

## La patrouille : pause à chaque salle (s), écart entre ses membres (m), et distance à
## laquelle elle s'estime arrivée.
const PATROL := {"rest": [4.0, 9.0], "spread": 2.2, "arrive": 4.0}

## Forme commune (m). half : demi-largeur d'une galerie ; tall : sa hauteur ; round : exposant
## de sa coupe (2 : ellipse, plus : plus carrée).
## cover : la montagne dépasse le sol d'autant au moins, et le terrain naturel de « rise » ;
## crag : la pointe, en plus ; rugged : part tirée au bruit ; lumps : bosses du sommet. cliff : la falaise descend
## jusqu'à cette distance du vide, à « talus » m du sol ; foot : le pied.
## approach : cases creusées devant une entrée. max_gap : écart de niveau entre deux entrées ;
## max_fill, max_dig : de combien le terrain naturel peut descendre sous le sol, et s'élever
## au-dessus. dip : de combien une salle s'enfonce ou s'élève au plus ; slope : pente permise.
const SHAPE := {"half": 4.0, "tall": 5.2, "round": 2.6, "cover": 12.0, "rise": 11.0,
		"crag": 27.0, "rugged": 0.7, "lumps": 9.0, "cliff": 12.0, "talus": 3.0, "foot": 30.0, "approach": 8,
		"max_gap": 9.0, "max_fill": 16.0, "max_dig": 45.0, "dip": 2.2, "slope": 0.45,
		"trees": 46, "rocks": 14}

## Feux. step : une torche tous les tant de m de galerie ; aside : à cette distance de l'axe ;
## porch : devant une entrée, [vers dehors, en travers] ; foot : rayon d'assise, posé au plus bas
## de son sol pour ne jamais flotter.
const TORCHES := {"foot": 1.1, "step": 14.0, "aside": 3.0, "porch": Vector2(1.6, 3.1)}
## Étais de bois le long des galeries : un tous les tant de m.
const PROPS_STEP := 13.0

## Butin d'une grotte, par niveau de secteur : « each » une fois chacun, puis « random »
## tirés sans remise dans « items ». Un peu mieux qu'un village du secteur, gardé par des
## monstres ; toujours en dessous des mini-boss et du château.
const LOOT := {
	1: {"each": [["bandage", "", 1]], "random": 3, "items": [["weapon", "spear", 0],
			["weapon", "bow", Rules.WEAPON_ARROWS], ["shield", "", 1], ["armor", "", 1]]},
	2: {"each": [["bandage", "", 2]], "random": 3, "items": [["weapon", "sword", 0],
			["weapon", "mace", 0], ["shield", "", 1], ["armor", "", 2], ["boots", "", 2]]},
	3: {"each": [["potion", "", 1]], "random": 4, "items": [["weapon", "crossbow", Rules.WEAPON_ARROWS],
			["weapon", "sword", 0], ["shield", "", 2], ["armor", "", 3], ["boots", "", 3]]},
}

## Le coffre caché, au fond de la salle la plus loin des entrées, dans le coin le plus reculé
## (sans torche, hors de la grande salle) : « each » une fois chacun, puis « random » tirés dans les « items » de LOOT.
## margin : cases entre lui et les parois.
const CHEST := {"each": [["potion", "", 1]], "random": 2, "margin": 0.8}

## Distances minimales (m) entre le vide d'une grotte et le reste (« lair » : de milieu à
## milieu).
const GAP := {"village": 36.0, "road": 8.0, "river": 10.0, "spawn": 85.0, "castle": 180.0,
		"place": 42.0, "lair": 140.0, "building": 36.0}
const CENTRE := [240.0, 860.0] ## distance du centre de l'île où chercher
const CANDIDATES := 4000
const KEEP := 6                ## places convenables comparées
const AROUND := 56.0           ## on doit pouvoir faire le tour sans s'éloigner davantage du pied
const LOST_MAX := 4            ## recoins (cases de 4 m) du pied qui peuvent s'en trouver isolés
