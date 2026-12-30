extends Node3D
## Les bêtes trop nombreuses pour avoir chacune ses os : poules, oiseaux, poissons. Une bête est une seule maille, que
## shaders/small_beast.gdshader plie ; toutes celles d'un même modèle, dans la même pose et à la même distance, se dessinent
## d'un coup. Apparence seule : qui s'en sert dit à chaque image où elles sont et ce qu'elles font.
##
## Interface : begin(), puis add() pour chaque bête à montrer, puis finish(). Les modèles : tools/concepts/ia/fermiers_betes/
## (integrer_betes.py), une image et des mailles « <modèle>_<rang du lieu>[_<pose>]_<distance> » ; docs/modeles.md.

const Body := preload("res://src/view/body_parts.gd")
const Decor := preload("res://src/view/decor.gd")
const BeastShader := preload("res://shaders/small_beast.gdshader")

const PIECE := "%s_%d%s_%s"      ## modèle, rang, pose, distance
const PICTURE := "%s_%d"
## Formes de près, à mi-distance et de loin : chacune sert jusqu'à tant de fois la taille de la bête (m).
const LEVELS := [["pres", 18.0], ["moyen", 55.0], ["loin", INF]]
## Les parties d'une maille, dans l'ordre de leur numéro (PARTS d'integrer_betes.py).
const PARTS := ["corps", "tete", "aile_d", "aile_g", "patte_d", "patte_g", "pattes", "queue"]

## Comment plie chaque modèle, en parts de sa taille. at, axis : l'articulation et son axe ; gain : angle (rad) pour chacun des
## quatre nombres que donne add() ; soft : de même pour ce qui plie peu à peu (la queue du corps, le bout d'une aile) ;
## loose : ne suit pas le corps. Une partie absente ne bouge pas d'elle-même.
##   poule    x : le bec au sol, y : la patte droite devant (-1 : la gauche), z : ailes ouvertes, w : queue levée
##   oiseau   x : le bec au sol, y : ailes levées (rad), z : leur bout (rad), w : queue levée
##   poisson  x : l'échine vers la gauche, y : la queue
const WING := {"at": Vector3(0.12, 0.45, 0.0), "axis": Vector3.BACK, "gain": Vector4(0, 1, 0, 0),
		"soft": {"at": Vector3(0.52, 0.45, 0.0), "axis": Vector3.BACK, "gain": Vector4(0, 0, 1, 0)}}
const WING_LEFT := {"at": Vector3(-0.12, 0.45, 0.0), "axis": Vector3.FORWARD, "gain": Vector4(0, 1, 0, 0),
		"soft": {"at": Vector3(-0.52, 0.45, 0.0), "axis": Vector3.FORWARD, "gain": Vector4(0, 0, 1, 0)}}
const BIRD := {
	"corps": {"at": Vector3(0, 0.34, 0.0), "axis": Vector3.RIGHT, "gain": Vector4(-1.05, 0, 0, 0),
			"soft": {"at": Vector3(0, 0.43, 0.22), "axis": Vector3.RIGHT, "gain": Vector4(0, 0, 0, -1.0)}},
	"aile_d": WING, "aile_g": WING_LEFT,
	"pattes": {"loose": true},
}
const SPINE := {"at": Vector3(0, 0, 0.05), "axis": Vector3.UP, "gain": Vector4(0.45, 0, 0, 0)}
const JOINTS := {
	"poule": {
		"corps": {"at": Vector3(0, 0.184, 0.027), "axis": Vector3.RIGHT, "gain": Vector4(-0.55, 0, 0.22, 0),
				"soft": {"at": Vector3(0, 0.30, 0.12), "axis": Vector3.RIGHT, "gain": Vector4(0, 0, 0, -0.30)}},
		"tete": {"at": Vector3(0, 0.278, -0.074), "axis": Vector3.RIGHT, "gain": Vector4(-1.22, 0, -0.10, 0)},
		"aile_d": {"at": Vector3(0.082, 0.30, -0.06), "axis": Vector3(0.427, 0.083, 0.900), "gain": Vector4(0, 0, 1.29, 0)},
		"aile_g": {"at": Vector3(-0.082, 0.30, -0.06), "axis": Vector3(0.427, -0.083, -0.900), "gain": Vector4(0, 0, 1.29, 0)},
		"patte_d": {"at": Vector3(0.045, 0.185, 0.02), "axis": Vector3.RIGHT, "gain": Vector4(0, 0.42, 0, 0), "loose": true},
		"patte_g": {"at": Vector3(-0.045, 0.185, 0.02), "axis": Vector3.RIGHT, "gain": Vector4(0, -0.42, 0, 0), "loose": true},
	},
	"mouette": BIRD, "corneille": BIRD, "moineau": BIRD, "pigeon": BIRD,
	"poisson": {
		"corps": {"at": Vector3(0, 0, -0.10), "axis": Vector3.UP, "gain": Vector4(-0.16, 0, 0, 0), "soft": SPINE},
		"queue": {"at": SPINE.at, "axis": SPINE.axis, "gain": SPINE.gain,
				"soft": {"at": Vector3(0, 0, 0.30), "axis": Vector3.UP, "gain": Vector4(0, 0.55, 0, 0)}},
	},
}

