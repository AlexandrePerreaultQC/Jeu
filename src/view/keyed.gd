extends RefCounted
## Des poses données instant par instant : ce qu'ont en commun celui qui s'effondre (collapse.gd) et
## celui qui se couche (slumber.gd). Calcul seul.
##
## Une grandeur est une liste d'instants : [secondes, valeur], ou [secondes, valeur, HIT] quand elle
## touche le sol : elle y arrive en tombant et s'arrête net. Avant le premier, elle part d'où elle est.
## Tout s'écrit d'un seul côté ; l'autre est en miroir (_mirror).

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyRig := preload("res://src/view/body_rig.gd")

const HIT := true
const LYING := PI * 0.5
const PALM := 0.045  ## une main posée est à cette hauteur (m)
const ELBOW := 0.055 ## un coude posé, à celle-ci

var _mirror := 1.0


## Une grandeur à l'instant t : elle part de « first », arrivée au repos à la dernière clé.
static func spot(keys: Array, first: Vector3, t: float) -> Vector3:
	var n := 0
	while n < keys.size() and float(keys[n][0]) < t:
		n += 1
	if n >= keys.size():
		return keys[-1][1]
	var t0: float = keys[n - 1][0] if n > 0 else 0.0
	var a: Vector3 = keys[n - 1][1] if n > 0 else first
	var b: Vector3 = keys[n][1]
	var span := float(keys[n][0]) - t0
	var s := clampf((t - t0) / span, 0.0, 1.0)
	# Vitesses aux deux bouts : nulles au départ, au repos et juste après un choc ; en tombant vers un
	# choc, il accélère jusqu'au sol.
	var leave := Vector3.ZERO
	if n > 0 and keys[n - 1].size() < 3:
		leave = (b - (keys[n - 2][1] if n > 1 else first)) / (float(keys[n][0]) - (float(keys[n - 2][0]) if n > 1 else 0.0))
	var land := Vector3.ZERO
	if keys[n].size() > 2:
		land = (b - a) / span * 1.8
	elif n + 1 < keys.size():
		land = ((keys[n + 1][1] as Vector3) - a) / (float(keys[n + 1][0]) - t0)
	var s2 := s * s
	var s3 := s2 * s
	return a * (2.0 * s3 - 3.0 * s2 + 1.0) + b * (3.0 * s2 - 2.0 * s3) + (leave * (s3 - 2.0 * s2 + s) + land * (s3 - s2)) * span


## Une main ne passe pas sous le sol. trunk : la place du buste dans le modèle.
static func above(trunk: Transform3D, hand: Vector3) -> Vector3:
	var at := trunk * hand
	at.y = maxf(at.y, PALM)
	return trunk.affine_inverse() * at


## Vers où pointe un coude pour qu'il ne passe pas sous le sol non plus. hand, pole : vus du buste.
static func elbow_above(trunk: Transform3D, i: int, hand: Vector3, pole: Vector3) -> Vector3:
	var shoulder := trunk * (Body.SHOULDER * Vector3(-1.0 if i == 0 else 1.0, 1, 1))
	var arm := trunk * hand - shoulder
	var along := arm.normalized()
	var out := (trunk.basis * pole).slide(along).normalized()
	var up := Vector3.UP.slide(along)
	var round := sqrt(maxf(Body.ELBOW.length_squared() - arm.length_squared() * 0.25, 0.0)) # le cercle où il tourne
	if round < 0.02 or up.length() < 0.1:
		return pole
	var least := (ELBOW - shoulder.y - arm.y * 0.5) / (round * up.length())
	up = up.normalized()
	var rise := out.dot(up)
	if rise >= least:
		return pole
	rise = minf(least, 1.0)
	return trunk.basis.inverse() * ((out - up * out.dot(up)).normalized() * sqrt(1.0 - rise * rise) + up * rise)


## Vers où pointe ce genou : ce qu'en dit la pose, sinon du côté du pied.
static func knee(p: BodyPose, i: int) -> Vector3:
	return p.knees[i] if p.knees[i] != Vector3.ZERO else BodyRig.knee_ahead(-1.0 if i == 0 else 1.0, p.foot_turn[i].y)


## De quel côté est écrit ce membre (0 : gauche, 1 : droite).
func _side(i: int) -> int:
	return i if _mirror > 0.0 else 1 - i


func _mirrored(v: Vector3) -> Vector3:
	return Vector3(v.x * _mirror, v.y, v.z)


## Des angles en miroir : la bascule reste, lacet et roulis changent de côté.
func _turned(v: Vector3) -> Vector3:
	return Vector3(v.x, v.y * _mirror, v.z * _mirror)
