extends RefCounted
## Bâtiments où l'on entre, vus par la simulation et les bots : où sont les murs, les
## portes, le plancher et les toits. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")

const HASH := 32.0
const BODY := 0.35           ## rayon d'un combattant
const KNEE := 0.5            ## un obstacle plus bas ne gêne pas la marche
const HEAD := 1.8
const CORNER_MARGIN := 0.3 ## marge autour du corps près des coins d'une maison à ailes

## {index, xf, inv, size, plan, half: Vector2, solids: Array[AABB], feet: Array[AABB],
## outside, inside: Vector2 (de part et d'autre de la porte), floor_y, radius,
## vacant (à personne : lieu isolé, ou maison abandonnée tirée au sort par loot_table.gd)}
var list: Array[Dictionary] = []

## Décors pleins des lieux (tas de rondins...) : {prop: true, inv, xf, size, half, solids,
## feet, id négatif}. Mêmes collisions exactes que les meubles, sans intérieur.
var props: Array[Dictionary] = []

## Par case de la grille : 1 si une maison (élargie du corps) déborde dedans, même quand
## le centre de la case est dehors. Là, les murs exacts comptent.
var touch := PackedByteArray()

var _cells := {}             ## Vector2i -> Array des bâtiments proches


func setup(data: IslandData) -> void:
	list.clear()
	props.clear()
	_cells.clear()
	touch.resize(IslandData.N * IslandData.N)
	touch.fill(0)
	for k in data.buildings.size():
		var b := data.buildings[k]
		if BuildingPlan.is_prop(b.kind):
			_add_prop(data, b)
		if not BuildingPlan.enterable(b.kind):
			continue
		var plan := BuildingPlan.make(b)
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var solids: Array[AABB] = []
		solids.append_array(plan.walls)
		for item: Dictionary in plan.furniture:
			solids.append(item.box)
		var feet := _feet(solids)
		var under: Array[AABB] = [] # dessous d'escalier : on n'y tient pas
		for ramp: Dictionary in DeckPlan.make(b).get("ramps", []):
			under.append_array(DeckPlan.steps(ramp))
		var under_feet := _feet(under)
		var half := Vector2(b.size.x, b.size.z) * 0.5
		var out: Vector3 = xf * Vector3(plan.door_x, 0, float(plan.door_z) + BuildingPlan.DOOR_OUT)
		var inner: Vector3 = xf * Vector3(plan.door_x, 0, float(plan.door_z) - plan.wall - BuildingPlan.DOOR_IN)
		var home := {"index": k, "xf": xf, "inv": xf.affine_inverse(), "size": b.size, "plan": plan,
				"half": half, "solids": solids, "feet": feet, "full": feet + under_feet, "outside": Vector2(out.x, out.z),
				"inside": Vector2(inner.x, inner.z), "floor_y": b.pos.y + BuildingPlan.FLOOR,
				"village": b.get("village", -1), "id": list.size(),
				"vacant": not b.has("village")} # un lieu isolé n'est à personne
		list.append(home)
		_register(data, home)
		_link(home)


## Les passages d'une aile à l'autre, dans le repère du monde : nodes (le premier derrière la
## porte), links (les couples qu'on rejoint en ligne droite), middle (le milieu du corps
## principal, libre de meubles).
func _link(home: Dictionary) -> void:
	var nodes := PackedVector2Array()
	var local := PackedVector3Array()
	for p: Vector2 in home.plan.nodes:
		var at: Vector3 = home.xf * Vector3(p.x, 0, p.y)
		nodes.append(Vector2(at.x, at.z))
		local.append(Vector3(p.x, 0, p.y))
	var links: Array[Vector2i] = []
	for a in nodes.size():
		for b in range(a + 1, nodes.size()):
			if wide_clear(home, nodes[a], nodes[b]):
				links.append(Vector2i(a, b))
	home.nodes = nodes
	home.links = links
	home.middle = nodes[1]


## Tout droit de a à b dans une maison ? Avec plusieurs ailes, avec de la marge : qui coupe
## au plus juste s'accroche au coin rentrant.
func wide_clear(home: Dictionary, a: Vector2, b: Vector2) -> bool:
	if not walk_clear(a, b, true):
		return false
	if home.plan.wings.size() < 2:
		return true
	var side := (b - a).orthogonal().normalized() * CORNER_MARGIN
	return walk_clear(a + side, b + side, true) and walk_clear(a - side, b - side, true)


## Emprise au sol des obstacles, élargie du rayon du corps.
static func _feet(solids: Array[AABB]) -> Array[AABB]:
	var feet: Array[AABB] = []
	for box in solids:
		if box.position.y < HEAD and box.end.y > KNEE:
			feet.append(AABB(Vector3(box.position.x - BODY, -1, box.position.z - BODY),
					Vector3(box.size.x + BODY * 2.0, 2, box.size.z + BODY * 2.0)))
	return feet


