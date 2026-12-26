extends RefCounted
## Le réseau de galeries d'une grotte (tracés de cave_catalog.gd) : son plan sur la grille du
## relief, la montagne qui le porte, et la roche pour la simulation. Aucun nœud de scène.
##
## Le relief est une carte de hauteurs : les galeries y sont des tranchées au fond plat, et la
## montagne au-dessus (« skin ») est gardée à part, dans d.caps. Toute case d'un axe a ses huit
## voisines au fond : la grille des bots y passe toujours.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const HALF := IslandData.HALF
const SHAPE := Catalog.SHAPE

## Sorte d'une case : rien, sol sous la roche, roche, gorge d'entrée, et recoin (creusé pour que
## le relief ne morde pas sur une galerie, mais plein pour la simulation).
enum { OUT, FLOOR, ROCK, PORCH, NOOK }
const MARGIN := 9         ## cases autour du vide
const DIAGONAL := 1.41421
const UNDER_FADE := 6.0   ## m sur lesquels la pénombre s'installe à l'entrée
const SHELTER_BOXES := 5  ## morceaux du réseau à l'abri de la pluie, les plus proches


# --- Plan --------------------------------------------------------------------

## Le tracé tourné de « turn » quarts de tour, et retourné au besoin. Points en cases,
## par rapport au milieu de la grande salle :
## {lo, size (boîte), kind, dist (m au sol le plus proche), tall (par case), rooms, ways,
## mouths, boulders, edges (cases contre la paroi, fermées aux chemins), reach (m)}.
static func plan(layout: Dictionary, turn: int, flip: bool) -> Dictionary:
	var origin: Vector2i = layout.rooms.hall[0]
	var place := func(p: Vector2) -> Vector2:
		var q := p - Vector2(origin)
		if flip:
			q.y = -q.y
		for k in turn:
			q = Vector2(-q.y, q.x)
		return q
	var floors := {} # case -> hauteur sous la roche
	var rooms: Array[Dictionary] = []
	var ways: Array[Array] = []
	for line: Array in layout.ways:
		var points: Array[Vector2i] = []
		for p: Vector2i in line:
			points.append(Vector2i(place.call(Vector2(p))))
		ways.append(points)
		for k in points.size() - 1:
			var step := (points[k + 1] - points[k]).sign()
			var at := points[k]
			while true:
				for dz in range(-1, 2):
					for dx in range(-1, 2):
						floors[at + Vector2i(dx, dz)] = SHAPE.tall
				if at == points[k + 1]:
					break
				at += step
	var mouths: Array[Dictionary] = []
	for mouth: Array in layout.mouths:
		var dir := Vector2i(place.call(Vector2(mouth[1]) + Vector2(origin)))
		mouths.append({"at": Vector2i(place.call(Vector2(mouth[0]))), "dir": dir})
	# Une galerie s'arrête net à sa bouche.
	for mouth in mouths:
		for across in range(-1, 2):
			floors.erase(mouth.at + mouth.dir + Vector2i(-mouth.dir.y, mouth.dir.x) * across)
	for key: String in layout.rooms:
		var room: Array = layout.rooms[key]
		var half: Vector2i = room[1]
		if turn % 2 == 1:
			half = Vector2i(half.y, half.x)
		var at := Vector2i(place.call(Vector2(room[0])))
		rooms.append({"name": key, "at": at, "half": half, "tall": float(room[2]), "role": room[3]})
		for dz in range(-half.y, half.y + 1):
			for dx in range(-half.x, half.x + 1):
				if absi(dx) == half.x and absi(dz) == half.y: # coins coupés
					continue
				floors[at + Vector2i(dx, dz)] = room[2]
	var lo := Vector2i(1000, 1000)
	var hi := -lo
	var reach := 0.0
	for c: Vector2i in floors:
		lo = lo.min(c)
		hi = hi.max(c)
		reach = maxf(reach, Vector2(c).length() * CELL)
	lo -= Vector2i.ONE * MARGIN
	var size := hi - lo + Vector2i.ONE * (MARGIN + 1)
	var kind := PackedByteArray()
	var dist := PackedFloat32Array()
	var tall := PackedFloat32Array()
	kind.resize(size.x * size.y)
	dist.resize(kind.size())
	dist.fill(1000.0)
	tall.resize(kind.size())
	for c: Vector2i in floors:
		var i := (c.y - lo.y) * size.x + c.x - lo.x
		kind[i] = FLOOR
		dist[i] = 0.0
		tall[i] = floors[c]
	_spread(dist, size)
	for i in kind.size():
		if kind[i] == OUT and dist[i] <= CELL * 2.0:
			kind[i] = ROCK
	# Un carré à trois coins au sol : le relief y monterait vers le quatrième (height_at mêle les
	# quatre). C'est un recoin.
	for z in size.y - 1:
		for x in size.x - 1:
			var i := z * size.x + x
			var corners: Array[int] = [i, i + 1, i + size.x, i + size.x + 1]
			var full := corners.filter(func(c: int) -> bool: return kind[c] != FLOOR)
			if full.size() == 1 and kind[full[0]] == ROCK:
				kind[full[0]] = NOOK
	# Contre la paroi : le relief y est plat, mais on s'y frotterait.
	var edges: Array[Vector2i] = []
	for c: Vector2i in floors:
		if not _roomy(c, rooms, ways):
			edges.append(c)
	for mouth in mouths:
		var side := Vector2i(-mouth.dir.y, mouth.dir.x)
		for k in range(1, int(SHAPE.approach) + 1):
			for across in range(-1, 2):
				var c: Vector2i = mouth.at + mouth.dir * k + side * across - lo
				kind[c.y * size.x + c.x] = PORCH
	var boulders: Array[Vector2] = []
	for p: Vector2 in layout.boulders:
		boulders.append(place.call(p))
	return {"lo": lo, "size": size, "kind": kind, "dist": dist, "tall": tall, "rooms": rooms,
			"ways": ways, "mouths": mouths, "boulders": boulders, "edges": edges, "reach": reach}


