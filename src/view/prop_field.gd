extends Node3D
## Des objets au modèle choisi (prop_model.gd), semés sur l'île. De près, chacun est dessiné à part, avec ses formes
## lointaines ; ceux d'une même sorte qui se touchent presque (les travées d'une clôture, des bancs) le sont ensemble. Plus
## loin, tous ceux d'un même carré ne font qu'une maille et un seul appel de dessin. Rien ne disparaît avec la distance :
## un objet peut cacher un joueur ; sauf si « reach » le demande (les meubles, derrière leurs murs).
##
## Interface : add(model, at) pour chacun, puis finish(). « side », « merged », « reach » et « shadows » se règlent avant.

const PropModel := preload("res://src/view/prop_model.gd")

const SIDE := 32.0      ## côté d'un carré (m)
const MERGED := 75.0    ## du milieu d'un carré : la maille commune se voit à partir d'ici (la dernière forme commence à 70 m)
const LOT := 8.0        ## côté des lots (m) où les objets d'une même sorte sont dessinés ensemble
const READ := 0.5 ## part des modèles à lire dans finish()

var side := SIDE
var merged := MERGED
var reach := 0.0        ## portée (m) ; 0 : se voit de partout
var shadows := true

var _props: Array[Dictionary] = [] ## {model, at}


func add(model: String, at: Transform3D) -> void:
	_props.append({"model": model, "at": at})


## Pose tout. Un objet reste dessiné à part jusqu'à ce que la maille de son carré ait pris sa place, où qu'il y soit.
## tell : reçoit en chemin la part faite, de 0 à 1 ; les modèles lus en font READ.
func finish(tell := Callable()) -> void:
	var names: Array[String] = []
	for prop in _props:
		names.append(prop.model)
	PropModel.prepare(names)
	if tell.is_valid():
		tell.call(READ)
	var squares := {}
	for prop in _props:
		squares.get_or_add(_cell(prop.at, side), []).append(prop)
	var rows := squares.values()
	for k in rows.size():
		_square(rows[k])
		if tell.is_valid():
			tell.call(lerpf(READ, 1.0, float(k + 1) / rows.size()))
	_props.clear()


static func _cell(at: Transform3D, wide: float) -> Vector2i:
	return Vector2i(floori(at.origin.x / wide), floori(at.origin.z / wide))


func _square(props: Array) -> void:
	var centre := Vector3.ZERO
	for prop: Dictionary in props:
		centre += prop.at.origin / props.size()
	var arrays := PropModel.new_far()
	var lots := {} # [modèle, lot] -> ses places
	for prop: Dictionary in props:
		PropModel.append_far(arrays, prop.model, Transform3D(prop.at.basis, prop.at.origin - centre))
		lots.get_or_add([prop.model, _cell(prop.at, LOT)], []).append(prop.at)
	# Godot mesure les distances depuis le milieu des boîtes.
	var middle := centre
	if not arrays[Mesh.ARRAY_VERTEX].is_empty(): # trop menus, ses objets se sont tous effacés avant
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = PropModel.far_paint()
		node.position = centre
		node.visibility_range_begin = merged
		node.visibility_range_end = reach
		_shade(node)
		add_child(node)
		middle += mesh.get_aabb().get_center()
	for lot: Array in lots:
		_lot(lot[0], lots[lot], middle)


## Les objets d'une sorte dans un lot : un seul, ou plusieurs dessinés ensemble.
func _lot(model: String, places: Array, middle: Vector3) -> void:
	var holder := Node3D.new()
	add_child(holder)
	var pieces: Array = []
	if places.size() == 1:
		holder.transform = places[0]
		pieces = PropModel.build(holder, model)
	else:
		holder.position = (places[0] as Transform3D).origin
		var row: Array[Transform3D] = []
		for at: Transform3D in places:
			row.append(Transform3D(at.basis, at.origin - holder.position))
		pieces = PropModel.build_row(holder, model, row)
	for piece: GeometryInstance3D in pieces:
		var away := middle.distance_to(holder.transform * piece.get_aabb().get_center())
		if piece.visibility_range_end == 0.0:
			piece.visibility_range_end = merged + away
		_shade(piece)


func _shade(node: GeometryInstance3D) -> void:
	if not shadows:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
