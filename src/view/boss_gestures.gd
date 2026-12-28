extends RefCounted
## Gestes d'attaque des boss : un élan qui se lit, puis la frappe qui tombe à l'instant des
## dégâts. Que des données et un calcul de pose, sans nœud ; boss_view.gd l'applique.
## Un geste est désigné par « gesture » dans creatures/boss_catalog.gd.

## Pose : r, l : rotation des bras droit et gauche (x > 0 : levé vers l'avant, PI : droit
## au-dessus de la tête ; z > 0 : vers la droite du boss). wrist : inclinaison de l'arme
## dans le poing. lean : buste (> 0 en arrière). twist : buste tourné (< 0 vers sa droite).
## dip : il se tasse (m).
## r, l : épaules ; elbow_r, elbow_l : coudes pliés (rad), pour les silhouettes articulées.
const REST := {"r": Vector3.ZERO, "l": Vector3.ZERO, "wrist": 0.5, "lean": 0.0, "twist": 0.0, "dip": 0.0,
		"elbow_r": 0.3, "elbow_l": 0.3}

const RAISE_PART := 0.6      ## part de l'élan (hors frappe) pour lever ; ensuite il tient
const SWING := 0.2           ## durée de la frappe (s), qui finit à l'impact
const SWING_PART := 0.35     ## au plus cette part de l'élan
const COCK := 0.22           ## pendant qu'il tient, il arme encore un peu plus (rad)
const FOLLOW := 0.22         ## il reste sur sa frappe (s)
const BACK := 0.4            ## retour au repos (s)
const LOAD_PART := 0.4       ## part de la levée passée à ramasser l'arme (« load »)
const LEAD := {"lean": 0.72, "twist": 0.72, "dip": 0.80} ## la frappe : le corps part avant les bras (part de sa durée)
const PANT_RATE := 1.3       ## halètements par seconde, essoufflé