## Dans une salle, ou à moins d'une case d'un axe : on y passe sans frôler la paroi.
static func _roomy(c: Vector2i, rooms: Array[Dictionary], ways: Array[Array]) -> bool:
	for room in rooms:
		if absi(c.x - room.at.x) < room.half.x and absi(c.y - room.at.y) < room.half.y:
			return true
	for way in ways:
		for k in way.size() - 1:
			if Geometry2D.get_closest_point_to_segment(Vector2(c), Vector2(way[k]), Vector2(way[k + 1])).distance_to(Vector2(c)) < 0.9:
				return true
	return false


## Distance au sol le plus proche, en deux passages.
static func _spread(dist: PackedFloat32Array, size: Vector2i) -> void:
	for way in 2:
		for n in dist.size():
			var i := n if way == 0 else dist.size() - 1 - n
			@warning_ignore("integer_division")
			var z := i / size.x
			var x := i % size.x
			var back := -1 if way == 0 else 1
			for step: Array in [[back, 0, CELL], [0, back, CELL], [back, back, CELL * DIAGONAL], [-back, back, CELL * DIAGONAL]]:
				var nx: int = x + int(step[0])
				var nz: int = z + int(step[1])
				if nx >= 0 and nx < size.x and nz >= 0 and nz < size.y:
					dist[i] = minf(dist[i], dist[nz * size.x + nx] + float(step[2]))


# --- Choix de la place --------------------------------------------------------

## {score, levels (altitude à chaque entrée)} si la grotte tient avec sa grande salle à la
## case « centre », {} sinon. walk : IslandData.walk_field.
static func survey(d: IslandData, p: Dictionary, centre: int, walk: PackedInt32Array) -> Dictionary:
	var size: Vector2i = p.size
	var first := centre + int(p.lo.y) * N + int(p.lo.x)
	var levels := PackedFloat32Array()
	var low := INF
	var high := -INF
	for mouth: Dictionary in p.mouths:
		var step: int = mouth.dir.y * N + mouth.dir.x
		var door: int = centre + mouth.at.y * N + mouth.at.x + step * int(SHAPE.approach)
		for k in 3:
			if walk[door + step * k] < 0:
				return {}
		levels.append(d.heights[door])
		low = minf(low, d.heights[door])
		high = maxf(high, d.heights[door])
	if low < 2.5 or high - low > float(SHAPE.max_gap):
		return {}
	var mean := 0.0
	var count := 0
	for z in range(0, size.y, 2):
		for x in range(0, size.x, 2):
			var gap: float = p.dist[z * size.x + x]
			if gap > float(SHAPE.foot):
				continue
			var i := first + z * N + x
			var h := d.heights[i]
			if h < 2.0 or d.blocked[i] != 0 or d.road_dist[i] < Catalog.GAP.road \
					or d.river_dist[i] < Catalog.GAP.river:
				return {}
			if gap <= SHAPE.cliff:
				if h < low - float(SHAPE.max_fill) or h > high + float(SHAPE.max_dig):
					return {}
				mean += h
				count += 1
	mean /= count
	return {"levels": levels, "score": (high - low) * 1.5 - 0.6 * clampf(mean - (low + high) * 0.5, -10.0, 25.0)}


