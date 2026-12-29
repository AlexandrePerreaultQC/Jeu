extends Node3D
## Un corps peint monté sur ses os : bassin, buste, tête, bras avec coudes et poignets, jambes
## avec genoux et chevilles ; chaque pièce se change selon l'armure. Le même pour le joueur
## (player.gd) et tous les autres (fighter_view.gd). build(), puis dress() pour les couleurs et
## wear() pour l'équipement ; pose() le met dans une pose (body_pose.gd).

const Body := preload("res://src/view/body_parts.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const Limbs := preload("res://src/view/limbs.gd")
const Riding := preload("res://src/game/riding.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")

## Ce qu'on porte sous l'armure, une entrée par sorte de personne ; « _armored » : ce qui en
## reste quand une armure ou un casque prend la place ; hips : le bas de la tunique ; hat :
## coiffure sans casque ; extras : pièces de métier par-dessus le buste. Un modèle complet : whole().
const TRAVELLER := {"torso": "torse_equipe", "torso_armored": "torse_sac", "hips": "bassin",
		"head": "tete_chaperon", "head_armored": "tete", "hat": "", "extras": [], "person": true}
## La silhouette « femme » : pièces « …_f » et bras un peu plus fins.
const SLIM := Vector3(0.88, 1.0, 0.9)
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
var gear := {}                   ## pièce d'armure (Body.ARMOR) et « boot » -> nœuds
var extras: Array[MeshInstance3D] = [] ## pièces de métier, toujours portées
var meshes: Array[MeshInstance3D] = []

var _person := {}                ## apparence (cosmetics.gd) ; vide : le voyageur de base
var _features: Array[MeshInstance3D] = [] ## coiffe, mèches ou cheveux, ce qui pend, barbe
var _armor := 0
var _boots := 0
var _colors := {}                ## dernières couleurs posées (dress)
var _pattern := "uni"
var _arm_meshes: Array[MeshInstance3D] = []
var _kit := TRAVELLER
var _skin: Array[MeshInstance3D] = [] ## le corps ; le reste de « gear » est l'équipement
var _reach := 0.0
var _upper := 0.0                ## longueurs des bras
var _fore := 0.0
var _fore_tilt := 0.0            ## la poignée est un peu devant l'axe de l'avant-bras
var _hold := Vector3.ZERO        ## la poignée, vue du coude
var _wrist := 0.0                ## de la poignée à la jointure du poignet (0 : poignet raide)
var _along := Basis.IDENTITY     ## quand le poignet plie : du repère du coude au vrai axe de l'avant-bras
var _soft: Array[Array] = []     ## membres souples : [maille, son os, l'os d'avant le tient, l'os d'après]
var _soft_wrists: Array[Array] = [] ## gauche, puis droite : [maille de l'avant-bras, maille de la main]
var _plumb := Vector3.DOWN ## vers où tombe l'étoffe (BodyPose.hang)
var _girth := 0.0 ## rayon de ses cuisses (m)
var _hanging: Array[MeshInstance3D] = [] ## ce qui pend sous la ceinture : la jupe, puis le manteau d'une pièce s'il y en a un


## Une personne sculptée et peinte d'une pièce (src/creatures/folk.gd) : tout porte le nom de son
## modèle, rien ne se met par-dessus, et ses membres sont cousus au buste (soft_joints.gd). arms :
## « elbow » et « hand » (coude sous l'épaule, poignée sous le coude), si ses bras ne sont pas ceux d'un humain.
static func whole(model: String, arms := {}) -> Dictionary:
	var kit := {"model": model, "torso": model + "_torse", "torso_armored": model + "_torse", "hips": model + "_bassin",
			"head": model + "_tete", "head_armored": model + "_tete", "hat": "", "extras": []}
	kit.merge(arms)
	return kit


## reach : distance où l'on cesse de dessiner les pièces (0 : jamais). Un modèle complet n'a pas
## d'autre silhouette : ses pièces ont leurs formes lointaines.
func build(kit := TRAVELLER, reach := 0.0) -> void:
	_kit = kit
	_reach = 0.0 if kit.has("model") else reach
	hips = _bone(self, Vector3.ZERO)
	chest = _bone(self, Vector3.ZERO)
	neck = _bone(chest, Body.NECK)
	torso = _part(chest, _skin)
	skirt = _part(hips, _skin)
	skirt.mesh = Body.piece(kit.get("hips", ""))
	head = _part(neck, _skin)
	head.position = -Body.NECK # pièces dans le repère du modèle
	_features = []
	if kit.get("person", false):
		for i in 4:
			_features.append(_part(head))
	gear = {"torso": [_part(torso)], "waist": [_part(hips)], "head": [_part(head)], "arm": [], "shin": [],
			"boot": [], "foot": []}
	for name: String in kit.extras:
		_extra(torso, name)
		if Body.has_piece(name + Body.LOWER):
			_extra(hips, name + Body.LOWER)
	var elbow: Vector3 = kit.get("elbow", Body.ELBOW)
	_hold = kit.get("hand", Body.HAND - Body.ELBOW)
	_upper = elbow.length()
	_fore = _hold.length()
	_fore_tilt = atan2(-_hold.z, -_hold.y)
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var letter := "g" if i == 0 else "d"
		var leg := _bone(hips, Body.HIP * Vector3(side, 1, 1))
		_part(leg, _skin).mesh = _limb("cuisse_" + letter)
		var knee := _bone(leg, Body.KNEE)
		_part(knee, _skin).mesh = _limb("tibia_" + letter)
		gear.shin.append(_part(knee))
		gear.boot.append(_part(knee))
		var ankle := _bone(knee, Body.ANKLE)
		var foot := _part(ankle, _skin)
		foot.mesh = _limb("pied_" + letter)
		gear.foot.append(_part(ankle))
		for piece: MeshInstance3D in [foot, gear.foot[i]]:
			piece.position = -Body.ANKLE # cotes prises depuis le genou
		legs.append(leg)
		knees.append(knee)
		ankles.append(ankle)
		var arm := _bone(chest, Body.SHOULDER * Vector3(side, 1, 1))
		var upper := _part(arm, _skin)
		upper.mesh = _limb("bras_" + letter)
		var joint := _bone(arm, elbow)
		var fore := _part(joint, _skin)
		fore.mesh = _limb("avant_bras_" + letter)
		_arm_meshes.append_array([upper, fore])
		var bracer := _part(joint)
		bracer.position = -elbow # canon : cotes prises depuis l'épaule
		gear.arm.append(bracer)
		arms.append(arm)
		elbows.append(joint)
		wrists.append(_bone(joint, _hold))
	hand = _bone(elbows[1], _hold)
	fist = _part(wrists[1], _skin)
	fist.mesh = _limb("poing")
	_part(wrists[0], _skin).mesh = _limb("poing_g")
	if kit.has("model"):
		for i in 2:
			_soft.append_array([[_limb_node(arms[i]), arms[i], true, elbows[i]], [_limb_node(elbows[i]), elbows[i], true, null],
					[_limb_node(legs[i]), legs[i], false, knees[i]], [_limb_node(knees[i]), knees[i], true, null]])
			_soft_wrists.append([_limb_node(elbows[i]), _limb_node(wrists[i])])
		_wrist = SoftJoints.HUMAN.wrist_at
		_along = Basis(Vector3.RIGHT, _fore_tilt)
	wear(0, 0)
	if kit.has("model"):
		_hanging = [skirt]
		_girth = SoftJoints.girth(_limb_node(legs[1]).mesh)
		SoftJoints.hang_from(skirt, SoftJoints.HANGS)
		SoftJoints.hang_from(torso, SoftJoints.WAIST.y)
		if torso.mesh != null and torso.mesh.get_aabb().position.y < SoftJoints.SKIRT.top:
			_hanging.append(torso)
	rest()


func _extra(parent: Node3D, name: String) -> void:
	var node := _part(parent)
	node.mesh = Body.piece(name)
	extras.append(node)


## La pièce d'un membre, commune ou de son modèle.
func _limb(part_name: String) -> ArrayMesh:
	return Body.limb(_kit.model + "_" if _kit.has("model") else "", part_name)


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


## Donne leurs plis aux épaules, coudes et genoux d'un modèle cousu. À rappeler après avoir tourné un
## membre sans passer par pose().
func soften() -> void:
	for limb: Array in _soft:
		SoftJoints.bend(limb[0], limb[1], limb[2], limb[3])
	if _wrist > 0.0:
		SoftJoints.bend_torso(torso, arms[1], arms[0])
		SoftJoints.bend_neck(head, neck.basis)
	for i in _soft_wrists.size():
		SoftJoints.bend_wrist(_soft_wrists[i][0], _soft_wrists[i][1], _hold, wrists[i].basis, _side(i), _wrist)
	if _hanging.is_empty():
		return
	var thighs: Array[Basis] = []
	var shins: Array[Basis] = []
	var feet: Array[Basis] = []
	for i in 2:
		thighs.append(legs[i].basis)
		shins.append(thighs[i] * knees[i].basis)
		feet.append(shins[i] * ankles[i].basis)
	SoftJoints.hang(_hanging, hips.basis, thighs, shins, feet, _girth, basis.transposed() * _plumb)
	SoftJoints.bend_waist(torso, skirt, chest.basis, hips.basis)


## Place un bras : la poignée à target, le coude du côté de pole, le poing droit autour du manche
## haft. grip : de combien le poing s'y referme (0 : il reste dans l'axe de son bras).
## Quand le poignet plie, c'est lui que vise l'avant-bras, et la main part de là vers la poignée.
func _pose_arm(i: int, target: Vector3, pole: Vector3, haft: Vector3, grip: float) -> void:
	pole = _free_elbow(i, target, pole)
	_aim_arm(i, target, _fore, pole)
	var closed := _closed_fist(i, haft, grip)
	if _wrist > 0.0:
		# Le poing tourne avec l'avant-bras, qui vise selon où est le poing : on s'en approche, à mi-chemin
		# à chaque fois pour ne pas passer d'un côté à l'autre.
		var out := closed.x * _side(i) * _wrist
		for pass_ in WRIST_PASSES:
			_aim_arm(i, target - out, _fore - _wrist, pole)
			closed = _closed_fist(i, haft, grip)
			var now := closed.x * _side(i) * _wrist
			if now.distance_squared_to(out) < WRIST_NEAR * WRIST_NEAR:
				break
			out = (out + now).normalized() * _wrist
	_set_wrist(i, (arms[i].basis * elbows[i].basis).transposed() * closed)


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

## Silhouette, coiffure et barbe d'une apparence (cosmetics.gd) ; les couleurs : dress().
func set_person(look: Dictionary) -> void:
	_person = look
	wear(_armor, _boots)

## colors et pattern : voir Body.paint. Un modèle complet garde ses couleurs.
func dress(colors: Dictionary, pattern := "uni") -> void:
	_colors = colors
	_pattern = pattern
	for node in _skin:
		node.material_override = Body.folk_paint(_kit.model) if _kit.has("model") else Body.paint(colors, pattern)
	for part: String in gear:
		for node: MeshInstance3D in gear[part]:
			node.material_override = Body.paint(colors, "uni", true)
	for node in extras:
		node.material_override = Body.paint(colors, "uni", true)
	_paint_person()


func wear(armor: int, boots: int) -> void:
	_armor = armor
	_boots = boots
	torso.mesh = Body.piece(_kit.torso_armored if armor > 0 else _kit.torso)
	var helmet := Body.armor("head", armor)
	if _kit.hat != "": # une coiffure de métier ne se retire pas
		helmet = Body.piece(_kit.hat)
	head.mesh = Body.piece(_kit.head_armored if helmet != null and _kit.hat == "" else _kit.head)
	gear.head[0].mesh = helmet
	for part: String in ["torso", "waist", "arm", "shin"]:
		for node: MeshInstance3D in gear[part]:
			node.mesh = Body.armor(part, armor)
	for i in 2:
		gear.boot[i].mesh = Body.boot(boots)
		gear.foot[i].mesh = Body.boot(boots, true)
	if not _person.is_empty():
		_wear_person(helmet != null)


## Remplace la tête et les formes selon l'apparence ; les couleurs sont posées par dress().
func _wear_person(helmet: bool) -> void:
	var female: bool = _person.body == "femme"
	var folk: Dictionary = Cosmetics.PEOPLES[_person.people]
	var suffix: String = "_f" if female else folk.get("torso", "")
	torso.mesh = Body.piece((_kit.torso_armored if _armor > 0 else _kit.torso) + suffix)
	skirt.mesh = Body.piece(_kit.hips + ("_f" if female else ""))
	for node in _arm_meshes:
		node.scale = folk.get("arms", Vector3.ONE) * (SLIM if female else Vector3.ONE)
	_put(head, folk.heads[_person.body])
	var style: Dictionary = Cosmetics.HAIRSTYLES[_person.hair]
	var hooded: bool = not helmet and _person.head == "chaperon"
	var bare := not helmet and not hooded
	_put(_features[0], "capuchon" if hooded else "")
	_put(_features[1], style.bare if bare else (style.locks if hooded else ""))
	_put(_features[2], "" if bare else style.hanging)
	_put(_features[3], Cosmetics.BEARDS[_person.beard].piece)
	_paint_person()


## Chaque pièce de l'apparence dans son image : corps.py ou perso.py.
func _paint_person() -> void:
	if _person.is_empty() or _colors.is_empty():
		return
	for node: MeshInstance3D in _features + [head]:
		node.material_override = Body.person_paint(_colors) \
				if node.get_meta("piece", "") in Body.PERSON_PIECES else Body.paint(_colors, _pattern)


func _put(node: MeshInstance3D, name: String) -> void:
	node.mesh = Body.piece(name)
	node.set_meta("piece", name)
