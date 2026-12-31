extends RefCounted
## Le corps d'un boss entre et pendant ses attaques : pas qui se posent et ne glissent pas, même quand
## il tourne sur place, poids qui passe d'une jambe à l'autre, buste qui contrebalance le bassin, tête
## qui regarde, robe et cape qui traînent, souffle au repos, sursaut quand il est touché, chute à sa
## mort. Aucun nœud : boss_view.gd appelle advance(), boss_posture.gd en tire la pose du corps.
## Apparence seule. Repère du boss : -Z devant, sol à y = 0, mètres. Jambes : 0 droite (+X), 1 gauche.

const Limbs := preload("res://src/view/limbs.gd")
const Spring := preload("res://src/view/spring.gd")

## Une allure par silhouette (SHAPES de boss_view.gd).
## step : longueur d'un pas (part de la jambe) à pleine vitesse ; full : vitesse (m/s) où le
## pas est entier ; wide : écart des pieds (part de l'écart des hanches) ; roll : il se couche
## sur la jambe d'appui (rad) ; sway : et s'y déporte (m) ; yaw : le bassin suit la jambe
## avant (rad) ; lean : penché en marchant (rad) ; arms : balancement des bras (rad) et
## splay : bras écartés du corps (rad) ; lag : les bras suivent en retard (part du tour).
## breath : [souffles par seconde, hauteur (m), bras (rad)] ; shift : poids d'une jambe sur
## l'autre au repos [par seconde, m].
## flinch : [recul du buste (rad), il se tasse (m)] ; lift : hauteur du pied levé (part de la
## jambe) ; bob : le bassin descend à chaque pas posé (part de la jambe) ; elbow : coude plié en plus
## quand le bras part devant. head : la tête [vivacité, mollesse (spring.gd), regard autour de lui
## (rad)] ; drag : étoffe [traîne (m par m/s), vivacité, mollesse].
## death : buckle : secondes pour tomber à genoux (ou fléchir, s'il part en arrière) ; hold : secondes à
## genoux ; fall : secondes de chute ; way : -1 face contre terre, 1 sur le dos ; rest : hauteur du
## bassin couché (m) ; squash : son vêtement s'affaisse (épaisseur finale, 1 = non).
const TROLL := {"step": 0.95, "full": 3.4, "wide": 1.25, "roll": 0.075, "sway": 0.16, "yaw": 0.20,
		"lean": 0.10, "arms": 0.50, "splay": 0.10, "lag": 0.08,
		"breath": [0.33, 0.035, 0.05], "shift": [0.11, 0.10],
		"flinch": [0.20, 0.12], "lift": 0.22, "bob": 0.07, "elbow": 0.55,
		"head": [7.0, 0.35, 0.55], "drag": [0.030, 7.0, 0.45],
		"death": {"buckle": 0.45, "hold": 0.25, "fall": 0.6, "way": -1.0,
				"rest": 0.50, "squash": 1.0}}
