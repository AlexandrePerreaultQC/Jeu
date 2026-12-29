extends RefCounted
## Comment bouge un dragon. Au sol il marche sur les poignets de ses ailes et sur ses pattes, qui se posent
## et ne glissent pas ; en vol il bat des ailes par séries, plane, penche dans ses virages et se cabre pour se
## poser. Son cou et sa queue suivent son corps avec leur poids. Calcul seul, sans nœud : dragon_view.gd
## appelle advance(), puis lit le résultat et place les pièces. Attitudes et gestes : dragon_gestures.gd ;
## membres : dragon_limbs.gd. Repère : -Z devant, sol à y = 0, mètres à la taille 1 ; angles en radians,
## + vers le haut, vers la gauche.

const Gestures := preload("res://src/view/dragon_gestures.gd")
const Limbs := preload("res://src/view/dragon_limbs.gd")
const Spring := preload("res://src/view/spring.gd")
const Steps := preload("res://src/view/steps.gd")

## Ses appuis : poignet droit, gauche, pied droit, gauche.
const HOMES: Array[Vector3] = [Vector3(2.15, 0, -1.45), Vector3(-2.15, 0, -1.45), Vector3(0.80, 0, 0.92), Vector3(-0.80, 0, 0.92)]
const STEPS := {"beats": [0.25, 0.75, 0.0, 0.5], "duty": 0.60, "stride": [1.2, 1.70], "fast": 3.2, "gather": 0.0, "lift": 0.36,
		"going": [0.30, 0.16], "crowd": 1, "restep": {"off": 0.35, "twist": 0.4, "seconds": 0.5, "lift": 0.24, "stray": 0.10, "every": [3.0, 7.0]}}
## La marche : le corps monte sur l'appui (m), roule et pivote (rad), va d'un côté à l'autre (m) ; la tête marque le pas (rad).
const WALK := {"rise": 0.045, "roll": 0.045, "yaw": 0.055, "sway": 0.07, "nod": 0.045}
## Le pied : la pointe, vue de la cheville ; talon levé en fin d'appui, pointe relevée avant de se poser (rad),
## à partir de cette part du pas ; knee : part de son angle que prend le genou ; quick : vivacité (1/s).
const FOOT := {"toe": Vector3(0, -0.27, -0.55), "heel": 0.50, "up": 0.22, "from": 0.2, "half": 0.85, "knee": 0.6, "quick": 16.0}
const SAG := [22.0, 7.0]     ## 1/s : le corps descend sur une patte trop tendue, puis remonte
const BREATH := {"rate": 0.22, "pant": 1.1, "swell": 0.022, "heave": 0.055, "rise": 0.012} ## souffles par seconde, au repos et essoufflé ; flancs (part) ; dos (rad, m)
const LOOSE := 0.10          ## rebond des attitudes (spring.gd)
## Cou (trois tronçons et la tête) et queue : vivacité, rebond, plus grand pli d'un tronçon à l'autre (rad) ;
## follow : part du tangage du corps que chacun suit ; thick : rayon posé au sol (m) ; bounce : part de la
## vitesse rendue quand il y tombe.
const NECK := {"quick": [13.0, 12.0, 11.0, 13.0], "loose": 0.16, "most": [1.35, 0.95, 1.05, 1.35], "follow": [0.35, 0.2, 0.1, 0.0], "thick": 0.45, "bounce": 0.22}
const TAIL := {"quick": [15.0, 13.5, 12.0, 11.0, 10.0, 9.5], "loose": 0.26, "most": [0.70, 0.55, 0.55, 0.60, 0.65, 0.70], "follow": [0.75, 0.6, 0.45, 0.3, 0.2, 0.1], "thick": 0.42, "bounce": 0.15}
const LIMP := 0.38           ## mort, cou et queue ne suivent plus qu'à cette part de leur vivacité
## Balancement de la queue : [au repos, en marchant, en vol] (rad par tronçon), radians par seconde au repos, retard d'un tronçon sur l'autre (rad).
const WAG := {"sway": [0.050, 0.075, 0.035], "rate": 0.85, "late": 0.75}
## Au repos il regarde ailleurs : angles [de côté, de haut], toutes les tant de secondes ; en tournant il regarde où il va (rad par rad/s).
const GAZE := {"far": [0.55, 0.12], "every": [1.8, 4.5], "turn": 0.32, "most": 0.8, "share": [0.30, 0.65, 0.90, 1.0]}
const AIM := {"most": 1.25, "body": 0.35, "body_most": 0.45, "early": 0.15} ## il vise : au plus de côté, part que prend le corps, avance sur l'impact (s)
## Un tour sur lui-même : secondes ; il s'arme à contresens (rad) ; il regarde par-dessus son épaule ; retard de la queue sur lui (rad).
const SPIN := {"seconds": 1.3, "back": 0.45, "look": 0.95, "late": 0.8, "least": 1.0}
## Battements. glide, cruise, climb, brake, haul (freiner un plongeon) : [force, battements par seconde]. series : battements d'une série ;
## rest : secondes de plané entre deux.
const STROKE := {"glide": [0.0, 0.55], "cruise": [0.56, 0.62], "climb": [1.0, 0.92], "brake": [0.62, 1.15], "haul": [1.0, 1.35],
		"series": [2, 4], "rest": [1.0, 1.9], "ease": 3.2,
		"lift": 0.82, "sweep": 0.20, "feather": 0.32, "elbow": 0.85, "hand": [0.42, 0.85], "shut": 0.40, "late": 0.07, ## à pleine force ; hand : la main que l'air relève, puis qui traîne
		"billow": [0.10, 0.38], "heave": 0.24, "nose": 0.05} ## toile gonflée [en planant, en battant] (m) ; le corps monte (m) et bascule