static var _paints := {}         ## image -> matière, gardée d'une partie à l'autre

var _most := 0                   ## bêtes au plus dans un même dessin
var _eye := Vector3.ZERO
var _herds: Array[Dictionary] = [] ## {node, many, count, pose}, un par modèle, rang, pose et distance déjà vus
var _found := {}                 ## modèle -> pose -> rang * nombre de distances + distance -> son indice dans _herds


## most : combien de bêtes au plus peuvent se ressembler à la fois.
func setup(most: int) -> void:
	_most = most


## eye : la caméra, dont la distance choisit les formes.
func begin(eye: Vector3) -> void:
	_eye = eye
	for herd in _herds:
		herd.count = 0


## Montre une bête. rank : son lieu (island_styles.gd) ; pose : "", ou une pose du modèle ; at : sa place, à l'échelle 1 ;
## act : ce qu'elle fait (JOINTS).
func add(model: String, rank: int, pose: String, at: Transform3D, size: float, act: Vector4) -> void:
	var far := at.origin.distance_to(_eye) / size
	var level := 0
	while far > float(LEVELS[level][1]) and level < LEVELS.size() - 1:
		level += 1
	var places: Dictionary = _found.get_or_add(model, {}).get_or_add(pose, {})
	var place := rank * LEVELS.size() + level
	if not places.has(place):
		var node := _herd(model, rank, pose, level)
		places[place] = _herds.size()
		_herds.append({"node": node, "many": node.multimesh, "count": 0, "pose": pose})
	var herd := _herds[places[place]]
	var k: int = herd.count
	if k >= _most:
		return
	var many: MultiMesh = herd.many
	many.set_instance_transform(k, at.scaled_local(Vector3.ONE * size))
	many.set_instance_custom_data(k, Color(act.x, act.y, act.z, act.w))
	herd.count = k + 1


func finish() -> void:
	for herd in _herds:
		herd.many.visible_instance_count = herd.count
		herd.node.visible = herd.count > 0


## Combien sont dessinées dans cette pose, tous modèles compris.
func shown(pose: String) -> int:
	var total := 0
	for herd in _herds:
		if herd.pose == pose and herd.node.visible:
			total += herd.many.visible_instance_count
	return total


## Une bête de chaque sorte et de chaque pose, alignées là : la carte graphique prépare leurs couleurs (warmup.gd).
static func sample(parent: Node3D, spot: Vector3) -> void:
	var herd := new()
	parent.add_child(herd)
	herd.global_transform = Transform3D.IDENTITY
	herd.setup(1)
	herd.begin(spot)
	for model: String in JOINTS:
		for rank in range(1, 4):
			herd.add(model, rank, "pose" if JOINTS[model] == BIRD else "", Transform3D(Basis.IDENTITY, spot), 0.3, Vector4.ZERO)
	herd.finish()


## La maille d'un modèle ; une distance sans maille à elle prend celle d'avant.
static func mesh_of(model: String, rank: int, pose: String, level: int) -> ArrayMesh:
	var tail := "" if pose == "" else "_" + pose
	while level > 0 and not Body.has_piece(PIECE % [model, rank, tail, LEVELS[level][0]]):
		level -= 1
	return Body.piece(PIECE % [model, rank, tail, LEVELS[level][0]])


func _herd(model: String, rank: int, pose: String, level: int) -> MultiMeshInstance3D:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true # sans elles, le rendu « compatibility » met à zéro la couleur des sommets, donc les parties
	many.use_custom_data = true
	many.mesh = mesh_of(model, rank, pose, level)
	many.instance_count = _most
	many.visible_instance_count = 0
	for k in _most:
		many.set_instance_color(k, Color.WHITE)
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = _paint(model, rank)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return node


static func _paint(model: String, rank: int) -> ShaderMaterial:
	var picture := PICTURE % [model, rank]
	if not _paints.has(picture):
		var paint := ShaderMaterial.new()
		paint.shader = BeastShader
		paint.set_shader_parameter("skin", Decor.picture(picture))
		var held := PackedFloat32Array()
		var joints: Array[Dictionary] = []
		var softs: Array[Dictionary] = []
		for part: String in PARTS:
			var joint: Dictionary = JOINTS[model].get(part, {})
			held.append(0.0 if joint.get("loose", false) else 1.0)
			joints.append(joint)
			softs.append(joint.get("soft", {}))
		paint.set_shader_parameter("held", held)
		for table: Array in [["joint_at", "joint_axis", "gain", joints], ["soft_at", "soft_axis", "soft_gain", softs]]:
			paint.set_shader_parameter(table[0], PackedVector3Array(table[3].map(func(j: Dictionary) -> Vector3: return j.get("at", Vector3.ZERO))))
			paint.set_shader_parameter(table[1], PackedVector3Array(table[3].map(func(j: Dictionary) -> Vector3: return (j.get("axis", Vector3.UP) as Vector3).normalized())))
			paint.set_shader_parameter(table[2], PackedVector4Array(table[3].map(func(j: Dictionary) -> Vector4: return j.get("gain", Vector4.ZERO))))
		_paints[picture] = paint
	return _paints[picture]
