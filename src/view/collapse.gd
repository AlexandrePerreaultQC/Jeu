extends RefCounted
## Comment une personne meurt : ses genoux lâchent, elle s'effondre, touche le sol et s'y couche, sur
## le dos, le ventre ou le côté. Calcul seul : start() au moment du coup, puis fill() donne la pose à
## chaque instant, à partir de celle où il l'a prise. Apparence seule.

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")

const SECONDS := 1.5 ## tout est au repos

## Une manière de tomber. Chaque grandeur a ses instants : [secondes, valeur] ou [secondes, valeur,
## HIT] quand elle touche le sol : elle y arrive en tombant et s'arrête net. waist : la taille dans le
## modèle (m) ; hips, chest, head : comme dans body_pose.gd ; hands : gauche, puis droite, vues du
## buste ; elbows : vers où pointent les coudes, couché ; feet : les semelles (« HERE » : là où le pied
## se trouve, posé) ; knees : vers où pointent les genoux ; toes : la pointe du pied tant qu'il porte,
## puis, sans force, vue du tibia ; limp : les jambes ne portent plus rien.
const HIT := true
const HERE := Vector3(INF, 0, 0)
const LYING := PI * 0.5
const WAYS := {
	# Sur le dos : il s'assoit dans sa chute, puis le dos, la tête et les bras touchent.
	"back": {
		"waist": [[0.20, Vector3(0.02, 0.74, 0.08)], [0.46, Vector3(0.04, 0.13, 0.40), HIT], [0.75, Vector3(0.04, 0.12, 0.45)]],
		"hips": [[0.20, Vector3(0.10, 0.05, 0)], [0.46, Vector3(0.80, 0.08, 0.04)], [0.72, Vector3(LYING, 0.10, 0.03)]],
		"chest": [[0.17, Vector3(-0.34, 0.14, 0.05)], [0.46, Vector3(0.42, 0.22, 0.08)], [0.74, Vector3(LYING, 0.12, 0.02), HIT],
			[0.86, Vector3(LYING - 0.07, 0.12, 0.02)], [0.98, Vector3(LYING, 0.12, 0.02)]],
		"head": [[0.17, Vector3(-0.52, 0.10, 0)], [0.50, Vector3(0.10, 0.10, 0.05)], [0.79, Vector3(LYING + 0.10, 0.20, 0), HIT],
			[0.90, Vector3(LYING - 0.06, 0.32, 0)], [1.25, Vector3(LYING, 0.85, 0)]],
		"hands": [
			[[0.20, Vector3(-0.40, 1.02, -0.32)], [0.50, Vector3(-0.60, 1.40, -0.34)], [0.84, Vector3(-0.70, 1.62, 0.20), HIT],
				[0.95, Vector3(-0.71, 1.60, 0.08)], [1.10, Vector3(-0.72, 1.58, 0.20)]],
			[[0.22, Vector3(0.38, 0.98, -0.34)], [0.52, Vector3(0.62, 1.20, -0.32)], [0.88, Vector3(0.66, 1.06, 0.20), HIT],
				[0.98, Vector3(0.65, 1.05, 0.10)], [1.12, Vector3(0.64, 1.02, 0.20)]]],
		"feet": [
			[[0.30, HERE], [0.80, Vector3(-0.22, 0.0, -0.10)], [1.15, Vector3(-0.20, 0.0, -0.12)]],
			[[0.36, HERE], [0.85, Vector3(0.20, 0.0, -0.34)], [1.10, Vector3(0.22, 0.0, -0.36)]]],
		"elbows": [Vector3(-1.0, -0.35, 0.10), Vector3(1.0, -0.35, 0.10)],
		"toes": [[0.15, 0.30], [-0.55, -0.65]], "limp": 0.55,
		"knees": [[[0.28, Vector3(-0.25, 0.35, -1.0)], [0.60, Vector3(-1.0, 0.55, 0)]],
			[[0.28, Vector3(0.15, 0.50, -1.0)], [0.60, Vector3(0.45, 1.0, 0)]]]},
	# Sur le ventre : à genoux d'abord, puis il bascule en avant.
	"front": {
		"waist": [[0.18, Vector3(0.0, 0.74, -0.08)], [0.38, Vector3(0.0, 0.56, -0.26), HIT], [0.50, Vector3(0.0, 0.50, -0.34)],
			[0.76, Vector3(0.02, 0.13, -0.58), HIT], [0.95, Vector3(0.02, 0.12, -0.60)]],
		"hips": [[0.38, Vector3(-0.12, 0.04, 0)], [0.50, Vector3(-0.45, 0.05, 0.02)], [0.76, Vector3(-LYING, 0.08, 0.02)]],
		"chest": [[0.20, Vector3(-0.30, 0.10, 0.05)], [0.40, Vector3(-0.42, 0.14, 0.06)], [0.58, Vector3(-0.95, 0.12, 0.05)],
			[0.80, Vector3(-LYING, 0.06, 0.02), HIT], [0.90, Vector3(-LYING + 0.05, 0.06, 0.02)], [1.02, Vector3(-LYING, 0.06, 0.02)]],
		"head": [[0.20, Vector3(-0.55, 0.05, 0)], [0.40, Vector3(-0.80, 0.0, 0.05)], [0.60, Vector3(-0.90, 0.25, 0)],
			[0.84, Vector3(-LYING + 0.05, 1.0, 0), HIT], [1.10, Vector3(-LYING, 1.15, 0)]],
		"hands": [
			[[0.22, Vector3(-0.38, 0.92, -0.22)], [0.42, Vector3(-0.36, 0.88, -0.14)], [0.62, Vector3(-0.44, 1.30, -0.46)],
				[0.82, Vector3(-0.48, 1.66, -0.22), HIT], [1.10, Vector3(-0.50, 1.68, -0.22)]],
			[[0.22, Vector3(0.38, 0.90, -0.18)], [0.42, Vector3(0.37, 0.87, -0.10)], [0.64, Vector3(0.46, 0.96, -0.34)],
				[0.86, Vector3(0.50, 0.92, -0.22), HIT], [1.10, Vector3(0.48, 0.88, -0.22)]]],
		"feet": [
			[[0.45, HERE], [0.85, Vector3(-0.17, 0.0, 0.33)], [1.10, Vector3(-0.18, 0.0, 0.34)]],
			[[0.45, HERE], [0.90, Vector3(0.20, 0.0, 0.10)], [1.15, Vector3(0.24, 0.0, 0.08)]]],
		"elbows": [Vector3(-1.0, -0.35, 0.10), Vector3(1.0, -0.35, 0.10)],
		"toes": [[-0.95, -1.10], [-1.25, -1.05]], "limp": 0.60,
		"knees": [[[0.28, Vector3(-0.15, -0.7, -0.8)], [0.46, Vector3(-0.2, -1.0, -0.2)], [0.80, Vector3(-0.8, -0.6, 0)]],
			[[0.28, Vector3(0.15, -0.7, -0.8)], [0.46, Vector3(0.3, -1.0, -0.2)], [0.85, Vector3(1.0, 0, 0)]]]},
	# Sur le côté droit (l'autre côté est en miroir) : une jambe cède, il tend un bras vers le sol, la
	# hanche touche, puis l'épaule et la tête ; le buste finit par rouler sur le dos, une main au ventre.
	"side": {
		"waist": [[0.20, Vector3(0.10, 0.74, 0.02)], [0.50, Vector3(0.38, 0.22, 0.04), HIT], [0.85, Vector3(0.42, 0.21, 0.04)]],
		"hips": [[0.20, Vector3(0.05, -0.05, -0.10)], [0.50, Vector3(0.08, -0.12, -1.05)], [0.74, Vector3(0.15, -0.12, -LYING)],
			[1.10, Vector3(0.28, -0.12, -LYING)]],
		"chest": [[0.18, Vector3(-0.22, 0.05, 0.12)], [0.50, Vector3(0.05, -0.10, -0.72)], [0.76, Vector3(0.45, -0.15, -LYING + 0.16), HIT],
			[0.88, Vector3(0.50, -0.15, -LYING + 0.22)], [1.20, Vector3(0.80, -0.12, -LYING + 0.12)]],
		"head": [[0.18, Vector3(-0.40, 0.05, 0.20)], [0.52, Vector3(-0.10, -0.05, -0.55)], [0.82, Vector3(0.40, -0.15, -LYING - 0.42), HIT],
			[0.94, Vector3(0.45, -0.15, -LYING - 0.30)], [1.30, Vector3(0.70, -0.10, -LYING - 0.40)]],
		"hands": [
			[[0.22, Vector3(-0.42, 0.98, -0.20)], [0.54, Vector3(-0.48, 1.16, -0.36)], [0.95, Vector3(-0.06, 1.08, -0.30), HIT],
				[1.15, Vector3(-0.04, 1.06, -0.28)]],
			[[0.22, Vector3(0.44, 0.96, -0.16)], [0.50, Vector3(0.66, 1.42, -0.16)], [0.78, Vector3(0.50, 1.74, -0.22), HIT],
				[1.10, Vector3(0.48, 1.74, -0.24)]]],
		"elbows": [Vector3(-0.6, -0.6, 0.3), Vector3(0.4, -0.5, -0.4)],
		"feet": [
			[[0.32, HERE], [0.86, Vector3(-0.14, 0.02, -0.18)], [1.15, Vector3(-0.14, 0.0, -0.20)]],
			[[0.36, HERE], [0.86, Vector3(-0.26, 0.0, 0.12)], [1.15, Vector3(-0.28, 0.0, 0.12)]]],
		"toes": [[-0.10, -0.10], [-0.60, -0.70]], "limp": 0.55,
		"knees": [[[0.55, Vector3(0.0, 0.25, -1.0)]], [[0.55, Vector3(0.0, 0.05, -1.0)]]]},
}

