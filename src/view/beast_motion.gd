extends RefCounted
## Comment marche une bête à quatre pattes : allures (pas, trot, galop, bonds), pattes qui se
## posent et ne glissent pas, corps qui rebondit et tangue, tête qui reste droite, vie au repos,
## attaque, coup reçu, mort. Aucun nœud : animal_view.gd appelle advance() puis lit le résultat
## et plie les pattes. Apparence seule. Pattes : 0 avant gauche, 1 avant droite, 2 arrière
## gauche, 3 arrière droite. Repère de la bête : -Z devant, sol à y = 0.

const GRAVITY := 9.8

## Allures. beats : quand chaque patte se pose, en part du tour ; duty : part du tour passée
## au sol ; lift : hauteur du pied levé (part de la patte) ; bob : rebond du corps (part de
## la patte) et beat : rebonds par tour ; pitch : tangage (rad) ; roll : roulis (rad) ;
## reach : chemin du pied au sol, au plus (part de la patte).
const GAITS := {
	"walk": {"beats": [0.25, 0.75, 0.0, 0.5], "duty": 0.62, "lift": 0.16, "bob": 0.012, "beat": 2.0,
			"pitch": 0.012, "roll": 0.028, "reach": 0.85},
	"trot": {"beats": [0.0, 0.5, 0.5, 0.0], "duty": 0.44, "lift": 0.26, "bob": 0.04, "beat": 2.0,
			"pitch": 0.015, "roll": 0.012, "reach": 0.95},
	"gallop": {"beats": [0.52, 0.64, 0.0, 0.13], "duty": 0.27, "lift": 0.40, "bob": 0.05, "beat": 1.0,
			"pitch": 0.09, "roll": 0.0, "reach": 0.95},
	"bound": {"beats": [0.50, 0.55, 0.0, 0.04], "duty": 0.30, "lift": 0.55, "bob": 0.16, "beat": 1.0,
			"pitch": 0.16, "roll": 0.0, "reach": 1.0},
}
## À partir de quelle allure (vitesse / racine(g x patte)) on passe à la suivante.
const PACES: Array = [[1.6, "gallop"], [0.62, "trot"], [0.0, "walk"]]
## Longueur d'un tour de pattes, en pattes : base + gain x allure.
const STRIDE := {"base": 1.25, "gain": 1.75}
const SHIFT := 5.0          ## vivacité du changement d'allure (1/s)
const PICKUP := 14.0        ## m/s² : la vitesse montrée rejoint la vraie sans à-coup
## Le corps descend d'autant (part de la patte) : debout, puis en pleine course.
const CROUCH := [0.0, 0.04]
## Dans les virages : le corps se couche (rad par rad/s), la tête regarde où l'on va.
const TURN := {"roll": 0.05, "roll_max": 0.22, "head": 0.22, "head_max": 0.6, "smooth": 7.0}
## Au repos : souffle, tête qui broute ou flaire, regard, poids d'une patte sur l'autre.
const IDLE := {"breath": 1.9, "breath_rise": 0.012, "graze": 0.55, "graze_speed": 0.42,
		"glance": 0.5, "glance_speed": 0.31, "shift": 0.02, "shift_speed": 0.5}
