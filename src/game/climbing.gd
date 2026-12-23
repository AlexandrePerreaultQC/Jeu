extends RefCounted
## Escalade, sans aucun nœud : quels murs se grimpent, où l'on tient debout en hauteur.
## Sert au serveur (valider les positions) comme au joueur (bouger). Les valeurs sont
## dans rules.gd, « Escalade ».

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const Rules := preload("res://src/game/rules.gd")

const HASH := 16.0

var _walls := {}  ## Vector2i -> Array des bâtiments grimpables proches
var _rocks := {}  ## Vector2i -> Array de rochers (on tient dessus, on ne les grimpe pas)


func setup(data: IslandData) -> void:
	_walls.clear()
	_rocks.clear()
	for b in data.buildings:
		if not b.kind in Rules.CLIMBABLE:
			continue
		var rise := 0.0
		if BuildingPlan.enterable(b.kind):
			rise = BuildingPlan.make(b).rise
		var shape := {"inv": Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse(),
				"xf": Transform3D(Basis(Vector3.UP, b.rot), b.pos),
				"half": Vector2(b.size.x, b.size.z) * 0.5, "base": b.pos.y,
				"wall": b.pos.y + b.size.y, "rise": rise}
		_insert(_walls, b.pos, (shape.half as Vector2).length() + Rules.CLIMB_REACH, shape)
	for t in data.trees:
		if t.kind == "rock":
			var size: float = snappedf(t.scale, 0.1)
			var radius := IslandData.ROCK_RADIUS * size + Rules.CLIMB_BODY
			# Même cylindre que la collision (island_view.gd).
			_insert(_rocks, t.pos, radius,
					{"pos": Vector2(t.pos.x, t.pos.z), "radius": radius, "top": t.pos.y + 1.35 * size})


static func _insert(cells: Dictionary, pos: Vector3, radius: float, value: Dictionary) -> void:
	for cx in range(floori((pos.x - radius) / HASH), floori((pos.x + radius) / HASH) + 1):
		for cz in range(floori((pos.z - radius) / HASH), floori((pos.z + radius) / HASH) + 1):
			var key := Vector2i(cx, cz)
			if not cells.has(key):
				cells[key] = []
			cells[key].append(value)


static func _key(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / HASH), floori(z / HASH))


## Dessus du mur ou du toit au point local (x, z), ramené dans l'emprise.
static func _top(shape: Dictionary, local: Vector3) -> float:
	if shape.rise <= 0.0:
		return shape.wall
	var across := minf(absf(local.z) / float(shape.half.y), 1.0)
	return float(shape.wall) + float(shape.rise) * (1.0 - across) + Rules.CLIMB_ROOF_THICK


## Mur grimpable à portée de main depuis cette position (pieds) : {top, toward
## (direction horizontale vers le mur)} ; {} s'il n'y en a pas. On ne grimpe que
## par dehors.
func wall_near(pos: Vector3) -> Dictionary:
	var found := {}
	var best := Rules.CLIMB_REACH
	for shape: Dictionary in _walls.get(_key(pos.x, pos.z), []):
		var local: Vector3 = shape.inv * pos
		var half: Vector2 = shape.half
		var near := Vector3(clampf(local.x, -half.x, half.x), local.y, clampf(local.z, -half.y, half.y))
		var gap := Vector2(local.x - near.x, local.z - near.z).length()
		var top := _top(shape, near)
		if gap > best or gap < 0.001 or pos.y > top + Rules.CLIMB_OVER or pos.y < float(shape.base) - 2.0:
			continue
		best = gap
		var to: Vector3 = shape.xf.basis * (near - local)
		found = {"top": top, "toward": Vector2(to.x, to.z).normalized()}
	return found


## Plus haute surface où l'on peut se tenir en (x, z) sans dépasser max_y ; -INF sinon.
func support(x: float, z: float, max_y: float) -> float:
	var best := -INF
	var key := _key(x, z)
	for shape: Dictionary in _walls.get(key, []):
		var local: Vector3 = shape.inv * Vector3(x, shape.base, z)
		var half: Vector2 = shape.half
		if absf(local.x) > half.x + Rules.CLIMB_BODY or absf(local.z) > half.y + Rules.CLIMB_BODY:
			continue
		var top := _top(shape, local)
		if top <= max_y:
			best = maxf(best, top)
	for rock: Dictionary in _rocks.get(key, []):
		if rock.top <= max_y and Vector2(x, z).distance_to(rock.pos) <= rock.radius:
			best = maxf(best, rock.top)
	return best


## Abords du château, où personne ne s'élève tant que les portes sont fermées.
static func in_keep_out(pos: Vector3) -> bool:
	return maxf(absf(pos.x), absf(pos.z)) < IslandData.CASTLE_HALF + Rules.CASTLE_KEEP_OUT
