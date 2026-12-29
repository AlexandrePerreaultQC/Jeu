extends RefCounted
## Pose les villages côtiers d'une île : cherche des rivages francs, y grave la grève de leur plan, puis bâtit
## maisons, murs, ouvrages et arbres. Leur hasard est à part. Aucun nœud de scène.
## Réglages : coast_catalog.gd ; plans : coast_layouts.gd ; dessin : view/site_view.gd.
##
## Dans IslandData.villages, un village côtier est un hameau avec, en plus : coast (sa sorte), turn (de 0 à 3 :
## la mer au sud, à l'est, au nord, à l'ouest), gate (où s'arrête le chemin de l'île) et well (son puits).

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/coast_catalog.gd")
const Layouts := preload("res://src/world/coast_layouts.gd")

const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF
const INNER := 300.0 ## le rivage n'est jamais plus près du centre
const HAMLET := 1    ## niveau des villages dont ils prennent la place
const REFUSED := -1


static func rot_of(village: Dictionary) -> float:
	return int(village.turn) * PI * 0.5


## Un point du plan, sur l'île.
static func to_world(village: Dictionary, local: Vector2) -> Vector2:
	return (village.pos as Vector2) + local.rotated(-rot_of(village))


## Le repère du village, à hauteur de la mer.
static func frame(village: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rot_of(village)), Vector3(village.pos.x, 0.0, village.pos.y))


static func to_local(village: Dictionary, p: Vector2) -> Vector2:
	return (p - (village.pos as Vector2)).rotated(rot_of(village))


## Ce point est-il dans un village côtier, ou à moins de « margin » mètres ?
static func covers(d: IslandData, p: Vector2, margin := 0.0) -> bool:
	for v in d.villages:
		if v.has("coast") and Catalog.CORE.grow(margin).has_point(to_local(v, p)):
			return true
	return false


# --- Où ? ---------------------------------------------------------------------

## Pose les villages, chacun à la place du hameau le plus proche.
static func place(d: IslandData) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "coast"])
	var kinds: Array = Catalog.VILLAGES.keys()
	if rng.randf() < 0.5:
		kinds.reverse()
	var sites := _sites(d)
	for kind: String in kinds:
		var spec: Dictionary = Catalog.VILLAGES[kind]
		var open := sites.filter(func(s: Dictionary) -> bool: return _crowd(d, s.pos, spec.radius) != REFUSED)
		if open.is_empty():
			continue
		var site: Dictionary = open[rng.randi_range(0, mini(open.size(), Catalog.SITE.best) - 1)]
		var layout: Dictionary = Layouts.LAYOUTS[kind]
		var v := {"pos": site.pos, "tier": spec.tier, "radius": spec.radius, "coast": kind, "turn": site.turn}
		d.villages.remove_at(_crowd(d, site.pos, spec.radius))
		v.gate = to_world(v, Catalog.GATE)
		v.well = to_world(v, layout.well)
		_stamp(d, v, false)
		v.y = d.height_at(v.pos.x, v.pos.y)
		d.villages.append(v)


## Le hameau dont un village posé en p prend la place (le plus proche) ; REFUSED s'il serait trop près d'un
## autre village.
static func _crowd(d: IslandData, p: Vector2, radius: float) -> int:
	var nearest := REFUSED
	var best := INF
	for k in d.villages.size():
		var v := d.villages[k]
		if v.tier == HAMLET and not v.has("coast") and p.distance_to(v.pos) < best:
			best = p.distance_to(v.pos)
			nearest = k
	for k in d.villages.size():
		var v := d.villages[k]
		var gap: float = p.distance_to(v.pos)
		if k != nearest and (gap < radius + float(v.radius) + float(Catalog.SITE.village) \
				or (v.has("coast") and gap < float(Catalog.SITE.apart))):
			return REFUSED
	return nearest


