extends Node3D
## Les objets du décor d'une île (prop_model.gd). De près, chacun est dessiné à part, avec ses formes lointaines ; plus
## loin, tous ceux d'un même carré ne font qu'une maille et un seul appel de dessin. Rien ne disparaît avec la
## distance : un objet peut cacher un joueur.
##
## Interface : add(model, at) pour chacun, puis finish().

const PropModel := preload("res://src/view/prop_model.gd")

const SIDE := 32.0      ## côté d'un carré (m)
const MERGED := 75.0    ## du milieu d'un carré : la maille commune se voit à partir d'ici (la dernière forme commence à 70 m)

var _props: Array[Dictionary] = [] ## {model, at}


func add(model: String, at: Transform3D) -> void:
	_props.append({"model": model, "at": at})


## Pose tout. Un objet reste dessiné à part jusqu'à ce que la maille de son carré ait pris sa place, où qu'il y soit.
func finish() -> void:
	name = "Objets"
	var names: Array[String] = []
	for prop in _props:
		names.append(prop.model)
	PropModel.prepare(names)
	var squares := {}
	for prop in _props:
		var at: Transform3D = prop.at
		var key := Vector2i(floori(at.origin.x / SIDE), floori(at.origin.z / SIDE))
		if not squares.has(key):
			squares[key] = []
		squares[key].append(prop)
	for props: Array in squares.values():
		_square(props)
	_props.clear()


func _square(props: Array) -> void:
	var centre := Vector3.ZERO
	for prop: Dictionary in props:
		centre += prop.at.origin / props.size()
	var arrays := PropModel.new_far()
	for prop: Dictionary in props:
		PropModel.append_far(arrays, prop.model, Transform3D(prop.at.basis, prop.at.origin - centre))
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = PropModel.far_paint()
	node.position = centre
	node.visibility_range_begin = MERGED
	add_child(node)
	# Godot mesure les distances depuis le milieu des boîtes.
	var middle := centre + mesh.get_aabb().get_center()
	for prop: Dictionary in props:
		var holder := Node3D.new()
		holder.transform = prop.at
		add_child(holder)
		for piece in PropModel.build(holder, prop.model):
			var away := middle.distance_to(holder.transform * piece.get_aabb().get_center())
			if piece.visibility_range_end == 0.0:
				piece.visibility_range_end = MERGED + away
