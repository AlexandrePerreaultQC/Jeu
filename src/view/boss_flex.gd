extends RefCounted
## Le buste souple des boss (boss_view.gd) : ils plient à la taille, tournent la tête, leur poitrine se
## gonfle, leurs robes et leurs capes traînent. Le buste, la tête et la robe sont une seule maille ;
## chaque sommet y garde de combien il suit la poitrine, la tête (bleu) et l'étoffe (alpha moins un),
## rangés une fois pour toutes par graver.gd ou assouplir.gd ; shaders/boss.gdshader la plie. Ici, où
## ça plie, et le même calcul pour ce qui s'y accroche (épaules, lumières). Aucune décision :
## boss_motion.gd et boss_gestures.gd disent de combien. Apparence seule.
## Après un changement de PARTS : godot --headless --path . -s tools/blender/assouplir.gd

const BossShader := preload("res://shaders/boss.gdshader")

## Par modèle (« model » de BossView.SHAPES), en mètres à la taille 1, -Z devant ; un point est (y, z).
##   waist   la taille ; blend : demi-hauteur du pli
##   neck    la nuque : la tête tourne autour ; elle est du côté « out » de ce point (fondu « fade »),
##           au-dessus de « low » [où elle commence, où elle est entière], à moins de « wide » de l'axe
##           [de même, sauf au-dessus de « flare » : bois et plumets] et devant « back »
##   hard    boîtes des ornements d'un bloc portés par la poitrine : ils ne plient jamais ; tall : de
##           même, mais seulement ceux plus hauts que SOFT
##   cloth   étoffes : dans cette boîte, elle pend de « top » (immobile) à « hem » (y)
##   legs    part du pas que l'étoffe suit ; ribs : milieu, demi-hauteur et ampleur du souffle
const TROLL_HEAD := {"out": Vector2(0.42, -0.91), "fade": 0.09, "low": [1.17, 1.31], "wide": [0.30, 0.42], "back": 0.12}
const PARTS := {
	"troll_mousse": {"waist": Vector2(0.86, 0.0), "blend": 0.17, "neck": Vector2(1.38, -0.16), "head": TROLL_HEAD, "hard": [],
			"cloth": [{"box": AABB(Vector3(-0.6, 0.0, -0.6), Vector3(1.2, 0.70, 1.3)), "top": 0.68, "hem": 0.32}],
			"legs": 0.5, "ribs": Vector3(1.12, 0.34, 0.030)},
	"troll_epaves": {"waist": Vector2(0.86, 0.0), "blend": 0.17, "neck": Vector2(1.38, -0.16), "head": TROLL_HEAD,
			"hard": [AABB(Vector3(-0.3, 1.62, -0.6), Vector3(0.34, 0.6, 0.26)), AABB(Vector3(-0.2, 0.7, 0.3), Vector3(0.4, 1.5, 0.4))],
			"tall": [AABB(Vector3(-0.2, 0.7, -0.6), Vector3(0.32, 1.45, 1.25))], # l'arc de sa lanterne
			"cloth": [{"box": AABB(Vector3(-0.6, 0.0, -0.6), Vector3(1.2, 0.70, 1.3)), "top": 0.68, "hem": 0.36}],
			"legs": 0.5, "ribs": Vector3(1.12, 0.34, 0.030)},
	"troll_clochers": {"waist": Vector2(0.86, 0.0), "blend": 0.17, "neck": Vector2(1.38, -0.16), "head": TROLL_HEAD,
			"hard": [AABB(Vector3(-0.7, 0.7, 0.18), Vector3(1.4, 1.5, 0.6))],
			"cloth": [{"box": AABB(Vector3(-0.6, 0.0, -0.6), Vector3(1.2, 0.70, 1.3)), "top": 0.68, "hem": 0.36}],
			"legs": 0.5, "ribs": Vector3(1.12, 0.34, 0.030)},
	"sorcier_menhirs": {"waist": Vector2(0.92, 0.02), "blend": 0.14, "neck": Vector2(1.50, 0.03),
			"head": {"out": Vector2(1.0, 0.0), "fade": 0.05, "wide": [0.20, 0.26], "back": 0.21},
			"hard": [AABB(Vector3(-0.8, 1.15, 0.19), Vector3(1.6, 1.3, 0.4))],
			"cloth": [{"box": AABB(Vector3(-0.6, -0.1, -0.5), Vector3(1.2, 0.98, 1.0)), "top": 0.84, "hem": 0.03}],
			"legs": 0.9, "ribs": Vector3(1.20, 0.26, 0.025)},
	"sorcier_corbeau": {"waist": Vector2(0.98, 0.04), "blend": 0.14, "neck": Vector2(1.55, 0.02),
			"head": {"out": Vector2(0.80, -0.60), "fade": 0.05, "wide": [0.11, 0.15], "flare": 1.77, "back": 0.12},
			"hard": [],
			"cloth": [{"box": AABB(Vector3(-0.6, -0.1, -0.6), Vector3(1.2, 1.05, 1.2)), "top": 0.90, "hem": 0.04}],
			"legs": 0.9, "ribs": Vector3(1.22, 0.26, 0.030)},
	"golem_obsidienne": {"waist": Vector2(0.96, 0.02), "blend": 0.14, "neck": Vector2(1.55, -0.04),
			"head": {"out": Vector2(0.90, -0.44), "fade": 0.05, "wide": [0.36, 0.44], "back": 0.60}, "hard": [],
			"cloth": [], "legs": 0.0, "ribs": Vector3(1.25, 0.30, 0.022)},
	"chevalier_gisant": {"waist": Vector2(0.98, 0.03), "blend": 0.13, "neck": Vector2(1.55, 0.02),
			"head": {"out": Vector2(1.0, 0.0), "fade": 0.05, "wide": [0.17, 0.20], "back": 0.20},
			"hard": [AABB(Vector3(-0.6, 0.5, 0.19), Vector3(1.2, 2.2, 0.3))], "cloth": [], "legs": 0.0,
			"ribs": Vector3(1.28, 0.24, 0.008)},
	"chevalier_ronces": {"waist": Vector2(0.98, 0.0), "blend": 0.12, "neck": Vector2(1.56, 0.0), "head": {"out": Vector2(1.0, 0.0), "fade": 0.05, "wide": [0.17, 0.20], "flare": 1.76, "back": 0.20},
			"hard": [],
			"cloth": [{"box": AABB(Vector3(-0.6, 0.0, 0.03), Vector3(1.2, 1.5, 0.5)), "top": 1.38, "hem": 0.22},
					{"box": AABB(Vector3(-0.4, 0.0, -0.4), Vector3(0.8, 0.74, 0.35)), "top": 0.72, "hem": 0.22}],
			"legs": 0.4, "ribs": Vector3(1.24, 0.24, 0.016)},
	"chevalier_epees": {"waist": Vector2(0.98, 0.0), "blend": 0.12, "neck": Vector2(1.56, 0.0), "head": {"out": Vector2(1.0, 0.0), "fade": 0.05, "wide": [0.18, 0.21], "back": 0.34},
			"hard": [AABB(Vector3(-0.8, 1.0, 0.10), Vector3(1.6, 1.2, 0.9))],
			"cloth": [{"box": AABB(Vector3(-0.6, 0.0, 0.03), Vector3(1.2, 1.5, 0.5)), "top": 1.38, "hem": 0.20},
					{"box": AABB(Vector3(-0.4, 0.0, -0.4), Vector3(0.8, 0.72, 0.35)), "top": 0.70, "hem": 0.30}],
			"legs": 0.4, "ribs": Vector3(1.24, 0.24, 0.0)},
}
const MOUTH := Vector3(0, 0.10, -0.30) ## la bouche, vue de la nuque (m)
const TORSO := "_corps"
const SOFT := 0.45 ## un morceau d'un seul tenant plus haut que ça (m) plie, sauf « hard » ; les autres suivent d'un bloc

