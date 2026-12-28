extends RefCounted
## Le corps d'un mini-boss entre et pendant ses attaques : pas qui se posent et ne glissent
## pas, poids qui passe d'une jambe à l'autre, souffle au repos, sursaut quand il est touché,
## chute à sa mort. Aucun nœud : boss_view.gd appelle advance() puis lit le résultat et pose
## les jambes (raides : c'est le bassin qui monte et descend). Apparence seule.
## Repère du boss : -Z devant, sol à y = 0, mètres. Jambes : 0 droite (+X), 1 gauche.

## Une allure par silhouette (SHAPES de boss_view.gd).
## step : longueur d'un pas (part de la jambe) à pleine vitesse ; full : vitesse (m/s) où le
## pas est entier ; wide : écart des pieds (part de l'écart des hanches) ; roll : il se couche
## sur la jambe d'appui (rad) ; sway : et s'y déporte (m) ; yaw : le bassin suit la jambe
## avant (rad) ; lean : penché en marchant (rad) ; arms : balancement des bras (rad) et
## splay : bras écartés du corps (rad) ; lag : les bras suivent en retard (part du tour).
## breath : [souffles par seconde, hauteur (m), bras (rad)] ; shift : poids d'une jambe sur
## l'autre au repos [par seconde, m] ; glance : regard [par seconde, rad].
## flinch : [recul du buste (rad), il se tasse (m)]. Silhouettes articulées (hinges.gd) : lift :
## hauteur du pied levé (part de la jambe) ; bob : le bassin descend à chaque pas posé (part de
## la jambe) ; elbow : coude plié en plus quand le bras part devant.
## death : buckle : secondes pour tomber à genoux ; knees : de combien (part de la jambe) ;
## hold : secondes à genoux ; fall : secondes de chute ; way : -1 face contre terre, 1 sur le
## dos ; rest : hauteur du corps couché (m) ; squash : il s'affaisse (hauteur finale, 1 = non).
const TROLL := {"step": 0.95, "full": 3.4, "wide": 1.25, "roll": 0.075, "sway": 0.16, "yaw": 0.20,
		"lean": 0.10, "arms": 0.50, "splay": 0.10, "lag": 0.08,
		"breath": [0.33, 0.035, 0.05], "shift": [0.11, 0.10], "glance": [0.17, 0.16],
		"flinch": [0.20, 0.12], "lift": 0.22, "bob": 0.07, "elbow": 0.55,
		"death": {"buckle": 0.45, "knees": 0.34, "hold": 0.25, "fall": 0.6, "way": -1.0,
				"rest": 0.50, "squash": 1.0}}
