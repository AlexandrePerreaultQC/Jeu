extends RefCounted
## Comment un corps se déplace : pas qui collent au sol, bassin et épaules qui se croisent,
## élan, virages, saut, réception, accroupi, nage, selle, et la vie à l'arrêt (souffle, poids
## d'une jambe à l'autre, regard). Le même pour le joueur et tous les autres ; aucun nœud.
## advance() à chaque image, puis fill() remplit une pose (body_pose.gd). Apparence seule :
## rien ici ne change la zone touchée ni la vitesse.

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const Rules := preload("res://src/game/rules.gd")
const Gaits := preload("res://src/view/gaits.gd")
const Spring := preload("res://src/view/spring.gd")

const RUN := 7.5 ## vitesse de la pleine course (m/s) : l'allure vaut 1

## Pas. cadence : tours de jambes par seconde, à l'arrêt et par m/s ; reach : longueur du
## contact au sol (m), en marchant et en courant ; front : part de ce contact devant le corps ;
## lift : hauteur du pied qui revient ; duty : part du pas au sol, bornes ; width : écart des
## pieds ; heel, toe, tuck : pointe du pied levée au contact, baissée à la poussée et au retour.
const STEP := {"cadence": 0.72, "cadence_speed": 0.175, "reach": [0.62, 0.92], "front": 0.42,
		"lift": [0.07, 0.40], "duty": [0.20, 0.62], "width": 0.115, "heel": 0.28, "toe": 0.65, "tuck": 0.9,
		"crouch_reach": 0.5, "crouch_lift": 0.10}
## Corps qui marche puis court : [marche, course]. drop : jambes fléchies ; bob : rebond ;
## lean : buste vers l'avant ; pelvis : bassin vers l'avant ; yaw : bassin qui suit la jambe ;
## counter : épaules à l'inverse ; roll : hanche qui tombe ; sway : poids sur la jambe d'appui.
const TRUNK := {"drop": [0.030, 0.070], "bob": [0.014, 0.036], "lean": [0.07, 0.36], "pelvis": [0.03, 0.18],
		"yaw": [0.08, 0.20], "counter": [0.10, 0.26], "roll": [0.035, 0.06], "sway": [0.016, 0.010]}
## Main libre : repos, puis bout avant et bout arrière du balancement, en marchant et en
## courant. Main droite ; la gauche est en miroir.
const HAND := {"rest": Vector3(0.375, 0.885, -0.07),
		"walk": [Vector3(0.33, 0.98, -0.27), Vector3(0.40, 0.92, 0.12)],
		"run": [Vector3(0.21, 1.19, -0.33), Vector3(0.40, 1.03, 0.16)]}
const ELBOW_BACK := Vector3(0.45, -0.25, 1.0) ## vers où pointe le coude droit
## Le bassin se tourne vers où l'on va jusqu'à cet angle ; au-delà, on marche à reculons.
const HIP_TURN := deg_to_rad(55.0)
const BACKWARD := deg_to_rad(105.0)
## À l'arrêt : souffle (rad/s, mètres, radians), balancement du poids, regard qui se promène.
const IDLE := {"breath_speed": 1.7, "breath_rise": 0.006, "breath_lean": 0.022, "drop": 0.018,
		"shift": 0.022, "shift_speed": 0.62, "shift_roll": 0.03, "glance": 0.42, "glance_speed": 0.45,
		"stance": [Vector3(-0.145, 0, -0.05), Vector3(0.150, 0, 0.07)], "toes": [0.14, -0.28]}
## Sur ses gardes, arme en main : pied gauche devant, genoux pliés, épaules de biais.
const READY := {"stance": [Vector3(-0.15, 0, -0.21), Vector3(0.19, 0, 0.23)], "toes": [0.05, -0.65],
		"heel": -0.22, "drop": 0.065, "yaw": -0.30, "lean": -0.09, "bounce": 0.010, "bounce_speed": 3.6}
## Accroupi : le haut du corps descend de Rules.CROUCH_DROP, partagé entre genoux et dos.
const CROUCH := {"lean": -0.42, "pelvis": -0.20, "back": 0.10, "head": 0.09,
		"stance": [Vector3(-0.17, 0, -0.17), Vector3(0.17, 0, 0.20)], "toes": [0.12, -0.35], "heel": -0.55}
## Élan : le corps se penche dans l'accélération et dans les virages (rad par m/s², par rad/s).
const LEAN := {"push": 0.010, "push_max": 0.16, "turn": 0.030, "turn_max": 0.20, "smooth": 9.0}
## En l'air, puis réception (land_fall : vitesse de chute qui fait fléchir, m/s).
const AIR := {"blend": 0.12, "feet": [Vector3(-0.13, 0.32, -0.22), Vector3(0.15, 0.16, 0.24)],
		"toes": -0.55, "lean": -0.12, "hands": Vector3(0.52, 1.24, -0.12), "speed": 4.0}
## seconds, drop, lean : [petit saut, chute à « hard » m/s] ; give : au bout de cette part du
## temps il est au plus bas ; hands : les bras retombent avec lui ; forget : ce que la mémoire de
## la chute perd par seconde (m/s).
const LAND := {"seconds": [0.34, 0.50], "fall": 4.5, "hard": 13.0, "drop": [0.20, 0.36], "lean": [-0.24, -0.46],
		"give": 0.32, "hands": Vector3(0.06, -0.10, -0.12), "forget": 50.0}
