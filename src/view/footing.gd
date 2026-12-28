extends RefCounted
## Le relief sous une créature : sa pente, pour que les pieds s'y posent au lieu de flotter ou de
## s'enfoncer. Apparence seule : la place vient toujours du serveur.

const TRUST := 0.5 ## m : plus loin du relief, elle marche sur autre chose (plancher, pont, grotte) : sol plat
const DIP := 0.12  ## m : bosse ou creux suivi sous son milieu, au plus
const STRIDE := 0.12 ## m : le relief est relu quand elle a bougé d'autant
const TURN := 0.06   ## rad : … ou tourné d'autant

## (x, z) -> hauteur du relief (IslandData.surface_at) ; vide : tout est plat.
static var ground := Callable()
## (place) -> mètres d'eau au-dessus de pieds posés là (IslandData.water_depth) ; vide : tout est sec.
static var water := Callable()


## Le relief vu de ce nœud, qui regarde vers -Z : x, montée vers la droite ; y, montée vers l'arrière
## (m par m) ; z, bosse sous son milieu (m). long, wide : demi-écart des pieds.
static func under(node: Node3D, long: float, wide: float) -> Vector3:
	if not ground.is_valid() or not node.is_inside_tree():
		return Vector3.ZERO
	var at := node.global_position
	if absf(float(ground.call(at.x, at.z)) - at.y) > TRUST:
		return Vector3.ZERO
	var z := node.global_basis.z.normalized() * long
	var x := node.global_basis.x.normalized() * wide
	var fore: float = ground.call(at.x - z.x, at.z - z.z)
	var rear: float = ground.call(at.x + z.x, at.z + z.z)
	var left: float = ground.call(at.x - x.x, at.z - x.z)
	var right: float = ground.call(at.x + x.x, at.z + x.z)
	return Vector3((right - left) / (2.0 * wide), (rear - fore) / (2.0 * long),
			clampf((fore + rear + left + right) * 0.25 - at.y, -DIP, DIP))


## Mètres d'eau au-dessus de pieds posés en « at ».
static func depth(at: Vector3) -> float:
	return water.call(at) if water.is_valid() else 0.0


## Vrai quand il faut relire le relief. trod : la place et le cap (x, y, z, cap) de la dernière lecture.
static func stale(trod: Vector4, at: Vector3, heading: float) -> bool:
	return Vector3(trod.x, trod.y, trod.z).distance_squared_to(at) > STRIDE * STRIDE or absf(angle_difference(trod.w, heading)) > TURN
