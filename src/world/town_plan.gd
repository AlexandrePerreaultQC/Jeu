extends RefCounted
## Bâtit les styles de town_catalog.gd pendant la génération de l'île : douves (avant les
## routes), terrasses et canaux (après), beffrois, places des maisons. Tout hasard vient du
## générateur. Aucun nœud de scène.

const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Catalog := preload("res://src/world/town_catalog.gd")
const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const SHORE := 1.4        ## ligne d'eau, au-delà du bord du lit
const TURNS := 32
const RIVER_GAP := 16.0   ## d'une douve à une vraie rivière
const BLEND := 34.0       ## au-delà d'une douve, le terrain rejoint le relief sur cette longueur


# --- Eau ----------------------------------------------------------------------

## Le tracé fermé d'une douve ronde.
static func circle(centre: Vector2, radius: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	var count := ceili(TAU * radius / 6.0)
	for k in count + 2: # un pas de plus : l'eau se referme sans fente
		out.append(centre + Vector2.from_angle((k % count) * TAU / count) * radius)
	return out


## Donne leur style aux villages d'un niveau, leurs places choisies. Un style à douve prend la
## place la plus loin des rivières ; les autres suivent, à tour de rôle selon l'île.
static func settle(generator: RefCounted, tier: int) -> void:
	var d: IslandData = generator.d
	var free := d.villages.filter(func(v: Dictionary) -> bool: return v.tier == tier)
	var styles: Array[String] = []
	for k in free.size():
		styles.append(Catalog.style_for(d.seed_value, tier, k))
	styles.sort_custom(func(a: String, b: String) -> bool:
		return int(Catalog.STYLES.get(a, {}).has("moat")) > int(Catalog.STYLES.get(b, {}).has("moat")))
	for style in styles:
		var best: Dictionary = free[0]
		if Catalog.STYLES.get(style, {}).has("moat"):
			for v: Dictionary in free:
				if d.river_dist[d.index_at(v.pos.x, v.pos.y)] > d.river_dist[d.index_at(best.pos.x, best.pos.y)]:
					best = v
		best.style = style
		free.erase(best)
		_town_moat(generator, best)


static func _town_moat(generator: RefCounted, village: Dictionary) -> void:
	var style := Catalog.of(village)
	if not style.has("moat"):
		return
	var moat: Dictionary = style.moat
	var d: IslandData = generator.d
	if d.river_dist[d.index_at(village.pos.x, village.pos.y)] < float(moat.radius) + float(moat.width) + RIVER_GAP:
		return # une rivière passe trop près
	village.moated = true
	dig_moat(generator, circle(village.pos, moat.radius), moat, village.y, village.pos, moat.flat, style.water)


## Creuse une douve le long de « line » et l'ajoute aux rivières : bots, bruits de pas, ponts
## et carte la connaissent alors comme telle. On remonte partout sur ses rives.
static func dig_moat(generator: RefCounted, line: PackedVector2Array, moat: Dictionary, floor_y: float,
		centre: Vector2, flat: float, water: Dictionary) -> void:
	var d: IslandData = generator.d
	var y: float = floor_y - float(moat.drop)
	var points := PackedVector3Array()
	for p in line:
		points.append(Vector3(p.x, y, p.y))
	var own := PackedFloat32Array() # distance à cette douve seule
	own.resize(N * N)
	own.fill(IslandData.FAR)
	var reach := maxf(26.0, flat + BLEND - _nearest(line, centre)) # jusqu'au bout du raccord
	for k in points.size() - 1:
		var a := points[k]
		var b := points[k + 1]
		var from := Vector2(a.x, a.z)
		var to := Vector2(b.x, b.z)
		generator._for_cells((from + to) * 0.5, reach, func(i: int, _dist: float) -> void:
			var p := d.cell_pos(i)
			own[i] = minf(own[i], Geometry2D.get_closest_point_to_segment(p, from, to).distance_to(p)
					- float(moat.width) * 0.5))
	generator._for_cells(centre, flat + BLEND, func(i: int, dist: float) -> void:
		var out := dist - flat
		if own[i] < 12.0:
			out = minf(out, own[i] - 12.0)
		var h := lerpf(floor_y, d.heights[i], smoothstep(0.0, BLEND, out) if d.river_dist[i] > RIVER_GAP else 1.0)
		if own[i] < IslandData.FAR:
			h = minf(h, y + maxf((own[i] - SHORE) * float(moat.slope), -1.0))
			d.river_dist[i] = minf(d.river_dist[i], own[i])
		d.heights[i] = h)
	d.rivers.append({"points": points, "width": moat.width, "water": water})


static func _nearest(line: PackedVector2Array, centre: Vector2) -> float:
	var best := INF
	for p in line:
		best = minf(best, p.distance_to(centre))
	return best


# --- Citadelle ------------------------------------------------------------------

## La douve de la citadelle et ses quatre ponts, avant les routes : elles y arrivent.
static func citadel(generator: RefCounted) -> void:
	var d: IslandData = generator.d
	var moat: Dictionary = Catalog.CITADEL.moat
	dig_moat(generator, _square(moat.half, moat.corner), moat, d.castle_y, Vector2.ZERO, moat.flat,
			Catalog.CITADEL.water)
	var spec: Dictionary = Catalog.CITADEL.bridge
	for side in 4:
		var way := Vector2(0, 1).rotated(-side * PI * 0.5)
		var p := way * float(moat.half)
		d.bridges.append({"pos": Vector3(p.x, d.castle_y + float(spec.rise), p.y), "rot": -way.angle(),
				"length": spec.length, "stone": true, "tone": Catalog.CITADEL.paving})


## Un carré aux coins arrondis, refermé sans fente.
static func _square(half: float, corner: float) -> PackedVector2Array:
	var loop := PackedVector2Array()
	for side in 4:
		var turn := -side * PI * 0.5
		var straight := half - corner
		for k in range(-10, 11): # un côté, puis son arrondi
			loop.append(Vector2(straight * k / 10.0, half).rotated(turn))
		for k in range(1, 4):
			loop.append((Vector2(straight, straight) + Vector2.from_angle(PI * 0.5 - k * PI / 8.0) * corner).rotated(turn))
	loop.append(loop[0])
	loop.append(loop[1])
	return loop


## Entre la citadelle et sa rive, une route ne passe que dans l'axe d'un pont.
static func off_bridge(p: Vector2) -> bool:
	var moat: Dictionary = Catalog.CITADEL.moat
	var out := maxf(absf(p.x), absf(p.y))
	return minf(absf(p.x), absf(p.y)) > 8.0 and absf(out - float(moat.half)) < float(moat.width) + 6.0


## L'allée dallée, d'une porte à son pont ?
static func on_causeway(p: Vector2) -> bool:
	return minf(absf(p.x), absf(p.y)) < 4.5 and maxf(absf(p.x), absf(p.y)) < float(Catalog.CITADEL.moat.half) - 8.0


## Le donjon, les feux des portes et les rochers de la rive.
static func dress_citadel(generator: RefCounted) -> void:
	var d: IslandData = generator.d
	var spec := Catalog.CITADEL
	var y := d.castle_y
	generator._add_building("castle_donjon", spec.donjon.pos, 0.0, spec.donjon.size, y, 0.5)
	for side in 4:
		var turn := side * PI * 0.5
		for s: float in [-1.0, 1.0]:
			generator._add_building("castle_brazier", Vector2(s * float(spec.braziers.x), spec.braziers.out).rotated(-turn),
					turn, spec.braziers.size, y, 0.5)
			generator._add_building("castle_raven", Vector2(s * float(spec.ravens.x), spec.ravens.out).rotated(-turn),
					turn, PlaceCatalog.PROPS.castle_raven.size, y, 0.5)
	var crags: Dictionary = spec.crags
	var rng := RandomNumberGenerator.new() # à part : rien d'autre ne change
	rng.seed = hash([d.seed_value, "citadel"])
	for k in int(crags.count):
		var side := k % 4
		var along := lerpf(crags.axis, 78.0, rng.randf()) * (1.0 if rng.randf() < 0.5 else -1.0)
		var p := Vector2(along, rng.randf_range(crags.out[0], crags.out[1])).rotated(-side * PI * 0.5)
		var wide := rng.randf_range(crags.size[0], crags.size[1])
		var size := Vector3(wide, rng.randf_range(crags.high[0], crags.high[1]), wide * rng.randf_range(0.7, 1.0))
		if d.road_dist[d.index_at(p.x, p.y)] < wide + 3.0:
			continue
		if d.buildings.any(func(b: Dictionary) -> bool:
				return b.kind == "castle_crag" and Vector2(b.pos.x, b.pos.z).distance_to(p) < 12.0):
			continue
		d.buildings.append({"kind": "castle_crag", "pos": Vector3(p.x, d.low_ground(p.x, p.y, wide * 0.5) - 0.3, p.y),
				"rot": rng.randf() * TAU, "size": size, "tint": rng.randf()})


# --- Terrasses, canaux et chemins ----------------------------------------------

## Le relief des villes, une fois les chemins tracés.
static func shape(generator: RefCounted) -> void:
	for index in generator.d.villages.size():
		var village: Dictionary = generator.d.villages[index]
		var style := Catalog.of(village)
		if style.has("terraces"):
			_flat_town(generator, village)
			_terraces(generator, index, village, style.terraces)
			_streets(generator, village, func(from: Vector2) -> Array[Vector2]:
				return _ring_way(from))
		elif style.has("canal"):
			_flat_town(generator, village)
			_canal(generator, village, style)
			var x: float = style.canal.x
			_streets(generator, village, func(from: Vector2) -> Array[Vector2]:
				var way: Array[Vector2] = []
				if from.x < x:
					way.append_array([Vector2(x - 11.0, 0), Vector2(x + 11.0, 0)] as Array[Vector2])
				return way)


static func _flat_town(generator: RefCounted, village: Dictionary) -> void:
	var d: IslandData = generator.d
	generator._for_cells(village.pos, Catalog.STREETS.town, func(i: int, _dist: float) -> void:
		d.heights[i] = village.y)


## Par le tour des terrasses jusqu'au grand escalier (+z).
static func _ring_way(from: Vector2) -> Array[Vector2]:
	var way: Array[Vector2] = []
	var turn := wrapf(PI * 0.5 - from.angle(), -PI, PI)
	var steps := maxi(ceili(absf(turn) / (PI / 16.0)), 1)
	for k in steps + 1:
		way.append(Vector2.from_angle(from.angle() + turn * k / steps) * float(Catalog.STREETS.ring))
	return way


## Retrace les chemins au cœur du village : « way » donne les points à suivre d'une entrée
## jusqu'au centre (repère du village).
static func _streets(generator: RefCounted, village: Dictionary, way: Callable) -> void:
	var d: IslandData = generator.d
	var centre: Vector2 = village.pos
	var inner: float = Catalog.STREETS.inner
	for n in d.roads.size():
		var road := d.roads[n]
		var out := PackedVector2Array()
		var k := 0
		var changed := false
		while k < road.size():
			if road[k].distance_to(centre) >= inner:
				out.append(road[k])
				k += 1
				continue
			var last := k
			while last + 1 < road.size() and road[last + 1].distance_to(centre) < inner:
				last += 1
			changed = true
			if k > 0: # de l'entrée au centre
				for p: Vector2 in way.call(road[k - 1] - centre):
					out.append(centre + p)
			out.append(centre)
			if last < road.size() - 1:
				var back: Array[Vector2] = way.call(road[last + 1] - centre)
				back.reverse()
				for p in back:
					out.append(centre + p)
			k = last + 1
		if changed:
			d.roads[n] = out
			generator._find_bridges(out)
	generator._repaint_roads(centre)


static func _terraces(generator: RefCounted, index: int, village: Dictionary, list: Array) -> void:
	var d: IslandData = generator.d
	var centre: Vector2 = village.pos
	var base: float = village.y
	village.stairs = []
	for terrace: Dictionary in list:
		var a: float = terrace.row * CELL       # dernier rang haut d'un côté…
		var s: float = terrace.sum * CELL       # … et d'un pan coupé (|x| + |z|)
		var c := s - a                          # demi-largeur d'un côté
		var rise: float = terrace.rise
		var top := base + rise
		generator._for_cells(centre, a + s, func(i: int, _dist: float) -> void:
			var p := (d.cell_pos(i) - centre).abs()
			if p.x <= a + 0.1 and p.y <= a + 0.1 and p.x + p.y <= s + 0.1:
				d.heights[i] = top)
		var put := func(kind: String, p: Vector2, rot: float, size: Vector3) -> void:
			d.buildings.append({"kind": kind, "rot": rot, "size": size, "tint": 0.5, "town": index,
					"pos": Vector3(centre.x + p.x, base, centre.y + p.y)})
		# Le mur plein couvre la case où le sol descend ; un parapet au bord. Repère : +z dehors.
		var wall := func(p: Vector2, rot: float, length: float, thick: float) -> void:
			put.call("terrace_wall", p, rot, Vector3(length, rise, thick))
			put.call("terrace_rail", p + Vector2(0, thick * 0.5 - 0.25).rotated(-rot), rot,
					Vector3(length, rise + Catalog.RAIL, 0.5))
		for side in 4:
			var rot := side * PI * 0.5
			var at := func(along: float, out: float) -> Vector2:
				return Vector2(along, out).rotated(-rot)
			if side in terrace.stairs:
				for k: float in [-1.0, 0.0, 1.0]: # la volée s'enfonce dans la terrasse
					var p: Vector2 = centre + at.call(k * CELL, a)
					d.heights[d.index_at(p.x, p.y)] = base + rise * 0.5
				village.stairs.append({"pos": Vector3(centre.x, base, centre.y), "rot": rot, "low": a + CELL,
						"high": a - CELL, "rise": rise})
				const HALF := Catalog.STAIR_HALF
				for s2: float in [-1.0, 1.0]:
					put.call("terrace_wall", at.call(s2 * (HALF + CELL * 0.5), a), rot, Vector3(CELL, rise, CELL * 2.0))
					put.call("terrace_rail", at.call(s2 * (HALF + 0.25), a), rot,
							Vector3(0.5, rise + Catalog.RAIL, CELL * 2.0))
					var length := c - HALF - CELL
					if length > 0.5:
						wall.call(at.call(s2 * (c - length * 0.5), a + CELL * 0.5), rot, length, CELL)
			else:
				wall.call(at.call(0.0, a + CELL * 0.5), rot, c * 2.0, CELL)
			var bias := rot + PI * 0.25
			wall.call(Vector2(0, (s + CELL * 0.5) / sqrt(2.0)).rotated(-bias), bias, (a - c) * sqrt(2.0), CELL / sqrt(2.0))
			for s2: float in [-1.0, 1.0]:
				put.call("terrace_turret", at.call(s2 * (c + CELL * 0.5), a + CELL * 0.5), rot,
						Vector3(5.8, rise + 1.5, 5.8))
		base = top
	village.top = base
	generator._for_cells(centre, Catalog.STREETS.ring, func(i: int, _dist: float) -> void:
		generator._levels[i] = d.heights[i])


## Emprises des murs et des tours des terrasses de ce village.
static func terrace_areas(d: IslandData, index: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for b in d.buildings:
		if (b.kind as String).begins_with("terrace_") and b.get("town", -1) == index:
			out.append({"kind": b.kind, "c": Vector2(b.pos.x, b.pos.z), "half": Vector2(b.size.x, b.size.z) * 0.5,
					"rot": b.rot})
	return out


static func _canal(generator: RefCounted, village: Dictionary, style: Dictionary) -> void:
	var d: IslandData = generator.d
	var canal: Dictionary = style.canal
	var centre: Vector2 = village.pos
	var y: float = village.y - float(canal.drop)
	var middle := centre + Vector2(canal.x, 0)
	var half: float = canal.half
	var points := PackedVector3Array()
	var count := ceili(half * 2.0 / 6.0)
	for k in count + 1:
		points.append(Vector3(middle.x, y, middle.y + lerpf(-half - 1.4, half + 1.4, float(k) / count)))
	d.rivers.append({"points": points, "width": canal.width, "water": style.water})
	generator._for_cells(middle, half + 30.0, func(i: int, _dist: float) -> void:
		var p := (d.cell_pos(i) - middle).abs()
		var out := Vector2(p.x, maxf(p.y - half, 0.0)).length() - float(canal.width) * 0.5
		d.river_dist[i] = minf(d.river_dist[i], out)
		if p.x < CELL and p.y < half:
			d.heights[i] = village.y - float(canal.deep))
	village.canal = {"pos": Vector3(middle.x, village.y, middle.y), "half": half, "deep": canal.deep}
	for z: float in canal.bridges:
		d.bridges.append({"pos": Vector3(middle.x, village.y + 0.35, middle.y + z), "rot": 0.0, "length": 13.0,
				"stone": true})


## Un pont devant chaque porte d'une ville à douve, même sans route.
static func gate_bridges(d: IslandData) -> void:
	for gate in d.buildings:
		if gate.kind != "gate_post" or not gate.has("span"):
			continue
		var village: Dictionary = d.villages[gate.town]
		var style := Catalog.of(village)
		if not style.has("moat") or not village.get("moated", false):
			continue
		var middle: Vector2 = Vector2(gate.pos.x, gate.pos.z) \
				+ Vector2((float(gate.span) + float(gate.size.x)) * 0.5, 0).rotated(-gate.rot)
		var way: Vector2 = (middle - village.pos).normalized()
		var p: Vector2 = village.pos + way * float(style.moat.radius)
		var bridge := {"pos": Vector3(p.x, village.y - float(style.moat.drop) + 0.9, p.y),
				"rot": -way.angle(), "length": float(style.moat.width) + 9.0}
		# Un pont posé là où le chemin croisait la douve se recale devant la porte.
		var near := d.bridges.find_custom(
				func(o: Dictionary) -> bool: return Vector2(o.pos.x, o.pos.z).distance_to(p) < 20.0)
		if near < 0:
			d.bridges.append(bridge)
		else:
			d.bridges[near] = bridge


# --- Beffroi et maisons ----------------------------------------------------------

## Pose le beffroi du village ; rend son emprise ([] s'il n'a pas trouvé de place).
static func belfry(generator: RefCounted, index: int, village: Dictionary) -> Array[Dictionary]:
	var d: IslandData = generator.d
	var spec: Dictionary = Catalog.of(village).get("belfry", {})
	var none: Array[Dictionary] = []
	if spec.is_empty():
		return none
	var size := Catalog.BELFRY
	var square: Vector2 = village.pos + Catalog.of(village).square
	var well: Vector2 = village.pos + IslandData.WELL_OFFSET
	var half := Vector2(size.x, size.z) * 0.5
	var area := {"kind": "belfry", "c": village.pos, "half": half, "rot": 0.0}
	var found := false
	if spec.has("at"):
		area.c = village.pos + spec.at
		found = true
	else:
		var first: int = generator.rng.randi_range(0, TURNS - 1)
		var front: float = spec.front[0]
		while front <= spec.front[1] and not found:
			for k in TURNS:
				var way := Vector2.from_angle((first + k) * TAU / TURNS)
				area.c = square + way * (front + half.y)
				area.rot = atan2(-way.x, -way.y)
				if generator._point_gap(area, well) >= 6.0 and generator._clear_ground(area) \
						and generator._level_site(area.c, size, area.rot):
					found = true
					break
			front += 2.0
	if not found:
		return none
	d.buildings.append({"kind": "belfry", "rot": area.rot, "size": size, "tint": 0.5, "town": index, "work": Catalog.WORKS[village.tier],
			"pos": Vector3(area.c.x, d.height_at(area.c.x, area.c.y), area.c.y)})
	return [area] as Array[Dictionary]


## Une place à essayer pour une maison de cette taille : {c, rot}, {} si la bande tirée ne
## convient pas.
static func home_site(rng: RandomNumberGenerator, village: Dictionary, size: Vector3) -> Dictionary:
	var style := Catalog.of(village)
	var total := 0.0
	for band: Dictionary in style.bands:
		total += band.weight
	var r := rng.randf() * total
	for band: Dictionary in style.bands:
		r -= band.weight
		if r >= 0.0:
			continue
		if size.z > float(band.get("deep", INF)):
			return {}
		if band.has("along"):
			var side := -1.0 if rng.randf() < 0.5 else 1.0
			var z := rng.randf_range(band.reach[0], band.reach[1]) * (-1.0 if rng.randf() < 0.5 else 1.0)
			return {"c": village.pos + Vector2(float(style.canal.x) + side * (float(band.along) + size.z * 0.5), z),
					"rot": -side * PI * 0.5}
		var way := Vector2.from_angle(rng.randf() * TAU)
		return {"c": village.pos + style.square + way * (rng.randf_range(band.around[0], band.around[1]) + size.z * 0.5),
				"rot": atan2(-way.x, -way.y)}
	return {}