## Grand saut de tous (Rules.JUMP) : quatre moments, choisis par la vitesse verticale « at »
## (m/s, > 0 en montant) : l'élan, la montée, le sommet, la chute. Une pose par moment ; feet,
## toes et hands : [gauche, droite]. run : en courant (au moins « run_from » m/s), la jambe
## droite pousse et le genou gauche monte, ou l'inverse selon le pied au sol ; still : sur place.
const LEAP := {"at": [12.0, 5.0, -3.0, -11.0], "blend": 0.10, "smooth": 16.0, "run_from": 2.5,
	"run": [
		{"feet": [Vector3(-0.12, 0.52, -0.30), Vector3(0.12, 0.13, 0.42)], "toes": [-0.25, -1.0], "hips": Vector3(-0.10, 0.14, 0.0),
			"chest": Vector3(-0.12, -0.24, 0.0), "head": Vector3(0.10, 0.0, 0.0), "hands": [Vector3(-0.44, 1.02, 0.24), Vector3(0.24, 1.46, -0.40)]},
		{"feet": [Vector3(-0.13, 0.48, -0.36), Vector3(0.13, 0.26, 0.50)], "toes": [-0.35, -1.05], "hips": Vector3(-0.16, 0.08, 0.0),
			"chest": Vector3(-0.22, -0.10, 0.0), "head": Vector3(0.12, 0.0, 0.0), "hands": [Vector3(-0.60, 1.36, 0.04), Vector3(0.50, 1.44, -0.24)]},
		{"feet": [Vector3(-0.13, 0.40, -0.34), Vector3(0.14, 0.46, 0.14)], "toes": [-0.30, -0.70], "hips": Vector3(0.05, 0.0, 0.0),
			"chest": Vector3(-0.32, 0.04, 0.0), "head": Vector3(0.02, 0.0, 0.0), "hands": [Vector3(-0.61, 1.30, -0.14), Vector3(0.57, 1.32, -0.16)]},
		{"feet": [Vector3(-0.13, 0.05, -0.30), Vector3(0.15, 0.18, 0.04)], "toes": [0.12, -0.25], "hips": Vector3(0.04, 0.04, 0.0),
			"chest": Vector3(-0.14, 0.06, 0.0), "head": Vector3(-0.16, 0.0, 0.0), "hands": [Vector3(-0.57, 1.56, -0.10), Vector3(0.55, 1.52, -0.14)]}],
	"still": [
		{"feet": [Vector3(-0.12, 0.05, 0.06), Vector3(0.12, 0.05, 0.06)], "toes": [-1.0, -1.0], "hips": Vector3(0.02, 0.0, 0.0),
			"chest": Vector3(0.06, 0.0, 0.0), "head": Vector3(0.18, 0.0, 0.0), "hands": [Vector3(-0.36, 1.82, -0.20), Vector3(0.36, 1.82, -0.20)]},
		{"feet": [Vector3(-0.12, 0.12, 0.16), Vector3(0.13, 0.16, 0.14)], "toes": [-1.0, -0.95], "hips": Vector3(-0.04, 0.0, 0.0),
			"chest": Vector3(-0.04, 0.0, 0.0), "head": Vector3(0.12, 0.0, 0.0), "hands": [Vector3(-0.50, 1.64, -0.16), Vector3(0.50, 1.64, -0.16)]},
		{"feet": [Vector3(-0.15, 0.40, -0.20), Vector3(0.15, 0.34, -0.06)], "toes": [-0.40, -0.50], "hips": Vector3(0.10, 0.0, 0.0),
			"chest": Vector3(-0.26, 0.0, 0.0), "head": Vector3(-0.02, 0.0, 0.0), "hands": [Vector3(-0.58, 1.34, -0.20), Vector3(0.58, 1.34, -0.20)]},
		{"feet": [Vector3(-0.16, 0.06, -0.12), Vector3(0.17, 0.10, 0.02)], "toes": [0.05, -0.10], "hips": Vector3(0.04, 0.0, 0.0),
			"chest": Vector3(-0.12, 0.0, 0.0), "head": Vector3(-0.18, 0.0, 0.0), "hands": [Vector3(-0.58, 1.54, -0.10), Vector3(0.58, 1.54, -0.10)]}]}
## Dans l'eau, de « from » à « deep » (m au-dessus des pieds) : les genoux montent pour sortir
## les pieds (lift) tant qu'elle n'atteint pas « out », puis les jambes poussent ; le buste se
## penche (lean), les épaules tirent (twist, roll), les mains restent au sec : bout avant et bout
## arrière de leur balancement ; carry : l'arme tenue d'autant plus haut.
const WADE := {"from": 0.12, "out": 0.55, "deep": 0.95, "lift": 0.26, "drag": 0.10, "lean": -0.16, "twist": 0.17, "roll": 0.05,
		"hands": [Vector3(0.36, 1.38, -0.32), Vector3(0.52, 1.25, 0.06)], "carry": 0.20, "smooth": 4.0}
## Nage : corps couché vers l'avant, brasse.
const SWIM := {"lean": -0.95, "pelvis": -0.75, "head": 0.30, "speed": 4.2, "kick": 0.20,
		"near": Vector3(0.10, 1.30, -0.28), "far": Vector3(0.12, 1.62, -0.42), "wide": Vector3(0.50, 1.44, -0.05)}
