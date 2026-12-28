extends RefCounted
## Épaules, coudes et genoux souples des personnages détaillés : une manche est cousue au buste et
## passe le coude d'un seul tenant, elle ne tourne donc pas d'un bloc. Chaque sommet garde deux
## parts, rangées dans sa couleur par graver.gd : le bleu, de combien l'os d'avant le tient encore
## (le buste, pour le haut du bras) ; 1 moins l'alpha, de combien il suit déjà l'os d'après
## (l'avant-bras). shaders/body.gdshader le tourne d'autant et body_rig.gd donne les rotations à
## chaque pose. Un maillage sans parts (bleu 0, alpha 1) reste raide. Apparence seule.

const Body := preload("res://src/view/body_parts.gd")

## Réglages du corps humain (m). armpit : creux de l'aisselle droite, vu de l'épaule (x, y) ; la
## manche s'ouvre en éventail autour de lui, de l'emmanchure (debout) jusqu'au bras (couché).
## fan : longueur de manche que vaut tout l'éventail ; sewn, free : sur cette longueur, où la manche
## se décolle du buste et où le bras l'emporte tout à fait ; elbow, knee : demi-hauteur du pli ;
## elbow_at, knee_at : hauteur du coude vu de l'épaule, du genou vu de la hanche.
const HUMAN := {"armpit": Vector2(-0.078, -0.103), "fan": 0.10, "sewn": 0.010, "free": 0.185,
		"elbow": 0.060, "knee": 0.070, "elbow_at": Body.ELBOW.y, "knee_at": Body.KNEE.y}
## Matières dures : un morceau d'un seul tenant (boucle, rivet, épaulière) ne se tord pas, il prend
## les parts de son milieu.
const HARD: Array[String] = ["metal", "os", "bois", "roche", "lueur", "bouclier", "corne", "ivoire", "boucle", "perle"]
## Sauf celles-ci : une cotte de mailles suit le bras comme une étoffe.
const SUPPLE: Array[String] = ["metal_maille"]


## Les parts des sommets d'une surface : x pour l'os d'avant, y pour l'os d'après. Vide si la pièce
## (bras_d, avant_bras_g, cuisse_d, tibia_g…) ne plie pas. material : nom de la matière Blender.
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
				out[i] = Vector2(_held(Vector2(p.x * side, p.y), joints), _past(p.y - float(joints.elbow_at), joints.elbow))
			"avant_bras":
				out[i] = Vector2(1.0 - _past(p.y, joints.elbow), 0.0)
			"cuisse":
				out[i] = Vector2(0.0, _past(p.y - float(joints.knee_at), joints.knee))
			"tibia":
				out[i] = Vector2(1.0 - _past(p.y, joints.knee), 0.0)
	return out


## Les réglages d'un modèle : ceux du corps humain, avec les cotes de son fichier .json (« aisselle » :
## [x, y] ; « coude », « genou » : hauteurs).
static func joints_of(path: String) -> Dictionary:
	var joints := HUMAN.duplicate()
	var sizes: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if sizes is Dictionary:
		if sizes.has("aisselle"):
			joints.armpit = Vector2(sizes.aisselle[0], sizes.aisselle[1])
		joints.elbow_at = sizes.get("coude", joints.elbow_at)
		joints.knee_at = sizes.get("genou", joints.knee_at)
	return joints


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


static func _turn(basis: Basis) -> Vector4:
	var q := basis.get_rotation_quaternion()
	return Vector4(q.x, q.y, q.z, q.w) if q.w >= 0.0 else Vector4(-q.x, -q.y, -q.z, -q.w)


static func _limb(piece: String) -> String:
	for limb: String in ["avant_bras", "bras", "cuisse", "tibia"]:
		if limb in piece:
			return limb
	return ""


## Ce que le buste tient encore : 1 à l'emmanchure, 0 là où le bras est libre.
static func _held(p: Vector2, joints: Dictionary) -> float:
	var from: Vector2 = p - joints.armpit
	var along := float(joints.fan) * clampf(atan2(from.x, from.y) / (PI / 2.0), 0.0, 1.0) if from.y > 0.0 \
			else float(joints.fan) - from.y
	return 1.0 - smoothstep(joints.sewn, joints.free, along)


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
