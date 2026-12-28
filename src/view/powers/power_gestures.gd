extends RefCounted
## Gestes des pouvoirs, communs au joueur et aux autres : l'élan du Dash, l'incantation et le
## lancer de la boule de feu, la prière à un autel. Les poses sont des données, dans les
## repères de gestures.gd ; combat_anim.gd appelle advance() puis apply(), après la marche et
## la tenue de l'arme.

const BodyPose := preload("res://src/view/body_pose.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Rules := preload("res://src/game/rules.gd")

## Dash : le corps se jette dans le sens de la course, un pied loin devant, l'autre tendu
## derrière, les bras à la traîne. lean, hips, head : penchés (rad) ; front, back : pas (m) ;
## enter, leave : fondus (s).
const DASH := {"lean": 0.66, "hips": 0.34, "head": 0.16, "drop": -0.17, "slip": 0.08, "front": 0.46, "back": 0.50,
		"lift": 0.05, "drag": 0.12, "toes": -0.75, "hands": Vector3(0.40, 1.10, 0.0), "sweep": 0.36,
		"enter": 0.05, "leave": 0.15}

## Incantation : la main gauche, ouverte, porte la flamme et s'arme derrière l'épaule ;
## chaque réglage va de [début, fin]. Puis « throw » : elle la lance devant.
const CAST := {"enter": 0.16, "leave": 0.20,
		"hand": [Vector3(-0.34, 1.24, -0.36), Vector3(-0.50, 1.60, -0.06)],
		"elbow": [Vector3(-0.6, -0.9, 0.2), Vector3(-0.9, -0.5, 0.5)],
		"chest": [Vector3(0.0, -0.10, 0.0), Vector3(0.10, 0.42, -0.06)],
		"head": [Vector3(0.0, 0.10, 0.0), Vector3(0.04, -0.06, 0.0)],
		"feet": [Vector3(-0.17, 0.0, -0.24), Vector3(0.19, 0.0, 0.22)], "drop": -0.08}
const THROW := {"seconds": 0.40, "reach": 0.09, "hold": 0.16, "hand": Vector3(-0.38, 1.45, -0.50),
		"elbow": Vector3(-0.5, -0.8, 0.0), "chest": Vector3(-0.20, -0.48, 0.05), "drop": -0.12}

## Prière : un genou en terre, la tête basse, l'arme plantée devant soi, les mains dessus.
## « down » : direction d'une lame ; « up » : celle d'une hampe ou d'un arc.
const PRAY := {"enter": 0.38, "leave": 0.22, "drop": -0.41, "chest": Vector3(-0.17, 0, 0), "hips": Vector3(-0.05, 0, 0),
		"head": Vector3(-0.52, 0, 0), "feet": [Vector3(-0.15, 0.0, -0.27), Vector3(0.14, 0.03, 0.35)], "toes": [0.0, -1.2],
		"hands": [Vector3(-0.05, 1.22, -0.36), Vector3(0.05, 1.20, -0.36)], "elbow": Vector3(0.7, -0.8, 0.2),
		"down": Vector3(0.0, -1.0, 0.10), "up": Vector3(0.0, 1.0, -0.06), "breath": 0.012}

var casting := false        ## états du client, à jour avant advance()
var praying := false

var _dash := -1.0           ## secondes depuis le départ, -1 sinon
var _dash_dir := Vector3.FORWARD ## repère du modèle
var _dash_k := 0.0
var _cast := 0.0            ## secondes d'incantation
var _cast_k := 0.0
var _throw := -1.0
var _pray_k := 0.0
var _clock := 0.0


## dir : le sens du Dash dans le repère du modèle (-Z devant).
func play_dash(dir: Vector3) -> void:
	var flat := Vector3(dir.x, 0.0, dir.z)
	if flat.length_squared() < 0.0001:
		return
	_dash = 0.0
	_dash_dir = flat.normalized()


func dashing() -> bool:
	return _dash >= 0.0


## La part faite de l'incantation, de 0 à 1.
func charged() -> float:
	return clampf(_cast / float(PowerRules.POWERS.fire.cast), 0.0, 1.0)


func stop() -> void:
	casting = false
	praying = false
	_dash = -1.0
	_throw = -1.0
	_cast = 0.0
	_dash_k = 0.0
	_cast_k = 0.0
	_pray_k = 0.0


## broken : il vacille ou meurt, un geste en cours s'arrête là.
func advance(delta: float, broken: bool) -> void:
	_clock += delta
	if _dash >= 0.0:
		_dash += delta
		if _dash >= float(PowerRules.POWERS.dash.seconds) or broken:
			_dash = -1.0
	_dash_k = _ease(_dash_k, _dash >= 0.0, DASH, delta)
	if casting:
		_cast += delta
		_throw = -1.0
	elif _cast > 0.0:
		_throw = 0.0 if not broken and charged() > 0.6 else -1.0
		_cast = 0.0
		if _throw >= 0.0:
			_cast_k = 0.0 # le lancer prend la suite d'un coup : c'est un geste sec
	if _throw >= 0.0:
		_throw += delta
		if _throw >= float(THROW.seconds) or broken:
			_throw = -1.0
	_cast_k = _ease(_cast_k, casting and not broken, CAST, delta)
	_pray_k = _ease(_pray_k, praying and not broken, PRAY, delta)


static func _ease(now: float, on: bool, how: Dictionary, delta: float) -> float:
	return move_toward(now, 1.0 if on else 0.0, delta / float(how.enter if on else how.leave))


## Pose les gestes par-dessus la marche ; weapon : l'arme dessinée.
func apply(p: BodyPose, weapon: String) -> void:
	if _pray_k > 0.0:
		_kneel(p, weapon, smoothstep(0.0, 1.0, _pray_k))
	if _cast_k > 0.0:
		_gather(p, smoothstep(0.0, 1.0, _cast_k), smoothstep(0.0, 1.0, charged()))
	if _throw >= 0.0:
		var back := smoothstep(float(THROW.hold), float(THROW.seconds), _throw)
		_launch(p, smoothstep(0.0, float(THROW.reach), _throw), 1.0 - back)
	if _dash_k > 0.0:
		lunge(p, _dash_dir, smoothstep(0.0, 1.0, _dash_k))


## Le corps en plein Dash vers « dir » (repère du modèle).
static func lunge(p: BodyPose, dir: Vector3, k := 1.0) -> void:
	var how := DASH
	var tilt := Vector3(dir.z, 0.0, -dir.x) # penché vers où il va
	p.chest = p.chest.lerp(tilt * float(how.lean), k)
	p.hips = p.hips.lerp(tilt * float(how.hips), k)
	p.head = p.head.lerp(tilt * float(how.head), k)
	p.hips_at = p.hips_at.lerp(dir * float(how.slip) + Vector3.UP * float(how.drop), k)
	var first := 1 if dir.x > 0.3 else 0
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var leads := i == first
		var foot := Vector3(side * 0.13, how.lift if leads else how.drag, 0.0) + dir * (float(how.front) if leads else -float(how.back))
		p.feet[i] = p.feet[i].lerp(foot, k)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(0.0 if leads else float(how.toes) * absf(dir.z), 0, 0), k)
		var hand: Vector3 = (how.hands as Vector3) * Vector3(side, 1, 1) - dir * float(how.sweep)
		if i == 0: # la droite garde l'arme, à peine en retard
			p.hands[0] = p.hands[0].lerp(hand, k * (1.0 - p.grip_k))
		else:
			p.hands[1] = p.hands[1].lerp(hand, k * 0.45)


