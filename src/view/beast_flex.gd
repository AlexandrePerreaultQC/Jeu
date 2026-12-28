extends RefCounted
## Le corps souple des bêtes : dos qui s'arrondit, se creuse et suit les virages, encolure et nuque
## qui plient, queue et oreilles qui traînent, côtes qui se gonflent. Le tronc et la tête sont deux
## mailles d'un bloc : shaders/beast.gdshader les plie selon la place de chaque point. Ici, les cotes
## de ces plis, et le même calcul pour ce qui s'y accroche (épaules, hanches, encolure, lanternes).
## Aucune décision : beast_motion.gd dit de combien plier. Apparence seule.

const BeastShader := preload("res://shaders/beast.gdshader")
const BossFlex := preload("res://src/view/boss_flex.gd")

const NOWHERE := Vector2.ZERO
## Ce qui ne se déduit pas de la forme (AnimalView.SHAPES), en mètres ; chaque point est (y, z).
##   muzzle  bout du museau, dans le repère de la tête : il descend jusqu'au sol pour brouter
##   tail    racine et bout de la queue, dans le repère du corps ; sans cette clé, elle ne bouge pas
##   rump    plan qui sépare la queue de la croupe [sa normale (y, z), son fondu, son écart à la racine]
##   hair    vrai : la queue est tout ce qui est crins, avec ce qu'elle porte (TRAIN), sans « rump »
##   ears    pied des oreilles, dans le repère de la tête ; leur hauteur ; leur écart du milieu
const PARTS := {
	"rabbit": {"muzzle": Vector2(0.02, -0.16), "tail": [Vector2(0.235, 0.195), Vector2(0.262, 0.24)],
			"rump": [Vector2(0.25, 0.97), 0.02, 0.0], "ears": [Vector2(0.10, -0.04), 0.15, 0.008]},
	"fox": {"muzzle": Vector2(0.075, -0.285), "tail": [Vector2(0.47, 0.34), Vector2(0.27, 0.88)],
			"rump": [Vector2(-0.2, 0.98), 0.08, 0.0], "ears": [Vector2(0.18, -0.11), 0.08, 0.02]},
	"sheep": {"muzzle": Vector2(0.06, -0.45)},
	"deer": {"muzzle": Vector2(0.33, -0.46), "tail": [Vector2(1.12, 0.55), Vector2(0.93, 0.64)],
			"rump": [Vector2(0.0, 1.0), 0.05, 0.0]},
	"boar": {"muzzle": Vector2(-0.24, -0.54), "tail": [Vector2(0.70, 0.60), Vector2(0.44, 0.63)],
			"rump": [Vector2(0.0, 1.0), 0.015, -0.005], "ears": [Vector2(0.10, -0.195), 0.07, 0.08]},
	"wolf": {"muzzle": Vector2(0.13, -0.42), "tail": [Vector2(0.80, 0.53), Vector2(0.26, 0.74)],
			"rump": [Vector2(0.0, 1.0), 0.05, 0.0], "ears": [Vector2(0.23, -0.13), 0.10, 0.03]},
	"bear": {"muzzle": Vector2(-0.15, -0.69)},
	"pony": {"muzzle": Vector2(0.03, -0.633), "tail": [Vector2(1.08, 0.74), Vector2(0.45, 0.90)], "hair": true,
			"ears": [Vector2(0.455, -0.375), 0.08, 0.03]},
	"horse": {"muzzle": Vector2(0.137, -0.862), "tail": [Vector2(1.36, 0.90), Vector2(0.50, 1.05)], "hair": true,
			"ears": [Vector2(0.665, -0.548), 0.11, 0.035]},
	"courser": {"muzzle": Vector2(0.197, -0.911), "tail": [Vector2(1.41, 0.92), Vector2(0.50, 1.07)], "hair": true,
			"ears": [Vector2(0.715, -0.585), 0.11, 0.035]},
	"warhorse": {"muzzle": Vector2(0.162, -0.862), "tail": [Vector2(1.46, 0.95), Vector2(0.55, 1.10)], "hair": true,
			"ears": [Vector2(0.68, -0.545), 0.11, 0.035]},
}
## Ce que porte une queue de crins (anneaux, rubans, mèches de braise) : les morceaux qui tiennent tout
## entiers derrière sa racine, à « slack » près, et à moins de « wide » du milieu (m).
const TRAIN := {"slack": 0.015, "wide": 0.13}
## Le dos plie entre les épaules et les hanches, autour d'un axe à cette part du corps ; les côtes :
## leur milieu et leur demi-longueur, en part de la longueur.
const BACK := {"axis": 0.72, "ribs": -0.06, "span": 0.34}
## L'encolure commence et finit de plier à ces parts de sa longueur, autour d'un point à « crest » de son
## axe, du côté des crins : la crinière ne bosse pas quand la tête descend. nape : demi-largeur du
## fondu de la nuque, en part de la longueur de la tête.
const NECK := {"from": -0.10, "to": 0.72, "crest": 0.16, "nape": 0.16}

var back := Vector4.ONE      ## hauteur de l'axe, demi-longueur qui plie, milieu et demi-longueur des côtes
var neck := Vector3.ZERO     ## pied de l'encolure, dans le repère du corps
var pivot := Vector3.ZERO    ## le point autour duquel elle plie, dans celui de la tête
var nape := Vector3.ZERO     ## la nuque, de même
var muzzle := Vector3.ZERO

var _parts: Dictionary
var _nape_out := Vector4.ZERO
var _spine := Vector4.ZERO   ## dernier pli envoyé, pour spine_at() et neck_point()
var _neck_turn := Quaternion.IDENTITY
var _nape_turn := Quaternion.IDENTITY
var _longer := 0.0


