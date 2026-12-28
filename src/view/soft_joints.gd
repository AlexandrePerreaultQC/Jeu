extends RefCounted
## Épaules, coudes, poignets et genoux souples des personnages détaillés : une manche est cousue au
## buste et passe le coude d'un seul tenant, elle ne tourne donc pas d'un bloc. Chaque sommet garde
## deux parts, rangées dans sa couleur par graver.gd : le bleu, de combien l'os d'avant le tient
## encore (le buste, pour le haut du bras) ; 1 moins l'alpha, de combien il suit déjà l'os d'après
## (l'avant-bras). shaders/body.gdshader le tourne d'autant et body_rig.gd donne les rotations à
## chaque pose. Un maillage sans parts (bleu 0, alpha 1) reste raide. Apparence seule.
## Au poignet, l'avant-bras et la main se partagent le même pli : chacun suit l'autre au-delà de la
## jointure, si bien que la peau et la manchette plient ensemble, quel que soit l'angle du manche.
## Au buste, ce qui est posé sur les bras (châle, cape, collet, fourrure) les suit exactement comme la
## manche qu'il couvre : elle ne passe jamais au travers. Le bleu est la part du bras droit, 1 moins
## l'alpha celle du gauche.

const Body := preload("res://src/view/body_parts.gd")

## Réglages du corps humain (m). armpit : creux de l'aisselle droite, vu de l'épaule (x, y) ; la
## manche s'ouvre en éventail autour de lui, de l'emmanchure (debout) jusqu'au bras (couché).
## fan : longueur de manche que vaut tout l'éventail ; sewn, free : sur cette longueur, où la manche
## se décolle du buste et où le bras l'emporte tout à fait ; elbow, knee, wrist : demi-hauteur du
## pli ; wrist_at : de la poignée à la jointure du poignet ; hold : la poignée, vue du coude ;
## cuff : à cette distance de l'os (de, à), une manche large cesse de plier avec la main ;
## over : ce que porte le bras au buste, à cette distance de son axe (de, à) et à cette hauteur vue
## de l'épaule (over_low, de bas en haut).
const HUMAN := {"armpit": Vector2(-0.078, -0.103), "fan": 0.10, "sewn": 0.010, "free": 0.185,
		"elbow": 0.060, "knee": 0.070, "wrist": 0.024, "wrist_at": 0.082, "cuff": Vector2(0.050, 0.085),
		"hold": Body.HAND - Body.ELBOW, "over": Vector2(0.105, 0.145), "over_low": Vector2(-0.30, -0.20)}
## Matières dures : un morceau d'un seul tenant (boucle, rivet, épaulière) ne se tord pas, il prend
## les parts de son milieu.
const HARD: Array[String] = ["metal", "os", "bois", "ecorce", "bouleau", "roche", "lueur", "bouclier", "corne", "ivoire", "boucle", "perle"]
## Sauf celles-ci : une cotte de mailles suit le bras comme une étoffe.
const SUPPLE: Array[String] = ["metal_maille"]


## Les parts des sommets d'une surface : x pour l'os d'avant, y pour l'os d'après. Vide si la pièce
## (torse, bras_d, avant_bras_g, cuisse_d, tibia_g…) ne plie pas. material : nom de la matière Blender.
static func weights(arrays: Array, piece: String, material: String, joints := HUMAN) -> PackedVector2Array:
	var limb := _limb(piece)
	if limb == "":
		return PackedVector2Array()
	var place: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var is_a := func(start: String) -> bool: return material.begins_with(start)
	if HARD.any(is_a) and not SUPPLE.any(is_a):
		place = _middles(place, arrays[Mesh.ARRAY_INDEX])
	var side := -1.0 if piece.ends_with("_g") else 1.0
	var out := PackedVector2Array()
	out.resize(place.size())
	for i in place.size():
		var p := place[i]
		match limb:
			"bras":
				out[i] = Vector2(_held(Vector2(p.x * side, p.y), joints), _past(p.y - Body.ELBOW.y, joints.elbow))
			"avant_bras":
				out[i] = Vector2(1.0 - _past(p.y, joints.elbow), _hand_part(p, joints))
			"cuisse":
				out[i] = Vector2(0.0, _past(p.y - Body.KNEE.y, joints.knee))
			"tibia":
				out[i] = Vector2(1.0 - _past(p.y, joints.knee), 0.0)
			"poing":
				out[i] = Vector2(0.0, _past(p.x * side + float(joints.wrist_at), joints.wrist))
			"torse":
				out[i] = Vector2(_carried(p - Body.SHOULDER, joints),
						_carried(Vector3(-p.x, p.y, p.z) - Body.SHOULDER, joints))
	return out


## La couleur d'un sommet avec ses parts.
static func painted(color: Color, parts: Vector2) -> Color:
	return Color(color.r, color.g, parts.x, 1.0 - parts.y)


## Tourne une pièce selon sa pose : bone, son os ; before : l'os d'avant le tient encore ; after :
## l'os d'après (null : aucun).
static func bend(node: MeshInstance3D, bone: Node3D, before: bool, after: Node3D) -> void:
	if before:
		node.set_instance_shader_parameter(&"joint_held", _turn(bone.basis.transposed()))
	if after != null:
		node.set_instance_shader_parameter(&"joint_next", _turn(after.basis))
		node.set_instance_shader_parameter(&"joint_next_at", after.position)


