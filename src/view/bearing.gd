extends RefCounted
## Le maintien des gens qui ont les mains prises (src/creatures/folk.gd) : où sont leurs mains, vers où
## pointe ce que tient la droite, et le geste qu'ils refont de temps en temps, ou en jouant de leur
## instrument. Posé par-dessus la marche (resident_view.gd) ; il s'efface quand la personne se bat ou
## travaille. Apparence seule. Un modèle = une entrée ; sans entrée, des mains libres.
## Mode d'emploi : docs/modeles.md.

const BodyMotion := preload("res://src/view/body_motion.gd")
const BodyPose := preload("res://src/view/body_pose.gd")

## Tout est dans le repère du buste, comme body_pose.gd (-Z devant, +X à droite, m et rad).
## left, right : une main. Sans l'une des deux, elle suit la marche.
##   at       où est la main
##   elbow    vers où pointe le coude
##   swing    part du balancement du bras qu'elle garde en marchant
##   run      ce qu'il reste de ce maintien en courant (0 : le bras court comme les autres)
##   along    main droite : vers où pointe ce qu'elle tient ; up : son dessus
##   trail    la même chose en courant, pour un bâton ou une canne
##   fist     l'axe que serre le poing, si ce n'est pas « along »
##   sway     va-et-vient : [direction et ampleur (m), vitesse (rad/s), départ (rad)]
##   turn     elle tourne une manivelle : center, axis et speed (rad/s) ; « along » tourne avec elle
## chest, head : ce qui s'ajoute à l'inclinaison du buste et de la tête.
## act : un geste, avec les mêmes réglages, et quand il le fait :
##   every, seconds   toutes les tant de secondes, à l'arrêt, pendant tant de secondes
##   when             « music » : tant qu'il joue ; « field » : dans un champ (work_view.gd)
const BEARINGS := {
	"pauvre_pecheur": { # il tend son écuelle
		"left": {"at": Vector3(-0.185, 1.085, -0.29), "elbow": Vector3(-0.6, -0.35, 1.0), "swing": 0.1, "run": 0.7},
		"act": {"every": 9.0, "seconds": 2.6, "head": Vector3(0.10, 0.0, 0.06), "chest": Vector3(-0.05, 0.0, 0.0),
				"left": {"at": Vector3(-0.150, 1.150, -0.385), "elbow": Vector3(-0.6, -0.45, 0.9)}}},
	"pauvre_fagots": { # appuyée sur son bâton, l'autre main à la corde du fagot
		"left": {"at": Vector3(-0.138, 1.215, -0.172), "elbow": Vector3(-0.75, -0.75, 0.55), "run": 1.0},
		"right": {"at": Vector3(0.430, 1.055, -0.270), "elbow": Vector3(0.55, -0.25, 1.0), "along": Vector3(0.03, 0.995, -0.07),
				"swing": 0.45, "run": 0.3, "trail": Vector3(-0.05, 0.45, -0.9)},
		"chest": Vector3(-0.12, 0.02, 0.01), "head": Vector3(0.05, 0.0, 0.0)},
	"pauvre_veteran": { # béquille à droite, casque tendu à gauche
		"left": {"at": Vector3(-0.190, 1.075, -0.290), "elbow": Vector3(-0.6, -0.35, 1.0), "swing": 0.1, "run": 0.7},
		"right": {"at": Vector3(0.302, 0.900, -0.125), "elbow": Vector3(1.0, -0.1, 0.3), "along": Vector3(-0.1, 0.985, 0.11), "up": Vector3(0, 0, -1),
				"fist": Vector3(0, 0.1, -0.99), "swing": 0.30, "run": 0.6},
		"act": {"every": 11.0, "seconds": 2.4, "head": Vector3(-0.10, 0.10, 0.0),
				"left": {"at": Vector3(-0.150, 1.170, -0.370), "elbow": Vector3(-0.6, -0.45, 0.9), "sway": [[Vector3(0.0, 0.012, 0.0), 14.0, 0.0]]}}},

	"musicien_vielle": { # la droite à la manivelle, la gauche sur les touches
		"left": {"at": Vector3(-0.096, 1.044, -0.310), "elbow": Vector3(-0.8, -0.55, 0.6), "run": 1.0},
		"right": {"at": Vector3(0.250, 1.012, -0.315), "elbow": Vector3(0.75, -0.35, 0.75), "along": Vector3(-0.024, -0.012, 1.0), "up": Vector3(0.971, -0.237, 0.020),
				"fist": Vector3(-0.95, 0.24, 0.05), "run": 1.0},
		"act": {"when": "music", "chest": Vector3(-0.03, 0.0, 0.0), "head": Vector3(0.05, 0.08, 0.06),
				"left": {"at": Vector3(-0.096, 1.044, -0.310), "elbow": Vector3(-0.8, -0.55, 0.6), "sway": [[Vector3(0.032, -0.008, 0.0), 2.1, 0.0], [Vector3(0.0, 0.004, 0.010), 11.0, 0.0]]},
				"right": {"at": Vector3(0.250, 1.012, -0.315), "elbow": Vector3(0.75, -0.35, 0.75), "along": Vector3(-0.024, -0.012, 1.0), "up": Vector3(0.971, -0.237, 0.020),
						"fist": Vector3(-0.95, 0.24, 0.05), "turn": {"center": Vector3(0.2486, 1.0113, -0.2569), "axis": Vector3(0.971, -0.237, 0.020), "speed": 6.5}}}},
	"musicien_harpe": { # les deux mains aux cordes
		"left": {"at": Vector3(-0.084, 1.216, -0.335), "elbow": Vector3(-0.95, -0.25, 0.25), "run": 1.0},
		"right": {"at": Vector3(-0.032, 1.276, -0.239), "elbow": Vector3(0.9, -0.3, 0.45), "fist": Vector3(-0.25, 0.95, -0.15), "run": 1.0},
		"act": {"when": "music", "head": Vector3(-0.04, -0.06, -0.05),
				"left": {"at": Vector3(-0.084, 1.210, -0.335), "elbow": Vector3(-0.95, -0.25, 0.25), "sway": [[Vector3(0.006, 0.042, -0.012), 1.9, 0.0], [Vector3(-0.012, 0.0, 0.006), 7.6, 0.0]]},
				"right": {"at": Vector3(-0.032, 1.270, -0.239), "elbow": Vector3(0.9, -0.3, 0.45), "fist": Vector3(-0.25, 0.95, -0.15),
						"sway": [[Vector3(0.006, 0.045, -0.012), 2.6, 1.3], [Vector3(0.014, 0.0, 0.004), 10.4, 0.6]]}}},
	"musicien_luth": { # la gauche au manche, la droite gratte
		"left": {"at": Vector3(-0.179, 1.150, -0.266), "elbow": Vector3(-0.95, -0.55, 0.2), "run": 1.0},
		"right": {"at": Vector3(0.056, 1.044, -0.333), "elbow": Vector3(0.85, -0.3, 0.55), "fist": Vector3(-0.35, 0.9, -0.2), "run": 1.0},
		"act": {"when": "music", "chest": Vector3(0.02, 0.0, 0.0), "head": Vector3(0.04, -0.06, -0.08),
				"left": {"at": Vector3(-0.168, 1.144, -0.268), "elbow": Vector3(-0.95, -0.55, 0.2), "sway": [[Vector3(0.026, -0.011, -0.004), 1.7, 0.0]]},
				"right": {"at": Vector3(0.056, 1.044, -0.333), "elbow": Vector3(0.85, -0.3, 0.55), "fist": Vector3(-0.35, 0.9, -0.2), "sway": [[Vector3(0.010, 0.026, 0.0), 9.0, 0.0]]}}},

	"habitue_bucheron": { # le poing sur la hanche ; il lève sa corne et boit
		"left": {"at": Vector3(-0.270, 0.960, -0.080), "elbow": Vector3(-1.0, -0.05, 0.6), "run": 0.0},
		"right": {"at": Vector3(0.300, 1.120, -0.330), "elbow": Vector3(0.8, -0.6, 0.4), "along": Vector3(0.02, 0.98, -0.16), "up": Vector3(0.9, 0.05, 0.4), "swing": 0.15, "run": 0.7},
		"chest": Vector3(0.03, 0.05, -0.02),
		"act": {"every": 10.0, "seconds": 2.8, "chest": Vector3(0.06, 0.04, 0.0), "head": Vector3(0.10, 0.0, 0.04),
				"right": {"at": Vector3(0.400, 1.345, -0.330), "elbow": Vector3(0.8, -0.8, 0.1), "along": Vector3(0.02, 0.98, -0.16), "up": Vector3(0.9, 0.05, 0.4)}}},
	"habitue_tricheuse": { # ses cartes à droite, le gobelet qu'elle secoue à gauche
		"left": {"at": Vector3(-0.235, 1.075, -0.290), "elbow": Vector3(-0.8, -0.55, 0.7), "swing": 0.1, "run": 0.5},
		"right": {"at": Vector3(0.235, 1.150, -0.330), "elbow": Vector3(0.95, -0.65, 0.3), "along": Vector3(-0.02, 0.99, -0.12), "up": Vector3(0.98, 0.02, 0.1), "swing": 0.1, "run": 0.5},
		"act": {"every": 8.0, "seconds": 2.0, "head": Vector3(0.0, 0.14, 0.0),
				"left": {"at": Vector3(-0.211, 1.164, -0.338), "elbow": Vector3(-0.66, -0.54, 0.52), "sway": [[Vector3(0.010, 0.030, 0.0), 22.0, 0.0]]}}},
	"habitue_pipe": { # sur sa canne, sa chopine à la main
		"left": {"at": Vector3(-0.225, 1.045, -0.290), "elbow": Vector3(-0.7, -0.55, 0.8), "swing": 0.1, "run": 0.6},
		"right": {"at": Vector3(0.350, 0.905, -0.190), "elbow": Vector3(0.7, -0.1, 1.0), "along": Vector3(0.045, 0.996, 0.05), "up": Vector3(0, 0.05, -1), "fist": Vector3(0, 0.03, -1),
				"swing": 0.45, "run": 0.4, "trail": Vector3(0.0, 0.8, -0.6)},
		"chest": Vector3(-0.04, 0.0, 0.0),
		"act": {"every": 12.0, "seconds": 2.4, "head": Vector3(0.06, 0.08, 0.0),
				"left": {"at": Vector3(-0.256, 1.170, -0.410), "elbow": Vector3(-0.43, -0.71, 0.56)}}},

	"fermier_semeur": { # une main au sac ; dans les champs, l'autre sème à la volée
		"left": {"at": Vector3(-0.275, 1.065, -0.255), "elbow": Vector3(-0.85, -0.3, 0.65), "swing": 0.05, "run": 0.8},
		"act": {"when": "field", "chest": Vector3(-0.04, 0.0, 0.0),
				"right": {"at": Vector3(0.250, 1.070, -0.360), "elbow": Vector3(0.45, -0.85, 0.5),
						"sway": [[Vector3(0.340, 0.060, 0.080), 2.4, 0.0], [Vector3(0.0, 0.035, -0.050), 4.8, 1.57]]}}},

	"artisan_pierre": { # le maillet et le ciseau ; il essaie sa pierre
		"left": {"at": Vector3(-0.225, 1.060, -0.295), "elbow": Vector3(-0.8, -0.55, 0.55), "swing": 0.2, "run": 0.3},
		"right": {"at": Vector3(0.360, 1.000, -0.240), "elbow": Vector3(0.75, -0.45, 0.7), "along": Vector3(-0.10, 0.88, -0.46), "up": Vector3(0.9, 0.0, 0.3), "swing": 0.4, "run": 0.3},
		"act": {"every": 9.0, "seconds": 2.6, "head": Vector3(-0.16, 0.06, 0.0), "chest": Vector3(-0.05, 0.0, 0.0),
				"left": {"at": Vector3(-0.120, 1.090, -0.350), "elbow": Vector3(-0.8, -0.6, 0.5)},
				"right": {"at": Vector3(0.110, 1.215, -0.340), "elbow": Vector3(0.9, -0.5, 0.35), "along": Vector3(-0.60, 0.72, -0.34), "up": Vector3(0.8, 0.5, 0.3), "sway": [[Vector3(0.045, 0.045, 0.0), 9.0, 0.0]]}}},
	"artisan_souliers": { # il tapote la semelle qu'il tient
		"left": {"at": Vector3(-0.165, 1.075, -0.320), "elbow": Vector3(-0.8, -0.55, 0.6), "swing": 0.1, "run": 0.5},
		"right": {"at": Vector3(0.340, 1.030, -0.260), "elbow": Vector3(0.8, -0.5, 0.6), "along": Vector3(-0.05, 0.90, -0.42), "up": Vector3(0, 0.42, 0.9), "swing": 0.4, "run": 0.3},
		"head": Vector3(-0.05, 0.05, 0.0),
		"act": {"every": 8.0, "seconds": 2.8, "head": Vector3(-0.18, 0.06, 0.0), "chest": Vector3(-0.05, 0.0, 0.0),
				"right": {"at": Vector3(0.060, 1.210, -0.330), "elbow": Vector3(0.9, -0.6, 0.3), "along": Vector3(-0.70, 0.70, -0.10), "up": Vector3(0.1, 0.1, 1.0), "sway": [[Vector3(0.022, 0.034, 0.0), 10.0, 0.0]]}}},

	"bourgeois_notaire": { # la charte déroulée ; il la relève pour la lire
		"left": {"at": Vector3(-0.190, 1.120, -0.300), "elbow": Vector3(-0.72, -0.5, 0.7), "swing": 0.1, "run": 0.5},
		"right": {"at": Vector3(0.330, 1.120, -0.310), "elbow": Vector3(0.8, -0.55, 0.5), "along": Vector3(-0.887, 0.069, 0.457), "up": Vector3.UP, "swing": 0.1, "run": 0.7},
		"act": {"every": 11.0, "seconds": 3.6, "head": Vector3(-0.06, -0.26, 0.0),
				"right": {"at": Vector3(0.260, 1.330, -0.370), "elbow": Vector3(0.85, -0.7, 0.3), "along": Vector3(-0.96, 0.04, 0.28), "up": Vector3.UP}}},
	"bourgeois_armatrice": { # sa canne d'ivoire, ses cartes roulées
		"left": {"at": Vector3(-0.215, 1.090, -0.295), "elbow": Vector3(-0.72, -0.45, 0.8), "swing": 0.1, "run": 0.7},
		"right": {"at": Vector3(0.430, 1.030, -0.260), "elbow": Vector3(0.6, -0.25, 1.0), "along": Vector3(0.03, 0.995, -0.05), "swing": 0.45, "run": 0.3, "trail": Vector3(-0.05, 0.6, -0.8)},
		"act": {"every": 13.0, "seconds": 2.2, "head": Vector3(0.0, 0.16, 0.0),
				"left": {"at": Vector3(-0.257, 1.195, -0.425), "elbow": Vector3(-0.44, -0.68, 0.59)}}},
	"bourgeois_elegant": { # le poing sur la hanche ; il se regarde dans son miroir
		"left": {"at": Vector3(-0.245, 0.960, -0.070), "elbow": Vector3(-1.0, 0.0, 0.45), "run": 0.0},
		"right": {"at": Vector3(0.310, 1.080, -0.290), "elbow": Vector3(0.85, -0.45, 0.6), "along": Vector3(0.1, 0.985, -0.14), "up": Vector3(-0.62, 0.05, 0.78), "fist": Vector3(0.06, 0.906, 0.42), "swing": 0.2, "run": 0.5},
		"act": {"every": 9.0, "seconds": 3.6, "head": Vector3(0.05, -0.34, 0.05), "chest": Vector3(0.03, 0.0, 0.0),
				"right": {"at": Vector3(0.285, 1.330, -0.375), "elbow": Vector3(0.85, -0.7, 0.3), "along": Vector3(0.1, 0.985, -0.14), "up": Vector3(-0.62, 0.05, 0.78), "fist": Vector3(0.06, 0.906, 0.42)}}},

	"colporteur_oiseleur": { # une cage au bout du bras ; il porte son rouge-gorge à hauteur des yeux
		"left": {"at": Vector3(-0.400, 0.900, -0.110), "elbow": Vector3(-0.95, 0.05, 0.5), "swing": 0.35, "run": 1.0},
		"right": {"at": Vector3(0.290, 1.140, -0.330), "elbow": Vector3(0.85, -0.6, 0.45), "along": Vector3(-0.839, 0.103, 0.535), "up": Vector3.UP, "swing": 0.05, "run": 0.8},
		"act": {"every": 10.0, "seconds": 3.4, "head": Vector3(0.0, -0.24, 0.0),
				"right": {"at": Vector3(0.260, 1.340, -0.370), "elbow": Vector3(0.85, -0.8, 0.25), "along": Vector3(-0.839, 0.103, 0.535), "up": Vector3.UP}}},
	"colporteur_herboriste": { # son bâton, et une fiole qu'il mire
		"left": {"at": Vector3(-0.200, 1.115, -0.310), "elbow": Vector3(-0.66, -0.5, 0.75), "swing": 0.1, "run": 0.7},
		"right": {"at": Vector3(0.430, 1.045, -0.265), "elbow": Vector3(0.55, -0.25, 1.0), "along": Vector3(0.03, 0.995, -0.07), "up": Vector3(0.55, 0.02, -0.8), "swing": 0.45, "run": 0.3, "trail": Vector3(-0.05, 0.5, -0.85)},
		"chest": Vector3(-0.07, 0.0, 0.0), "head": Vector3(0.05, 0.0, 0.0),
		"act": {"every": 12.0, "seconds": 3.0, "head": Vector3(0.04, 0.16, 0.0),
				"left": {"at": Vector3(-0.173, 1.270, -0.428), "elbow": Vector3(-0.45, -0.79, 0.41), "sway": [[Vector3(0.0, 0.010, 0.0), 9.0, 0.0]]}}},

	"marchand_epices": { # la balance à droite ; la gauche soutient l'éventaire pendu à son cou
		"left": {"at": Vector3(-0.224, 1.034, -0.414), "elbow": Vector3(-0.95, -0.35, 0.45), "run": 1.0},
		"right": {"at": Vector3(0.400, 1.200, -0.320), "elbow": Vector3(0.45, -0.9, 0.4), "along": Vector3.UP, "up": Vector3.RIGHT, "fist": Vector3(-0.17, 0.79, 0.587), "swing": 0.1, "run": 0.6},
		"act": {"every": 9.0, "seconds": 3.2, "head": Vector3(0.0, -0.20, 0.0),
				"right": {"at": Vector3(0.425, 1.335, -0.330), "elbow": Vector3(0.25, -1.0, 0.3), "along": Vector3.UP, "up": Vector3.RIGHT, "fist": Vector3(-0.17, 0.79, 0.587), "sway": [[Vector3(0.0, 0.012, 0.0), 4.0, 0.0]]}}},
	"marchand_fourrures": { # le poing sur la hanche ; une peau de renard qu'il présente
		"left": {"at": Vector3(-0.270, 0.990, -0.100), "elbow": Vector3(-1.0, -0.05, 0.6), "run": 0.0},
		"right": {"at": Vector3(0.330, 1.200, -0.340), "elbow": Vector3(0.85, -0.65, 0.4), "along": Vector3.UP, "up": Vector3(0.1, 0, -1), "fist": Vector3(0.08, 0.907, 0.414), "swing": 0.1, "run": 0.6},
		"act": {"every": 10.0, "seconds": 3.0, "head": Vector3(0.0, -0.14, 0.0),
				"right": {"at": Vector3(0.300, 1.370, -0.390), "elbow": Vector3(0.85, -0.8, 0.2), "along": Vector3.UP, "up": Vector3(0.1, 0, -1), "fist": Vector3(0.08, 0.907, 0.414), "sway": [[Vector3(0.020, 0.0, 0.0), 3.0, 0.0]]}}},
	"marchand_soies": { # un rouleau d'étoffe, et ses échantillons en éventail
		"left": {"at": Vector3(-0.205, 1.100, -0.300), "elbow": Vector3(-0.6, -0.75, 0.7), "swing": 0.05, "run": 0.8},
		"right": {"at": Vector3(0.320, 1.140, -0.330), "elbow": Vector3(0.65, -0.85, 0.4), "along": Vector3.UP, "up": Vector3(0.15, 0, -1), "fist": Vector3(-0.055, 0.954, 0.296), "swing": 0.1, "run": 0.5},
		"act": {"every": 9.0, "seconds": 3.0, "head": Vector3(0.03, -0.12, 0.0),
				"right": {"at": Vector3(0.325, 1.260, -0.385), "elbow": Vector3(0.55, -0.95, 0.25), "along": Vector3.UP, "up": Vector3(0.15, 0, -1), "fist": Vector3(-0.055, 0.954, 0.296), "sway": [[Vector3(0.028, 0.0, 0.010), 3.4, 0.0]]}}},
}
const SIDES: Array[String] = ["left", "right"]
const BLEND := 0.35        ## secondes pour reprendre son maintien, ou le lâcher
const ACT_BLEND := 0.7     ## secondes pour entrer dans le geste, ou en sortir
const RUNNING := [0.30, 0.62] ## d'une allure à l'autre (BodyMotion.run), le maintien de marche devient celui de la course
const STILL := 0.4         ## m/s : au-delà, pas de geste de temps en temps

