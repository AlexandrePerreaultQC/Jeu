extends RefCounted
## Gestes d'attaque des boss : un élan qui se lit, puis la frappe qui tombe à l'instant des
## dégâts. Que des données et un calcul de pose, sans nœud ; boss_view.gd l'applique.
## Un geste est désigné par « gesture » dans creatures/boss_catalog.gd.

## Pose : r, l : rotation des bras droit et gauche (x > 0 : levé vers l'avant, PI : droit
## au-dessus de la tête ; z > 0 : vers la droite du boss). wrist : inclinaison de l'arme
## dans le poing. lean : buste (> 0 en arrière). twist : buste tourné (< 0 vers sa droite).
## dip : il se tasse (m). elbow_r, elbow_l : coudes pliés (rad). head : il lève la tête (rad ; elle vise
## sa cible même quand le buste plie). foot : pied droit levé (part de la jambe). spin : il tourne sur
## lui-même, pieds compris (rad). down : le bout de son arme va toucher le sol (part), et around : de quel côté
## (rad, 0 devant, + à sa droite, PI derrière). sit : assis par terre (part). fly : il plane à cette hauteur
## (m, à sa taille 1).
const REST := {"r": Vector3.ZERO, "l": Vector3.ZERO, "wrist": 0.5, "lean": 0.0, "twist": 0.0, "dip": 0.0,
		"elbow_r": 0.3, "elbow_l": 0.3, "head": 0.0, "foot": 0.0, "spin": 0.0, "down": 0.0, "around": 0.0, "sit": 0.0, "fly": 0.0}

const RAISE_PART := 0.6      ## part de l'élan (hors frappe) pour lever ; ensuite il tient
const SWING := 0.2           ## durée de la frappe (s), qui finit à l'impact
const SWING_PART := 0.35     ## au plus cette part de l'élan
const COCK := 0.22           ## pendant qu'il tient, il arme encore un peu plus (rad)
const FOLLOW := 0.22         ## il reste sur sa frappe (s)
const TEETER := [1.0, 0.5]   ## le pied qu'il va abattre se lève à tant de l'impact, et il est en haut à tant (s) : sinon, une longue annonce le laisse planté sur une jambe
const BACK := 0.4            ## retour au repos (s)
const LOAD_PART := 0.4       ## part de la levée passée à ramasser l'arme (« load ») ; « gather » d'un geste la remplace
const LEAD := {"lean": 0.72, "twist": 0.72, "dip": 0.80, "head": 0.6, "spin": 1.0} ## la frappe : le corps part avant les bras (part de sa durée)
const PANT_RATE := 1.3       ## halètements par seconde, essoufflé
const HOLD: Array[String] = ["wrist", "down", "around"] ## dans une pose, comment il tient son arme

