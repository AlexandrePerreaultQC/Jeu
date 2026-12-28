extends RefCounted
## Comment bouge une bête à quatre pattes : pieds qui se posent et ne glissent pas, épaules et hanches
## qui montent sur leurs pattes, dos qui se ramasse et se détend, tête, queue et oreilles qui suivent
## avec leur poids ; vie à l'arrêt, attaque, coup reçu, mort. Ses allures et ses manières sont dans
## beast_manners.gd. Aucun nœud : animal_view.gd appelle advance(), puis lit le résultat et plie les
## pattes. Apparence seule. Pattes : 0 avant gauche, 1 avant droite, 2 arrière gauche, 3 arrière
## droite. Repère de la bête : -Z devant, sol à y = 0 ; angles en radians, + : levé, vers la gauche.

const Manners := preload("res://src/view/beast_manners.gd")
const Flex := preload("res://src/view/beast_flex.gd")
const Spring := preload("res://src/view/spring.gd")
const Limbs := preload("res://src/view/limbs.gd")

const GRAVITY := 9.8
const GAITS := Manners.GAITS
const SHIFT := {"rate": 6.0, "seconds": 1.3} ## changement d'allure : vivacité (1/s), durée
const PICKUP := 14.0        ## m/s² : la vitesse montrée rejoint la vraie sans à-coup
## Elle marche dès que ses pieds doivent aller à cette vitesse (m/s, pour une patte d'un mètre), et s'arrête
## sous la seconde ; une bête qui tourne sur place marche aussi.
const GOING := [0.45, 0.25]
## Pieds. bias : il se pose un peu devant l'épaule (part du chemin au sol) ; follow : au lever et au
## poser, il suit le sol un instant ; toe : pointe baissée au lever, puis en l'air ; touch : même en
## pleine course, il touche le sol pendant cette part du tour ; lost : au départ, à l'arrêt ou dans un
## changement d'allure, un pied posé à plus que cette part de la patte de sa place ne porte plus et se hâte
## d'y revenir ; haste : vivacité (1/s), puis de combien il se lève (part du chemin qui lui reste).
const FOOT := {"bias": 0.05, "follow": 0.34, "toe": [-0.5, -1.1], "touch": 0.13, "lost": 0.25, "haste": [26.0, 0.3]}
## À l'arrêt, un pied mal placé fait un pas : à partir de quel écart, hauteur, durée (s) d'un pas ;
## loose : écart au hasard d'un appui à l'autre [côté, long] (parts de la patte).
const RESTEP := {"off": 0.07, "lift": 0.10, "seconds": 0.30, "loose": [0.03, 0.09]}
## Le corps descend d'autant en pleine course (part de la patte) ; margin : une patte posée ne se tend
## jamais tout à fait ; sag : vivacité de la descente sur une patte trop tendue, puis de la remontée ; ready :
## il commence à cette part du pas en l'air, avant que le pied se pose ; most : il ne descend jamais plus.
const TRUNK := {"crouch": 0.07, "margin": 0.992, "sag": [40.0, 10.0], "ready": 0.45, "most": 0.5, "sway": 0.020,
		"surge": 0.011, "surge_most": 0.13}
## Virages : le corps se couche (rad par rad/s), la tête regarde où l'on va, le dos suit. Sur place, elle
## tourne à petits pas : cross, chemin de côté d'un pied au sol (part de l'écart entre les deux pieds), sinon
## ses pattes se croisent ; quick, sans dépasser tant de pas par seconde pour une patte d'un mètre ; early :
## elle se met à marcher tant de fois plus tôt que pour avancer.
const TURN := {"roll": 0.05, "roll_most": 0.24, "head": 0.24, "head_most": 0.7, "smooth": 7.0, "most": 7.0,
		"cross": 0.9, "quick": 2.3, "early": 2.0}
## Relief : part de la pente que prend le corps, en long et en travers ; pente la plus raide suivie ; short :
## de combien elle raccourcit ses pas sur une côte (part, pour une pente de 1).
const SLOPE := {"pitch": 0.9, "roll": 0.35, "most": 0.75, "smooth": 9.0, "short": 0.6}
## La tête garde son cap : part du tangage du corps que l'encolure annule.
const STEADY := 0.45
## Souffle : hauteur (part de la patte), côtes gonflées (part), et l'essoufflement après une course.
const BREATH := {"rise": 0.007, "swell": 0.022, "pant": 1.9, "catch": 5.0}
## La queue : le rebond du corps la soulève ; le bout traîne derrière la racine (rad par rad/s).
const TAIL := {"heave": 0.22, "drag": 0.07, "follow": 0.35, "turn": 0.07}
## S'ébrouer : par seconde pour une patte d'un mètre, puis angles [tête, dos, corps] (rad).
const SHAKE := {"rate": 3.4, "turn": [0.42, 0.20, 0.05]}
## Gratter le sol : secondes par coup, puis hauteur et longueur du geste (parts de la patte).
const PAW := {"seconds": 0.75, "lift": 0.34, "far": 0.34, "back": 0.16}
## Assise : hauteur des hanches (part de la patte), pattes arrière ramenées, queue posée.
const SIT := {"hips": 0.30, "under": 0.30, "tail": 0.95}
## Dressée : les pattes avant pendent, pliées [bas, devant] (parts de la patte).
const STAND := {"hang": [0.60, 0.22]}
## Après un coup donné ou reçu, elle reste sur ses gardes (s).
const ALERT := 5.0

