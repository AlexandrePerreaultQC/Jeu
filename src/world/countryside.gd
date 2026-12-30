extends RefCounted
## Pose les fermes et les bosquets de CountrysideCatalog, après tout le reste de l'île : rien
## de ce qui existe ne bouge, hors les arbres de leur emprise. Un hasard à part.
## Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/countryside_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const HomeFamilies := preload("res://src/world/home_families.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")

const CELL := IslandData.CELL
const SINK := 0.15   ## un tronc s'enfonce d'autant
const TRIES := 6000  ## essais par lieu
const PLACE_APART := 90.0 ## m entre le centre d'un lieu et celui d'une ferme ou d'un bosquet


## gen : le générateur (IslandGenerator), pour ses outils.
static func place(gen: RefCounted) -> void:
	var d: IslandData = gen.d
	d.groves.clear()
	d.details.clear()
	d.shores.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "campagne"])
	for k in int(PlaceCatalog.PLACES.farm.count):
		_farm(gen, rng)
	_by_the_sea(d)
	# À tour de rôle : une île à l'étroit a au moins un bosquet de chaque sorte.
	for k in 2:
		for kind: String in Catalog.GROVES:
			if k < int(Catalog.GROVES[kind].count):
				_grove(gen, rng, kind, Catalog.EASES if k == 0 else [1.0])


# --- Choisir une place --------------------------------------------------------

## Le disque est-il libre ? Rend {} sinon, ou {mean, spread} des altitudes. wild : les bâtiments hors des villages,
## (x, z, rayon à laisser libre), car il y en a plus de mille à relire à chaque examen.
static func _survey(d: IslandData, wild: PackedVector3Array, p: Vector2, radius: float, outer: float, road: float) -> Dictionary:
	if p.length() < radius + 130.0 or DragonPlan.covers(d, p, outer + 4.0):
		return {}
	for k in 9:
		var q := p if k == 8 else p + Vector2.from_angle(k * TAU / 8.0) * radius
		var i := d.index_at(q.x, q.y)
		if d.heights[i] < 2.0 or d.inland[i] < 0.09 or d.river_dist[i] < 6.0 or d.road_dist[i] < road \
				or d.blocked[i] == 1 or d.rock_cells.has(i):
			return {}
	for v in d.villages:
		if p.distance_to(v.pos) < float(v.radius) + outer + 4.0:
			return {}
	for place in d.places:
		if p.distance_to(place.pos) < maxf(float(PlaceCatalog.PLACES[place.kind].clear) + outer + 4.0, PLACE_APART):
			return {}
	for lairs: Array in [d.lairs, d.caves]:
		for lair: Dictionary in lairs:
			if p.distance_to(lair.pos) < float(lair.clear) + outer + 6.0:
				return {}
	for church in d.churches:
		if p.distance_to(church.pos) < outer + 20.0:
			return {}
	for grove in d.groves:
		if p.distance_to(grove.pos) < float(grove.radius) + radius + 40.0:
			return {}
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_to(p) < outer + 14.0:
			return {}
	for b in wild:
		if Vector2(b.x, b.y).distance_to(p) < outer + b.z:
			return {}
	var low := INF
	var high := -INF
	var sum := 0.0
	var count := 0
	var steps := int(outer / 8.0)
	for iz in range(-steps, steps + 1):
		for ix in range(-steps, steps + 1):
			var q := p + Vector2(ix, iz) * 8.0
			var gap := q.distance_to(p)
			if gap > outer:
				continue
			var i := d.index_at(q.x, q.y)
			if d.heights[i] < 2.0 or d.inland[i] < 0.09 or d.rock_cells.has(i) or d.blocked[i] == 1:
				return {}
			if gap <= radius and (d.river_dist[i] < 6.0 or d.road_dist[i] < road):
				return {}
			low = minf(low, d.heights[i])
			high = maxf(high, d.heights[i])
			sum += d.heights[i]
			count += 1
	return {"mean": sum / count, "spread": high - low}


static func _find(d: IslandData, rng: RandomNumberGenerator, zones: Array, radius: float, outer: float,
		road: float, relief: float) -> Dictionary:
	var wild := PackedVector3Array()
	for b in d.buildings:
		if not b.has("village"): # ceux-là sont écartés avec leur village
			wild.append(Vector3(b.pos.x, b.pos.z, Vector2(b.size.x, b.size.z).length() * 0.5 + 2.0))
	for attempt in TRIES:
		var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(radius + 130.0, PlaceCatalog.FARTHEST)
		var e := d.inland[d.index_at(p.x, p.y)]
		if e < zones[0] or e > zones[1]:
			continue
		var found := _survey(d, wild, p, radius, outer, road)
		if not found.is_empty() and found.spread <= relief:
			found.pos = p
			return found
	return {}


