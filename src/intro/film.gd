extends RefCounted
## Le scénario de la vidéo d'intro, rien d'autre : changer le film = changer ces données.
## Le plateau (stage.gd) les joue avec les vrais modèles du jeu.
##
## Le jeu passe un film tourné d'avance (REEL) : après un changement ici, tools/filmer_intro.sh.
##
## Chaque plan : seconds ; place (stage.gd, _place : le repère du plan) ; hour, cloud ; fov ;
## camera : suite de [seconde, œil, cible] ; cast : ce qui joue ; caption : phrase à l'écran ;
## iris : le plan s'ouvre et se ferme en rond ; title : le titre du jeu, à cette seconde.
## Les points sont en mètres dans le repère du lieu : x vers la droite, y au-dessus du sol du
## lieu, z vers l'AVANT.
##
## cast : {as: fighter, animal, boss ou boat, path: suite de [seconde, x, avant], …} ;
## face : où regarder à l'arrêt (x, avant) ; foes : suite de [seconde, numéro (dans cast)],
## l'adversaire qu'on ne quitte pas des yeux de près (-1 : personne) ; cues : suite de [seconde, méthode, arguments] ;
## boat : sail (BoatView.SAILS), turn (rad) ; son chemin fini, elle est échouée. Les barques
## viennent en premier dans cast. aboard : [numéro de la barque, siège] de qui est à bord ;
## leap : seconde où il saute à terre, au premier point de son chemin.
## from : seconde d'apparition. Ils se posent au sol tout seuls.
## lift : suite de [seconde, mètres au-dessus du sol, tours], pour qui descend dans la lumière.
## haze : part de la brume de l'air qu'on garde (1 par défaut), pour voir l'île de haut.
## near : plan le plus proche dessiné (m) ; loin de tout, le reculer, sinon la mer peu profonde
## et le sable se disputent les mêmes points et la plage clignote.
## strikes : suite de [seconde où part le coup, qui, arme, sur qui, issue] ; l'issue est une clé
## de HitFeel.FEEL, « fall » (la victime tombe) ou « miss » (le coup passe à côté).
## rolls : secondes où il roule, dans le sens de son chemin. Personne ne reste planté : un
## chemin est une courbe sans arrêt, qui dépasse la fin du plan (vérifié par intro_test).
## shakes : suite de [seconde, mètres].
## floor : sol des pas (SoundCatalog.STEP_SURFACES) ; air : ambiance (SoundCatalog.LOOPS) ;
## noises : autres bruits, suite de [seconde, son, x, avant, volume] ; coups et roulades ont le leur.
## beam : la résurrection, [seconde où elle commence, seconde où l'allié revient] ; gates : où s'ouvrent les portes ;
## mist : suite de [seconde, rayon].

const ISLAND := 1        ## l'île du tournage
const FOE_NEAR := 5.0    ## mètres : en deçà, on fait face à son adversaire
const IRIS_SECONDS := 0.55
const CAPTION_SECONDS := 0.4 ## fondu des phrases
## « A Legend Will Rise » (docs/credits.md), montée pour tomber sur les plans : le premier combat
## à 13,33 s, le titre à 43,2 s. Déplacer un de ces plans demande de refaire le montage.
const MUSIC := "res://assets/music/intro.ogg"
const REEL := "res://assets/intro/intro.ogv" ## images et bruitages, sans textes ni musique