## Attaques, nommées par « attack » dans les formes (défaut : bite). seconds : durée ; hit : part du
## temps où le coup porte. Puis des paires [à l'élan, au coup] : lunge, avance du corps (part de la
## longueur) ; front et rear, hauteur des épaules et des hanches (parts de la patte) ; neck et face,
## encolure et tête ; flex, dos rond ou creux ; side, tête de côté ; twist, dos tordu. hop : hauteur
## des pattes avant qui sautent ; paw : une patte avant frappe, à tour de rôle ; worry : elle secoue
## sa prise.
const ATTACKS := {
	"bite": {"seconds": 0.45, "hit": 0.45, "lunge": [-0.10, 0.32], "front": [-0.16, 0.10], "rear": [-0.10, 0.0],
			"neck": [0.30, -0.12], "face": [0.30, -0.10], "flex": [0.26, -0.20], "hop": 0.22, "worry": 0.30},
	"gore": {"seconds": 0.50, "hit": 0.50, "lunge": [-0.08, 0.34], "front": [-0.18, 0.14], "rear": [-0.04, -0.06],
			"neck": [-0.42, 0.38], "face": [-0.38, 0.40], "side": [0.22, -0.34], "flex": [0.12, -0.10], "hop": 0.12},
	"butt": {"seconds": 0.50, "hit": 0.50, "lunge": [-0.08, 0.28], "front": [-0.10, 0.06], "rear": [-0.10, 0.0],
			"neck": [-0.75, -0.35], "face": [-1.10, -0.55], "flex": [0.14, -0.08], "hop": 0.10},
	"swipe": {"seconds": 0.60, "hit": 0.55, "lunge": [-0.04, 0.16], "front": [0.55, 0.12], "rear": [-0.16, -0.08],
			"neck": [0.16, -0.16], "face": [0.20, -0.16], "side": [-0.25, 0.30], "twist": [0.16, -0.22],
			"flex": [-0.08, 0.10], "paw": true},
	"kick": {"seconds": 0.55, "hit": 0.50, "lunge": [-0.05, 0.10], "front": [0.62, 0.10], "rear": [-0.14, -0.04],
			"neck": [0.20, -0.15], "face": [0.12, -0.10], "flex": [0.05, -0.05], "paw": true},
}
## Ce que rend _strike() hors d'une attaque ; reach : le museau file vers la proie ; paw : part du coup de patte, -1 sans.
const CALM := {"lunge": 0.0, "front": 0.0, "rear": 0.0, "neck": 0.0, "face": 0.0, "flex": 0.0, "side": 0.0,
		"twist": 0.0, "hop": 0.0, "worry": 0.0, "reach": 0.0, "paw": -1.0}
## Coup reçu : elle plie, se tord d'un côté et recule un instant ; neck, tail : élan donné (rad/s).
const FLINCH := {"seconds": 0.26, "dip": 0.13, "back": 0.06, "curl": 0.20, "neck": 5.0, "tail": 6.0}
## Mort : l'avant lâche, puis l'arrière (buckle, s ; lag : retard, en part), et elle s'abat sur le flanc
## (from, s ; roll, s) avec un petit rebond. Ces durées sont celles d'une bête dont le milieu est à un
## mètre du sol : une petite tombe plus vite. belly : de combien le corps descend sur ses pattes (part de
## la patte) ; aside : où il tombe, à côté de ses pieds (part de la patte) ; limp : pattes relâchées
## [pliées (part), vers l'avant (part), vers le sol (part de la largeur)] ; slide : en pleine course,
## elle glisse (m par m/s, au plus).
const DEATH := {"buckle": 0.36, "from": 0.17, "roll": 0.42, "belly": 0.62, "lag": 0.32, "bounce": 0.09, "aside": 0.62,
		"slide": [0.10, 0.9], "limp": [[0.78, -0.26, 0.10], [0.66, 0.02, 0.42], [0.82, 0.10, 0.08], [0.70, -0.16, 0.36]],
		"neck": Vector3(-0.35, 0.20, 0.0), "face": 0.25, "tail": Vector2(-0.10, 0.30)}

var phase := 0.0             ## tours de pattes
var gait := 0.0              ## vitesse montrée (m/s)
var moving := 0.0            ## 0 à l'arrêt, 1 dès qu'elle marche
var pace := "walk"
var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var toes: Array[float] = [0.0, 0.0, 0.0, 0.0] ## bascule de chaque pied (- : pointe baissée)
var body_at := Vector3.ZERO  ## déplacement du corps
var body_turn := Vector3.ZERO ## tangage (+ : avant levé), lacet, roulis (+ : flanc droit levé)
var spine := Vector4.ZERO    ## dos rond, courbé, tordu, souffle (beast_flex.gd, bend_back)
var tail := Vector4.ZERO     ## racine levée, à gauche ; bout levé, à gauche
var neck := Vector3.ZERO     ## encolure : tangage, lacet, roulis
var nod := Vector3.ZERO      ## tête, à la nuque
var longer := 0.0            ## encolure allongée (part)
var ears := 0.0              ## oreilles couchées
var ground := Vector3.ZERO   ## relief sous elle : pente à droite, pente vers l'arrière, creux au milieu
var dead := -1.0             ## secondes depuis la mort, -1 vivante

var _how: Dictionary         ## ses manières
var _leg := 1.0
var _long := 1.0
var _wide := 0.6
var _half := 0.36            ## des hanches aux épaules, la moitié
var _root := 1.0             ## hauteur des épaules et des hanches
var _tall: Array[float] = [] ## longueur des pattes [avant, arrière]
var _stance: Array[Vector3] = [] ## où chaque pied se pose, au repos
var _low_neck := -0.5        ## pour mettre le museau au sol : encolure, avant baissé (rad), allonge (part)
var _low_drop := 0.0
var _low_longer := 0.0
var _attack_style := "bite"
var _rng := RandomNumberGenerator.new()
var _side := 1.0             ## flanc sur lequel elle tombe
var _fall := 1.0             ## durée de sa chute, 1 pour un milieu à un mètre du sol

var _beats: Array[float] = [0.25, 0.75, 0.0, 0.5]
var _now := {}               ## l'allure du moment, fondue de l'une à l'autre
var _shift := 0.0            ## temps restant de ce fondu
var _clock := 0.0
var _turn := 0.0
var _gone := Vector3.ZERO    ## chemin du corps pendant cette image, et tour (rad)
var _spun := 0.0
var _slope := Vector3.ZERO
var _going := false
var _stir := 0.0             ## part des mouvements de la marche, fondue
var _duty := 0.6             ## part du tour que chaque pied passe au sol
var _spot: Array[Vector3] = [] ## place de chaque pied, y : au-dessus du sol
var _from: Array[Vector3] = [] ## d'où il s'est levé
var _air: Array[float] = [-1.0, -1.0, -1.0, -1.0] ## en marche : temps du tour où il s'est levé ; à l'arrêt : part du pas ; -1 posé
var _load: Array[float] = [1.0, 1.0, 1.0, 1.0] ## 1 : il porte ; juste avant de se poser, le corps descend déjà vers lui
var _loose: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var _sag: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO] ## de combien épaules et hanches descendent, et à quelle vitesse
var _heave := 0.0            ## vitesse des hanches vers le haut (parts de la patte par seconde)
var _hips := 0.0
var _puff := 0.0             ## essoufflement, 0 à 1
var _breath := 0.0

