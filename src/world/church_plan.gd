extends RefCounted
## Une église près de chaque ville, moyenne ou haute, avec son parvis devant la porte (+z), où se
## fait la résurrection. Placée tout à la fin, sans tirage du générateur : le reste de
## l'île ne change pas.

const CaveNet := preload("res://src/world/cave_net.gd")
const IslandData := preload("res://src/world/island_data.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")

const TIERS := [2, 3]                     ## niveaux de village qui ont leur église (choix d'Alexandre, 29 décembre 2026)
const SIZE := Vector3(8.0, 6.0, 12.0)
const PARVIS := 3.5                       ## du mur de la porte au milieu du parvis
const FROM := 12.0                        ## au-delà du rayon de la ville : de…
const TO := 90.0                          ## … à
const MOUTH_GAP := 60.0                   ## de l'entrée d'une grotte
const TURNS := 32                         ## directions essayées
const SLOPE := 0.35
const WAY_GAP := 9.0                      ## des routes et des rivières
const BUILDING_GAP := 11.0
const MOUNTAIN_GAP := 16.0                 ## de la montagne du dragon
const GATE_GAP := 26.0                    ## des portes de ville : le terrain aplani les creuserait
const PLANT_CLEAR := 11.0                 ## rayon sans arbre ni buisson


static func place(generator: RefCounted) -> void:
	var d: IslandData = generator.d
	var field := d.walk_field()
	for index in d.villages.size():
		var v: Dictionary = d.villages[index]
		if not v.tier in TIERS:
			continue
		_place_one(generator, d, field, index, v)


static func _place_one(generator: RefCounted, d: IslandData, field: PackedInt32Array, index: int,
		v: Dictionary) -> void:
	var first: int = posmod(hash([d.seed_value, "church", index]), TURNS)
	var dist: float = float(v.radius) + FROM
	while dist <= float(v.radius) + TO:
		for k in TURNS:
			var p: Vector2 = v.pos + Vector2.from_angle((first + k) * TAU / TURNS) * dist
			var rot := atan2(v.pos.x - p.x, v.pos.y - p.y) # la porte vers la ville
			var altar := p + Vector2(0.0, SIZE.z * 0.5 + PARVIS).rotated(-rot)
			if not _fits(d, p, altar, rot) or field[d.index_at(altar.x, altar.y)] < 0 \
					or not generator._level_site(p, SIZE + Vector3(0, 0, PARVIS * 2.0), rot):
				continue
			var y := d.height_at(p.x, p.y)
			d.buildings.append({"kind": "church", "pos": Vector3(p.x, y, p.y), "rot": rot,
					"size": SIZE, "tint": 0.5, "town": index, "work": TownCatalog.WORKS[v.tier]})
			d.churches.append({"pos": p, "y": y, "rot": rot, "altar": altar, "village": index})
			_clear_plants(d, p)
			return
		dist += 4.0


static func _fits(d: IslandData, p: Vector2, altar: Vector2, rot: float) -> bool:
	var reach := Vector2(SIZE.x, SIZE.z).length() * 0.5
	if p.length() < IslandData.CASTLE_HALF + 60.0 or DragonPlan.covers(d, p, reach + MOUNTAIN_GAP):
		return false
	for x: float in [-1.0, 0.0, 1.0]:
		for z: float in [-1.0, 0.0, 1.0]:
			var q := p + Vector2(x * (SIZE.x * 0.5 + 3.0), z * (SIZE.z * 0.5 + 5.0)).rotated(-rot)
			var i := d.index_at(q.x, q.y)
			if d.slope_at(q.x, q.y) > SLOPE or d.height_at(q.x, q.y) < 2.0 \
					or d.road_dist[i] < WAY_GAP - 4.0 or d.river_dist[i] < WAY_GAP or d.blocked[i] != 0:
				return false
	if d.road_dist[d.index_at(p.x, p.y)] < WAY_GAP:
		return false
	for b in d.buildings:
		var half := Vector2(b.size.x, b.size.z).length() * 0.5
		var at := Vector2(b.pos.x, b.pos.z)
		if at.distance_to(p) < half + reach + BUILDING_GAP - 6.0 or at.distance_to(altar) < half + 4.0:
			return false
		if b.kind.begins_with("gate_") and at.distance_to(p) < GATE_GAP:
			return false
	for list: Array in [d.lairs, d.caves]:
		for lair: Dictionary in list:
			if p.distance_to(lair.pos) < float(lair.radius) + 25.0:
				return false
	for cave: Dictionary in d.caves:
		for mouth: Dictionary in cave.net.mouths: # personne ne bâtit devant une entrée
			if p.distance_to(CaveNet.mouth_spot(cave, mouth)) < MOUTH_GAP:
				return false
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_to(p) < 30.0:
			return false
	return true


static func _clear_plants(d: IslandData, p: Vector2) -> void:
	var away := func(plant: Dictionary) -> bool:
		return Vector2(plant.pos.x, plant.pos.z).distance_to(p) >= PLANT_CLEAR
	d.trees = d.trees.filter(away)
	d.bushes = d.bushes.filter(away)
	d.grass = d.grass.filter(away)
	for tree in d.trees: # ceux du bord suivent le terrain aplani
		if Vector2(tree.pos.x, tree.pos.z).distance_to(p) < 30.0:
			tree.pos.y = d.height_at(tree.pos.x, tree.pos.z) - 0.15
