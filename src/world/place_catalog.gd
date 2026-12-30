extends RefCounted
## Lieux isolés, hors des villages. Une entrée par sorte : pour ajouter un moulin ou une
## tour de guet, on ajoute une ligne ici et son bâtiment dans home_catalog.gd (et, pour un
## décor nouveau, une entrée dans PROPS et sa forme dans home_mesh.gd ou son modèle dans prop_looks.gd).
##
## count     : nombre visé par île (un échec de placement est toléré)
## buildings : [sorte, position (x, z) dans le repère du lieu, rotation] ; le premier est le
##             bâtiment principal (porte vers +z), les autres son décor
## pad       : terrain aplani (largeur, profondeur), centré sur le lieu
## zones     : bandes « inland » permises (0 rivage, 1 centre), prises à tour de rôle
## gap       : distances minimales (m) aux villages (au-delà de leur rayon), routes (au plus 24),
##             rivières, départs (plages), château et autres lieux
## height    : altitudes permises (m)
## slope     : plus forte pente du terrain autour
## forest    : préfère la lisière ou le cœur d'une forêt
## clear     : rayon sans arbre
## shore     : au bord de l'eau, porte vers les terres (avec late)
## late      : placé après les départs et la forêt, qui restent les mêmes
## start     : lieu avec du butin qui peut servir une plage de départ (start_places.gd)
## on_demand : pas de nombre visé ; bâti seulement là où une plage n'a rien (count au plus)
## own_draw  : (loot) son coffre a son propre hasard, les autres tirages ne bougent pas
## crew      : habitants du lieu [sorte de créature, place (repère du lieu), chance]
## loot      : butin posé au sol. each : un de chaque ; random : tirés au hasard dans items ;
##             yard : points dehors (repère du lieu) ; chest : objets d'un coffre [min, max]
##             chest_items : ce que tire le coffre, si ce n'est pas items
##             chest_sector : le coffre est rempli comme ceux d'un village du secteur, avec ce
##             nombre de niveaux en plus (au plus 3) ; sans lui, il tire dans items

const Rules := preload("res://src/game/rules.gd")

const FARTHEST := 880.0 ## distance maximale au centre (m) où chercher une place