const STYLES := {
	"troll": TROLL, "troll_epaves": TROLL, "troll_clochers": TROLL, # les trois trolls marchent pareil
	"sorcerer": {"step": 0.55, "full": 3.0, "wide": 1.0, "roll": 0.03, "sway": 0.04, "yaw": 0.06, # il plie sous ses pierres
			"lean": 0.12, "arms": 0.18, "splay": 0.07, "lag": 0.12,
			"breath": [0.24, 0.018, 0.05], "shift": [0.08, 0.04],
			"flinch": [0.26, 0.06], "lift": 0.12, "bob": 0.05, "elbow": 0.30,
			"head": [4.5, 0.2, 0.40], "drag": [0.075, 5.0, 0.45],
			"death": {"buckle": 0.6, "hold": 0.35, "fall": 0.8, "way": -1.0,
					"rest": 0.30, "squash": 0.85}},
	"raven": {"step": 0.65, "full": 3.0, "wide": 0.9, "roll": 0.045, "sway": 0.05, "yaw": 0.10, # le pas sautillant d'un oiseau
			"lean": 0.14, "arms": 0.26, "splay": 0.16, "lag": 0.16,
			"breath": [0.34, 0.022, 0.07], "shift": [0.15, 0.03],
			"flinch": [0.34, 0.05], "lift": 0.30, "bob": 0.05, "elbow": 0.45,
			"head": [13.0, 0.45, 0.85], "drag": [0.085, 6.0, 0.5],
			"death": {"buckle": 0.4, "hold": 0.1, "fall": 0.75, "way": 1.0,
					"rest": 0.20, "squash": 0.75}},
	"magma": {"step": 0.9, "full": 3.6, "wide": 1.2, "roll": 0.09, "sway": 0.2, "yaw": 0.22,
			"lean": 0.07, "arms": 0.42, "splay": 0.14, "lag": 0.1,
			"breath": [0.24, 0.045, 0.05], "shift": [0.08, 0.10],
			"flinch": [0.20, 0.10], "lift": 0.20, "bob": 0.07, "elbow": 0.50,
			"head": [5.5, 0.3, 0.40], "drag": [0.0, 6.0, 0.3],
			"death": {"buckle": 0.6, "hold": 0.5, "fall": 0.7, "way": -1.0,
					"rest": 0.60, "squash": 0.85}},
	"knight": {"step": 0.80, "full": 3.6, "wide": 1.1, "roll": 0.045, "sway": 0.07, "yaw": 0.12, # la pierre pèse
			"lean": 0.05, "arms": 0.28, "splay": 0.08, "lag": 0.05,
			"breath": [0.16, 0.010, 0.02], "shift": [0.06, 0.04],
			"flinch": [0.12, 0.06], "lift": 0.13, "bob": 0.05, "elbow": 0.35,
			"head": [4.0, 0.1, 0.32], "drag": [0.0, 6.0, 0.3],
			"death": {"buckle": 0.55, "hold": 0.7, "fall": 0.5, "way": -1.0,
					"rest": 0.26, "squash": 1.0}},
	"thorns": {"step": 0.88, "full": 3.6, "wide": 1.1, "roll": 0.035, "sway": 0.06, "yaw": 0.14,
			"lean": 0.08, "arms": 0.34, "splay": 0.10, "lag": 0.10,
			"breath": [0.26, 0.018, 0.04], "shift": [0.09, 0.04],
			"flinch": [0.18, 0.06], "lift": 0.16, "bob": 0.04, "elbow": 0.45,
			"head": [7.0, 0.3, 0.42], "drag": [0.085, 5.5, 0.5],
			"death": {"buckle": 0.7, "hold": 0.9, "fall": 0.7, "way": -1.0,
					"rest": 0.26, "squash": 0.9}},
	"swords": {"step": 0.92, "full": 3.6, "wide": 1.0, "roll": 0.025, "sway": 0.04, "yaw": 0.16, # une armure vide, presque sans poids
			"lean": 0.06, "arms": 0.32, "splay": 0.06, "lag": 0.03,
			"breath": [0.20, 0.022, 0.03], "shift": [0.07, 0.03],
			"flinch": [0.22, 0.04], "lift": 0.15, "bob": 0.02, "elbow": 0.40,
			"head": [10.0, 0.35, 0.50], "drag": [0.10, 6.5, 0.55],
			"death": {"buckle": 0.25, "hold": 0.15, "fall": 0.45, "way": 1.0,
					"rest": 0.24, "squash": 0.7}},
}
const DUTY := 0.6            ## part du tour qu'un pied passe au sol
const PICKUP := 9.0          ## m/s² : la vitesse montrée rejoint la vraie sans à-coup
const SPRINT := 90.0         ## m/s² : … et tout de suite quand il charge
## Parti d'un coup, son corps laisse derrière lui le pied qui porte : le tour de jambes saute alors où ce pied en
## est vraiment (vivacité), sinon il s'accroupirait jusqu'à terre pour garder ce pied au sol.
const CATCH_UP := 40.0
const HURRY := 3.0            ## au plus tant de fois l'allure en plus, sinon le pied en l'air claque vers l'avant
const SET_OFF := 0.2         ## au premier pas, un pied est déjà en l'air depuis cette part du tour : l'autre porte moins longtemps
## Le pied se pose sur le talon et quitte le sol par la pointe (rad) ; in : part de l'appui pour se mettre
## à plat ; from : part de l'appui où le talon se lève ; step : pointe basse d'un petit pas.
const ROLL_OVER := {"heel": 0.15, "toe": -0.52, "in": 0.16, "from": 0.60, "step": -0.32}
const GOING := [0.30, 0.18]  ## m/s : il marche dès cette vitesse, s'arrête sous la seconde
const FOLLOW := 0.3          ## au lever et au poser, le pied suit un instant le sol
const FLINCH_SECONDS := 0.4  ## durée du sursaut
const FLINCH_PEAK := 0.18    ## part du sursaut où il est au plus fort
const FLINCH := {"twist": 0.16, "head": 3.2, "arms": 0.35} ## buste tordu (rad), tête qui claque (rad/s), bras écartés (rad)
## À l'arrêt, un pied mal placé fait un pas : écart (part de la jambe) ou angle (rad) qui le décide, hauteur
## (part de la jambe), durée (s, jambe d'un mètre), et celle d'un pas pendant une attaque. loose :
## écart au hasard d'un appui (part de la jambe), changé toutes les « every » secondes ; out : pointes ouvertes (rad).
const RESTEP := {"off": 0.11, "turned": 0.30, "lift": 0.09, "seconds": 0.34, "busy": 0.20, "loose": 0.07, "every": [3.5, 9.0], "out": 0.14}
## Virages : le corps se couche et la tête regarde où il va (rad par rad/s, au plus).
const TURNING := {"roll": 0.03, "head": 0.30, "head_most": 0.6, "most": 6.0}
## Fente pendant un geste : pour se tasser de « dip », un pied avance et l'autre recule.
const LUNGE_FRONT := 1       ## la jambe qui avance (gauche : il frappe de la droite)
const OVER_FEET := 0.7       ## à l'arrêt, le bassin se tient au-dessus du milieu des pieds (part)
const HIP_TILT := 0.55       ## le bassin penche d'autant du côté de la jambe levée (part du roulis des épaules)
const COUNTER := 1.7         ## en marchant, les épaules tournent d'autant à l'inverse du bassin
const LUNGE := {"ahead": -0.30, "heel": -0.95} ## le bassin avance (part de la fente), le talon arrière se lève (rad)
## Pied levé d'un geste : devant (part de la jambe), poids sur l'autre (part de la hanche), pointe haute (rad), vivacité.
const RAISED := {"ahead": 0.16, "over": 0.80, "tip": 0.18, "quick": 9.0, "down": 30.0}
## En l'air : jambes ramenées, écartées en long (parts de la jambe), pointes basses (rad) ; behind : il plane.
const TUCK := {"lift": 0.34, "apart": 0.24, "tip": -0.65, "quick": 10.0, "behind": 0.62}
const SHOCK := {"dip": 0.20, "lean": -0.10, "head": -0.16, "quick": 13.0, "loose": 0.45} ## contrecoup au sol : tassé (part de la jambe), buste et tête (rad)
const PEAK := 1.75           ## vitesse d'un ressort pour qu'il monte à 1 (fois sa vivacité)
const GAZE := {"hold": [1.0, 3.6], "wide": [0.35, 1.0], "up": 0.18} ## il regarde un point pendant tant de secondes, tourné de tant (part du regard de son allure)
const TRAIL_MOST := 0.34     ## l'étoffe ne traîne pas plus loin (m, à la taille 1)
const BOUNCE := 0.07         ## rebond du corps en touchant le sol, à sa mort (rad)
const SLUMP := {"waist": -0.55, "neck": -0.75, "flop": 0.30} ## mort : à genoux, il plie et sa tête tombe ; au sol, elle retombe (rad)