var _act := "rest"
var _act_time := 0.0
var _act_long := 2.0
var _alert := 0.0
var _gaze := Vector2.ZERO    ## où elle regarde (lacet, tangage), jusqu'à _gaze_left
var _gaze_left := 0.0
var _low := Vector2.ZERO     ## ressorts (spring.gd) : valeur, vitesse
var _sit := Vector2.ZERO
var _stand := Vector2.ZERO
var _cock := Vector2.ZERO
var _drop := Vector2.ZERO
var _surge := Vector2.ZERO
var _neck_up := Vector2.ZERO
var _neck_side := Vector2.ZERO
var _face := Vector2.ZERO
var _ear := Vector2.ZERO
var _tail_up := Vector2.ZERO
var _tail_side := Vector2.ZERO
var _tip_up := Vector2.ZERO
var _tip_side := Vector2.ZERO

var _attack := -1.0
var _paw := 1                ## la patte avant de la prochaine frappe
var _flinch := -1.0
var _flinch_side := 1.0
var _slide := 0.0
var _left_at := Vector3.ZERO ## corps à l'instant de sa mort, puis fondu : place, et angles
var _left_turn := Vector3.ZERO


## shape : une entrée de AnimalView.SHAPES ; flex : ses plis ; stance : où tombe chaque patte ; root :
## hauteur de l'épaule ; tall : longueur des pattes [avant, arrière] ; seed_value : pour que toutes
## ne bougent pas ensemble.
func start(kind: String, shape: Dictionary, flex: Flex, stance: Array[Vector3], root: float, tall: Array[float],
		seed_value: float) -> void:
	_how = Manners.of(kind)
	_leg = maxf(float(shape.leg), 0.05)
	_long = shape.long
	_wide = shape.wide
	_fall = sqrt(_leg + float(shape.deep) * 0.5)
	_half = flex.back.y
	_root = root
	_tall = tall
	_stance = stance
	_attack_style = shape.get("attack", "bite")
	_rng.seed = int(seed_value * 7919.0) + 17
	_clock = seed_value * 1.7
	phase = fposmod(seed_value * 0.37, 1.0)
	_side = 1.0 if int(seed_value) % 2 == 0 else -1.0
	pace = _how.paces[-1][1]
	var first: Dictionary = GAITS[pace]
	_beats.assign(first.beats)
	_now = first.duplicate()
	_now.stride = Vector2(first.stride[0], first.stride[1])
	for k in 4:
		_loose[k] = _stray()
		_spot.append(_stance[k] + _loose[k])
		_from.append(_spot[k])
		feet[k] = _spot[k]
	_reach_down(flex)
	_act_time = _rng.randf() * 2.0


## Trouve comment mettre le museau au sol (« down » de ses manières) : elle plie l'encolure ; si cela ne
## suffit pas elle baisse l'avant, puis elle allonge l'encolure.
func _reach_down(flex: Flex) -> void:
	var down: Dictionary = _how.down
	var face: Vector3 = Basis(Vector3.RIGHT, float(down.face)) * (flex.muzzle - flex.nape)
	var gap := float(down.off) * _leg - flex.neck.y - flex.pivot.y - face.y # où la nuque doit arriver
	var most := sin(float(down.neck))
	var arm := flex.nape - flex.pivot
	_low_drop = clampf((most * arm.length() - gap) / (_half * 2.0), 0.0, float(down.bow))
	gap += _low_drop * _half * 2.0
	_low_longer = clampf(gap / (most * arm.length()) - 1.0, 0.0, float(down.longer))
	arm = flex.nape * (1.0 + _low_longer) - flex.pivot
	_low_neck = asin(clampf(gap / arm.length(), most, 1.0)) - atan2(arm.y, -arm.z)


func attack() -> void:
	_attack = 0.0
	_alert = ALERT
	_paw = 1 - _paw


func flinch() -> void:
	_flinch = 0.0
	_alert = ALERT
	_flinch_side = -_flinch_side
	_neck_up.y += float(FLINCH.neck)
	_tail_up.y -= float(FLINCH.tail)
	_tail_side.y += float(FLINCH.tail) * _flinch_side


func die() -> void:
	dead = 0.0
	_attack = -1.0
	_flinch = -1.0
	_slide = minf(gait * float(DEATH.slide[0]), float(DEATH.slide[1]))
	# Désormais, tout se compte le long de la pente ; la mort part de la pose du moment.
	_left_at = body_at - Vector3(0, _slope.z, 0)
	_left_turn = body_turn - Vector3(_lean(), 0, _bank())
	_neck_up.x = neck.x # l'encolure aussi, même le museau au sol
	_neck_side.x = neck.y
	var flat := bed(1.0).inverse()
	for k in 4:
		_spot[k] = flat * feet[k]


## Vrai tant que la mort bouge encore.
func falling() -> bool:
	return dead >= 0.0 and dead < (float(DEATH.from) + float(DEATH.roll)) * _fall + 0.7


## Allure sans unité : la même pour un lapin et un cheval qui vont « aussi vite » pour leur taille.
func _hurry(speed: float) -> float:
	return speed / sqrt(GRAVITY * _leg)


## Mètres parcourus pendant un tour de pattes à cette vitesse.
func stride(speed: float) -> float:
	return _leg * (float(_now.stride.x) + float(_now.stride.y) * _hurry(speed))


## Au plus, le temps qu'un pied passe en l'air (s) et son chemin au sol (m), plus court sur une côte.
func _swing() -> float:
	return float(_now.swing) * sqrt(_leg)


func _reach() -> float:
	return float(_now.reach) * _leg * (1.0 - float(SLOPE.short) * absf(_slope.y))


## Part d'un tour qu'un pied passe au sol : davantage quand elle va lentement, mais la patte ne porte pas plus loin.
func _held(length: float, turns: float) -> float:
	return clampf(maxf(float(_now.duty), 1.0 - _swing() * turns), float(FOOT.touch), maxf(_reach() / length, float(FOOT.touch)))