const SHOTS: Array[Dictionary] = [
	{"name": "aube", "air": "sea", "seconds": 6.67, "place": "island", "haze": 0.02, "near": 15.0, "hour": 9.4, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-700, 620, -1500), Vector3(0, 0, -100)], [6.67, Vector3(-240, 400, -1110), Vector3(0, 0, -100)]],
		"caption": "Cinquante aventuriers, une seule île.", "iris": true},
	{"name": "plage", "air": "sea", "floor": "sand", "seconds": 6.66, "place": "beach", "hour": 7.6, "cloud": 0.12, "fov": 52.0,
		"noises": [[2.2, "land", -4.0, -20.0, 1.2], [3.2, "land", 5.5, -17.0, 1.0]], "shakes": [[2.2, 0.02]],
		"camera": [[0.0, Vector3(1.6, 1.5, -13.5), Vector3(-3.6, 1.7, -28)], [2.3, Vector3(2.2, 1.6, -11.5), Vector3(-2.6, 1.4, -20)],
			[6.66, Vector3(3.2, 1.7, 5.0), Vector3(-0.6, 1.4, -8)]],
		"cast": [
			{"as": "boat", "sail": 0, "turn": 0.10, "path": [[0.0, -5.4, -34.5], [1.5, -4.4, -25.2], [2.2, -4.0, -22.6]]},
			{"as": "boat", "sail": 1, "turn": 0.12, "path": [[0.0, 9.0, -40.0], [2.4, 6.2, -23.0], [3.2, 5.6, -19.8]]},
			{"as": "boat", "sail": 2, "turn": 0.16, "path": [[0.0, 24.0, -62.0], [7.5, 14.5, -24.0]]},
			{"as": "fighter", "look": "azur", "weapon": "sword", "aboard": [0, 0], "leap": 2.3, "path": [[2.92, -3.5, -18.1], [4.6, -1.7, -8.0], [7.0, 0.6, 8.0]]},
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "aboard": [0, 1], "leap": 2.55, "path": [[3.17, -1.9, -20.6], [5.0, 0.2, -11.0], [7.2, 1.6, 2.5]]},
			{"as": "fighter", "look": "soleil", "weapon": "bow", "aboard": [0, 2], "leap": 2.75, "path": [[3.37, -6.3, -20.9], [5.0, -4.6, -11.5], [7.2, -2.2, 3.0]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "aboard": [0, 3], "leap": 3.0, "path": [[3.62, -1.7, -22.2], [5.2, -1.6, -14.0], [7.4, -0.6, -1.0]]},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "aboard": [0, 4], "leap": 3.2, "path": [[3.82, -6.4, -23.2], [5.4, -6.4, -14.5], [7.4, -5.0, -2.0]]},
			{"as": "fighter", "look": "ivoire", "weapon": "axe", "aboard": [1, 0], "leap": 3.4, "path": [[4.02, 5.9, -15.3], [7.2, 4.6, 1.5]]},
			{"as": "fighter", "look": "ecarlate", "weapon": "sword", "aboard": [1, 1], "leap": 3.7, "path": [[4.32, 7.7, -17.6], [7.4, 7.4, -1.0]]},
			{"as": "fighter", "look": "azur", "weapon": "bow", "aboard": [1, 2], "leap": 3.9, "path": [[4.52, 3.5, -17.8], [7.6, 3.0, -2.5]]},
		]},
	{"name": "village", "air": "village", "floor": "earth", "seconds": 5.0, "place": "village", "hour": 11.0, "cloud": 0.12, "fov": 50.0,
		"camera": [[0.0, Vector3(5.4, 1.9, -5.2), Vector3(-0.4, 1.2, 0.4)], [2.4, Vector3(2.8, 1.4, -5.2), Vector3(-0.2, 1.1, 0.0)],
			[5.0, Vector3(-1.4, 1.1, -4.9), Vector3(-1.0, 1.1, 0.0)]],
		"cast": [
			{"as": "fighter", "look": "ecarlate", "weapon": "axe", "foes": [[0.0, 1]], "rolls": [1.6],
				"path": [[0.0, -7, 2.0], [1.1, -0.95, 0.4], [1.6, -1.35, 0.35], [2.05, -1.2, -1.6], [2.5, -0.6, -1.0], [3.0, -1.3, -0.9], [3.5, -1.2, -0.5], [4.0, -2.2, -0.6], [5.2, -2.4, -0.6]]},
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "foes": [[0.0, 0]],
				"path": [[0.0, 7, 1.5], [1.1, 0.95, 0.4], [1.5, 0.7, 0.5], [1.9, -0.3, 0.4], [2.5, 0.7, 0.2], [3.0, 1.3, 0.5], [3.5, 0.3, -0.1], [4.1, 0.0, -0.3], [5.2, 0.7, -0.7]]},
		],
		"strikes": [[0.95, 0, "axe", 1, "parry"], [1.6, 1, "sword", 0, "miss"], [2.25, 0, "axe", 1, "hit"], [3.3, 1, "sword", 0, "fall"]]},
	{"name": "loup", "air": "birds", "floor": "grass", "noises": [[0.15, "wolf_cry", 1.0, 3.0, 1.0]], "seconds": 4.0, "place": "wild", "hour": 16.6, "cloud": 0.2, "fov": 52.0,
		"camera": [[0.0, Vector3(4.4, 1.3, -4.4), Vector3(-0.4, 1.0, 1.5)], [1.4, Vector3(4.7, 1.1, -0.6), Vector3(0.0, 0.8, 0.3)], [4.0, Vector3(4.0, 0.9, 0.3), Vector3(0.2, 0.9, -0.2)]],
		"cast": [
			{"as": "fighter", "look": "soleil", "weapon": "spear", "foes": [[0.0, 1], [1.15, 2], [3.1, -1]], "rolls": [1.45],
				"path": [[0.0, -0.5, -4.1], [1.0, -0.1, -0.6], [1.45, -0.1, -0.4], [1.9, 0.9, 1.7], [2.3, 0.45, 0.7], [2.55, 0.9, 1.1], [2.95, 0.4, 0.4], [3.3, 0.7, -0.1], [4.3, 1.1, -3.6]]},
			{"as": "animal", "kind": "wolf", "foes": [[0.0, 0]], "path": [[0.0, 2.4, 8.5], [1.0, 0.2, 1.3], [1.3, -1.6, 3.2]]},
			{"as": "animal", "kind": "wolf", "foes": [[0.0, 0], [1.3, -1], [1.95, 0]],
				"path": [[0.0, -3.4, 10.5], [1.3, -0.6, 1.6], [1.7, -0.5, -0.8], [2.0, -0.1, -1.8], [2.3, 0.2, -1.1], [2.6, -0.2, -1.9], [2.95, 0.1, -1.4], [3.3, -0.4, -1.9]]},
		],
		"strikes": [[0.88, 0, "spear", 1, "fall"], [1.45, 2, "claws", 0, "miss"], [2.15, 0, "spear", 2, "hit"], [2.8, 0, "spear", 2, "fall"]]},
	{"name": "troll", "air": "wind", "floor": "grass",
		"noises": [[0.1, "troll_roar", 0.0, 6.0, 0.7], [0.6, "land", 0.0, 0.0, 1.2], [1.2, "land", 0.0, 0.0, 1.3], [2.8, "hit_heavy", 0.0, -1.0, 1.1], [2.82, "guard_break", 0.0, -1.0, 1.0]],
		"seconds": 4.33, "place": "troll", "hour": 15.0, "cloud": 0.3, "fov": 58.0,
		"camera": [[0.0, Vector3(0.7, 0.9, -8.6), Vector3(0, 2.1, 1.5)], [2.2, Vector3(0.9, 0.8, -6.8), Vector3(0, 2.3, 0.6)], [4.33, Vector3(1.1, 1.0, -6.4), Vector3(0, 1.8, -0.4)]],
		"cast": [
			{"as": "boss", "kind": "troll", "path": [[0.0, 0, 9], [1.9, 0, 1.4]], "face": Vector2(0, -1),
				"cues": [[1.7, "play_warn", ["troll_slam", [], 1.1]]]},
			{"as": "fighter", "look": "violette", "weapon": "mace", "foes": [[0.0, 0]], "rolls": [2.35],
				"path": [[0.0, -2.8, -7.0], [1.5, -2.1, -2.0], [2.35, -1.6, -1.1], [2.8, -4.0, -2.4], [3.3, -3.4, -1.3], [4.0, -1.7, -0.5], [4.6, -2.0, -0.9]]},
			{"as": "fighter", "look": "lagon", "weapon": "spear", "foes": [[0.0, 0]], "rolls": [2.4],
				"path": [[0.0, 3.4, -7.0], [1.3, 2.5, -2.2], [1.9, 1.7, -0.7], [2.4, 2.1, -1.3], [2.85, 3.6, -3.0], [3.4, 1.9, -0.8], [4.0, 2.7, -1.4], [4.6, 2.2, -1.0]]},
		],
		"strikes": [[1.75, 2, "spear", 0, "hit"], [3.25, 2, "spear", 0, "hit"], [3.7, 1, "mace", 0, "hit"]], "shakes": [[0.6, 0.02], [1.2, 0.03], [2.8, 0.22]]},
	{"name": "eglise", "air": "crickets", "floor": "grass", "noises": [[0.8, "bell", 0.0, 2.0, 0.6], [2.5, "bell", 0.0, 2.0, 0.9], [2.5, "heal_done", 0.0, 0.0, 1.0], [3.9, "land", 0.0, 0.0, 0.5]], "seconds": 6.67, "place": "church", "hour": 21.3, "cloud": 0.12, "fov": 55.0,
		"camera": [[0.0, Vector3(4, 1.4, -6), Vector3(-0.8, 1.3, 0)], [3.2, Vector3(4.4, 1.5, -6.8), Vector3(-0.6, 1.8, 0)], [6.67, Vector3(4.8, 0.9, -9.0), Vector3(-0.4, 3.4, 0)]],
		"beam": [0.25, 2.5], "caption": "À l'église, un allié peut revenir.",
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "fists", "foes": [[0.6, 1], [4.2, -1]],
				"path": [[0.0, -4.4, -5.2], [1.2, -3.4, -2.4], [2.4, -3.3, 0.2], [3.3, -2.3, 1.3], [4.2, -1.3, 0.3], [7.0, 0.3, -6.6]]},
			{"as": "fighter", "look": "ivoire", "weapon": "fists", "from": 2.5, "lift": [[2.5, 2.4, 0.5], [3.9, 0.0, 0.0]],
				"path": [[2.5, 0.0, 0.0], [3.9, 0.1, -0.15], [7.0, 2.1, -6.0]]},
		]},
	{"name": "brume", "air": "mist", "seconds": 3.33, "place": "island", "haze": 0.02, "near": 15.0, "hour": 18.9, "cloud": 0.3, "fov": 50.0,
		"camera": [[0.0, Vector3(330, 210, -330), Vector3(0, 60, 0)], [3.33, Vector3(270, 180, -290), Vector3(0, 60, 0)]],
		"mist": [[0.0, 340.0], [3.33, 170.0]], "caption": "La brume se referme. Un seul portera la couronne."},
	{"name": "chateau", "air": "wind", "floor": "earth", "noises": [[0.0, "gates", 0.0, 0.0, 0.8]], "seconds": 5.0, "place": "castle", "hour": 19.1, "cloud": 0.4, "fov": 58.0,
		"camera": [[0.0, Vector3(-7, 5, -26), Vector3(0, 6, 20)], [5.0, Vector3(-2.5, 2.4, -15), Vector3(0, 5, 20)]],
		"gates": 0.0,
		"cast": [
			{"as": "fighter", "look": "azur", "weapon": "sword", "shield": 2, "path": [[-0.5, 2.0, -15.5], [2.4, 1.6, -3], [5.2, 1.0, 9]]},
			{"as": "fighter", "look": "ivoire", "weapon": "axe", "path": [[-0.5, -2.0, -17], [2.6, -1.6, -4], [5.4, -1.4, 8]]},
		]},
	{"name": "titre", "air": "mist", "seconds": 3.3, "place": "island", "haze": 0.02, "near": 15.0, "hour": 19.0, "cloud": 0.12, "fov": 48.0,
		"camera": [[0.0, Vector3(-60, 260, -420), Vector3(0, 60, 0)], [4.5, Vector3(-4, 358, -616), Vector3(0, 74, 0)]],
		"mist": [[0.0, 230.0], [3.3, 210.0]], "title": 1.3, "iris": true},
]