# Ce que la vue lui dit avant advance().
var busy := false            ## il attaque : il reste campé
var rushing := false         ## il charge : ses jambes suivent sans attendre
var crouch := 0.0            ## ce que son geste le tasse, en fente (m)
var raised := 0.0            ## pied droit levé par le geste (part de la jambe)
var height := 0.0            ## au-dessus du sol (m)
var reaching := false        ## en l'air, il va toucher le sol
var gliding := false         ## en l'air, il plane : jambes derrière

# Ce qu'il répond.
var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## où va chaque pied, à plat
var tips: Array[float] = [0.0, 0.0]                     ## pied sur la pointe (< 0) ou le talon (> 0) (rad)
var aims: Array[float] = [0.0, 0.0]                     ## vers où pointe chaque pied (rad, + vers la gauche)
var planted: Array[bool] = [true, true]                 ## ce pied porte
var sway := 0.0              ## déport du corps (m)
var ahead := 0.0             ## bassin avancé (- devant), pour garder l'équilibre (m)
var rise := 0.0              ## le souffle : épaules levées (m)
var swell := 0.0             ## poitrine gonflée, -1 à 1
var roll := 0.0              ## les épaules, sur la jambe d'appui
var tilt := 0.0              ## le bassin, qui penche à l'inverse
var yaw := 0.0               ## bassin
var counter := 0.0           ## les épaules, par rapport au bassin
var lean := 0.0              ## > 0 : en arrière, comme dans boss_gestures.gd
var twist := 0.0             ## buste tordu par un coup reçu
var head := Vector2.ZERO     ## regard : à gauche (+), en haut (+) (rad)
var dip := 0.0               ## il se tasse (m)
var arms: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## bras droit, bras gauche
var elbows: Array[float] = [0.0, 0.0]                   ## coudes pliés en plus (rad)
var lift: Array[float] = [0.0, 0.0]                     ## hauteur de chaque pied levé (m)
var bob := 0.0               ## le bassin descend quand un pied se pose (m)
var cloth := Vector2.ZERO    ## bas des étoffes : de côté, vers l'arrière (m)
var amount := 0.0            ## 0 arrêté, 1 à pleine allure
var phase := 0.0             ## tour de jambes, 0 à 1
var dead := 0.0              ## secondes depuis sa mort, 0 vivant
var kneel := 0.0             ## mort : 0 debout, 1 à genoux
var fall := 0.0              ## mort : 0 droit, 1 couché
var squash := 1.0            ## mort : épaisseur du corps
var fold := Vector2.ZERO     ## mort : taille et nuque pliées (rad)

