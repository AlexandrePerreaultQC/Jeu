extends RefCounted
## Bâtit les repaires (lair_catalog.gd) une fois tout le reste de l'île fait, avec leur
## propre hasard : rien d'autre n'est déplacé. Un repaire retire seulement la végétation
## de sa clairière et aplanit un coin de terrain à l'écart de tout. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/lair_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Massif := preload("res://src/world/massif.gd")
const Surroundings := preload("res://src/world/lair_surroundings.gd")
const Versions := preload("res://src/world/boss_versions.gd")

const Themes := preload("res://src/world/lair_themes.gd")
const CaveMesh := preload("res://src/world/cave_mesh.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const HALF := IslandData.HALF


static func place(d: IslandData) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "lairs"])
	for kind: String in Catalog.LAIRS:
		var spec: Dictionary = Catalog.LAIRS[kind]
		if spec.has("massif"):
			_place_cave(d, rng, kind, spec)
			continue
		var at := _find(d, rng, spec)
		# Île réduite : faute de place, un terrain plus accidenté plutôt qu'un boss en moins.
		for more: float in [1.6, 2.5]:
			if at == Vector2.INF and int(d.settings.map_size) < 100:
				at = _find(d, rng, spec, more)
		if at == Vector2.INF:
			continue
		var y := d.height_at(at.x, at.y)
		var reach := outer_radius(spec)
		_flatten(d, at, y, reach + 2.0)
		_settle(d, at, reach + 3.0)
		var turn := rng.randf() * TAU
		d.lairs.append({"kind": kind, "spec": spec, "boss": Versions.pick(d.seed_value, kind, spec.bosses),
				"pos": at, "y": d.height_at(at.x, at.y), "radius": float(spec.radius), "clear": reach, "rot": turn})
		build(d, rng, d.lairs[-1])


## Les abords de chaque repaire : après les grottes (island_generator.gd), pour qu'ils ne
## déplacent rien, et avec leur propre hasard.
static func surround(d: IslandData) -> void:
	for lair: Dictionary in d.lairs:
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([d.seed_value, "around", lair.kind])
		Surroundings.thin(d, lair, rng)
		Surroundings.scatter(d, lair, rng)


## Un repaire creusé : la montagne d'abord, puis les parois et les abris de la salle.
static func _place_cave(d: IslandData, rng: RandomNumberGenerator, kind: String, spec: Dictionary) -> void:
	var site := _find_massif(d, rng, spec)
	if site.is_empty():
		return
	var at: Vector2 = site.pos
	var turn: float = site.turn
	Massif.raise(d, rng, spec.massif, at, site.y, turn)
	d.lairs.append({"kind": kind, "spec": spec, "boss": Versions.pick(d.seed_value, kind, spec.bosses),
			"pos": at, "y": d.height_at(at.x, at.y), "radius": float(spec.radius), "clear": outer_radius(spec), "rot": turn})
	Massif.register(d, d.lairs[-1])
	build(d, rng, d.lairs[-1])


static func _find_massif(d: IslandData, rng: RandomNumberGenerator, spec: Dictionary) -> Dictionary:
	var massif: Dictionary = spec.massif
	var best := {}
	var best_score := INF
	var walk := d.walk_field() # avant la montagne : la salle et l'entrée doivent s'y rejoindre
	# Faute de place, on accepte un terrain plus accidenté, puis une bande plus large.
	for more: Array in [[1.0, 0.0], [1.6, 0.0], [2.5, 0.0], [2.5, 0.15]]:
		var zone := [float(spec.zone[0]) - float(more[1]), float(spec.zone[1]) + float(more[1])]
		var found := 0
		for attempt in Catalog.CANDIDATES:
			var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(Catalog.CENTRE[0], Catalog.CENTRE[1])
			if not fits(d, p, float(massif.foot), zone) or not Massif.clear_of_ways(d, p, massif):
				continue
			var site := Massif.survey(d, p, massif, walk)
			if site.is_empty() or site.relief > float(massif.max_relief) * float(more[0]):
				continue
			found += 1
			if site.score < best_score:
				best_score = site.score
				best = site
			if found >= Catalog.KEEP:
				break
		if not best.is_empty():
			break
	return best


