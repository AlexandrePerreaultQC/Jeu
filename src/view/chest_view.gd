extends Node3D
## Un coffre au modèle choisi, un par style de lieu (world/island_styles.gd). Fermé, il se dessine d'un seul coup ; ouvert,
## sa caisse et son couvercle, qui tourne sur sa charnière. Origine au milieu, au sol ; x le long, le devant vers +z.
## Pièces : tools/concepts/ia/armes/integrer.py.
##
## Interface : make(style, size, reach) le construit à la taille de sa boîte de collision, set_open(open) le relève ou le
## referme, is_open() le dit.

const Styles := preload("res://src/world/island_styles.gd")
const LootView := preload("res://src/view/loot_view.gd")

## Modèle de chaque style : aux secteurs pauvres et moyens, aux riches et au château, à la plage.
const LOOKS := {Styles.MIST: 1, Styles.GUILD: 2, Styles.SEA: 3, Styles.CASTLE: 2}
const CLOSED := "coffre_ferme_%d"
const BOX := "coffre_%d"
const LID := "couvercle_%d"
const SIZE := Vector3(1.10, 0.60, 0.70) ## le modèle, sans ses ferrures (m)
const HINGE := Vector3(0.0, 0.400, 0.305) ## où tourne le couvercle, dans le repère du modèle, qui regarde vers -z
const STRETCH := 0.12        ## écart permis entre ses proportions et celles du modèle
## Le couvercle : angle une fois relevé, angle d'où il part, secondes qu'il y met.
const LIFT := {"open": 1.9, "from": 0.25, "time": 0.45}

var look := 1                ## numéro de son modèle

var _body := Node3D.new()
var _reach := 0.0
var _shut: MeshInstance3D
var _box: MeshInstance3D     ## null tant qu'il n'a jamais été ouvert, comme le couvercle
var _lid: MeshInstance3D


## size : longueur, hauteur, profondeur ; reach : au-delà, il n'est plus dessiné (0 : toujours).
static func make(style: int, size: Vector3, reach := 0.0) -> Node3D:
	var out: Node3D = new()
	out._build(LOOKS[style], size, reach)
	return out


func is_open() -> bool:
	return not _shut.visible


func set_open(open: bool) -> void:
	if open == is_open():
		return
	if _box == null:
		_box = _piece(BOX)
		_lid = _piece(LID)
		_lid.position = HINGE
	_shut.visible = not open
	_box.visible = open
	_lid.visible = open
	if open and is_inside_tree():
		_lid.rotation.x = LIFT.from
		create_tween().tween_property(_lid, "rotation:x", LIFT.open, LIFT.time).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		_lid.rotation.x = LIFT.open


func _build(number: int, size: Vector3, reach: float) -> void:
	name = "Coffre"
	look = number
	_reach = reach
	var fit := size / SIZE
	fit.y = clampf(fit.y, fit.x * (1.0 - STRETCH), fit.x * (1.0 + STRETCH))
	fit.z = clampf(fit.z, fit.x * (1.0 - STRETCH), fit.x * (1.0 + STRETCH))
	_body.transform = Transform3D(Basis(Vector3.UP, PI) * Basis.from_scale(fit), Vector3.ZERO)
	add_child(_body)
	_shut = _piece(CLOSED)


func _piece(name_of: String) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = LootView.painted(name_of % look)
	node.visibility_range_end = _reach
	_body.add_child(node)
	return node