var _style: Dictionary
var _leg := 1.0              ## longueur de la jambe (m)
var _hip := 0.2              ## écart d'une hanche à l'axe (m)
var _speed := 0.0
var _clock := 0.0
var _flinch := 0.0
var _hit := 1.0              ## côté du dernier coup reçu
var _flow := Vector3.ZERO    ## vitesse du sol sous lui (m/s)
var _turn := 0.0
var _going := false
var _air: Array[float] = [-1.0, -1.0]   ## en marche : temps du pas où le pied s'est levé ; à l'arrêt : part du pas ; -1 posé
var _from: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _aimed: Array[float] = [0.0, 0.0]
var _loose: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _loose_in := 4.0
var _lunge := 0.0
var _raised := 0.0
var _lead := Vector3.ZERO    ## milieu de ses pieds : le bassin le suit
var _was_high := 0.0
var _weight := Vector2.ZERO  ## ressorts (spring.gd) : valeur, vitesse
var _head_yaw := Vector2.ZERO
var _head_up := Vector2.ZERO
var _hem_x := Vector2.ZERO
var _hem_z := Vector2.ZERO
var _shock_dip := Vector2.ZERO
var _shock_lean := Vector2.ZERO
var _gaze := Vector2.ZERO
var _gaze_in := 1.0
var _rng := RandomNumberGenerator.new()


## figure : clé de STYLES ; leg : longueur de la jambe ; hip : écart d'une hanche (m).
func start(figure: String, leg: float, hip: float, seed_value: float) -> void:
	_style = STYLES[figure]
	_leg = leg
	_hip = hip
	_clock = seed_value
	_rng.seed = int(seed_value * 7919.0) + 5
	for k in 2:
		aims[k] = _home_aim(k)
		feet[k] = _home(k)


func flinch() -> void:
	_flinch = FLINCH_SECONDS
	_hit = -_hit
	_head_up.y += float(FLINCH.head)
	_head_yaw.y += float(FLINCH.head) * 0.8 * _hit


## Son arme ou ses pieds frappent le sol : tout son corps l'encaisse. hard : force, 1 pour un grand coup.
func shock(hard := 1.0) -> void:
	var kick := PEAK * float(SHOCK.quick) * hard
	_shock_dip.y += float(SHOCK.dip) * _leg * kick
	_shock_lean.y += float(SHOCK.lean) * kick
	_head_up.y += float(SHOCK.head) * PEAK * float(_style.head[0]) * hard


func die() -> void:
	if dead <= 0.0:
		dead = 0.0001


## Longueur d'un pas (m) à cette vitesse.
func step(speed: float) -> float:
	return float(_style.step) * _leg * clampf(speed / float(_style.full), 0.35, 1.0)


