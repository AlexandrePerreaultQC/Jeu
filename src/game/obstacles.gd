extends RefCounted
## Ce qu'on contourne sans que la grille des cases le bloque : troncs, rochers et petit décor
## (charrettes, étals…). Le client y bute par sa physique ; les bots, les bêtes et les chiens
## de village, qui n'en ont pas, sont déviés ici. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")

const CELL := 4.0        ## côté des cases de recherche
const BODY := 0.3        ## demi-largeur d'un corps humain
const MAX_GIRTH := 0.9   ## le plus large des êtres à dévier (rayon en plus d'un corps)
const TOUCH := 0.25      ## à cette distance du bord, on le touche
const ROCKS := ["rock"]  ## sortes du décor planté qui ont le rayon d'un rocher

## Vector2i -> Array de [centre, rayon] (rond) ou [centre, demi-côtés, rotation] (boîte).
var _cells := {}


func setup(data: IslandData) -> void:
	_cells.clear()
	for t: Dictionary in data.trees:
		var radius: float = (IslandData.ROCK_RADIUS if t.kind in ROCKS else IslandData.TRUNK_RADIUS) \
				* float(t.scale)
		var p := Vector2(t.pos.x, t.pos.z)
		_add(p, radius + BODY + MAX_GIRTH, [p, radius])
	for b: Dictionary in data.buildings:
		if BuildingPlan.is_prop(b.kind):
			var box := BuildingPlan.prop_box(b)
			var rot: float = b.rot
			var middle := box.get_center()
			var p := Vector2(b.pos.x, b.pos.z) + Vector2(middle.x, middle.z).rotated(-rot)
			var half := Vector2(box.size.x, box.size.z) * 0.5
			_add(p, half.length() + BODY + MAX_GIRTH, [p, half, rot])


func _add(p: Vector2, reach: float, item: Array) -> void:
	for x in range(floori((p.x - reach) / CELL), floori((p.x + reach) / CELL) + 1):
		for z in range(floori((p.y - reach) / CELL), floori((p.y + reach) / CELL) + 1):
			var key := Vector2i(x, z)
			if not _cells.has(key):
				_cells[key] = []
			_cells[key].append(item)


## Où mène vraiment un pas de « from » à « to » : autour de ce qui est en travers, à la même
## allure. « turn » (1 ou -1) choisit le côté quand on arrive droit dessus.
func deflect(from: Vector2, to: Vector2, girth := 0.0, turn := 1.0) -> Vector2:
	var near: Variant = _cells.get(Vector2i(floori(to.x / CELL), floori(to.y / CELL)))
	if near == null:
		return to
	var grown := BODY + minf(girth, MAX_GIRTH)
	for item: Array in near:
		to = _round(from, to, item, grown, turn) if item.size() == 2 \
				else _slide(from, to, item, grown, turn)
	return to


## Un point de passage « p » pris dans un obstacle dont on touche déjà le bord depuis « from » :
## on ne fera pas mieux, il est atteint.
func hides(from: Vector2, p: Vector2, girth := 0.0) -> bool:
	var near: Variant = _cells.get(Vector2i(floori(p.x / CELL), floori(p.y / CELL)))
	if near == null:
		return false
	var grown := BODY + minf(girth, MAX_GIRTH)
	for item: Array in near:
		if item.size() == 2:
			var radius: float = float(item[1]) + grown
			if p.distance_to(item[0]) < radius and from.distance_to(item[0]) < radius + TOUCH:
				return true
		else:
			var half: Vector2 = (item[1] as Vector2) + Vector2.ONE * grown
			var there: Vector2 = (p - (item[0] as Vector2)).rotated(item[2])
			var here: Vector2 = (from - (item[0] as Vector2)).rotated(item[2])
			if absf(there.x) < half.x and absf(there.y) < half.y \
					and absf(here.x) < half.x + TOUCH and absf(here.y) < half.y + TOUCH:
				return true
	return false


static func _round(from: Vector2, to: Vector2, item: Array, grown: float, turn: float) -> Vector2:
	var centre: Vector2 = item[0]
	var radius: float = float(item[1]) + grown
	if to.distance_squared_to(centre) >= radius * radius:
		return to
	var step := to - from
	var out := from - centre
	var away := out.normalized() if out.length() > 0.001 else -step.normalized()
	var side := away.orthogonal()
	var along := side.dot(step)
	side *= signf(along) if absf(along) > step.length() * 0.05 else turn
	var next := from + side * step.length()
	# Déjà dedans : on en sort peu à peu, sans saut.
	var keep := minf(radius, out.length() + step.length())
	if next.distance_to(centre) < keep:
		next = centre + (next - centre).normalized() * keep
	return next


static func _slide(from: Vector2, to: Vector2, item: Array, grown: float, turn: float) -> Vector2:
	var centre: Vector2 = item[0]
	var rot: float = item[2]
	var half: Vector2 = (item[1] as Vector2) + Vector2.ONE * grown
	var local := (to - centre).rotated(rot)
	if absf(local.x) >= half.x or absf(local.y) >= half.y:
		return to
	var was := (from - centre).rotated(rot)
	# La face par laquelle on arrive (ou la plus proche si l'on est déjà dedans).
	var axis := 0 if absf(was.x) - half.x > absf(was.y) - half.y else 1
	var other := 1 - axis
	var face := half[axis] * (1.0 if was[axis] >= 0.0 else -1.0)
	var length := (to - from).length()
	var along := local[other] - was[other]
	var sense := signf(along) if absf(along) > length * 0.3 \
			else (signf(was[other]) if absf(was[other]) > 0.05 else turn)
	var out := was
	out[other] = was[other] + sense * length
	out[axis] = move_toward(was[axis], face, length) if absf(was[axis]) < half[axis] else face
	return centre + out.rotated(-rot)