const STYLES := {
	"troll": TROLL, "troll_epaves": TROLL, "troll_clochers": TROLL, # les trois trolls marchent pareil
	"sorcerer": {"step": 0.55, "full": 3.0, "wide": 1.0, "roll": 0.03, "sway": 0.04, "yaw": 0.06, # il plie sous ses pierres
			"lean": 0.12, "arms": 0.18, "splay": 0.07, "lag": 0.12,
			"breath": [0.24, 0.018, 0.05], "shift": [0.08, 0.04], "glance": [0.17, 0.18],
			"flinch": [0.26, 0.06], "lift": 0.12, "bob": 0.05, "elbow": 0.30,
			"death": {"buckle": 0.6, "knees": 0.42, "hold": 0.35, "fall": 0.8, "way": -1.0,
					"rest": 0.30, "squash": 0.85}},
	"raven": {"step": 0.65, "full": 3.0, "wide": 0.9, "roll": 0.045, "sway": 0.05, "yaw": 0.10, # le pas sautillant d'un oiseau
			"lean": 0.14, "arms": 0.26, "splay": 0.16, "lag": 0.16,
			"breath": [0.34, 0.022, 0.07], "shift": [0.15, 0.03], "glance": [0.37, 0.34],
			"flinch": [0.34, 0.05], "lift": 0.30, "bob": 0.05, "elbow": 0.45,
			"death": {"buckle": 0.4, "knees": 0.30, "hold": 0.1, "fall": 0.75, "way": 1.0,
					"rest": 0.20, "squash": 0.75}},
	"magma": {"step": 0.9, "full": 3.6, "wide": 1.2, "roll": 0.09, "sway": 0.2, "yaw": 0.22,
			"lean": 0.07, "arms": 0.42, "splay": 0.14, "lag": 0.1,
			"breath": [0.24, 0.045, 0.05], "shift": [0.08, 0.10], "glance": [0.13, 0.12],
			"flinch": [0.20, 0.10], "lift": 0.20, "bob": 0.07, "elbow": 0.50,
			"death": {"buckle": 0.6, "knees": 0.45, "hold": 0.5, "fall": 0.7, "way": -1.0,
					"rest": 0.60, "squash": 0.85}},
	"knight": {"step": 0.80, "full": 3.6, "wide": 1.1, "roll": 0.045, "sway": 0.07, "yaw": 0.12, # la pierre pèse
			"lean": 0.05, "arms": 0.28, "splay": 0.08, "lag": 0.05,
			"breath": [0.16, 0.010, 0.02], "shift": [0.06, 0.04], "glance": [0.10, 0.09],
			"flinch": [0.12, 0.06], "lift": 0.13, "bob": 0.05, "elbow": 0.35,
			"death": {"buckle": 0.55, "knees": 0.42, "hold": 0.7, "fall": 0.5, "way": -1.0,
					"rest": 0.26, "squash": 1.0}},
	"thorns": {"step": 0.88, "full": 3.6, "wide": 1.1, "roll": 0.035, "sway": 0.06, "yaw": 0.14,
			"lean": 0.08, "arms": 0.34, "splay": 0.10, "lag": 0.10,
			"breath": [0.26, 0.018, 0.04], "shift": [0.09, 0.04], "glance": [0.15, 0.13],
			"flinch": [0.18, 0.06], "lift": 0.16, "bob": 0.04, "elbow": 0.45,
			"death": {"buckle": 0.7, "knees": 0.45, "hold": 0.9, "fall": 0.7, "way": -1.0,
					"rest": 0.26, "squash": 0.9}},
	"swords": {"step": 0.92, "full": 3.6, "wide": 1.0, "roll": 0.025, "sway": 0.04, "yaw": 0.16, # une armure vide, presque sans poids
			"lean": 0.06, "arms": 0.32, "splay": 0.06, "lag": 0.03,
			"breath": [0.20, 0.022, 0.03], "shift": [0.07, 0.03], "glance": [0.19, 0.10],
			"flinch": [0.22, 0.04], "lift": 0.15, "bob": 0.02, "elbow": 0.40,
			"death": {"buckle": 0.25, "knees": 0.55, "hold": 0.15, "fall": 0.45, "way": 1.0,
					"rest": 0.24, "squash": 0.7}},
}
const DUTY := 0.6            ## part du tour qu'un pied passe au sol
const PICKUP := 9.0          ## m/s² : la vitesse montrée rejoint la vraie sans à-coup
const SETTLE := 6.0          ## vivacité du retour des pieds sous lui à l'arrêt (1/s)
const FLINCH_SECONDS := 0.4  ## durée du sursaut
const FLINCH_PEAK := 0.18    ## part du sursaut où il est au plus fort
## Fente pendant un geste : pour se tasser de « dip », un pied avance et l'autre recule.
const LUNGE_FRONT := 1       ## la jambe qui avance (gauche : il frappe de la droite)
const BOUNCE := 0.07         ## rebond du corps en touchant le sol, à sa mort (rad)

var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## où va chaque pied
var planted: Array[bool] = [true, true]                 ## ce pied porte
var sway := 0.0              ## déport du corps (m)
var rise := 0.0              ## le souffle (m)
var roll := 0.0
var yaw := 0.0
var lean := 0.0              ## > 0 : en arrière, comme dans boss_gestures.gd
var dip := 0.0               ## il se tasse (m)
var arms: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## bras droit, bras gauche
var elbows: Array[float] = [0.0, 0.0]                   ## coudes pliés en plus (rad)
var lift: Array[float] = [0.0, 0.0]                     ## hauteur de chaque pied levé (m)
var bob := 0.0               ## le bassin descend quand un pied se pose (m)
var amount := 0.0            ## 0 arrêté, 1 à pleine allure
var phase := 0.0             ## tour de jambes, 0 à 1
var dead := 0.0              ## secondes depuis sa mort, 0 vivant
var kneel := 0.0             ## mort : 0 debout, 1 à genoux
var fall := 0.0              ## mort : 0 droit, 1 couché
var squash := 1.0            ## mort : hauteur du corps

var _style: Dictionary
var _leg := 1.0              ## longueur de la jambe (m)
var _hip := 0.2              ## écart d'une hanche à l'axe (m)
var _speed := 0.0
var _clock := 0.0
var _flinch := 0.0


## figure : clé de STYLES ; leg : longueur de la jambe ; hip : écart d'une hanche (m).
func start(figure: String, leg: float, hip: float, seed_value: float) -> void:
	_style = STYLES[figure]
	_leg = leg
	_hip = hip
	_clock = seed_value
	for k in 2:
		feet[k] = _home(k)


func flinch() -> void:
	_flinch = FLINCH_SECONDS


func die() -> void:
	if dead <= 0.0:
		dead = 0.0001


## Longueur d'un pas (m) à cette vitesse.
func step(speed: float) -> float:
	return float(_style.step) * _leg * clampf(speed / float(_style.full), 0.35, 1.0)


