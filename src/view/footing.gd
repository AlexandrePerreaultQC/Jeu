extends RefCounted
## Le relief sous une créature : sa pente, pour que les pieds s'y posent au lieu de flotter ou de
## s'enfoncer. Apparence seule : la place vient toujours du serveur.

const TRUST := 0.5 ## m : plus loin du relief, elle marche sur autre chose (plancher, pont, grotte) : sol plat
const RAISED := 0.05 ## m : porté d'autant au-dessus du relief, il est sur un plancher ou une marche : sol plat
const DIP := 0.12  ## m : bosse ou creux suivi sous son milieu, au plus
const STRIDE := 0.12 ## m : le relief est relu quand elle a bougé d'autant
const TURN := 0.06   ## rad : … ou tourné d'autant
const PERSON := {"long": 0.28, "wide": 0.16} ## demi-écart des pieds d'une personne, où elle lit la pente (m)
const FLOORS := 1    ## couche de collision de l'île (island_view.gd) : relief, planchers, ponts, toits
const DEEP := 20.0   ## m : on cherche le sol jusque-là sous un corps en l'air
const FLOAT := 0.25  ## m : un corps flotte, les pieds à tant sous la surface

## (x, z) -> hauteur du relief (IslandData.surface_at) ; vide : tout est plat.
static var ground := Callable()
## (place) -> mètres d'eau au-dessus de pieds posés là (IslandData.water_depth) ; vide : tout est sec.
static var water := Callable()


## Le relief vu de ce nœud, qui regarde vers -Z : x, montée vers la droite ; y, montée vers l'arrière
## (m par m) ; z, bosse sous son milieu (m). long, wide : demi-écart des pieds ; turned : de combien son
## corps est tourné par rapport au nœud (rad) ; down : de combien il va encore tomber (m).
static func under(node: Node3D, long: float, wide: float, turned := 0.0, down := 0.0) -> Vector3:
	if not ground.is_valid() or not node.is_inside_tree():
		return Vector3.ZERO
	var at := node.global_position + Vector3.DOWN * down
	var bed: float = ground.call(at.x, at.z)
	if absf(bed - at.y) > TRUST or _floor(node, at, TRUST) > bed + RAISED:
		return Vector3.ZERO
	var z := node.global_basis.z.normalized().rotated(Vector3.UP, turned) * long
	var x := node.global_basis.x.normalized().rotated(Vector3.UP, turned) * wide
	var fore: float = ground.call(at.x - z.x, at.z - z.z)
	var rear: float = ground.call(at.x + z.x, at.z + z.z)
	var left: float = ground.call(at.x - x.x, at.z - x.z)
	var right: float = ground.call(at.x + x.x, at.z + x.z)
	return Vector3((right - left) / (2.0 * wide), (rear - fore) / (2.0 * long),
			clampf((fore + rear + left + right) * 0.25 - at.y, -DIP, DIP))


## Où finit de tomber un corps en l'air à la place de ce nœud, ou à « aside » de lui (hauteur) :
## plancher, toit ou pont chargé, sinon le relief ; ou la surface de l'eau.
static func landing(node: Node3D, aside := Vector3.ZERO) -> float:
	var at := node.global_position + aside
	var bed := _floor(node, at, DEEP)
	if bed == -INF:
		bed = ground.call(at.x, at.z) if ground.is_valid() else at.y
	return minf(bed + maxf(depth(Vector3(at.x, bed, at.z)) - FLOAT, 0.0), at.y)


## Hauteur de ce qui porte (relief, plancher, pont, toit) sous « at », jusqu'à « down » m plus bas ; -INF : rien.
static func _floor(node: Node3D, at: Vector3, down: float) -> float:
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * TRUST, at + Vector3.DOWN * down, FLOORS)
	var hit := node.get_world_3d().direct_space_state.intersect_ray(ray)
	return -INF if hit.is_empty() else float(hit.position.y)


## Mètres d'eau au-dessus de pieds posés en « at ».
static func depth(at: Vector3) -> float:
	return water.call(at) if water.is_valid() else 0.0


## Vrai quand il faut relire le relief. trod : la place et le cap (x, y, z, cap) de la dernière lecture.
static func stale(trod: Vector4, at: Vector3, heading: float) -> bool:
	return Vector3(trod.x, trod.y, trod.z).distance_squared_to(at) > STRIDE * STRIDE or absf(angle_difference(trod.w, heading)) > TURN
