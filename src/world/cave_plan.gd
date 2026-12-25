extends RefCounted
## Bâtit les grottes (cave_catalog.gd) après les repaires, avec leur propre hasard : elles
## ne déplacent rien de ce qui est déjà là. La montagne vient de massif.gd, comme celle du
## troll. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")
const LairPlan := preload("res://src/world/lair_plan.gd")
const Massif := preload("res://src/world/massif.gd")


static func place(d: IslandData) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "caves"])
	var walk := d.walk_field() # d'avant les grottes, qui se tiennent loin les unes des autres
	for kind: String in Catalog.CAVES:
		var spec: Dictionary = Catalog.CAVES[kind]
		for k in int(spec.count):
			var site := _find(d, rng, spec, spec.zones[k % spec.zones.size()], walk)
			if site.is_empty():
				continue
			var at: Vector2 = site.pos
			Massif.plant(d, rng, spec.massif, at, Vector2.from_angle(site.turn))
			var cave := {"kind": kind, "spec": spec, "pos": at, "y": d.height_at(at.x, at.y),
					"radius": float(spec.radius), "clear": LairPlan.outer_radius(spec),
					"rot": site.turn, "tier": d.zone_tier(at.x, at.y)}
			d.caves.append(cave)
			Massif.register(d, cave)
			LairPlan.build(d, rng, spec, at, site.turn)


## Choisit une place et y lève la montagne ; {} faute de place. Une place dont la gorge serait
## trop raide est rendue telle quelle, et on essaie la suivante.
static func _find(d: IslandData, rng: RandomNumberGenerator, spec: Dictionary, zone: Array,
		walk: PackedInt32Array) -> Dictionary:
	var massif: Dictionary = spec.massif
	var sites: Array[Dictionary] = []
	for attempt in Catalog.CANDIDATES:
		var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(Catalog.CENTRE[0], Catalog.CENTRE[1])
		if not LairPlan.fits(d, p, float(massif.foot), zone, Catalog.GAP) \
				or not Massif.clear_of_ways(d, p, massif):
			continue
		var site := Massif.survey_flank(d, p, massif, walk)
		if site.is_empty() or not open_around(d, p, massif, walk):
			continue
		sites.append(site)
		if sites.size() >= Catalog.KEEP:
			break
	sites.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.score < b.score)
	for site in sites:
		var heights := d.heights.duplicate()
		var blocked := d.blocked.duplicate()
		Massif.shape(d, rng, massif, site.pos, site.y, site.turn)
		if Massif.gorge_open(d, massif, site.pos, site.turn):
			return site
		d.heights = heights
		d.blocked = blocked
	return {}


## La montagne ne coupe aucun passage : ce qui se rejoignait à pied à son pied se rejoint
## encore en la contournant, sans trop s'éloigner (Catalog.AROUND).
static func open_around(d: IslandData, p: Vector2, massif: Dictionary, walk: PackedInt32Array) -> bool:
	var near: float = massif.foot
	var reach := near + Catalog.AROUND
	var span := ceili(reach / IslandData.CELL)
	var centre := d.index_at(p.x, p.y)
	var free := {}
	var rim: Array[int] = [] # les cases au pied même
	for iz in range(-span, span + 1):
		for ix in range(-span, span + 1):
			var r := Vector2(ix, iz).length() * IslandData.CELL
			if r <= near or r > reach:
				continue
			var i := centre + iz * IslandData.N + ix
			if walk[i] >= 0:
				free[i] = true
				if r < near + IslandData.CELL * 1.5:
					rim.append(i)
	if rim.is_empty():
		return false
	var queue: Array[int] = [rim[0]]
	free.erase(rim[0])
	while not queue.is_empty():
		var c: int = queue.pop_back()
		for step: int in IslandData.STEPS:
			if free.erase(c + step):
				queue.append(c + step)
	var lost := 0
	for i in rim:
		lost += int(free.has(i))
	return lost <= Catalog.LOST_MAX
