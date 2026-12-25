extends RefCounted
## Grottes creusées dans des montagnes, en plus de la caverne du troll (lair_catalog.gd).
## Que des données : pour ajouter une grotte, on ajoute une entrée dans CAVES. cave_plan.gd
## les bâtit, cave_loot.gd les remplit, cave_mesh.gd les dessine.
##
## count   : nombre visé par île (un échec de placement est toléré)
## zones   : bandes « inland » (0 rivage, 1 centre), prises à tour de rôle
## radius, ring, cover, outer, floor, fires : comme dans lair_catalog.gd
## massif  : la montagne, comme dans lair_catalog.gd. through : une seconde entrée à
##           l'opposé, la grotte traverse. max_gap : écart de niveau toléré entre la salle et
##           le terrain devant une entrée. max_fill, max_dig : de combien le terrain naturel
##           peut descendre sous le sol de la salle, et s'élever au-dessus.
## crew    : par niveau de secteur (1 côte, 2 arrière-pays, 3 hautes terres), ses monstres
##           [sorte (creature_catalog.gd), nombre]
## spots   : où attend le butin [vers l'entrée, en travers] (m)
## nest    : les monstres se tiennent à cette distance au plus du milieu de la salle

const Rules := preload("res://src/game/rules.gd")

## Montagne commune aux petites grottes.
const HILL := {"floor": 17.0, "rim": 23.0, "crest": 29.0, "cliff": 37.0, "foot": 56.0,
		"height": 19.0, "back": 7.0, "talus": 3.0, "rugged": 0.2,
		"half": 6.5, "bank": 11.0, "approach": 14.0,
		"cap": 23.0, "ceiling": 11.5, "drop": 3.0, "peak": 34.0, "lean": 5.0,
		"tunnel": 7.0, "mouth": 34.0, "max_gap": 7.0, "max_fill": 14.0, "max_dig": 40.0,
		"trees": 60, "rocks": 16}
## La même, percée de part en part.
const PIERCED := {"floor": 17.0, "rim": 23.0, "crest": 29.0, "cliff": 37.0, "foot": 56.0,
		"height": 19.0, "back": 9.0, "talus": 3.0, "rugged": 0.2,
		"half": 6.5, "bank": 11.0, "approach": 14.0,
		"cap": 23.0, "ceiling": 11.5, "drop": 3.0, "peak": 34.0, "lean": 0.0,
		"tunnel": 7.0, "mouth": 34.0, "max_gap": 7.0, "max_fill": 14.0, "max_dig": 40.0,
		"trees": 60, "rocks": 16, "through": true}

const CAVES := {
	"bat_tunnel": {
		"name": "Boyau des chauves-souris", "count": 2, "zones": [[0.13, 0.27], [0.32, 0.55]],
		"radius": 15.0, "massif": PIERCED,
		"ring": {"kind": "rockwall", "count": 16, "size": Vector3(6.4, 8.0, 5.0), "gaps": [15, 0, 1, 7, 8, 9]},
		"cover": [["boulder", 7.5, 60.0, Vector3(2.4, 2.8, 2.4)], ["boulder", 7.5, 240.0, Vector3(2.4, 2.6, 2.4)]],
		"outer": [], "floor": Color(0.38, 0.34, 0.31),
		"fires": [[0.0, 10.5], [0.0, -10.5], [25.0, 5.2], [-25.0, -5.2]],
		"crew": {1: [["bat", 3]], 2: [["bat", 4], ["spider", 1]], 3: [["bat", 4], ["spider", 2]]},
		"spots": [Vector2(3.0, 9.0), Vector2(-3.0, -9.0), Vector2(-4.0, 8.5), Vector2(4.0, -8.5)],
		"nest": 6.0,
	},
	"spider_den": {
		"name": "Antre des araignées", "count": 2, "zones": [[0.55, 0.90], [0.27, 0.55]],
		"radius": 15.0, "massif": HILL,
		"ring": {"kind": "rockwall", "count": 16, "size": Vector3(6.4, 8.0, 5.0), "gaps": [15, 0, 1]},
		"cover": [["boulder", 7.0, 75.0, Vector3(2.4, 3.0, 2.4)], ["boulder", 7.0, 285.0, Vector3(2.4, 2.6, 2.4)]],
		"outer": [], "floor": Color(0.36, 0.33, 0.28),
		"fires": [[-10.5, 0.0], [5.0, 10.0], [25.0, -5.2]],
		"crew": {1: [["spider", 2]], 2: [["spider", 3]], 3: [["spider", 3], ["brood_spider", 1]]},
		"spots": [Vector2(-8.0, 3.0), Vector2(-8.0, -3.0), Vector2(-6.0, 6.0), Vector2(-6.0, -6.0)],
		"nest": 6.0,
	},
}

## Butin d'une grotte, par niveau de secteur : « each » une fois chacun, puis « random »
## tirés sans remise dans « items ». Un peu mieux qu'un village du secteur, gardé par des
## monstres ; toujours en dessous des mini-boss et du château.
const LOOT := {
	1: {"each": [["bandage", "", 1]], "random": 2, "items": [["weapon", "spear", 0],
			["weapon", "bow", Rules.WEAPON_ARROWS], ["shield", "", 1], ["armor", "", 1]]},
	2: {"each": [["bandage", "", 2]], "random": 2, "items": [["weapon", "sword", 0],
			["weapon", "mace", 0], ["shield", "", 1], ["armor", "", 2], ["boots", "", 2]]},
	3: {"each": [["potion", "", 1]], "random": 3, "items": [["weapon", "crossbow", Rules.WEAPON_ARROWS],
			["weapon", "sword", 0], ["shield", "", 2], ["armor", "", 3], ["boots", "", 3]]},
}

## Distances minimales (m) entre le bord d'une montagne et le reste (« lair » : de milieu à
## milieu).
const GAP := {"village": 30.0, "road": 8.0, "river": 10.0, "spawn": 60.0, "castle": 180.0,
		"place": 30.0, "lair": 150.0}
const CENTRE := [240.0, 860.0] ## distance du centre de l'île où chercher
const CANDIDATES := 2500
const KEEP := 8                ## places convenables comparées
const AROUND := 56.0           ## on doit pouvoir faire le tour sans s'éloigner davantage du pied
const LOST_MAX := 4            ## recoins (cases de 4 m) du pied qui peuvent s'en trouver isolés