## gone : chemin fait depuis la dernière fois, dans son repère (m) ; turn : rad/s, + vers la gauche.
func advance(delta: float, gone: Vector3, turn: float) -> void:
	if delta <= 0.0:
		return
	_clock += delta
	_gone = gone
	_spun = turn * delta
	if dead >= 0.0:
		dead += delta
		_die(delta)
		return
	var was := gait
	gait = move_toward(gait, Vector2(gone.x, gone.z).length() / delta, delta * PICKUP)
	_turn = lerpf(_turn, clampf(turn, -float(TURN.most), float(TURN.most)), _share(TURN.smooth, delta))
	_slope = _slope.lerp(ground.clamp(-Vector3.ONE * float(SLOPE.most), Vector3.ONE * float(SLOPE.most)), _share(SLOPE.smooth, delta))
	moving = clampf(gait / 0.6, 0.0, 1.0)
	_alert = maxf(_alert - delta, 0.0)
	_choose_pace(delta)
	_choose_act(delta)
	_walk(delta)
	var blow := _strike(delta)
	_move_trunk(delta, (gait - was) / delta, blow)
	_carry_head(delta, blow)
	_carry_tail(delta)
	_wince(delta)
	_place_feet(blow)


func _share(rate: float, delta: float) -> float:
	return 1.0 - exp(-delta * rate)


# --- Allures et pieds ---------------------------------------------------------

## D'une allure à l'autre, chaque patte glisse vers son nouveau temps.
func _choose_pace(delta: float) -> void:
	var was := pace
	for step: Array in _how.paces:
		if gait >= float(step[0]) * (0.9 if step[1] == pace else 1.0):
			pace = step[1]
			break
	if pace != was:
		_shift = SHIFT.seconds
	if _shift <= 0.0:
		return
	_shift -= delta
	var to: Dictionary = GAITS[pace]
	var share := _share(SHIFT.rate, delta) if _shift > 0.0 else 1.0
	for k in 4:
		_beats[k] = fposmod(_beats[k] + wrapf(float(to.beats[k]) - _beats[k], -0.5, 0.5) * share, 1.0)
	for key: String in _now:
		if key == "stride":
			_now.stride = (_now.stride as Vector2).lerp(Vector2(to.stride[0], to.stride[1]), share)
		elif key != "beats":
			_now[key] = lerpf(_now[key], to[key], share)


## Vitesse du sol sous ce point, vue de la bête (m/s) : elle avance et tourne au-dessus de lui.
func _drift(at: Vector3) -> Vector3:
	return Vector3(-_turn * at.z, 0, gait + _turn * at.x)


## De combien le sol a vraiment bougé sous un pied posé là (m).
func _slip(at: Vector3) -> Vector3:
	return Vector3(-_spun * at.z - _gone.x, 0, _spun * at.x - _gone.z)


func _walk(delta: float) -> void:
	var drive := maxf(gait, absf(_turn) * _half)
	var going := maxf(gait, absf(_turn) * _half * float(TURN.early)) > float(GOING[1] if _going else GOING[0]) * sqrt(_leg)
	_stir = lerpf(_stir, clampf(drive / 0.8, 0.0, 1.0) if going else 0.0, _share(11.0, delta))
	if going != _going: # les pieds en l'air repartent d'où ils sont
		_going = going
		for k in 4:
			_from[k] = _spot[k]
			if _air[k] >= 0.0:
				_air[k] = 0.0
	if going:
		_go(delta, drive)
	else:
		_stay(delta)


## Tangage que la pente donne au corps (+ : avant levé).
func _lean() -> float:
	return -atan(_slope.y) * float(SLOPE.pitch)


## Roulis que lui donne une pente en travers (+ : flanc droit levé).
func _bank() -> float:
	return atan(_slope.x) * float(SLOPE.roll)


## Où ce pied se pose à l'arrêt : sous son épaule, que la pente rapproche du milieu du corps.
func _home(k: int) -> Vector3:
	return _stance[k] * Vector3(1, 1, cos(_lean()))


## Longueur d'un tour de pattes à cette allure : plus court en pente, à petite vitesse, et quand elle tourne
## sur place.
func _step(drive: float) -> float:
	var fly := _swing() * drive # chemin fait pendant qu'un pied est en l'air
	var length := minf(stride(drive) * (1.0 - float(SLOPE.short) * absf(_slope.y)), _reach() + fly)
	var aside := absf(_turn) * _half / drive # part du chemin qui va de côté
	var apart := 2.0 * minf(absf(_stance[0].x), absf(_stance[2].x))
	var short := float(TURN.cross) * apart / maxf(aside, 0.001)
	return minf(length, maxf(minf(short / float(_now.duty), short + fly), drive * sqrt(_leg) / float(TURN.quick)))


## En marche : au sol, le pied reste où il s'est posé ; en l'air, il va où il se posera.
func _go(delta: float, drive: float) -> void:
	var length := _step(drive)
	var turns := drive / length
	phase = fposmod(phase + delta * turns, 1.0)
	_duty = _held(length, turns)
	var duty := _duty
	var fast := clampf(_hurry(drive) / 2.5, 0.0, 1.0)
	for k in 4:
		var home := _home(k)
		var drift := _drift(home)
		var stay := duty / turns
		var aim := home - drift * stay * (0.5 + float(FOOT.bias))
		var at := fposmod(phase - _beats[k], 1.0)
		if at < duty:
			var spot := aim + drift * (at / turns)
			var lost := float(FOOT.lost) * _leg
			var near := lost
			if _air[k] < 0.0:
				_spot[k] += _slip(_spot[k])
			else: # il devrait déjà être posé
				near = 0.10 * _leg + ((aim - _from[k]).length() * turns / (1.0 - duty) * 2.5 + drift.length() * 1.5) * delta
			var far := _spot[k].distance_to(spot)
			if far > near: # pris de court par un départ, un arrêt ou un changement d'allure : il se hâte
				if _air[k] < 0.0:
					_from[k] = _spot[k]
				_air[k] = 1.0 # si son temps d'envol arrive avant, il part d'où il est
				var up := minf(far * float(FOOT.haste[1]), float(_now.lift) * _leg)
				_spot[k] = _spot[k].lerp(spot + Vector3(0, up, 0), _share(FOOT.haste[0], delta))
				_load[k] = clampf(1.0 - far / lost, 0.0, 1.0)
				continue
			if _air[k] >= 0.0:
				_air[k] = -1.0
				_spot[k] = spot
			_load[k] = 1.0
			_spot[k].y = 0.0
			toes[k] = float(FOOT.toe[0]) * smoothstep(0.55, 1.0, at / duty) * fast
			continue
		var t := (at - duty) / (1.0 - duty)
		if _air[k] < 0.0 or t < _air[k]:
			var since := minf(t * (1.0 - duty) / turns, delta) # il s'est levé entre deux images : jusque-là, il portait
			if _air[k] < 0.0:
				_spot[k] += _slip(_spot[k]) * (1.0 - since / delta)
			_air[k] = maxf(t - since * turns / (1.0 - duty), 0.0)
			_from[k] = _spot[k]
		var s := clampf((t - _air[k]) / maxf(1.0 - _air[k], 0.05), 0.0, 1.0)
		var along := drift * ((1.0 - duty) / turns) * float(FOOT.follow)
		_load[k] = smoothstep(float(TRUNK.ready), 1.0, s)
		_spot[k] = Limbs.swing(_from[k], aim, along, s)
		_spot[k].y = lerpf(_from[k].y, 0.0, smoothstep(0.0, 1.0, s)) + float(_now.lift) * _leg * sin(PI * pow(s, 0.8))
		toes[k] = lerpf(float(FOOT.toe[0]) * fast * (1.0 - s), lerpf(0.5, 1.0, fast) * float(FOOT.toe[1]), sin(PI * minf(s * 1.25, 1.0)))