const FLIGHT := {"climbs": 2.0, "sinks": -1.5, "nose": 0.6, "nose_most": 0.5, "bank": 0.78, "bank_most": 0.80, "span": 8.5, "smooth": 3.5, "wander": 0.03, ## span : bout d'aile, qui ne doit pas toucher le sol
		"flare": 5.5, "lands": 4.0, "early": 0.8, ## il freine sous « flare » (m) ; s'il tombe plus vite que « lands » (m/s), « early » mètres plus tôt par m/s de trop
		"dives": -8.0, "soars": 11.0, "clear": 6.0, "quick": 6.5} ## m/s : il plonge, ou monte à la verticale une fois à « clear » mètres ; vivacité pour s'y mettre et en sortir
const OPEN := [0.15, 0.85]   ## l'aile passe du sol à l'air entre ces parts de « open »
const SHOUT := {"jaw": 0.95, "head": 0.14, "quick": 16.0} ## il crie : gueule au plus grand (rad), tête rejetée à chaque éclat (rad), vivacité (1/s)
const HIT := {"neck": 2.6, "side": 1.6, "dip": 0.5} ## coup reçu : élan donné au cou, à la tête, au corps
## Mort au sol : dernier sursaut (s), puis il s'affaisse. Tombé du ciel : il s'affaisse aussitôt.
const DEATH := {"agony": 0.55, "quick": [5.0, 5.2], "flat": -1.0, "still": 5.0} ## flat : hanches si basses, son ventre touche le sol

var pose := {}               ## l'attitude du moment (dragon_gestures.gd)
var trunk := Transform3D.IDENTITY ## le corps
var wings: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY] ## droite, gauche
var elbows: Array[float] = [0.0, 0.0]
var hands: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY] ## dans le repère de l'avant-bras droit, les deux
var webs: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO] ## doigts refermés (part), repliés (rad) ; toile gonflée (m)
var thighs: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
var knees: Array[float] = [0.0, 0.0]
var ankles: Array[Quaternion] = [Quaternion.IDENTITY, Quaternion.IDENTITY] ## le pied, vu du jarret
var neck: Array[Vector3] = []  ## rotation de chaque tronçon, puis de la tête
var tail: Array[Vector3] = []
var jaw := 0.0               ## gueule ouverte (rad)
var swell := 0.0
var shiver := Vector2.ZERO

var steps := Steps.new()
var panting := 0.0           ## essoufflement, de 0 à 1
var flying := false
var hopping := false         ## il bondit : ses pattes ont quitté le sol
var crouching := false       ## il se ramasse pour s'envoler
var gesture := ""
var elapsed := 0.0
var windup := 1.0
var dead := -1.0             ## secondes depuis sa mort, -1 vivant
var falling := false         ## mort en vol, il n'a pas encore touché le sol
var landed_hard := false     ## vrai une seule fois : son corps mort vient de toucher le sol