## raise : haut de l'élan ; strike : pose à l'impact. swing : frappe plus longue. throws :
## ce que l'attaque lance (zone_things.gd), tenu à deux mains au-dessus de la tête, lâché pendant la frappe.
## load : pose d'où l'élan part (il ramasse son arme en bas avant de la lever), pendant
## LOAD_PART de l'élan ; lift : part de l'élan pour lever, si ce n'est pas RAISE_PART ; hold : secondes gardées sur la frappe (FOLLOW sinon) ; slam : l'arme
## touche le sol à cette distance devant lui (m, à sa taille 1) : terre et éclats jaillissent ;
## rush : sa pose pendant la charge qui suit l'annonce (« dash » de boss_catalog.gd) ;
## flies : il lance son arme au bout d'une corde jusqu'au bout de la zone (tether.gd) : out, secondes de vol,
## stay, plantée là-bas, back, retour ; haul : sa pose pendant qu'il la ramène, prise pendant « hold ».
const GESTURES := {
	# Massue ramassée bas derrière lui, hissée à deux mains, puis abattue de tout son poids :
	# le dos plie, les jambes se fendent, et il reste un instant penché sur son coup.
	"overhead": {"swing": 0.34, "hold": 0.42, "slam": 1.75,
		"load": {"r": Vector3(-0.55, 0, 0.35), "l": Vector3(0.75, 0, 0.45), "wrist": -0.35, "lean": -0.30,
				"twist": -0.75, "dip": 0.30, "elbow_r": 0.6, "elbow_l": 1.0},
		"raise": {"r": Vector3(2.75, 0, -0.32), "l": Vector3(2.65, 0, 0.62), "wrist": -0.55, "lean": 0.34,
				"twist": -0.28, "dip": 0.05, "elbow_r": 1.3, "elbow_l": 1.4, "head": 0.12},
		"strike": {"r": Vector3(1.40, 0, -0.40), "l": Vector3(1.38, 0, 0.62), "wrist": -1.05,
				"lean": -0.72, "twist": 0.12, "dip": 0.42, "elbow_r": 0.2, "elbow_l": 0.35, "head": -0.18, "down": 1.0}},
	# Massue haute sur le côté droit, buste vrillé, puis fauchage à l'horizontale.
	"sweep": {
		"raise": {"r": Vector3(2.4, 0, 1.1), "l": Vector3(0.9, 0, -0.5), "wrist": -0.9, "twist": -1.1,
				"lean": 0.1, "elbow_r": 1.1, "elbow_l": 0.9},
		"strike": {"r": Vector3(1.45, 0, -0.35), "l": Vector3(-0.3, 0, -0.6), "wrist": -1.4,
				"twist": 1.2, "lean": -0.2, "dip": 0.1, "elbow_r": 0.15, "elbow_l": 0.5}},
	# Plié en deux, il arrache un rocher du sol, le hisse au-dessus de sa tête, puis le projette.
	"hurl": {"swing": 0.40, "throws": true, "lift": 0.92, "gather": 0.46,
		"load": {"r": Vector3(0.95, 0, -0.12), "l": Vector3(0.95, 0, 0.12), "lean": -1.05, "dip": 0.42, "elbow_r": 0.25, "elbow_l": 0.25, "head": -0.1},
		"raise": {"r": Vector3(3.05, 0, 0.05), "l": Vector3(3.05, 0, -0.05), "lean": 0.3, "elbow_r": 1.1, "elbow_l": 1.1, "head": 0.15},
		"strike": {"r": Vector3(1.1, 0, -0.1), "l": Vector3(1.1, 0, 0.1),
				"lean": -0.45, "dip": 0.12, "elbow_r": 0.15, "elbow_l": 0.15}},
	# Son arme ramenée loin derrière lui, lancée droit devant au bout de sa corde, puis halée d'un coup de reins.
	"cast": {"swing": 0.36, "hold": 0.95, "flies": {"out": 0.32, "stay": 0.16, "back": 0.55},
		"load": {"r": Vector3(-0.7, 0, 0.5), "l": Vector3(1.0, 0, -0.1), "wrist": -0.4, "lean": -0.15, "twist": -0.9,
				"dip": 0.25, "elbow_r": 0.4, "elbow_l": 0.8},
		"raise": {"r": Vector3(2.9, 0, 0.55), "l": Vector3(1.5, 0, 0.05), "wrist": -0.9, "twist": -0.75, "lean": 0.32,
				"dip": 0.08, "elbow_r": 1.2, "elbow_l": 0.4, "head": 0.05},
		"strike": {"r": Vector3(1.45, 0, -0.15), "l": Vector3(-0.4, 0, -0.4), "wrist": -1.5, "twist": 0.75, "lean": -0.55,
				"dip": 0.28, "elbow_r": 0.05, "elbow_l": 0.6, "head": 0.1},
		"haul": {"r": Vector3(0.75, 0, 0.3), "l": Vector3(1.15, 0, 0.25), "wrist": -1.2, "twist": -0.65, "lean": 0.26,
				"dip": 0.22, "elbow_r": 1.4, "elbow_l": 0.4, "head": 0.05}},
	# Il se ramasse, puis se redresse d'un coup, les bras jetés au ciel : la cire de ses cierges s'envole. Il
	# rentre la tête sous son bras quand elle retombe.
	"shed": {"swing": 0.30, "lift": 0.62, "gather": 0.62,
		"load": {"r": Vector3(0.5, 0, 0.3), "l": Vector3(0.9, 0, 0.35), "wrist": -1.2, "lean": -0.95, "dip": 0.42,
				"elbow_r": 0.8, "elbow_l": 1.2, "head": -0.4, "down": 1.0, "around": 0.9},
		"raise": {"r": Vector3(2.5, 0, 1.0), "l": Vector3(2.5, 0, -1.0), "wrist": -0.9, "lean": 0.36, "elbow_r": 0.35,
				"elbow_l": 0.35, "head": 0.45},
		"strike": {"r": Vector3(0.6, 0, 0.5), "l": Vector3(2.0, 0, 0.55), "wrist": -0.9, "lean": -0.35, "dip": 0.3,
				"elbow_r": 0.8, "elbow_l": 1.7, "head": -0.3}},
	# Sorcier : les deux bras au ciel, puis écartés d'un coup (l'onde).
	"burst": {
		"raise": {"r": Vector3(3.0, 0, 0.25), "l": Vector3(3.0, 0, -0.25), "wrist": -1.6, "lean": 0.2, "elbow_r": 0.8, "elbow_l": 0.8, "head": 0.45},
		"strike": {"r": Vector3(0.4, 0, 1.6), "l": Vector3(0.4, 0, -1.6), "wrist": -0.6, "lean": -0.15, "dip": 0.15, "elbow_r": 0.2, "elbow_l": 0.2, "head": -0.1}},
	# Un pied levé, les bras écartés pour l'élan, puis tout le poids d'un coup.
	"stomp": {
		"raise": {"r": Vector3(2.3, 0, 1.0), "l": Vector3(2.3, 0, -1.0), "wrist": -0.9, "lean": 0.24, "elbow_r": 1.1, "elbow_l": 1.1, "foot": 0.46, "head": -0.1},
		"strike": {"r": Vector3(0.2, 0, 0.5), "l": Vector3(0.2, 0, -0.5), "lean": -0.35, "dip": 0.4, "elbow_r": 0.7, "elbow_l": 0.7, "head": -0.25}},
	# L'arme ramenée à gauche, puis un revers vers la droite.
	"backhand": {
		"raise": {"r": Vector3(2.0, 0, -0.9), "l": Vector3(0.6, 0, -0.9), "wrist": -0.9, "twist": 1.1, "elbow_r": 1.5, "elbow_l": 0.8},
		"strike": {"r": Vector3(1.4, 0, 0.9), "l": Vector3(-0.2, 0, -0.4), "wrist": -1.4, "twist": -1.0,
				"lean": -0.15, "dip": 0.1, "elbow_r": 0.15, "elbow_l": 0.6}},
	# Ramassé sur lui-même, puis les bras jetés en avant : il bondit.
	"leap": {
		"raise": {"r": Vector3(2.2, 0, 0.6), "l": Vector3(2.2, 0, -0.6), "lean": -0.35, "dip": 0.45, "elbow_r": 1.0, "elbow_l": 1.0},
		"strike": {"r": Vector3(1.1, 0, 0.1), "l": Vector3(1.1, 0, -0.1), "wrist": -1.2, "lean": -0.5, "dip": 0.15, "elbow_r": 0.25, "elbow_l": 0.25}},
	# L'arme tirée en arrière, puis une estocade droit devant.
	"lunge": {
		"raise": {"r": Vector3(-0.5, 0, 0.3), "l": Vector3(1.4, 0, -0.2), "wrist": -1.5, "twist": -0.8, "elbow_r": 1.4, "elbow_l": 0.6},
		"strike": {"r": Vector3(1.6, 0, -0.1), "l": Vector3(-0.3, 0, -0.5), "wrist": -1.55, "twist": 0.35,
				"lean": -0.4, "dip": 0.15, "elbow_r": 0.05, "elbow_l": 0.4}},
	# Une main levée qui appelle le ciel, puis rabattue.
	"call": {
		"raise": {"r": Vector3(3.1, 0, 0.2), "l": Vector3(0.5, 0, -0.7), "wrist": -1.65, "lean": 0.18, "elbow_r": 0.5, "elbow_l": 1.1, "head": 0.5},
		"strike": {"r": Vector3(0.9, 0, 0.1), "l": Vector3(0.3, 0, -0.4), "wrist": -1.45, "lean": -0.3, "elbow_r": 0.9, "elbow_l": 0.6, "head": -0.1}},
	# Le bras ramené en arrière, puis tendu vers la cible.
	"point": {
		"raise": {"r": Vector3(2.6, 0, 0.5), "l": Vector3(1.5, 0, 0.2), "twist": -0.5, "elbow_r": 1.2, "elbow_l": 0.7},
		"strike": {"r": Vector3(1.6, 0, 0.0), "l": Vector3(-0.2, 0, -0.4), "twist": 0.25, "lean": -0.2, "elbow_r": 0.05, "elbow_l": 0.4}},
	# Les bras croisés sur la poitrine avant de disparaître.
	"vanish": {
		"raise": {"r": Vector3(1.4, 0, -0.9), "l": Vector3(1.4, 0, 0.9), "wrist": -0.4, "dip": 0.1, "elbow_r": 1.6, "elbow_l": 1.6, "head": -0.35},
		"strike": {"r": Vector3(1.7, 0, -1.1), "l": Vector3(1.7, 0, 1.1), "wrist": -0.8, "dip": 0.35, "elbow_r": 1.8, "elbow_l": 1.8, "lean": -0.25, "head": -0.6}},
	# Lame tenue haut au-dessus de la tête, puis fendue droit devant.
	"cleave": {
		"raise": {"r": Vector3(3.1, 0, 0.0), "l": Vector3(0.9, 0, -0.3), "wrist": -0.6, "lean": 0.2, "elbow_r": 1.2, "elbow_l": 1.0, "head": 0.08},
		"strike": {"r": Vector3(0.7, 0, -0.2), "l": Vector3(-0.3, 0, -0.3), "wrist": -1.0,
				"lean": -0.4, "dip": 0.12, "elbow_r": 0.2, "elbow_l": 0.5}},
	# Lame tendue de côté, puis un tour entier sur lui-même.
	"whirl": {"swing": 0.35,
		"raise": {"r": Vector3(2.2, 0, 1.2), "l": Vector3(0.6, 0, -1.1), "wrist": -0.4, "twist": -1.2, "dip": 0.12, "elbow_r": 0.8, "elbow_l": 0.8},
		"strike": {"r": Vector3(1.5, 0, 1.35), "l": Vector3(1.5, 0, -1.35), "wrist": -1.4,
				"twist": 0.5, "spin": TAU, "dip": 0.15, "elbow_r": 0.15, "elbow_l": 0.15}},
	# Lame brandie, puis pointée : il fonce.
	"rally": {
		"raise": {"r": Vector3(3.0, 0, 0.2), "l": Vector3(0.6, 0, -0.5), "wrist": -0.9, "lean": 0.2, "elbow_r": 0.7, "elbow_l": 0.9},
		"strike": {"r": Vector3(1.3, 0, 0.0), "l": Vector3(1.3, 0, 0.0), "wrist": -1.2, "lean": -0.5, "elbow_r": 0.2, "elbow_l": 0.2},
		"rush": {"r": Vector3(1.3, 0, 0.0), "l": Vector3(0.5, 0, -0.35), "wrist": -1.2, "lean": -0.62, "dip": 0.12,
				"elbow_r": 0.5, "elbow_l": 1.1, "head": 0.05}},
	# Sorcier-corbeau : les bras levés haut derrière lui comme deux ailes, puis rabattus d'un coup :
	# il fond, ou ses plumes partent.
	"soar": {"swing": 0.28,
		"raise": {"r": Vector3(2.5, 0, 1.25), "l": Vector3(2.5, 0, -1.25), "lean": 0.30, "dip": 0.18, "elbow_r": 0.25, "elbow_l": 0.25, "head": 0.2},
		"strike": {"r": Vector3(-0.55, 0, 0.75), "l": Vector3(-0.55, 0, -0.75), "lean": -0.55, "dip": 0.20, "elbow_r": 0.1, "elbow_l": 0.1, "head": 0.1},
		"rush": {"r": Vector3(-0.45, 0, 1.15), "l": Vector3(-0.45, 0, -1.15), "lean": -1.05, "elbow_r": 0.1, "elbow_l": 0.1,
				"head": 0.25, "fly": 0.35}},
	# Le Gisant salue, la lame droite devant son casque, la retourne, puis la plante en terre, un genou ployé.
	"kneel": {"swing": 0.32, "hold": 0.7, "slam": 0.55, "lift": 0.80, "gather": 0.50,
		"load": {"r": Vector3(1.15, 0, -0.42), "l": Vector3(1.15, 0, 0.42), "wrist": -0.1, "lean": 0.04, "elbow_r": 1.35, "elbow_l": 1.35, "head": -0.12},
		"raise": {"r": Vector3(1.95, 0, -0.42), "l": Vector3(1.95, 0, 0.42), "wrist": -3.9, "lean": 0.16, "elbow_r": 1.05, "elbow_l": 1.05, "head": 0.1},
		"strike": {"r": Vector3(1.05, 0, -0.42), "l": Vector3(1.05, 0, 0.42), "wrist": -2.8, "lean": -0.34, "dip": 0.55,
				"elbow_r": 0.75, "elbow_l": 0.75, "head": -0.4, "down": 1.0}},
	# Le bras armé loin derrière la tête, puis le jet.
	"throw": {
		"raise": {"r": Vector3(3.4, 0, 0.35), "l": Vector3(1.6, 0, -0.1), "wrist": -1.6, "twist": -0.6,
				"lean": 0.25, "elbow_r": 1.6, "elbow_l": 0.4},
		"strike": {"r": Vector3(0.9, 0, -0.1), "l": Vector3(-0.2, 0, -0.3), "wrist": -0.6, "twist": 0.4,
				"lean": -0.35, "elbow_r": 0.1, "elbow_l": 0.5}},
}

