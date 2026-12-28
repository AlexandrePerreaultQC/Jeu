extends RefCounted
## Répartition du butin au début de la partie. Tout le hasard vient de sim.rng.

const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")


## Où se trouve chaque sorte de butin dans un village : part rangée dans les maisons. Le
## reste attend dehors, contre un mur ou près du puits, jamais au milieu de la rue. À 1.0,
## cette sorte ne traîne jamais dehors : les armes et les armures sont à leur place, dans les
## maisons. Seuls les vivres, les soins et les flèches peuvent attendre dehors.
const INDOORS := {"armor": 1.0, "shield": 1.0, "boots": 1.0, "weapon": 1.0, "supply": 0.35, "arrows": 0.35}
## Part visée des objets d'un village à prendre sans voler : quand le tirage tombe en dessous,
## les vivres et les flèches suivants attendent dehors, et ce qui reste dedans (armes,
## armures) va de préférence dans une maison abandonnée.
const FREE_SHARE := 0.55
const VACANT := 0.4           ## part des maisons abandonnées : s'y servir n'est pas un vol
const LEAN := [0.6, 1.3]      ## dehors : distance (m) au mur contre lequel l'objet est posé
const TREE_FOOT := [1.6, 3.4] ## près des départs : distance (m) au pied d'un arbre
## Le meilleur butin, dans la salle du trône (throne_hall.gd) : le long de ses murs, entre
## ces distances (m) au centre, comptées en carré.
const HALL_RING := [10.0, 16.0]


## Chances qu'un objet rangé dans une maison à étage attende en haut (s'il y a de la place),
## sans changer le compte du village. Les coffres de l'étage sont des meubles « above » de
## home_catalog.gd.
const UPSTAIRS_CHANCE := 0.75

## Rend walk_field(), long à calculer, pour qui en a besoin ensuite.
## sim : MatchSim (non préchargé ici pour éviter une boucle).
static func fill(sim: RefCounted) -> PackedInt32Array:
	var data: IslandData = sim.data
	var rng: RandomNumberGenerator = sim.rng
	var reach: PackedInt32Array = data.walk_field()
	var plenty := MatchSettings.factor(data.settings, "loot")
	var up_rng := RandomNumberGenerator.new() # à part : les autres tirages ne bougent pas
	up_rng.seed = sim.seed_for("butin-etage")
	for spawn in data.spawns:
		var centre := Vector2(spawn.x, spawn.z)
		var at := _by_tree(data, rng, reach, centre, 15.0, 40.0)
		_add(sim, -1, "weapon", at)
	for index in data.villages.size():
		var v := data.villages[index]
		var table: Dictionary = Rules.LOOT[v.tier]
		var rooms := _rooms(sim, index, reach)
		var left := rooms.duplicate()
		var free := false    ## au moins un objet à prendre sans voler
		var freed := 0       ## combien le sont déjà
		var count := maxi(roundi(int(table.count) * plenty), 1)
		for k in count:
			var kind := roll(rng)
			var last := k == count - 1 and not free
			if last:
				kind = "supply" # peut attendre dehors
			if rooms.is_empty() and float(INDOORS[kind]) >= 1.0:
				kind = "supply" # plus de place dedans : pas d'arme à la rue
			var short: bool = freed < FREE_SHARE * k and float(INDOORS[kind]) < 1.0
			if rooms.is_empty() or last or rng.randf() >= float(INDOORS[kind]) or short:
				free = true
				freed += 1
				_add(sim, v.tier, kind, _by_wall(sim, index, reach))
				continue
			# Une maison différente à chaque fois, tant qu'il en reste.
			if left.is_empty():
				left = rooms.duplicate()
			var pool := left
			if freed < FREE_SHARE * k:
				var empty := left.filter(func(r: Dictionary) -> bool: return r.home.vacant)
				if empty.is_empty(): # peu de maisons : on retourne dans une vide
					empty = rooms.filter(func(r: Dictionary) -> bool: return r.home.vacant)
				if not empty.is_empty():
					pool = empty
			var room: Dictionary = pool[rng.randi_range(0, pool.size() - 1)]
			left.erase(room)
			var spots: Array = room.spots
			var spot: Variant = spots.pop_at(rng.randi_range(0, spots.size() - 1))
			if spot is Vector2:
				spot = _go_up(up_rng, spots, spot)
			if spots.is_empty(): # pleine
				rooms.erase(room)
				left.erase(room)
			free = free or room.home.vacant
			freed += int(room.home.vacant)
			_add(sim, v.tier, kind, spot, -1 if room.home.vacant else index)
	# Salle du trône : fermée, donc hors de walk_field ; il suffit d'une case libre.
	for k in maxi(roundi(int(Rules.LOOT[4].count) * plenty), 1):
		var at := Vector2.ZERO
		for attempt in 200:
			var p := Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0)) * HALL_RING[1]
			if maxf(absf(p.x), absf(p.y)) >= HALL_RING[0] \
					and data.blocked[data.index_at(p.x, p.y)] != 1:
				at = p
				break
		_add(sim, 4, roll(rng), at)
	_fill_places(sim, reach)
	return reach


