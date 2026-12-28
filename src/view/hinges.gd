extends RefCounted
## Coudes, genoux et chevilles des grandes silhouettes (boss_view.gd). Les pièces restent d'un
## bloc : graver.gd range dans la couleur de chaque sommet de combien il suit l'articulation
## (bleu : coude ou genou ; alpha : 1 moins la cheville, pour qu'un maillage sans poids, d'alpha 1,
## ne bouge pas) et shaders/body.gdshader plie la pièce autour du point donné ici. Repère d'une pièce : origine à l'épaule ou à la hanche, avant vers -Z, mètres
## à la taille 1. Apparence seule.

const Limbs := preload("res://src/view/limbs.gd") # os du haut et pli d'un membre à deux os

## Où plient les membres ; sole : le dessous du pied ; blend : demi-hauteur du pli (m) ; foot :
## [pointe, talon] du pied, en long (m) : il se lève autour de l'une ou de l'autre.
const TROLL := {"elbow": Vector3(0, -0.34, 0.045), "knee": Vector3(0, -0.31, -0.04),
		"ankle": Vector3(0, -0.585, 0.03), "sole": Vector3(0, -0.70, 0.0), "blend": 0.065, "foot": [-0.26, 0.10]}
const KNIGHT := {"elbow": Vector3(0, -0.352, 0.014), "knee": Vector3(0, -0.40, -0.012),
		"ankle": Vector3(0, -0.79, 0.010), "sole": Vector3(0, -0.85, 0.0), "blend": 0.04, "foot": [-0.19, 0.06]}
## Par modèle (début du nom des pièces, clé « model » de BossView.SHAPES). Sans entrée : membres
## raides, comme avant.
const JOINTS := {"troll_mousse": TROLL, "troll_epaves": TROLL, "troll_clochers": TROLL,
		"chevalier_gisant": KNIGHT, "chevalier_ronces": KNIGHT, "chevalier_epees": KNIGHT,
		"sorcier_menhirs": {"elbow": Vector3(0, -0.36, 0.012), "knee": Vector3(0, -0.34, -0.008),
				"ankle": Vector3(0, -0.61, 0.008), "sole": Vector3(0, -0.70, 0.0), "blend": 0.07, "foot": [-0.18, 0.06]},
		"sorcier_corbeau": {"elbow": Vector3(0, -0.36, 0.008), "knee": Vector3(0, -0.36, -0.010),
				"ankle": Vector3(0, -0.63, 0.012), "sole": Vector3(0, -0.695, 0.0), "blend": 0.06, "foot": [-0.16, 0.10]},
		"golem_obsidienne": {"elbow": Vector3(0, -0.392, 0.0), "knee": Vector3(0, -0.306, -0.004),
				"ankle": Vector3(0, -0.60, 0.0), "sole": Vector3(0, -0.70, 0.0), "blend": 0.045, "foot": [-0.22, 0.10]}}

const SOFT: Array[String] = ["cuir_troll", "derme", "metal_derme", "peau"] ## la chair plie en douceur
const RIGID := 0.2          ## hors chair, un morceau moins haut que ça (m) suit d'un bloc
const ANKLE_BLEND := 0.04   ## demi-hauteur du pli de la cheville (m)
const STAND_BEND := 0.4     ## genoux fléchis même à l'arrêt (rad)
const ANKLE := [-1.35, 0.85] ## la cheville ne tourne pas plus : pointe tendue, pointe relevée (rad)


## Les articulations d'un modèle, vide s'il n'en a pas.
static func of(model: String) -> Dictionary:
	return JOINTS.get(model, {})


## Poids de pliage des sommets d'une surface (graver.gd) : x pour le coude ou le genou, y pour la
## cheville. Vide si la pièce n'a pas d'articulation. material : nom de la matière Blender.
static func weights(arrays: Array, piece: String, material: String) -> PackedVector2Array:
	var arm := piece.ends_with("_bras")
	if not arm and not piece.ends_with("_jambe"):
		return PackedVector2Array()
	var data := of(piece.trim_suffix("_bras").trim_suffix("_jambe"))
	if data.is_empty():
		return PackedVector2Array()
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var main: float = data.elbow.y if arm else data.knee.y
	var height := PackedFloat32Array()
	height.resize(at.size())
	for i in at.size():
		height[i] = at[i].y
	if not SOFT.any(func(start: String) -> bool: return material.begins_with(start)):
		_stiffen(height, at, arrays[Mesh.ARRAY_INDEX])
	var out := PackedVector2Array()
	out.resize(at.size())
	for i in at.size():
		var end := 0.0 if arm else smoothstep(data.ankle.y + ANKLE_BLEND, data.ankle.y - ANKLE_BLEND, height[i])
		out[i] = Vector2(smoothstep(main + data.blend, main - data.blend, height[i]), end)
	return out


## La couleur d'un sommet avec ses poids de pliage (weights).
static func painted(color: Color, bend: Vector2) -> Color:
	return Color(color.r, color.g, bend.x, 1.0 - bend.y)