var _lips: Array = []        ## ce qu'il crie : [seconde, ouverture de 0 à 1] (audio/dragon_lips.gd)
var _said := 0.0             ## secondes depuis le début de ce cri
var _mouth := 0.0            ## ouverture due au cri, de 0 à 1
var _rates := {}             ## vitesse de chaque valeur de l'attitude
var _clock := 0.0
var _rng := RandomNumberGenerator.new()
var _place := Vector3.INF    ## où étaient ses hanches, au sol, dans le monde
var _yaw := 0.0              ## cap du corps, sans jamais repasser par zéro
var _heading := 0.0
var _turn := 0.0
var _speed := 0.0
var _neck_up: Array[Vector2] = []  ## ressorts : où pointe chaque tronçon dans le monde, vitesse
var _neck_side: Array[Vector2] = []
var _tail_up: Array[Vector2] = []
var _tail_side: Array[Vector2] = []
var _gaze := Vector2.ZERO
var _gaze_left := 2.0
var _breath := 0.0
var _sag := 0.0
var _tips: Array[float] = [0.0, 0.0] ## bascule de chaque pied : talon levé (-), pointe levée (+)
var _aims: Array = []        ## [moment, cap, demi-ouverture] des zones de l'attaque
var _spin_way := 0.0         ## sens de son tour, 0 sans
var _spin_share := 0.5       ## part du tour faite à l'impact
var _beat := 0.0             ## tours d'ailes
var _force := Vector2.ZERO   ## force des battements (ressort)
var _rate := 0.6
var _series := 0.0           ## battements avant de planer (+), secondes de plané restantes (-)
var _bank := Vector2.ZERO
var _nose := Vector2.ZERO


func start(seed_value: float, heading: float, air: bool) -> void:
	_rng.seed = int(seed_value * 7919.0) + 41
	_clock = _rng.randf() * 20.0
	_heading = heading
	_yaw = heading
	flying = air
	pose = Gestures.pose("fly" if air else "stand", air).duplicate(true)
	steps.start(STEPS, HOMES, seed_value)
	_series = 3.0
	for k in 4:
		_neck_up.append(Vector2(pose.neck[k] if k < 3 else pose.head, 0.0))
		_neck_side.append(Vector2(heading, 0.0))
		neck.append(Vector3.ZERO)
	for k in int(Limbs.SHAPE.tail[1]):
		_tail_up.append(Vector2(float(pose.tail) + float(pose.curl) * k, 0.0))
		_tail_side.append(Vector2(heading, 0.0))
		tail.append(Vector3.ZERO)


## Une attaque commence. aims : [secondes après l'annonce, cap, demi-ouverture] de chacune de ses zones.
func strike(name: String, seconds: float, aims: Array) -> void:
	gesture = name if Gestures.GESTURES.has(name) else ""
	elapsed = 0.0
	windup = maxf(seconds, 0.01)
	_aims = aims
	_spin_way = 0.0
	if gesture == "" or not Gestures.GESTURES[gesture].get("spins", false):
		return
	# Sa queue passe sur la zone à l'impact : il tourne du côté où elle y arrive par le plus court.
	var aim := angle_difference(_yaw, float(aims[0][1])) if not aims.is_empty() else 0.0
	_spin_way = -1.0 if aim > 0.0 else 1.0 if aim < 0.0 else [-1.0, 1.0][_rng.randi() % 2]
	var need := PI - absf(aim)
	if need < float(SPIN.least):
		_spin_way = -_spin_way
		need = TAU - need
	_spin_share = clampf((need + float(SPIN.late)) / TAU, 0.2, 0.85)


## Vrai une fois l'impact passé.
func struck() -> bool:
	return gesture != "" and elapsed >= windup


## Vrai pendant qu'il crache sa brume.
func spitting() -> bool:
	return gesture != "" and Gestures.spits(gesture, elapsed, windup)


## Il crie : sa gueule suit les sons.
func say(lips: Array) -> void:
	_lips = lips
	_said = 0.0


func saying() -> bool:
	return not _lips.is_empty()


func flinch() -> void:
	var side := 1.0 if _rng.randf() < 0.5 else -1.0
	for k in _neck_up.size():
		_neck_up[k].y += float(HIT.neck) * (0.5 + 0.25 * k)
		_neck_side[k].y += float(HIT.side) * side * (0.5 + 0.25 * k)
	_rates["rise"] = float(_rates.get("rise", 0.0)) - float(HIT.dip)


func die() -> void:
	dead = 0.0
	gesture = ""
	_lips = []
	falling = flying or hopping
	flying = false
	hopping = false


## Son corps mort, tombé du ciel, touche le sol.
func hit_ground() -> void:
	falling = false
	landed_hard = true
	dead = maxf(dead, float(DEATH.agony))
	_rates["rise"] = -3.0


## Vrai quand il ne bouge plus.
func still() -> bool:
	return dead > float(DEATH.still) and not falling