## Ce qui est posé sur les épaules suit les bras (droit, gauche).
static func bend_torso(node: MeshInstance3D, right: Node3D, left: Node3D) -> void:
	node.set_instance_shader_parameter(&"joint_held", _turn(right.basis))
	node.set_instance_shader_parameter(&"joint_held_at", right.position)
	node.set_instance_shader_parameter(&"joint_next", _turn(left.basis))
	node.set_instance_shader_parameter(&"joint_next_at", left.position)


## Plie un poignet : fore, la maille de l'avant-bras ; fist, celle de la main ; hold, la poignée vue
## du coude ; hand, le sens de la main (du poignet vers les doigts) vu du coude ; side : 1 à droite,
## -1 à gauche ; at : de la poignée à la jointure.
static func bend_wrist(fore: MeshInstance3D, fist: MeshInstance3D, hold: Vector3, hand: Basis, side: float, at: float) -> void:
	var arm := hold.normalized()
	var fingers := hand.x * side
	fore.set_instance_shader_parameter(&"joint_next", _packed(Quaternion(arm, fingers)))
	fore.set_instance_shader_parameter(&"joint_next_at", hold - arm * at)
	var palm := Vector3(side, 0, 0)
	fist.set_instance_shader_parameter(&"joint_next", _packed(Quaternion(palm, hand.transposed() * arm)))
	fist.set_instance_shader_parameter(&"joint_next_at", -palm * at)


static func _turn(basis: Basis) -> Vector4:
	return _packed(basis.get_rotation_quaternion())


static func _packed(q: Quaternion) -> Vector4:
	return Vector4(q.x, q.y, q.z, q.w) if q.w >= 0.0 else Vector4(-q.x, -q.y, -q.z, -q.w)


static func _limb(piece: String) -> String:
	for limb: String in ["avant_bras", "bras", "cuisse", "tibia", "poing", "torse"]:
		if limb in piece:
			return limb
	return ""


## Ce que le buste tient encore : 1 à l'emmanchure, 0 là où le bras est libre.
static func _held(p: Vector2, joints: Dictionary) -> float:
	var from: Vector2 = p - joints.armpit
	var along := float(joints.fan) * clampf(atan2(from.x, from.y) / (PI / 2.0), 0.0, 1.0) if from.y > 0.0 \
			else float(joints.fan) - from.y
	return 1.0 - smoothstep(joints.sewn, joints.free, along)


## De combien un point du buste (vu de l'épaule droite) suit le bras sur lequel il est posé.
static func _carried(p: Vector3, joints: Dictionary) -> float:
	var armpit: Vector2 = joints.armpit
	var beyond := smoothstep(armpit.x - 0.02, armpit.x + 0.05, p.x) * smoothstep(joints.over_low.x, joints.over_low.y, p.y)
	if beyond <= 0.0:
		return 0.0
	var near := 1.0 - smoothstep(joints.over.x, joints.over.y, Vector2(p.x, p.z).length())
	return beyond * near * (1.0 - _held(Vector2(p.x, p.y), joints))


## De combien un point de l'avant-bras (vu du coude) suit la main : la peau et la manchette, pas le
## bas d'une manche large.
static func _hand_part(p: Vector3, joints: Dictionary) -> float:
	var hold: Vector3 = joints.hold
	var way := hold.normalized()
	var along := p.dot(way)
	var loose := smoothstep(joints.cuff.x, joints.cuff.y, (p - way * along).length())
	return _past(hold.length() - float(joints.wrist_at) - along, joints.wrist) * (1.0 - loose)


## 0 bien au-dessus d'une articulation, 1 bien au-dessous, la moitié juste dessus.
static func _past(above: float, blend: float) -> float:
	return smoothstep(blend, -blend, above)


## Le milieu du morceau d'un seul tenant auquel appartient chaque sommet.
static func _middles(at: PackedVector3Array, index: PackedInt32Array) -> PackedVector3Array:
	var owner := PackedInt32Array()
	owner.resize(at.size())
	var welded := {} # position -> premier sommet à cet endroit (les coutures coupent la maille)
	for i in at.size():
		owner[i] = welded.get_or_add(Vector3i((at[i] * 10000.0).round()), i)
	for t in range(0, index.size(), 3):
		for k: int in [1, 2]:
			owner[_root(owner, index[t + k])] = _root(owner, index[t])
	var boxes := {}
	for i in at.size():
		var root := _root(owner, i)
		boxes[root] = (boxes[root] as AABB).expand(at[i]) if boxes.has(root) else AABB(at[i], Vector3.ZERO)
	var out := PackedVector3Array()
	out.resize(at.size())
	for i in at.size():
		out[i] = (boxes[_root(owner, i)] as AABB).get_center()
	return out


static func _root(owner: PackedInt32Array, i: int) -> int:
	while owner[i] != i:
		owner[i] = owner[owner[i]]
		i = owner[i]
	return i