## Son réveil (« sleep » de creature_catalog.gd) : des poses à tant de son lever (0 à 1), puis REST. rise :
## de combien il est sorti de terre ; whole : taille à l'apparition ; heave : souffle du dormeur (rad).
const WAKE := {
	# Assis, le menton sur la poitrine, sa massue posée ; il lève la tête, se penche, pousse sur ses genoux.
	"lying": {"heave": 0.07, "poses": [
		[0.0, {"r": Vector3(0.35, 0, 0.30), "l": Vector3(0.75, 0, -0.10), "elbow_r": 0.5, "elbow_l": 0.6, "lean": -0.42, "head": -0.75, "sit": 1.0, "down": 1.0, "around": 0.7}],
		[0.22, {"r": Vector3(0.30, 0, 0.32), "l": Vector3(0.6, 0, -0.15), "elbow_r": 0.6, "elbow_l": 0.7, "lean": -0.08, "twist": -0.18, "head": 0.18, "sit": 1.0, "down": 1.0, "around": 0.7}],
		[0.46, {"r": Vector3(0.85, 0, 0.12), "l": Vector3(1.05, 0, -0.05), "elbow_r": 0.6, "elbow_l": 0.8, "lean": -0.92, "head": -0.05, "sit": 0.86, "down": 1.0, "around": 0.8}],
		[0.74, {"r": Vector3(0.75, 0, 0.12), "l": Vector3(0.95, 0, -0.05), "elbow_r": 0.4, "elbow_l": 0.7, "lean": -0.80, "head": -0.02, "dip": 0.30, "sit": 0.12, "down": 1.0, "around": 1.3}]]},
	# Comme un gisant, bras croisés sur sa garde, la lame le long du corps ; hors de terre, il lève la tête, ouvre les bras.
	"buried": {"rise": 0.70, "poses": [
		[0.0, {"r": Vector3(1.25, 0, -0.75), "l": Vector3(1.25, 0, 0.75), "elbow_r": 1.7, "elbow_l": 1.7, "lean": -0.28, "head": -0.55, "wrist": -3.5}],
		[0.66, {"r": Vector3(1.25, 0, -0.75), "l": Vector3(1.25, 0, 0.75), "elbow_r": 1.7, "elbow_l": 1.7, "lean": -0.20, "head": -0.50, "wrist": -3.5}],
		[0.84, {"r": Vector3(0.35, 0, 0.75), "l": Vector3(0.35, 0, -0.75), "elbow_r": 0.7, "elbow_l": 0.7, "lean": 0.18, "head": 0.25, "wrist": -1.4}]]},
	# Un tourbillon, bras serrés, qui s'ouvre d'un coup.
	"vanished": {"whole": 0.45, "poses": [
		[0.0, {"r": Vector3(1.2, 0, -0.7), "l": Vector3(1.2, 0, 0.7), "elbow_r": 1.8, "elbow_l": 1.8, "lean": -0.35, "head": -0.5, "spin": -2.0 * TAU}],
		[0.62, {"r": Vector3(1.2, 0, -0.7), "l": Vector3(1.2, 0, 0.7), "elbow_r": 1.8, "elbow_l": 1.8, "lean": -0.25, "head": -0.4, "spin": -0.12 * TAU}],
		[0.80, {"r": Vector3(0.9, 0, 1.3), "l": Vector3(0.9, 0, -1.3), "elbow_r": 0.2, "elbow_l": 0.2, "lean": 0.18, "head": 0.3}]]},
}
const LIMP := {"elbow_r": 0.4, "elbow_l": 0.4, "wrist": -0.1} ## mort : ce qu'il reste de sa pose