## L'objet monte à l'étage de la maison, s'il y reste un point libre : celui d'en bas est
## alors rendu à la maison.
static func _go_up(rng: RandomNumberGenerator, spots: Array, spot: Vector2) -> Variant:
	for up: Variant in spots:
		if up is Vector3:
			if rng.randf() >= UPSTAIRS_CHANCE:
				break
			spots.erase(up)
			spots.append(spot)
			return up
	return spot


## Butin des lieux isolés (PlaceCatalog) : « each » une fois chacun, « random » au hasard.
## Les premiers attendent dehors s'il y a une cour, les autres dedans. Jamais un vol.
static func _fill_places(sim: RefCounted, reach: PackedInt32Array) -> void:
	var data: IslandData = sim.data
	var rng: RandomNumberGenerator = sim.rng
	for place in data.places:
		var loot: Dictionary = PlaceCatalog.PLACES[place.kind].loot
		var items: Array = (loot.each as Array).duplicate()
		# Sans remise tant que la liste le permet : pas trois fois les mêmes flèches.
		var bag: Array = []
		for k in int(loot.random):
			if bag.is_empty():
				bag = (loot.items as Array).duplicate()
			items.append(bag.pop_at(rng.randi_range(0, bag.size() - 1)))
		var spots: Array[Vector2] = []
		var xf := Transform3D(Basis(Vector3.UP, place.rot), Vector3(place.pos.x, 0, place.pos.y))
		for local: Vector2 in loot.yard:
			var p: Vector3 = xf * Vector3(local.x, 0, local.y)
			var at := open_near(sim, reach, Vector2(p.x, p.z), spots)
			if at != Vector2.INF:
				spots.append(at)
		for home: Dictionary in sim.ground.homes.list:
			if home.index != place.building or sim.ground.homes.open_cell(data, home.outside, reach) < 0:
				continue
			var inside: Array = Array(home.plan.spots)
			while not inside.is_empty():
				var spot: Vector2 = inside.pop_at(rng.randi_range(0, inside.size() - 1))
				var p: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
				spots.append(Vector2(p.x, p.z))
		for k in mini(items.size(), spots.size()):
			var item: Array = items[k]
			var at := spots[k]
			sim.add_loot(item[0], item[1], item[2],
					Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y))


## Le point libre et atteignable à pied le plus proche de p, à l'écart de « taken » ;
## Vector2.INF si aucun à 8 m.
static func open_near(sim: RefCounted, reach: PackedInt32Array, p: Vector2,
		taken: Array[Vector2]) -> Vector2:
	var data: IslandData = sim.data
	for ring in 17:
		for k in 16:
			var q := p + Vector2.from_angle(k * TAU / 16.0) * ring * 0.5
			if reach[data.index_at(q.x, q.y)] >= 0 and sim.ground.is_free(q.x, q.y) \
					and sim.ground.homes.at(q.x, q.y).is_empty() \
					and taken.all(func(o: Vector2) -> bool: return o.distance_to(q) > 0.8):
				return q
	return Vector2.INF


