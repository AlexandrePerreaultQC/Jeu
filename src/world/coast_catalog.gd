extends RefCounted
## Les villages côtiers choisis par Alexandre : 39.1 « Les Coques renversées » et 39.3 « La Grande Baleine ».
## Où ils se posent, comment la grève épouse l'île, leurs habitants et les ouvrages où l'on monte. Leurs plans
## (maisons, murs, relief, chemins) viennent des modèles : coast_layouts.gd. Mode d'emploi : docs/monde.md,
## « Villages côtiers ».
##
## Repère d'un village : son milieu en (0, 0), la mer vers +z, en mètres.

## tier, radius : comme ceux des autres villages (IslandGenerator.TIERS), dont il prend la place d'un hameau
## solid : la sorte (place_catalog.gd) de ses murs et de ses meubles dehors
## decks : ouvrages où l'on monte [sorte (DECKS), x, z, cap en degrés]
## folk  : habitants, à la place de ceux d'un hameau (CreatureCatalog.VILLAGERS)
const VILLAGES := {
	"coques": {
		"tier": 1, "radius": 44.0, "solid": "coast_wood",
		"decks": [["coast_ship", 25.0, 25.0, -64.0], ["coast_pier", -20.0, 57.5, 0.0]],
		"folk": {"pauper": 1, "farmer": 1, "villager": 3, "pedlar": 1},
	},
	"baleine": {
		"tier": 1, "radius": 44.0, "solid": "coast_bone",
		"decks": [["coast_jetty", -18.5, 57.5, 0.0]],
		"folk": {"pauper": 2, "farmer": 1, "villager": 2, "pedlar": 1},
	},
}

## Le choix du rivage. Un village regarde le sud, l'est, le nord ou l'ouest : sa grève suit la grille de l'île.
const SITE := {
	"span": 640.0,        ## jusqu'où chercher, de part et d'autre de chaque axe de l'île
	"step": 8.0,          ## une place essayée tous les tant de mètres de rivage
	"shore": 55.0,        ## du milieu du village à la ligne d'eau
	"wide": 56.0,         ## demi-largeur du rivage regardé…
	"bend": 16.0,         ## … qui ne s'écarte pas de plus que cela d'une ligne droite
	"bend_cost": 0.1,     ## ce que vaut 1 m de courbe, en mètres de relief à changer
	"sample": 12.0,       ## un point de relief comparé tous les tant de mètres
	"river": 16.0,        ## écart aux rivières
	"village": 70.0,      ## écart aux autres villages, au-delà des deux rayons
	"apart": 350.0,       ## entre deux villages côtiers
	"best": 24,           ## le sort choisit parmi les tant de rivages les plus francs
}

## La grève du plan remplace le relief dans CORE, puis s'y fond sur FADE mètres.
const CORE := Rect2(-46.0, -52.0, 92.0, 120.0)
const FADE := 28.0
const BANK := Vector2(4.0, 16.0)  ## distance d'une rivière : rien ne change / le plan s'applique en entier
const GATE := Vector2(58.0, -7.0) ## où le chemin de l'île rejoint celui du village
const BEACH_CLEAR := 8.0          ## les départs des joueurs restent à cette distance du village

## Part « inland » (island_data.gd) selon la distance à la mer : l'herbe sous les maisons, le sable en bas.
const INLAND: Array[Vector2] = [Vector2(-80.0, 0.150), Vector2(-20.0, 0.105), Vector2(4.0, 0.092),
		Vector2(16.0, 0.080), Vector2(28.0, 0.060), Vector2(40.0, 0.035), Vector2(52.0, 0.012), Vector2(76.0, -0.010)]

## Ouvrages où l'on monte, déjà dessinés par le modèle (coast_decks.gd en fait un plan de deck_plan.gd).
## size : emprise pleine, le dessus est le pont ; sink : enfoncé d'autant sous le sol de son milieu
## rail : hauteur du bastingage ; bow : largeur du pont à chaque bout, en part du milieu ; gate : l'ouverture
## du bastingage à tribord (z de, à) ; gangway : la passerelle [x au sol, z, demi-largeur]
## blocks : ce qui encombre le pont [x0, z0, x1, z1, hauteur] ; walk : par où passent les bots, du sol au bout
## spots : butin ; level : hauteur du pont au-dessus de la mer (sinon au-dessus du sol)
## moored : coques amarrées le long, où l'on peut sauter [x0, z0, x1, z1, hauteur de leur pont au-dessus de la mer]
const DECKS := {
	"coast_ship": {
		"size": Vector3(4.8, 1.8, 14.0), "sink": 0.0, "rail": 0.9, "bow": 0.55,
		"gate": Vector2(0.4, 2.0), "gangway": Vector3(6.6, 1.2, 0.72),
		"blocks": [
			[-0.2, 0.15, 0.2, 0.55, 6.0], [-1.65, -2.0, -0.85, -1.2, 0.8], [0.8, -1.3, 1.6, -0.5, 0.8],
			[-1.55, 2.6, -0.75, 3.4, 0.8], [0.65, 3.6, 1.45, 4.4, 0.8], [-1.3, 4.9, -0.5, 5.7, 0.8],
			[-1.15, -4.35, 0.65, -3.85, 1.02], [0.1, -5.9, 0.8, -5.1, 0.9], [-0.8, -5.3, -0.1, -4.6, 0.9],
		],
		"walk": [Vector2(7.6, 1.2), Vector2(6.3, 1.2), Vector2(2.0, 1.2), Vector2(0.6, 1.3), Vector2(-0.3, -2.6)],
		"spots": [Vector2(-0.3, -2.8), Vector2(0.2, 2.0)],
	},
	"coast_pier": {
		"size": Vector3(2.6, 3.6, 29.2), "level": 1.26, "walk": [Vector2(0.0, -16.2), Vector2(0.0, -13.6), Vector2(0.0, 13.6)],
		"spots": [Vector2(0.0, 12.0)],
		"moored": [[2.75, 0.8, 6.05, 10.2, 0.34], [3.15, 10.2, 5.2, 12.2, 0.34], [3.6, -1.2, 5.65, 0.8, 0.34],
			[-4.3, 2.4, -2.9, 6.6, 0.24], [-4.05, -4.8, -2.75, -1.2, 0.22]],
	},
	"coast_jetty": {
		"size": Vector3(2.5, 3.7, 29.2), "level": 1.36, "walk": [Vector2(0.0, -16.2), Vector2(0.0, -13.6), Vector2(0.0, 13.6)],
		"spots": [Vector2(0.0, 12.0)],
		"moored": [[2.0, -1.9, 3.4, 2.9, 0.24], [-3.5, 4.8, -2.1, 9.2, 0.24], [1.95, 8.2, 3.25, 12.0, 0.24]],
	},
}