## La pose d'un boss qui se lève : part, 0 endormi à 1 debout ; clock : secondes, pour son souffle ; rest :
## celle où il finit.
static func waking(how: String, part: float, clock: float, rest := REST) -> Dictionary:
	var data: Dictionary = WAKE[how]
	var from: Dictionary = REST.merged(data.poses[0][1], true)
	var at := 0.0
	var pose := rest
	for step: Array in data.poses + [[1.0, rest]]:
		var to: Dictionary = REST.merged(step[1], true)
		if part <= float(step[0]):
			pose = mix(from, to, smoothstep(0.0, 1.0, (part - at) / maxf(float(step[0]) - at, 0.001)))
			break
		from = to
		at = step[0]
	pose = pose.duplicate()
	pose.lean += float(data.get("heave", 0.0)) * sin(clock * 1.6) * (1.0 - smoothstep(0.0, 0.2, part))
	return pose


## Essoufflé : plié en deux, les mains sur les genoux ou appuyé sur son arme plantée devant lui, le dos qui
## monte et descend. « weight » : part de la pose ; breath : secondes, pour le halètement.
static func panting(pose: Dictionary, breath: float, weight: float) -> Dictionary:
	var heave := sin(breath * TAU * PANT_RATE)
	return mix(pose, REST.merged({"r": Vector3(0.95 + 0.08 * heave, 0, -0.06), "l": Vector3(0.80 + 0.08 * heave, 0, 0.06),
			"wrist": -1.6, "elbow_r": 0.35, "elbow_l": 0.35, "lean": -0.66 + 0.11 * heave, "dip": 0.24 - 0.06 * heave,
			"head": -0.22 + 0.20 * heave, "down": 1.0, "around": 0.12}, true), weight)