## Maisons d'un village dont la porte est accessible à pied : {home, spots (points de butin)}.
## Décide aussi lesquelles sont abandonnées (`home.vacant`).
static func _rooms(sim: RefCounted, village: int, reach: PackedInt32Array) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for home: Dictionary in sim.ground.homes.list:
		if home.village != village or sim.ground.homes.open_cell(sim.data, home.outside, reach) < 0:
			continue
		var lived: bool = HomeCatalog.HOMES[sim.data.buildings[home.index].kind].get("lived", false)
		home.vacant = sim.rng.randf() < VACANT and not lived
		var points := []
		for spot: Vector2 in home.plan.spots:
			var p: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
			points.append(Vector2(p.x, p.z))
		for spot: Vector3 in DeckPlan.make(sim.data.buildings[home.index]).get("spots", []):
			points.append(home.xf * spot) # à l'étage
		found.append({"home": home, "spots": points})
	return found


## Dehors, contre un bâtiment du village : un mur sans porte ou le puits.
static func _by_wall(sim: RefCounted, village: int, reach: PackedInt32Array) -> Vector2:
	var data: IslandData = sim.data
	var rng: RandomNumberGenerator = sim.rng
	var v := data.villages[village]
	var near := data.buildings.filter(func(b: Dictionary) -> bool:
		if b.kind.begins_with("gate_"): # pas de butin dans le passage, à travers les battants
			return false
		return b.get("village", -1) == village or (b.kind == "well"
				and Vector2(b.pos.x, b.pos.z).distance_to(v.pos) < float(v.radius)))
	for attempt in 80:
		if near.is_empty():
			break
		var b: Dictionary = near[rng.randi_range(0, near.size() - 1)]
		var out := rng.randf_range(LEAN[0], LEAN[1])
		var along := rng.randf_range(-0.4, 0.4)
		var half := Vector2(b.size.x, b.size.z) * 0.5
		var local: Vector2
		if BuildingPlan.enterable(b.kind): # un mur extérieur sans la porte
			var faces: Array = BuildingPlan.make(b).faces.filter(func(f: Dictionary) -> bool:
					return f.lo == 0.0 and not f.door)
			var face: Dictionary = faces[rng.randi_range(0, faces.size() - 1)]
			var at: float = lerpf(face.from, face.to, along + 0.5)
			local = (Vector2(at, face.line) if face.side < 2 else Vector2(face.line, at)) \
					+ BuildingPlan.NORMALS[face.side] * out
		else:
			local = [Vector2(half.x + out, along * b.size.z), Vector2(-half.x - out, along * b.size.z),
					Vector2(along * b.size.x, -half.y - out)][rng.randi_range(0, 2)]
		var p: Vector3 = Transform3D(Basis(Vector3.UP, b.rot), b.pos) * Vector3(local.x, 0, local.y)
		if reach[data.index_at(p.x, p.z)] >= 0 and sim.ground.is_free(p.x, p.z) \
				and sim.ground.homes.at(p.x, p.z).is_empty() \
				and sim.ground.decks.holds(Vector3(p.x, data.height_at(p.x, p.z), p.z)) == "" \
				and Vector2(p.x, p.z).distance_to(v.pos) < float(v.radius):
			return Vector2(p.x, p.z)
	return _pick_ring(data, rng, reach, v.pos, 3.0, v.radius * 0.9)


