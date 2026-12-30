extends "res://tools/capture_beauty.gd"
## Le convoi sur son chemin et une cour avec poules et linge (mêmes options que
## capture_beauty.gd, images dans --out).

const VillageLife := preload("res://src/view/village_life.gd")


func _tour() -> void:
	var convoy: RefCounted = _sim.population.convoy
	_sim.fighters[0].pos = _data.spawns[0]
	convoy.start_at = 0.0
	await _frames(5)
	convoy.travelled = 40.0
	await _frames(5)
	var at: Vector3 = convoy.cart.pos
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, convoy.cart.heading)
	var spot := _ground(at + ahead * 6.0 + ahead.cross(Vector3.UP) * 3.5)
	await _view("convoi", spot, at - spot, -0.2)

	var yards: Node = _main._wildlife.get_children().filter(
			func(n: Node) -> bool: return n is VillageLife)[0]
	# La corde à linge qui a le plus de poules autour d'elle, vue depuis un point dégagé.
	await _frames(240) # le bandeau d'annonce s'efface
	var best := Vector2.ZERO
	var near := Vector2.ZERO
	var most := -1
	for line: Vector3 in yards.lines:
		var p := Vector2(line.x, line.y)
		var hens: Array = yards.animals.filter(func(a: Dictionary) -> bool:
				return a.kind == "hen" and (a.home as Vector2).distance_to(p) < 6.0)
		if hens.size() > most:
			most = hens.size()
			best = p
			near = hens[0].home if not hens.is_empty() else p
	var centre := _ground(Vector3((best.x + near.x) * 0.5, 0, (best.y + near.y) * 0.5))
	var side := Vector2.from_angle(PI * 0.5 - _angle(yards, best))
	var from := _free_near(centre + Vector3(side.x, 0, side.y) * 4.5)
	await _view("cour", from, centre - from, -0.3)


func _angle(yards: Node, at: Vector2) -> float:
	for line: Vector3 in yards.lines:
		if Vector2(line.x, line.y) == at:
			return line.z
	return 0.0