var _how := {}
var _late := 0.0 ## pour que deux voisins ne fassent pas le même geste ensemble
var _clock := 0.0
var _hold := 0.0
var _act := 0.0


## Le maintien de ce modèle, ou rien. seed : le numéro de la personne.
static func of(model: String, seed_value: int) -> RefCounted:
	if not BEARINGS.has(model):
		return null
	var out := new()
	out._how = BEARINGS[model]
	out._late = float(posmod(seed_value * 37, 100)) * 0.13
	return out


## Pose les mains sur « p », déjà remplie par la marche. free : elle n'a rien d'autre à faire de ses
## mains ; doing : « music », « field » ou rien.
func apply(p: BodyPose, motion: BodyMotion, delta: float, free: bool, doing: String) -> void:
	_clock += delta
	_hold = move_toward(_hold, 1.0 if free else 0.0, delta / BLEND)
	var act: Dictionary = _how.get("act", {})
	_act = move_toward(_act, 1.0 if free and _acting(act, motion, doing) else 0.0, delta / ACT_BLEND)
	var hold := smoothstep(0.0, 1.0, _hold)
	_take(p, motion, _how, hold, 1.0)
	if _act > 0.0:
		var k := hold * smoothstep(0.0, 1.0, _act)
		_take(p, motion, act, k, k)