## À l'arrêt : les pieds restent plantés ; celui qui n'est plus à sa place fait un petit pas.
func _stay(delta: float) -> void:
	for k in 4:
		var want := _home(k) + _loose[k] + _act_step(k)
		if _air[k] < 0.0:
			_spot[k] += _slip(_spot[k])
			_spot[k].y = 0.0
			toes[k] = move_toward(toes[k], 0.0, delta * 6.0)
			var off := Vector2(_spot[k].x - want.x, _spot[k].z - want.z).length()
			if off > float(RESTEP.off) * _leg and _may_step(k):
				_loose[k] = _stray()
				_air[k] = 0.0
				_from[k] = _spot[k]
			continue
		_air[k] = minf(_air[k] + delta / (float(RESTEP.seconds) * sqrt(maxf(_leg, 0.15) / 0.6)), 1.0)
		var s := _air[k]
		_load[k] = smoothstep(float(TRUNK.ready), 1.0, s)
		_spot[k] = _from[k].lerp(want, smoothstep(0.0, 1.0, s))
		_spot[k].y = _from[k].y * (1.0 - smoothstep(0.0, 1.0, s)) + float(RESTEP.lift) * _leg * sin(PI * s)
		toes[k] = -0.5 * sin(PI * s)
		if s >= 1.0:
			_air[k] = -1.0
			_spot[k] = want


## Trois pieds portent toujours, ou deux en diagonale quand l'autre pas finit.
func _may_step(k: int) -> bool:
	for j in 4:
		if j != k and _air[j] >= 0.0 and (j != 3 - k or _air[j] < 0.4):
			return false
	return true


func _stray() -> Vector3:
	return Vector3(_rng.randf_range(-1.0, 1.0) * float(RESTEP.loose[0]), 0,
			_rng.randf_range(-1.0, 1.0) * float(RESTEP.loose[1])) * _leg


# --- À l'arrêt ----------------------------------------------------------------

func _choose_act(delta: float) -> void:
	_act_time += delta
	if _going or _alert > 0.0:
		_act = "guard" if not _going else "rest"
		_act_long = 0.4
		_act_time = 0.0
	elif _act_time >= _act_long:
		_next_act()
	var act: Dictionary = Manners.ACTS[_act]
	var rate := 10.0 if _going else 5.0 if _alert > 0.0 else 3.2
	_low = Spring.pull(_low, float(act.get("low", 0.0)), rate, 0.0, delta)
	_sit = Spring.pull(_sit, float(act.get("sit", 0.0)), rate, 0.0, delta)
	_stand = Spring.pull(_stand, float(act.get("stand", 0.0)), rate * 1.4, 0.0, delta)
	_cock = Spring.pull(_cock, float(act.get("cock", 0.0)), rate, 0.0, delta)
	_drop = Spring.pull(_drop, float(act.get("drop", 0.0)), rate, 0.0, delta)
	_gaze_left -= delta
	if _gaze_left <= 0.0:
		var scan: Array = act.get("scan", [0.0, 1.0, 1.0])
		_gaze_left = _rng.randf_range(scan[1], scan[2])
		_gaze = Vector2(_rng.randf_range(-1.0, 1.0), _rng.randf_range(-0.15, 0.25)) * float(scan[0])


func _next_act() -> void:
	var acts: Dictionary = _how.acts
	var all := 0.0
	for name: String in acts:
		all += float(acts[name]) if name != _act else 0.0
	var pick := _rng.randf() * all
	for name: String in acts:
		if name == _act:
			continue
		pick -= float(acts[name])
		if pick <= 0.0:
			_act = name
			break
	_act_time = 0.0
	_act_long = _rng.randf_range(Manners.ACTS[_act].seconds[0], Manners.ACTS[_act].seconds[1])
	_gaze_left = 0.0


## Un geste périodique de l'occupation [ampleur, fois par seconde], 0 sans elle.
func _wave(key: String) -> float:
	var beat: Array = Manners.ACTS[_act].get(key, [])
	return 0.0 if beat.is_empty() or _going else float(beat[0]) * sin(_act_time * float(beat[1]) * TAU)


## Où l'occupation déplace l'appui d'une patte.
func _act_step(k: int) -> Vector3:
	var act: Dictionary = Manners.ACTS[_act]
	if k >= 2:
		return Vector3(0, 0, -float(SIT.under) * _leg * _sit.x)
	var step: float = act.get("step", 0.0)
	return Vector3(0, 0, (-step if (k == 0) == (_side > 0.0) else step * 0.35) * _leg)


## S'ébrouer : le va-et-vient du moment, 0 sinon.
func _rattle() -> float:
	if not Manners.ACTS[_act].has("shake") or _going:
		return 0.0
	return sin(PI * clampf(_act_time / _act_long, 0.0, 1.0)) * sin(_act_time * TAU * float(SHAKE.rate) / sqrt(_leg))