## En selle : mains aux rênes, le corps suit le galop.
## seat : le bassin est posé sur la selle, tant au-dessus de la hauteur de selle des règles (m).
const SADDLE := {"hand": Vector3(0.11, 1.03, -0.36), "lean": -0.03, "smooth": 7.0, "seat": 0.10}
## En selle, par allure de la monture (GAITS de beast_motion.gd ; « walk » sinon). lean : buste
## penché (rad, < 0 en avant) ; post : il se lève de la selle (m) et cycle : tant de fois par
## tour de pattes ; stand : il reste soulevé (m) ; rock : le bassin bascule d'avant en arrière
## (rad) ; sway : roulis du bassin (rad) ; give : les mains suivent l'encolure (m) ; follow :
## part du tangage de la monture que prend le bassin, le buste restant droit.
const RIDE := {
	"walk": {"lean": -0.03, "post": 0.0, "cycle": 2.0, "stand": 0.0, "rock": 0.035, "sway": 0.05, "give": 0.02, "follow": 0.8},
	"trot": {"lean": -0.10, "post": 0.06, "cycle": 1.0, "stand": 0.01, "rock": 0.03, "sway": 0.015, "give": 0.012, "follow": 0.8},
	"gallop": {"lean": -0.40, "post": 0.03, "cycle": 1.0, "stand": 0.07, "rock": 0.10, "sway": 0.0, "give": 0.07, "follow": 0.6},
	# Allures qu'aucune monture n'a encore (beast_manners.gd) : prêtes pour un ours ou un loup sellé.
	"amble": {"lean": -0.04, "post": 0.0, "cycle": 2.0, "stand": 0.0, "rock": 0.035, "sway": 0.09, "give": 0.02, "follow": 0.8},
	"dash": {"lean": -0.45, "post": 0.03, "cycle": 1.0, "stand": 0.08, "rock": 0.12, "sway": 0.0, "give": 0.07, "follow": 0.55},
}
## Sans monture connue (seat vide) : allure devinée à la vitesse [m/s, allure], tours par mètre.
## Assis sur la charrette du convoi (« seated » : la sorte de place) : le bassin descend sur le banc,
## les pieds sont posés devant. hips : abaissement du bassin (m) ; foot, knee, hand : côté droit, l'autre
## en miroir. Le conducteur tient les rênes, le passager pose les mains sur ses cuisses.
const SEATS := {
	"driver": {"hips": -0.30, "lean": -0.04, "foot": Vector3(0.14, 0.04, -0.46), "knee": Vector3(0.25, 1.0, -0.6),
			"hand": Vector3(0.09, 0.80, -0.40), "tug": 0.015},
	"passenger": {"hips": -0.30, "lean": 0.06, "foot": Vector3(0.17, 0.04, -0.42), "knee": Vector3(0.3, 1.0, -0.6),
			"hand": Vector3(0.17, 0.66, -0.24), "tug": 0.0},
}
## En selle, le bassin et les jambes restent tournés comme la monture ; le buste pivote vers le regard et
## se penche un peu de ce côté (side : roulis, fore : en avant, en radians à angle droit).
const LOOK_LEAN := {"side": 0.16, "fore": 0.08}
const RIDE_GUESS := {"paces": [[7.0, "gallop"], [3.0, "trot"], [0.0, "walk"]], "turns": 0.38}
## Tourner sur place : le corps tourne au-dessus de pieds qui restent où ils sont. Quand l'un est de
## travers de plus de « slack » (rad), il fait un petit pas : seconds, lift (hauteur, m), toe (pointe
## baissée, rad), lead (il se pose d'avance du chemin que le corps fera en tant de secondes) ; hurry :
## le pas presse d'autant par rad/s, pour que le pied ne soit jamais semé ; most : jamais plus de
## travers (rad) ; weight : le poids passe sur l'autre jambe (m) ; hips : le bassin garde cette part
## du retard des pieds ; below : seulement sous cette allure (m/s) ; other : l'autre pied commence s'il est
## plus de travers d'autant (rad) ; ahead : le pas devance le corps d'au plus tant (rad) ; release : en
## marchant, les pieds reviennent droit à cette vitesse (par seconde).
const PIVOT := {"slack": 0.50, "seconds": 0.26, "lift": 0.075, "toe": -0.30, "lead": 0.12, "hurry": 0.45, "most": 1.1,
		"weight": 0.035, "hips": 0.5, "below": 0.6, "other": 0.05, "ahead": 0.4, "release": 14.0}
## Sur une pente (m par m, footing.gd) : les pieds la suivent jusqu'à « most », le bassin descend de
## cette part (give) vers le plus bas des deux, et le buste se penche vers le haut de la côte (lean).
const SLOPE := {"most": 0.65, "give": 0.85, "lean": 0.35, "smooth": 12.0}
## Une allure à soi (gaits.gd). hips : le bassin prend cette part du dos voûté, et recule (back, m par rad)
## pour garder l'équilibre ; plumb : les bras pendent d'autant ; calm : ce qu'il en perd en courant ou en
## garde. Boiter : sur la jambe raide, le corps descend (dip, m) et se penche (lurch, rad), et ce pied se
## pose moins loin devant (short, m).
const BEAR := {"hips": 0.3, "back": 0.2, "plumb": 0.85, "calm": 0.45, "dip": 0.05, "lurch": 0.12, "short": 0.09}
## Une lance portée debout touche le sol : clear : son talon passe à tant du sol en marche (m) ; near : à
## l'arrêt, il s'y pose s'il en est à moins (m) ; upright : à partir de quand elle est debout (cosinus).
const BUTT := {"clear": 0.07, "near": 0.16, "upright": [0.7, 0.9]}
## Jupes, manteaux et capes : ils traînent avec la vitesse (drag, m par m et par m/s), un départ ou un arrêt
## les lance (kick, par m/s gagné ou perdu), puis leur ressort (spring.gd : quick, loose) les ramène ; most :
## au plus.
const CLOTH := {"drag": 0.028, "kick": 0.85, "quick": 7.5, "loose": 0.62, "most": 0.5}
const PICKUP := 26.0       ## m/s² : l'allure affichée rejoint la vitesse sans à-coup
const TURN_SPEED := 20.0   ## rad/s : demi-tour rapide mais continu
const CROUCH_BLEND := 0.15 ## secondes pour s'accroupir ou se relever
const READY_BLEND := 0.22

var phase := 0.0            ## tours de jambes ; pied gauche posé à 0, droit à 0,5
var gait := 0.0             ## allure affichée (m/s)
var crouch := 0.0           ## 0 debout à 1 accroupi
var ready := 0.0            ## 0 détendu à 1 en garde (combat_anim.gd le demande)
var want_ready := false
var air := 0.0
var land_left := 0.0
var leap := 0.0             ## 1 en plein grand saut
var wade := 0.0             ## 0 au sec, 1 de l'eau jusqu'à la taille
var swim := 0.0
var mounted := false
var saddle_twist := 0.0
## Ce que fait la selle (animal_view.gd, seat()) : rise, slide, pitch, roll, phase, pace, moving.
## Vide : l'allure est devinée à la vitesse.
var seat := {}
var glances := true         ## faux quand quelqu'un d'autre tourne sa tête
var manner: Dictionary = Gaits.PLAIN ## l'allure propre à cette personne
var arm := 1.0              ## longueur de ses bras, d'après ceux d'un humain
var swing := 0.0            ## balancement des bras, -1 à 1 : jambe gauche devant à 1
var run := 0.0              ## allure de 0 à 1