## gone : chemin fait depuis la dernière fois, dans son repère (m) ; turn : rad/s, + vers la gauche.
func advance(delta: float, gone: Vector3, turn: float) -> void:
	_clock += delta
	if delta <= 0.0:
		return
	if dead > 0.0:
		_die(delta)
		return
	_speed = move_toward(_speed, Vector2(gone.x, gone.z).length() / delta, (SPRINT if rushing else PICKUP) * delta)
	_flow = _flow.lerp(Vector3(-gone.x, 0, -gone.z) / delta, _share(30.0 if rushing else 10.0, delta))
	_turn = lerpf(_turn, clampf(turn, -float(TURNING.most), float(TURNING.most)), _share(9.0, delta))
	amount = clampf(_speed / float(_style.full), 0.0, 1.0)
	_lunge = sqrt(maxf(_leg * _leg - pow(_leg - minf(crouch, _leg * 0.5), 2.0), 0.0))
	_raised = lerpf(_raised, raised, _share(float(RAISED.quick if raised >= _raised else RAISED.down), delta))
	if height > 0.0:
		_float(delta)
	else:
		_place_feet(delta, gone, turn)
	_was_high = height
	_move_trunk(delta)
	_swing_arms()
	_look(delta)
	_wince(delta)
	_trail(delta)


static func _share(rate: float, delta: float) -> float:
	return 1.0 - exp(-delta * rate)


# --- Pieds --------------------------------------------------------------------

func _place_feet(delta: float, gone: Vector3, turn: float) -> void:
	var going := _speed > float(GOING[1 if _going else 0]) and (_going or not busy)
	if going != _going: # le pied en l'air repart d'où il est
		_going = going
		if going: # le pied déjà en l'air, sinon le plus en retard sur sa route, part aussitôt
			var right := (feet[0] - feet[1]).dot(gone) < 0.0 if (_air[0] < 0.0) == (_air[1] < 0.0) else _air[0] >= 0.0
			phase = DUTY + SET_OFF - (0.0 if right else 0.5)
		for k in 2:
			_from[k] = feet[k]
			_aimed[k] = aims[k]
			if _air[k] >= 0.0:
				_air[k] = 0.0
	for k in 2:
		if _air[k] < 0.0: # un pied posé reste où il est, pendant que le corps avance et tourne
			feet[k] += Vector3(-turn * delta * feet[k].z - gone.x, 0, turn * delta * feet[k].x - gone.z)
			aims[k] = wrapf(aims[k] - turn * delta, -PI, PI)
	if _raised > 0.01: # le geste lève le pied droit : l'autre porte tout
		feet[0] = feet[0].lerp(_home(0) + Vector3(0, 0, -float(RAISED.ahead) * _leg), _share(RAISED.quick, delta))
		lift[0] = _raised * _leg
		tips[0] = float(RAISED.tip) * minf(_raised * 4.0, 1.0)
		_air[0] = -1.0
		_plant(1, 0.0)
	elif going:
		_walk(delta)
	else:
		_stand(delta)
	planted[0] = _air[0] < 0.0 and _raised <= 0.01
	planted[1] = _air[1] < 0.0


## De quelle part du tour le pied qui porte est en avance sur le tour de jambes, parce que le corps va plus vite.
func _late(turns: float) -> float:
	var most := 0.0
	for k in 2:
		var at := fposmod(phase + 0.5 * k, 1.0)
		if _air[k] >= 0.0 or at >= DUTY:
			continue
		var home := _home(k)
		var drift := _flow + Vector3(-_turn * home.z, 0, _turn * home.x)
		var past := (feet[k] - home).dot(drift.normalized()) / maxf(drift.length(), 0.1) * turns + DUTY * 0.5 - at
		most = maxf(most, minf(past, DUTY - at))
	return most


## Ce pied porte, à plat ou presque.
func _plant(k: int, tip: float) -> void:
	_air[k] = -1.0
	lift[k] = 0.0
	tips[k] = tip


## En l'air : les jambes traînent d'abord derrière lui, se replient, puis se tendent vers le sol.
func _float(delta: float) -> void:
	for k in 2:
		planted[k] = false
		_air[k] = -1.0
		var apart := float(TUCK.behind) if gliding else float(TUCK.apart) * (-1.0 if k == LUNGE_FRONT else 1.0)
		var share := _share(TUCK.quick, delta)
		feet[k] = feet[k].lerp(_home(k) + Vector3(0, 0, 0.0 if reaching else apart * _leg), share)
		aims[k] = lerp_angle(aims[k], _home_aim(k), share)
		tips[k] = lerpf(tips[k], 0.0 if reaching else float(TUCK.tip), share)
		var up := -height if reaching else float(TUCK.lift) * _leg
		lift[k] = maxf(lerpf(lift[k] - (height - _was_high), up, share), -height)