# --- Corps --------------------------------------------------------------------

## Épaules et hanches montent et basculent chacune sur leurs pattes ; le corps va de l'une à
## l'autre, et ce qui les distingue plie et tord le dos.
func _move_trunk(delta: float, push: float, blow: Dictionary) -> void:
	var duty := _duty
	var paired := clampf(float(_now.beat) - 1.0, 0.0, 1.0) # 1 : les pattes alternent ; 0 : elles vont par deux
	var fast := clampf(_hurry(gait) / 2.0, 0.0, 1.0)
	var height: Array[float] = [0.0, 0.0]
	var tilt: Array[float] = [0.0, 0.0]
	var yaw: Array[float] = [0.0, 0.0]
	for g in 2:
		var left := _beats[g * 2]
		var right := _beats[g * 2 + 1]
		var both := left + wrapf(right - left, -0.5, 0.5) * 0.5 + duty * 0.5
		height[g] = float(_now.rise) * (paired * cos(TAU * 2.0 * (phase - left - duty * 0.5)) + (1.0 - paired) * cos(TAU * (phase - both)))
		tilt[g] = float(_now.tilt) * paired * cos(TAU * (phase - right - duty * 0.5))
		yaw[g] = -float(_now.yaw) * paired * cos(TAU * (phase - left))
	var top := phase - _beats[2] + 0.055 # en l'air, pattes ramassées
	var hop := float(_now.hop) * cos(TAU * top) + float(_now.hops) * cos(TAU * 2.0 * top)
	var round_back := float(_now.flex) * float(_how.flex) * cos(TAU * top) * _stir * lerpf(0.5, 1.0, fast) + float(blow.flex)
	_puff = move_toward(_puff, fast if gait > 3.0 else 0.0, delta / float(BREATH.catch))
	_breath += delta * float(_how.breath) * lerpf(1.0, float(BREATH.pant), _puff)
	var breath := sin(_breath * TAU)
	var base := -float(TRUNK.crouch) * fast * _stir + (hop * _stir + float(BREATH.rise) * breath * (1.0 - _stir))
	_surge = Spring.pull(_surge, clampf(push * float(TRUNK.surge), -float(TRUNK.surge_most), float(TRUNK.surge_most)), 10.0, 0.25, delta)
	var lift: float = float(_how.get("stand", 0.0)) * _stand.x
	for g in 2:
		height[g] = (base + height[g] * _stir + float(blow.rear if g == 1 else blow.front)) * _leg
	height[0] -= (_low_drop * _low.x + _drop.x) * _half * 2.0
	height[1] -= (_root - float(SIT.hips) * _leg) * _sit.x + 0.02 * _leg * _cock.x
	var pitch := asin(clampf((height[0] - height[1]) / (2.0 * _half), -0.8, 0.8)) + _surge.x + lift
	var ahead := float(blow.lunge) * _long
	# Une patte posée ne s'allonge pas : le corps descend sur elle, puis se relève en douceur. En pente, son
	# épaule (along, up, vue du milieu du corps) a suivi le corps, et son pied est plus haut ou plus bas.
	var lean := _lean()
	var arch := round_back * _half * 0.5
	for g in 2:
		var over := 0.0
		if lift < 0.1 or g == 1:
			var y := _root + height[g] + (_surge.x * _half * (1.0 if g == 0 else -1.0)) - arch
			for k: int in [g * 2, g * 2 + 1]:
				if _load[k] > 0.0:
					var along := _stance[k].z * cos(lean)
					var up := -_stance[k].z * sin(lean) - _slope.x * _spot[k].x - _slope.y * _spot[k].z
					var flat := Vector2(_spot[k].x - _stance[k].x, _spot[k].z - along + ahead).length_squared()
					var most := _tall[g] * float(TRUNK.margin)
					var short := y + up - sqrt(maxf(most * most - flat, most * most * 0.16))
					over = maxf(over, minf(short, float(TRUNK.most) * _leg) * _load[k])
		_sag[g] = Spring.pull(_sag[g], over, TRUNK.sag[0] if over > _sag[g].x else TRUNK.sag[1], 0.0, delta)
		height[g] -= _sag[g].x
	pitch += (_sag[1].x - _sag[0].x) / (2.0 * _half)
	var hips := height[1] / _leg
	_heave = lerpf(_heave, (hips - _hips) / delta, _share(20.0, delta))
	_hips = hips
	var bank := clampf(_turn * float(TURN.roll) * minf(_hurry(gait), 2.0), -float(TURN.roll_most), float(TURN.roll_most))
	var curl := clampf(_turn * 0.22, -1.0, 1.0) * float(_how.bend)
	var rattle := _rattle()
	var shift := sin(_clock * 0.5) * (1.0 - _stir)
	body_at = Vector3(float(TRUNK.sway) * _leg * (cos(TAU * (phase - _beats[3] - duty * 0.5)) * paired * _stir + shift * 0.8),
			(height[0] + height[1]) * 0.5 + arch + _slope.z, _half * (1.0 - cos(pitch)) * (_stand.x - _sit.x) - ahead)
	body_turn = Vector3(pitch + lean, (yaw[0] + yaw[1]) * 0.5 * _stir,
			(tilt[0] + tilt[1]) * 0.5 * _stir + bank + _bank() + shift * 0.012 + rattle * float(SHAKE.turn[2])
			+ 0.05 * _cock.x * _side)
	spine = Vector4(round_back, (yaw[0] - yaw[1]) * 0.5 * _stir + curl, (tilt[1] - tilt[0]) * 0.5 * _stir
			+ float(blow.twist) + rattle * float(SHAKE.turn[1]) + 0.04 * _cock.x * _side,
			float(BREATH.swell) * breath * lerpf(1.0, 1.5, _puff))


# --- Tête, queue, oreilles ----------------------------------------------------