var _clock := 0.0
var _way := 0.0             ## vers où l'on va, par rapport au corps (0 devant, + à gauche)
var _hip_turn := 0.0
var _back := 1.0            ## 1 en avançant, -1 à reculons
var _velocity := Vector3.ZERO
var _push := Vector3.ZERO
var _bank := 0.0
var _cloth := Vector2.ZERO  ## de combien l'étoffe traîne derrière (m par m), et à quelle vitesse
var _fall := 0.0
var _impact := 0.0          ## violence de la dernière réception, 0 à 1
var _rise := 0.0            ## vitesse verticale montrée (m/s)
var _leap_keys: Array = LEAP.still
var _mirrored := false      ## ce saut-là part de l'autre jambe
var _depth := 0.0           ## eau au-dessus des pieds (m)
var _slope := Vector3.ZERO  ## relief sous lui (footing.gd, under)
var _pivot: Array[float] = [0.0, 0.0]        ## de combien chaque pied posé est de travers (rad, + à gauche)
var _pivot_from: Array[float] = [0.0, 0.0]
var _pivot_step: Array[float] = [-1.0, -1.0] ## part du petit pas qui le remet droit ; -1 : posé
var _mount_speed := 0.0
var _ride_turns := 0.0      ## tours de pattes devinés, sans monture connue
var _ride_now := {}         ## réglages de RIDE, fondus d'une allure à l'autre
var seated := ""            ## assis sur une charrette : une clé de SEATS, "" sinon


## seed : pour que tous ne respirent pas ensemble.
func start(seed_value: float) -> void:
	_clock = seed_value * 1.37
	phase = fposmod(seed_value * 0.37, 1.0)


## now : { velocity (m/s, repère du modèle), turn (rad/s, + à gauche) } et, si besoin,
## crouched, airborne, leaping, swimming, mounted (bool), saddle_twist (rad), fall (m/s vers le
## bas), depth (m d'eau au-dessus des pieds), slope (Footing.under).
func advance(delta: float, now: Dictionary) -> void:
	if delta <= 0.0:
		return
	_clock += delta
	var velocity: Vector3 = now.get("velocity", Vector3.ZERO)
	velocity.y = 0.0
	mounted = now.get("mounted", false)
	saddle_twist = now.get("saddle_twist", 0.0)
	seated = now.get("seated", "")
	var speed := velocity.length()
	_mount_speed = speed if mounted else 0.0
	if mounted:
		_ride_turns += delta * _mount_speed * float(RIDE_GUESS.turns)
		_ride_blend(delta, seat.get("pace", _guess_pace()))
	var afoot := 0.0 if mounted else speed
	gait = move_toward(gait, afoot, delta * PICKUP)
	run = clampf(gait / RUN, 0.0, 1.0)
	var smooth := 1.0 - exp(-delta * float(LEAN.smooth))
	if not mounted:
		var push := (velocity - _velocity) / delta
		_push = _push.lerp(push.limit_length(30.0), smooth)
	_cloth.y += clampf(_velocity.z - velocity.z, -8.0, 8.0) * float(CLOTH.kick)
	_cloth = Spring.pull(_cloth, -velocity.z * float(CLOTH.drag), CLOTH.quick, CLOTH.loose, delta)
	_velocity = velocity
	_bank = lerpf(_bank, clampf(float(now.get("turn", 0.0)) * float(LEAN.turn) * run,
			-float(LEAN.turn_max), float(LEAN.turn_max)), smooth)
	if speed > 0.3 and not mounted:
		var way := atan2(-velocity.x, -velocity.z)
		_way = lerp_angle(_way, way, 1.0 - exp(-delta * 14.0)) if gait > 0.5 else way
		var backward := absf(_way) > BACKWARD
		_back = -1.0 if backward else 1.0
		var toward := wrapf(_way + PI, -PI, PI) if backward else _way
		_hip_turn = lerp_angle(_hip_turn, clampf(toward, -HIP_TURN, HIP_TURN), smooth)
		phase = fposmod(phase + delta * cadence(gait) * float(manner.quick), 1.0)
	else:
		_hip_turn = lerp_angle(_hip_turn, 0.0, smooth)
	crouch = 0.0 if mounted else move_toward(crouch, 1.0 if now.get("crouched", false) else 0.0, delta / CROUCH_BLEND)
	ready = move_toward(ready, 1.0 if want_ready and not mounted else 0.0, delta / READY_BLEND)
	swim = move_toward(swim, 1.0 if now.get("swimming", false) else 0.0, delta / 0.25)
	var leaping: bool = now.get("leaping", false) and not mounted
	var airborne: bool = now.get("airborne", false) or leaping
	var fall: float = now.get("fall", 0.0)
	land_left = maxf(land_left - delta, 0.0)
	if not airborne and _fall > float(LAND.fall) and not mounted:
		_impact = clampf(inverse_lerp(float(LAND.fall), float(LAND.hard), _fall), 0.0, 1.0)
		land_left = lerpf(LAND.seconds[0], LAND.seconds[1], _impact)
	# Vu de loin, il touche un peu avant qu'on l'apprenne : sa chute reste un instant en mémoire.
	_fall = maxf(fall, _fall - delta * float(LAND.forget)) if airborne else 0.0
	air = move_toward(air, 1.0 if airborne and not mounted else 0.0, delta / float(AIR.blend))
	if leaping and leap <= 0.0:
		_leap_keys = LEAP.run if speed > float(LEAP.run_from) else LEAP.still
		_mirrored = phase < 0.5 # le pied gauche est au sol : c'est lui qui pousse
		_rise = -fall
	_rise = lerpf(_rise, -fall, 1.0 - exp(-delta * float(LEAP.smooth)))
	leap = move_toward(leap, 1.0 if leaping else 0.0, delta / float(LEAP.blend))
	_depth = move_toward(_depth, 0.0 if mounted or airborne else float(now.get("depth", 0.0)), delta * float(WADE.smooth))
	wade = smoothstep(float(WADE.from), float(WADE.deep), _depth) * (1.0 - swim)
	_slope = _slope.lerp((now.get("slope", Vector3.ZERO) as Vector3) * (1.0 - swim), 1.0 - exp(-delta * float(SLOPE.smooth)))
	_turn_feet(delta, float(now.get("turn", 0.0)), gait < float(PIVOT.below) and not (airborne or mounted or swim > 0.0))
	swing = cos((phase - 0.02) * TAU) * minf(gait / 2.0, 1.0)


