extends RefCounted
## Les maisons des villages côtiers (coast_catalog.gd), au format des formes de home_catalog.gd, qui les
## ajoute aux siennes. « made » : murs, toit et porte sont déjà dessinés par le modèle du village
## (view/site_model.gd) ; le jeu n'y pose que les meubles, et leur plan sert aux murs, aux bots et au butin. L'âtre
## des coques est aussi dans cote_1.py (son conduit monte de là) : les changer ensemble.

const HULL := Color(0.24, 0.18, 0.13)
const TURF := Color(0.30, 0.42, 0.20)

const HOMES := {
	# 39.1 : une coque de bateau retournée. L'arrière effilé est fermé par une étagère.
	"hull_house": {
		"base": "hut", "made": true, "greenery": {}, "lamp": false, "thick": 0.0,
		"size_min": Vector3(6.2, 2.4, 9.25), "size_max": Vector3(7.0, 2.4, 11.25),
		"wall": 0.3, "roof": 0.81, "knee": Vector2(0.6, 0.17), "overhang": 0.15,
		"door_at": 0.0, "door_w": 1.4, "door_h": 2.1, "front": [], "back": [], "right": [], "left": [],
		"wings": [[-1.0, -0.16, 1.0, 1.0, 1, 1], [-0.80, -0.62, 0.80, -0.16, 1, 1]],
		"hearth_side": 2, "map_color": HULL,
		"furniture": [
			["hearth", Vector2(1, 1), Vector2(-0.8, -4.7), Vector3(0.8, 1.2, 1.4)],
			["bench", Vector2(0, 0), Vector2(-0.85, -0.75), Vector3(0.33, 0.45, 1.3)],
			["table", Vector2(0, 0), Vector2(-0.4, -0.8), Vector3(0.8, 0.75, 1.4)],
			["bench", Vector2(0, 0), Vector2(0.52, -0.75), Vector3(0.33, 0.45, 1.3)],
			["barrel", Vector2(1, 1), Vector2(-0.85, -0.85), Vector3(0.7, 0.9, 0.7)],
			["bed", Vector2(-1, -1), Vector2(0, 0.45), Vector3(1.0, 0.55, 1.9), 1],
			["chest", Vector2(1, 0), Vector2(-0.85, -0.15), Vector3(0.65, 0.55, 0.85), 1], # la coque se resserre derrière
			["shelf", Vector2(0, -1), Vector2(-1.0, 0), Vector3(2.0, 1.7, 0.4), 1],
		],
	},
	# La grande nef du jarl, sur sa terrasse : la salle où le village se retrouve le soir.
	"hull_hall": {
		"base": "hull_house", "lived": true,
		"size_min": Vector3(11.0, 3.4, 19.8), "size_max": Vector3(11.0, 3.4, 19.8),
		"wall": 0.35, "roof": 0.96, "knee": Vector2(0.72, 0.27), "door_w": 1.9, "door_h": 2.4,
		"front": [], "back": [], "right": [], "left": [],
		"wings": [[-1.0, -0.16, 1.0, 1.0, 1, 1], [-0.83, -0.59, 0.83, -0.16, 1, 1], [-0.56, -0.84, 0.56, -0.59, 1, 1]],
		"stage": [Vector2(-1, -1), Vector2(0.1, 0.1), Vector3(2.2, 0.25, 1.6)],
		"crew": [
			["musician", Vector2(-1, -1), Vector2(1.2, 0.9)],
			["patron", Vector2(0, 0), Vector2(1.4, 1.0)],
			["patron", Vector2(0, 0), Vector2(-1.3, 2.4)],
		],
		"furniture": [
			# Deux longues tables de part et d'autre de l'allée : on passe aussi derrière les bancs.
			["bench", Vector2(0, 0), Vector2(2.05, -1.4), Vector3(0.38, 0.45, 4.0)],
			["table", Vector2(0, 0), Vector2(2.55, -1.4), Vector3(0.9, 0.75, 4.0)],
			["bench", Vector2(0, 0), Vector2(3.57, -1.4), Vector3(0.38, 0.45, 4.0)],
			["bench", Vector2(0, 0), Vector2(-3.95, -1.4), Vector3(0.38, 0.45, 4.0)],
			["table", Vector2(0, 0), Vector2(-3.45, -1.4), Vector3(0.9, 0.75, 4.0)],
			["bench", Vector2(0, 0), Vector2(-2.43, -1.4), Vector3(0.38, 0.45, 4.0)],
			["barrel", Vector2(1, 1), Vector2(-0.85, -0.85), Vector3(0.75, 0.95, 0.75)],
			["barrel", Vector2(-1, 1), Vector2(0.1, -0.85), Vector3(0.75, 0.95, 0.75)],
			["hearth", Vector2(1, 0), Vector2(-0.9, -0.9), Vector3(0.9, 1.5, 1.8), 1],
			["shelf", Vector2(-1, 0), Vector2(0, -0.9), Vector3(0.45, 1.9, 1.8), 1],
			["chest", Vector2(-1, -1), Vector2(0.55, 0.45), Vector3(1.1, 0.6, 0.7), 2], # la coque arrondit les coins
			["chest", Vector2(1, -1), Vector2(-1.65, 0.45), Vector3(1.1, 0.6, 0.7), 2],
		],
	},
	# 39.3 : une maison de tourbe adossée aux côtes de la baleine, étroite et profonde.
	"turf_house_west": {
		"base": "hut", "made": true, "greenery": {}, "lamp": false, "thick": 0.0,
		"size_min": Vector3(3.84, 2.15, 5.9), "size_max": Vector3(3.84, 2.15, 9.1),
		"wall": 0.3, "roof": 1.28, "overhang": 0.15,
		"door_at": -0.286, "door_w": 1.2, "door_h": 2.05, "front": [], "back": [], "right": [], "left": [],
		"wings": [[-1.0, -1.0, 1.0, 1.0, 1, 1]],
		"hearth_side": 2, "map_color": TURF,
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.0, 0.55, 1.9)],
			["chest", Vector2(1, -1), Vector2(-0.85, 0), Vector3(0.85, 0.55, 0.65)],
			["hearth", Vector2(1, 0), Vector2(-0.6, -0.4), Vector3(0.6, 1.0, 1.1)],
			["barrel", Vector2(1, 1), Vector2(-0.65, -0.65), Vector3(0.6, 0.85, 0.6)],
		],
	},
	"turf_house_west_bare": {
		"base": "turf_house_west",
		"furniture": [
			["bed", Vector2(-1, -1), Vector2(0, 0), Vector3(1.0, 0.55, 1.9)],
			["shelf", Vector2(1, -1), Vector2(-1.1, 0), Vector3(1.1, 1.6, 0.35)],
			["barrel", Vector2(1, 1), Vector2(-0.65, -0.65), Vector3(0.6, 0.85, 0.6)],
		],
	},
	"turf_house_east": {
		"base": "turf_house_west", "door_at": 0.286, "hearth_side": 3,
		"furniture": [
			["bed", Vector2(1, -1), Vector2(-1.0, 0), Vector3(1.0, 0.55, 1.9)],
			["chest", Vector2(-1, -1), Vector2(0, 0), Vector3(0.85, 0.55, 0.65)],
			["hearth", Vector2(-1, 0), Vector2(0, -0.4), Vector3(0.6, 1.0, 1.1)],
			["barrel", Vector2(-1, 1), Vector2(0.05, -0.65), Vector3(0.6, 0.85, 0.6)],
		],
	},
	"turf_house_east_bare": {
		"base": "turf_house_east",
		"furniture": [
			["bed", Vector2(1, -1), Vector2(-1.0, 0), Vector3(1.0, 0.55, 1.9)],
			["shelf", Vector2(-1, -1), Vector2(0, 0), Vector3(1.1, 1.6, 0.35)],
			["barrel", Vector2(-1, 1), Vector2(0.05, -0.65), Vector3(0.6, 0.85, 0.6)],
		],
	},
	# La grande salle sous l'échine.
	"whale_hall": {
		"base": "turf_house_west", "lived": true,
		"size_min": Vector3(8.3, 2.5, 13.9), "size_max": Vector3(8.3, 2.5, 13.9),
		"wall": 0.35, "roof": 0.46, "door_at": 0.0, "door_w": 1.7, "door_h": 2.35, "hearth_side": 3,
		"stage": [Vector2(0, -1), Vector2(-1.5, 0.1), Vector3(3.0, 0.25, 1.4)],
		"crew": [
			["musician", Vector2(0, -1), Vector2(0.0, 0.85)],
			["patron", Vector2(0, -1), Vector2(-1.4, 3.6)],
			["patron", Vector2(0, -1), Vector2(1.3, 4.4)],
		],
		"furniture": [
			["hearth", Vector2(-1, 0), Vector2(0, -2.2), Vector3(0.9, 1.4, 1.8)],
			# Deux tables en quinconce : on fait le tour de chacune.
			["bench", Vector2(0, 0), Vector2(0.78, -1.8), Vector3(0.35, 0.45, 3.0)],
			["table", Vector2(0, 0), Vector2(1.25, -1.8), Vector3(0.8, 0.75, 3.0)],
			["bench", Vector2(0, 0), Vector2(2.17, -1.8), Vector3(0.35, 0.45, 3.0)],
			["bench", Vector2(0, 0), Vector2(-2.47, 1.95), Vector3(0.35, 0.45, 3.0)],
			["table", Vector2(0, 0), Vector2(-2.0, 1.95), Vector3(0.8, 0.75, 3.0)],
			["bench", Vector2(0, 0), Vector2(-1.08, 1.95), Vector3(0.35, 0.45, 3.0)],
			["chest", Vector2(-1, -1), Vector2(0, 0), Vector3(1.1, 0.6, 0.7)],
			["chest", Vector2(1, -1), Vector2(-1.1, 0), Vector3(1.1, 0.6, 0.7)],
			["barrel", Vector2(1, 1), Vector2(-0.8, -0.8), Vector3(0.75, 0.95, 0.75)],
		],
	},
}
