extends RefCounted
## Le scénario de la vidéo d'intro, rien d'autre : changer le film = changer ces données.
## Le plateau (stage.gd) les joue avec les vrais modèles du jeu.
##
## Chaque plan : seconds ; place (stage.gd, _place : le repère du plan) ; hour, cloud ; fov ;
## camera : suite de [seconde, œil, cible] ; cast : ce qui joue ; caption : phrase à l'écran ;
## iris : le plan s'ouvre et se ferme en rond ; title : le titre du jeu, à cette seconde.
## Les points sont en mètres dans le repère du lieu : x vers la droite, y au-dessus du sol du
## lieu, z vers l'AVANT.
##
## cast : {as: fighter, animal, boss ou boat, path: suite de [seconde, x, avant], …} ;
## face : où regarder à l'arrêt (x, avant) ; foes : suite de [seconde, numéro (dans cast)],
## l'adversaire qu'on ne quitte pas des yeux de près ; cues : suite de [seconde, méthode, arguments] ;
## from : seconde d'apparition. Ils se posent au sol tout seuls.
## haze : part de la brume de l'air qu'on garde (1 par défaut), pour voir l'île de haut.
## strikes : suite de [seconde où part le coup, qui, arme, sur qui, issue] ; l'issue est une clé
## de HitFeel.FEEL, ou « fall » : la victime tombe. shakes : suite de [seconde, mètres].
## beam : seconde où monte la colonne de lumière ; gates : où s'ouvrent les portes ;
## mist : suite de [seconde, rayon].

const ISLAND := 1        ## l'île du tournage
const FOE_NEAR := 5.0    ## mètres : en deçà, on fait face à son adversaire
const IRIS_SECONDS := 0.55
const CAPTION_SECONDS := 0.4 ## fondu des phrases
## Fabriquée par tools/music/compose_intro.py, qui affiche où commence chaque partie : aube 0 s,
## marche 6,67, bataille 13,33, lumière 26,67, couronne 33,33, dernier coup 43,33.
const MUSIC := "res://assets/music/intro.ogg"

