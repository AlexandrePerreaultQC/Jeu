extends RefCounted
## Coffres des maisons, des chalets et des scieries : où ils sont, ce qu'ils contiennent,
## qui peut les ouvrir. Tout se règle ici. Un coffre est un meuble « chest » du plan d'une
## maison (home_catalog.gd) : ajouter ce meuble suffit à obtenir un coffre qui s'ouvre.
## Il ne s'ouvre qu'une fois ; son contenu tombe alors au sol et se ramasse comme le reste.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")

const REACH := 2.0          ## distance horizontale où l'on peut ouvrir
const SAME_FLOOR := 1.0    ## écart de hauteur au plancher accepté
const EYE := 1.0            ## hauteur d'où part la main : un mur entre les deux empêche
const STAND := 0.6          ## devant le coffre, là où l'on se tient pour l'ouvrir
## Par niveau de village : chances d'y trouver 1, 2 ou 3 objets.
const COUNTS := {1: [0.95, 0.05, 0.0], 2: [0.85, 0.13, 0.02], 3: [0.65, 0.25, 0.1]}
## Chances de chaque sorte d'objet ; l'objet lui-même vient des listes de Rules.LOOT.
const CHANCES := {"supply": 0.38, "arrows": 0.23, "weapon": 0.19, "armor": 0.08, "shield": 0.06,
		"boots": 0.06}
const CORE_GAP := 2.2       ## les objets tombent à cette distance au moins du dehors
const SPREAD := 0.55        ## écart entre les objets tombés

## Un par meuble, dans l'ordre des maisons : {id (indice), home (indice dans Homes.list),
## pos (dessus du coffre), stand: Vector2, village (à qui est le contenu, -1 : personne),
## open, items: [sorte, objet, quantité]}
var list: Array[Dictionary] = []

var _by_home := {}          ## indice de maison -> Array de ses coffres
var _beach: Array[Dictionary] = [] ## dehors (home : -1) : posés au débarquement, cachés dans les grottes


## Les coffres d'une île, sans contenu. L'affichage les numérote de la même façon.
static func sites(homes: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for home: Dictionary in homes:
		# Rez-de-chaussée puis étage : l'affichage les numérote dans le même ordre.
		for item: Dictionary in home.plan.furniture + home.plan.above:
			if item.kind != "chest":
				continue
			var box: AABB = item.box
			var front: Vector3 = item.front
			var c := box.get_center()
			var deep := box.size.z if front.x == 0.0 else box.size.x
			var top: Vector3 = home.xf * Vector3(c.x, box.end.y + 0.1, c.z)
			var stand: Vector3 = home.xf * (c + front * (deep * 0.5 + STAND))
			var floor_y: float = home.floor_y + box.position.y - BuildingPlan.FLOOR
			out.append({"id": out.size(), "home": home.id, "pos": top, "floor": floor_y,
					"upstairs": box.position.y > BuildingPlan.FLOOR + SAME_FLOOR,
					"stand": Vector2(stand.x, stand.z), "village": -1, "open": false, "items": []})
	return out


## Remplit les coffres. À appeler après le butin au sol : les maisons abandonnées sont alors
## connues. sim : MatchSim.
func setup(sim: RefCounted) -> void:
	list = sites(sim.ground.homes.list)
	_by_home.clear()
	_beach.clear()
	var places := {}        ## indice du bâtiment principal -> sorte de lieu
	for place in sim.data.places:
		places[place.building] = place.kind
	var up_rng := RandomNumberGenerator.new() # à part : les autres tirages ne bougent pas
	up_rng.seed = sim.seed_for("coffres-etage")
	var farm_rng := RandomNumberGenerator.new() # de même pour les lieux « own_draw »
	farm_rng.seed = sim.seed_for("coffres-a-part")
	for chest in list:
		var home: Dictionary = sim.ground.homes.list[chest.home]
		if not _by_home.has(chest.home):
			_by_home[chest.home] = []
		_by_home[chest.home].append(chest)
		if home.village >= 0:
			chest.village = -1 if home.vacant else home.village
			chest.items = _village_items(up_rng if chest.upstairs else sim.rng,
					sim.data.villages[home.village].tier)
		elif places.has(home.index):
			var loot: Dictionary = PlaceCatalog.PLACES[places[home.index]].loot
			if loot.has("chest_sector"):
				chest.items = _sector_items(sim, Vector2(home.xf.origin.x, home.xf.origin.z), loot)
			else:
				chest.items = _place_items(farm_rng if loot.get("own_draw", false) else sim.rng, loot)


## Un coffre posé sur la plage, à côté d'un départ, à l'intérieur des terres.
## owner : le seul à pouvoir l'ouvrir (0 : à tout le monde). Chacun le voit : un coffre
## caché dirait qui est un joueur.
func add_beach(sim: RefCounted, spawn: Vector3, items: Array, owner := 0) -> void:
	var here := Vector2(spawn.x, spawn.z)
	var inland := -here.normalized()
	var at := here + inland * LandingRules.CHEST_AWAY
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2]:
		var p := here + inland.rotated(turn) * LandingRules.CHEST_AWAY
		if sim.ground.is_free(p.x, p.y) and sim.data.height_at(p.x, p.y) > 0.2:
			at = p
			break
	add_outdoor(sim, at, at.move_toward(here, STAND), items.duplicate(true), owner)