## Au pied d'un arbre, entre near et far mètres du centre ; à défaut, n'importe où.
static func _by_tree(data: IslandData, rng: RandomNumberGenerator, reach: PackedInt32Array,
		centre: Vector2, near: float, far: float) -> Vector2:
	var trees := data.trees.filter(func(t: Dictionary) -> bool:
		return absf(Vector2(t.pos.x, t.pos.z).distance_to(centre) - (near + far) * 0.5) < (far - near) * 0.5)
	for attempt in 40:
		if trees.is_empty():
			break
		var tree: Dictionary = trees[rng.randi_range(0, trees.size() - 1)]
		var p := Vector2(tree.pos.x, tree.pos.z) + Vector2.from_angle(rng.randf() * TAU) \
				* rng.randf_range(TREE_FOOT[0], TREE_FOOT[1])
		var gap := p.distance_to(centre)
		if reach[data.index_at(p.x, p.y)] >= 0 and gap >= near and gap <= far and not _in_place(data, p):
			return p
	return _pick_ring(data, rng, reach, centre, near, far)


## Trop près d'un lieu : son butin ne se mêle pas à celui des départs.
static func _in_place(data: IslandData, p: Vector2) -> bool:
	return data.places.any(func(place: Dictionary) -> bool:
			return p.distance_to(place.pos) < float(PlaceCatalog.PLACES[place.kind].clear) + 2.0)


## Sorte de butin tirée selon ces chances.
static func roll(rng: RandomNumberGenerator, chances := Rules.LOOT_CHANCES) -> String:
	var r := rng.randf()
	var sum := 0.0
	for kind: String in chances:
		sum += chances[kind]
		if r < sum:
			return kind
	return "arrows"


## Sorte de soin tirée selon les poids de la zone.
static func _supply(rng: RandomNumberGenerator, weights: Dictionary) -> String:
	var total := 0.0
	for weight: float in weights.values():
		total += weight
	var r := rng.randf() * total
	for kind: String in weights:
		r -= weights[kind]
		if r < 0.0:
			return kind
	return weights.keys()[-1]


## Point d'une case atteignable à pied, entre near et far mètres du centre.
static func _pick_ring(data: IslandData, rng: RandomNumberGenerator, reach: PackedInt32Array,
		centre: Vector2, near: float, far: float) -> Vector2:
	for attempt in 300:
		var p := centre + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(near, far)
		var i := data.index_at(p.x, p.y)
		if reach[i] < 0:
			continue
		var at := data.cell_pos(i) + Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0))
		var d := at.distance_to(centre)
		if d >= near and d <= far:
			return at
	return data.cell_pos(data.index_at(centre.x, centre.y))


## at : Vector2 au sol, ou Vector3 pour un étage.
static func _add(sim: RefCounted, zone: int, kind: String, at: Variant, owner := -1) -> void:
	var item := item_for(sim.rng, zone, kind)
	var pos: Vector3 = at if at is Vector3 else Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	sim.add_loot(item[0], item[1], item[2], pos, owner)


## [sorte d'objet, objet, quantité ou niveau] d'un butin de cette zone (clés de Rules.LOOT).
static func item_for(rng: RandomNumberGenerator, zone: int, kind: String) -> Array:
	var table: Dictionary = Rules.LOOT[zone]
	var armors: Array = table.armor
	var shields: Array = table.shield
	var boots: Array = table.boots
	if (kind == "armor" and armors.is_empty()) or (kind == "shield" and shields.is_empty()) \
			or (kind == "boots" and boots.is_empty()):
		kind = "weapon"
	var item := ""
	var amount := 1
	if kind == "supply":
		kind = _supply(rng, table.supplies)
	match kind:
		"weapon":
			var weapons: Array = table.weapons
			item = weapons[rng.randi_range(0, weapons.size() - 1)]
			amount = Rules.WEAPON_ARROWS if float(Rules.WEAPONS.get(item, {}).get("speed", 0.0)) > 0.0 else 0
		"armor":
			amount = armors[rng.randi_range(0, armors.size() - 1)]
		"shield":
			amount = shields[rng.randi_range(0, shields.size() - 1)]
		"boots":
			amount = boots[rng.randi_range(0, boots.size() - 1)]
		"arrows":
			amount = Rules.ARROW_BUNDLE
	return [kind, item, amount]