## Les pieds quand le corps tourne : posés, ils restent tournés comme avant ; trop de travers, l'un
## puis l'autre fait un petit pas, d'abord celui du côté où l'on tourne.
func _turn_feet(delta: float, turn: float, planted: bool) -> void:
	if not planted:
		for i in 2:
			_pivot[i] = lerpf(_pivot[i], 0.0, 1.0 - exp(-delta * float(PIVOT.release)))
			_pivot_step[i] = -1.0
		return
	var most := float(PIVOT.most)
	for i in 2:
		_pivot[i] = clampf(_pivot[i] - turn * delta, -most, most)
		_pivot_from[i] = clampf(_pivot_from[i] - turn * delta, -most, most)
	if _pivot_step[0] < 0.0 and _pivot_step[1] < 0.0:
		var first := 0 if turn > 0.0 else 1
		if absf(_pivot[1 - first]) > absf(_pivot[first]) + float(PIVOT.other):
			first = 1 - first
		if absf(_pivot[first]) > float(PIVOT.slack):
			_pivot_step[first] = 0.0
			_pivot_from[first] = _pivot[first]
	for i in 2:
		if _pivot_step[i] < 0.0:
			continue
		_pivot_step[i] += delta / float(PIVOT.seconds) * (1.0 + absf(turn) * float(PIVOT.hurry))
		var ahead := clampf(turn * float(PIVOT.lead), -float(PIVOT.ahead), float(PIVOT.ahead))
		_pivot[i] = lerpf(_pivot_from[i], ahead, smoothstep(0.0, 1.0, _pivot_step[i]))
		if _pivot_step[i] >= 1.0:
			_pivot_step[i] = -1.0


## Derniers réglages d'une pose, une fois l'arme et les coups posés (combat_anim.gd) : sur place, les
## pieds ne tournent pas avec le corps ; partout, ils suivent la pente.
func stand(p: BodyPose) -> void:
	if p.ride or seated != "":
		return
	var still := (1.0 - minf(gait / 1.2, 1.0)) * (1.0 - air)
	for i in 2:
		var by := pivot(i)
		p.feet[i] = p.feet[i].rotated(Vector3.UP, by)
		p.foot_turn[i].y += by
		p.hips.y += by * 0.5 * float(PIVOT.hips)
		if _pivot_step[i] >= 0.0:
			var up := sin(PI * minf(_pivot_step[i], 1.0)) * still
			p.feet[i].y += float(PIVOT.lift) * up
			p.foot_turn[i].x += float(PIVOT.toe) * up
			p.hips_at.x += float(PIVOT.weight) * up * (1.0 if i == 0 else -1.0)
	if _slope.length_squared() < 0.0004 or air >= 1.0:
		return
	var climb := _climb()
	var tilt := Basis(Quaternion(Vector3.UP, Vector3(-climb.x, 1.0, -climb.y).normalized()))
	var low := 0.0
	for i in 2:
		var rise := rise_at(p.feet[i])
		p.feet[i].y += rise
		p.foot_turn[i] = (tilt * Basis.from_euler(p.foot_turn[i], EULER_ORDER_XYZ)).get_euler(EULER_ORDER_XYZ)
		low = minf(low, rise)
	low *= float(SLOPE.give)
	p.hips_at.y += low # les bras et l'arme suivent : ils sont vus du buste


## Une arme portée debout, à « butt » mètres sous la main : son talon se pose au sol à l'arrêt et s'en écarte
## en marche, au lieu de passer dessous ou de flotter. La main la tient un peu plus haut ou plus bas (slide).
func plant(p: BodyPose, butt: float) -> void:
	if p.ride or seated != "":
		return
	var trunk := BodyRig.trunk(p.hips_at, p.chest)
	var down := trunk.basis * p.weapon.z
	var k := smoothstep(float(BUTT.upright[0]), float(BUTT.upright[1]), -down.y) * (1.0 - air) * (1.0 - swim)
	if k <= 0.0:
		return
	var end := trunk * p.hands[1] + down * (butt + p.slide)
	var moving := minf(gait, 1.0)
	var low := rise_at(end) + float(BUTT.clear) * moving - end.y
	if low < 0.0:
		low *= (1.0 - smoothstep(float(BUTT.near) * 0.5, float(BUTT.near), -low)) * (1.0 - moving)
	p.slide += low / down.y * k


## La pente qu'il suit : montée vers la droite et vers l'arrière (m par m), bosse sous lui (m).
func _climb() -> Vector3:
	var most := float(SLOPE.most)
	return Vector3(clampf(_slope.x, -most, most), clampf(_slope.y, -most, most), _slope.z) * (1.0 - air)


## Hauteur du relief à cet endroit, vu du corps (m) : sous un pied, sous le bout d'un bâton.
func rise_at(at: Vector3) -> float:
	var climb := _climb()
	return climb.x * at.x + climb.y * at.z + climb.z


## De combien un pied posé reste en arrière du corps qui tourne sur place (rad).
func pivot(i: int) -> float:
	return _pivot[i] * (1.0 - minf(gait / 1.2, 1.0)) * (1.0 - air)


static func cadence(speed: float) -> float:
	return float(STEP.cadence) + speed * float(STEP.cadence_speed)


## Où est un pied dans son pas (0 à 1) à cette vitesse : { along (m, + devant), lift (m),
## pitch (rad), planted }. Pied au sol, il recule exactement à la vitesse du corps. quick : part de la
## cadence commune (gaits.gd).
static func step_at(at: float, speed: float, reach: float, lift: float, quick := 1.0) -> Dictionary:
	var length := speed / (cadence(speed) * quick) # chemin du corps pendant un tour
	var duty := clampf(reach / maxf(length, 0.01), float(STEP.duty[0]), float(STEP.duty[1]))
	var span := length * duty
	var front := span * float(STEP.front)
	var strength := clampf(speed / 2.5, 0.0, 1.0)
	if at < duty:
		var k := at / duty
		return {"along": front - span * k, "lift": 0.0, "planted": true,
				"pitch": strength * (float(STEP.heel) * maxf(1.0 - k * 4.0, 0.0) - float(STEP.toe) * smoothstep(0.55, 1.0, k))}
	var t := (at - duty) / (1.0 - duty)
	# Le talon remonte vite derrière, puis le genou passe devant et le pied se déroule.
	return {"along": lerpf(front - span, front, t * t * (3.0 - 2.0 * t)), "planted": false,
			"lift": lift * sin(PI * pow(t, 0.72)),
			"pitch": strength * lerpf(-lerpf(float(STEP.toe), float(STEP.tuck), sin(PI * minf(t * 1.4, 1.0))), float(STEP.heel), smoothstep(0.35, 1.0, t))}