var waist := Vector3.ZERO
var neck := Vector3.ZERO

var _parts: Dictionary
var _chest := Transform3D.IDENTITY ## dernier pli envoyé
var _crown := Transform3D.IDENTITY


func _init(model: String) -> void:
	_parts = PARTS[model]
	waist = _point(_parts.waist)
	neck = _point(_parts.neck)


## Donne au buste la matière qui plie : une copie, car ses bras et ses jambes gardent celle des membres.
func dress(node: MeshInstance3D) -> void:
	var paint: ShaderMaterial = node.material_override.duplicate()
	node.material_override = paint
	paint.shader = BossShader
	paint.set_shader_parameter("waist_at", waist)
	paint.set_shader_parameter("neck_at", neck)
	paint.set_shader_parameter("ribs", _parts.ribs)
	paint.set_shader_parameter("legs", _parts.legs)


## turn : la poitrine par rapport au bassin ; nod : la tête par rapport à la poitrine ; rise : la
## poitrine se lève (m) ; swell : elle se gonfle (part de « ribs ») ; sway : bas de l'étoffe, de côté et en
## long (m) ; strides : où sont le pied droit et le gauche, en long (m) ; flat : couché, l'étoffe retombe à
## plat (1 sur le dos, -1 face contre terre).
func bend(node: MeshInstance3D, turn: Quaternion, nod: Quaternion, rise: float, swell: float, sway: Vector2, strides: Vector2, flat := 0.0) -> void:
	node.set_instance_shader_parameter(&"waist_turn", _packed(turn))
	node.set_instance_shader_parameter(&"neck_turn", _packed(nod))
	node.set_instance_shader_parameter(&"chest_move", Vector3(rise, swell, flat))
	node.set_instance_shader_parameter(&"cloth", Vector4(sway.x, sway.y, strides.x, strides.y))
	_chest = Transform3D(Basis(turn), waist - Basis(turn) * waist + Vector3.UP * rise)
	_crown = _chest * Transform3D(Basis(nod), neck - Basis(nod) * neck)