## Les rivages possibles {pos, turn, score}, du plus franc au moins franc.
static func _sites(d: IslandData) -> Array[Dictionary]:
	var site: Dictionary = Catalog.SITE
	var out: Array[Dictionary] = []
	var count := int(2.0 * site.span / site.step) + 1
	var around := int(site.wide / site.step)
	for turn in 4:
		var sea := Vector2(0, 1).rotated(-turn * PI * 0.5)
		var side := Vector2(1, 0).rotated(-turn * PI * 0.5)
		var shores := PackedFloat32Array()
		for k in count:
			shores.append(_shore(d, sea, side * (k * site.step - site.span)))
		for k in range(around, count - around):
			var bend := 0.0
			for j in range(-around, around + 1):
				bend = maxf(bend, absf(shores[k + j] - shores[k]))
			if bend > site.bend or shores[k] <= INNER:
				continue
			var pos: Vector2 = (sea * (shores[k] - site.shore) + side * (k * site.step - site.span)).snapped(Vector2.ONE * CELL)
			var change := _change(d, pos, turn)
			if change < INF:
				out.append({"pos": pos, "turn": turn, "score": change + bend * float(site.bend_cost)})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.score < b.score)
	return out


## Distance du centre à la ligne d'eau, en venant du large le long d'un trait.
static func _shore(d: IslandData, sea: Vector2, start: Vector2) -> float:
	var r := HALF - CELL
	while r > INNER:
		var p := start + sea * r
		if absf(p.x) < HALF and absf(p.y) < HALF and d.heights[d.index_at(p.x, p.y)] > 0.0:
			break
		r -= CELL
	return r


## De combien le relief devrait changer ici, en moyenne ; INF si une rivière passe ou si le terrain sort de l'île.
## Les villages ont tous la grève de jeu.py : le premier plan juge le rivage pour les autres.
static func _change(d: IslandData, pos: Vector2, turn: int) -> float:
	var v := {"pos": pos, "turn": turn}
	var layout: Dictionary = Layouts.LAYOUTS.values()[0]
	var hop := int(Catalog.SITE.sample / CELL)
	var sum := 0.0
	var count := 0
	for iz in range(0, layout.grid.deep, hop):
		for ix in range(0, layout.grid.wide, hop):
			var local := _node(layout, ix, iz)
			if weight(local) <= 0.0:
				continue
			var at := to_world(v, local)
			if maxf(absf(at.x), absf(at.y)) > HALF - CELL:
				return INF
			var i := d.index_at(at.x, at.y)
			if d.river_dist[i] < float(Catalog.SITE.river):
				return INF
			sum += absf(d.heights[i] - layout.heights[iz * layout.grid.wide + ix] * 0.01)
			count += 1
	return sum / maxi(count, 1)


# --- Le terrain -----------------------------------------------------------------

static func _node(layout: Dictionary, ix: int, iz: int) -> Vector2:
	return Vector2(layout.grid.x0 + ix * CELL, layout.grid.z0 + iz * CELL)


## Part du plan dans le relief : 1 dans le village, 0 au-delà du fondu.
static func weight(local: Vector2) -> float:
	var core: Rect2 = Catalog.CORE
	var out := local.clamp(core.position, core.end).distance_to(local)
	return 1.0 - smoothstep(0.0, Catalog.FADE, out)


static func _inland(z: float) -> float:
	var line: Array[Vector2] = Catalog.INLAND
	for k in range(1, line.size()):
		if z < line[k].x:
			return lerpf(line[k - 1].y, line[k].y, clampf(inverse_lerp(line[k - 1].x, line[k].x, z), 0.0, 1.0))
	return line[-1].y