func _walk(delta: float) -> void:
	var pace := maxf(_speed, _flow.length()) # ce que le sol fait vraiment, s'il va plus vite que son allure montrée
	var length := step(pace)
	var turns := pace * DUTY / length
	phase = fposmod(phase + delta * turns, 1.0)
	phase = fposmod(phase + minf(_late(turns) * _share(CATCH_UP, delta), HURRY * turns * delta), 1.0)
	var along := clampf(_flow.z / maxf(_speed, 0.1), 0.0, 1.0) * minf(amount * 1.6, 1.0) # à reculons, le pied reste à plat
	var heel := float(ROLL_OVER.heel) * along
	var toe := float(ROLL_OVER.toe) * along
	for k in 2:
		var at := fposmod(phase + 0.5 * k, 1.0)
		var home := _home(k)
		var drift := _flow + Vector3(-_turn * home.z, 0, _turn * home.x)
		var aim := home - drift * DUTY / turns * 0.5
		if at < DUTY:
			lift[k] = 0.0
			tips[k] = heel * (1.0 - smoothstep(0.0, float(ROLL_OVER.in), at / DUTY)) \
					+ toe * smoothstep(float(ROLL_OVER.from), 1.0, at / DUTY)
			if _air[k] < 0.0:
				continue
			var spot := aim + drift * (at / turns)
			var near := 0.05 * _leg + drift.length() * delta * 1.5
			if feet[k].distance_to(spot) > near and at < DUTY * 0.4: # pris de court, il se hâte
				feet[k] = feet[k].lerp(spot, _share(24.0, delta))
				continue
			feet[k] = spot
			_air[k] = -1.0
			continue
		var t := (at - DUTY) / (1.0 - DUTY)
		if _air[k] < 0.0 or t < _air[k]:
			_air[k] = t
			_from[k] = feet[k]
			_aimed[k] = aims[k]
		var s := clampf((t - _air[k]) / maxf(1.0 - _air[k], 0.05), 0.0, 1.0)
		feet[k] = Limbs.swing(_from[k], aim, drift * ((1.0 - DUTY) / turns) * FOLLOW, s)
		aims[k] = lerp_angle(_aimed[k], _home_aim(k) + _turn * 0.12, smoothstep(0.0, 0.8, s))
		tips[k] = lerpf(toe, heel, smoothstep(0.05, 0.85, s))
		lift[k] = sin(PI * pow(s, 0.85)) * float(_style.lift) * _leg * lerpf(0.55, 1.0, minf(amount * 2.0, 1.0))


## À l'arrêt : les pieds restent plantés ; celui qui n'est plus à sa place (il a tourné, il se fend) fait un pas.
func _stand(delta: float) -> void:
	_loose_in -= delta
	if _loose_in <= 0.0 and not busy:
		_loose_in = _rng.randf_range(RESTEP.every[0], RESTEP.every[1])
		_loose[_rng.randi_range(0, 1)] = Vector3(_rng.randf_range(-0.6, 1.0), 0, _rng.randf_range(-1.6, 1.6)) * float(RESTEP.loose) * _leg
	var worst := -1
	var most := 1.0
	for k in 2:
		var home := _rest(k)
		if _air[k] < 0.0:
			_plant(k, 0.0 if k == LUNGE_FRONT else float(LUNGE.heel) * _lunge / _leg)
			var off := feet[k].distance_to(home) / (float(RESTEP.off) * _leg)
			off = maxf(off, absf(angle_difference(aims[k], _home_aim(k))) / float(RESTEP.turned))
			if off > most:
				most = off
				worst = k
			continue
		var long := float(RESTEP.busy if busy else RESTEP.seconds) * sqrt(_leg)
		_air[k] = minf(_air[k] + delta / long, 1.0)
		var s := _air[k]
		var ease_in := smoothstep(0.0, 1.0, s)
		feet[k] = _from[k].lerp(home, ease_in)
		aims[k] = lerp_angle(_aimed[k], _home_aim(k) + _turn * 0.10, ease_in)
		tips[k] = float(ROLL_OVER.step) * sin(PI * s)
		lift[k] = sin(PI * s) * float(RESTEP.lift) * _leg
		if s >= 1.0:
			_air[k] = -1.0
	if worst >= 0 and _air[1 - worst] < 0.0:
		_air[worst] = 0.0
		_from[worst] = feet[worst]
		_aimed[worst] = aims[worst]