## place, heading : où il est et son cap, dans le monde (m, à la taille 1) ; high : hauteur au-dessus du
## sol ; climb : vitesse vers le haut (m/s).
func advance(delta: float, place: Vector3, heading: float, high: float, climb: float) -> void:
	if delta <= 0.0:
		return
	_clock += delta
	landed_hard = false
	_heading += angle_difference(_heading, heading)
	if dead >= 0.0:
		dead += delta
	if gesture != "":
		elapsed += delta
		if elapsed >= windup + Gestures.follow(gesture):
			_finish()
	var stood := float(pose.rise)
	_change_pose(delta, high, climb)
	_move_jaw(delta)
	if dead > float(DEATH.agony) and stood > float(DEATH.flat) and float(pose.rise) <= float(DEATH.flat):
		landed_hard = true
	var moved := _move_ground(delta, place)
	var air := flying or falling or hopping
	if air:
		for k in 4:
			steps.carry(k)
	else:
		steps.advance(delta, moved, _turn)
		for k in 2:
			if float(pose.open) > 0.5:
				steps.carry(k)
	for k in 2:
		_tips[k] = lerpf(_tips[k], _toe(k), 1.0 - exp(-delta * float(FOOT.quick)))
	_stroke(delta, high, climb)
	_carry_trunk(delta, high, climb, air)
	_set_wings(high)
	_set_legs()
	_carry_neck(delta, high if air else 0.0)
	_carry_tail(delta, air)


func _finish() -> void:
	gesture = ""
	if _spin_way != 0.0: # son tour est fini : il est revenu à son cap
		_heading += TAU * _spin_way
		pose.twist = float(pose.twist) - TAU * _spin_way
		_spin_way = 0.0


# --- Attitude -------------------------------------------------------------------

func _change_pose(delta: float, high: float, climb: float) -> void:
	var name := "fly" if flying else "stand"
	var quick := Gestures.CALM
	if falling:
		name = "plunge"
	elif dead >= 0.0:
		name = "agony" if dead < float(DEATH.agony) else "dead"
		quick = DEATH.quick[0 if name == "agony" else 1]
	elif gesture != "":
		var now := Gestures.at(gesture, elapsed, windup)
		name = now[0]
		quick = now[1]
	elif crouching:
		name = "crouch"
		quick = Gestures.SETTLE
	elif flying and _braking(high, climb):
		name = "flare"
		quick = Gestures.CALM if climb > -float(FLIGHT.lands) else float(FLIGHT.quick)
	elif flying and climb < float(FLIGHT.dives):
		name = "dive"
		quick = float(FLIGHT.quick)
	elif flying and climb > float(FLIGHT.soars) and high > float(FLIGHT.clear):
		name = "soar"
	elif panting > 0.0 and not flying:
		name = "pant"
	var want := Gestures.pose(name, flying or falling)
	if name == "pant":
		want = Gestures.pose("stand", false).merged(Gestures.POSES.pant, true)
	shiver = Gestures.shiver(gesture, elapsed, windup) if gesture != "" else Vector2.ZERO
	for key: String in want:
		if key == "twist":
			continue # _face() s'en charge
		if want[key] is Array:
			pose[key] = want[key]
			continue
		var state := Spring.pull(Vector2(pose[key], _rates.get(key, 0.0)), float(want[key]), quick, LOOSE, delta)
		pose[key] = state.x
		_rates[key] = state.y
	_face(delta, quick)
	_look(delta)


## La gueule : celle de son attitude, ou plus grande quand un son la demande.
func _move_jaw(delta: float) -> void:
	var wide := 0.0
	if saying():
		_said += delta
		var k := 1
		while k < _lips.size() - 1 and _said > float(_lips[k][0]):
			k += 1
		wide = remap(clampf(_said, _lips[k - 1][0], _lips[k][0]), _lips[k - 1][0], _lips[k][0], _lips[k - 1][1], _lips[k][1])
		if _said >= float(_lips[-1][0]):
			_lips = []
	_mouth = lerpf(_mouth, wide, 1.0 - exp(-delta * float(SHOUT.quick)))
	jaw = maxf(pose.jaw, _mouth * float(SHOUT.jaw))


## Freine-t-il pour se poser ? D'autant plus haut qu'il tombe vite.
func _braking(high: float, climb: float) -> bool:
	return climb < 0.0 and high < float(FLIGHT.flare) + maxf(-climb - float(FLIGHT.lands), 0.0) * float(FLIGHT.early)