func _carry_head(delta: float, blow: Dictionary) -> void:
	var act: Dictionary = Manners.ACTS[_act]
	var rank: int = Manners.RANK[pace] if _going else 0
	var quick: float = _how.quick
	var wary := 1.0 if _alert > 0.0 and not _going else 0.0
	_neck_up = Spring.pull(_neck_up, float(_how.neck[rank]) + (float(act.get("neck", 0.0)) if not _going else 0.0)
			+ (_gaze.y if not _going else 0.0), quick, 0.15, delta)
	var look := clampf(_turn * float(TURN.head), -float(TURN.head_most), float(TURN.head_most))
	_neck_side = Spring.pull(_neck_side, look + ((_gaze.x + _wave("sweep")) if not _going else 0.0), quick, 0.15, delta)
	_face = Spring.pull(_face, float(act.get("face", 0.0)) if not _going else 0.0, quick, 0.1, delta)
	_ear = Spring.pull(_ear, maxf(float(_how.ears[rank]), float(act.get("ears", 0.0)) if not _going else 0.0) + 0.3 * wary,
			14.0, 0.35, delta)
	var low := clampf(_low.x, 0.0, 1.1)
	var beat := float(_now.nod) * _stir * cos(TAU * 2.0 * (phase - _beats[0] - _duty * 0.5))
	var body := body_turn.x - spine.x # l'avant du dos porte l'encolure
	var up := lerpf(_neck_up.x, _low_neck, low) + beat + float(blow.neck) - body * float(STEADY)
	var world := lerpf((1.0 - float(_how.level)) * (up + body), float(_how.down.face), low) + _face.x + float(blow.face) + _wave("nibble") * low
	var rattle := _rattle()
	neck = Vector3(up, _neck_side.x * 0.65 - body_turn.y - spine.y * 0.5, -body_turn.z * 0.5 + rattle * 0.15)
	nod = Vector3(world - up - body, _neck_side.x * 0.35 + float(blow.side) + float(blow.worry),
			-body_turn.z * 0.3 + rattle * float(SHAKE.turn[0]) + float(blow.side) * 0.6)
	longer = _low_longer * low + 0.10 * maxf(float(blow.reach), 0.0)
	ears = _ear.x + absf(rattle) * 0.4


func _carry_tail(delta: float) -> void:
	var rank: int = Manners.RANK[pace] if _going else 0
	var scut: Array = _how.scut
	var act: Dictionary = Manners.ACTS[_act]
	var flick: Array = act.get("tail", [0.0, 0.0, 1.0]) if not _going else [0.0, 0.0, 1.0]
	var wide: float = float(flick[1]) * sin(_act_time * float(flick[2]) * TAU) + _rattle() * 0.5
	_tail_up = Spring.pull(_tail_up, float(_how.tail[rank]) + float(flick[0]) + float(SIT.tail) * _sit.x
			- _heave * float(TAIL.heave) + (0.25 if _alert > 0.0 else 0.0), scut[0], scut[1], delta)
	_tail_side = Spring.pull(_tail_side, wide + float(_how.sway) * _stir * sin(TAU * (phase - 0.1))
			- _turn * float(TAIL.turn), scut[0], scut[1], delta)
	_tip_up = Spring.pull(_tip_up, _tail_up.x * float(TAIL.follow) - _tail_up.y * float(TAIL.drag), float(scut[0]) * 1.6, 0.3, delta)
	_tip_side = Spring.pull(_tip_side, _tail_side.x * float(TAIL.follow) - _tail_side.y * float(TAIL.drag), float(scut[0]) * 1.6, 0.3, delta)
	tail = Vector4(_tail_up.x, _tail_side.x, _tip_up.x, _tip_side.x)


# --- Gestes -------------------------------------------------------------------

## Ce que l'attaque ajoute en ce moment : élan ramassé, détente vers l'avant, retour.
func _strike(delta: float) -> Dictionary:
	if _attack < 0.0:
		return CALM
	_attack += delta
	var how: Dictionary = ATTACKS.get(_attack_style, ATTACKS.bite)
	var k := _attack / float(how.seconds)
	if k >= 1.0:
		_attack = -1.0
		return CALM
	var out := CALM.duplicate()
	var hit: float = how.hit
	var load := sin(clampf(k / hit, 0.0, 1.0) * PI) * (1.0 - smoothstep(hit * 0.6, hit, k))
	var blow := smoothstep(hit * 0.5, hit, k) * (1.0 - smoothstep(hit + 0.12, 1.0, k))
	var side := 1.0 if _paw == 0 else -1.0
	for key: String in ["lunge", "front", "rear", "neck", "face", "flex", "side", "twist"]:
		if how.has(key):
			out[key] = (float(how[key][0]) * load + float(how[key][1]) * blow) * (side if key in ["side", "twist"] else 1.0)
	out.reach = blow
	out.hop = float(how.get("hop", 0.0)) * sin(PI * smoothstep(hit * 0.35, hit + 0.12, k))
	if how.get("paw", false):
		out.paw = clampf(k / (hit + 0.15), 0.0, 1.0)
	if how.has("worry") and k > hit:
		out.worry = float(how.worry) * sin((k - hit) / (1.0 - hit) * TAU * 1.5) * (1.0 - smoothstep(hit, 1.0, k))
	return out


## Coup reçu : elle plie et se tord ; la tête et la queue partent sur leur élan (flinch()).
func _wince(delta: float) -> void:
	if _flinch < 0.0:
		return
	_flinch += delta
	var k := _flinch / float(FLINCH.seconds)
	if k >= 1.0:
		_flinch = -1.0
		return
	var s := sin(sqrt(k) * PI)
	body_at += Vector3(0.04 * _wide * _flinch_side * s, -float(FLINCH.dip) * _leg * s, float(FLINCH.back) * _long * s)
	spine.y += float(FLINCH.curl) * _flinch_side * s
	ears += 0.6 * s


