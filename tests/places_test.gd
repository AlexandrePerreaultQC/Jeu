extends "res://tests/creatures_test.gd"
## Lieux isolés et coffres : placement, butin, ouverture, vol, bots et réseau.
## godot --headless --path . -s tests/places_test.gd -- --seed=1

const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Farmland := preload("res://src/world/countryside_catalog.gd")
const Homes := preload("res://src/world/homes.gd")
const Styles := preload("res://src/world/island_styles.gd")
const Chests := preload("res://src/game/chests.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const IslandView := preload("res://src/world/island_view.gd")
const TrainingSim := preload("res://src/training/training_sim.gd")
const CampFight := preload("res://tools/camp_fight.gd")

const ISLANDS := 4 ## îles examinées, à partir de celle demandée
const RUINS := ["ruin_tower", "ruin_chapel"]
const SITES := ["ruin_tower", "ruin_chapel", "wreck", "bandit_camp", "wrecker_wreck"]


const CAMP_SEEDS := [1, 2, 3, 4] ## combats seul contre chaque camp : à deux, le hasard l'emportait
const CAMP_WATCH := 32.0 ## d'où un bot voit le camp sans être déjà poursuivi
const CAMP_KEEP := 13.0  ## il peut passer à côté en voyage, pas franchir la palissade


func _tests() -> void:
	_test_places()
	_test_loot_of_places()
	_test_chest_opens_once()
	_test_reach()
	_test_contents_by_zone()
	_test_theft_by_chest()
	_test_free_item_first()
	_test_free_places()
	_test_forget_dead()
	_test_bot_opens()
	_test_network()
	_test_lids()
	_test_site_numbers()
	_test_site_collisions()
	_test_camp_crews()
	_test_bandits_attack()
	_test_bandits_no_crime()
	_test_bandit_raids()
	_test_camp_loot()
	_test_bot_loots_sites()
	_test_frail_bot_avoids()
	_test_half_equipped_bot_avoids()
	_test_camp_rushes_shooter()
	_test_camp_balance()
	_test_training_far_from_camps()


## Nombre et place des lieux ; porte dégagée et reliée à pied au château.
func _test_places() -> void:
	for s in range(_seed, _seed + ISLANDS):
		var d := _data if s == _seed else IslandGenerator.generate(s)
		var reach := d.walk_field()
		var homes := Homes.new()
		homes.setup(d)
		var found := {}
		for k in d.places.size():
			var place: Dictionary = d.places[k]
			var spec: Dictionary = PlaceCatalog.PLACES[place.kind]
			var pos: Vector2 = place.pos
			found[place.kind] = found.get(place.kind, 0) + 1
			var e := d.inland[d.index_at(pos.x, pos.y)]
			_check(spec.zones.any(func(z: Array) -> bool: return e >= z[0] - 0.01 and e <= z[1] + 0.01),
					"île %d : %s hors de ses zones (%.2f)" % [s, place.kind, e])
			_check(pos.length() >= spec.gap.castle, "île %d : %s près du château" % [s, place.kind])
			for v in d.villages:
				_check(pos.distance_to(v.pos) >= float(v.radius) + float(spec.gap.village),
						"île %d : %s dans un village" % [s, place.kind])
			for other in k:
				_check(pos.distance_to(d.places[other].pos) >= 85.0, "île %d : deux lieux collés" % s)
			for spawn in d.spawns:
				_check(Vector2(spawn.x, spawn.z).distance_to(pos) > 35.0, "île %d : départ sur un lieu" % s)
			var mine := homes.list.filter(func(h: Dictionary) -> bool: return h.index == place.building)
			_check(mine.size() == 1, "île %d : %s sans bâtiment" % [s, place.kind])
			if mine.is_empty():
				continue
			var home: Dictionary = mine[0]
			_check(not d.buildings[home.index].has("village") and home.vacant, "un lieu a un propriétaire")
			_check(homes.open_cell(d, home.outside, reach) >= 0 and homes.walk_clear(home.outside, home.inside),
					"île %d : porte de %s %d bouchée" % [s, place.kind, k])
		for kind: String in PlaceCatalog.PLACES:
			# Un lieu « à la demande » (campement) peut manquer sur une île qui n'en a pas besoin.
			var least := 0 if PlaceCatalog.PLACES[kind].get("on_demand", false) else 1
			_check(found.get(kind, 0) >= least and found.get(kind, 0) <= PlaceCatalog.PLACES[kind].count,
					"île %d : %d %s" % [s, found.get(kind, 0), kind])
		_test_seaside_farm(s, d)
	var again := IslandGenerator.generate(_seed)
	_check(again.places == _data.places, "deux fois la même île, des lieux différents")


## La ferme la plus proche de la mer, et elle seule, est tout entière du rivage : maison, grange, champs et clôtures.
func _test_seaside_farm(s: int, d: IslandData) -> void:
	var farms := d.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm")
	var inland := func(p: Dictionary) -> float: return d.inland[d.index_at(p.pos.x, p.pos.y)]
	var nearest: float = farms.map(inland).min() if not farms.is_empty() else 0.0
	for farm: Dictionary in farms:
		var sea: bool = inland.call(farm) == nearest
		for k in PlaceCatalog.PLACES.farm.buildings.size():
			var b := d.buildings[farm.building + k]
			_check((b.look.family == 3) == sea, "île %d : %s de la famille %d" % [s, b.kind, b.look.family])
		for local: Vector2 in Farmland.FIELDS.map(func(f: Array) -> Vector2: return f[0]) + Farmland.FENCES.reduce(
				func(points: Array, line: Array) -> Array: return points + line, []):
			var p: Vector2 = farm.pos + local.rotated(-farm.rot)
			_check((Styles.at(d, p.x, p.y) == Styles.SEA) == sea, "île %d : une ferme de deux styles" % s)


func _near_place(sim: MatchSim, pos: Vector2) -> Array:
	var starts := _data.spawns.size() # les premiers objets posés : l'arme de chaque départ (loot_table.gd), parfois tout près d'un lieu
	return sim.loot_near(Vector3(pos.x, 0, pos.y), 14.0).filter(func(l: Dictionary) -> bool: return l.id > starts).map(
			func(l: Dictionary) -> Array: return [l.kind, l.item, l.owner])


func _test_loot_of_places() -> void:
	for thing: Array in Rules.BASIC_ITEMS + Rules.WOOD_ITEMS:
		_check(thing[0] in ["weapon", "shield", "arrows"] or Rules.CONSUMABLES.has(thing[0]), "objet %s" % [thing])
		_check(thing[0] != "weapon" or Rules.WEAPONS.has(thing[1]), "arme %s" % [thing])
	for match_seed in [1, 2, 3]:
		var sim := MatchSim.new()
		sim.setup(_data, match_seed, 0)
		for place in _data.places:
			var loot: Dictionary = PlaceCatalog.PLACES[place.kind].loot
			var near := _near_place(sim, place.pos)
			_check(near.size() == loot.each.size() + int(loot.random), "%s : %d objets" % [place.kind, near.size()])
			for thing: Array in loot.each:
				_check([thing[0], thing[1], -1] in near, "%s sans %s %s" % [place.kind, thing[0], thing[1]])
			var allowed: Array = (loot.items + loot.each).map(func(t: Array) -> Array: return [t[0], t[1], -1])
			_check(near.all(func(l: Array) -> bool: return l in allowed), "%s : %s" % [place.kind, near])


# --- Coffres ----------------------------------------------------------------

## Une partie vidée, et un combattant devant le premier coffre qui convient (chez des
## habitants de ce niveau, ou dans un lieu si tier vaut 0).
func _at_chest(tier := 1, humans := 2) -> Dictionary:
	var f := _arena(humans)
	var sim := _server.sim
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	for chest in sim.chests.list:
		var home: Dictionary = sim.ground.homes.list[chest.home]
		if tier == 0 and home.village < 0 or tier > 0 and home.village >= 0 \
				and _data.villages[home.village].tier == tier:
			f.pos = _at(chest.stand)
			return chest
	_check(false, "aucun coffre de niveau %d" % tier)
	return {}


func _count(events: Array[Dictionary], type: String) -> int:
	return events.filter(func(e: Dictionary) -> bool: return e.t == type).size()


func _test_chest_opens_once() -> void:
	var chest := _at_chest()
	var f := _server.sim.fighters[0]
	var sim := _server.sim
	var count: int = chest.items.size()
	_check(count >= 1 and sim.loot.is_empty(), "coffre vide, ou contenu déjà au sol")
	f.intent.pickup = Rules.PICK_NEAREST # la touche E
	var events := _run_for(0.1)
	_check(chest.open and _count(events, "opened") == 1 and sim.loot.size() == count,
			"%d objets sortis au lieu de %d" % [sim.loot.size(), count])
	var home: Dictionary = sim.ground.homes.list[chest.home]
	for item: Dictionary in sim.loot.values():
		var p := Vector2(item.pos.x, item.pos.z)
		_check(sim.ground.is_free(p.x, p.y) and sim.ground.homes.at(p.x, p.y).get("id", -1) == home.id,
				"objet tombé dans un meuble ou dehors")
		var local: Vector3 = home.inv * (item.pos as Vector3)
		_check(minf(home.half.x - absf(local.x), home.half.y - absf(local.z)) + 0.35 > Rules.PICKUP_RANGE
				or home.half.x < 3.0, "objet à prendre à travers le mur")
		_check(_server.nav.straight_clear(chest.stand, p), "objet inaccessible")
	f.intent.open = chest.id
	events = _run_for(0.1)
	_check(_count(events, "opened") == 0 and sim.loot.size() <= count, "coffre ouvert deux fois")
	_check(sim.chests.prompt(sim, f).is_empty(), "invite sur un coffre ouvert")


func _test_reach() -> void:
	for why: String in ["loin", "dehors", "en haut", "en selle", "mort", "autre"]:
		var chest := _at_chest(2)
		var sim := _server.sim
		var f := sim.fighters[0]
		var home: Dictionary = sim.ground.homes.list[chest.home]
		var id: int = chest.id
		match why:
			"loin":
				var far: Vector3 = home.inv * (chest.pos as Vector3)
				f.pos = home.xf * Vector3(-signf(far.x) * (home.half.x - 1.0), 0.1, -signf(far.z) * (home.half.y - 1.0))
			"dehors": # juste derrière le mur
				var local: Vector3 = home.inv * (chest.pos as Vector3)
				f.pos = home.xf * Vector3(local.x, 0, signf(local.z) * (home.half.y + 0.4))
			"en haut":
				f.pos.y += 2.5
			"en selle":
				f.mount = _spawn("pony", Vector2(5, 0))
			"mort":
				f.alive = false
			"autre":
				id += 1
		_check(not sim.chests.open(sim, f, id), "coffre ouvert malgré : %s" % why)
		_check(not chest.open, "coffre marqué ouvert : %s" % why)
		f.mount = null
	var near := _at_chest(2)
	_check(_server.sim.chests.open(_server.sim, _server.sim.fighters[0], near.id), "coffre à portée refusé")


func _test_contents_by_zone() -> void:
	var sim := MatchSim.new()
	sim.setup(_data, 1, 0)
	_check(sim.chests.list.size() > 100, "%d coffres" % sim.chests.list.size())
	var total := {1: 0, 2: 0, 3: 0}
	var count := {1: 0, 2: 0, 3: 0}
	for chest in sim.chests.list:
		var home: Dictionary = sim.ground.homes.list[chest.home]
		var items: Array = chest.items
		_check(items.size() >= 1 and items.size() <= 3, "%d objets dans un coffre" % items.size())
		if home.village < 0:
			_check(chest.village == -1, "coffre d'un lieu à quelqu'un")
			continue
		var tier: int = _data.villages[home.village].tier
		var table: Dictionary = Rules.LOOT[tier]
		total[tier] += items.size()
		count[tier] += 1
		_check(chest.village == (-1 if home.vacant else home.village), "coffre mal attribué")
		for item: Array in items:
			match item[0]:
				"weapon":
					_check(item[1] in table.weapons, "arme %s au niveau %d" % [item[1], tier])
				"armor":
					_check(item[2] in table.armor, "armure %d au niveau %d" % [item[2], tier])
				"shield":
					_check(item[2] in table.shield, "bouclier %d au niveau %d" % [item[2], tier])
				"boots":
					_check(item[2] in table.boots, "bottes %d au niveau %d" % [item[2], tier])
				"arrows":
					_check(item[2] == Rules.ARROW_BUNDLE, "flèches : %d" % item[2])
				_:
					_check(table.supplies.has(item[0]), "%s au niveau %d" % [item[0], tier])
	_check(float(total[3]) / count[3] > float(total[1]) / count[1], "pas plus riche vers le centre : %s" % total)


## Un habitant tourné vers le voleur, tout près.
func _witness(f: Fighter) -> void:
	var c := _spawn("farmer", Vector2.ZERO)
	var home := _server.sim.ground.homes.at(f.pos.x, f.pos.z)
	var side: Vector3 = (home.xf * Vector3(0, 0, 0) - f.pos) * Vector3(1, 0, 1)
	c.pos = f.pos + side.limit_length(1.2)
	c.heading = atan2(-(f.pos.x - c.pos.x), -(f.pos.z - c.pos.z))
	_server.sim.population.moved(c)


func _test_theft_by_chest() -> void:
	for witnessed: bool in [true, false]:
		var chest := _at_chest()
		var sim := _server.sim
		var f := sim.fighters[0]
		chest.village = sim.ground.homes.list[chest.home].village
		chest.items = [["food", "", 1]]
		if witnessed:
			_witness(f)
		_check(sim.chests.prompt(sim, f) == {"owned": true}, "invite sans mention du vol")
		sim.events.clear()
		sim.chests.open(sim, f, chest.id)
		var crimes := _count(sim.events, "crime")
		_check(f.wanted == witnessed and crimes == int(witnessed), "vol %s : recherché %s" % [
				"vu" if witnessed else "sans témoin", f.wanted])
		var item: Dictionary = sim.loot.values()[0]
		_check(item.owner == chest.village, "le contenu n'est plus à la maison")
		if witnessed:
			# Prendre ensuite ce qui est tombé ne crée pas un second avis.
			sim.events.clear()
			sim.take(f, item.id)
			_check(_count(sim.events, "crime") == 0 and f.wanted, "deux crimes annoncés")


## Un objet libre à portée se prend avant d'ouvrir le coffre d'autrui.
func _test_free_item_first() -> void:
	var chest := _at_chest()
	var sim := _server.sim
	var f := sim.fighters[0]
	chest.village = sim.ground.homes.list[chest.home].village
	sim.add_loot("weapon", "sword", 0, f.pos)
	_check(sim.chests.prompt(sim, f).is_empty(), "le coffre d'autrui passe avant un objet libre")
	f.intent.pickup = Rules.PICK_NEAREST
	sim.step()
	_check(not chest.open and "sword" in f.weapons, "épée libre non prise, ou coffre ouvert")
	_check(sim.chests.prompt(sim, f) == {"owned": true}, "coffre non proposé une fois l'épée prise")


## Maison abandonnée, chalet, scierie : jamais un vol, même sous les yeux d'un habitant.
func _test_free_places() -> void:
	for tier: int in [0, 1]:
		var chest := _at_chest(tier)
		var sim := _server.sim
		var f := sim.fighters[0]
		if tier > 0:
			chest.village = -1
			sim.ground.homes.list[chest.home].vacant = true
		_witness(f)
		_check(sim.chests.prompt(sim, f) == {"owned": false}, "invite de vol à tort")
		_check(sim.chests.open(sim, f, chest.id) and not f.wanted, "coffre libre compté comme vol")
		_check(sim.loot.values().all(func(l: Dictionary) -> bool: return l.owner == -1), "contenu possédé")


func _test_forget_dead() -> void:
	var f := _arena()
	f.wanted = true
	f.wanted_until = 0.0
	f.alive = false
	_server.sim.events.clear()
	_server.sim.population.judge()
	_check(_count(_server.sim.events, "forgiven") == 0, "un mort est oublié par les gardes")


func _test_bot_opens() -> void:
	var chest := _at_chest(1, 0)
	var sim := _server.sim
	sim.fighters[1].human = true
	var f := sim.fighters[0]
	var home: Dictionary = sim.ground.homes.list[chest.home]
	f.pos = _at(home.outside)
	f.weapons[0] = "sword"
	chest.items = [["armor", "", 1]]
	chest.village = -1
	for other in sim.chests.list:
		other.open = other != chest
	_run_for(12.0)
	_check(chest.open, "le bot n'ouvre pas le coffre")
	_check(f.armor == 1, "le bot ne ramasse pas ce qui en est tombé")


func _test_network() -> void:
	var chest := _at_chest()
	var f := _server.sim.fighters[0]
	_server.take_messages(1)
	var client := MatchClient.new()
	client.my_id = 1
	var told := [0]
	client.chest_opened.connect(func(_id: int, c: int) -> void: told[0] += int(c == chest.id))
	var read := func() -> void:
		_run_for(0.2)
		for m in _server.take_messages(1):
			client._read(m)
	read.call()
	_check(client.me.chest_near.has("owned") and not client.open_chests.has(chest.id), "coffre fermé mal transmis")
	_server.receive(1, {"k": "act", "a": "pickup", "v": Rules.PICK_NEAREST})
	read.call()
	_check(chest.open and client.open_chests.has(chest.id) and client.me.chest_near.is_empty() and told[0] == 1,
			"ouverture mal transmise")
	f.pos = _at(_place)
	read.call()
	_check(not client.open_chests.has(chest.id), "coffre lointain transmis")


## L'affichage a un coffre par coffre de maison des règles, au même numéro, au modèle du lieu, et chacun s'ouvre seul.
func _test_lids() -> void:
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	var sim := MatchSim.new()
	sim.setup(_data, 1, 0)
	# Ceux des grottes, à la fin de la liste, se dessinent quand on s'en approche (view/landing_view.gd).
	var housed: int = sim.chests.list.filter(func(chest: Dictionary) -> bool: return chest.home >= 0).size()
	_check(view.chests.size() == housed, "%d coffres dessinés, %d coffres" % [view.chests.size(), housed])
	for k in mini(view.chests.size(), housed):
		var at: Vector3 = sim.chests.list[k].pos
		if view.chests[k].global_position.distance_to(at) > 1.0:
			_check(false, "coffre %d dessiné à côté de sa place" % k)
			break
	var before := _drawn(view.chests[0])
	var others := _drawn(view.chests[1])
	view.set_open_chests({0: true})
	_check(view.chests[0].is_open() and _drawn(view.chests[0]) != before, "couvercle immobile")
	_check(not view.chests[1].is_open() and _drawn(view.chests[1]) == others, "un autre coffre s'est ouvert")
	view.set_open_chests({})
	_check(not view.chests[0].is_open() and _drawn(view.chests[0]) == before, "couvercle mal refermé")
	view.free()


## Ce qu'un coffre montre : ses mailles visibles, et où elles sont.
func _drawn(chest: Node3D) -> Array:
	return chest.find_children("*", "MeshInstance3D", true, false).filter(func(node: MeshInstance3D) -> bool: return node.visible).map(
			func(node: MeshInstance3D) -> Array: return [node.mesh, node.global_transform])


# --- Ruines, épaves et camps ------------------------------------------------

## La première maison de l'île qui est un lieu de cette sorte.
func _site_home(sim: MatchSim, kind: String) -> Dictionary:
	for place in sim.data.places:
		if place.kind == kind:
			for home: Dictionary in sim.ground.homes.list:
				if home.index == place.building:
					return home
	_check(false, "aucun lieu %s" % kind)
	return {}


func _chest_of(sim: MatchSim, home: Dictionary) -> Dictionary:
	for chest in sim.chests.list:
		if chest.home == home.id:
			return chest
	_check(false, "lieu sans coffre")
	return {}


## Assez de ruines, d'épaves et de camps sur chaque île, là où il faut.
func _test_site_numbers() -> void:
	for s in range(_seed, _seed + ISLANDS):
		var d := _data if s == _seed else IslandGenerator.generate(s)
		var of := func(kinds: Array) -> Array:
			return d.places.filter(func(p: Dictionary) -> bool: return p.kind in kinds)
		var ruins: int = of.call(RUINS).size()
		_check(ruins >= 3 and ruins <= 4, "île %d : %d ruines" % [s, ruins])
		var wrecks: Array = of.call(["wreck"])
		_check(wrecks.size() >= 2 and wrecks.size() <= 3, "île %d : %d épaves" % [s, wrecks.size()])
		var camps: Array = of.call(["bandit_camp"])
		_check(camps.size() == 3, "île %d : %d camps" % [s, camps.size()])
		for p: Dictionary in of.call(RUINS):
			_check(d.zone_tier(p.pos.x, p.pos.y) >= 2, "île %d : ruine sur la côte" % s)
		for p: Dictionary in camps:
			_check(d.zone_tier(p.pos.x, p.pos.y) == 2, "île %d : camp hors de l'arrière-pays" % s)
		var guarded: Array = of.call(["wrecker_wreck"])
		_check(guarded.size() >= 1 and guarded.size() <= 2, "île %d : %d épaves gardées" % [s, guarded.size()])
		for p: Dictionary in wrecks + guarded:
			var pos: Vector2 = p.pos
			var sea := pos + pos.normalized() * 30.0
			_check(d.height_at(sea.x, sea.y) < 0.3, "île %d : épave loin de l'eau" % s)
			for spawn in d.spawns:
				_check(Vector2(spawn.x, spawn.z).distance_to(pos) >= 39.0, "île %d : épave sur un départ" % s)
		var reach := d.walk_field()
		for spawn in d.spawns:
			_check(reach[d.index_at(spawn.x, spawn.z)] >= 0, "île %d : départ coupé du château" % s)


## Les mêmes murs bloquent les pas et les flèches ; le coffre reste accessible.
func _test_site_collisions() -> void:
	_arena()
	var sim := _server.sim
	for kind: String in SITES:
		var home := _site_home(sim, kind)
		if home.is_empty():
			continue
		for box: AABB in home.plan.walls:
			# Au-dessus de la hauteur du lieu, les flèches ne regardent plus.
			_check(box.end.y <= home.size.y + 0.001, "%s : bloc plus haut que le lieu %s" % [kind, box])
			var c := box.get_center()
			if box.position.y < 1.5 and box.end.y > 0.6:
				var p: Vector3 = home.xf * Vector3(c.x, 0, c.z)
				_check(not sim.ground.is_free(p.x, p.z), "%s : on traverse un mur %s" % [kind, box])
			# Une flèche tirée droit à travers s'arrête.
			var along := Vector3(0, 0, 1) if box.size.x >= box.size.z else Vector3(1, 0, 0)
			var a: Vector3 = home.xf * (c - along * 1.2)
			var b: Vector3 = home.xf * (c + along * 1.2)
			_check(sim.ground.ray_hit(a, b) < 0.999, "%s : une flèche traverse %s" % [kind, box])
		var chest := _chest_of(sim, home)
		var path := _server.nav.path(home.outside, chest.stand, 2000)
		_check(not path.is_empty() and sim.ground.is_free(chest.stand.x, chest.stand.y),
				"%s : coffre inaccessible" % kind)
		# Les bots vont tout droit de la porte, ou du milieu, au coffre et au butin.
		var goals: Array[Vector2] = [chest.stand]
		for spot: Vector2 in home.plan.spots:
			var p: Vector3 = home.xf * Vector3(spot.x, 0, spot.y)
			goals.append(Vector2(p.x, p.z))
		for goal in goals:
			_check(sim.ground.homes.walk_clear(home.inside, goal) and sim.ground.is_free(goal.x, goal.y),
					"%s : meuble entre la porte et %s" % [kind, home.inv * Vector3(goal.x, 0, goal.y)])
		# Au-dessus d'un lieu à ciel ouvert, rien n'arrête les flèches.
		var top: Vector3 = home.xf * Vector3(0, 8.0, 0)
		_check(sim.ground.line_clear(top, top + Vector3(6, 0.5, 6)), "%s : un toit invisible" % kind)


## Trois ou quatre bandits par camp, chacun sur un point libre.
func _test_camp_crews() -> void:
	var server := MatchServer.new()
	server.start(_data, 1, 0)
	var sim := server.sim
	for place in _data.places:
		if place.kind != "bandit_camp":
			continue
		var crew := sim.population.list.filter(func(c: Creature) -> bool:
				return c.stats.get("outlaw", false) and c.home.distance_to(place.pos) < 14.0)
		_check(crew.size() >= 3 and crew.size() <= 4, "%d bandits au camp" % crew.size())
		_check(crew.filter(func(c: Creature) -> bool: return c.kind == "bandit_chief").size() == 1, "pas un seul chef")
		for c: Creature in crew:
			_check(sim.ground.is_free(c.pos.x, c.pos.z), "bandit dans un obstacle")
		_check(sim.population.outlaws_near(place.pos, 14.0), "camp vide")
	for place in _data.places:
		if place.kind != "wrecker_wreck":
			continue
		var crew := sim.population.list.filter(func(c: Creature) -> bool:
				return c.kind in ["wrecker", "wreck_master"] and c.home.distance_to(place.pos) < 14.0)
		_check(crew.size() >= 2 and crew.size() <= 3, "%d naufrageurs" % crew.size())
		_check(crew.filter(func(c: Creature) -> bool: return c.kind == "wreck_master").size() == 1, "pas un seul maître")
		for c: Creature in crew:
			_check(sim.ground.is_free(c.pos.x, c.pos.z), "naufrageur dans un obstacle")


## Chaque camp a un tireur, et sa bande sort se tapir hors du camp puis rentre.
func _test_bandit_raids() -> void:
	var camps := 0
	var away := 0
	var lying := 0
	for seed_value in [1, 2, 3]:
		var server := MatchServer.new()
		server.start(IslandGenerator.generate(seed_value), seed_value, 1)
		var sim: MatchSim = server.sim
		for k in sim.data.places.size():
			var place: Dictionary = sim.data.places[k]
			if place.kind != "bandit_camp":
				continue
			var band := sim.population.list.filter(func(c: Creature) -> bool:
				return c.group == sim.population.CREW_GROUP + k)
			camps += 1
			var bows := band.filter(func(c: Creature) -> bool: return c.stats.has("archery"))
			_check(bows.size() == 1 and bows[0].kind == "bandit", "camp %d : %d tireur(s)" % [camps, bows.size()])
			var out := band.filter(func(c: Creature) -> bool: return c.round.has("raid"))
			_check(out.size() == band.size() - 1, "camp %d : %d sortants sur %d" % [camps, out.size(), band.size()])
			if out.is_empty():
				continue
			var man: Creature = out[0]
			var spot: Vector2 = man.round.stops[1]
			man.round.until = 0.0 # ils sont au camp : le départ est donné
			man.round.at = 0
			var watcher := sim.fighters[0] # un humain à portée les tient éveillés, hors de leur vue
			for n in roundi(70.0 / Rules.TICK):
				watcher.pos = Vector3(place.pos.x + 100.0, man.pos.y, place.pos.y)
				watcher.hp = Rules.MAX_HP
				server.tick()
				if man.crouched:
					break
			var gap := Vector2(man.pos.x, man.pos.z).distance_to(spot)
			away += int(gap < 6.0)
			lying += int(man.crouched)
	_check(camps >= 6 and away == camps and lying == camps,
			"embuscades : %d camps, %d arrivés, %d tapis" % [camps, away, lying])


## Ils attaquent à vue joueurs et bots, sans alerter les gardes.
func _test_bandits_attack() -> void:
	for human: bool in [true, false]:
		var f := _arena(2 if human else 0)
		_put(f, Vector2.ZERO)
		var bandit := _spawn("bandit", Vector2(9, 0))
		bandit.heading = 0.0
		var guard := _spawn("soldier", Vector2(-9, 9))
		f.hp = 100.0
		var targeted := false
		for k in 80:
			_run_for(0.05)
			targeted = targeted or bandit.foe == f.id
		_check(targeted, "le bandit n'attaque pas un %s" % ("joueur" if human else "bot"))
		_check(guard.foe == 0 and not f.wanted, "l'attaque d'un bandit alerte les gardes")


## Les frapper, les tuer ou prendre leurs biens n'est pas un crime ; ils ne témoignent pas.
func _test_bandits_no_crime() -> void:
	for dies: bool in [false, true]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		var bandit := _spawn("bandit", Vector2(0, -1.5))
		var guard := _spawn("soldier", Vector2(0, 6))
		guard.heading = 0.0
		_server.sim.events.clear()
		_server.sim.population.struck(bandit, f.id)
		if dies:
			_server.sim.population.kill(bandit, f.id)
		_server.sim.population.judge()
		_check(not f.wanted and _count(_server.sim.events, "crime") == 0,
				"%s un bandit est un crime" % ("tuer" if dies else "frapper"))
	var thief := _arena()
	_put(thief, Vector2.ZERO)
	var witness := _spawn("bandit", Vector2(0, 2))
	witness.heading = 0.0
	_check(not _server.sim.population.theft_seen(thief), "un bandit témoigne d'un vol")
	var sim := _server.sim
	var chest := _chest_of(sim, _site_home(sim, "bandit_camp"))
	thief.pos = _at(chest.stand)
	sim.events.clear()
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	_check(sim.chests.prompt(sim, thief) == {"owned": false}, "le coffre des bandits annonce un vol")
	_check(sim.chests.open(sim, thief, chest.id) and not thief.wanted, "vider leur coffre est un vol")
	_check(sim.loot.values().all(func(l: Dictionary) -> bool: return l.owner == -1), "butin possédé")


## Le coffre d'un camp est mieux rempli que ceux de son secteur.
func _test_camp_loot() -> void:
	var table: Dictionary = Rules.LOOT[3]
	for match_seed in [1, 2, 3]:
		var sim := MatchSim.new()
		sim.setup(_data, match_seed, 0)
		for place in _data.places:
			if place.kind != "bandit_camp":
				continue
			for home: Dictionary in sim.ground.homes.list:
				if home.index != place.building:
					continue
				var items: Array = _chest_of(sim, home).items
				_check(items.size() >= 2, "coffre de camp trop pauvre : %s" % [items])
				for item: Array in items:
					_check(item[0] != "weapon" or item[1] in table.weapons, "arme %s" % [item])
					_check(item[0] != "armor" or item[2] in table.armor, "armure %s" % [item])


func _test_bot_loots_sites() -> void:
	for kind: String in SITES:
		var f := _arena(0)
		var sim := _server.sim
		sim.fighters[1].human = true
		for id: int in sim.loot.keys():
			sim.remove_loot(id)
		var home := _site_home(sim, kind)
		var chest := _chest_of(sim, home)
		f.pos = _at(home.outside)
		f.weapons[0] = "sword"
		chest.items = [["armor", "", 1]]
		for other in sim.chests.list:
			other.open = other != chest
		_run_for(15.0)
		_check(chest.open, "%s : le bot n'ouvre pas le coffre" % kind)
		_check(f.armor == 1, "%s : le bot ne ramasse pas le butin" % kind)


## Une armure posée dans l'entrée d'un camp gardé, trop loin pour la prendre du dehors, sert d'appât : un bot venu avec « kit »
## ({hp, armor, shield, weapon}) la voit et choisit. {nearest: au plus près du milieu du
## camp, inside: a-t-il franchi la palissade, took: l'appât pris, opened: le coffre vidé, alive: le bandit vivant} ; vide sans
## point de départ. seconds : le temps qu'on lui laisse.
func _bait_run(kit: Dictionary, seconds := 25.0) -> Dictionary:
	var f := _arena(0)
	var sim := _server.sim
	sim.fighters[1].human = true
	sim.dragon.active = false # près de sa montagne, un bot équipé partirait plutôt pour la quête
	for id: int in sim.loot.keys():
		sim.remove_loot(id)
	var home := _site_home(sim, "bandit_camp")
	var chest := _chest_of(sim, home)
	for other in sim.chests.list:
		other.open = other != chest
	var bandit := sim.population._add(sim, "bandit", home.inside + (home.inside - home.outside) * 2.0, 700, -1)
	var camp := Vector2(home.xf.origin.x, home.xf.origin.z)
	var bait := sim.add_loot("armor", "", 3, _at((home.inside as Vector2).lerp(camp, 0.5)))
	# Assez loin pour choisir : plus près, le bandit le rattrape et il doit bien se battre.
	var out: Vector2 = (home.outside - camp).normalized()
	var start := Vector2.INF
	for turn in 24:
		var p := camp + out.rotated(turn * TAU / 24.0) * CAMP_WATCH
		if sim.ground.is_free(p.x, p.y) and _server.bots.nav.straight_clear(p, home.outside):
			start = p
			break
	_check(start != Vector2.INF, "aucun point dégagé autour du camp")
	if start == Vector2.INF:
		return {}
	f.pos = _at(start)
	f.weapons[0] = kit.weapon
	f.armor = kit.armor
	f.shield = kit.shield
	f.hp = kit.hp
	var nearest := INF
	var inside := false
	for k in ceili(seconds / 0.25):
		_run_for(0.25)
		nearest = minf(nearest, Vector2(f.pos.x, f.pos.z).distance_to(camp))
		var local: Vector3 = home.inv * f.pos
		inside = inside or (absf(local.x) < home.half.x and absf(local.z) < home.half.y)
	return {"nearest": nearest, "inside": inside, "took": not sim.loot.has(bait), "opened": chest.open, "alive": bandit.alive}


## Sur chaque île : le témoin bien équipé entre (l'appât attire bel et bien), le bot
## « kit » ne franchit pas la palissade.
func _check_keeps_out(who: String, kit: Dictionary) -> void:
	var first := _data
	var spot := _place
	for s in range(_seed, _seed + ISLANDS):
		_data = first if s == _seed else IslandGenerator.generate(s)
		_place = Vector2.INF # le terrain d'essai dépend de l'île
		var witness := _bait_run({"hp": 100.0, "armor": 2, "shield": 1, "weapon": "sword"})
		var got := _bait_run(kit)
		if witness.is_empty() or got.is_empty():
			continue
		_check(witness.inside and witness.took,
				"île %d : le témoin équipé n'entre pas (%.0f m), l'essai ne prouve rien" % [s, witness.nearest])
		_check(not got.opened and not got.took, "île %d : %s se sert dans un camp gardé" % [s, who])
		# En voyage il peut longer le camp ; sur l'île demandée, il reste même à l'écart.
		_check(got.alive and not got.inside and (s != _seed or got.nearest > CAMP_KEEP),
				"île %d : %s entre chez les bandits : %.0f m" % [s, who, got.nearest])
	_data = first
	_place = spot


## Un bot faible ne va pas se jeter dans un camp.
func _test_frail_bot_avoids() -> void:
	_check_keeps_out("un bot faible", {"hp": 40.0, "armor": 0, "shield": 0, "weapon": "dagger"})


## Ni un bot à 60 PV et armure 1, même l'épée à la main.
func _test_half_equipped_bot_avoids() -> void:
	_check_keeps_out("un bot à moitié équipé", {"hp": 60.0, "armor": 1, "shield": 0, "weapon": "sword"})


## Frappés de loin, ils foncent tous ensemble sur le tireur au lieu de l'ignorer.
func _test_camp_rushes_shooter() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	# Du côté où rien ne barre la charge : le terrain dégagé ne l'est qu'à 28 m.
	var side := 0.0
	var starts := [Vector2(50, -3), Vector2(50, 0), Vector2(50, 3)]
	while side < TAU and not starts.all(func(p: Vector2) -> bool:
			return _server.nav.straight_clear(_place + p.rotated(side), _place)):
		side += TAU / 16.0
	_check(side < TAU, "aucun côté dégagé pour la charge")
	var crew: Array[Creature] = []
	for start: Vector2 in starts:
		var c := _spawn("bandit", start.rotated(side))
		c.group = 2000
		crew.append(c)
	var far: float = crew[0].pos.distance_to(f.pos)
	_check(far > float(crew[0].stats.notice) * 1.8, "le tireur n'est pas assez loin")
	_server.sim.population.struck(crew[0], f.id)
	crew[0].last_hurt_by = f.id
	crew[0].last_hurt_time = _server.sim.time
	f.hp = 1e6
	_run_for(3.0)
	for c in crew:
		_check(c.foe == f.id and c.pos.distance_to(f.pos) < far - 12.0,
				"un bandit ne charge pas : adversaire %d, à %.0f m" % [c.foe, c.pos.distance_to(f.pos)])


## Seul contre un camp au corps à corps (tools/bench_camps.gd en donne la mesure complète) :
## un joueur bien équipé peut gagner sans que ce soit donné.
func _test_camp_balance() -> void:
	var won := {"moyen": 0, "equipe": 0}
	var killed := {"moyen": 0, "equipe": 0}
	var crew := {"moyen": 0, "equipe": 0}
	var count := 0
	for place in _data.places:
		if place.kind != "bandit_camp":
			continue
		for match_seed in CAMP_SEEDS:
			count += 1
			for profile: String in won:
				var fight := CampFight.fight(_data, place, match_seed, CampFight.PROFILES[profile])
				won[profile] += int(fight.won)
				killed[profile] += int(fight.killed)
				crew[profile] += int(fight.crew)
	print("camps au corps à corps : %s victoires sur %d, bandits tués %s sur %s" % [won, count, killed, crew])
	_check(won.equipe >= 1 and won.equipe < count, "bien équipé : %d sur %d" % [won.equipe, count])
	# Trop peu de combats pour juger d'un taux de victoires : on compte les bandits tués.
	_check(killed.equipe > killed.moyen, "l'équipement ne sert à rien : %s" % killed)
	_check(killed.equipe * 2 >= crew.equipe, "bien équipé : %d bandits sur %d" % [killed.equipe, crew.equipe])


## Aucun camp ne touche le terrain d'entraînement.
func _test_training_far_from_camps() -> void:
	for s in range(_seed, _seed + ISLANDS):
		var sim := TrainingSim.new()
		sim.setup(_data if s == _seed else IslandGenerator.generate(s), 1, 1)
		var centre: Vector2 = sim.arena.centre
		for c in sim.population.list:
			if c.stats.get("outlaw", false):
				var gap := centre.distance_to(Vector2(c.pos.x, c.pos.z))
				_check(gap > float(c.stats.leash) + float(c.stats.notice),
						"île %d : bandit à %.0f m de l'entraînement" % [s, gap])
