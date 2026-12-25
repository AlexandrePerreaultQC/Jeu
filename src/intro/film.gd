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
## face : où regarder à l'arrêt (x, avant) ; cues : suite de [seconde, méthode, arguments] ;
## from : seconde d'apparition. Ils se posent au sol tout seuls.
## beam : seconde où monte la colonne de lumière ; gates : où s'ouvrent les portes ;
## mist : suite de [seconde, rayon].

const ISLAND := 1        ## l'île du tournage
const DRAWINGS := 12.0   ## poses des personnages par seconde : un dessin animé, pas un jeu
const IRIS_SECONDS := 0.55
const CAPTION_SECONDS := 0.4 ## fondu des phrases
## Fabriquée par tools/music/compose_intro.py, qui affiche où commence chaque partie : aube 0 s,
## marche 6,67, bataille 13,33, lumière 26,67, couronne 33,33, dernier coup 43,33.
const MUSIC := "res://assets/music/intro.ogg"

const SHOTS: Array[Dictionary] = [
	{"name": "aube", "seconds": 5.5, "place": "island", "hour": 7.2, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-700, 620, -1500), Vector3(0, 0, -100)], [5.5, Vector3(-260, 420, -1150), Vector3(0, 0, -100)]],
		"caption": "Cinquante aventuriers, une seule île.", "iris": true},
	{"name": "plage", "seconds": 5.5, "place": "beach", "hour": 7.6, "cloud": 0.12, "fov": 55.0,
		"camera": [[0.0, Vector3(9, 2.2, 13), Vector3(-1, 1.6, -6)], [6.5, Vector3(5, 1.7, 16), Vector3(-1, 1.5, 2)]],
		"cast": [
			{"as": "boat", "at": Vector2(-5, -13), "turn": 0.25},
			{"as": "boat", "at": Vector2(5, -16), "turn": -0.2},
			{"as": "fighter", "look": "azur", "weapon": "sword", "path": [[0.0, -4, -11], [5.5, 1, 22]]},
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "path": [[0.3, -6, -12], [6.3, -4, 21]]},
			{"as": "fighter", "look": "soleil", "weapon": "bow", "path": [[0.2, 4, -14], [6.4, 3, 20]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "path": [[0.8, 6, -15], [6.5, 8, 9]]},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "path": [[1.2, -5, -13], [6.5, -8, 12]]},
		]},
	{"name": "village", "seconds": 4.5, "place": "village", "hour": 11.0, "cloud": 0.12, "fov": 50.0,
		"camera": [[0.0, Vector3(6.5, 2.4, -5.5), Vector3(0, 1.2, 1)], [5.5, Vector3(4.2, 1.5, -5.8), Vector3(0, 1.3, 0.5)]],
		"cast": [
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "path": [[0.0, -7, 3], [1.5, -1.0, 0.4]], "face": Vector2(1, 0),
				"cues": [[1.5, "play_attack", ["axe"]], [3.2, "play_attack", ["axe"]]]},
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "path": [[0.0, 7, 2.5], [1.4, 1.0, 0.4]], "face": Vector2(-1, 0),
				"cues": [[2.0, "play_block", [true, false]], [2.4, "play_attack", ["sword"]], [4.0, "play_attack", ["sword"]]]},
		]},
	{"name": "loup", "seconds": 4.5, "place": "wild", "hour": 18.3, "cloud": 0.3, "fov": 50.0,
		"camera": [[0.0, Vector3(3.8, 1.1, -3.2), Vector3(-0.8, 1.0, 4)], [5.0, Vector3(3.6, 1.0, -1.4), Vector3(0, 0.9, 1.6)]],
		"cast": [
			{"as": "fighter", "look": "soleil", "weapon": "spear", "path": [[0.0, 0, 0]], "face": Vector2(0, 1),
				"cues": [[2.5, "play_attack", ["spear"]]]},
			{"as": "animal", "kind": "wolf", "path": [[0.0, -3, 20], [1.2, -2.2, 9], [2.6, 0.3, 3.0]], "face": Vector2(0, -1), "cues": [[2.5, "play_attack", ["claws"]], [3.0, "play_hurt", []]]},
			{"as": "animal", "kind": "wolf", "path": [[0.0, 5, 24], [3.6, 2.2, 5.5]], "face": Vector2(-0.4, -1)},
		]},
	{"name": "troll", "seconds": 5.0, "place": "troll", "hour": 15.0, "cloud": 0.3, "fov": 58.0,
		"camera": [[0.0, Vector3(2.4, 0.8, -8.5), Vector3(0, 2.0, 0)], [5.0, Vector3(1.8, 0.7, -6.5), Vector3(0, 2.3, 0)]],
		"cast": [
			{"as": "boss", "kind": "troll", "path": [[0.0, 0, 9], [2.6, 0, 1.0]], "face": Vector2(0, -1),
				"cues": [[2.6, "play_warn", ["troll_slam", [], 1.1]]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "path": [[0.0, -2.0, -2.5], [2.4, -2.0, -2.5], [3.8, -3.6, -9]], "face": Vector2(0, 1)},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "path": [[0.0, 2.6, -2.6], [2.9, 2.6, -2.6], [4.2, 4.0, -9]], "face": Vector2(0, 1)},
		]},
	{"name": "eglise", "seconds": 6.0, "place": "church", "hour": 21.3, "cloud": 0.12, "fov": 55.0,
		"camera": [[0.0, Vector3(4, 1.4, -6), Vector3(-0.8, 1.3, 0)], [3.2, Vector3(4.4, 1.5, -6.8), Vector3(-0.6, 1.8, 0)], [6.5, Vector3(5.5, 1.6, -12), Vector3(0, 6, 0)]],
		"beam": 0.8, "caption": "À l'église, un allié peut revenir.",
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "fists", "path": [[0.0, -1.8, -1.0]], "face": Vector2(1, 0.6)},
			{"as": "fighter", "look": "ivoire", "weapon": "fists", "from": 2.6, "path": [[0.0, 0, 0]], "face": Vector2(-1, -0.6)},
		]},
	{"name": "brume", "seconds": 3.5, "place": "island", "hour": 18.9, "cloud": 0.3, "fov": 50.0,
		"camera": [[0.0, Vector3(330, 210, -330), Vector3(0, 60, 0)], [3.5, Vector3(270, 180, -290), Vector3(0, 60, 0)]],
		"mist": [[0.0, 340.0], [3.5, 170.0]], "caption": "La brume se referme. Un seul portera la couronne."},
	{"name": "chateau", "seconds": 5.0, "place": "castle", "hour": 19.1, "cloud": 0.4, "fov": 58.0,
		"camera": [[0.0, Vector3(-7, 5, -26), Vector3(0, 6, 20)], [5.0, Vector3(-2.5, 2.4, -15), Vector3(0, 5, 20)]],
		"gates": 0.0,
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "path": [[0.6, 2.0, -13], [5.0, 1.0, 7]]},
			{"as": "fighter", "look": "ivoire", "weapon": "axe", "path": [[0.8, -2.0, -14], [5.2, -1.4, 6]]},
		]},
	{"name": "titre", "seconds": 5.4, "place": "island", "hour": 19.0, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-60, 260, -420), Vector3(0, 60, 0)], [7.0, Vector3(-4, 358, -616), Vector3(0, 74, 0)]],
		"mist": [[0.0, 230.0], [5.0, 210.0]], "title": 0.7, "iris": true},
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