## crouch : de combien le geste en cours le tasse (m), qui devient une fente.
func advance(delta: float, speed: float, crouch := 0.0) -> void:
	_clock += delta
	if dead > 0.0:
		_die(delta)
		return
	_speed = move_toward(_speed, speed, PICKUP * delta)
	amount = clampf(_speed / float(_style.full), 0.0, 1.0)
	var moving := _speed > 0.05
	var length := step(_speed)
	if moving:
		phase = fposmod(phase + delta * _speed / (length / DUTY * 2.0) * 2.0, 1.0)
	var lunge := sqrt(maxf(_leg * _leg - pow(_leg - minf(crouch, _leg * 0.5), 2.0), 0.0))
	var weight := 0.0 # > 0 : sur la jambe droite
	for k in 2:
		var at := fposmod(phase + 0.5 * k, 1.0)
		var home := _home(k)
		lift[k] = 0.0
		if not moving:
			planted[k] = true
			home.z += lunge * (-1.0 if k == LUNGE_FRONT else 1.0)
			feet[k] = feet[k].lerp(home, minf(delta * SETTLE, 1.0))
			continue
		planted[k] = at < DUTY
		if planted[k]: # le sol recule sous lui
			feet[k] = home + Vector3(0, 0, (at / DUTY - 0.5) * length)
		else:
			var k_swing := (at - DUTY) / (1.0 - DUTY)
			feet[k] = home + Vector3(0, 0, (0.5 - smoothstep(0.0, 1.0, k_swing)) * length)
			lift[k] = sin(PI * k_swing) * float(_style.get("lift", 0.0)) * _leg * minf(amount * 2.0, 1.0)
		weight += cos((at / DUTY - 0.5) * PI) * (1.0 if k == 0 else -1.0) if planted[k] else 0.0
	bob = float(_style.get("bob", 0.0)) * _leg * amount * pow(cos(phase * TAU), 2.0) if moving else 0.0
	var turn := cos((phase - 0.05) * TAU) # > 0 : la jambe droite est devant
	var idle := 1.0 - amount
	var shift: Array = _style.shift
	var rest := sin(_clock * TAU * float(shift[0])) * float(shift[1]) * idle
	sway = weight * float(_style.sway) * amount + rest
	roll = -weight * float(_style.roll) * amount - rest * 0.25
	var glance: Array = _style.glance
	yaw = turn * float(_style.yaw) * amount \
			+ sin(_clock * TAU * float(glance[0])) * sin(_clock * 0.37) * float(glance[1]) * idle
	lean = -float(_style.lean) * amount
	var breath: Array = _style.breath
	var air := sin(_clock * TAU * float(breath[0]))
	rise = air * float(breath[1]) * (0.4 + 0.6 * idle)
	var late := -cos((phase - 0.05 - float(_style.lag)) * TAU) # le bras opposé à la jambe
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		arms[k] = Vector3(side * late * float(_style.arms) * amount + air * float(breath[2]) * idle,
				0.0, side * (float(_style.splay) + air * float(breath[2]) * 0.5 * idle))
		# L'avant-bras suit : il se replie quand le bras part devant, et respire au repos.
		elbows[k] = float(_style.get("elbow", 0.0)) * (maxf(side * late, 0.0) * amount + air * 0.15 * idle)
	dip = 0.0
	if _flinch > 0.0:
		_flinch = maxf(_flinch - delta, 0.0)
		var k_hit := 1.0 - _flinch / FLINCH_SECONDS
		var jolt := k_hit / FLINCH_PEAK if k_hit < FLINCH_PEAK \
				else 1.0 - smoothstep(0.0, 1.0, (k_hit - FLINCH_PEAK) / (1.0 - FLINCH_PEAK))
		lean += float(_style.flinch[0]) * jolt
		dip = float(_style.flinch[1]) * jolt
		for k in 2:
			arms[k].z += (0.35 if k == 0 else -0.35) * jolt


## Où le pied se pose quand il ne marche pas.
func _home(k: int) -> Vector3:
	return Vector3((1.0 if k == 0 else -1.0) * _hip * float(_style.wide), 0.0, 0.0)


## Les genoux lâchent, il reste un instant, puis il bascule et s'étale.
func _die(delta: float) -> void:
	dead += delta
	var d: Dictionary = _style.death
	var buckle := clampf(dead / float(d.buckle), 0.0, 1.0)
	kneel = buckle * buckle * (3.0 - 2.0 * buckle)
	var k_fall := clampf((dead - float(d.buckle) - float(d.hold)) / float(d.fall), 0.0, 1.0)
	fall = k_fall * k_fall # de plus en plus vite
	var after := dead - float(d.buckle) - float(d.hold) - float(d.fall)
	if after > 0.0: # il rebondit une fois
		fall = 1.0 - BOUNCE * sin(minf(after * 9.0, PI)) * exp(-after * 5.0)
	squash = lerpf(1.0, float(d.squash), fall)
	var limp := sin(dead * 3.1) * (1.0 - k_fall)
	sway = limp * 0.04
	roll = limp * 0.05
	yaw = 0.0
	rise = 0.0
	dip = 0.0
	lean = 0.12 * kneel * -float(d.way)
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		arms[k] = arms[k].lerp(Vector3(0.9 * fall * -float(d.way), 0.0, side * (0.15 + 0.5 * fall)),
				minf(delta * 6.0, 1.0))


## Mort : de combien le bassin descend (m), et l'angle final du corps (rad, signé).
func death_drop() -> float:
	return float(_style.death.knees) * _leg * kneel


func death_angle() -> float:
	return float(_style.death.way) * PI * 0.5 * fall


func death_rest() -> float:
	return float(_style.death.rest)