func _of(pair: Array) -> float:
	return lerpf(pair[0], pair[1], run)


## Remplit toute la pose : le corps, les pieds et des mains libres.
func fill(p: BodyPose) -> void:
	var moving := minf(gait / 1.2, 1.0)
	var still := 1.0 - moving
	var breath := sin(_clock * float(IDLE.breath_speed))
	var shift := sin(_clock * float(IDLE.shift_speed))
	# Bassin et buste.
	var sided := cos((phase - 0.02) * TAU) * moving # + : jambe gauche devant
	var bounce := cos((phase - 0.10) * 2.0 * TAU) * moving # 1 : au plus bas, jambe d'appui pliée
	var weight := sin((phase + 0.02) * TAU) * moving # + : appui sur la jambe gauche
	var roll := float(manner.roll)
	var twist := float(manner.twist)
	p.hips_at = Vector3(-weight * _of(TRUNK.sway) * roll + shift * float(IDLE.shift) * still * (1.0 - ready),
			-_of(TRUNK.drop) * moving - _of(TRUNK.bob) * float(manner.bob) * bounce - float(IDLE.drop) * still, 0)
	var lean := _of(TRUNK.lean) * moving * _back
	p.hips = Vector3(-_of(TRUNK.pelvis) * moving * _back, _hip_turn - sided * _of(TRUNK.yaw) * twist * _back,
			-weight * _of(TRUNK.roll) * roll + shift * float(IDLE.shift_roll) * still * (1.0 - ready))
	p.chest = Vector3(-lean + breath * float(IDLE.breath_lean) * (1.0 - run),
			_hip_turn * 0.25 + sided * _of(TRUNK.counter) * twist * _back,
			weight * _of(TRUNK.roll) * roll * 0.6 - shift * float(IDLE.shift_roll) * 0.7 * still)
	if wade > 0.0: # l'eau retient les jambes : le buste pousse, les épaules tirent
		p.chest += Vector3(float(WADE.lean), sided * float(WADE.twist), weight * float(WADE.roll)) * wade * moving
	p.chest.x += _slope.y * float(SLOPE.lean) * moving # vers le haut de la côte
	# Élan au départ, freinage à l'arrêt, virages.
	var push := (_push * float(LEAN.push)).limit_length(float(LEAN.push_max))
	p.chest += Vector3(push.z, 0, -push.x + _bank)
	p.hips += Vector3(push.z * 0.4, 0, _bank * 0.6)
	# La tête reste vers l'avant ; à l'arrêt, le regard se promène.
	p.head = Vector3(p.chest.x * 0.25, p.chest.y * 0.1, p.chest.z * 0.3)
	if glances:
		var wander := sin(_clock * float(IDLE.glance_speed)) * sin(_clock * 0.29 + 1.3)
		var look := signf(wander) * smoothstep(0.25, 0.65, absf(wander)) * float(IDLE.glance) * still * (1.0 - ready)
		p.head += Vector3(0, look, 0)
		p.chest.y += look * 0.18
	_fill_feet(p, moving, shift)
	_fill_hands(p, moving, breath)
	_bear(p, weight)
	p.grip_k = 0.0
	p.empty = 0.0
	p.slide = 0.0
	p.hang = Vector3(0, -1, clampf(_cloth.x, -float(CLOTH.most), float(CLOTH.most)))
	p.ride = mounted
	p.ride_twist = saddle_twist
	if ready > 0.0:
		_get_ready(p, still)
	if crouch > 0.0:
		_crouch(p)
	if air > 0.0:
		_fly(p)
	if leap > 0.0:
		_leap(p)
	if land_left > 0.0:
		var t := 1.0 - land_left / lerpf(LAND.seconds[0], LAND.seconds[1], _impact)
		# Fléchit vite, se relève doucement.
		var bend := sin(t / float(LAND.give) * PI * 0.5) if t < float(LAND.give) \
				else 0.5 + 0.5 * cos((t - float(LAND.give)) / (1.0 - float(LAND.give)) * PI)
		p.hips_at.y -= lerpf(LAND.drop[0], LAND.drop[1], _impact) * bend
		p.chest.x += lerpf(LAND.lean[0], LAND.lean[1], _impact) * bend
		p.head.x += 0.5 * absf(lerpf(LAND.lean[0], LAND.lean[1], _impact)) * bend # le regard reste devant
		for i in 2:
			p.hands[i] += (LAND.hands as Vector3) * Vector3(-1 if i == 0 else 1, 1, 1) * bend
	if swim > 0.0:
		_swim(p)
	if mounted:
		_ride(p)


## Ce que son allure à lui ajoute au corps : dos voûté ou cambré, tête, genoux, jambe raide. weight : appui
## sur la jambe gauche.
func _bear(p: BodyPose, weight: float) -> void:
	var stoop := float(manner.stoop) * (1.0 - float(BEAR.calm) * maxf(ready, run))
	var lame := maxf(-weight * signf(manner.limp), 0.0) * float(manner.limp)
	p.chest += Vector3(-stoop, 0, -float(BEAR.lurch) * lame)
	p.hips.x -= stoop * float(BEAR.hips)
	p.hips_at += Vector3(0, -float(manner.bend) * (1.0 - float(BEAR.calm) * run) - float(BEAR.dip) * absf(lame), sin(stoop) * float(BEAR.back))
	p.head += Vector3(manner.chin, 0, manner.tilt)
	var plumb := Basis(Vector3.RIGHT, stoop * float(BEAR.plumb))
	for i in 2:
		var shoulder := Body.SHOULDER * Vector3(-1 if i == 0 else 1, 1, 1)
		p.hands[i] = shoulder + plumb * (p.hands[i] - shoulder) * arm