# --- Relief -------------------------------------------------------------------

## Lève la montagne et y creuse le réseau. Rend le plan complété (first : case du coin de la
## boîte ; skin : altitude de la roche par case ; top et bottom : sol le plus haut et le plus bas), ou {}
## si une pente serait trop raide.
static func shape(d: IslandData, rng: RandomNumberGenerator, p: Dictionary, centre: int,
		levels: PackedFloat32Array) -> Dictionary:
	var net := p.duplicate()
	var size: Vector2i = p.size
	var first := centre + int(p.lo.y) * N + int(p.lo.x)
	net.first = first
	var ground := _floors(rng, p, levels)
	if ground.is_empty():
		return {}
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi() & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 1.0 / 26.0
	var lean := Vector2.from_angle(rng.randf() * TAU) * float(p.reach) * 0.25
	var top := -INF
	var bottom := INF
	for h: float in ground.values():
		top = maxf(top, h)
		bottom = minf(bottom, h)
	var skin := PackedFloat32Array()
	skin.resize(size.x * size.y)
	for z in size.y:
		for x in size.x:
			var k := z * size.x + x
			var i := first + z * N + x
			var gap: float = p.dist[k]
			var earth := d.heights[i]
			skin[k] = earth
			if gap >= float(SHAPE.foot):
				continue
			var at := d.cell_pos(i)
			var rough := noise.get_noise_2dv(at)
			if gap >= float(SHAPE.cliff):
				skin[k] = earth + float(SHAPE.talus) * (1.0 - smoothstep(SHAPE.cliff, SHAPE.foot, gap))
				continue
			# La pointe : hors du milieu, en arêtes ; les bords gardent leur falaise.
			var from := (Vector2(p.lo) + Vector2(x, z)) * CELL
			var inner := clampf(1.0 - from.distance_to(lean) / float(p.reach), 0.0, 1.0)
			var crag: float = float(SHAPE.crag) * inner * (1.0 - float(SHAPE.rugged) + float(SHAPE.rugged) * 2.0 * absf(rough))
			var tall := maxf(earth + float(SHAPE.rise), top + float(SHAPE.cover)) + crag + float(SHAPE.lumps) * maxf(rough, 0.0)
			skin[k] = lerpf(tall, earth + float(SHAPE.talus), smoothstep(0.0, 1.0, (gap - CELL) / (float(SHAPE.cliff) - CELL)))
	net.skin = skin
	net.top = top
	net.bottom = bottom
	for z in size.y:
		for x in size.x:
			var k := z * size.x + x
			var i := first + z * N + x
			match int(p.kind[k]):
				FLOOR:
					d.heights[i] = ground[Vector2i(x, z)]
				ROCK:
					d.heights[i] = skin[k]
					d.blocked[i] = 1
				NOOK:
					d.heights[i] = _beside(ground, Vector2i(x, z))
					d.blocked[i] = 1
				OUT:
					if p.dist[k] < float(SHAPE.foot):
						d.heights[i] = skin[k]
	# Les gorges d'entrée, du seuil au terrain.
	for n in p.mouths.size():
		var mouth: Dictionary = p.mouths[n]
		var side := Vector2i(-mouth.dir.y, mouth.dir.x)
		var last: float = SHAPE.approach
		for k in range(1, int(last) + 1):
			for across in range(-1, 2):
				var c: Vector2i = mouth.at + mouth.dir * k + side * across - p.lo
				var i := first + c.y * N + c.x
				var earth := skin[c.y * size.x + c.x]
				d.heights[i] = lerpf(levels[n], earth, smoothstep(last * 0.4, last, float(k)))
	return net


static func _beside(ground: Dictionary, c: Vector2i) -> float:
	var sum := 0.0
	var count := 0
	for step: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		if ground.has(c + step):
			sum += ground[c + step]
			count += 1
	return sum / count