static func swing_time(gesture: String, windup: float) -> float:
	return minf(float(GESTURES[gesture].get("swing", SWING)), windup * SWING_PART)


## Secondes jusqu'à ce qu'il lève : le temps de ramasser.
static func gather_time(gesture: String, windup: float) -> float:
	var data: Dictionary = GESTURES[gesture]
	return (windup - swing_time(gesture, windup)) * float(data.get("lift", RAISE_PART)) * float(data.get("gather", LOAD_PART)) \
			if data.has("load") else 0.0


## Fin du geste, en secondes depuis l'annonce.
static func length(gesture: String, windup: float) -> float:
	return windup + follow_time(gesture) + BACK


## Secondes gardées sur la frappe.
static func follow_time(gesture: String) -> float:
	return GESTURES[gesture].get("hold", FOLLOW)


## La pose « elapsed » secondes après l'annonce d'une attaque dont l'impact vient à
## « windup » ; from : la pose d'où il part ; rest : celle où il revient.
static func sample(gesture: String, elapsed: float, windup: float, from: Dictionary, rest := REST) -> Dictionary:
	var pose := _sampled(gesture, elapsed, windup, from, rest)
	if elapsed < windup:
		pose.foot = minf(pose.foot, smoothstep(windup - TEETER[0], windup - TEETER[1], elapsed))
	if GESTURES[gesture].get("throws", false): # son arme est par terre : il la reprendra comme au repos
		for key: String in HOLD:
			pose[key] = rest[key]
	return pose