## Où le pied se pose quand il marche.
func _home(k: int) -> Vector3:
	return Vector3((1.0 if k == 0 else -1.0) * _hip * float(_style.wide), 0.0, 0.0)


## Et à l'arrêt : campé, ou en fente.
func _rest(k: int) -> Vector3:
	var home := _home(k)
	home.z += _lunge * (-1.0 if k == LUNGE_FRONT else 1.0)
	return home if busy else home + _loose[k]


func _home_aim(k: int) -> float:
	return float(RESTEP.out) * (-1.0 if k == 0 else 1.0)


# --- Buste, bras et tête --------------------------------------------------------

func _move_trunk(delta: float) -> void:
	var idle := 1.0 - amount
	var over := 0.0 # > 0 : sur la jambe droite
	if _going:
		for k in 2:
			var at := fposmod(phase + 0.5 * k, 1.0)
			over += cos((at / DUTY - 0.5) * PI) * (1.0 if k == 0 else -1.0) if at < DUTY else 0.0
	else: # l'autre jambe porte pendant qu'un pied se replace
		over = (1.0 if _air[1] >= 0.0 else 0.0) - (1.0 if _air[0] >= 0.0 else 0.0)
	over = lerpf(over, -1.0, minf(_raised * 3.0, 1.0)) * (1.0 if height <= 0.0 else 0.0)
	_weight = Spring.pull(_weight, over, 16.0 if _going else 11.0, 0.0, delta)
	var shift: Array = _style.shift
	var rest := sin(_clock * TAU * float(shift[0])) * float(shift[1]) * idle * (0.3 if busy else 1.0)
	sway = _weight.x * lerpf(_hip * 0.32, float(_style.sway), amount) + rest
	if _raised > 0.01:
		sway -= _hip * float(RAISED.over) * minf(_raised * 3.0, 1.0)
	var bank := clampf(_turn * float(TURNING.roll) * (0.4 + amount), -0.14, 0.14)
	var over_leg := _weight.x * lerpf(0.02, float(_style.roll), amount) + rest * 0.25
	roll = bank - over_leg
	tilt = bank + over_leg * HIP_TILT
	bob = float(_style.bob) * _leg * amount * (0.5 + 0.5 * cos((phase - 0.05) * TAU * 2.0)) if _going else 0.0
	var turned := cos((phase - 0.05) * TAU) # > 0 : la jambe droite est devant
	yaw = turned * float(_style.yaw) * amount if _going else lerpf(yaw, 0.0, _share(8.0, delta))
	counter = -yaw * COUNTER
	lean = -float(_style.lean) * amount
	_lead = _lead.lerp((feet[0] + feet[1]) * 0.5, _share(7.0, delta))
	sway += _lead.x * OVER_FEET * idle
	ahead = float(LUNGE.ahead) * _lunge + _lead.z * OVER_FEET * idle
	var breath: Array = _style.breath
	var air := sin(_clock * TAU * float(breath[0]))
	swell = air
	rise = air * float(breath[1]) * (0.4 + 0.6 * idle)
	_shock_dip = Spring.pull(_shock_dip, 0.0, SHOCK.quick, SHOCK.loose, delta)
	_shock_lean = Spring.pull(_shock_lean, 0.0, SHOCK.quick, SHOCK.loose, delta)
	dip = maxf(_shock_dip.x, -0.02 * _leg)
	lean += _shock_lean.x
	twist = 0.0


func _swing_arms() -> void:
	var idle := 1.0 - amount
	var breath: Array = _style.breath
	var air := sin((_clock - 0.25) * TAU * float(breath[0]))
	var late := -cos((phase - 0.05 - float(_style.lag)) * TAU) # le bras opposé à la jambe
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		arms[k] = Vector3(side * late * float(_style.arms) * amount + air * float(breath[2]) * idle,
				0.0, side * (float(_style.splay) + air * float(breath[2]) * 0.5 * idle) - roll * 0.6)
		# L'avant-bras suit : il se replie quand le bras part devant, et respire au repos.
		elbows[k] = float(_style.elbow) * (maxf(side * late, 0.0) * amount + air * 0.15 * idle)