## Où vont la poitrine et la tête, dans le repère du corps : ce qui y est accroché les suit.
func chest() -> Transform3D:
	return _chest


func crown() -> Transform3D:
	return _crown


## La bouche, dans le repère de la tête.
func mouth() -> Vector3:
	return neck + MOUTH


# --- Poids, à la gravure -------------------------------------------------------

## Poids de chaque sommet du buste « piece » : x, de 0 (bassin) à 0,5 (poitrine) puis 1 (tête) ; y,
## étoffe, de 0 à 1. Vide si cette pièce n'est pas un buste de boss.
static func weights(at: PackedVector3Array, index: PackedInt32Array, piece: String) -> PackedVector2Array:
	var out := PackedVector2Array()
	var parts: Dictionary = PARTS.get(piece.trim_suffix(TORSO), {})
	if parts.is_empty() or not piece.ends_with(TORSO):
		return out
	out.resize(at.size())
	var owner := _islands(at, index)
	var boxes := {}
	for i in at.size():
		var box: AABB = boxes.get(owner[i], AABB(at[i], Vector3.ZERO))
		boxes[owner[i]] = box.expand(at[i])
	var blocks := {} # morceau -> son poids, s'il est d'un bloc
	for island: int in boxes:
		var box: AABB = boxes[island]
		var limits: Array = parts.hard + (parts.get("tall", []) if box.size.y >= SOFT else [])
		var hard := limits.any(func(limit: AABB) -> bool: return limit.encloses(box))
		if hard:
			blocks[island] = Vector2(0.5, 0.0)
		elif box.size.y < SOFT:
			blocks[island] = _weight(box.get_center(), box, parts)
	for i in at.size():
		var weight: Vector2 = blocks[owner[i]] if blocks.has(owner[i]) else _weight(at[i], boxes[owner[i]], parts)
		out[i] = weight
	return out


static func _weight(p: Vector3, island: AABB, parts: Dictionary) -> Vector2:
	var waist_y: float = parts.waist.x
	var trunk := smoothstep(waist_y - float(parts.blend), waist_y + float(parts.blend), p.y)
	var how: Dictionary = parts.head
	var off := Vector2(p.y, p.z) - (parts.neck as Vector2)
	var head := smoothstep(-float(how.fade), float(how.fade), off.dot(how.out)) \
			* (1.0 if p.y > float(how.get("flare", INF)) else 1.0 - smoothstep(how.wide[0], how.wide[1], absf(p.x))) * (1.0 - smoothstep(float(how.back) - 0.03, float(how.back) + 0.03, p.z))
	if how.has("low"):
		head *= smoothstep(how.low[0], how.low[1], p.y)
	var hang := 0.0
	for cloth: Dictionary in parts.cloth:
		if (cloth.box as AABB).has_point(p) and (cloth.box as AABB).has_point(island.get_center() if island.size.y < SOFT else p):
			hang = maxf(hang, clampf((float(cloth.top) - p.y) / (float(cloth.top) - float(cloth.hem)), 0.0, 1.0))
	return Vector2(trunk * 0.5 + head * 0.5 * trunk, hang)


## Le morceau d'un seul tenant de chaque sommet (les coutures de l'image coupent la maille).
static func _islands(at: PackedVector3Array, index: PackedInt32Array) -> PackedInt32Array:
	var owner := PackedInt32Array()
	owner.resize(at.size())
	var welded := {}
	for i in at.size():
		owner[i] = welded.get_or_add(Vector3i((at[i] * 2000.0).round()), i)
	for t in range(0, index.size(), 3):
		for k: int in [1, 2]:
			owner[_root(owner, index[t + k])] = _root(owner, index[t])
	for i in at.size():
		owner[i] = _root(owner, i)
	return owner


static func _root(owner: PackedInt32Array, i: int) -> int:
	while owner[i] != i:
		owner[i] = owner[owner[i]]
		i = owner[i]
	return i


## La couleur d'un sommet avec ses poids.
static func painted(color: Color, weight: Vector2) -> Color:
	return Color(color.r, color.g, weight.x, 1.0 - weight.y)


static func _point(at: Vector2) -> Vector3:
	return Vector3(0, at.x, at.y)


static func _packed(q: Quaternion) -> Vector4:
	return Vector4(q.x, q.y, q.z, q.w) if q.w >= 0.0 else Vector4(-q.x, -q.y, -q.z, -q.w)