## Couché, son corps a cette demi-épaisseur (m) aux hanches et au buste ; un sac au dos ou un plastron
## y ajoute la sienne (thick).
const FLESH := 0.12
const PALM := 0.045  ## une main posée est à cette hauteur (m)
const BELT := Vector2(0.80, 0.96)  ## hauteurs où l'on mesure l'épaisseur des hanches, puis du buste (m)
const CHEST := Vector2(1.10, 1.42)
const MOST := 0.93   ## … sans compter ce qui dépasse seul (une boucle, un manche) : cette part des sommets
## Sur le dos ou le ventre, la tête retombe jusqu'au sol : flesh, demi-épaisseur du crâne ; long, du cou à
## son milieu (m) ; most : le cou ne plie pas plus (rad) ; hangs : elle commence dès cette bascule (rad).
const SKULL := {"flesh": 0.12, "long": 0.17, "most": 0.75, "hangs": 0.2}
const FALLS := {"sideways": 1.1, "run": 3.0} ## poussé de côté plus que cela : il tombe de côté ; plus vite (m/s) : dans son élan

static var _deeps := {} ## maille -> demi-épaisseurs déjà mesurées (devant, derrière)

var _way := {}
var _mirror := 1.0
var _from := BodyPose.new()
var _feet: Array[Array] = [[], []] ## leurs instants, HERE remplacé par sa place
var _thick := Vector2(FLESH, FLESH) ## hanches, buste, du côté du sol