## Il regarde autour de lui, puis fixe sa cible ; dans un virage, la tête part la première.
func _look(delta: float) -> void:
	var how: Array = _style.head
	_gaze_in -= delta
	if _gaze_in <= 0.0:
		_gaze_in = _rng.randf_range(GAZE.hold[0], GAZE.hold[1])
		var side_of := 1.0 if _rng.randf() < 0.5 else -1.0
		_gaze = Vector2(side_of * _rng.randf_range(GAZE.wide[0], GAZE.wide[1]), _rng.randf_range(-0.6, 1.0) * float(GAZE.up)) * float(how[2]) \
				if _rng.randf() < 0.7 else Vector2.ZERO # une fois sur trois, droit devant
	var free := 0.0 if busy else lerpf(1.0, 0.35, amount)
	var side := clampf(_turn * float(TURNING.head), -float(TURNING.head_most), float(TURNING.head_most))
	_head_yaw = Spring.pull(_head_yaw, _gaze.x * free + side, how[0], how[1], delta)
	_head_up = Spring.pull(_head_up, _gaze.y * free, how[0], how[1], delta)
	head = Vector2(_head_yaw.x, _head_up.x)


func _wince(delta: float) -> void:
	if _flinch <= 0.0:
		return
	_flinch = maxf(_flinch - delta, 0.0)
	var k_hit := 1.0 - _flinch / FLINCH_SECONDS
	var jolt := k_hit / FLINCH_PEAK if k_hit < FLINCH_PEAK \
			else 1.0 - smoothstep(0.0, 1.0, (k_hit - FLINCH_PEAK) / (1.0 - FLINCH_PEAK))
	lean += float(_style.flinch[0]) * jolt
	dip += float(_style.flinch[1]) * jolt
	twist = float(FLINCH.twist) * _hit * jolt
	for k in 2:
		arms[k].z += float(FLINCH.arms) * (1.0 if k == 0 else -1.0) * jolt


## Le bas d'une robe ou d'une cape reste en arrière quand il part, et le dépasse quand il s'arrête.
func _trail(delta: float) -> void:
	var how: Array = _style.drag
	_hem_x = Spring.pull(_hem_x, _flow.x * float(how[0]) + 0.02 * sin(_clock * 1.1), how[1], how[2], delta)
	_hem_z = Spring.pull(_hem_z, _flow.z * float(how[0]) + 0.02 * sin(_clock * 0.8 + 1.0), how[1], how[2], delta)
	cloth = Vector2(_hem_x.x, _hem_z.x).limit_length(TRAIL_MOST)


# --- Mort -----------------------------------------------------------------------

## Les genoux lâchent, il reste un instant plié, la tête pendante, puis il bascule et s'étale.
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
	tilt = 0.0
	yaw = 0.0
	counter = 0.0
	twist = 0.0
	ahead = 0.0
	rise = 0.0
	swell = 0.0
	dip = 0.0
	lean = 0.12 * kneel * -float(d.way)
	# À genoux, le buste s'affaisse et la tête tombe ; en touchant le sol elle retombe, molle.
	var slack := smoothstep(0.15, 1.0, clampf(dead / (float(d.buckle) + float(d.hold)), 0.0, 1.0)) * (1.0 - fall)
	var flop := float(SLUMP.flop) * exp(-maxf(after, 0.0) * 6.0) * sin(maxf(after, 0.0) * 14.0)
	fold = Vector2(float(SLUMP.waist) * slack, float(SLUMP.neck) * slack + float(d.way) * -flop)
	head = head.lerp(Vector2(0.35 * _hit * fall, 0.0), _share(5.0, delta))
	cloth = cloth.lerp(Vector2.ZERO, _share(4.0, delta))
	for k in 2:
		var side := 1.0 if k == 0 else -1.0
		# Face contre terre, les bras partent devant pour amortir ; sur le dos, ils s'ouvrent.
		var brace := sin(PI * minf(k_fall * 1.15, 1.0)) * (0.7 if float(d.way) < 0.0 else 0.2)
		arms[k] = arms[k].lerp(Vector3(0.9 * fall * -float(d.way) + brace, 0.0, side * (0.15 + 0.5 * fall)),
				_share(7.0, delta))


## Où et comment il tombe (« death » de son allure).
func death() -> Dictionary:
	return _style.death