## Un anneau, une pierre ne se tordent pas : chaque petit morceau d'un seul tenant prend la
## hauteur de son milieu.
static func _stiffen(height: PackedFloat32Array, at: PackedVector3Array, index: PackedInt32Array) -> void:
	var owner := PackedInt32Array()
	owner.resize(at.size())
	var welded := {} # position -> premier sommet à cet endroit (les coutures coupent la maille)
	for i in at.size():
		owner[i] = welded.get_or_add(Vector3i((at[i] * 10000.0).round()), i)
	for t in range(0, index.size(), 3):
		for k: int in [1, 2]:
			owner[_root(owner, index[t + k])] = _root(owner, index[t])
	var spans := {} # racine du morceau -> (bas, haut)
	for i in at.size():
		var root := _root(owner, i)
		var span: Vector2 = spans.get(root, Vector2(at[i].y, at[i].y))
		spans[root] = Vector2(minf(span.x, at[i].y), maxf(span.y, at[i].y))
	for i in at.size():
		var span: Vector2 = spans[_root(owner, i)]
		if span.y - span.x <= RIGID:
			height[i] = (span.x + span.y) * 0.5


static func _root(owner: PackedInt32Array, i: int) -> int:
	while owner[i] != i:
		owner[i] = owner[owner[i]]
		i = owner[i]
	return i


## Donne à un membre sa propre matière, qu'on plie ensuite avec bend(). at : le pli ; end : le
## second (la cheville).
static func hinge(node: MeshInstance3D, at: Vector3, end := Vector3.ZERO) -> void:
	var paint: ShaderMaterial = node.material_override.duplicate()
	paint.set_shader_parameter("bend_at", at)
	paint.set_shader_parameter("bend_end_at", end)
	node.material_override = paint


## angle > 0 : le bas de la pièce passe devant (coude) ; < 0 : derrière (genou).
static func bend(node: MeshInstance3D, angle: float, end := 0.0) -> void:
	var paint := node.material_override as ShaderMaterial
	paint.set_shader_parameter("bend", angle)
	paint.set_shader_parameter("bend_end", end)


## Où se retrouve un point du bas de la pièce quand elle plie (la poignée d'une arme).
static func turned(point: Vector3, around: Vector3, angle: float) -> Vector3:
	return around + (point - around).rotated(Vector3.RIGHT, angle)


## Distance de la hanche à la cheville, à la taille 1 : debout, genoux à peine fléchis ; ou jambe tendue.
static func stand_reach(data: Dictionary, bent := STAND_BEND) -> float:
	var thigh: Vector3 = data.knee
	var shin: Vector3 = data.ankle - data.knee
	var rest := (_lean(thigh) - _lean(shin) if bent > 0.0 else 0.0) + bent
	return sqrt(thigh.length_squared() + shin.length_squared()
			+ 2.0 * thigh.length() * shin.length() * cos(rest))


## La cheville, vue du dessous du pied posé à plat, quand il se lève sur sa pointe (tip < 0) ou sur son
## talon (tip > 0) (taille 1).
static func ankle_over(data: Dictionary, tip: float) -> Vector3:
	var up: Vector3 = data.ankle - data.sole
	var pivot := Vector3(0, 0, data.foot[0 if tip < 0.0 else 1])
	return pivot + (up - pivot).rotated(Vector3.RIGHT, tip)


## Hauteur qu'il faut à la cheville pour que le pied, incliné de « pitch », ne passe pas sous le sol (taille 1).
static func clearance(data: Dictionary, pitch: float) -> float:
	var up: Vector3 = data.ankle - data.sole
	var low := 0.0
	for z: float in data.foot:
		low = minf(low, (Vector3(0, 0, z) - up).rotated(Vector3.RIGHT, pitch).y)
	return -low


## Jambe à deux os : mène la cheville à « to » (vu de la hanche, taille 1), le pied incliné de « pitch »
## (rad : < 0 la pointe en bas). Rend [Basis de la hanche, pli du genou, pli de la cheville]. Si la cheville ne
## peut pas tourner autant, le pied penche davantage et la jambe remonte, pour qu'il reste posé.
static func reach(data: Dictionary, to: Vector3, pitch: float) -> Array:
	var leg := _solve(data, to, pitch)
	var off := wrapf(pitch - pitch_of(leg[0]) - float(leg[1]) - float(leg[2]), -PI, PI)
	if absf(off) < 0.01:
		return leg
	return _solve(data, to + Vector3.UP * (clearance(data, pitch - off) - clearance(data, pitch)), pitch - off)


static func _solve(data: Dictionary, to: Vector3, pitch: float) -> Array:
	var thigh: Vector3 = data.knee
	var shin: Vector3 = data.ankle - data.knee
	var solved := Limbs.solve(Vector3.ZERO, to, thigh.length(), shin.length(), Vector3.FORWARD, -1.0)
	# La pièce au repos n'est pas droite (genou en avant) : on retire ce pli de départ.
	var basis: Basis = solved[0] * Basis(Vector3.RIGHT, -_lean(thigh))
	var knee: float = minf(_lean(thigh) - _lean(shin) - float(solved[1]), 0.15)
	var ankle := wrapf(pitch - pitch_of(basis) - knee, -PI, PI)
	return [basis, knee, clampf(ankle, ANKLE[0], ANKLE[1])]


## De combien ce repère est basculé en arrière (rad, sur tout le tour).
static func pitch_of(basis: Basis) -> float:
	return atan2(basis.y.z, basis.y.y)


## Angle vers l'avant d'un os qui descend.
static func _lean(bone: Vector3) -> float:
	return atan2(-bone.z, -bone.y)