## Rayon de tout le repaire, massif compris.
static func outer_radius(spec: Dictionary) -> float:
	if spec.has("massif"):
		return spec.massif.foot
	var r: float = spec.radius + spec.ring.size.z * 0.5
	if not spec.outer.is_empty():
		r = spec.radius + spec.outer[2] + spec.outer[3].z * 0.5
	return r


static func build(d: IslandData, rng: RandomNumberGenerator, lair: Dictionary) -> void:
	var spec: Dictionary = lair.spec
	var at: Vector2 = lair.pos
	var turn: float = lair.rot
	var first := d.buildings.size()
	_raise(d, rng, spec, at, turn)
	for i in range(first, d.buildings.size()):
		d.buildings[i].theme = spec.theme
	# Les ouvrages de sa scène et ses feux.
	for piece: Array in Themes.scene(lair):
		d.buildings.append_array(Themes.solids(piece[0], piece[1]))
	for fire in CaveMesh.fires(d, lair):
		d.buildings.append_array(Themes.solids(Themes.fire(lair), Transform3D(Basis.IDENTITY, fire)))


## L'enceinte, les abris et les blocs du dehors.
static func _raise(d: IslandData, rng: RandomNumberGenerator, spec: Dictionary, at: Vector2, turn: float) -> void:
	# Dans une caverne, tout pose au sol de la salle : la grille du relief mord sur la paroi.
	var level := d.height_at(at.x, at.y) if spec.has("massif") else NAN
	var ring: Dictionary = spec.ring
	var count: int = ring.count
	var ragged: Dictionary = ring.get("ragged", {})
	var loose := RandomNumberGenerator.new()
	loose.seed = hash([d.seed_value, "ring", ring.kind])
	for k in count:
		if k in ring.gaps:
			continue
		var a := turn + k * TAU / count
		var far := float(spec.radius)
		var rot := PI * 0.5 - a
		var size: Vector3 = ring.size
		if not ragged.is_empty():
			if loose.randf() < float(ragged.missing):
				rng.randf() # le tirage de sa teinte : les repaires suivants gardent leur place
				continue
			a += loose.randf_range(-1.0, 1.0) * float(ragged.shift) * TAU / count
			far += loose.randf_range(-float(ragged["in"]), float(ragged.out))
			rot = PI * 0.5 - a + loose.randf_range(-0.5, 0.5)
			size.y *= loose.randf_range(ragged.scale[0], ragged.scale[1])
			size.x *= loose.randf_range(0.7, 1.1)
		var spot := at + Vector2.from_angle(a) * far
		_add(d, rng, ring.kind, spot, rot, size, Surroundings.footing(d, spot, size)
				if not ragged.is_empty() and is_nan(level) else level)
	for line: Array in spec.cover:
		var a := turn + deg_to_rad(line[2])
		_add(d, rng, line[0], at + Vector2.from_angle(a) * float(line[1]), PI * 0.5 - a, line[3], level)
	if spec.outer.is_empty():
		return
	for k in int(spec.outer[1]):
		var a := turn + (k + 0.5) * TAU / int(spec.outer[1])
		# Pas de bloc devant une entrée.
		var index := posmod(roundi((a - turn) / TAU * count), count)
		if index in ring.gaps or posmod(index + 1, count) in ring.gaps or posmod(index - 1, count) in ring.gaps:
			continue
		var size: Vector3 = spec.outer[3]
		size.y *= rng.randf_range(0.7, 1.15)
		_add(d, rng, spec.outer[0], at + Vector2.from_angle(a) * (float(spec.radius) + float(spec.outer[2])),
				PI * 0.5 - a, size)