## La tête garde son cap : part du tangage du corps qu'elle annule, et son balancement au pas.
const HEAD := {"steady": 0.75, "nod": 0.06}
## Attaques, nommées par « attack » dans les formes (défaut : bite). seconds : durée ;
## hit : part du temps où le coup porte ; lunge : avancée du corps (part de la longueur) ;
## dip : le corps s'abaisse à l'élan (part de la patte) ; rear : il se cabre (rad) ;
## head : tête [à l'élan, au coup] (rad, + : levée) ; paw : la patte avant droite frappe.
const ATTACKS := {
	"bite": {"seconds": 0.45, "hit": 0.45, "lunge": 0.30, "dip": 0.10, "rear": 0.0, "head": [0.35, -0.30]},
	"gore": {"seconds": 0.50, "hit": 0.50, "lunge": 0.34, "dip": 0.16, "rear": -0.10, "head": [-0.55, 0.55]},
	"butt": {"seconds": 0.50, "hit": 0.50, "lunge": 0.26, "dip": 0.06, "rear": -0.12, "head": [0.20, -0.75]},
	"swipe": {"seconds": 0.60, "hit": 0.55, "lunge": 0.16, "dip": 0.05, "rear": 0.34, "head": [0.25, -0.25], "paw": true},
	"kick": {"seconds": 0.55, "hit": 0.50, "lunge": 0.10, "dip": 0.0, "rear": 0.42, "head": [0.30, 0.0], "paw": true},
}
## Coup reçu : il plie et recule un instant.
const FLINCH := {"seconds": 0.22, "dip": 0.10, "back": 0.06, "pitch": 0.10, "head": 0.30}
## Mort : les pattes lâchent (buckle, s), puis il roule sur le flanc (roll, s).
const DEATH := {"buckle": 0.35, "roll": 0.45, "belly": 0.80, "limp": 0.72, "head": -0.5}

var phase := 0.0             ## tours de pattes
var gait := 0.0              ## vitesse montrée (m/s)
var moving := 0.0            ## 0 à l'arrêt, 1 dès qu'il marche
var pace := "walk"
var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var toes: Array[float] = [0.0, 0.0, 0.0, 0.0] ## bascule de chaque pied (rad, - : pointe baissée)
var body_at := Vector3.ZERO  ## déplacement du corps
var body_turn := Vector3.ZERO ## tangage (+ : avant levé), lacet, roulis
var head_turn := Vector3.ZERO
var head_rise := 0.0
var dead := -1.0             ## secondes depuis la mort, -1 vivant

var _leg := 1.0
var _long := 1.0
var _half := 0.3             ## demi-largeur du corps
var _stance: Array[Vector3] = [] ## où chaque pied se pose, au repos
var _bound := false
var _attack_style := "bite"
var _beats: Array[float] = [0.25, 0.75, 0.0, 0.5]
var _now := {"duty": 0.62, "lift": 0.16, "bob": 0.012, "beat": 2.0, "pitch": 0.012, "roll": 0.028, "reach": 0.85}
var _clock := 0.0
var _bank := 0.0
var _look := 0.0
var _attack := -1.0
var _flinch := -1.0
var _side := 1.0             ## flanc sur lequel il tombe


## shape : une entrée de AnimalView.SHAPES ; stance : où tombe chaque patte, sous l'épaule
## ou la hanche ; seed : pour que toutes ne bougent pas ensemble.
func start(shape: Dictionary, stance: Array[Vector3], seed_value: float) -> void:
	_leg = maxf(float(shape.leg), 0.05)
	_long = shape.long
	_half = float(shape.wide) * 0.5
	_stance = stance
	_bound = shape.get("pace", "") == "bound"
	_attack_style = shape.get("attack", "bite")
	_clock = seed_value * 1.7
	phase = fposmod(seed_value * 0.37, 1.0)
	_side = 1.0 if int(seed_value) % 2 == 0 else -1.0
	for k in 4:
		feet[k] = stance[k]


func attack() -> void:
	_attack = 0.0


func flinch() -> void:
	_flinch = 0.0


func die() -> void:
	dead = 0.0
	_attack = -1.0
	_flinch = -1.0


## Vrai tant que la mort bouge encore.
func falling() -> bool:
	return dead >= 0.0 and dead < float(DEATH.buckle) + float(DEATH.roll)


## Allure sans unité : la même pour un lapin et un cheval qui vont « aussi vite » pour leur taille.
func _hurry(speed: float) -> float:
	return speed / sqrt(GRAVITY * _leg)