func _fill_feet(p: BodyPose, moving: float, shift: float) -> void:
	var quick := float(manner.quick)
	var reach := lerpf(_of(STEP.reach), float(STEP.crouch_reach), crouch) / maxf(quick, 1.0)
	# En courant, le talon monte déjà jusqu'à la fesse : pas plus haut.
	var lift := lerpf(_of(STEP.lift), float(STEP.crouch_lift), crouch) * lerpf(manner.lift, minf(manner.lift, 1.0), run)
	var wide := float(manner.wide)
	if _depth > 0.0:
		lift += float(WADE.lift) * smoothstep(float(WADE.from), float(WADE.out), _depth)
		lift -= float(WADE.drag) * smoothstep(float(WADE.out), float(WADE.deep), _depth)
	var go := Vector3(-sin(_way), 0, -cos(_way))
	var aside := Basis(Vector3.UP, _hip_turn)
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var out := -side * float(manner.toes)
		var foot := (IDLE.stance[i] as Vector3) * Vector3(wide, 1, 1)
		var turn := Vector3(0, float(IDLE.toes[i]) + out, 0)
		if moving > 0.0:
			var step := step_at(fposmod(phase + 0.5 * i, 1.0), maxf(gait, 0.4), reach, lift, quick)
			var along := float(step.along) - float(BEAR.short) * maxf(float(manner.limp) * side, 0.0)
			var place := aside * Vector3(side * float(STEP.width) * wide * lerpf(1.0, 0.6, run), 0, 0) + go * along
			var pitch: float = step.pitch
			# Pointe baissée, le talon monte : la semelle reste au-dessus du sol.
			place.y = float(step.lift) + heel_rise(pitch if _back > 0.0 else -pitch * 0.4)
			foot = foot.lerp(place, moving)
			turn = turn.lerp(Vector3(pitch if _back > 0.0 else -pitch * 0.4, _hip_turn + out, 0), moving)
		p.feet[i] = foot
		p.foot_turn[i] = turn
	# Au repos, le talon de la jambe libre se soulève à peine.
	var free := smoothstep(0.5, 1.0, absf(shift)) * (1.0 - moving) * (1.0 - ready) * 0.18
	var light := 1 if shift < 0.0 else 0
	p.foot_turn[light].x -= free
	p.feet[light].y += heel_rise(-free)


## De combien monte la cheville quand le pied bascule sur sa pointe (ou son talon).
static func heel_rise(pitch: float) -> float:
	return 0.17 * sin(-pitch) if pitch < 0.0 else 0.06 * sin(pitch)


func _fill_hands(p: BodyPose, moving: float, breath: float) -> void:
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var mirror := Vector3(side, 1, 1)
		# Le bras va avec la jambe opposée ; il freine à chaque bout du balancement.
		var k := 0.5 + 0.5 * swing * side * float(manner.arms)
		var walk: Vector3 = (HAND.walk[1] as Vector3).lerp(HAND.walk[0], k)
		var fast: Vector3 = (HAND.run[1] as Vector3).lerp(HAND.run[0], k)
		fast.y -= 0.05 * sin(PI * k) # la main passe en bas de l'arc
		var at := (HAND.rest as Vector3) + Vector3(0.006, float(IDLE.breath_rise), 0) * breath
		at = at.lerp(walk.lerp(fast, smoothstep(0.35, 0.9, run)), moving)
		if wade > 0.0: # au-dessus de l'eau
			at = at.lerp((WADE.hands[1] as Vector3).lerp(WADE.hands[0], lerpf(0.5, k, moving)), wade)
		p.hands[i] = at * mirror
		p.poles[i] = ELBOW_BACK * mirror


## En garde : appuis larges et genoux pliés dès qu'on ne court plus.
func _get_ready(p: BodyPose, still: float) -> void:
	var k := ready * still
	var bounce := sin(_clock * float(READY.bounce_speed)) * float(READY.bounce)
	p.hips_at.y += (-float(READY.drop) + bounce) * k
	p.hips.y += float(READY.yaw) * k
	p.chest.y += float(READY.yaw) * k
	p.chest.x += float(READY.lean) * k
	for i in 2:
		var heel := float(READY.heel) if i == 1 else 0.0
		p.feet[i] = p.feet[i].lerp(READY.stance[i] + Vector3.UP * heel_rise(heel), k)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(heel, READY.toes[i], 0), k)


func _crouch(p: BodyPose) -> void:
	var k := crouch
	var still := 1.0 - minf(gait / 1.2, 1.0)
	# Ce que le dos penché fait déjà perdre à la tête, les genoux ne le font pas.
	var bow := (Body.NECK.y - Body.WAIST.y) * (1.0 - cos(float(CROUCH.lean)))
	p.hips_at.y = lerpf(p.hips_at.y, p.hips_at.y * 0.4 - (float(Rules.CROUCH_DROP) - bow), k)
	p.hips_at.z += float(CROUCH.back) * k
	p.chest.x += float(CROUCH.lean) * k
	p.hips.x += float(CROUCH.pelvis) * k
	p.head.x += float(CROUCH.head) * k
	for i in 2:
		var heel := float(CROUCH.heel) if i == 1 else 0.0
		p.feet[i] = p.feet[i].lerp(CROUCH.stance[i] + Vector3.UP * heel_rise(heel), k * still)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(heel, CROUCH.toes[i], 0), k * still)
		p.hands[i] += Vector3(0, 0.10, -0.12) * k


func _fly(p: BodyPose) -> void:
	p.chest.x = lerpf(p.chest.x, float(AIR.lean), air)
	for i in 2:
		var mirror := Vector3(-1 if i == 0 else 1, 1, 1)
		p.feet[i] = p.feet[i].lerp(AIR.feet[i], air)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(AIR.toes, 0, 0), air)
		p.hands[i] = p.hands[i].lerp((AIR.hands as Vector3) * mirror, air)


## Le grand saut : la courbe passe par les quatre poses, sans s'arrêter à aucune.
func _leap(p: BodyPose) -> void:
	var at: Array = LEAP.at
	var n := 0
	while n < at.size() - 2 and _rise < float(at[n + 1]):
		n += 1
	var k := clampf(inverse_lerp(float(at[n]), float(at[n + 1]), _rise), 0.0, 1.0)
	var mirror := Vector3(-1, 1, 1) if _mirrored else Vector3.ONE
	var turned := Vector3(1, -1, -1) if _mirrored else Vector3.ONE
	p.hips = p.hips.lerp(_through("hips", -1, n, k) * turned, leap)
	p.chest = p.chest.lerp(_through("chest", -1, n, k) * turned, leap)
	p.head = p.head.lerp(_through("head", -1, n, k), leap)
	p.hips_at = p.hips_at.lerp(Vector3.ZERO, leap)
	for i in 2:
		var j := 1 - i if _mirrored else i
		p.feet[i] = p.feet[i].lerp(_through("feet", j, n, k) * mirror, leap)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(_through("toes", j, n, k).x, 0, 0), leap)
		p.hands[i] = p.hands[i].lerp(_through("hands", j, n, k) * mirror, leap)