## Décor plein, dehors : la collision est la boîte « size », pour la simulation comme à l'écran.
const PROPS := {
	# Sans « shape » : l'objet a ses modèles, un par style de lieu (view/prop_looks.gd).
	"log_pile": {"size": Vector3(2.2, 1.3, 4.2), "map_color": Color(0.36, 0.22, 0.12)},
	"plank_stack": {"size": Vector3(1.7, 0.95, 3.4), "map_color": Color(0.74, 0.57, 0.34)},
	"sawhorse": {"size": Vector3(2.8, 1.0, 1.0), "map_color": Color(0.45, 0.29, 0.16)},
	"rubble": {"size": Vector3(2.2, 0.9, 1.6), "map_color": Color(0.55, 0.53, 0.50)},
	"fallen_mast": {"size": Vector3(0.6, 0.7, 8.0), "map_color": Color(0.36, 0.22, 0.12)},
	# Décor des bourgs et de la cour (decor_catalog.gd).
	"cart": {"size": Vector3(2.6, 1.2, 1.4), "map_color": Color(0.45, 0.29, 0.16)},
	"hay": {"size": Vector3(2.0, 1.3, 1.0), "map_color": Color(0.82, 0.66, 0.26)},
	"barrels": {"size": Vector3(1.9, 0.95, 0.65), "map_color": Color(0.45, 0.29, 0.16)},
	"crates": {"size": Vector3(1.6, 1.25, 0.8), "map_color": Color(0.58, 0.41, 0.24)},
	"firewood": {"size": Vector3(2.2, 1.0, 0.7), "map_color": Color(0.36, 0.22, 0.12)},
	"stall": {"size": Vector3(2.6, 1.0, 1.2), "map_color": Color(0.72, 0.14, 0.10)},
	"rack": {"size": Vector3(2.2, 1.2, 0.6), "map_color": Color(0.45, 0.29, 0.16)},
	# Repaires des mini-boss (lair_catalog.gd, formes dans lair_mesh.gd, taille au choix du
	# repaire). « wall » : arrête aussi les déplacements proposés par les joueurs.
	# Portes des hautes villes (IslandGenerator._place_gates).
	"gate_post": {"size": Vector3(1.6, 6.4, 2.2), "wall": true, "map_color": Color(0.25, 0.22, 0.22)},
	"gate_wing": {"size": Vector3(4.0, 4.5, 1.6), "wall": true, "map_color": Color(0.32, 0.30, 0.30)},
	"gate_leaf": {"size": Vector3(0.3, 4.4, 3.6), "wall": true, "map_color": Color(0.36, 0.22, 0.12)},
	"crag": {"shape": "crag", "size": Vector3(7.0, 8.0, 6.0), "wall": true, "map_color": Color(0.30, 0.28, 0.27)},
	"castle_crag": {"shape": "crag", "size": Vector3(5.0, 6.0, 4.0), "wall": true, "map_color": Color(0.16, 0.16, 0.20)}, # rive de la citadelle
	"castle_raven": {"size": Vector3(2.3, 4.4, 2.3), "wall": true, "map_color": Color(0.24, 0.24, 0.30)}, # devant ses portes
	"rockwall": {"shape": "rockwall", "size": Vector3(7.0, 9.0, 5.0), "wall": true, "map_color": Color(0.30, 0.28, 0.27)},
	"boulder": {"shape": "boulder", "size": Vector3(2.6, 3.0, 2.6), "wall": true, "map_color": Color(0.36, 0.34, 0.33)},
	"menhir": {"shape": "menhir", "size": Vector3(2.4, 6.5, 1.6), "wall": true, "map_color": Color(0.60, 0.70, 0.85)},
	"ruinwall": {"shape": "ruinwall", "size": Vector3(6.4, 3.0, 1.2), "wall": true, "map_color": Color(0.45, 0.20, 0.45)},
	"grave": {"shape": "grave", "size": Vector3(1.4, 2.2, 0.6), "wall": true, "map_color": Color(0.45, 0.20, 0.45)},
	# Restes des abords d'un repaire (lair_surroundings.gd) ; « flat » : on les enjambe, les
	# chemins n'en tiennent pas compte.
	"mound": {"shape": "mound", "flat": true, "size": Vector3(1.8, 0.35, 2.8), "map_color": Color(0.33, 0.25, 0.16)},
	"bones": {"shape": "bones", "flat": true, "size": Vector3(1.6, 0.5, 1.6), "map_color": Color(0.80, 0.77, 0.66)},
	"relic": {"shape": "relic", "flat": true, "size": Vector3(0.6, 1.5, 0.6), "map_color": Color(0.45, 0.45, 0.50)},
	"deadtree": {"shape": "deadtree", "size": Vector3(1.0, 5.0, 1.0), "wall": true, "map_color": Color(0.30, 0.24, 0.18)},
	# Villages côtiers (coast_layouts.gd) : ce que leur modèle dessine déjà et qui arrête ; ici, rien à dessiner.
	"coast_wood": {"shape": "", "size": Vector3(1.0, 1.0, 1.0), "wall": true, "map_color": Color(0.36, 0.26, 0.17)},
	# Côtés des ponts (bridge_catalog.gd), hors du passage : les chemins n'en tiennent pas compte.
	"bridge_post": {"shape": "", "flat": true, "size": Vector3(1.0, 3.0, 1.0), "wall": true, "map_color": Color(0.36, 0.26, 0.17)},
	# Les ouvrages dressés dans un repaire (lair_themes.gd), dessinés par leur modèle.
	"lair_post": {"shape": "", "size": Vector3(1.0, 3.0, 1.0), "wall": true, "map_color": Color(0.30, 0.28, 0.27)},
	# La montagne du dragon, dessinée par son modèle (dragon_layouts.gd).
	"peak_stone": {"shape": "", "size": Vector3(1.0, 1.0, 1.0), "wall": true, "map_color": Color(0.36, 0.34, 0.33)},
	"coast_bone": {"shape": "", "size": Vector3(1.0, 2.6, 1.0), "wall": true, "map_color": Color(0.82, 0.80, 0.72)},
}

