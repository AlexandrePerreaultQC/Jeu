extends RefCounted
## La pose d'un boss : où vont son bassin, sa poitrine, sa tête, ses genoux et ses pieds, d'après sa marche
## (boss_motion.gd) et son geste (boss_gestures.gd). Le bassin prend une part de ce que fait le buste, la
## tête reste sur sa cible, et le bassin descend juste assez pour que les jambes arrivent au sol. Puis sa
## chute, une fois mort. Calcul seul, sans nœud : boss_view.gd pose les pièces. Apparence seule.
## Repère du boss : -Z devant, sol à y = 0, mètres.

const Hinges := preload("res://src/view/hinges.gd")
const BossMotion := preload("res://src/view/boss_motion.gd")

## Ce que le bassin prend de l'inclinaison et de la vrille du buste ; back : il recule quand le buste se
## penche, pour l'équilibre (part de la jambe, par rad).
const PELVIS := {"lean": 0.32, "twist": 0.40, "back": 0.20}
## Ce que la tête en garde ; most : la nuque ne plie pas plus (rad).
const HEAD := {"lean": 0.25, "twist": 0.25, "roll": 0.2, "most": 0.95}
const CROUCH := 0.6          ## part du tassement d'un geste prise en pliant les genoux ; le reste est une fente
const SINK := 15.0           ## vivacité du bassin qui descend et remonte
const LOWEST := 0.66         ## il ne descend pas plus (part de la jambe)
const TAUT := 0.992          ## une jambe tendue garde un rien de pli
## Assis par terre derrière ses pieds : hauteur et recul du bassin (parts de la jambe), bassin renversé
## (rad) ; over : en se levant, il passe d'abord au-dessus de ses pieds (part du chemin en avance).
const SEAT := {"high": 0.34, "behind": 0.50, "pelvis": 0.30, "over": 0.35}
## La chute. knee : genou à terre, haut (m, taille 1) et devant ses pieds ; sit : bassin au départ d'une
## chute sur le dos [hauteur, recul], et behind : son recul couché (parts de la jambe) ; toes : pied étendu
## derrière lui (rad) ; curl : le dos s'arrondit en tombant (rad) ; blend : secondes pour quitter sa pose ;
## cheek : la tête se couche sur la joue (rad) ; chin : et se relève (rad).
const FALL := {"knee": Vector3(0, 0.07, -0.10), "sit": [0.66, 0.12], "behind": 0.84, "toes": -2.85, "curl": 0.55,
		"blend": 0.3, "cheek": 1.05, "chin": 0.25}

var hips := Vector3.ZERO     ## milieu des deux hanches
var pelvis := Basis.IDENTITY
var chest := Basis.IDENTITY
var head := Basis.IDENTITY
var legs: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]  ## d'où pend chaque jambe : son genou plie vers -Z
var ankles: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var pitches: Array[float] = [0.0, 0.0]                     ## inclinaison de chaque pied (rad)
var ground := Vector3.ZERO   ## relief : montée à droite, montée derrière, creux au milieu (footing.gd)

var _joints: Dictionary
var _size := 1.0
var _leg := 1.0              ## hauteur de la hanche (m)
var _side := 0.2             ## écart d'une hanche (m)
var _easy := 1.0             ## de la hanche à la cheville, genoux à peine fléchis (m)
var _taut := 1.0             ## … et jambe tendue
var _sunk := 0.0             ## de combien le bassin est descendu (m)
var _last := {}              ## sa pose à l'instant de sa mort


## model : pièces du boss (hinges.gd) ; hip : [écart, hauteur] d'une hanche, à la taille 1.
func setup(model: String, hip: Array, size: float) -> void:
	_joints = Hinges.of(model)
	_size = size
	_side = float(hip[0]) * size
	_leg = float(hip[1]) * size
	_easy = Hinges.stand_reach(_joints) * size
	_taut = Hinges.stand_reach(_joints, 0.0) * size * TAUT


func stand(delta: float, m: BossMotion, pose: Dictionary) -> void:
	var lean := float(pose.lean) + m.lean
	var twist := float(pose.twist) + m.twist
	var sit := float(pose.sit)
	pelvis = _turned(lean * float(PELVIS.lean) * (1.0 - sit) + float(SEAT.pelvis) * sit, twist * float(PELVIS.twist) + m.yaw, m.tilt)
	chest = _turned(lean, twist + m.yaw + m.counter, m.roll)
	_look(_turned(lean * float(HEAD.lean) + float(pose.head) + m.head.y, twist * float(HEAD.twist) + m.head.x, m.roll * float(HEAD.roll)))
	hips = Vector3(m.sway, _leg, m.ahead - lean * float(PELVIS.back) * _leg * (1.0 - sit))
	for k in 2:
		legs[k] = Basis(Vector3.UP, m.aims[k])
		var foot := m.feet[k]
		foot.y = m.lift[k] + ground.x * foot.x + ground.y * foot.z + ground.z
		var slope := atan(-ground.y) if m.planted[k] else 0.0
		ankles[k] = foot + legs[k] * (Hinges.ankle_over(_joints, m.tips[k]) * _size).rotated(Vector3.RIGHT, slope)
		pitches[k] = m.tips[k] + slope
	_sink(delta, m, m.bob + m.dip + float(pose.dip) * CROUCH)
	if sit > 0.0:
		var seat := Vector3(m.sway, float(SEAT.high) * _leg, float(SEAT.behind) * _leg)
		hips.y = lerpf(hips.y, seat.y, sit)
		hips.z = lerpf(hips.z, seat.z, clampf(sit * (1.0 + float(SEAT.over)) - float(SEAT.over), 0.0, 1.0))