func _add_prop(data: IslandData, b: Dictionary) -> void:
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var solids: Array[AABB] = [BuildingPlan.prop_box(b)]
	var prop := {"prop": true, "xf": xf, "inv": xf.affine_inverse(), "size": b.size,
			"half": Vector2(b.size.x, b.size.z) * 0.5, "solids": solids, "feet": _feet(solids),
			"id": -1 - props.size()}
	props.append(prop)
	_register(data, prop)


func _register(data: IslandData, home: Dictionary) -> void:
	var b_pos: Vector3 = home.xf.origin
	_mark(data, home)
	var radius: float = Vector2(home.half).length() + BODY
	for cx in range(floori((b_pos.x - radius) / HASH), floori((b_pos.x + radius) / HASH) + 1):
		for cz in range(floori((b_pos.z - radius) / HASH), floori((b_pos.z + radius) / HASH) + 1):
			var key := Vector2i(cx, cz)
			if not _cells.has(key):
				_cells[key] = []
			_cells[key].append(home)


func _mark(data: IslandData, home: Dictionary) -> void:
	const N := IslandData.N
	# Demi-diagonale d'une case : au-delà, elle ne peut pas toucher la maison.
	var reach: Vector2 = home.half + Vector2.ONE * (BODY + IslandData.CELL * 0.7072)
	var origin: Vector3 = home.xf.origin
	var c := data.index_at(origin.x, origin.z)
	var span := ceili(reach.length() / IslandData.CELL) + 1
	for dz in range(-span, span + 1):
		for dx in range(-span, span + 1):
			var n := c + dz * N + dx
			if n < 0 or n >= N * N:
				continue
			var p := data.cell_pos(n)
			var local: Vector3 = home.inv * Vector3(p.x, 0, p.y)
			if absf(local.x) <= reach.x and absf(local.z) <= reach.y:
				touch[n] = 1


## Bâtiments dont l'emprise touche le rectangle ab.
func _near(ax: float, az: float, bx: float, bz: float) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var seen := {}
	var x0 := floori(minf(ax, bx) / HASH)
	var x1 := floori(maxf(ax, bx) / HASH)
	var z0 := floori(minf(az, bz) / HASH)
	var z1 := floori(maxf(az, bz) / HASH)
	for cx in range(x0, x1 + 1):
		for cz in range(z0, z1 + 1):
			var here: Variant = _cells.get(Vector2i(cx, cz))
			if here == null:
				continue
			for home: Dictionary in here:
				if not seen.has(home.id):
					seen[home.id] = true
					found.append(home)
	return found


## Le bâtiment dont l'emprise contient ce point (embrasure comprise) ; {} dehors.
func at(x: float, z: float) -> Dictionary:
	for home in _near(x, z, x, z):
		if home.has("prop"):
			continue
		var local: Vector3 = home.inv * Vector3(x, 0, z)
		if absf(local.x) <= home.half.x and absf(local.z) <= home.half.y:
			# La cour d'une maison à ailes est dehors.
			var wings: Array = home.plan.wings
			if wings.size() > 1 and not wings.any(func(w: Dictionary) -> bool:
					return (w.rect as Rect2).grow(0.001).has_point(Vector2(local.x, local.z))):
				continue
			# Une coque n'est pas un rectangle : près de la proue, on est déjà dehors.
			var outline: PackedVector2Array = home.plan.get("outline", PackedVector2Array())
			if outline.is_empty() or Geometry2D.is_point_in_polygon(Vector2(local.x, local.z), outline):
				return home
	return {}


## Perché sur un décor plein (tas de rondins, planches), bord compris ?
func on_prop(pos: Vector3, tolerance: float) -> bool:
	for home in _near(pos.x, pos.z, pos.x, pos.z):
		if not home.has("prop"):
			continue
		var local: Vector3 = home.inv * pos
		if absf(local.x) <= home.half.x + BODY and absf(local.z) <= home.half.y + BODY \
				and absf(local.y - home.solids[0].end.y) < tolerance:
			return true
	return false


## Un combattant tient-il debout ici ? Murs et meubles exacts.
func is_free(x: float, z: float) -> bool:
	for home in _near(x, z, x, z):
		var local: Vector3 = home.inv * Vector3(x, 0, z)
		local.y = 0.0
		var half: Vector2 = home.half
		if absf(local.x) > half.x + BODY or absf(local.z) > half.y + BODY:
			continue # tout tient dans l'emprise
		for box: AABB in home.get("full", home.feet):
			if box.has_point(local):
				return false
	return true


