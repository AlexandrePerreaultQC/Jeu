extends RefCounted
## Un chemin arrive et repart dans l'axe des ponts : autour de chaque pont, son tracé est remplacé
## par une ligne droite qui prolonge le tablier. Sans nœud de scène et sans tirage.

const APPROACH := 9.0 ## m de chemin droit à chaque bout du tablier


## Le même tracé, redressé aux ponts qu'il emprunte. height : altitude des points ajoutés.
static func align(line: PackedVector3Array, bridges: Array, height: Callable) -> PackedVector3Array:
	for bridge: Dictionary in bridges:
		line = _through(line, bridge, height)
	return line


## L'axe du tablier, à plat.
static func axis(bridge: Dictionary) -> Vector2:
	return Vector2(cos(bridge.rot), -sin(bridge.rot))


static func _through(line: PackedVector3Array, bridge: Dictionary, height: Callable) -> PackedVector3Array:
	var centre := Vector2(bridge.pos.x, bridge.pos.z)
	var along := axis(bridge)
	var half: float = bridge.length * 0.5
	var reach := half + APPROACH
	# La première suite de segments qui passent à portée du pont : points first + 1 à last - 1.
	var first := -1
	var last := -1
	for k in line.size() - 1:
		var a := Vector2(line[k].x, line[k].z)
		var b := Vector2(line[k + 1].x, line[k + 1].z)
		if Geometry2D.get_closest_point_to_segment(centre, a, b).distance_to(centre) < reach:
			if first < 0:
				first = k
			last = k + 1
		elif first >= 0:
			break
	if first < 0:
		return line
	while first > 0 and _flat(line[first]).distance_to(centre) < reach:
		first -= 1
	while last < line.size() - 1 and _flat(line[last]).distance_to(centre) < reach:
		last += 1
	# De quel côté du pont le chemin entre et sort. Un chemin qui longe la rive ne traverse pas.
	var from := (_flat(line[first]) - centre).dot(along)
	var to := (_flat(line[last]) - centre).dot(along)
	if from * to >= 0.0:
		return line
	var side := signf(from)
	var out := line.slice(0, first + 1)
	for t: float in [reach, half, -half, -reach]:
		var p := centre + along * (t * side)
		out.append(Vector3(p.x, height.call(p.x, p.y), p.y))
	out.append_array(line.slice(last))
	return out


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)