## Nivelle à l'altitude y jusqu'à « radius », puis en talus jusqu'à radius + skirt.
static func _flatten(gen: RefCounted, p: Vector2, radius: float, skirt: float, y: float) -> void:
	var d: IslandData = gen.d
	gen._for_cells(p, radius + skirt, func(i: int, dist: float) -> void:
		var w := 1.0 - smoothstep(radius, radius + skirt, dist)
		w *= smoothstep(4.0, 16.0, d.river_dist[i])
		d.heights[i] = lerpf(d.heights[i], y, w))


## Retire les arbres des sortes « kinds » et les buissons et herbes du disque ; ce qui reste
## tout autour se repose sur le sol.
static func _clear(d: IslandData, p: Vector2, radius: float, reach: float, kinds: Array) -> void:
	for plants: Array in [d.trees, d.bushes, d.grass]:
		var tree := is_same(plants, d.trees)
		var kept: Array[Dictionary] = []
		for plant: Dictionary in plants:
			var at := Vector2(plant.pos.x, plant.pos.z)
			var gap := at.distance_to(p)
			if gap < radius and (not tree or plant.kind in kinds):
				continue
			if gap < reach:
				plant.pos.y = d.height_at(at.x, at.y) - (SINK if tree else 0.0)
			kept.append(plant)
		plants.assign(kept)


static func _plant(d: IslandData, kind: String, p: Vector2, turn: float, size: float) -> void:
	d.trees.append({"kind": kind, "pos": Vector3(p.x, d.height_at(p.x, p.y) - SINK, p.y),
			"rot": turn, "scale": size})


# --- Fermes -------------------------------------------------------------------

static func _farm(gen: RefCounted, rng: RandomNumberGenerator) -> void:
	var d: IslandData = gen.d
	var farm: Dictionary = Catalog.FARM
	var radius: float = farm.radius
	var spec: Dictionary = PlaceCatalog.PLACES.farm
	var site := _find(d, rng, farm.zones, radius, radius + float(farm.skirt), float(spec.gap.road), farm.relief)
	if site.is_empty():
		return
	var p: Vector2 = site.pos
	_flatten(gen, p, radius, farm.skirt, maxf(site.mean, 2.8))
	_clear(d, p, radius + 2.0, radius + float(farm.skirt) + CELL, ["oak", "pine", "palm", "rock"])
	var before := d.places.size()
	gen._build_place("farm", spec, p, rng)
	if d.places.size() == before:
		return
	var turn: float = d.places[-1].rot
	var at := func(local: Vector2) -> Vector2: return p + local.rotated(-turn)
	for spot: Vector2 in Catalog.HAYSTACKS:
		_plant(d, "haystack", at.call(spot), rng.randf() * TAU, rng.randf_range(0.85, 1.15))
	for field: Array in Catalog.FIELDS:
		gen._add_building("field", at.call(field[0]), turn, Catalog.FIELD_SIZE)
		d.buildings[-1].crop = field[1]
	for z: float in Catalog.ORCHARD.rows:
		for x: float in Catalog.ORCHARD.columns:
			_plant(d, "apple", at.call(Vector2(x, z)), rng.randf() * TAU, rng.randf_range(0.9, 1.1))
	for line: Array in Catalog.FENCES:
		var points := PackedVector2Array()
		for local: Vector2 in line:
			points.append(at.call(local))
		d.details.append({"kind": "fence", "points": points})


## Aucune ferme ne touche la plage : les plus proches de la mer (Catalog.FARM.by_the_sea) sont bâties comme au rivage.
static func _by_the_sea(d: IslandData) -> void:
	var farms := d.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm")
	farms.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			return d.inland[d.index_at(a.pos.x, a.pos.y)] < d.inland[d.index_at(b.pos.x, b.pos.y)])
	for farm: Dictionary in farms.slice(0, int(Catalog.FARM.by_the_sea)):
		d.shores.append(Vector3(farm.pos.x, farm.pos.y, Catalog.FARM.radius))
		for k in PlaceCatalog.PLACES.farm.buildings.size():
			var b := d.buildings[farm.building + k]
			b.look = HomeFamilies.look_outside(d, b.kind, b.pos.x, b.pos.z)


# --- Bosquets -----------------------------------------------------------------

## eases : par combien multiplier le dénivelé toléré, d'essai en essai, tant qu'aucune place ne convient.
static func _grove(gen: RefCounted, rng: RandomNumberGenerator, kind: String, eases: Array) -> void:
	var d: IslandData = gen.d
	var spec: Dictionary = Catalog.GROVES[kind]
	var radius: float = spec.radius
	var skirt: float = 20.0 if spec.flatten else 0.0
	var site := {}
	for slack: float in eases:
		if site.is_empty():
			site = _find(d, rng, spec.zones, radius, radius + skirt, spec.road, float(spec.relief) * slack)
	if site.is_empty():
		return
	var p: Vector2 = site.pos
	var y: float = maxf(site.mean, 3.0)
	if spec.flatten:
		_flatten(gen, p, radius, skirt, y)
	_clear(d, p, radius, radius + skirt + CELL, spec.clears)
	var grove := {"kind": kind, "pos": p, "radius": radius, "y": y}
	d.groves.append(grove)
	match kind:
		"swamp": _dig_pools(gen, rng, grove)
		"stones": _raise_circle(d, rng, grove)
	for group: Dictionary in Catalog.PLANTS[kind]:
		_sow(d, rng, grove, group)