const SHOTS: Array[Dictionary] = [
	{"name": "aube", "seconds": 6.67, "place": "island", "haze": 0.02, "hour": 7.2, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-700, 620, -1500), Vector3(0, 0, -100)], [6.67, Vector3(-240, 400, -1110), Vector3(0, 0, -100)]],
		"caption": "Cinquante aventuriers, une seule île.", "iris": true},
	{"name": "plage", "seconds": 6.66, "place": "beach", "hour": 7.6, "cloud": 0.12, "fov": 55.0,
		"camera": [[0.0, Vector3(9, 2.2, 13), Vector3(-1, 1.6, -6)], [6.66, Vector3(5, 1.7, 17), Vector3(-1, 1.5, 2)]],
		"cast": [
			{"as": "boat", "at": Vector2(-5, -13), "turn": 0.25},
			{"as": "boat", "at": Vector2(5, -16), "turn": -0.2},
			{"as": "fighter", "look": "azur", "weapon": "sword", "path": [[0.0, -4, -11], [6.4, 1, 24]]},
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "path": [[0.3, -6, -12], [6.9, -4, 22]]},
			{"as": "fighter", "look": "soleil", "weapon": "bow", "path": [[0.2, 4, -14], [6.8, 3, 21]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "path": [[0.8, 6, -15], [6.9, 8, 9]]},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "path": [[1.2, -5, -13], [6.9, -8, 12]]},
		]},
	{"name": "village", "seconds": 5.0, "place": "village", "hour": 11.0, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(5.4, 1.9, -4.6), Vector3(-0.4, 1.2, 0.4)], [2.4, Vector3(2.6, 1.3, -4.2), Vector3(-0.2, 1.15, 0.4)],
			[5.0, Vector3(-1.6, 1.1, -3.9), Vector3(-1.0, 1.1, 0.4)]],
		"cast": [
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "foes": [[0.0, 1]],
				"path": [[0.0, -7, 2.0], [1.1, -0.95, 0.4], [1.9, -0.95, 0.4], [2.2, -1.6, 0.5], [2.3, -1.6, 0.5], [2.65, -1.15, 0.3], [3.45, -1.3, 0.3], [3.9, -2.2, 0.4]]},
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "foes": [[0.0, 0]],
				"path": [[0.0, 7, 1.5], [1.1, 0.95, 0.4], [1.6, 0.95, 0.4], [1.9, 0.5, 0.4], [2.2, 0.2, 0.4], [2.75, 0.35, 0.4], [3.1, 0.75, 0.5], [3.5, 0.15, 0.4]]},
		],
		"strikes": [[0.95, 0, "axe", 1, "parry"], [1.65, 1, "sword", 0, "hit"], [2.4, 0, "axe", 1, "hit"], [3.3, 1, "sword", 0, "fall"]]},
	{"name": "loup", "seconds": 4.0, "place": "wild", "hour": 18.3, "cloud": 0.3, "fov": 50.0,
		"camera": [[0.0, Vector3(4.0, 1.1, -3.0), Vector3(-0.4, 1.0, 3.5)], [1.6, Vector3(4.2, 1.0, -1.0), Vector3(-0.3, 0.9, 1.4)], [4.0, Vector3(3.6, 0.8, -0.6), Vector3(0, 0.9, 0.9)]],
		"cast": [
			{"as": "fighter", "look": "soleil", "weapon": "spear", "path": [[0.0, 0, 0], [2.2, 0, 0], [2.5, 0.0, -1.0]], "face": Vector2(-0.25, 1),
				"foes": [[0.0, 1], [1.5, 2]]},
			{"as": "animal", "kind": "wolf", "path": [[0.0, -3.4, 11.5], [1.2, -1.0, 1.9], [1.45, -2.6, 3.4]], "face": Vector2(0.4, -1),
				"foes": [[0.0, 0]]},
			{"as": "animal", "kind": "wolf", "path": [[0.0, 3.6, 12.0], [0.5, 3.6, 12.0], [2.15, 0.6, 1.4], [2.5, 0.7, 2.2], [3.0, 0.6, 1.5]], "face": Vector2(-0.4, -1),
				"foes": [[0.0, 0]]},
		],
		"strikes": [[1.0, 0, "spear", 1, "fall"], [2.0, 2, "claws", 0, "hit"], [2.9, 0, "spear", 2, "fall"]]},
	{"name": "troll", "seconds": 4.33, "place": "troll", "hour": 15.0, "cloud": 0.3, "fov": 58.0,
		"camera": [[0.0, Vector3(2.4, 0.8, -8.5), Vector3(0, 2.0, 0)], [4.33, Vector3(1.8, 0.7, -6.8), Vector3(0, 2.2, 0)]],
		"cast": [
			{"as": "boss", "kind": "troll", "path": [[0.0, 0, 9], [1.9, 0, 1.4]], "face": Vector2(0, -1),
				"cues": [[1.7, "play_warn", ["troll_slam", [], 1.1]]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "path": [[0.0, -1.9, -1.9], [2.3, -1.9, -1.9], [2.9, -4.4, -4.4]], "face": Vector2(0.3, 1),
				"cues": [[2.3, "play_roll", [Vector3(-0.7, 0, -0.7)]]]},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "path": [[0.0, 2.0, -2.0], [3.1, 2.0, -2.0], [3.5, 1.5, -1.4]], "face": Vector2(-0.45, 1)},
		],
		"strikes": [[3.3, 2, "spear", 0, "hit"]], "shakes": [[0.6, 0.02], [1.2, 0.03], [2.8, 0.22]]},
	{"name": "eglise", "seconds": 6.67, "place": "church", "hour": 21.3, "cloud": 0.12, "fov": 55.0,
		"camera": [[0.0, Vector3(4, 1.4, -6), Vector3(-0.8, 1.3, 0)], [3.2, Vector3(4.4, 1.5, -6.8), Vector3(-0.6, 1.8, 0)], [6.67, Vector3(4.8, 0.9, -9.0), Vector3(-0.4, 3.4, 0)]],
		"beam": 0.8, "caption": "À l'église, un allié peut revenir.",
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "fists", "path": [[0.0, -1.8, -1.0]], "face": Vector2(1, 0.6)},
			{"as": "fighter", "look": "ivoire", "weapon": "fists", "from": 2.6, "path": [[0.0, 0, 0]], "face": Vector2(-1, -0.6)},
		]},
	{"name": "brume", "seconds": 3.33, "place": "island", "haze": 0.02, "hour": 18.9, "cloud": 0.3, "fov": 50.0,
		"camera": [[0.0, Vector3(330, 210, -330), Vector3(0, 60, 0)], [3.33, Vector3(270, 180, -290), Vector3(0, 60, 0)]],
		"mist": [[0.0, 340.0], [3.33, 170.0]], "caption": "La brume se referme. Un seul portera la couronne."},
	{"name": "chateau", "seconds": 5.0, "place": "castle", "hour": 19.1, "cloud": 0.4, "fov": 58.0,
		"camera": [[0.0, Vector3(-7, 5, -26), Vector3(0, 6, 20)], [5.0, Vector3(-2.5, 2.4, -15), Vector3(0, 5, 20)]],
		"gates": 0.0,
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "path": [[0.6, 2.0, -13], [5.2, 1.0, 8]]},
			{"as": "fighter", "look": "ivoire", "weapon": "axe", "path": [[0.8, -2.0, -14], [5.4, -1.4, 7]]},
		]},
	{"name": "titre", "seconds": 3.3, "place": "island", "haze": 0.02, "hour": 19.0, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-60, 260, -420), Vector3(0, 60, 0)], [4.5, Vector3(-4, 358, -616), Vector3(0, 74, 0)]],
		"mist": [[0.0, 230.0], [3.3, 210.0]], "title": 1.3, "iris": true},
]


static func seconds() -> float:
	var total := 0.0
	for shot in SHOTS:
		total += float(shot.seconds)
	return total


## Où en est une suite de clés [seconde, valeurs…] : [clé d'avant, clé d'après, part].
static func between(keys: Array, t: float) -> Array:
	for k in keys.size() - 1:
		if t < float(keys[k + 1][0]):
			var span: float = float(keys[k + 1][0]) - float(keys[k][0])
			return [keys[k], keys[k + 1], clampf((t - float(keys[k][0])) / span, 0.0, 1.0)]
	return [keys[-1], keys[-1], 1.0]