## shape : une entrée d'AnimalView.SHAPES.
func _init(kind: String, shape: Dictionary) -> void:
	_parts = PARTS[kind]
	var long: float = shape.long
	back = Vector4(float(shape.leg) + float(shape.deep) * float(BACK.axis), long * 0.36,
			long * float(BACK.ribs), long * float(BACK.span))
	neck = Vector3(0, float(shape.leg) + float(shape.deep) * 0.75 + float(shape.hump), -long * 0.45)
	nape = Vector3(0, shape.neck[1], -float(shape.neck[0]))
	pivot = Vector3(0, -nape.z, nape.y) * float(NECK.crest)
	muzzle = _point(_parts.muzzle)
	var face := muzzle - nape
	var out := (face.normalized() + nape.normalized()).normalized() # entre l'encolure et la tête
	_nape_out = Vector4(out.x, out.y, out.z, face.length() * float(NECK.nape))


## La matière « paint » de la bête, pour une pièce qui plie (« corps » ou « tete »).
func supple(paint: ShaderMaterial, piece: String) -> ShaderMaterial:
	var out: ShaderMaterial = paint.duplicate()
	out.shader = BeastShader
	if piece == "tete":
		out.set_shader_parameter("head_piece", true)
		out.set_shader_parameter("neck_at", pivot)
		out.set_shader_parameter("nape_at", nape)
		out.set_shader_parameter("nape_out", _nape_out)
		out.set_shader_parameter("neck_ease", Vector2(NECK.from, NECK.to))
		if _parts.has("ears"):
			var at: Vector2 = _parts.ears[0]
			out.set_shader_parameter("ear", Vector4(at.x, at.y, _parts.ears[1], _parts.ears[2]))
		return out
	out.set_shader_parameter("back", back)
	if _parts.has("tail"):
		var root := _point(_parts.tail[0])
		out.set_shader_parameter("tail_at", root)
		out.set_shader_parameter("tail_along", _point(_parts.tail[1]) - root)
		out.set_shader_parameter("hairy_tail", _parts.get("hair", false))
		if _parts.has("rump"):
			var rump: Array = _parts.rump
			out.set_shader_parameter("rump", Vector4(rump[2], (rump[0] as Vector2).x, (rump[0] as Vector2).y, rump[1]))
	return out


## Plie le tronc. spine : dos rond (+), courbé vers la gauche (+), tordu (hanches moins épaules), souffle ;
## tail : racine levée, vers la gauche ; bout levé, vers la gauche (rad).
func bend_back(node: MeshInstance3D, spine: Vector4, tail: Vector4) -> void:
	_spine = spine
	node.set_instance_shader_parameter(&"spine", spine)
	node.set_instance_shader_parameter(&"tail", tail)


## Plie la tête. turn et nod : encolure et nuque (tangage, lacet, roulis) ; longer : encolure allongée
## (part) ; ears : oreilles couchées (rad).
func bend_neck(node: MeshInstance3D, turn: Vector3, nod: Vector3, longer: float, ears: float) -> void:
	_neck_turn = Quaternion.from_euler(turn)
	_nape_turn = Quaternion.from_euler(nod)
	_longer = longer
	node.set_instance_shader_parameter(&"neck_turn", _packed(_neck_turn))
	node.set_instance_shader_parameter(&"nape_turn", _packed(_nape_turn))
	node.set_instance_shader_parameter(&"stretch", Vector2(longer, ears))


## Où va la tranche du corps à cette place le long du dos : ce qui y est accroché la suit.
func spine_at(z: float) -> Transform3D:
	var u := clampf(z, -back.y, back.y)
	var k := u / back.y
	var sag := 0.5 * u * k
	var turned := Basis.from_euler(Vector3(_spine.x * k, -_spine.y * k, _spine.z * k))
	var middle := Vector3(0, back.x, u)
	return Transform3D(turned, Vector3(-_spine.y * sag, back.x - _spine.x * sag, u) - turned * middle)


## Où va un point de la tête, dans le repère de sa pièce.
func neck_point(p: Vector3) -> Vector3:
	var up := p.dot(nape) / nape.length_squared()
	var out := Vector3(_nape_out.x, _nape_out.y, _nape_out.z)
	var head := smoothstep(-_nape_out.w, _nape_out.w, (p - nape).dot(out))
	var q := nape + Quaternion.IDENTITY.slerp(_nape_turn, head) * (p - nape) + nape * _longer * clampf(up, 0.0, 1.0)
	return pivot + Quaternion.IDENTITY.slerp(_neck_turn, smoothstep(float(NECK.from), float(NECK.to), up)) * (q - pivot)


## Les sommets du tronc que sa queue de crins emporte en plus des crins (TRAIN), 1 ou 0 ; vide si cette
## bête n'en a pas. graver.gd les note dans le vert de leur couleur, où le shader les lit.
static func worn_on_tail(kind: String, at: PackedVector3Array, index: PackedInt32Array) -> PackedByteArray:
	var out := PackedByteArray()
	if not PARTS.get(kind, {}).get("hair", false):
		return out
	out.resize(at.size())
	var from: float = (PARTS[kind].tail[0] as Vector2).y - float(TRAIN.slack)
	var owner := BossFlex.islands(at, index)
	var held := {} # morceaux dont un sommet au moins est ailleurs
	for i in at.size():
		if at[i].z < from or absf(at[i].x) > float(TRAIN.wide):
			held[owner[i]] = true
	for i in at.size():
		out[i] = int(not held.has(owner[i]))
	return out


static func _point(at: Vector2) -> Vector3:
	return Vector3(0, at.x, at.y)


static func _packed(q: Quaternion) -> Vector4:
	return Vector4(q.x, q.y, q.z, q.w) if q.w >= 0.0 else Vector4(-q.x, -q.y, -q.z, -q.w)