## raise : haut de l'élan ; strike : pose à l'impact. swing : frappe plus longue. throws :
## ce que l'attaque lance (zone_things.gd), tenu à deux mains au-dessus de la tête, lâché pendant la frappe.
## load : pose d'où l'élan part (il ramasse son arme en bas avant de la lever), pendant
## LOAD_PART de l'élan ; hold : secondes gardées sur la frappe (FOLLOW sinon) ; slam : l'arme
## touche le sol à cette distance devant lui (m, à sa taille 1) : terre et éclats jaillissent.
const GESTURES := {
	# Massue ramassée bas derrière lui, hissée à deux mains, puis abattue de tout son poids :
	# le dos plie, les jambes se fendent, et il reste un instant penché sur son coup.
	"overhead": {"swing": 0.34, "hold": 0.42, "slam": 1.75,
		"load": {"r": Vector3(-0.55, 0, 0.35), "l": Vector3(0.75, 0, 0.45), "wrist": -0.35, "lean": -0.30,
				"twist": -0.75, "dip": 0.30, "elbow_r": 0.6, "elbow_l": 1.0},
		"raise": {"r": Vector3(2.75, 0, -0.32), "l": Vector3(2.65, 0, 0.62), "wrist": -0.55, "lean": 0.34,
				"twist": -0.28, "dip": 0.05, "elbow_r": 1.3, "elbow_l": 1.4},
		"strike": {"r": Vector3(1.40, 0, -0.40), "l": Vector3(1.38, 0, 0.62), "wrist": -1.05,
				"lean": -0.72, "twist": 0.12, "dip": 0.42, "elbow_r": 0.2, "elbow_l": 0.35}},
	# Massue haute sur le côté droit, buste vrillé, puis fauchage à l'horizontale.
	"sweep": {
		"raise": {"r": Vector3(2.4, 0, 1.1), "l": Vector3(0.9, 0, -0.5), "wrist": -0.9, "twist": -1.1,
				"lean": 0.1, "elbow_r": 1.1, "elbow_l": 0.9},
		"strike": {"r": Vector3(1.45, 0, -0.35), "l": Vector3(-0.3, 0, -0.6), "wrist": -1.4,
				"twist": 1.2, "lean": -0.2, "dip": 0.1, "elbow_r": 0.15, "elbow_l": 0.5}},
	# Un rocher hissé des deux mains, puis projeté.
	"hurl": {"swing": 0.45, "throws": true,
		"raise": {"r": Vector3(3.05, 0, 0.05), "l": Vector3(3.05, 0, -0.05), "wrist": -1.6, "lean": 0.3, "elbow_r": 1.1, "elbow_l": 1.1},
		"strike": {"r": Vector3(1.1, 0, -0.1), "l": Vector3(1.1, 0, 0.1), "wrist": -0.3,
				"lean": -0.45, "dip": 0.12, "elbow_r": 0.15, "elbow_l": 0.15}},
	# Sorcier : les deux bras au ciel, puis écartés d'un coup (l'onde).
	"burst": {
		"raise": {"r": Vector3(3.0, 0, 0.25), "l": Vector3(3.0, 0, -0.25), "lean": 0.2, "elbow_r": 0.8, "elbow_l": 0.8},
		"strike": {"r": Vector3(0.4, 0, 1.6), "l": Vector3(0.4, 0, -1.6), "lean": -0.15, "dip": 0.15, "elbow_r": 0.2, "elbow_l": 0.2}},
	# Un pied levé, les bras écartés pour l'élan, puis tout le poids d'un coup.
	"stomp": {
		"raise": {"r": Vector3(2.3, 0, 1.0), "l": Vector3(2.3, 0, -1.0), "lean": 0.3, "elbow_r": 1.1, "elbow_l": 1.1},
		"strike": {"r": Vector3(0.2, 0, 0.5), "l": Vector3(0.2, 0, -0.5), "lean": -0.35, "dip": 0.4, "elbow_r": 0.7, "elbow_l": 0.7}},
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
		"raise": {"r": Vector3(3.1, 0, 0.2), "l": Vector3(0.5, 0, -0.7), "lean": 0.18, "elbow_r": 0.5, "elbow_l": 1.1},
		"strike": {"r": Vector3(0.9, 0, 0.1), "l": Vector3(0.3, 0, -0.4), "lean": -0.3, "elbow_r": 0.9, "elbow_l": 0.6}},
	# Le bras ramené en arrière, puis tendu vers la cible.
	"point": {
		"raise": {"r": Vector3(2.6, 0, 0.5), "l": Vector3(1.5, 0, 0.2), "twist": -0.5, "elbow_r": 1.2, "elbow_l": 0.7},
		"strike": {"r": Vector3(1.6, 0, 0.0), "l": Vector3(-0.2, 0, -0.4), "twist": 0.25, "lean": -0.2, "elbow_r": 0.05, "elbow_l": 0.4}},
	# Les bras croisés sur la poitrine avant de disparaître.
	"vanish": {
		"raise": {"r": Vector3(1.4, 0, -0.9), "l": Vector3(1.4, 0, 0.9), "dip": 0.1, "elbow_r": 1.6, "elbow_l": 1.6},
		"strike": {"r": Vector3(1.7, 0, -1.1), "l": Vector3(1.7, 0, 1.1), "dip": 0.35, "elbow_r": 1.8, "elbow_l": 1.8}},
	# Lame tenue haut au-dessus de la tête, puis fendue droit devant.
	"cleave": {
		"raise": {"r": Vector3(3.1, 0, 0.0), "l": Vector3(0.9, 0, -0.3), "wrist": -0.6, "lean": 0.2, "elbow_r": 1.2, "elbow_l": 1.0},
		"strike": {"r": Vector3(0.7, 0, -0.2), "l": Vector3(-0.3, 0, -0.3), "wrist": -1.0,
				"lean": -0.4, "dip": 0.12, "elbow_r": 0.2, "elbow_l": 0.5}},
	# Lame tendue de côté, puis un tour entier sur lui-même.
	"whirl": {"swing": 0.35,
		"raise": {"r": Vector3(2.2, 0, 1.2), "l": Vector3(0.6, 0, -1.1), "wrist": -0.4, "twist": -1.2, "elbow_r": 0.8, "elbow_l": 0.8},
		"strike": {"r": Vector3(1.5, 0, 1.35), "l": Vector3(1.5, 0, -1.35), "wrist": -1.4,
				"twist": 5.1, "dip": 0.15, "elbow_r": 0.15, "elbow_l": 0.15}},
	# Lame brandie, puis pointée : il fonce.
	"rally": {
		"raise": {"r": Vector3(3.0, 0, 0.2), "l": Vector3(0.6, 0, -0.5), "wrist": -0.9, "lean": 0.2, "elbow_r": 0.7, "elbow_l": 0.9},
		"strike": {"r": Vector3(1.3, 0, 0.0), "l": Vector3(1.3, 0, 0.0), "wrist": -1.2, "lean": -0.5, "elbow_r": 0.2, "elbow_l": 0.2}},
	# Sorcier-corbeau : les bras levés haut derrière lui comme deux ailes, puis rabattus d'un coup :
	# il fond, ou ses plumes partent.
	"soar": {"swing": 0.28,
		"raise": {"r": Vector3(2.5, 0, 1.25), "l": Vector3(2.5, 0, -1.25), "lean": 0.30, "dip": 0.18, "elbow_r": 0.25, "elbow_l": 0.25},
		"strike": {"r": Vector3(-0.55, 0, 0.75), "l": Vector3(-0.55, 0, -0.75), "lean": -0.55, "dip": 0.20, "elbow_r": 0.1, "elbow_l": 0.1}},
	# Le Gisant : l'épée dressée devant lui à deux mains, puis plantée en terre, un genou ployé.
	"kneel": {"swing": 0.32, "hold": 0.7, "slam": 0.55,
		"raise": {"r": Vector3(2.15, 0, -0.42), "l": Vector3(2.15, 0, 0.42), "wrist": 0.9, "lean": 0.14, "dip": 0.0, "elbow_r": 1.25, "elbow_l": 1.25},
		"strike": {"r": Vector3(1.05, 0, -0.42), "l": Vector3(1.05, 0, 0.42), "wrist": -2.45, "lean": -0.34, "dip": 0.55,
				"elbow_r": 0.75, "elbow_l": 0.75}},
	# Le bras armé loin derrière la tête, puis le jet.
	"throw": {
		"raise": {"r": Vector3(3.4, 0, 0.35), "l": Vector3(1.6, 0, -0.1), "wrist": -1.6, "twist": -0.6,
				"lean": 0.25, "elbow_r": 1.6, "elbow_l": 0.4},
		"strike": {"r": Vector3(0.9, 0, -0.1), "l": Vector3(-0.2, 0, -0.3), "wrist": -0.6, "twist": 0.4,
				"lean": -0.35, "elbow_r": 0.1, "elbow_l": 0.5}},
}