## Altitude du sol de chaque case creusée : au niveau du terrain aux entrées, chaque salle un
## peu plus haut ou plus bas, et des pentes douces entre les deux. {} si l'une est trop forte.
static func _floors(rng: RandomNumberGenerator, p: Dictionary, levels: PackedFloat32Array) -> Dictionary:
	var size: Vector2i = p.size
	var fixed := {}
	for n in p.mouths.size():
		var mouth: Dictionary = p.mouths[n]
		for back in 2:
			for across in range(-1, 2):
				fixed[mouth.at - mouth.dir * back + Vector2i(-mouth.dir.y, mouth.dir.x) * across - p.lo] = levels[n]
	var mean := 0.0
	for level in levels:
		mean += level / levels.size()
	var cells: Array[Vector2i] = []
	for k in p.kind.size():
		if p.kind[k] == FLOOR:
			@warning_ignore("integer_division")
			cells.append(Vector2i(k % size.x, k / size.x))
	var heights := {}
	for c in cells:
		heights[c] = mean
	_relax(heights, cells, fixed, 60)
	for room: Dictionary in p.rooms:
		var level: float = heights[room.at - p.lo] + rng.randf_range(-1.0, 0.5) * float(SHAPE.dip)
		for dz in range(-room.half.y, room.half.y + 1):
			for dx in range(-room.half.x, room.half.x + 1):
				var c: Vector2i = room.at + Vector2i(dx, dz) - p.lo
				if heights.has(c):
					fixed[c] = level
	_relax(heights, cells, fixed, 80)
	for c in cells:
		for step: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
			if heights.has(c + step) and absf(heights[c + step] - heights[c]) > float(SHAPE.slope) * CELL:
				return {}
	return heights


static func _relax(heights: Dictionary, cells: Array[Vector2i], fixed: Dictionary, passes: int) -> void:
	for c: Vector2i in fixed:
		heights[c] = fixed[c]
	var links: Array = []
	for c in cells:
		if fixed.has(c):
			continue
		var near: Array[Vector2i] = []
		for step: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if heights.has(c + step):
				near.append(c + step)
		links.append([c, near])
	for k in passes:
		for link: Array in links:
			var sum := 0.0
			for c: Vector2i in link[1]:
				sum += heights[c]
			# Un peu au-delà de la moyenne : l'équilibre vient plus vite.
			heights[link[0]] = lerpf(heights[link[0]], sum / link[1].size(), 1.5)


# --- Lecture -------------------------------------------------------------------

## Indice, dans les tableaux du réseau, de la case de l'île i ; -1 hors de la boîte.
static func slot(net: Dictionary, i: int) -> int:
	var x: int = i % N - int(net.first) % N
	@warning_ignore("integer_division")
	var z: int = i / N - int(net.first) / N
	return z * net.size.x + x if x >= 0 and z >= 0 and x < net.size.x and z < net.size.y else -1


static func kind_at(net: Dictionary, i: int) -> int:
	var k := slot(net, i)
	return net.kind[k] if k >= 0 else OUT


## Un point du plan (en cases) dans le monde.
static func spot(cave: Dictionary, p: Vector2) -> Vector2:
	return (cave.pos as Vector2) + p * CELL


## Les cases de l'île contre la paroi : aucun chemin n'y passe (nav_grid.gd, walk_field).
static func edge_cells(net: Dictionary) -> PackedInt32Array:
	var out := PackedInt32Array()
	for c: Vector2i in net.edges:
		out.append(int(net.centre) + c.y * N + c.x)
	return out


## Le milieu de chaque salle d'un rôle ; toutes si aucun ne le porte.
static func rooms(cave: Dictionary, role: String) -> Array:
	var found: Array = cave.net.rooms.filter(func(r: Dictionary) -> bool: return r.role == role)
	return found if not found.is_empty() else cave.net.rooms


static func mouth_spot(cave: Dictionary, mouth: Dictionary, out := 0.0) -> Vector2:
	return spot(cave, Vector2(mouth.at)) + Vector2(mouth.dir) * out


## La roche de la montagne contient-elle ce point ?
static func solid(d: IslandData, net: Dictionary, p: Vector3) -> bool:
	var fx := (p.x + HALF) / CELL - int(net.first) % N
	@warning_ignore("integer_division")
	var fz := (p.z + HALF) / CELL - int(net.first) / N
	var size: Vector2i = net.size
	if fx < 0.0 or fz < 0.0 or fx >= size.x - 1 or fz >= size.y - 1:
		return false
	var k := roundi(fz) * size.x + roundi(fx)
	var sort: int = net.kind[k]
	if sort == OUT or sort == PORCH:
		return false
	var c := int(fz) * size.x + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	var skin: PackedFloat32Array = net.skin
	if p.y >= lerpf(lerpf(skin[c], skin[c + 1], tx), lerpf(skin[c + size.x], skin[c + size.x + 1], tx), tz):
		return false
	return sort != FLOOR or p.y >= d.height_at(p.x, p.z) + net.tall[k]