## Grave la grève du village. « lanes » : note aussi ses chemins.
static func _stamp(d: IslandData, v: Dictionary, lanes: bool) -> void:
	var layout: Dictionary = Layouts.LAYOUTS[v.coast]
	var wide: int = layout.grid.wide
	for iz in int(layout.grid.deep):
		for ix in wide:
			var local := _node(layout, ix, iz)
			var share := weight(local)
			var at := to_world(v, local)
			if share <= 0.0 or maxf(absf(at.x), absf(at.y)) > HALF:
				continue
			var i := d.index_at(at.x, at.y)
			share *= smoothstep(Catalog.BANK.x, Catalog.BANK.y, d.river_dist[i])
			d.heights[i] = lerpf(d.heights[i], layout.heights[iz * wide + ix] * 0.01, share)
			d.inland[i] = lerpf(d.inland[i], _inland(local.y), share)
			if lanes:
				d.road_dist[i] = minf(d.road_dist[i], layout.roads[iz * wide + ix] * 0.1)


## Après les routes de l'île, qui l'ont un peu labouré : le terrain du plan et ses propres chemins. Aucun lieu
## ne l'aplanira plus.
static func shape(gen: RefCounted) -> void:
	var d: IslandData = gen.d
	for v in d.villages:
		if not v.has("coast"):
			continue
		_stamp(d, v, true)
		v.y = d.height_at(v.pos.x, v.pos.y)
		for lane: Array in Layouts.LAYOUTS[v.coast].lanes:
			var road := PackedVector2Array()
			for p: Vector2 in lane:
				road.append(to_world(v, p))
			d.roads.append(road)
		for i in core_cells(v):
			gen._levels[i] = d.heights[i]


## Les points de la grille qui sont dans le village.
static func core_cells(v: Dictionary) -> PackedInt32Array:
	var out := PackedInt32Array()
	var core: Rect2 = Catalog.CORE
	for z in range(int(core.position.y), int(core.end.y) + 1, int(CELL)):
		for x in range(int(core.position.x) + 2, int(core.end.x), int(CELL)):
			var at := to_world(v, Vector2(x, z))
			if maxf(absf(at.x), absf(at.y)) <= HALF:
				out.append(roundi((at.y + HALF) / CELL) * N + roundi((at.x + HALF) / CELL))
	return out


# --- Le village -----------------------------------------------------------------

## Le puits, les maisons, les murs, les ouvrages et les arbres du village « index ».
static func build(gen: RefCounted, index: int) -> void:
	var d: IslandData = gen.d
	var v := d.villages[index]
	var spec: Dictionary = Catalog.VILLAGES[v.coast]
	var layout: Dictionary = Layouts.LAYOUTS[v.coast]
	var rot := rot_of(v)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "coast", index])
	gen._add_building("well", v.well, 0.0, Vector3(2.4, 2.4, 2.4), NAN, rng.randf())
	for line: Array in layout.homes:
		gen._add_building(line[0], to_world(v, Vector2(line[1], line[2])), rot + deg_to_rad(line[3]), line[4], NAN, rng.randf())
		d.buildings[-1].village = index
	for line: Array in layout.solids:
		gen._add_building(spec.solid, to_world(v, Vector2(line[0], line[1])), rot + deg_to_rad(line[2]), line[3], line[4], 0.5)
	for line: Array in spec.decks:
		var deck: Dictionary = Catalog.DECKS[line[0]]
		var y := float(deck.level) - float(deck.size.y) if deck.has("level") else NAN
		gen._add_building(line[0], to_world(v, Vector2(line[1], line[2])), rot + deg_to_rad(line[3]), deck.size, y, 0.5)
	for line: Array in layout.trees:
		var p := to_world(v, Vector2(line[1], line[2]))
		d.trees.append({"kind": line[0], "pos": Vector3(p.x, d.height_at(p.x, p.y) - 0.15, p.y),
				"rot": rot + deg_to_rad(line[3]), "scale": line[4]})


## Les habitants d'un village côtier, {} pour les autres.
static func folk(village: Dictionary) -> Dictionary:
	return Catalog.VILLAGES[village.coast].folk if village.has("coast") else {}