## Mètres parcourus pendant un tour de pattes à cette vitesse.
func stride(speed: float) -> float:
	return _leg * (float(STRIDE.base) + float(STRIDE.gain) * _hurry(speed))


## speed : m/s ; turn : rad/s, + vers la gauche.
func advance(delta: float, speed: float, turn: float) -> void:
	if delta <= 0.0:
		return
	_clock += delta
	if dead >= 0.0:
		dead += delta
		_die()
		return
	gait = move_toward(gait, speed, delta * PICKUP)
	moving = clampf(gait / 0.5, 0.0, 1.0)
	var hurry := _hurry(gait)
	pace = "bound" if _bound else "walk"
	if not _bound:
		for step: Array in PACES:
			if hurry >= float(step[0]):
				pace = step[1]
				break
	# D'une allure à l'autre, chaque patte glisse vers son nouveau temps.
	var to: Dictionary = GAITS[pace]
	var share := 1.0 - exp(-delta * SHIFT)
	for k in 4:
		_beats[k] = fposmod(_beats[k] + wrapf(float(to.beats[k]) - _beats[k], -0.5, 0.5) * share, 1.0)
	for key: String in _now:
		_now[key] = lerpf(_now[key], to[key], share)
	if gait > 0.15:
		phase = fposmod(phase + delta * gait / stride(gait), 1.0)
	var smooth := 1.0 - exp(-delta * float(TURN.smooth))
	_bank = lerpf(_bank, clampf(turn * float(TURN.roll) * minf(hurry, 2.0), -float(TURN.roll_max), float(TURN.roll_max)), smooth)
	_look = lerpf(_look, clampf(turn * float(TURN.head), -float(TURN.head_max), float(TURN.head_max)), smooth)
	_walk(hurry)
	_rest()
	if _attack >= 0.0:
		_attack += delta
		_strike()
	if _flinch >= 0.0:
		_flinch += delta
		_wince()


func _walk(hurry: float) -> void:
	var length := stride(maxf(gait, 0.3))
	var duty := clampf(float(_now.reach) * _leg / length, 0.12, float(_now.duty))
	var span := length * duty
	var fast := clampf(hurry / 2.0, 0.0, 1.0)
	for k in 4:
		var at := fposmod(phase - _beats[k], 1.0)
		var along := 0.0
		var up := 0.0
		var toe := 0.0
		if at < duty: # au sol, le pied recule exactement à la vitesse du corps
			var s := at / duty
			along = span * (0.5 - s)
			toe = -0.5 * smoothstep(0.6, 1.0, s) * fast
		else:
			var t := (at - duty) / (1.0 - duty)
			along = span * (-0.5 + t * t * (3.0 - 2.0 * t))
			up = float(_now.lift) * _leg * sin(PI * pow(t, 0.8))
			toe = -lerpf(0.5, 1.1, fast) * sin(PI * minf(t * 1.3, 1.0))
		# Les pattes avant se posent un peu devant l'épaule, les arrière sous la hanche.
		var bias := (0.10 if k < 2 else 0.04) * span
		feet[k] = _stance[k] + Vector3(0, up, -(along + bias)) * moving
		toes[k] = toe * moving
	var turns := phase * TAU
	var bob := float(_now.bob) * _leg
	var bounce := cos((phase * float(_now.beat) - 0.08) * TAU) if float(_now.beat) > 1.5 else -sin(turns - 0.6)
	body_at = Vector3(0, (-lerpf(CROUCH[0], CROUCH[1], fast) * _leg - bob * bounce) * moving, 0)
	# L'avant se lève quand les pattes arrière poussent, plonge quand les avant se posent.
	body_turn = Vector3(float(_now.pitch) * sin(turns - 0.3) * moving, 0, float(_now.roll) * sin(turns) * moving + _bank)
	head_turn = Vector3(-body_turn.x * float(HEAD.steady) + float(HEAD.nod) * sin(turns * float(_now.beat) - 0.9) * moving * (1.0 - fast),
			_look, -body_turn.z * 0.6)
	head_rise = 0.0


