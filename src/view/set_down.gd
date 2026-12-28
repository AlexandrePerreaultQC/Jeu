extends RefCounted
## Un objet qu'une personne tenait et qui est au sol à côté d'elle : elle l'y pose pour dormir
## (slumber.gd), ou il lui tombe des mains quand elle meurt. Apparence seule.

const BESIDE := Vector3(0.62, 0.0, 0.10) ## où, dans son modèle, pour la main droite ; la gauche en miroir (m)
const STOUT := 0.5  ## plus mince que cette part de sa longueur, un bâton ou un parchemin se couche ; une chope tient debout
const FALL := 0.45  ## secondes d'une main au sol

var _node: MeshInstance3D
var _held := Transform3D.IDENTITY  ## sa place dans la main
var _place := Transform3D.IDENTITY ## sa place au sol, vue de la personne


## held : ce qu'elle tient, là où il est maintenant ; hand : 0 la gauche, 1 la droite.
func _init(held: MeshInstance3D, hand: int, person: Node3D) -> void:
	_node = held
	_held = held.transform
	var box := held.mesh.get_aabb()
	var turned := (person.global_basis.inverse() * held.global_basis).orthonormalized()
	var long := box.size.max_axis_index()
	var thin := box.size.min_axis_index()
	turned = _flat(long, thin) if box.size[thin] < STOUT * box.size[long] else _upright(turned)
	var stood := Transform3D(turned, Vector3.ZERO) * box
	var middle := stood.get_center()
	_place = Transform3D(turned, BESIDE * Vector3(1.0 if hand == 1 else -1.0, 1, 1) - Vector3(middle.x, stood.position.y, middle.z))


## Le long du corps : son grand axe vers l'avant, le plus mince vers le haut.
static func _flat(long: int, thin: int) -> Basis:
	var axes := [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	axes[long] = Vector3.BACK
	axes[thin] = Vector3.UP
	var last := 3 - long - thin
	axes[last] = (axes[(last + 1) % 3] as Vector3).cross(axes[(last + 2) % 3])
	return Basis(axes[0], axes[1], axes[2])


## Comme elle le tenait, mais bien d'aplomb.
static func _upright(turned: Basis) -> Basis:
	var top := Vector3.ZERO
	for i in 3:
		var axis := turned[i] * signf(turned[i].y)
		if axis.y > top.y:
			top = axis
	return Basis(Quaternion(top, Vector3.UP)) * turned


## k : 0 dans sa main, 1 au sol ; ground : le sol où elle est, dans le monde.
func carry(k: float, ground: Transform3D) -> void:
	_node.transform = _held
	if k > 0.0:
		_node.global_transform = _node.global_transform.interpolate_with(ground * _place, k)