## Descend le bassin : au moins de quoi toucher le sol jambes tendues, et en douceur jusqu'à des genoux souples.
func _sink(delta: float, m: BossMotion, squat: float) -> void:
	var least := -INF
	var want := squat
	for k in 2:
		if not m.planted[k]:
			continue
		var gap := hip(k) - ankles[k]
		var flat := gap.x * gap.x + gap.z * gap.z
		least = maxf(least, gap.y - sqrt(maxf(_taut * _taut - flat, 0.0)))
		want = maxf(want, gap.y - sqrt(maxf(_easy * _easy - flat, _easy * _easy * 0.2)))
	_sunk = lerpf(_sunk, want, 1.0 - exp(-delta * SINK))
	_sunk = minf(maxf(_sunk, least), LOWEST * _leg)
	hips.y -= _sunk


## L'articulation d'une hanche.
func hip(k: int) -> Vector3:
	return hips + pelvis * Vector3(_side if k == 0 else -_side, 0, 0)


## La tête regarde là, autant que la nuque le permet.
func _look(way: Basis) -> void:
	var nod := (chest.inverse() * way).get_rotation_quaternion()
	var angle := nod.get_angle()
	angle = TAU - angle if angle > PI else angle
	head = chest * Basis(Quaternion.IDENTITY.slerp(nod, minf(float(HEAD.most) / maxf(angle, 0.001), 1.0)))


# --- Mort ----------------------------------------------------------------------

## Ses genoux lâchent, il reste un instant plié, puis il bascule d'un bloc mou. Face contre terre, il
## tourne autour de ses genoux ; sur le dos, il s'assoit puis se renverse, les pieds restant où ils sont.
func collapse(m: BossMotion) -> void:
	if _last.is_empty():
		_last = {"hips": hips, "pelvis": pelvis, "chest": chest, "head": head, "legs": legs.duplicate(),
				"ankles": ankles.duplicate(), "pitches": pitches.duplicate()}
	var d := m.death()
	var over := PI * 0.5 * m.fall * float(d.way) # < 0 : face contre terre
	var middle := (_last.ankles[0] + _last.ankles[1]) * 0.5 as Vector3
	var upright: float = (_last.hips as Vector3).y
	var knee := (FALL.knee as Vector3) * _size
	knee.z += middle.z
	var thigh: float = _joints.knee.length() * _size
	var shin: float = _joints.ankle.distance_to(_joints.knee) * _size
	var down := 1.0 - cos(over)
	if float(d.way) < 0.0:
		hips = Vector3(m.sway, lerpf(upright, knee.y + thigh * cos(over), m.kneel), lerpf(_last.hips.z, knee.z, m.kneel) + thigh * sin(over))
	else:
		hips = Vector3(m.sway, lerpf(upright, _leg * float(FALL.sit[0]), m.kneel), middle.z + _leg * float(FALL.sit[1]) * m.kneel)
		hips.y = lerpf(hips.y, 0.0, down)
		hips.z = lerpf(hips.z, middle.z + _leg * float(FALL.behind), sin(over))
	hips.y = maxf(hips.y, lerpf(float(d.rest) * 0.6, float(d.rest), m.fall))
	var curl := float(FALL.curl) * sin(PI * m.fall) * (1.0 if float(d.way) > 0.0 else 0.0)
	pelvis = _turned(over, 0.0, m.roll)
	chest = _turned(over + m.fold.x - curl + m.lean, 0.0, m.roll * 1.5)
	var cheek := m.head.x + float(FALL.cheek) * m.fall * (1.0 if m.head.x >= 0.0 else -1.0)
	head = chest * _turned(m.fold.y - curl * 0.6 + m.head.y + float(FALL.chin) * m.fall * (1.0 if float(d.way) < 0.0 else -0.4), 0.0, 0.0) \
			* _turned(0.0, cheek, 0.0)
	for k in 2:
		var from: Vector3 = _last.ankles[k]
		legs[k] = Basis(_last.legs[k].get_rotation_quaternion().slerp(Quaternion(Vector3.RIGHT, over * (1.0 if float(d.way) < 0.0 else 0.75)), m.kneel))
		if float(d.way) < 0.0: # le tibia se couche derrière le genou, le pied étendu
			ankles[k] = from.lerp(Vector3(from.x, knee.y, knee.z + shin * 0.97), m.kneel)
			pitches[k] = lerpf(_last.pitches[k], float(FALL.toes), m.kneel)
		else:
			ankles[k] = Vector3(from.x * (1.0 + 0.5 * m.fall), lerpf(from.y, (_joints.ankle.y - _joints.sole.y) * _size, m.kneel), from.z)
			pitches[k] = lerpf(_last.pitches[k], 0.35 * m.fall, m.kneel)
		ankles[k].y = maxf(ankles[k].y, Hinges.clearance(_joints, pitches[k]) * _size) # le pied roule sur sa pointe
	var left := 1.0 - smoothstep(0.0, float(FALL.blend), m.dead)
	if left > 0.0: # il part de la pose où la mort l'a pris
		hips = hips.lerp(_last.hips, left)
		pelvis = _between(pelvis, _last.pelvis, left)
		chest = _between(chest, _last.chest, left)
		head = _between(head, _last.head, left)


static func _between(a: Basis, b: Basis, k: float) -> Basis:
	return Basis(a.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), k))


## lean > 0 : en arrière ; twist > 0 : vers sa gauche ; roll > 0 : épaule droite en haut.
static func _turned(lean: float, twist: float, roll: float) -> Basis:
	return Basis.from_euler(Vector3(lean, twist, roll), EULER_ORDER_YXZ)