## À l'arrêt : il respire, broute ou flaire, regarde autour de lui, change d'appui.
func _rest() -> void:
	var still := 1.0 - moving
	if still <= 0.0:
		return
	var breath := sin(_clock * float(IDLE.breath))
	var slow := sin(_clock * float(IDLE.graze_speed))
	var graze := smoothstep(0.35, 0.8, slow)
	var wander := sin(_clock * float(IDLE.glance_speed) + 2.0) * sin(_clock * 0.17)
	var glance := signf(wander) * smoothstep(0.2, 0.6, absf(wander)) * (1.0 - graze)
	var shift := sin(_clock * float(IDLE.shift_speed))
	body_at += Vector3(shift * float(IDLE.shift) * _half, breath * float(IDLE.breath_rise) * _leg, 0) * still
	body_turn.z += shift * 0.02 * still
	head_turn += Vector3(-float(IDLE.graze) * graze + 0.03 * breath, float(IDLE.glance) * glance, 0) * still
	head_rise += -0.10 * _leg * graze * still


## L'attaque : élan ramassé, détente vers l'avant, retour. Les pieds restent où ils sont.
func _strike() -> void:
	var how: Dictionary = ATTACKS.get(_attack_style, ATTACKS.bite)
	var k := _attack / float(how.seconds)
	if k >= 1.0:
		_attack = -1.0
		return
	var hit: float = how.hit
	var wind := sin(clampf(k / hit, 0.0, 1.0) * PI) * (1.0 - smoothstep(hit * 0.6, hit, k)) # se ramasse
	var out := smoothstep(hit * 0.55, hit, k) * (1.0 - smoothstep(hit + 0.1, 1.0, k))        # se détend
	body_at += Vector3(0, -float(how.dip) * _leg * wind, 0.08 * _long * wind - float(how.lunge) * _long * out)
	body_turn.x += float(how.rear) * (wind * 0.5 + out)
	head_turn.x += float(how.head[0]) * wind + float(how.head[1]) * out
	head_turn.y *= 1.0 - maxf(wind, out)
	if how.get("paw", false): # la patte avant droite part haut et s'abat devant
		var lift := sin(clampf(k / (hit + 0.15), 0.0, 1.0) * PI)
		feet[1] += Vector3(-0.3 * _half * lift, 0.9 * _leg * lift, -0.45 * _long * out - 0.1 * _long * lift)
		toes[1] = -0.9 * lift


func _wince() -> void:
	var k := _flinch / float(FLINCH.seconds)
	if k >= 1.0:
		_flinch = -1.0
		return
	var s := sin(sqrt(k) * PI)
	body_at += Vector3(0, -float(FLINCH.dip) * _leg * s, float(FLINCH.back) * _long * s)
	body_turn.x += float(FLINCH.pitch) * s
	head_turn.x += float(FLINCH.head) * s


## La mort : le corps tombe sur ses pattes qui plient, puis roule sur le flanc ; les pattes
## se relâchent le long du corps. roll : part du roulis faite, pour animal_view.gd.
func _die() -> void:
	var buckle := smoothstep(0.0, float(DEATH.buckle), dead)
	var roll := death_roll()
	body_at = Vector3(0, -float(DEATH.belly) * _leg * buckle * buckle, 0)
	body_turn = Vector3(0.06 * sin(buckle * PI), 0, 0)
	head_turn = Vector3(float(DEATH.head) * buckle, 0.3 * roll * _side, 0)
	head_rise = 0.0
	for k in 4:
		toes[k] = -0.6 * roll
		feet[k].y = lerpf(feet[k].y, 0.0, buckle)


## Part du roulis de la mort déjà faite (0 à 1), et de quel côté.
func death_roll() -> float:
	var t := clampf((dead - float(DEATH.buckle) * 0.7) / float(DEATH.roll), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


func death_side() -> float:
	return _side