## Les pieds dans le repère de la bête, avec le relief et ce que les gestes en font.
func _place_feet(blow: Dictionary) -> void:
	for k in 4:
		feet[k] = _spot[k]
	if blow.hop > 0.0: # les pattes avant bondissent avec le corps, l'une un peu avant l'autre
		for k in 2:
			var up: float = blow.hop * (1.0 if k == _paw else 0.7)
			feet[k] += Vector3(0, up * _leg, -maxf(float(blow.lunge), 0.0) * _long * 0.8)
			toes[k] = -0.8 * up / 0.22
	if blow.paw >= 0.0: # la patte monte haut et s'abat devant ; l'autre quitte à peine le sol
		var t: float = blow.paw
		var up := sin(PI * pow(t, 0.75))
		var in_x := 0.35 * _wide * (1.0 if _paw == 0 else -1.0)
		feet[_paw] += Vector3(in_x * smoothstep(0.45, 1.0, t), 1.05 * _leg * up, -0.30 * _long * smoothstep(0.25, 0.9, t))
		feet[1 - _paw] += Vector3(0, 0.45 * _leg * up, -0.10 * _long * up)
		toes[_paw] = -1.0 * up
		toes[1 - _paw] = -0.7 * up
	if Manners.ACTS[_act].has("paw") and not _going:
		_scrape()
	if _cock.x > 0.01: # une patte arrière au repos, posée sur la pince
		var k := 2 if _side > 0.0 else 3
		feet[k] += Vector3(0, 0.045, -0.05) * _leg * _cock.x
		toes[k] = lerpf(toes[k], -0.55, _cock.x)
	if _stand.x > 0.01:
		for k in 2:
			var root := _body_point(Vector3(_stance[k].x, _root, _stance[k].z))
			var hang := root + Vector3(0, -float(STAND.hang[0]), -float(STAND.hang[1])) * _leg
			feet[k] = feet[k].lerp(hang, clampf(_stand.x * 1.3, 0.0, 1.0))
			toes[k] = lerpf(toes[k], -1.0, _stand.x)
	for k in 4:
		feet[k].y += _slope.x * feet[k].x + _slope.y * feet[k].z + _slope.z


## Gratte le sol : la patte avance en l'air, se pose et racle vers l'arrière.
func _scrape() -> void:
	var k := 0 if _side > 0.0 else 1
	var share := smoothstep(0.0, 0.3, _act_time) * (1.0 - smoothstep(_act_long - 0.3, _act_long, _act_time))
	share *= 1.0 - absf(_slope.y) / float(SLOPE.most) # en pente, il lui faut tous ses appuis
	var t := fposmod(_act_time / float(PAW.seconds), 1.0)
	var far := -float(PAW.far) * smoothstep(0.05, 0.45, t) + (float(PAW.far) + float(PAW.back)) * smoothstep(0.52, 0.90, t) \
			- float(PAW.back) * smoothstep(0.90, 1.0, t)
	var up := float(PAW.lift) * sin(PI * clampf(t / 0.52, 0.0, 1.0))
	feet[k] += Vector3(0, up, far) * _leg * share
	toes[k] = -1.1 * up / float(PAW.lift) * share


## Où va un point du corps au repos (sans le pli du dos), avec sa place et ses angles du moment.
func _body_point(p: Vector3) -> Vector3:
	var middle := Vector3(0, _root, 0)
	return Basis.from_euler(body_turn) * (p - middle) + middle + body_at


## La mort : l'avant lâche d'abord, puis l'arrière, et elle roule sur le flanc ; tête et queue suivent
## avec leur poids. animal_view.gd couche le corps et relâche les pattes (death_roll).
func _die(delta: float) -> void:
	var fall := float(DEATH.buckle) * _fall
	var front := smoothstep(0.0, fall * (1.0 - float(DEATH.lag)), dead)
	var rear := smoothstep(fall * float(DEATH.lag), fall, dead)
	var roll := death_roll()
	var most := float(DEATH.belly) * _leg
	var down := [most * front * front, most * rear * rear]
	var after := dead - (float(DEATH.from) + float(DEATH.roll)) * _fall # après le choc au sol, un petit rebond qui s'éteint
	var bounce := float(DEATH.bounce) * exp(-after * 9.0) * sin(after * 16.0) if after > 0.0 else 0.0
	var left := 1.0 - smoothstep(0.0, fall, dead)
	body_at = _left_at * left + Vector3(0, -(down[0] + down[1]) * 0.5, -_slide * smoothstep(0.0, fall + 0.2, dead))
	body_turn = _left_turn * left + Vector3((down[1] - down[0]) / (2.0 * _half) * (1.0 - roll), 0, -absf(bounce) * _side)
	spine = Vector4(lerpf(spine.x, 0.10, _share(8.0, delta)), lerpf(spine.y, 0.10 * _side, _share(8.0, delta)), 0.0, 0.0)
	var limp: Vector3 = DEATH.neck
	_neck_up = Spring.pull(_neck_up, limp.x, 9.0, 0.45, delta)
	_neck_side = Spring.pull(_neck_side, limp.y * _side * roll, 8.0, 0.45, delta)
	_face = Spring.pull(_face, float(DEATH.face), 8.0, 0.4, delta)
	neck = Vector3(_neck_up.x, _neck_side.x, 0)
	nod = nod.lerp(Vector3(_face.x, _neck_side.x * 0.6, 0), _share(9.0, delta))
	longer = move_toward(longer, 0.0, delta)
	_tail_up = Spring.pull(_tail_up, (DEATH.tail as Vector2).x, 6.0, 0.4, delta)
	_tail_side = Spring.pull(_tail_side, (DEATH.tail as Vector2).y * _side * roll, 6.0, 0.4, delta)
	tail = Vector4(_tail_up.x, _tail_side.x, _tail_up.x * 0.3, _tail_side.x * 0.8)
	ears = lerpf(ears, 0.3, _share(6.0, delta))
	var slope := bed(1.0)
	for k in 4:
		toes[k] = lerpf(toes[k], -0.6, _share(8.0, delta) * roll)
		_spot[k].y = lerpf(_spot[k].y, 0.0, front if k < 2 else rear)
		feet[k] = slope * _spot[k]


## La pente où elle meurt : ce qui était à plat s'y couche. share : 0, le corps la suit comme debout ; 1, tout à fait.
func bed(share: float) -> Transform3D:
	var lean := Vector2(tan(atan(_slope.x) * lerpf(float(SLOPE.roll), 1.0, share)), tan(atan(_slope.y) * lerpf(float(SLOPE.pitch), 1.0, share)))
	return Transform3D(Basis(Quaternion(Vector3.UP, Vector3(-lean.x, 1.0, -lean.y).normalized())), Vector3(0, _slope.z, 0))


## Part du roulis de la mort déjà faite (0 à 1) : elle s'abat de plus en plus vite.
func death_roll() -> float:
	var t := clampf((dead / _fall - float(DEATH.from)) / float(DEATH.roll), 0.0, 1.0)
	return t * t * (1.6 - 0.6 * t)


## De quel côté elle tombe : 1 à gauche, -1 à droite.
func death_side() -> float:
	return _side
