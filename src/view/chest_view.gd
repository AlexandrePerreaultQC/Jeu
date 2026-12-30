extends Node3D
## Un coffre au modèle choisi, un par style de lieu (world/island_styles.gd). Fermé, il se dessine d'un seul coup ; ouvert,
## sa caisse et son couvercle, qui tourne sur sa charnière. Origine au milieu, au sol ; x le long, le devant vers +z.
## Pièces : tools/concepts/ia/armes/integrer.py.
##
## Interface : prepare() charge ses pièces, make(style, size, reach) le construit à la taille de sa boîte de collision,
## settle(home, place, around) le pose dans une maison sans qu'il en traverse les murs, set_open(open) le relève ou le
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
## Le couvercle : angle le plus grand, angle d'où il part, secondes qu'il y met, puis angle dont il retombe et en combien
## de secondes ; « step » : pas de la recherche de l'angle, devant un mur.
const LIFT := {"open": 1.9, "from": 0.25, "time": 0.34, "rebound": 0.05, "settle": 0.14, "step": 0.02}
## Contre un mur : l'écart entre sa boîte et le mur, l'épaisseur d'un encadrement de fenêtre et la hauteur où il
## commence, et le jeu qui reste entre lui et tout ça (m).
const WALL := {"gap": 0.12, "frame": 0.08, "frame_from": 0.80, "play": 0.01}

var look := 1                ## numéro de son modèle
var widest: float = LIFT.open ## angle où son couvercle s'arrête

## Remplis une seule fois, par prepare() ; ensuite, le fil qui bâtit le décor ne fait que les lire.
static var _meshes := {}     ## nom -> ArrayMesh
static var _profiles := {}   ## numéro -> le couvercle vu de côté (z, y), autour de sa charnière

var _body := Node3D.new()
var _size := Vector3.ZERO
var _reach := 0.0
var _shut: MeshInstance3D
var _box: MeshInstance3D     ## null tant qu'il n'a jamais été ouvert, comme le couvercle
var _lid: MeshInstance3D


## Charge toutes les pièces. À appeler sur le fil de l'affichage avant de bâtir un décor ailleurs : ces pièces viennent de
## la réserve commune du butin et des personnages, où un seul fil peut écrire.
static func prepare() -> void:
	if not _meshes.is_empty():
		return
	for number: int in [1, 2, 3]:
		for name_of: String in [CLOSED, BOX, LID]:
			_meshes[name_of % number] = LootView.painted(name_of % number)
		var points := PackedVector2Array()
		for p: Vector3 in _meshes[LID % number].surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			points.append(Vector2(p.z, p.y))
		_profiles[number] = Geometry2D.convex_hull(points)


## size : longueur, hauteur, profondeur ; reach : au-delà, il n'est plus dessiné (0 : toujours).
static func make(style: int, size: Vector3, reach := 0.0) -> Node3D:
	prepare()
	var out: Node3D = new()
	out._build(LOOKS[style], size, reach)
	return out


## Le pose contre son mur, un peu écarté : son couvercle s'arrête avant lui, et ses poignées ne traversent ni un mur ni un
## meuble. Serré des deux côtés, il est un peu plus petit. home : le repère de la maison ; place : le milieu de sa boîte
## au sol, dans ce repère ; around : ce qui l'entoure.
func settle(home: Transform3D, place: Transform3D, around: Array[AABB]) -> void:
	var over := (_body.transform * _shut.get_aabb()).size.x * 0.5 - _size.x * 0.5 + float(WALL.play)
	var left := _free(place, -1.0, over * 2.0, around)
	var right := _free(place, 1.0, over * 2.0, around)
	var aside := clampf(0.0, over - left, right - over) if left + right >= over * 2.0 else (right - left) * 0.5
	_body.scale *= minf((_size.x + left + right) / (_size.x + over * 2.0), 1.0)
	transform = home * place.translated_local(Vector3(aside, 0, WALL.gap))
	while _hits(widest):
		widest -= LIFT.step


## La place libre au bout de sa boîte, de ce côté, jusqu'à most.
func _free(place: Transform3D, side: float, most: float, around: Array[AABB]) -> float:
	var end := AABB(Vector3(side * _size.x * 0.5, 0.05, WALL.gap - _size.z * 0.5), Vector3(side * most, _size.y - 0.05, _size.z)).abs()
	var out := most
	for box in around:
		if box.intersects(place * end):
			var it := place.affine_inverse() * box
			out = minf(out, (it.position.x if side > 0.0 else -it.end.x) - _size.x * 0.5)
	return maxf(out, 0.0)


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
	var rest: float = widest - LIFT.rebound
	if open and is_inside_tree():
		_lid.rotation.x = LIFT.from
		var tween := create_tween()
		tween.tween_property(_lid, "rotation:x", widest, LIFT.time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tween.tween_property(_lid, "rotation:x", rest, LIFT.settle).set_trans(Tween.TRANS_SINE)
	else:
		_lid.rotation.x = rest


func _build(number: int, size: Vector3, reach: float) -> void:
	name = "chest"
	look = number
	_size = size
	_reach = reach
	var fit := size / SIZE
	fit.y = clampf(fit.y, fit.x * (1.0 - STRETCH), fit.x * (1.0 + STRETCH))
	fit.z = clampf(fit.z, fit.x * (1.0 - STRETCH), fit.x * (1.0 + STRETCH))
	_body.transform = Transform3D(Basis(Vector3.UP, PI) * Basis.from_scale(fit), Vector3.ZERO)
	add_child(_body)
	_shut = _piece(CLOSED)


## Le couvercle relevé de cet angle touche-t-il le mur de derrière, ou l'encadrement d'une fenêtre ?
func _hits(angle: float) -> bool:
	var fit := _body.scale
	for p in _profiles[look]:
		var at := (Vector2(p.x * cos(angle) + p.y * sin(angle), p.y * cos(angle) - p.x * sin(angle))
				+ Vector2(HINGE.z, HINGE.y)) * Vector2(fit.z, fit.y)
		var room: float = _size.z * 0.5 + WALL.gap - WALL.play - (WALL.frame if at.y > WALL.frame_from else 0.0)
		if at.x > room:
			return true
	return false


func _piece(name_of: String) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = _meshes[name_of % look]
	node.visibility_range_end = _reach
	_body.add_child(node)
	return node