## Un coffre hors des maisons (plage, fond d'une grotte), ouvert du côté de « stand ».
func add_outdoor(sim: RefCounted, at: Vector2, stand: Vector2, items: Array,
		owner := 0) -> void:
	var y: float = sim.ground.ground_y(at.x, at.y)
	var chest := {"id": list.size(), "home": -1, "yaw": (stand - at).angle_to(Vector2(0, 1)),
			"pos": Vector3(at.x, y + LandingRules.CHEST_HEIGHT, at.y),
			"floor": sim.ground.ground_y(stand.x, stand.y), "upstairs": false, "stand": stand,
			"village": -1, "open": false, "items": items, "owner": owner}
	list.append(chest)
	_beach.append(chest)


## Les coffres du dehors autour d'un point : les joueurs ne les connaissent que par là.
func beach_near(pos: Vector3, radius: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for chest in _beach:
		if Vector2(chest.pos.x - pos.x, chest.pos.z - pos.z).length() <= radius:
			out.append({"id": chest.id, "pos": chest.pos, "yaw": chest.yaw, "open": chest.open})
	return out


static func _village_items(rng: RandomNumberGenerator, tier: int) -> Array:
	var count := 1
	var r := rng.randf()
	var sum := 0.0
	for k in COUNTS[tier].size():
		sum += COUNTS[tier][k]
		if r < sum:
			count = k + 1
			break
	var out := []
	for k in count:
		out.append(LootTable.item_for(rng, tier, LootTable.roll(rng, CHANCES)))
	return out


## Comme dans les villages du secteur, `chest_sector` niveaux au-dessus.
static func _sector_items(sim: RefCounted, at: Vector2, loot: Dictionary) -> Array:
	var tier := clampi(sim.data.zone_tier(at.x, at.y) + int(loot.chest_sector), 1, 3)
	var out := []
	for k in sim.rng.randi_range(loot.chest[0], loot.chest[1]):
		out.append(LootTable.item_for(sim.rng, tier, LootTable.roll(sim.rng, CHANCES)))
	return out


static func _place_items(rng: RandomNumberGenerator, loot: Dictionary) -> Array:
	var out := []
	var items: Array = loot.get("chest_items", loot.items)
	for k in rng.randi_range(loot.chest[0], loot.chest[1]):
		out.append(items[rng.randi_range(0, items.size() - 1)])
	return out


## Le coffre fermé que ce combattant peut ouvrir d'ici ({} s'il n'y en a pas) : dans la
## même pièce, à portée, à la même hauteur et sans mur entre les deux.
func available(sim: RefCounted, f: Fighter) -> Dictionary:
	if not f.alive or f.mount != null:
		return {}
	var home: Dictionary = sim.ground.homes.at(f.pos.x, f.pos.z)
	var found := {}
	var best := REACH
	for chest: Dictionary in (_beach if home.is_empty() else _by_home.get(home.id, []) + _beach):
		var at: Vector3 = chest.pos
		var gap := Vector2(at.x - f.pos.x, at.z - f.pos.z).length()
		if not chest.open and chest.get("owner", 0) in [0, f.id] and gap <= best and absf(f.pos.y - chest.floor) <= SAME_FLOOR \
				and sim.ground.line_clear(f.pos + Vector3.UP * EYE, at):
			best = gap
			found = chest
	return found


## Le coffre que la touche de ramassage ouvre d'ici. Si l'objet le plus proche est libre, il
## passe avant le coffre d'autrui : on ne vole pas sans l'avoir voulu. Sauf une arme quand
## les deux mains sont prises : l'échange se répéterait sans fin.
func first(sim: RefCounted, f: Fighter) -> Dictionary:
	var chest := available(sim, f)
	if chest.is_empty() or chest.village < 0:
		return chest
	var item: Dictionary = Rules.nearest_pickup(f.pos, sim.loot_near(f.pos, Rules.PICKUP_RANGE),
			f.armor, f.supplies, f.arrows, f.shield, f.boots)
	if item.is_empty() or item.owner >= 0 or (item.kind == "weapon" and not "" in f.weapons):
		return chest
	return {}


## Ouvre ce coffre, s'il est à portée. Chez des habitants, c'est un vol.
func open(sim: RefCounted, f: Fighter, id: int) -> bool:
	var chest := available(sim, f)
	if chest.is_empty() or chest.id != id:
		return false
	chest.open = true
	sim.events.append({"t": "opened", "id": f.id, "chest": id})
	var taken: Array[Vector2] = []
	for item: Array in chest.items:
		var p := _spot(sim, chest, taken)
		taken.append(p)
		var y: float = chest.floor if chest.upstairs else sim.ground.ground_y(p.x, p.y)
		sim.add_loot(item[0], item[1], item[2], Vector3(p.x, y, p.y), chest.village)
	chest.items = []
	if chest.village >= 0:
		sim.population.theft(f)
	return true


## Où tombe un objet : près du coffre, sur un point libre que l'on rejoint en ligne droite,
## et assez loin des murs pour ne pas être pris du dehors.
func _spot(sim: RefCounted, chest: Dictionary, taken: Array[Vector2]) -> Vector2:
	var stand: Vector2 = chest.stand
	if chest.home < 0: # dehors : devant le coffre, l'un à côté de l'autre le long de lui
		var front: Vector3 = chest.pos
		var along := (stand - Vector2(front.x, front.z)).orthogonal().normalized()
		var beside: Vector2 = stand + along * SPREAD * [0.0, 1.0, -1.0][taken.size() % 3]
		return beside if sim.ground.is_free(beside.x, beside.y) else stand
	var home: Dictionary = sim.ground.homes.list[chest.home]
	if chest.upstairs: # devant le coffre, l'un à côté de l'autre le long de lui
		var lid: Vector3 = chest.pos
		var side := (stand - Vector2(lid.x, lid.z)).orthogonal().normalized()
		return stand + side * SPREAD * [0.0, 1.0, -1.0][taken.size() % 3]
	var local: Vector3 = home.inv * Vector3(stand.x, 0, stand.y)
	var room: Rect2 = home.plan.wings[0].rect # l'aile du coffre
	for wing: Dictionary in home.plan.wings:
		if (wing.rect as Rect2).has_point(Vector2(local.x, local.z)):
			room = wing.rect
	var centre := room.get_center()
	var core := (room.size * 0.5 - Vector2.ONE * CORE_GAP).max(Vector2.ONE * 0.3)
	var base := Vector2(local.x, local.z).clamp(centre - core, centre + core)
	var first := Vector2.INF
	for ring in 4:
		for k in 8:
			var q := base + Vector2.from_angle(k * TAU / 8.0) * ring * SPREAD
			if absf(q.x - centre.x) > core.x + 0.001 or absf(q.y - centre.y) > core.y + 0.001:
				continue
			var w: Vector3 = home.xf * Vector3(q.x, 0, q.y)
			var p := Vector2(w.x, w.z)
			if not sim.ground.is_free(p.x, p.y):
				continue
			if first == Vector2.INF:
				first = p
			if taken.all(func(o: Vector2) -> bool: return o.distance_to(p) > SPREAD * 0.8):
				return p
	return first if first != Vector2.INF else home.middle


## Numéros des coffres déjà ouverts autour d'un point, pour les clients.
func open_ids(pos: Vector3, radius: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	for chest in list:
		if chest.open and Vector2(chest.pos.x - pos.x, chest.pos.z - pos.z).length() <= radius:
			out.append(chest.id)
	return out


## Invite à l'écran : {} sans coffre à portée, sinon {owned : l'ouvrir est un vol}.
func prompt(sim: RefCounted, f: Fighter) -> Dictionary:
	var chest := first(sim, f)
	return {} if chest.is_empty() else {"owned": chest.village >= 0}