## Le corps se tourne vers ce qu'il vise, ou fait un tour complet.
func _face(delta: float, quick: float) -> void:
	if _spin_way != 0.0:
		var armed := smoothstep(0.0, 1.0, elapsed / windup * 1.6)
		var done := _spun()
		pose.twist = _spin_way * (TAU * done - float(SPIN.back) * armed * (1.0 - done))
		_rates.twist = 0.0
		return
	var to := clampf(_aim_side() * float(AIM.body), -float(AIM.body_most), float(AIM.body_most))
	var state := Spring.pull(Vector2(pose.twist, _rates.get("twist", 0.0)), to, minf(quick, 9.0), 0.0, delta)
	pose.twist = state.x
	_rates.twist = state.y


## Part faite de son tour sur lui-même.
func _spun() -> float:
	var before := 0.5 - sin(asin(1.0 - 2.0 * _spin_share) / 3.0) # l'instant où il doit en avoir fait cette part
	return smoothstep(0.0, 1.0, (elapsed - windup) / float(SPIN.seconds) + before)


## De combien ce qu'il vise est de côté, 0 s'il ne vise rien.
func _aim_side() -> float:
	if gesture == "" or not Gestures.GESTURES[gesture].get("aimed", false) or _aims.is_empty():
		return 0.0
	var now: Array = _aims[0]
	for aim: Array in _aims:
		if elapsed >= float(aim[0]) - float(AIM.early):
			now = aim
	var g: Dictionary = Gestures.GESTURES[gesture]
	var swept := float(g.get("sweep", 0.0)) * float(now[2]) * sin(clampf((elapsed - windup) / float(g.hold), 0.0, 1.0) * TAU) if _aims.size() == 1 else 0.0
	return clampf(angle_difference(_heading, float(now[1])) + swept, -float(AIM.most), float(AIM.most))


## Où va son regard.
func _look(delta: float) -> void:
	_gaze_left -= delta
	if _gaze_left <= 0.0:
		_gaze_left = _rng.randf_range(GAZE.every[0], GAZE.every[1])
		_gaze = Vector2(_rng.randf_range(-1.0, 1.0) * float(GAZE.far[0]), _rng.randf_range(-1.0, 1.0) * float(GAZE.far[1]))
	var to := clampf(_turn * float(GAZE.turn), -float(GAZE.most), float(GAZE.most))
	if gesture != "":
		to = _spin_way * float(SPIN.look) * sin(PI * clampf(_spun() * 1.2, 0.0, 1.0)) if _spin_way != 0.0 else _aim_side() - float(pose.twist)
	elif dead < 0.0 and panting <= 0.0:
		to += _gaze.x * (1.0 - steps.moving) * (0.4 if flying else 1.0)
	pose.look = to


# --- Appuis et corps --------------------------------------------------------------

## Suit le chemin de son corps au-dessus du sol : il pivote autour de ses hanches. Rend ce chemin, vu de lui.
func _move_ground(delta: float, place: Vector3) -> Vector3:
	var hips := Vector3(0, 0, Limbs.SHAPE.hip.z)
	var yaw := _heading + float(pose.twist)
	var now := place + hips.rotated(Vector3.UP, _heading) - hips.rotated(Vector3.UP, yaw)
	if not _place.is_finite():
		_place = now
		_yaw = yaw
	var gone := (now - _place).rotated(Vector3.UP, -yaw)
	var turned := (yaw - _yaw) / delta
	_turn = lerpf(_turn, turned, 1.0 - exp(-delta * 10.0)) if flying else turned
	_speed = Vector2(gone.x, gone.z).length() / delta
	_place = now
	_yaw = yaw
	return Vector3(gone.x, 0, gone.z)