static func _sow(d: IslandData, rng: RandomNumberGenerator, grove: Dictionary, group: Dictionary) -> void:
	var gap: float = group.gap
	var radius: float = grove.radius
	var steps := int(radius / gap)
	# Les seuls troncs qui peuvent gêner, pour ne pas relire toute l'île à chaque essai.
	var near := d.trees.filter(func(t: Dictionary) -> bool:
			return Vector2(t.pos.x, t.pos.z).distance_to(grove.pos) < radius + gap + 6.0)
	for iz in range(-steps, steps + 1):
		for ix in range(-steps, steps + 1):
			var p: Vector2 = grove.pos + Vector2(ix + rng.randf_range(-0.28, 0.28),
					iz + rng.randf_range(-0.28, 0.28)) * gap
			var roll := rng.randf()
			var kind: String = group.kinds[rng.randi() % group.kinds.size()]
			var turn := rng.randf() * TAU
			var size := rng.randf_range(group.scale[0], group.scale[1])
			var share: float = p.distance_to(grove.pos) / radius
			if roll > float(group.chance) or share < group.from or share > group.to:
				continue
			var i := d.index_at(p.x, p.y)
			var room: float = IslandData.trunk_radius(kind) * size + 2.0
			if d.road_dist[i] < 4.0 + room or d.river_dist[i] < 4.0 or d.blocked[i] != 0 \
					or d.heights[i] < 1.8 or d.slope_at(p.x, p.y) > 0.75:
				continue
			# Jamais deux troncs qui se touchent : on passe toujours entre eux.
			if near.any(func(t: Dictionary) -> bool:
					return Vector2(t.pos.x, t.pos.z).distance_to(p) < room + IslandData.trunk_radius(t.kind) * t.scale):
				continue
			_plant(d, kind, p, turn, size)
			near.append(d.trees[-1])


static func _dig_pools(gen: RefCounted, rng: RandomNumberGenerator, grove: Dictionary) -> void:
	var d: IslandData = gen.d
	var swamp: Dictionary = Catalog.SWAMP
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi()
	noise.frequency = 1.0 / float(swamp.period)
	var centre: Vector2 = grove.pos
	var reach: float = grove.radius * float(swamp.reach)
	var floor_y: float = grove.y
	gen._for_cells(centre, reach, func(i: int, _dist: float) -> void:
		var at := d.cell_pos(i)
		if d.river_dist[i] >= 16.0 and noise.get_noise_2d(at.x, at.y) > float(swamp.threshold):
			d.heights[i] = floor_y - float(swamp.depth))
	grove.water = floor_y - float(swamp.surface)
	# La passerelle : des planches en arc, posées sur le sol ou à fleur d'eau.
	var planks: Dictionary = swamp.planks
	var start := rng.randf() * TAU
	var count := int(float(planks.arc) * float(planks.radius) / float(planks.step))
	for k in count:
		var angle: float = start + k * float(planks.step) / float(planks.radius)
		var q := centre + Vector2.from_angle(angle) * (float(planks.radius) + sin(k * 0.5) * 1.6)
		d.details.append({"kind": "plank", "rot": -angle + rng.randf_range(-0.12, 0.12),
				"pos": Vector3(q.x, maxf(d.height_at(q.x, q.y), grove.water) + 0.03, q.y)})
	for k in int(swamp.tufts):
		var q := centre + Vector2.from_angle(rng.randf() * TAU) * (sqrt(rng.randf()) * reach)
		var size := rng.randf_range(0.8, 1.15)
		var turn := rng.randf() * TAU
		if d.height_at(q.x, q.y) > grove.water:
			d.grass.append({"pos": Vector3(q.x, d.height_at(q.x, q.y), q.y), "rot": turn, "scale": size})


static func _raise_circle(d: IslandData, rng: RandomNumberGenerator, grove: Dictionary) -> void:
	var circle: Dictionary = Catalog.CIRCLE
	var centre: Vector2 = grove.pos
	_plant(d, "crystal", centre, rng.randf() * TAU, circle.crystal_scale)
	for k in int(circle.stones):
		var angle := k * TAU / int(circle.stones)
		_plant(d, "standing_stone", centre + Vector2.from_angle(angle) * float(circle.ring),
				-angle + PI * 0.5, 0.85 + 0.3 * fposmod(k * 0.618, 1.0))