## Essoufflé : plié en deux, bras pendants, le dos qui monte et descend. « weight » : part
## de la pose ; breath : secondes, pour le halètement.
static func panting(pose: Dictionary, breath: float, weight: float) -> Dictionary:
	var heave := sin(breath * TAU * PANT_RATE)
	return mix(pose, REST.merged({"r": Vector3(0.45 + 0.12 * heave, 0, -0.15), "l": Vector3(0.45 + 0.12 * heave, 0, 0.15),
			"wrist": -0.2, "elbow_r": 0.2, "elbow_l": 0.2, "lean": -0.5 + 0.14 * heave, "dip": 0.22 - 0.07 * heave}, true), weight)


static func swing_time(gesture: String, windup: float) -> float:
	return minf(float(GESTURES[gesture].get("swing", SWING)), windup * SWING_PART)


## Fin du geste, en secondes depuis l'annonce.
static func length(gesture: String, windup: float) -> float:
	return windup + follow_time(gesture) + BACK


## Secondes gardées sur la frappe.
static func follow_time(gesture: String) -> float:
	return GESTURES[gesture].get("hold", FOLLOW)


## La pose « elapsed » secondes après l'annonce d'une attaque dont l'impact vient à
## « windup » ; from : la pose d'où il part.
static func sample(gesture: String, elapsed: float, windup: float, from: Dictionary) -> Dictionary:
	var data: Dictionary = GESTURES[gesture]
	var high: Dictionary = REST.merged(data.raise, true)
	var low: Dictionary = REST.merged(data.strike, true)
	var cocked := high.duplicate()
	cocked.r += Vector3(COCK, 0, 0)
	cocked.lean += COCK * 0.5
	var swing := swing_time(gesture, windup)
	var held := windup - swing
	var up := held * RAISE_PART
	if elapsed < up:
		if not data.has("load"):
			return mix(from, high, ease(elapsed / up, 0.5))
		var low_part := up * LOAD_PART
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
	if elapsed < windup + follow:
		return low
	var done := low.duplicate()
	done.twist = wrapf(float(low.twist), -PI, PI) # après un tour, il ne se dévide pas
	return mix(done, REST, smoothstep(0.0, 1.0, (elapsed - windup - follow) / BACK))


static func mix(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var out := {}
	for key: String in REST:
		out[key] = lerp(a[key], b[key], k)
	return out