static func _sampled(gesture: String, elapsed: float, windup: float, from: Dictionary, rest: Dictionary) -> Dictionary:
	var data: Dictionary = GESTURES[gesture]
	var high: Dictionary = REST.merged(data.raise, true)
	var low: Dictionary = REST.merged(data.strike, true)
	var cocked := high.duplicate()
	cocked.r += Vector3(COCK, 0, 0)
	cocked.lean += COCK * 0.5
	var swing := swing_time(gesture, windup)
	var held := windup - swing
	var up := held * float(data.get("lift", RAISE_PART))
	if elapsed < up:
		if not data.has("load"):
			return mix(from, high, ease(elapsed / up, 0.5))
		var low_part := gather_time(gesture, windup)
		var gather: Dictionary = REST.merged(data.load, true)
		if elapsed < low_part:
			return mix(from, gather, smoothstep(0.0, 1.0, elapsed / low_part))
		return mix(gather, high, smoothstep(0.0, 1.0, (elapsed - low_part) / (up - low_part)))
	if elapsed < held:
		return mix(high, cocked, (elapsed - up) / (held - up))
	if elapsed < windup:
		var k := (elapsed - held) / swing
		var pose := mix(cocked, low, k * k) # de plus en plus vite
		for part: String in LEAD: # les hanches et le dos d'abord, l'arme arrive la dernière
			pose[part] = lerpf(cocked[part], low[part], smoothstep(0.0, float(LEAD[part]), k))
		return pose
	var follow := follow_time(gesture)
	var done := low.duplicate()
	if data.has("haul"): # il ramène son arme
		done = mix(low, REST.merged(data.haul, true), smoothstep(0.5 * float(data.flies.out), float(follow), elapsed - windup))
	if elapsed < windup + follow:
		return done
	done.spin = wrapf(float(low.spin), -PI, PI) # après un tour, il ne se dévide pas
	return mix(done, rest, smoothstep(0.0, 1.0, (elapsed - windup - follow) / BACK))


static func mix(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var out := {}
	for key: String in REST:
		out[key] = lerp(a[key], b[key], k)
	return out