func _carry_trunk(delta: float, high: float, climb: float, air: bool) -> void:
	var stir := 0.0 if air else steps.moving
	var phase := steps.phase
	var mid := float(STEPS.duty) * 0.5
	var fore := cos(TAU * 2.0 * (phase - steps.beat(0) - mid)) * float(WALK.rise) * stir
	var rear := cos(TAU * 2.0 * (phase - steps.beat(2) - mid)) * float(WALK.rise) * stir
	var roll := cos(TAU * (phase - (steps.beat(0) + steps.beat(2)) * 0.5 - mid)) * float(WALK.roll) * stir
	var yaw := cos(TAU * (phase - (steps.beat(0) + steps.beat(2)) * 0.5)) * float(WALK.yaw) * stir
	var pant := panting * (1.0 if dead < 0.0 else 0.0)
	_breath += delta * lerpf(BREATH.rate, BREATH.pant, pant)
	var breath := sin(_breath * TAU) * (1.0 if dead < 0.0 else exp(-dead))
	swell = float(pose.swell) * 0.06 + breath * float(BREATH.swell) * (1.0 + pant)
	# En vol : il se couche dans ses virages, moins près du sol, et son nez suit sa pente.
	var most := minf(float(FLIGHT.bank_most), asin(clampf(high / float(FLIGHT.span), 0.0, 1.0)))
	_bank = Spring.pull(_bank, clampf(_turn * float(FLIGHT.bank), -most, most) if flying else 0.0, float(FLIGHT.smooth), 0.0, delta)
	var slope := clampf(atan2(climb, maxf(_speed, 4.0)) * float(FLIGHT.nose), -float(FLIGHT.nose_most), float(FLIGHT.nose_most))
	_nose = Spring.pull(_nose, 0.0 if _braking(high, climb) or not flying and climb <= 0.0 else slope, float(FLIGHT.smooth), 0.0, delta)
	var push := _force.x * float(pose.flap)
	var pitch := float(pose.pitch) + (fore - rear) / 2.2 + _nose.x + breath * float(BREATH.heave) * pant + float(STROKE.nose) * push * sin(TAU * (_beat - 0.1))
	var turn := Basis.from_euler(Vector3(pitch, yaw, float(pose.roll) + roll + _bank.x + shiver.x))
	var hips: Vector3 = Limbs.SHAPE.hip * Vector3(0, 1, 1)
	var at := hips + Vector3(sin(TAU * (phase - steps.beat(2) - mid) + PI * 0.5) * float(WALK.sway) * stir,
			float(pose.rise) + rear + breath * float(BREATH.rise) * (1.0 + 3.0 * pant) - float(STROKE.heave) * push * sin(TAU * _beat), -float(pose.ahead))
	if flying:
		at += Vector3(sin(_clock * 0.7), sin(_clock * 0.9 + 1.0), 0.0) * float(FLIGHT.wander) * 3.0
	trunk = Transform3D(turn, at - turn * hips)
	_sag = _lower(delta, air)
	trunk.origin.y -= _sag


## De combien le corps doit descendre pour que ses pattes atteignent leurs appuis.
func _lower(delta: float, air: bool) -> float:
	var over := 0.0
	if not air and float(pose.legs) < 0.5:
		var most := ((Limbs.SHAPE.knee as Vector3).length() + (Limbs.SHAPE.ankle as Vector3).length()) * Limbs.TAUT
		for k in 2:
			var from := _hip(k)
			var to := _ankle(k)
			var flat := Vector2(from.x - to.x, from.z - to.z).length_squared()
			over = maxf(over, from.y - to.y - sqrt(maxf(most * most - flat, 0.2)))
	return lerpf(_sag, over, 1.0 - exp(-delta * float(SAG[0] if over > _sag else SAG[1])))


func _hip(k: int) -> Vector3:
	return trunk * ((Limbs.SHAPE.hip as Vector3) * Vector3(1.0 if k == 0 else -1.0, 1, 1))


## Bascule voulue du pied : le talon se lève en fin d'appui, la pointe avant de se poser.
func _toe(k: int) -> float:
	var back := (steps.feet[k + 2].z - HOMES[k + 2].z) / float(FOOT.half) * steps.moving
	var up := float(FOOT.up) * smoothstep(0.0, 1.0, -back) if steps.lifted(k + 2) else 0.0
	return up - float(FOOT.heel) * smoothstep(float(FOOT.from), 1.0, back)


## Où est la cheville de cette patte : le pied porte sur sa pointe quand le talon se lève, sinon sur son talon.
func _ankle(k: int) -> Vector3:
	var toe := (FOOT.toe as Vector3).rotated(Vector3.UP, steps.turned[k + 2])
	var raised := toe - toe.rotated(Vector3.RIGHT.rotated(Vector3.UP, steps.turned[k + 2]), minf(_tips[k], 0.0))
	return steps.feet[k + 2] + Vector3.UP * float(Limbs.SHAPE.sole) + raised


