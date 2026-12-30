extends RefCounted
## Dessin d'une grotte en réseau (cave_net.gd), en coordonnées du monde : la paroi des
## galeries et des salles, d'un seul tenant, le sol, la montagne qui les couvre, la face
## percée de chaque entrée, les torches, les étais et ce qui signale l'entrée.
##
## La paroi est la surface d'un volume (galeries et salles réunies, un peu cabossé), taillée en
## « surface nets » : un sommet par petit cube traversé. Les carrefours n'ont ainsi ni trou ni
## raccord. Elle est livrée par morceaux : chacun ne reçoit que les torches proches.

const Themes := preload("res://src/world/lair_themes.gd")
const IslandData := preload("res://src/world/island_data.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const SHAPE := Catalog.SHAPE

const FINE := 3            ## subdivisions d'une case de relief
const STEP := CELL / FINE  ## côté d'un petit cube
const LAYERS := 9          ## couches de cubes au-dessus de BELOW
const BELOW := -1.0        ## la paroi descend d'autant sous le sol
const RISE := 1.3          ## hauteur d'une couche
const BUMP := 0.22         ## cabosses de la paroi, en part de sa forme (vers la roche seulement)
const PIECE := 6           ## cases par morceau
const FLOOR_LIFT := 0.04   ## le sol dessiné par-dessus celui du relief

const Surface := preload("res://src/view/surface_settings.gd")

const ROCK := Color(0.40, 0.37, 0.35, Surface.RAW_ROCK)
const WOOD := Color(0.36, 0.24, 0.14)
const BONE := Color(0.86, 0.82, 0.70)
const RAG := Color(0.52, 0.13, 0.10)
const WEB := Color(0.80, 0.82, 0.84)
## Torches des parois (m). up : hauteur visée au-dessus du sol ; band : écart toléré ; porch :
## à cette distance de l'axe sur la face d'une entrée (au ras de l'arche) ; flame : de la paroi à la flamme.
const WALL_TORCH := {"up": 2.3, "band": 0.7, "reach": 12.0, "porch": 3.9, "flame": Vector3(0, 0.45, 0.27)}
const IRON := Color(0.20, 0.19, 0.21)
const FEET := 0.86 ## les pieds d'un étai, en part de la demi-largeur


## {pieces: morceaux de l'intérieur [MeshBuilder], fronts: la face de chaque entrée, une par une [MeshBuilder] (séparées : le rendu limite
## les lumières par maillage),
## faces: triangles pour la collision (caméra, joueur), torches: [{at (sur la paroi), out,
## flame, entrance}]}.
static func build(data: IslandData, cave: Dictionary) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(cave.net.first) * 31 + 7
	var pieces := {}
	_lining(pieces, rng, data, cave)
	var faces := PackedVector3Array()
	for mb: MeshBuilder in pieces.values():
		faces.append_array(mb.verts)
	faces.append_array(cover(data, cave))
	var fronts: Array[MeshBuilder] = []
	for mouth: Dictionary in cave.net.mouths:
		var front := MeshBuilder.new()
		_face(front, rng, data, cave, mouth)
		faces.append_array(front.verts)
		fronts.append(front)
	var torches := _wall_torches(data, cave, pieces.values(), fronts)
	_floor(pieces, data, cave)
	for torch: Dictionary in torches:
		var mb: MeshBuilder = fronts[torch.mouth] if torch.entrance else _piece(pieces, Vector2(torch.at.x, torch.at.z))
		bracket(mb, torch)
	for k in cave.net.mouths.size():
		_sign(fronts[k], rng, data, cave, cave.net.mouths[k])
	return {"pieces": pieces.values(), "fronts": fronts, "faces": faces, "torches": torches}


static func _piece(pieces: Dictionary, p: Vector2) -> MeshBuilder:
	var key := Vector2i((p / (CELL * PIECE)).floor())
	if not pieces.has(key):
		pieces[key] = MeshBuilder.new()
	return pieces[key]


# --- Paroi --------------------------------------------------------------------

## Formes autour d'un point (m, par rapport au milieu) : pour chacune, l'éloignement de son
## axe en part de sa largeur, élevé à la puissance « round », et sa hauteur.
static func _columns(cave: Dictionary, p: Vector2, segments: Array) -> Array:
	var near: Array = []
	var power: float = SHAPE.round
	for s: Array in segments:
		var away: float = Geometry2D.get_closest_point_to_segment(p, s[0], s[1]).distance_to(p) / float(SHAPE.half)
		# Au seuil, la galerie se prolonge : c'est la face de l'entrée qui la coupe.
		if away < 2.1:
			near.append([pow(away, power), SHAPE.tall])
	for room: Dictionary in cave.net.rooms:
		var to: Vector2 = (p - Vector2(room.at) * CELL).abs() / (Vector2(room.half) * CELL)
		if to.x < 2.1 and to.y < 2.1:
			near.append([pow(pow(to.x, 4.0) + pow(to.y, 4.0), power / 4.0), room.tall])
	return near


static func _lining(pieces: Dictionary, rng: RandomNumberGenerator, data: IslandData, cave: Dictionary) -> void:
	var net: Dictionary = cave.net
	var size: Vector2i = net.size
	var segments: Array = []
	for way: Array in net.ways:
		for k in way.size() - 1:
			segments.append([Vector2(way[k]) * CELL, Vector2(way[k + 1]) * CELL])
	for mouth: Dictionary in net.mouths:
		segments.append([Vector2(mouth.at) * CELL, Vector2(mouth.at) * CELL + Vector2(mouth.dir) * CELL])
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi() & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
	noise.frequency = 1.0 / 5.5
	var wide := (size.x - 1) * FINE + 1
	var deep := (size.y - 1) * FINE + 1
	var count := LAYERS + 1
	var field := PackedFloat32Array() # < 0 : dans le vide de la grotte
	field.resize(wide * deep * count)
	field.fill(1.0)
	var ground := PackedFloat32Array()
	ground.resize(wide * deep)
	var open := PackedByteArray() # colonnes à regarder
	open.resize(wide * deep)
	for z in deep:
		for x in wide:
			# Seulement près du vide.
			@warning_ignore("integer_division")
			var slot: int = ((z + 1) / FINE) * size.x + (x + 1) / FINE
			if net.dist[mini(slot, net.dist.size() - 1)] > CELL * 2.3:
				continue
			var c := z * wide + x
			var p := (Vector2(net.lo) + Vector2(x, z) / FINE) * CELL
			var at: Vector2 = cave.pos + p
			ground[c] = _ground(data, net, at)
			var near := _columns(cave, p, segments)
			if near.is_empty():
				continue
			open[c] = 1
			var bump := noise.get_noise_2d(at.x, at.y)
			for y in count:
				var h := maxf(BELOW + y * RISE, 0.0)
				var best := 1.0
				for shape: Array in near:
					best = minf(best, pow(float(shape[0]) + pow(h / float(shape[1]), SHAPE.round), 1.0 / float(SHAPE.round)) - 1.0)
				# Les cabosses creusent la roche en hauteur ; au sol, la paroi reste au pied du relief.
				var rough := noise.get_noise_3d(at.x, h * 1.6, at.y) * 0.7 + bump * 0.3
				field[c * count + y] = best - BUMP * maxf(rough, -0.35) * clampf(h / 1.5, 0.0, 1.0)
	# Un sommet par cube traversé.
	var corner := PackedInt32Array([0, 1, count, count + 1, wide * count, wide * count + 1, wide * count + count, wide * count + count + 1])
	var spots := {}
	for z in deep - 1:
		for x in wide - 1:
			var c := z * wide + x
			if open[c] + open[c + 1] + open[c + wide] + open[c + wide + 1] < 4:
				continue
			for y in LAYERS:
				var i := c * count + y
				var inside := 0
				for o in corner:
					inside += int(field[i + o] < 0.0)
				if inside == 0 or inside == 8:
					continue
				var sum := Vector3.ZERO
				var cuts := 0
				for e: Array in EDGES:
					var va: float = field[i + corner[e[0]]]
					var vb: float = field[i + corner[e[1]]]
					if (va < 0.0) == (vb < 0.0):
						continue
					sum += (CORNERS[e[0]] as Vector3).lerp(CORNERS[e[1]], va / (va - vb))
					cuts += 1
				var q := sum / cuts
				var at: Vector2 = cave.pos + (Vector2(net.lo) + (Vector2(x, z) + Vector2(q.x, q.z)) / FINE) * CELL
				var floor_y := lerpf(lerpf(ground[c], ground[c + 1], q.x), lerpf(ground[c + wide], ground[c + wide + 1], q.x), q.z)
				spots[i] = Vector3(at.x, floor_y + BELOW + (y + q.y) * RISE, at.y)
	# Deux triangles par arête coupée, tournés vers le vide.
	var steps := [[count, 1, wide * count], [1, wide * count, count], [wide * count, count, 1]] # x, y, z et leurs deux travers
	for i: int in spots:
		for axis: Array in steps:
			var a: float = field[i]
			var b: float = field[i + int(axis[0])]
			if (a < 0.0) == (b < 0.0):
				continue
			var u: int = axis[1]
			var v: int = axis[2]
			if not (spots.has(i - u) and spots.has(i - v) and spots.has(i - u - v)):
				continue
			var q0: Vector3 = spots[i]
			var q1: Vector3 = spots[i - u]
			var q2: Vector3 = spots[i - u - v]
			var q3: Vector3 = spots[i - v]
			var middle := (q0 + q2) * 0.5
			if _beyond_mouth(cave, middle):
				continue
			var mb := _piece(pieces, Vector2(middle.x, middle.z))
			var shade := ROCK.darkened(rng.randf_range(0.0, 0.18))
			var other := shade.darkened(rng.randf_range(0.0, 0.08))
			# Le sens vient du quadrillage, jamais du triangle : plié, il se retournerait et
			# laisserait un trou.
			if a < 0.0:
				mb.tri(q0, q2, q1, shade)
				mb.tri(q0, q3, q2, other)
			else:
				mb.tri(q0, q1, q2, shade)
				mb.tri(q0, q2, q3, other)


const CORNERS: Array[Vector3] = [Vector3(0, 0, 0), Vector3(0, 1, 0), Vector3(1, 0, 0), Vector3(1, 1, 0),
		Vector3(0, 0, 1), Vector3(0, 1, 1), Vector3(1, 0, 1), Vector3(1, 1, 1)]
const EDGES := [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]


## Le sol des galeries, prolongé à plat sous la roche voisine.
static func _ground(data: IslandData, net: Dictionary, p: Vector2) -> float:
	var fx := (p.x + IslandData.HALF) / CELL
	var fz := (p.y + IslandData.HALF) / CELL
	var i := int(fz) * N + int(fx)
	var sum := 0.0
	var weight := 0.0
	for o: Array in [[0, 0], [1, 0], [0, 1], [1, 1]]:
		var j: int = i + int(o[1]) * N + int(o[0])
		if CaveNet.kind_at(net, j) in [CaveNet.FLOOR, CaveNet.PORCH, CaveNet.NOOK]:
			var w := maxf(absf(1.0 - float(o[0]) - (fx - int(fx))) * absf(1.0 - float(o[1]) - (fz - int(fz))), 0.0001)
			sum += data.heights[j] * w
			weight += w
	if weight > 0.0:
		return sum / weight
	# Plus loin : le sol le plus proche.
	var best := INF
	var found := data.heights[i]
	for dz in range(-2, 4):
		for dx in range(-2, 4):
			var j := i + dz * N + dx
			if CaveNet.kind_at(net, j) == CaveNet.FLOOR and data.cell_pos(j).distance_to(p) < best:
				best = data.cell_pos(j).distance_to(p)
				found = data.heights[j]
	return found


static func _beyond_mouth(cave: Dictionary, p: Vector3) -> bool:
	for mouth: Dictionary in cave.net.mouths:
		var to := Vector2(p.x, p.z) - CaveNet.mouth_spot(cave, mouth)
		if to.dot(Vector2(mouth.dir)) > 0.4 and to.length() < CELL * 3.0:
			return true
	return false


static func _facing(mb: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, out: Vector3, color: Color) -> void:
	if (b - a).cross(c - a).dot(out) >= 0.0:
		mb.tri(a, b, c, color)
	else:
		mb.tri(a, c, b, color)


## Sol des galeries : mêmes triangles que le relief, un rien plus haut, dans les morceaux
## éclairés par leurs torches.
static func _floor(pieces: Dictionary, data: IslandData, cave: Dictionary) -> void:
	var net: Dictionary = cave.net
	var color: Color = cave.spec.floor
	for z in net.size.y - 1:
		for x in net.size.x - 1:
			var k: int = z * net.size.x + x
			var i: int = int(net.first) + z * N + x
			for t: Array in [[0, N, 1], [1, N, N + 1]]:
				var points: Array[Vector3] = []
				for o: int in t:
					@warning_ignore("integer_division")
					var s: int = k + (o / N) * net.size.x + o % N
					if not net.kind[s] in [CaveNet.FLOOR, CaveNet.NOOK]:
						break
					var p := data.cell_pos(i + o)
					points.append(Vector3(p.x, data.heights[i + o] + FLOOR_LIFT, p.y))
				if points.size() == 3:
					var tone := fposmod(sin((i + int(t[0])) * 12.9898) * 43758.5453, 1.0)
					_facing(_piece(pieces, Vector2(points[0].x, points[0].z)), points[0], points[1], points[2],
							Vector3.UP, color.darkened(0.09 * tone))


# --- Dehors --------------------------------------------------------------------

## La montagne au-dessus des galeries : les carrés du relief qui touchent leur sol, à la hauteur
## de la roche. Seulement les points ; island_view.gd les peint comme le reste du relief.
static func cover(data: IslandData, cave: Dictionary) -> PackedVector3Array:
	var out := PackedVector3Array()
	var net: Dictionary = cave.net
	for z in net.size.y - 1:
		for x in net.size.x - 1:
			var i: int = int(net.first) + z * N + x
			if not covers(net, z * net.size.x + x):
				continue
			for o: int in [0, N, 1, 1, N, N + 1]:
				@warning_ignore("integer_division")
				var s: int = (z + o / N) * net.size.x + x + o % N
				var p := data.cell_pos(i + o)
				out.append(Vector3(p.x, net.skin[s], p.y))
	return out


## Le carré qui part de cette case est-il au-dessus d'une galerie ? Devant une entrée, non.
static func covers(net: Dictionary, k: int) -> bool:
	var roofed := false
	for s: int in [k, k + 1, k + net.size.x, k + net.size.x + 1]:
		if net.kind[s] == CaveNet.PORCH:
			return false
		roofed = roofed or net.kind[s] in [CaveNet.FLOOR, CaveNet.NOOK]
	return roofed


## La face d'une entrée : la roche entre l'arche de la galerie et la montagne au-dessus.
static func _face(mb: MeshBuilder, rng: RandomNumberGenerator, data: IslandData, cave: Dictionary, mouth: Dictionary) -> void:
	var net: Dictionary = cave.net
	var out := Vector3(mouth.dir.x, 0, mouth.dir.y)
	var side := Vector3(-out.z, 0, out.x)
	var at := CaveNet.mouth_spot(cave, mouth)
	var y := data.height_at(at.x, at.y)
	var foot := Vector3(at.x, y, at.y)
	# Le bord de la montagne, à cinq cases de large, et l'arche.
	var crest := func(x: float) -> float:
		var f := clampf(x / CELL + 2.0, 0.0, 3.999)
		var ends: Array[float] = []
		for k in 2:
			var c: Vector2i = mouth.at + Vector2i(-mouth.dir.y, mouth.dir.x) * (int(f) + k - 2) - net.lo
			ends.append(net.skin[c.y * net.size.x + c.x])
		return lerpf(ends[0], ends[1], f - int(f)) - y
	# Des rangées de roche, de l'arche (avancée, elle cache la tranche de la paroi) jusqu'au bord
	# de la montagne ; entre les deux, un surplomb bosselé.
	const SPANS := 12
	const ROWS := [[0.0, 0.9, 0.0], [0.12, 1.3, 0.7], [0.36, 1.0, 1.3], [0.68, 0.4, 1.1], [1.0, 0.0, 0.0]] # part du chemin, avancée, hasard
	var wide := CELL * 2.0
	var power: float = SHAPE.round
	var rows: Array[Array] = []
	for row: Array in ROWS:
		var line: Array[Vector3] = []
		for k in SPANS + 1:
			var edge_on := k == 0 or k == SPANS
			var a := PI * k / SPANS
			var arch := Vector2(-signf(cos(a)) * pow(absf(cos(a)), 2.0 / power) * float(SHAPE.half) * 0.95,
					-1.5 if edge_on else pow(sin(a), 2.0 / power) * float(SHAPE.tall) * 0.95)
			var x := lerpf(-wide, wide, float(k) / SPANS)
			var high: float = crest.call(x)
			var p := arch.lerp(Vector2(x, maxf(high, 1.0) if edge_on else high), row[0])
			var loose: float = row[2]
			if not edge_on:
				p += Vector2(rng.randf_range(-0.5, 0.5), rng.randf_range(-0.6, 0.6)) * loose
			line.append(foot + side * p.x + Vector3.UP * p.y + out * (float(row[1]) + rng.randf_range(-0.2, 1.0) * loose))
		rows.append(line)
	for r in rows.size() - 1:
		for k in SPANS:
			var shade := ROCK.lightened(rng.randf_range(0.0, 0.16))
			_facing(mb, rows[r][k], rows[r][k + 1], rows[r + 1][k + 1], out + Vector3.UP * 0.2, shade)
			_facing(mb, rows[r][k], rows[r + 1][k + 1], rows[r + 1][k], out + Vector3.UP * 0.2, shade.darkened(0.08))
	# Des blocs éboulés de part et d'autre du seuil, à moitié enterrés.
	for s: float in [-1.0, 1.0]:
		for k in 3:
			var p := at + Vector2(out.x, out.z) * (0.6 + k * 1.5) + Vector2(side.x, side.z) * s * (4.2 + rng.randf_range(0.0, 0.7))
			var r := rng.randf_range(0.7, 1.5) * (1.0 - k * 0.18)
			mb.blob(Vector3(p.x, data.low_ground(p.x, p.y, r * 0.6) + r * 0.25, p.y), Vector3(r, r * 0.9, r),
					ROCK.lightened(rng.randf_range(0.0, 0.12)), 0.22, k + int(s) * 5 + 9)


## Les modèles de son allure (lair_themes.gd) : les étais des galeries et l'ouvrage de chaque entrée, posés au plus bas de
## leur sol : [modèle, sa place].
static func works(data: IslandData, cave: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	for frame: Array in cave.net.frames:
		out.append(Themes.frame(cave.spec.theme, _footing(data, frame[0], frame[1].orthogonal()), frame[1]))
	for mouth: Dictionary in cave.net.mouths:
		var dir := Vector2(mouth.dir)
		out.append(Themes.porch(cave.spec.theme, _footing(data, CaveNet.mouth_spot(cave, mouth), dir.orthogonal()), dir))
	return out


static func _footing(data: IslandData, at: Vector2, across: Vector2) -> Vector3:
	var low := data.height_at(at.x, at.y)
	for s: float in [-1.0, 1.0]:
		var foot := at + across * s * float(SHAPE.half) * FEET
		low = minf(low, data.low_ground(foot.x, foot.y, 0.2))
	return Vector3(at.x, low, at.y)


## Les torches, accrochées à la roche la plus proche des places prévues (net.torches) ; à
## l'entrée, de part et d'autre de l'arche, sur la face.
static func _wall_torches(data: IslandData, cave: Dictionary, pieces: Array, fronts: Array[MeshBuilder]) -> Array:
	var rock := PackedVector3Array()
	for mb: MeshBuilder in pieces:
		rock.append_array(mb.verts)
	var out: Array = []
	var porches: int = cave.net.mouths.size() * 2
	for k in cave.net.torches.size():
		var at: Vector3 = cave.net.torches[k]
		var found := {}
		if k < porches:
			var mouth: Dictionary = cave.net.mouths[k >> 1]
			var dir := Vector3(mouth.dir.x, 0, mouth.dir.y)
			var foot := CaveNet.mouth_spot(cave, mouth)
			var side := Vector3(-dir.z, 0, dir.x) * (1.0 if k % 2 == 0 else -1.0)
			var aim := Vector3(foot.x, data.height_at(foot.x, foot.y) + float(WALL_TORCH.up), foot.y) \
					+ side * float(WALL_TORCH.porch) + dir * 0.6
			found = _on_face(fronts[k >> 1].verts, aim, side, dir)
		else:
			var aim := Vector3(at.x, data.height_at(at.x, at.z) + float(WALL_TORCH.up), at.z)
			found = _on_wall(rock, aim, aim)
		if found.is_empty():
			continue
		var mount := Transform3D(Basis.looking_at(-found.out, Vector3.UP), found.at)
		out.append({"at": found.at, "out": found.out, "flame": mount * (WALL_TORCH.flame as Vector3),
				"entrance": k < porches, "mouth": k >> 1})
	return out


## La facette presque verticale la plus proche d'« aim », tournée vers « seen_from » :
## {at (sur la facette), out (horizontale, hors de la roche)} ; {} s'il n'y en a pas.
static func _on_wall(verts: PackedVector3Array, aim: Vector3, seen_from: Vector3) -> Dictionary:
	var best: float = WALL_TORCH.reach
	var found := {}
	for i in range(0, verts.size(), 3):
		var middle := (verts[i] + verts[i + 1] + verts[i + 2]) / 3.0
		if absf(middle.y - aim.y) > float(WALL_TORCH.band):
			continue
		var away := middle.distance_to(aim)
		if away >= best:
			continue
		var normal := (verts[i + 2] - verts[i]).cross(verts[i + 1] - verts[i]).normalized()
		var toward := seen_from - middle
		if normal.dot(toward) < 0.0: # la face qui regarde la place
			normal = -normal
		if absf(normal.y) > 0.45 or Vector2(normal.x, normal.z).dot(Vector2(toward.x, toward.z)) <= 0.0:
			continue
		best = away
		found = {"at": middle, "out": Vector3(normal.x, 0, normal.z).normalized()}
	return found


## Le point de la face d'une entrée droit devant « aim » (ou un peu à côté, faute de roche) :
## comme _on_wall.
static func _on_face(verts: PackedVector3Array, aim: Vector3, side: Vector3, dir: Vector3) -> Dictionary:
	for shift: float in [0.0, 0.3, 0.6, 1.0, 1.5]:
		var from := aim + side * shift + dir * 6.0
		var best := 8.0
		var found := {}
		for i in range(0, verts.size(), 3):
			var hit: Variant = Geometry3D.ray_intersects_triangle(from, -dir, verts[i], verts[i + 1], verts[i + 2])
			if hit == null or from.distance_to(hit) >= best:
				continue
			best = from.distance_to(hit)
			var normal := (verts[i + 2] - verts[i]).cross(verts[i + 1] - verts[i]).normalized()
			normal *= signf(normal.dot(dir))
			found = {"at": hit, "out": Vector3(normal.x, 0, normal.z).normalized()}
		if not found.is_empty():
			return found
	return {}


## Une torche au mur : platine scellée dans la roche, bras de fer, manche et godet.
static func bracket(mb: MeshBuilder, torch: Dictionary) -> void:
	var xf := Transform3D(Basis.looking_at(-(torch.out as Vector3), Vector3.UP), torch.at)
	mb.box(xf, Vector3(-0.11, -0.2, -0.12), Vector3(0.11, 0.18, 0.05), IRON)
	mb.box(xf, Vector3(-0.03, -0.05, 0.0), Vector3(0.03, 0.01, 0.27), IRON)
	mb.cone(xf, Vector3(0, -0.24, 0.27), 0.035, 0.065, 0.58, 6, WOOD)
	mb.cone(xf, Vector3(0, 0.3, 0.27), 0.08, 0.13, 0.13, 6, IRON)


## Ce qui annonce l'habitant (cave_catalog.gd « sign ») : planté ou tendu à l'entrée.
static func _sign(mb: MeshBuilder, rng: RandomNumberGenerator, data: IslandData, cave: Dictionary, mouth: Dictionary) -> void:
	var out := Vector2(mouth.dir)
	var at := CaveNet.mouth_spot(cave, mouth)
	match cave.spec.sign:
		"skulls": # des pieux, un crâne au bout et un chiffon rouge
			for s: float in [-1.0, 1.0]:
				var p := at + out * 5.2 + out.orthogonal() * s * 3.0
				var foot := Vector3(p.x, data.low_ground(p.x, p.y, 0.12), p.y)
				var tall := rng.randf_range(2.2, 2.8)
				mb.cone(Transform3D.IDENTITY, foot + Vector3.DOWN * 0.3, 0.08, 0.05, tall + 0.3, 5, WOOD)
				var top := foot + Vector3.UP * tall
				var look := Vector3(out.x, 0, out.y)
				var across := Vector3(-look.z, 0, look.x)
				mb.blob(top + Vector3.UP * 0.12, Vector3(0.19, 0.2, 0.19), BONE, 0.06, 2)
				mb.blob(top + look * 0.1 - Vector3.UP * 0.05, Vector3(0.12, 0.09, 0.12), BONE.darkened(0.08), 0.05, 3)
				for e: float in [-1.0, 1.0]:
					mb.blob(top + look * 0.16 + across * e * 0.075 + Vector3.UP * 0.13, Vector3(0.05, 0.05, 0.05), Color(0.08, 0.06, 0.05))
				mb.box(Transform3D(Basis(Vector3.UP, -out.angle()), top - Vector3.UP * 0.35), Vector3(-0.09, -0.75, -0.28), Vector3(-0.06, 0.08, 0.28), RAG)
		"webs": # des toiles dans les coins hauts de l'arche
			var y := data.height_at(at.x, at.y)
			var look := Vector3(out.x, 0, out.y)
			var across := Vector3(-look.z, 0, look.x)
			for s: float in [-1.0, 1.0]:
				var corner := Vector3(at.x, y, at.y) + look * 0.25
				var hub := corner + across * s * 3.5 + Vector3.UP * 3.6
				var ends := [corner + across * s * 3.9 + Vector3.UP * 1.4, corner + across * s * 2.8 + Vector3.UP * 2.6,
						corner + across * s * 1.9 + Vector3.UP * 3.7, corner + across * s * 1.2 + Vector3.UP * 4.9]
				for end: Vector3 in ends:
					_thread(mb, hub, end)
				for share: float in [0.4, 0.75]:
					for k in ends.size() - 1:
						_thread(mb, hub.lerp(ends[k], share), hub.lerp(ends[k + 1], share))


static func _thread(mb: MeshBuilder, a: Vector3, b: Vector3) -> void:
	var up := (b - a).cross(Vector3(0.3, 0.9, 0.2)).normalized() * 0.018
	mb.tri(a - up, a + up, b, WEB)
	mb.tri(a + up, a - up, b, WEB)