func _gather(p: BodyPose, k: float, share: float) -> void:
	p.grip_k *= 1.0 - k
	p.hands[0] = p.hands[0].lerp((CAST.hand[0] as Vector3).lerp(CAST.hand[1], share), k)
	p.poles[0] = p.poles[0].lerp((CAST.elbow[0] as Vector3).lerp(CAST.elbow[1], share), k)
	p.chest = p.chest.lerp((CAST.chest[0] as Vector3).lerp(CAST.chest[1], share), k)
	p.head = p.head.lerp((CAST.head[0] as Vector3).lerp(CAST.head[1], share), k)
	p.hips_at.y += float(CAST.drop) * k * share
	_stand(p, k * share)


func _launch(p: BodyPose, reach: float, k: float) -> void:
	p.grip_k *= 1.0 - k
	p.hands[0] = p.hands[0].lerp((CAST.hand[1] as Vector3).lerp(THROW.hand, reach), k)
	p.poles[0] = p.poles[0].lerp((CAST.elbow[1] as Vector3).lerp(THROW.elbow, reach), k)
	p.chest = p.chest.lerp((CAST.chest[1] as Vector3).lerp(THROW.chest, reach), k)
	p.hips_at.y += lerpf(CAST.drop, THROW.drop, reach) * k
	_stand(p, k)


## Appuis d'un lanceur, s'il ne marche pas.
func _stand(p: BodyPose, k: float) -> void:
	if p.ride:
		return
	for i in 2:
		var still := 1.0 - smoothstep(0.10, 0.35, absf(p.feet[i].z - 0.0))
		p.feet[i] = p.feet[i].lerp(CAST.feet[i], k * still)


func _kneel(p: BodyPose, weapon: String, k: float) -> void:
	var calm := sin(_clock * 1.6) * float(PRAY.breath)
	p.chest = p.chest.lerp((PRAY.chest as Vector3) + Vector3(calm, 0, 0), k)
	p.hips = p.hips.lerp(PRAY.hips, k)
	p.head = p.head.lerp((PRAY.head as Vector3) - Vector3(calm, 0, 0), k)
	p.hips_at = p.hips_at.lerp(Vector3.UP * float(PRAY.drop), k)
	p.grip_k *= 1.0 - k
	p.slide *= 1.0 - k
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		p.feet[i] = p.feet[i].lerp(PRAY.feet[i], k)
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(PRAY.toes[i], 0, 0), k)
		p.hands[i] = p.hands[i].lerp(PRAY.hands[i], k)
		p.poles[i] = p.poles[i].lerp((PRAY.elbow as Vector3) * Vector3(side, 1, 1), k)
	if weapon == "fists":
		return
	var blade: bool = Rules.WEAPONS.get(weapon, {}).get("blade", false)
	var held := Basis.looking_at(PRAY.down if blade else PRAY.up, Vector3.FORWARD if blade else Vector3.BACK)
	p.weapon = p.weapon.slerp(held, k)
	p.fist_axis = p.fist_axis.lerp(-held.z, k)