func _set_legs() -> void:
	var free := clampf(float(pose.legs), 0.0, 1.0)
	var back := trunk.affine_inverse()
	for k in 2:
		var side := Vector3(1.0 if k == 0 else -1.0, 1, 1)
		var held := Limbs.stand(back * _ankle(k) - (Limbs.SHAPE.hip as Vector3) * side, steps.turned[k + 2] * float(FOOT.knee))
		var dangle := sin(_clock * 1.3 + k * 1.9) * 0.06 * free
		var loose := Basis(Vector3.RIGHT, float(pose.thigh) + dangle)
		thighs[k] = Basis((held[0] as Basis).get_rotation_quaternion().slerp(loose.get_rotation_quaternion(), free))
		knees[k] = lerpf(held[1], float(pose.knee) + dangle, free)
		# Posé, le pied reste à plat et tourné comme il s'est posé, où que soit la patte.
		var shin := trunk.basis * thighs[k] * Basis(Vector3.RIGHT, knees[k])
		var flat := shin.inverse() * Basis(Vector3.UP, steps.turned[k + 2]) * Basis(Vector3.RIGHT, _tips[k])
		ankles[k] = flat.get_rotation_quaternion().slerp(Quaternion(Vector3.RIGHT, float(pose.foot)), free)


# --- Ailes ----------------------------------------------------------------------------

## La force et le rythme de ses battements : à fond pour monter, par séries en croisière, à petits coups pour freiner.
func _stroke(delta: float, high: float, climb: float) -> void:
	var how := "glide"
	if not flying:
		_series = 3.0
	elif climb > float(FLIGHT.climbs):
		how = "climb"
		_series = maxf(_series, 1.0)
	elif _braking(high, climb):
		how = "brake" if climb > -float(FLIGHT.lands) else "haul"
	elif climb > float(FLIGHT.sinks) and _series > 0.0:
		how = "cruise"
	_rate = lerpf(_rate, STROKE[how][1], 1.0 - exp(-delta * float(STROKE.ease)))
	_force = Spring.pull(_force, float(STROKE[how][0]), float(STROKE.ease), 0.0, delta)
	_beat += delta * _rate
	if _series > 0.0:
		_series -= delta * _rate
		if _series <= 0.0:
			_series = -_rng.randf_range(STROKE.rest[0], STROKE.rest[1])
	else:
		_series += delta
		if _series >= 0.0:
			_series = float(_rng.randi_range(STROKE.series[0], STROKE.series[1]))


func _set_wings(high: float) -> void:
	var free := smoothstep(float(OPEN[0]), float(OPEN[1]), float(pose.open))
	var push := _force.x * float(pose.flap)
	var top := cos(TAU * _beat)
	var down := sin(TAU * _beat) # + : l'aile s'abaisse
	var late := sin(TAU * (_beat - float(STROKE.late)))
	var fold := maxf(-down, 0.0) * push
	var spread := Limbs.spread(float(pose.lift) + float(STROKE.lift) * push * top, float(pose.sweep) - float(STROKE.sweep) * push * top,
			float(pose.feather) - float(STROKE.feather) * push * down)
	var bend := -(float(pose.elbow) + float(STROKE.elbow) * fold)
	var hand := float(pose.hand) + push * (float(STROKE.hand[0]) * maxf(late, 0.0) - float(STROKE.hand[1]) * maxf(-late, 0.0))
	var shut := clampf(float(pose.shut) + float(STROKE.shut) * maxf(-late, 0.0) * push, 0.0, 1.0)
	var billow := float(pose.flap) * (float(STROKE.billow[0]) + float(STROKE.billow[1]) * push * down)
	var back := trunk.affine_inverse()
	for k in 2:
		var side := Vector3(1.0 if k == 0 else -1.0, 1, 1)
		var body := trunk if k == 0 else Transform3D(Limbs.mirrored(trunk.basis), trunk.origin * side)
		var aloft := Limbs.laid(body, spread, bend, hand, shut, -high)
		var held := [aloft[0], bend]
		if free < 1.0:
			var claw := steps.feet[k] + Vector3.UP * float(Limbs.SHAPE.claw)
			held = Limbs.prop((back * claw) * side - (Limbs.SHAPE.shoulder as Vector3))
		var basis := Basis((held[0] as Basis).get_rotation_quaternion().slerp((aloft[0] as Basis).get_rotation_quaternion(), free))
		elbows[k] = lerpf(held[1], bend, free)
		# En appui, la main reste à plat sur le sol pendant que le bras passe au-dessus d'elle.
		var tilt := asin(clampf((trunk.basis * (basis.z * side)).y, -1.0, 1.0)) * (1.0 - free)
		hands[k] = Basis(Vector3.UP, tilt) * Basis(Vector3.BACK, float(aloft[1]) * free)
		wings[k] = basis if k == 0 else Limbs.mirrored(basis)
		webs[k] = Vector3(shut * 0.86, shut * 0.90, billow)


# --- Cou et queue ------------------------------------------------------------------------