## away : d'où le coup le pousse, vu du modèle ; going : sa vitesse, vue du modèle (m/s) ; odd : ce
## qui change d'un mort à l'autre. Rend la clé de WAYS.
static func pick(away: Vector3, going: Vector3) -> String:
	if going.length() > float(FALLS.run):
		away = going # il tombe dans son élan
	if absf(away.x) > absf(away.z) * float(FALLS.sideways):
		return "side"
	return "front" if away.z < 0.0 else "back"


## from : la pose où le coup le prend ; flip : en miroir ; thick : demi-épaisseurs (hanches, buste) du
## côté où il se couche ; aloft : en l'air ou en selle, ses pieds reviennent d'abord sous lui.
func start(way: String, from: BodyPose, flip: bool, thick := Vector2(FLESH, FLESH), aloft := false) -> void:
	_way = WAYS[way]
	_mirror = -1.0 if flip else 1.0
	_from.copy(from)
	if from.grip_k > 0.0: # la main gauche lâche le manche là où elle le tenait
		_from.hands[0] = from.hands[0].lerp(from.hands[1] + from.fist_axis.normalized() * from.grip, from.grip_k)
	_thick = thick
	for i in 2:
		var at := Vector3(Body.HIP.x * (1.0 if i > 0 else -1.0), 0, 0) if aloft else Vector3(from.feet[i].x, 0, from.feet[i].z)
		_feet[i] = (_way.feet[_side(i)] as Array).map(func(key: Array) -> Array: return [key[0], _mirrored(at)] if key[1] == HERE else key)


## Demi-épaisseurs (hanches, buste) de ce corps du côté où il se couche : un sac au dos ou un gros
## ventre le portent.
static func thickness(rig: BodyRig, way: String) -> Vector2:
	var hips := _deep(rig.skirt.mesh, BELT)
	var chest := _deep(rig.torso.mesh, CHEST)
	match way:
		"back": return Vector2(hips.y, chest.y)
		"front": return Vector2(hips.x, chest.x)
	return Vector2(FLESH, FLESH)