## Une grandeur du grand saut entre les poses n et n + 1 ; side : gauche ou droite, -1 : le corps.
func _through(name: String, side: int, n: int, k: float) -> Vector3:
	var four: Array[Vector3] = []
	for m in [maxi(n - 1, 0), n, n + 1, mini(n + 2, _leap_keys.size() - 1)]:
		var value: Variant = _leap_keys[m][name] if side < 0 else _leap_keys[m][name][side]
		four.append(value if value is Vector3 else Vector3(value, 0, 0))
	return four[1].cubic_interpolate(four[2], four[0], four[3], k)


func _swim(p: BodyPose) -> void:
	var stroke := _clock * float(SWIM.speed)
	p.chest = p.chest.lerp(Vector3(SWIM.lean, 0, 0), swim)
	p.hips = p.hips.lerp(Vector3(SWIM.pelvis, 0, 0), swim)
	p.head = p.head.lerp(Vector3(SWIM.head, 0, 0), swim)
	# Brasse : les mains filent devant, s'écartent en tirant, reviennent sous le menton.
	var t := fposmod(stroke / TAU, 1.0) * 3.0
	var path: Array = [SWIM.near, SWIM.far, SWIM.wide, SWIM.near]
	var part := mini(int(t), 2)
	var at := (path[part] as Vector3).lerp(path[part + 1], smoothstep(0.0, 1.0, t - part))
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		p.hands[i] = p.hands[i].lerp(at * Vector3(side, 1, 1), swim)
		p.poles[i] = p.poles[i].lerp(Vector3(side, -0.6, 0.2), swim)
		var kick := sin(stroke * 2.0 + PI * i) * float(SWIM.kick)
		p.feet[i] = p.feet[i].lerp(Vector3(side * 0.12, 0.30 + kick, 0.42 - absf(kick) * 0.3), swim)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(-1.2, 0, 0), swim)


## Assis : les jambes se posent comme à pied (cinématique inverse), pieds devant.
func _sit_down(p: BodyPose) -> void:
	var at: Dictionary = SEATS[seated]
	var moving: float = clampf(_mount_speed, 0.0, 1.0)
	var jolt: float = sin(_ride_turns * TAU * 2.0) * moving # les cahots du chemin
	p.ride = false
	p.hips = Vector3.ZERO
	p.hips_at = Vector3(0, float(at.hips) + jolt * 0.012, 0)
	p.chest = Vector3(float(at.lean) + jolt * 0.015, 0, sin(_ride_turns * TAU) * 0.02 * moving)
	p.head = Vector3(-p.chest.x * 0.5, p.head.y, 0)
	for i in 2:
		var side := Vector3(-1 if i == 0 else 1, 1, 1)
		p.feet[i] = (at.foot as Vector3) * side
		p.foot_turn[i] = Vector3.ZERO
		p.knees[i] = (at.knee as Vector3) * side
		p.hands[i] = (at.hand as Vector3) * side + Vector3(0, p.hips_at.y - float(at.hips), jolt * float(at.tug))
		p.poles[i] = Vector3(side.x, -0.5, 0.6)


func _ride(p: BodyPose) -> void:
	if seated != "":
		_sit_down(p)
		return
	var on := seat
	if on.is_empty():
		on = {"rise": 0.0, "slide": 0.0, "pitch": 0.0, "roll": 0.0, "phase": _ride_turns, "moving": clampf(_mount_speed, 0.0, 1.0)}
	if _ride_now.is_empty():
		_ride_blend(0.0, on.get("pace", _guess_pace()))
	var moving: float = on.moving
	var turns: float = float(on.phase) * TAU
	var style: Dictionary = _ride_now
	var up: float = (0.5 - 0.5 * cos(turns * float(style.cycle))) * float(style.post) + float(style.stand)
	var rock: float = sin(turns * float(style.cycle) - 0.6) * float(style.rock) * moving
	var sway: float = sin(turns) * float(style.sway) * moving
	var pitch: float = float(on.pitch) * float(style.follow)
	p.hips = Vector3(pitch + rock, 0, float(on.roll) + sway)
	p.hips_at = Vector3(0, float(SADDLE.seat) + float(on.rise) + up * moving, on.slide)
	p.chest.x = lerpf(float(SADDLE.lean), float(style.lean), moving) - (pitch + rock) * 0.6
	p.chest.z = -(float(on.roll) + sway) * 0.7
	p.hips.y = saddle_twist
	var turned := sin(clampf(-saddle_twist, -PI * 0.5, PI * 0.5)) # + : vers la gauche
	p.chest.z += turned * float(LOOK_LEAN.side)
	p.chest.x -= absf(turned) * float(LOOK_LEAN.fore)
	p.head = Vector3(-p.chest.x * 0.35, p.head.y, sway * 0.3)
	var give: float = sin(turns * float(style.cycle) - 0.9) * float(style.give) * moving
	for i in 2:
		p.hands[i] = (SADDLE.hand as Vector3) * Vector3(-1 if i == 0 else 1, 1, 1) \
				+ Vector3(0, float(SADDLE.seat) + float(on.rise) + up * moving * 0.4, float(on.slide) - give)


func _guess_pace() -> String:
	for step: Array in RIDE_GUESS.paces:
		if _mount_speed >= float(step[0]):
			return step[1]
	return "walk"


## Fond les réglages de selle vers ceux de l'allure « pace ».
func _ride_blend(delta: float, pace: String) -> void:
	var want: Dictionary = RIDE.get(pace, RIDE.walk)
	if _ride_now.is_empty():
		_ride_now = want.duplicate()
	for key: String in want:
		_ride_now[key] = lerpf(_ride_now[key], want[key], minf(delta * float(SADDLE.smooth), 1.0))