func _acting(act: Dictionary, motion: BodyMotion, doing: String) -> bool:
	if act.has("every"):
		return motion.gait < STILL and fposmod(_clock + _late, float(act.every)) < float(act.seconds)
	return act.has("when") and doing == act.when and motion.run < float(RUNNING[0])


## k : la part de ce maintien dans la pose ; held : la même pour ce que tient la main droite, qu'elle
## garde droit même quand ses bras font autre chose (elle se protège, elle est touchée).
func _take(p: BodyPose, motion: BodyMotion, how: Dictionary, k: float, held: float) -> void:
	p.chest += (how.get("chest", Vector3.ZERO) as Vector3) * k
	p.head += (how.get("head", Vector3.ZERO) as Vector3) * k
	var fast := smoothstep(float(RUNNING[0]), float(RUNNING[1]), motion.run)
	for i in 2:
		if not how.has(SIDES[i]):
			continue
		var hand: Dictionary = how[SIDES[i]]
		var share := k * lerpf(1.0, hand.get("run", 1.0), fast)
		var rest: Vector3 = BodyMotion.HAND.rest * Vector3(1.0 if i == 1 else -1.0, 1, 1)
		var at: Vector3 = hand.at + (p.hands[i] - rest) * float(hand.get("swing", 0.0))
		for wave: Array in hand.get("sway", []):
			at += (wave[0] as Vector3) * sin(_clock * float(wave[1]) + float(wave[2]))
		var turned := Basis.IDENTITY
		if hand.has("turn"):
			var crank: Dictionary = hand.turn
			turned = Basis((crank.axis as Vector3).normalized(), fposmod(_clock * float(crank.speed), TAU))
			at += turned * (hand.at - crank.center) - (hand.at - crank.center)
		p.hands[i] = p.hands[i].lerp(at, share)
		p.poles[i] = p.poles[i].lerp(hand.elbow, share)
		if i == 1:
			_point(p, hand, turned, held, fast)


## Vers où pointe ce que tient la main droite, et l'axe de son poing. Elle garde son objet droit même
## en courant ; un bâton ou une canne se couche (« trail »), et le poing tourne avec.
func _point(p: BodyPose, hand: Dictionary, turned: Basis, k: float, fast: float) -> void:
	if hand.has("along"):
		var along: Vector3 = (hand.along as Vector3).normalized()
		if hand.has("trail"):
			turned = Basis(Quaternion.IDENTITY.slerp(Quaternion(along, (hand.trail as Vector3).normalized()), fast))
		p.weapon = p.weapon.slerp(turned * Basis.looking_at(along, hand.get("up", Vector3.UP)), k)
	if hand.has("fist"):
		p.fist_axis = p.fist_axis.lerp(turned * (hand.fist as Vector3), k)
	elif hand.has("along"):
		p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)