## Le plan à la seconde t du film, et depuis combien de temps il dure : [plan, secondes].
static func at(t: float) -> Array:
	for shot in SHOTS:
		if t < float(shot.seconds):
			return [shot, t]
		t -= float(shot.seconds)
	return [SHOTS[-1], float(SHOTS[-1].seconds)]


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


## Un chemin [seconde, x, avant] parcouru en souplesse : [place, vitesse (m/s)].
static func along(path: Array, t: float) -> Array:
	var last := path.size() - 1
	if last == 0 or t < float(path[0][0]) or t >= float(path[last][0]):
		var end: Array = path[0] if t < float(path[0][0]) else path[last]
		return [Vector2(end[1], end[2]), Vector2.ZERO]
	var k := 0
	while t >= float(path[k + 1][0]):
		k += 1
	var a := Vector2(path[k][1], path[k][2])
	var b := Vector2(path[k + 1][1], path[k + 1][2])
	var span: float = float(path[k + 1][0]) - float(path[k][0])
	var out := _pace(path, k) * span
	var into := _pace(path, k + 1) * span
	var u := (t - float(path[k][0])) / span
	var place := a * (2 * u * u * u - 3 * u * u + 1) + out * (u * u * u - 2 * u * u + u) \
			+ b * (3 * u * u - 2 * u * u * u) + into * (u * u * u - u * u)
	var pace := (a - b) * (6 * u * u - 6 * u) + out * (3 * u * u - 4 * u + 1) + into * (3 * u * u - 2 * u)
	return [place, pace / span]


## La hauteur (m) et l'angle (rad) en plus d'un acteur qui descend du ciel, en douceur.
static func lifted(role: Dictionary, t: float) -> Vector2:
	if not role.has("lift"):
		return Vector2.ZERO
	var part := between(role.lift, t)
	var k := smoothstep(0.0, 1.0, part[2])
	return Vector2(lerpf(part[0][1], part[1][1], k), lerpf(part[0][2], part[1][2], k) * TAU)


## La vitesse au passage d'un point : celle de la corde entre ses voisins.
static func _pace(path: Array, k: int) -> Vector2:
	var a: Array = path[maxi(k - 1, 0)]
	var b: Array = path[mini(k + 1, path.size() - 1)]
	return Vector2(b[1] - a[1], b[2] - a[2]) / (float(b[0]) - float(a[0]))