const PLACES := {
	"cabin": {
		"name": "Chalet abandonné", "count": 8, "start": true,
		"buildings": [["cabin", Vector2.ZERO, 0.0]],
		"pad": Vector2(8.0, 8.0),
		"zones": [[0.10, 0.24], [0.24, 0.45], [0.45, 0.85]],
		"gap": {"village": 45.0, "road": 14.0, "river": 16.0, "spawn": 55.0, "castle": 200.0, "place": 90.0},
		"height": [2.5, 80.0], "slope": 0.16, "forest": false, "clear": 8.0,
		"loot": {"each": [], "random": 3, "items": Rules.BASIC_ITEMS, "yard": [], "chest": [1, 2]},
	},
	"sawmill": {
		"name": "Scierie", "count": 3, "start": true,
		"buildings": [["sawmill", Vector2.ZERO, 0.0],
				["log_pile", Vector2(-7.6, -0.8), 0.0],
				["plank_stack", Vector2(7.2, -0.8), 0.0],
				["sawhorse", Vector2(5.4, 5.8), 0.25]],
		"pad": Vector2(19.0, 14.0),
		"zones": [[0.12, 0.30], [0.25, 0.55], [0.40, 0.80]],
		"gap": {"village": 50.0, "road": 18.0, "river": 20.0, "spawn": 60.0, "castle": 210.0, "place": 100.0},
		"height": [2.5, 80.0], "slope": 0.15, "forest": true, "clear": 13.0,
		"loot": {"each": Rules.WOOD_ITEMS, "random": 0, "items": Rules.WOOD_ITEMS,
				"yard": [Vector2(-4.6, 6.2), Vector2(2.9, 6.4), Vector2(-7.6, 3.4)], "chest": [1, 2]},
	},
	"ruin_tower": {
		"name": "Tour en ruine", "count": 2,
		"late": true,
		"buildings": [["ruin_tower", Vector2.ZERO, 0.0],
				["rubble", Vector2(-6.2, 2.0), 1.3], ["rubble", Vector2(6.2, -2.8), 1.9]],
		"pad": Vector2(15.0, 12.0),
		"zones": [[0.30, 0.55], [0.55, 0.85]],
		"gap": {"village": 45.0, "road": 16.0, "river": 16.0, "spawn": 70.0, "castle": 200.0, "place": 90.0},
		"height": [2.5, 95.0], "slope": 0.19, "forest": false, "clear": 11.0,
		"loot": {"each": [["weapon", "spyglass", 0]], "random": 1, "items": Rules.BASIC_ITEMS, "yard": [], "chest": [1, 2],
				"chest_sector": 0},
	},
	"ruin_chapel": {
		"name": "Chapelle effondrée", "count": 2,
		"late": true,
		"buildings": [["ruin_chapel", Vector2.ZERO, 0.0], ["rubble", Vector2(-6.2, -3.0), 1.7]],
		"pad": Vector2(15.0, 15.0),
		"zones": [[0.55, 0.85], [0.30, 0.55]],
		"gap": {"village": 45.0, "road": 16.0, "river": 16.0, "spawn": 70.0, "castle": 200.0, "place": 90.0},
		"height": [2.5, 95.0], "slope": 0.19, "forest": false, "clear": 11.0,
		"loot": {"each": [], "random": 1, "items": Rules.BASIC_ITEMS, "yard": [], "chest": [1, 2],
				"chest_sector": 0},
	},
	"wreck": {
		"name": "Épave", "count": 3, "shore": true, "start": true,
		"late": true,
		"buildings": [["wreck", Vector2.ZERO, 0.0], ["fallen_mast", Vector2(-4.9, -0.6), 0.14]],
		"pad": Vector2(11.0, 16.0),
		"zones": [[0.0, 0.085]],
		"gap": {"village": 40.0, "road": 10.0, "river": 14.0, "spawn": 40.0, "castle": 300.0, "place": 90.0},
		"height": [0.6, 3.0], "slope": 0.2, "forest": false, "clear": 13.0,
		"loot": {"each": [], "random": 2, "items": Rules.BASIC_ITEMS, "yard": [], "chest": [1, 2],
				"chest_sector": 0},
	},
	"outpost": {
		"name": "Campement", "count": 24, "start": true,
		"late": true, "on_demand": true,
		"buildings": [["outpost", Vector2.ZERO, 0.0]],
		"pad": Vector2(9.0, 9.0),
		"zones": [[0.0, 0.5]],
		"gap": {"village": 40.0, "road": 7.0, "river": 11.0, "spawn": 40.0, "castle": 210.0, "place": 88.0},
		"height": [1.2, 80.0], "slope": 0.19, "forest": false, "clear": 12.5,
		# Une arme simple dehors, un soin dans le coffre : peu d'objets, il y a beaucoup de
		# campements et les villages doivent rester les lieux riches.
		"loot": {"each": [["weapon", "axe", 0]], "random": 0,
				"items": [["weapon", "axe", 0]], "yard": [], "chest": [1, 1],
				"chest_items": [["bandage", "", 1], ["food", "", 1]]},
	},
	"bandit_camp": {
		"name": "Camp de bandits", "count": 3,
		"late": true,
		"buildings": [["bandit_camp", Vector2.ZERO, 0.0]],
		"pad": Vector2(17.0, 16.0),
		"zones": [[0.27, 0.55]],
		"gap": {"village": 55.0, "road": 18.0, "river": 14.0, "spawn": 90.0, "castle": 210.0, "place": 90.0},
		"height": [2.5, 90.0], "slope": 0.21, "forest": true, "clear": 13.0,
		# Le chef et deux hommes, parfois un quatrième qui guette devant.
		# Toujours un tireur parmi les hommes ; la bande, chef excepté, sort tendre une
		# embuscade près d'un chemin (creatures/camp_raids.gd). rest, wait : secondes au camp
		# et à l'affût ; reach : chemin le plus loin qu'ils vont guetter ; back : recul du
		# bord ; roam : sans chemin, distance du poste ; keeps : celui qui reste.
		"ranged": ["bandit", "bow"],
		"raid": {"rest": [50.0, 110.0], "wait": [35.0, 70.0], "reach": 70.0, "back": 5.0,
				"roam": [20.0, 35.0], "keeps": "bandit_chief"},
		"crew": [["bandit_chief", Vector2(0.0, -1.2), 1.0], ["bandit", Vector2(-1.8, 1.8), 1.0],
				["bandit", Vector2(3.0, 3.0), 1.0], ["bandit", Vector2(3.5, 8.6), 0.5]],
		"loot": {"each": [], "random": 0, "items": Rules.BASIC_ITEMS, "yard": [], "chest": [2, 3],
				"chest_sector": 1},
	},
	# Petit et fréquent entre la plage et l'arrière-pays : de quoi s'armer en chemin.
	"hunter_camp": {
		"name": "Bivouac de chasseur", "count": 4,
		"late": true,
		"buildings": [["hunter_camp", Vector2.ZERO, 0.0],
				["rack", Vector2(-4.8, 0.5), 1.57], ["firewood", Vector2(4.6, -0.5), 1.57]],
		"pad": Vector2(12.0, 9.0),
		"zones": [[0.10, 0.27], [0.27, 0.50]],
		"gap": {"village": 40.0, "road": 9.0, "river": 12.0, "spawn": 45.0, "castle": 210.0, "place": 88.0},
		"height": [1.5, 80.0], "slope": 0.19, "forest": true, "clear": 9.0,
		"loot": {"each": [["weapon", "bow", Rules.WEAPON_ARROWS]], "random": 0,
				"items": [["weapon", "bow", Rules.WEAPON_ARROWS]], "yard": [], "chest": [1, 2],
				"chest_items": [["food", "", 1], ["arrows", "", Rules.ARROW_BUNDLE], ["weapon", "dagger", 0]]},
	},
	# Les fermes : bâties par countryside.gd (CountrysideCatalog.FARM), qui nivelle leur sol.
	"farm": {
		"name": "Ferme", "count": 5,
		"late": true, "on_demand": true,
		"buildings": [["farm_house", Vector2(-9, -15), 0.0], ["farm_barn", Vector2(10, -15), 0.0]],
		"pad": Vector2(10.0, 10.0),
		"zones": [[0.10, 0.52]],
		"gap": {"village": 40.0, "road": 6.0, "river": 12.0, "spawn": 50.0, "castle": 200.0, "place": 80.0},
		"height": [2.0, 80.0], "slope": 0.2, "forest": false, "clear": 33.0,
		# Le troupeau, dans son enclos.
		"crew": [["sheep", Vector2(10, -2), 1.0], ["sheep", Vector2(14, 1), 1.0], ["sheep", Vector2(18, -1), 1.0],
				["sheep", Vector2(11, 4), 1.0], ["sheep", Vector2(17, 6), 0.8], ["sheep", Vector2(13, 7), 0.8],
				["sheep", Vector2(20, 3), 0.5]],
		"loot": {"each": [], "random": 0, "items": [["food", "", 1]], "yard": [], "chest": [1, 2], "own_draw": true},
	},
	# La seule épave gardée : de quoi tenter un joueur près de la plage, contre un combat.
	# En dernier : les lieux d'avant restent où ils étaient.
	"wrecker_wreck": {
		"name": "Épave des naufrageurs", "count": 2, "shore": true,
		"late": true,
		"buildings": [["wreck", Vector2.ZERO, 0.0], ["fallen_mast", Vector2(-4.9, -0.6), 0.14],
				["barrels", Vector2(5.4, 3.0), 1.57], ["crates", Vector2(5.4, -1.0), 1.57]],
		"pad": Vector2(13.0, 16.0),
		"zones": [[0.0, 0.085]],
		"gap": {"village": 40.0, "road": 10.0, "river": 14.0, "spawn": 50.0, "castle": 300.0, "place": 90.0},
		"height": [0.6, 3.0], "slope": 0.2, "forest": false, "clear": 13.0,
		# Un maître et deux hommes, devant la brèche de la poupe.
		"crew": [["wreck_master", Vector2(0.0, 9.0), 1.0], ["wrecker", Vector2(-3.0, 10.0), 1.0],
				["wrecker", Vector2(3.0, 10.0), 0.6]],
		"loot": {"each": [], "random": 0, "items": Rules.BASIC_ITEMS,
				"yard": [], "chest": [2, 3], "chest_sector": 1},
	},
}