## Demi-épaisseurs devant et derrière. Mesurées une fois par maille (warmup.gd le fait au chargement).
static func _deep(mesh: Mesh, band: Vector2) -> Vector2:
	if mesh == null:
		return Vector2(FLESH, FLESH)
	if not _deeps.has(mesh):
		var fore := PackedFloat32Array()
		var rear := PackedFloat32Array()
		for s in mesh.get_surface_count():
			for at: Vector3 in mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				if at.y > band.x and at.y < band.y:
					(rear if at.z > 0.0 else fore).append(absf(at.z))
		_deeps[mesh] = Vector2(_most(fore), _most(rear))
	return _deeps[mesh]


static func _most(found: PackedFloat32Array) -> float:
	found.sort()
	return maxf(found[int(found.size() * MOST)], FLESH) if not found.is_empty() else FLESH


## Part du corps qui repose au sol, de 0 à 1.
func down(t: float) -> float:
	return smoothstep(0.25, 0.75, t)


func fill(p: BodyPose, t: float) -> void:
	p.copy(_from)
	p.ride = false
	p.grip_k = 0.0
	p.slide = 0.0
	var lying := down(t)
	p.hang = _from.hang.lerp(Vector3.DOWN, lying)
	var waist := _spot(_way.waist, _mirrored(Body.WAIST + _from.hips_at), t)
	waist.y += (_thick.x - FLESH) * lying
	p.hips_at = _mirrored(waist) - Body.WAIST
	p.hips = _turned(_spot(_way.hips, _turned(_from.hips), t))
	p.chest = _turned(_spot(_way.chest, _turned(_from.chest), t))
	p.head = _turned(_spot(_way.head, _turned(_from.head), t))
	# Le dos repose sur ce qu'il porte : les épaules restent plus hautes que les hanches.
	var arch := atan2(_thick.y - _thick.x, Body.SHOULDER.y - Body.WAIST.y) * lying
	if absf(p.chest.x) > 0.5:
		p.chest.x -= signf(p.chest.x) * arch
	var trunk := BodyRig.trunk(p.hips_at, p.chest)
	if _way != WAYS.side: # le cou est resté haut : la tête pend
		var high := clampf(((trunk * Body.NECK).y - float(SKULL.flesh)) / float(SKULL.long), 0.0, 1.0)
		var flat := smoothstep(SKULL.hangs, LYING, absf(p.head.x))
		p.head.x += signf(p.head.x) * minf(asin(high), SKULL.most) * lying * flat
	var limp := smoothstep(float(_way.limp) - 0.2, _way.limp, t)
	var bent := smoothstep(0.05, 0.40, t)
	for i in 2:
		var k := _side(i)
		var hand := _mirrored(_spot(_way.hands[k], _mirrored(_from.hands[i]), t))
		p.hands[i] = _above(trunk, hand)
		p.poles[i] = p.poles[i].lerp(_mirrored(_way.elbows[k]), lying)
		var foot := _spot(_feet[i], _mirrored(_from.feet[i]), t)
		p.feet[i] = _mirrored(foot)
		p.feet[i].y = maxf(p.feet[i].y, BodyMotion.heel_rise(float(_way.toes[0][k])) * bent * (1.0 - limp))
		p.foot_turn[i] = p.foot_turn[i].lerp(Vector3(_way.toes[0][k], p.foot_turn[i].y, 0), bent) \
				.lerp(Vector3(_way.toes[1][k], 0, 0), limp)
		var knee := _from.knees[i] if _from.knees[i] != Vector3.ZERO else BodyRig.knee_ahead(-1.0 if i == 0 else 1.0, _from.foot_turn[i].y)
		p.knees[i] = _mirrored(_spot(_way.knees[k], _mirrored(knee), t))
	p.limp = limp


## De quel côté de WAYS vient ce membre (0 : gauche, 1 : droite).
func _side(i: int) -> int:
	return i if _mirror > 0.0 else 1 - i


## Une main ne passe pas sous le sol. trunk : la place du buste dans le modèle.
static func _above(trunk: Transform3D, hand: Vector3) -> Vector3:
	var at := trunk * hand
	at.y = maxf(at.y, PALM)
	return trunk.affine_inverse() * at


func _mirrored(v: Vector3) -> Vector3:
	return Vector3(v.x * _mirror, v.y, v.z)


## Des angles en miroir : la bascule reste, lacet et roulis changent de côté.
func _turned(v: Vector3) -> Vector3:
	return Vector3(v.x, v.y * _mirror, v.z * _mirror)


## Une grandeur à l'instant t : elle part de « first », arrivée au repos à la dernière clé.
static func _spot(keys: Array, first: Vector3, t: float) -> Vector3:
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