## 0 dehors, 1 au fond.
static func depth(d: IslandData, cave: Dictionary, p: Vector3) -> float:
	var net: Dictionary = cave.net
	var k := slot(net, d.index_at(p.x, p.z))
	if k < 0 or net.kind[k] != FLOOR or p.y > d.height_at(p.x, p.z) + net.tall[k] + 1.0:
		return 0.0
	var near := INF
	for mouth: Dictionary in net.mouths:
		near = minf(near, -(Vector2(p.x, p.z) - mouth_spot(cave, mouth)).dot(Vector2(mouth.dir))
				if (Vector2(p.x, p.z) - mouth_spot(cave, mouth)).length() < UNDER_FADE * 3.0 else INF)
	return clampf(near / UNDER_FADE, 0.0, 1.0)


## Les morceaux du réseau les plus proches de l'œil, à l'abri de la pluie :
## [centre (monde), rotation, demi-côtés].
static func dry_boxes(cave: Dictionary, eye: Vector3) -> Array:
	var net: Dictionary = cave.net
	var all: Array = []
	var here := Vector2(eye.x, eye.z)
	var pad: float = SHAPE.half
	for room: Dictionary in net.rooms:
		var at := spot(cave, Vector2(room.at))
		var half := Vector2(room.half) * CELL + Vector2.ONE * pad
		all.append([maxf(absf(here.x - at.x) - half.x, absf(here.y - at.y) - half.y), at, 0.0, half])
	for way: Array in net.ways:
		for k in way.size() - 1:
			var a := spot(cave, Vector2(way[k]))
			var b := spot(cave, Vector2(way[k + 1]))
			all.append([Geometry2D.get_closest_point_to_segment(here, a, b).distance_to(here) - pad,
					(a + b) * 0.5, (b - a).angle(), Vector2(a.distance_to(b) * 0.5, pad * 1.6)])
	all.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out: Array = []
	for box: Array in all.slice(0, SHELTER_BOXES):
		out.append([Vector3(box[1].x, float(net.bottom) - 1.0, box[1].y), box[2],
				Vector3(box[3].x, float(net.top) - float(net.bottom) + float(SHAPE.cover), box[3].y)])
	return out


# --- Feux et étais -------------------------------------------------------------

## Pieds des torches, au sol : au bord des galeries, dans les salles, et de part et d'autre de
## chaque entrée. Et les étais : [pied (milieu), direction de la galerie].
static func furnish(d: IslandData, cave: Dictionary) -> void:
	var net: Dictionary = cave.net
	var torches := PackedVector3Array()
	var frames: Array[Array] = []
	var add := func(p: Vector2) -> void:
		for other in torches:
			if Vector2(other.x, other.z).distance_to(p) < float(Catalog.TORCHES.step) * 0.45:
				return
		torches.append(Vector3(p.x, d.low_ground(p.x, p.y, Catalog.TORCHES.foot), p.y))
	for mouth: Dictionary in net.mouths:
		var out := Vector2(mouth.dir)
		var at := mouth_spot(cave, mouth)
		for side: float in [-1.0, 1.0]:
			var p: Vector2 = at + out * Catalog.TORCHES.porch.x + out.orthogonal() * side * Catalog.TORCHES.porch.y
			torches.append(Vector3(p.x, d.low_ground(p.x, p.y, Catalog.TORCHES.foot), p.y))
		frames.append([at - out * 0.8, out])
	for room: Dictionary in net.rooms:
		# Contre les parois qui n'ont pas de galerie au milieu : près des coins.
		var half := (Vector2(room.half) - Vector2(0.35, 0.95)) * CELL
		var at := spot(cave, Vector2(room.at))
		for corner: Vector2 in [Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1)].slice(0, 4 if room.role == "hall" else 2):
			add.call(at + half * corner)
	var turn := 1.0
	for way: Array in net.ways:
		for k in way.size() - 1:
			var a := spot(cave, Vector2(way[k]))
			var b := spot(cave, Vector2(way[k + 1]))
			var along := (b - a).normalized()
			var length := a.distance_to(b)
			var count := roundi(length / float(Catalog.TORCHES.step))
			for n in count:
				turn = -turn
				add.call(a + along * length * (n + 0.5) / count + along.orthogonal() * turn * float(Catalog.TORCHES.aside))
			for n in roundi(length / Catalog.PROPS_STEP):
				var p := a + along * length * (n + 0.25) / maxf(roundi(length / Catalog.PROPS_STEP), 1.0)
				if _in_gallery(cave, p) and frames.all(func(f: Array) -> bool: return (f[0] as Vector2).distance_to(p) > 6.0):
					frames.append([p, along])
	net.torches = torches
	net.frames = frames


static func _in_gallery(cave: Dictionary, p: Vector2) -> bool:
	for room: Dictionary in cave.net.rooms:
		var to := (p - spot(cave, Vector2(room.at))).abs() / CELL
		if to.x < room.half.x + 0.4 and to.y < room.half.y + 0.4:
			return false
	return true