## Peut-on marcher en ligne droite de a à b sans toucher un mur ni un meuble ?
## stairs : compter aussi les escaliers (les chemins les contournent, on les monte exprès).
func walk_clear(a: Vector2, b: Vector2, stairs := false) -> bool:
	for home in _near(a.x, a.y, b.x, b.y):
		var from: Vector3 = home.inv * Vector3(a.x, 0, a.y)
		var to: Vector3 = home.inv * Vector3(b.x, 0, b.y)
		from.y = 0.0
		to.y = 0.0
		var reach: Vector2 = home.half + Vector2.ONE * BODY
		if minf(from.x, to.x) > reach.x or maxf(from.x, to.x) < -reach.x \
				or minf(from.z, to.z) > reach.y or maxf(from.z, to.z) < -reach.y:
			continue
		for box: AABB in (home.get("full", home.feet) if stairs else home.feet):
			if box.has_point(from) or box.has_point(to) or box.intersects_segment(from, to) != null:
				return false
	return true


## Case de la grille la plus proche de p, atteinte par `field` (walk_field ou champ des
## bots) et rejointe en ligne droite sans toucher une maison ; -1 à plus de 3 cases (5 du fond
## d'une cour).
func open_cell(data: IslandData, p: Vector2, field: PackedInt32Array) -> int:
	var c := data.index_at(p.x, p.y)
	var best := -1
	var best_d := INF
	for span: int in [3, 5]:
		for dz in range(-span, span + 1):
			for dx in range(-span, span + 1):
				var n := c + dz * IslandData.N + dx
				if n < 0 or n >= field.size() or field[n] < 0:
					continue
				var q := data.cell_pos(n)
				var dist := q.distance_squared_to(p)
				if dist < best_d and walk_clear(p, q) and not _across_wall(data, p, q):
					best_d = dist
					best = n
		if best >= 0:
			break
	return best


## Une case pleine (rempart, puits) sépare-t-elle ces deux points proches ?
static func _across_wall(data: IslandData, a: Vector2, b: Vector2) -> bool:
	var steps := ceili(a.distance_to(b))
	for k in range(1, steps):
		var p := a.lerp(b, float(k) / steps)
		if data.blocked[data.index_at(p.x, p.y)] == 1:
			return true
	return false


## Fraction du segment avant un mur, un meuble ou un toit ; 1 s'il n'y en a pas.
## props : compter aussi le décor des lieux (puits, tas de bois).
func ray_hit(a: Vector3, b: Vector3, props := true) -> float:
	var best := 1.0
	for home in _near(a.x, a.z, b.x, b.z):
		var from: Vector3 = home.inv * a
		var to: Vector3 = home.inv * b
		var half: Vector2 = home.half
		var prop: bool = home.has("prop")
		if prop and not props:
			continue
		var top: float = home.size.y + (0.0 if prop else float(home.plan.rise))
		var hull := AABB(Vector3(-half.x, -1.0, -half.y), Vector3(half.x * 2.0, top + 1.0, half.y * 2.0))
		if not hull.has_point(from) and hull.intersects_segment(from, to) == null:
			continue
		for box: AABB in home.solids:
			if box.has_point(from):
				return 0.0
			var hit: Variant = box.intersects_segment(from, to)
			if hit != null:
				best = minf(best, from.distance_to(hit) / from.distance_to(to))
		if not prop and not home.plan.get("open", false):
			best = minf(best, _hit_roof(home, from, to))
	return best


## Les pans du toit et les pignons du plan.
func _hit_roof(home: Dictionary, from: Vector3, to: Vector3) -> float:
	var best := 1.0
	for pan: Dictionary in home.plan.roof:
		var d0 := from.y - BuildingPlan.pan_height(pan, from.x, from.z)
		var d1 := to.y - BuildingPlan.pan_height(pan, to.x, to.z)
		if d0 * d1 >= 0.0:
			continue
		var t := d0 / (d0 - d1)
		if t >= best:
			continue
		var p := from.lerp(to, t)
		var poly := PackedVector2Array()
		for corner: Vector3 in pan.corners:
			poly.append(Vector2(corner.x, corner.z))
		if Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), poly):
			best = t
	for gable: Dictionary in home.plan.gables:
		var axis := 0 if gable.side >= 2 else 1 # le mur du pignon est à cet axe constant
		var line: float = gable.at[axis]
		var k := 0 if axis == 0 else 2
		var d0 := from[k] - line
		var d1 := to[k] - line
		if d0 * d1 >= 0.0:
			continue
		var t := d0 / (d0 - d1)
		var p := from.lerp(to, t)
		var off: float = absf(p[2 - k] - float(gable.at[1 - axis]))
		if off <= gable.half and p.y >= gable.base and p.y <= gable.base + gable.rise * (1.0 - off / gable.half):
			best = minf(best, t)
	return best