## high : hauteur du sol sous lui (m) ; en vol, son cou peut descendre plus bas que ses pattes.
func _carry_neck(delta: float, high: float) -> void:
	var limp := LIMP if dead >= float(DEATH.agony) or falling else 1.0
	var pitch := trunk.basis.get_euler().x
	var nod := cos(TAU * 2.0 * (steps.phase - steps.beat(0)) - 0.9) * float(WALK.nod) * steps.moving * (0.0 if flying else 1.0)
	var pant := sin(_breath * TAU - 0.8) * float(BREATH.heave) * panting
	var before := Vector2(pitch, _yaw)
	var y := (trunk * (Limbs.SHAPE.neck[0] as Vector3)).y + high
	for k in 4:
		var up: float = (pose.neck[k] if k < 3 else pose.head + _mouth * float(SHOUT.head))
		up += pitch * float(NECK.follow[k]) + (nod if k < 3 else -nod * 0.5) + pant + _gaze.y * (1.0 - steps.moving) * (1.0 if gesture == "" and dead < 0.0 else 0.0) * 0.5
		up += 0.012 * sin(_clock * 1.1 + k * 0.9)
		var side := _yaw + float(pose.look) * float(GAZE.share[k]) + shiver.y * float(k) / 3.0 - shiver.x * 0.8 * float(k) / 3.0
		_neck_up[k] = Spring.pull(_neck_up[k], up, float(NECK.quick[k]) * limp, float(NECK.loose), delta)
		_neck_side[k] = Spring.pull(_neck_side[k], side, float(NECK.quick[k]) * limp, float(NECK.loose), delta)
		var long := float(Limbs.SHAPE.neck[2]) * pow(float(Limbs.SHAPE.neck[3]), k) * (1.0 if k < 3 else 1.35)
		y = _rest(_neck_up, k, y, long, float(NECK.thick), float(NECK.bounce))
		var most := float(NECK.most[k])
		var bend := Vector2(clampf(_neck_up[k].x - before.x, -most, most), clampf(_neck_side[k].x - before.y, -most, most))
		_neck_side[k].x = before.y + bend.y
		before += bend
		neck[k] = Vector3(bend.x, bend.y, 0.0)
	neck[3].z = float(pose.tilt) + shiver.x * 0.6


func _carry_tail(delta: float, air: bool) -> void:
	var limp := LIMP if dead >= float(DEATH.agony) or falling else 1.0
	var pitch := -trunk.basis.get_euler().x
	var walk := 0.0 if air else steps.moving
	var sway := float(pose.sway) * (float(WAG.sway[2]) if air else lerpf(WAG.sway[0], WAG.sway[1], walk))
	var before := Vector2(pitch, _yaw)
	var y := INF if air else (trunk * (Limbs.SHAPE.tail[0] as Vector3)).y
	for k in _tail_up.size():
		var wave := lerpf(sin(_clock * float(WAG.rate) - k * float(WAG.late)), sin(TAU * steps.phase - k * float(WAG.late)), walk) * sway
		var up := pitch * float(TAIL.follow[k]) + float(pose.tail) + float(pose.curl) * k + 0.02 * sin(_clock * 0.7 - k * 0.6)
		var quick := float(TAIL.quick[k]) * limp
		_tail_up[k] = Spring.pull(_tail_up[k], up, quick, float(TAIL.loose), delta)
		_tail_side[k] = Spring.pull(_tail_side[k], before.y + wave + shiver.x * 0.5 * sin(k * 1.3), quick, float(TAIL.loose), delta)
		var small := pow(float(Limbs.SHAPE.tail[3]), k)
		y = _rest(_tail_up, k, y, float(Limbs.SHAPE.tail[2]) * small, float(TAIL.thick) * small, float(TAIL.bounce))
		var most := float(TAIL.most[k])
		var bend := Vector2(clampf(_tail_up[k].x - before.x, -most, most), clampf(_tail_side[k].x - before.y, -most, most))
		_tail_side[k].x = before.y + bend.y
		before += bend
		tail[k] = Vector3(-bend.x, bend.y, 0.0)


## Ce tronçon, qui part de la hauteur y, se pose sur le sol au lieu d'y entrer. Rend la hauteur de son bout.
func _rest(chain: Array[Vector2], k: int, y: float, long: float, thick: float, bounce: float) -> float:
	if y == INF:
		return y
	var lowest := asin(clampf((thick - y) / long, -1.0, 1.0))
	if chain[k].x < lowest:
		chain[k] = Vector2(lowest, maxf(-chain[k].y * bounce, chain[k].y))
	return y + long * sin(chain[k].x)
