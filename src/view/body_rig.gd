extends Node3D
## Un corps peint monté sur ses os : bassin, buste, tête, bras avec coudes et poignets, jambes
## avec genoux et chevilles, cousus ensemble (soft_joints.gd). Le même pour le joueur (player.gd) et
## tous les autres (fighter_view.gd). build(), puis, pour un joueur, set_person() pour ses pièces
## (player_kit.gd), dress() pour ses couleurs et wear() pour l'équipement ; pose() le met dans une
## pose (body_pose.gd).

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const Limbs := preload("res://src/view/limbs.gd")
const Riding := preload("res://src/game/riding.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const Kit := preload("res://src/view/player_kit.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")

const TRAVELLER := {"person": true} ## un joueur, dont l'habit et la tête se choisissent ; un modèle complet : whole()
const SIDES: Array[String] = ["g", "d"] ## gauche, puis droite
const SLANT := 0.42      ## de combien, au plus, un manche passe en biais dans la paume (rad)
const WRIST_PASSES := 4    ## au plus, pour que la main d'un poignet qui plie arrive à WRIST_NEAR (m) de sa place
const WRIST_NEAR := 0.004
const RIDER_KNEE := 0.95 ## pli du genou en selle (rad)
const RIDER_HEEL := 0.70 ## le pied reste presque à plat, talon bas (rad)
## Un coude ne passe ni derrière la tête ni à travers la poitrine. Celui qui pointe en arrière vient
## devant et en bas quand la main croise le corps (across : de combien, en m, vue de l'épaule ; from :
## à quelle hauteur), devant et en dehors quand elle monte plus haut que l'épaule (above). behind : pointé
## en arrière d'autant (z), le coude obéit tout à fait ; déjà devant, comme chez l'archer, pas du tout.
const ELBOW_ROOM := {"behind": 0.5, "across": Vector2(0.10, 0.34), "from": Vector2(-0.30, 0.10), "crossed": Vector3(0.3, -1.2, -0.5),
		"above": Vector2(0.12, 0.36), "raised": Vector3(0.75, -0.2, -0.65)}

var hips: Node3D
var chest: Node3D                ## porte bras, tête, sac, arme au dos
var neck: Node3D
var arms: Array[Node3D] = []     ## gauche, puis droite
var elbows: Array[Node3D] = []
var wrists: Array[Node3D] = []   ## portent les poings
var left_axis := Vector3.ZERO    ## vers où pointe ce que tient la main gauche seule (repère du buste) ; ZERO : comme vient son bras
var legs: Array[Node3D] = []
var knees: Array[Node3D] = []
var ankles: Array[Node3D] = []
var hand: Node3D                 ## porte l'arme : poignée à l'origine, pointe vers -Z
var torso: MeshInstance3D
var head: MeshInstance3D
var skirt: MeshInstance3D
var fist: MeshInstance3D
var gear := {}                   ## pour un joueur : place d'une pièce d'armure ou de botte (Body.ARMOR, BOOTS) -> nœuds
var over := {}                   ## … et de ce qu'il porte par-dessus son habit (Kit.worn) -> nœuds
var extras: Array[MeshInstance3D] = [] ## pièces de métier d'un modèle complet, toujours portées
var meshes: Array[MeshInstance3D] = []
var back_z := 0.0                ## où pend ce qu'un joueur range dans son dos, par-dessus son sac (combat_anim.gd)

var _person := {}                ## apparence d'un joueur (cosmetics.gd)
var _model := ""                 ## début du nom des pièces de son corps
var _limbs := {}                 ## maille d'un membre -> fin du nom de sa pièce
var _armor := 0
var _boots := 0
var _colors := {}                ## dernières couleurs posées (dress)
var _pattern := "uni"
var _crest := "aucun"
var _kit := TRAVELLER
var _skin: Array[MeshInstance3D] = [] ## le corps ; le reste se porte dessus
var _reach := 0.0
var _upper := 0.0                ## longueurs des bras
var _fore := 0.0
var _fore_tilt := 0.0            ## la poignée est un peu devant l'axe de l'avant-bras
var _hold := Vector3.ZERO        ## la poignée, vue du coude
var _wrist := 0.0                ## de la poignée à la jointure du poignet
var _along := Basis.IDENTITY     ## du repère du coude au vrai axe de l'avant-bras
var _soft: Array[Array] = []     ## les membres : [maille, son os, l'os d'avant le tient, l'os d'après]
var _soft_wrists: Array[Array] = [] ## gauche, puis droite : [maille de l'avant-bras, maille de la main]
var _plumb := Vector3.DOWN ## vers où tombe l'étoffe (BodyPose.hang)
var _girth := 0.0 ## rayon de ses cuisses (m)
## Les mailles visibles qui plient ensemble : avec la taille et les bras, avec le cou, avec le bassin ; puis ce qui pend sous la ceinture.
var _on_chest: Array[MeshInstance3D] = []
var _on_neck: Array[MeshInstance3D] = []
var _on_hips: Array[MeshInstance3D] = []
var _hanging: Array[MeshInstance3D] = []


## Une personne sculptée et peinte d'une pièce (src/creatures/folk.gd) : tout porte le nom de son
## modèle, rien ne se met par-dessus. arms : « elbow » et « hand » (coude sous l'épaule, poignée sous
## le coude), si ses bras ne sont pas ceux d'un humain ; extras : pièces de métier sur son buste.
static func whole(model: String, arms := {}) -> Dictionary:
	var kit := {"model": model, "extras": []}
	kit.merge(arms)
	return kit


## reach : distance où l'on cesse de dessiner les pièces d'un joueur (0 : jamais). Un modèle complet
## n'a pas d'autre silhouette : ses pièces ont leurs formes lointaines.
func build(kit := TRAVELLER, reach := 0.0) -> void:
	_kit = kit
	_reach = 0.0 if kit.has("model") else reach
	hips = _bone(self, Vector3.ZERO)
	chest = _bone(self, Vector3.ZERO)
	neck = _bone(chest, Body.NECK)
	torso = _part(chest, _skin)
	skirt = _part(hips, _skin)
	head = _part(neck, _skin)
	head.position = -Body.NECK # pièces dans le repère du modèle
	var elbow: Vector3 = kit.get("elbow", Body.ELBOW)
	_hold = kit.get("hand", Body.HAND - Body.ELBOW)
	_upper = elbow.length()
	_fore = _hold.length()
	_fore_tilt = atan2(-_hold.z, -_hold.y)
	for i in 2:
		var side := Vector3(_side(i), 1, 1)
		legs.append(_bone(hips, Body.HIP * side))
		knees.append(_bone(legs[i], Body.KNEE))
		ankles.append(_bone(knees[i], Body.ANKLE))
		arms.append(_bone(chest, Body.SHOULDER * side))
		elbows.append(_bone(arms[i], elbow))
		wrists.append(_bone(elbows[i], _hold))
		var limbs := {"cuisse_": legs[i], "tibia_": knees[i], "pied_": ankles[i], "bras_": arms[i], "avant_bras_": elbows[i], "poing_": wrists[i]}
		for limb: String in limbs:
			_limbs[_part(limbs[limb], _skin)] = limb + SIDES[i]
		_limb_node(ankles[i]).position = -Body.ANKLE # cotes prises depuis le genou
	_limbs[_limb_node(wrists[1])] = "poing"
	hand = _bone(elbows[1], _hold)
	fist = _limb_node(wrists[1])
	_wrist = SoftJoints.HUMAN.wrist_at
	_along = Basis(Vector3.RIGHT, _fore_tilt)
	for i in 2:
		_soft.append_array([[_limb_node(arms[i]), arms[i], true, elbows[i]], [_limb_node(elbows[i]), elbows[i], true, null],
				[_limb_node(legs[i]), legs[i], false, knees[i]], [_limb_node(knees[i]), knees[i], true, null]])
		_soft_wrists.append([_limb_node(elbows[i]), _limb_node(wrists[i])])
	if kit.has("model"):
		_fill(kit.model)
		head.mesh = Body.piece(_model + "_tete")
		for name: String in kit.extras:
			_extra(torso, name)
			if Body.has_piece(name + Body.LOWER):
				_extra(hips, name + Body.LOWER)
		_sort_soft()
	else:
		_build_gear()
		set_person(Cosmetics.default_look())
	rest()


## Les places de ce qu'un joueur met et retire.
func _build_gear() -> void:
	gear = {"torso": [_part(torso)], "waist": [_part(hips)], "head": [_part(head)]}
	over = {"hair": [_part(head)], "beard": [_part(head)], "hood": [_part(head)], "cape": [_part(torso)], "bag": [_part(torso)], "wings": []}
	for part: String in ["shoulder", "arm", "thigh", "shin", "boot", "foot"]:
		gear[part] = []
	for i in 2:
		over.wings.append(_part(arms[i]))
		var bones := {"shoulder": arms[i], "arm": elbows[i], "thigh": legs[i], "shin": knees[i], "boot": knees[i], "foot": ankles[i]}
		for part: String in bones:
			gear[part].append(_part(bones[part]))
		gear.arm[i].position = -elbows[i].position # canon : cotes prises depuis l'épaule
		gear.foot[i].position = -Body.ANKLE # … et pied, depuis le genou
		_soft.append([over.wings[i], arms[i], true, elbows[i]])


## Donne au corps les pièces de ce modèle.
func _fill(model: String) -> void:
	_model = model
	torso.mesh = Body.piece(model + "_torse")
	skirt.mesh = Body.piece(model + "_bassin")
	for node: MeshInstance3D in _limbs:
		node.mesh = Body.limb(model + "_", _limbs[node])
	_girth = SoftJoints.girth(_limb_node(legs[1]).mesh)


## Range les mailles portées selon ce qui les plie.
func _sort_soft() -> void:
	var worn := func(nodes: Array) -> Array[MeshInstance3D]:
		var out: Array[MeshInstance3D] = []
		out.assign(nodes.filter(func(node: MeshInstance3D) -> bool: return node.mesh != null))
		return out
	_on_chest = worn.call([torso] + gear.get("torso", []) + over.get("cape", []))
	_on_neck = worn.call([head] + gear.get("head", []) + over.get("hair", []) + over.get("beard", []) + over.get("hood", []))
	_on_hips = worn.call([skirt] + gear.get("waist", []))
	_hanging = _on_hips.duplicate()
	for node in _on_chest:
		if node.mesh.get_aabb().position.y < SoftJoints.SKIRT.top:
			_hanging.append(node)
		SoftJoints.hang_from(node, SoftJoints.WAIST.y)
	for node in _on_hips:
		SoftJoints.hang_from(node, SoftJoints.HANGS)


func _extra(parent: Node3D, name: String) -> void:
	var node := _part(parent)
	node.mesh = Body.piece(name)
	extras.append(node)


## La maille du corps que porte un os.
func _limb_node(bone: Node3D) -> MeshInstance3D:
	for node in _skin:
		if node.get_parent() == bone:
			return node
	return null


func _bone(parent: Node3D, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.position = at
	parent.add_child(node)
	return node


func _part(parent: Node3D, list: Array[MeshInstance3D] = []) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.visibility_range_end = _reach
	node.layers |= BreedLooks.BODIES
	parent.add_child(node)
	list.append(node)
	meshes.append(node)
	return node


## Ce que porte son buste, puis son bassin : de quoi mesurer l'épaisseur du corps (collapse.gd).
func layers() -> Array[Array]:
	return [[torso] + gear.get("torso", []) + over.get("cape", []) + over.get("bag", []), [skirt] + gear.get("waist", [])]


## Les os entre lesquels se partagent les sommets d'une maille (soft_joints.gd) : le sien, celui de la part bleue, puis celui
## de ce qui manque à l'alpha. Sous la ceinture : le bassin, puis chaque cuisse, dont le tissu est tout près.
func bones_of(node: MeshInstance3D, hangs := false) -> Array[Node3D]:
	if hangs:
		return [hips, legs[1], legs[0]]
	if node in _on_chest:
		return [chest, arms[1], arms[0]]
	if node in _on_neck:
		return [neck, chest, neck]
	for i in 2:
		if node == _soft_wrists[i][0]:
			return [elbows[i], arms[i], wrists[i]]
		if node == _soft_wrists[i][1]:
			return [wrists[i], wrists[i], elbows[i]]
	for limb: Array in _soft:
		if limb[0] == node and limb[1] != null:
			return [limb[1], limb[1].get_parent(), limb[1] if limb[3] == null else limb[3]]
	return [node, node, node]


# --- Pose --------------------------------------------------------------------

## Rotation d'une partie du corps : roulis, puis lacet, puis bascule vers l'avant du modèle.
static func turn(angles: Vector3) -> Basis:
	return Basis.from_euler(angles, EULER_ORDER_XYZ)


## Place du buste (ou du bassin) dans le modèle : il pivote à la taille.
static func trunk(at: Vector3, angles: Vector3) -> Transform3D:
	var basis := turn(angles)
	return Transform3D(basis, at + Body.WAIST - basis * Body.WAIST)


## Le poing autour d'un manche : le manche selon -Z, le poignet du côté de l'avant-bras. Comme dans
## une vraie main, le manche passe en biais dans la paume (SLANT) : le poignet se casse moins.
static func fist_basis(axis: Vector3, forearm: Vector3, side: float) -> Basis:
	var along := forearm.dot(axis)
	var x := forearm - axis * along
	if x.length_squared() < 0.0025: # manche dans le prolongement du bras
		x = Vector3.UP - axis * axis.y
	var slant := clampf(atan2(along, x.length()), -SLANT, SLANT)
	x = x.normalized() * side
	var y := x.cross(axis)
	return Basis(y, slant * side) * Basis(x, y, -axis)


func pose(p: BodyPose) -> void:
	hips.transform = trunk(p.hips_at, p.hips)
	chest.transform = trunk(p.hips_at, p.chest)
	neck.basis = chest.basis.transposed() * turn(p.head)
	var haft := p.fist_axis.normalized()
	_pose_arm(1, p.hands[1], p.poles[1], haft, 1.0 - p.empty)
	hand.basis = (arms[1].basis * elbows[1].basis).transposed() * p.weapon
	hand.position = wrists[1].position + hand.basis * Vector3(0, 0, p.slide)
	var left := p.hands[0]
	if p.grip_k > 0.0:
		left = left.lerp(p.hands[1] + haft * p.grip, p.grip_k)
	if left_axis == Vector3.ZERO:
		_pose_arm(0, left, p.poles[0], haft, p.grip_k)
	else:
		_pose_arm(0, left, p.poles[0], left_axis.normalized(), 1.0)
	for i in 2:
		_pose_leg(i, p)
	_plumb = p.hang
	soften()


## Donne leurs plis aux épaules, coudes et genoux. À rappeler après avoir tourné un membre sans passer
## par pose().
func soften() -> void:
	for limb: Array in _soft:
		SoftJoints.bend(limb[0], limb[1], limb[2], limb[3])
	SoftJoints.bend_torso(_on_chest, arms[1], arms[0])
	SoftJoints.bend_neck(_on_neck, neck.basis)
	for i in 2:
		SoftJoints.bend_wrist(_soft_wrists[i][0], _soft_wrists[i][1], _hold, wrists[i].basis, _side(i), _wrist)
	var thighs: Array[Basis] = []
	var shins: Array[Basis] = []
	var feet: Array[Basis] = []
	for i in 2:
		thighs.append(legs[i].basis)
		shins.append(thighs[i] * knees[i].basis)
		feet.append(shins[i] * ankles[i].basis)
	SoftJoints.hang(_hanging, hips.basis, thighs, shins, feet, _girth, basis.transposed() * _plumb)
	SoftJoints.bend_waist(_on_chest, _on_hips, chest.basis, hips.basis)


## Place un bras : la poignée à target, le coude du côté de pole, le poing droit autour du manche
## haft. grip : de combien le poing s'y referme (0 : il reste dans l'axe de son bras).
## C'est le poignet, qui plie, que vise l'avant-bras, et la main part de là vers la poignée.
func _pose_arm(i: int, target: Vector3, pole: Vector3, haft: Vector3, grip: float) -> void:
	pole = _free_elbow(i, target, pole)
	_aim_arm(i, target, _fore, pole)
	var closed := _closed_fist(i, haft, grip)
	# Le poing tourne avec l'avant-bras, qui vise selon où est le poing : on s'en approche, à mi-chemin
	# à chaque fois pour ne pas passer d'un côté à l'autre.
	var out := closed.x * _side(i)
	for pass_ in WRIST_PASSES:
		if pass_ > 0:
			out = (out + closed.x * _side(i)).normalized()
		_aim_arm(i, target - out * _wrist, _fore - _wrist, pole)
		closed = _closed_fist(i, haft, grip)
		if (closed.x * _side(i)).distance_squared_to(out) * _wrist * _wrist < WRIST_NEAR * WRIST_NEAR:
			break
	# Un manche dans le prolongement du bras n'a pas de bon côté : le poing garde alors celui qu'on visait, et la main sa place.
	var x := out * _side(i)
	var z := (closed.z - x * closed.z.dot(x)).normalized()
	_set_wrist(i, (arms[i].basis * elbows[i].basis).transposed() * Basis(x, z.cross(x), z))


## Vers où pointe le coude pour que le bras contourne la tête et la poitrine (ELBOW_ROOM).
static func _free_elbow(i: int, target: Vector3, pole: Vector3) -> Vector3:
	var back := clampf(pole.z / float(ELBOW_ROOM.behind), 0.0, 1.0)
	if back == 0.0:
		return pole
	var mirror := Vector3(_side(i), 1, 1)
	var hand := target * mirror - Body.SHOULDER
	var across := smoothstep(ELBOW_ROOM.across.x, ELBOW_ROOM.across.y, -hand.x) * smoothstep(ELBOW_ROOM.from.x, ELBOW_ROOM.from.y, hand.y)
	var above := smoothstep(ELBOW_ROOM.above.x, ELBOW_ROOM.above.y, hand.y)
	return pole.lerp(ELBOW_ROOM.crossed * mirror, across * back).lerp(ELBOW_ROOM.raised * mirror, above * back)


## Tourne une main (closed, vue du coude) autour de la jointure du poignet.
func _set_wrist(i: int, closed: Basis) -> void:
	wrists[i].basis = closed
	wrists[i].position = _hold * (1.0 - _wrist / _fore) + closed.x * _side(i) * _wrist


func _aim_arm(i: int, target: Vector3, fore: float, pole: Vector3) -> void:
	var bend := Limbs.solve(arms[i].position, target, _upper, fore, pole, 1.0)
	arms[i].basis = bend[0]
	elbows[i].rotation = Vector3(float(bend[1]) - _fore_tilt, 0, 0)


## Le poing fermé d'un bras déjà placé, vu du buste.
func _closed_fist(i: int, haft: Vector3, grip: float) -> Basis:
	var fore := arms[i].basis * elbows[i].basis * _along
	var axis := haft
	if grip < 1.0:
		axis = -fore.z
		if grip > 0.0: # il se referme sur le manche sans se retourner
			axis = axis.slerp(haft if haft.dot(axis) > -0.99 else axis, grip).normalized()
	return fist_basis(axis, -fore.y, _side(i))


static func _side(i: int) -> float:
	return -1.0 if i == 0 else 1.0


## Le genou va du côté où pointe le pied (yaw), un peu vers l'extérieur.
static func knee_ahead(side: float, yaw: float) -> Vector3:
	return Basis(Vector3.UP, yaw) * Vector3(side * 0.12, 0, -1)


func _pose_leg(i: int, p: BodyPose) -> void:
	if p.ride:
		_pose_rider_leg(i, p)
		return
	var foot := turn(p.foot_turn[i])
	var into := hips.transform.affine_inverse()
	var ankle := into * (p.feet[i] + foot * Vector3(0, Body.ANKLE_HEIGHT, 0))
	var side := -1.0 if i == 0 else 1.0
	legs[i].position = Body.HIP * Vector3(side, 1, 1)
	var pole := p.knees[i] if p.knees[i] != Vector3.ZERO else knee_ahead(side, p.foot_turn[i].y)
	var bend := Limbs.solve(legs[i].position, ankle, -Body.KNEE.y, -Body.ANKLE.y, into.basis * pole, -1.0)
	legs[i].basis = bend[0]
	knees[i].rotation = Vector3(-float(bend[1]), 0, 0)
	ankles[i].basis = (legs[i].basis * knees[i].basis).transposed() * into.basis * foot
	if p.limp > 0.0:
		ankles[i].basis = ankles[i].basis.orthonormalized().slerp(foot, p.limp)


## Note dans la pose où sont vraiment ses pieds et ses genoux, que l'étrier tenait jusque-là.
func read_legs(p: BodyPose) -> void:
	for i in 2:
		var thigh := hips.transform * legs[i].transform
		var shin := thigh * knees[i].transform
		var foot := shin * ankles[i].transform
		p.feet[i] = foot.origin - foot.basis.y * Body.ANKLE_HEIGHT
		p.foot_turn[i] = foot.basis.get_euler(EULER_ORDER_XYZ)
		p.knees[i] = shin.origin - (thigh.origin + foot.origin) * 0.5


## En selle : le pied reste à l'étrier (là où il est quand le cavalier est assis, immobile) et
## la jambe se plie ou se tend quand le bassin se lève, bascule ou redescend.
func _pose_rider_leg(i: int, p: BodyPose) -> void:
	var side := -1.0 if i == 0 else 1.0
	Riding.pose_leg(legs[i], i, true, p.ride_twist)
	var seated := legs[i].basis
	var stirrup := legs[i].position + seated * (Body.KNEE + Basis(Vector3.RIGHT, -RIDER_KNEE) * Body.ANKLE)
	# Le bassin est déjà tourné comme la monture : la hanche, elle, ne l'est pas une seconde fois.
	legs[i].position = Basis(Vector3.UP, -p.ride_twist) * legs[i].position
	var into := hips.transform.affine_inverse()
	var pole := into.basis * (Basis(Vector3.UP, p.ride_twist) * Vector3(side * 0.6, 0.2, -1))
	var bend := Limbs.solve(legs[i].position, into * stirrup, -Body.KNEE.y, -Body.ANKLE.y, pole, -1.0)
	legs[i].basis = bend[0]
	knees[i].rotation = Vector3(-float(bend[1]), 0, 0)
	ankles[i].basis = (legs[i].basis * knees[i].basis).transposed() * into.basis * seated * Basis(Vector3.RIGHT, RIDER_HEEL - RIDER_KNEE)


## Debout, immobile, bras le long du corps.
func rest() -> void:
	for node: Node3D in [hips, chest]:
		node.transform = Transform3D.IDENTITY
	for list: Array[Node3D] in [arms, elbows, legs, knees, ankles, wrists]:
		for node in list:
			node.basis = Basis.IDENTITY
	neck.basis = Basis.IDENTITY
	for i in 2:
		legs[i].position = Body.HIP * Vector3(_side(i), 1, 1)
		_set_wrist(i, _along * fist_basis(Vector3.FORWARD, Vector3.DOWN, _side(i)))
	hand.basis = Basis.IDENTITY
	hand.position = wrists[1].position
	soften()


# --- Tenue -------------------------------------------------------------------

## L'apparence d'un joueur (cosmetics.gd) : son corps, sa tête et ce qu'il porte ; ses couleurs : dress().
func set_person(look: Dictionary) -> void:
	_person = look
	if Kit.habit(look) != _model:
		_fill(Kit.habit(look))
	head.mesh = Body.piece(Kit.head(look))
	var skull := Kit.skull(look)
	for node: MeshInstance3D in over.hair + over.hood:
		node.transform = skull
	wear(_armor, _boots)


## Les couleurs d'un joueur (Body.look_colors), son motif et son blason (Cosmetics.PATTERNS, CRESTS). Un modèle complet garde les siennes.
func dress(colors: Dictionary, pattern := "uni", crest := "aucun") -> void:
	_colors = colors
	_pattern = pattern
	_crest = crest
	_paint()


## L'armure et les bottes d'un joueur, par niveau (0 : sans).
func wear(armor: int, boots: int) -> void:
	if _person.is_empty():
		return
	_armor = armor
	_boots = boots
	for part: String in Body.ARMOR:
		for i in gear[part].size():
			gear[part][i].mesh = Body.armor(part, armor, gear[part].size() > 1 and i == 0)
	for part: String in Body.BOOTS:
		for i in 2:
			gear[part][i].mesh = Body.boot(part, boots, i == 0)
	var worn := Kit.worn(_person, armor)
	for place: String in over:
		var nodes: Array = over[place]
		for i in nodes.size():
			var left: bool = nodes.size() > 1 and i == 0 and worn[place] != ""
			nodes[i].mesh = Body.mirrored(worn[place]) if left else Body.piece(worn[place])
	over.bag[0].position.z = Kit.bag_shift(_person, armor)
	back_z = Kit.back(_person, armor)
	_tuck(worn)
	_sort_soft()
	_paint()


## Rentre l'habit sous ce qui le couvre (Kit.UNDER).
func _tuck(worn: Dictionary) -> void:
	const FREE := Vector4.ZERO
	var under := Kit.UNDER
	var armored := _armor > 0
	SoftJoints.tuck(torso, under.torso if armored else under.hooded if worn.cape != "" else FREE)
	SoftJoints.tuck(skirt, under.hips[mini(_armor, under.hips.size()) - 1] if armored else FREE)
	for i in 2:
		var greaved: bool = gear.shin[i].mesh != null
		SoftJoints.tuck(_limb_node(elbows[i]), under.fore if armored else FREE)
		SoftJoints.tuck(_limb_node(legs[i]), under.thigh if greaved else FREE)
		SoftJoints.tuck(_limb_node(knees[i]), under.shin if greaved else under.boot if _boots > 0 else FREE)
		SoftJoints.tuck(gear.boot[i], under.shaft if greaved else FREE)
		_limb_node(ankles[i]).visible = _boots <= 0


## Chaque pièce dans son image, aux couleurs de la tenue.
func _paint() -> void:
	if _person.is_empty():
		for node in _skin:
			node.material_override = Body.folk_paint(_model)
		for node in extras:
			node.material_override = Body.own_paint({}, Body.painted_in(node.mesh))
		return
	if _colors.is_empty():
		return
	var places := {torso: "torso", over.cape[0]: "cape", over.bag[0]: "bag", gear.torso[0]: "plate"}
	for node in meshes:
		if node.mesh != null:
			node.material_override = Kit.paint(node.mesh, _colors, places.get(node, ""), _pattern, _crest)