static func _add(d: IslandData, rng: RandomNumberGenerator, kind: String, p: Vector2, rot: float,
		size: Vector3, y := NAN) -> void:
	assert(PlaceCatalog.PROPS.has(kind))
	d.buildings.append({"kind": kind, "rot": rot, "size": size, "tint": rng.randf(), "lair": true,
			"pos": Vector3(p.x, d.height_at(p.x, p.y) if is_nan(y) else y, p.y)})


static func _find(d: IslandData, rng: RandomNumberGenerator, spec: Dictionary,
		rough := 1.0) -> Vector2:
	var reach := outer_radius(spec)
	var best := Vector2.INF
	var best_relief := Catalog.MAX_RELIEF * rough
	var found := 0
	for attempt in Catalog.CANDIDATES:
		var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(Catalog.CENTRE[0], Catalog.CENTRE[1])
		if not fits(d, p, reach, spec.zone):
			continue
		var low := INF
		var high := -INF
		for ring: float in [0.0, 0.35, 0.7, 1.0]:
			for s in 12:
				var q := p + Vector2.from_angle(s * TAU / 12.0) * (reach + 4.0) * ring
				var h := d.height_at(q.x, q.y)
				low = minf(low, h)
				high = maxf(high, h)
		if low < 2.0:
			continue
		found += 1
		if high - low < best_relief:
			best_relief = high - low
			best = p
		if found >= Catalog.KEEP and best != Vector2.INF:
			break
	return best


## « gap » : distances minimales au reste, comme Catalog.GAP.
static func fits(d: IslandData, p: Vector2, reach: float, zone: Array, gap: Dictionary = Catalog.GAP) -> bool:
	var i := d.index_at(p.x, p.y)
	var around := reach + Catalog.BLEND
	if d.inland[i] < zone[0] or d.inland[i] > zone[1] or p.length() < float(gap.castle) + reach:
		return false
	# Routes et rivières : à la distance du bord, et le raccord du terrain ne les touche pas.
	for ring: float in [0.0, 0.6, 1.0]:
		for s in 12:
			var q := p + Vector2.from_angle(s * TAU / 12.0) * around * ring
			var k := d.index_at(q.x, q.y)
			if d.road_dist[k] < float(gap.road) or d.river_dist[k] < float(gap.river):
				return false
	for v in d.villages:
		if p.distance_to(v.pos) < float(v.radius) + float(gap.village) + reach:
			return false
	for other in d.places:
		if p.distance_to(other.pos) < float(gap.place) + reach:
			return false
	for other in d.lairs + d.caves:
		if p.distance_to(other.pos) < float(gap.lair):
			return false
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_to(p) < float(gap.spawn) + reach:
			return false
	for b in d.buildings:
		if Vector2(b.pos.x, b.pos.z).distance_squared_to(p) < pow(around + 12.0, 2.0):
			return false
	return true


static func _flatten(d: IslandData, p: Vector2, y: float, flat: float) -> void:
	var reach := flat + Catalog.BLEND
	for iz in range(maxi(ceili((p.y - reach + HALF) / CELL), 0), mini(floori((p.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((p.x - reach + HALF) / CELL), 0), mini(floori((p.x + reach + HALF) / CELL), N - 1) + 1):
			var dist := Vector2(ix * CELL - HALF, iz * CELL - HALF).distance_to(p)
			if dist <= reach:
				var i := iz * N + ix
				d.heights[i] = lerpf(y, d.heights[i], smoothstep(flat, reach, dist))


## Repose sur le sol la végétation que l'aplanissement a déplacée.
static func _settle(d: IslandData, p: Vector2, radius: float) -> void:
	var lists: Array = [d.trees, d.bushes, d.grass]
	for k in lists.size():
		for item: Dictionary in lists[k]:
			var at := Vector2(item.pos.x, item.pos.z)
			if at.distance_to(p) < radius + Catalog.BLEND:
				item.pos.y = d.height_at(at.x, at.y) - (0.15 if k == 0 else 0.0)
