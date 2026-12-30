extends SceneTree
## Règles de la partie : combat, butin, brume, portes, égalité, position, rejeu.
## godot --headless --path . -s tests/rules_test.gd -- --seed=1 --match=7

const ThroneHall := preload("res://src/world/throne_hall.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const CaveCatalog := preload("res://src/world/cave_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Weather := preload("res://src/world/weather.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LINE_Z := 35.0 ## bande dégagée de la cour, entre le donjon et le mur

var _errors := ErrorCounter.new()
var _data: IslandData
var _island_seed := 1
var _match_seed := 7
var _checks := 0
var _failures := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_island_seed = arg.substr(7).to_int()
		elif arg.begins_with("--match="):
			_match_seed = arg.substr(8).to_int()
	_data = IslandGenerator.generate(_island_seed)
	_test_weapons()
	_test_armor_and_truce()
	_test_walls()
	_test_heal()
	_test_pickup()
	_test_death_drops()
	_test_loot()
	_test_mist()
	_test_gates()
	_test_supplies()
	_test_heal_interrupted()
	_test_bag()
	_test_supply_zones()
	_test_tie()
	_test_boots()
	_test_finale_pace()
	_test_claims()
	_test_claims_combat()
	_test_trail_aim()
	_test_run_cost()
	_test_secret_seed()
	_test_replay()
	_test_separation()
	_test_human_respite()
	_test_turrets()
	_test_release()
	print("RÉSUMÉ : île %d, partie %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_island_seed, _match_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d partie %d : %s" % [_island_seed, _match_seed, message])


## Partie sans butin, après la trêve. Les 4 premiers combattants sont humains
## (ils avancent à chaque tic) ; douze autres restent en vie, loin de là.
func _arena() -> MatchSim:
	var sim := MatchSim.new()
	sim.setup(_data, _match_seed, 4)
	for id in sim.loot.keys():
		sim.remove_loot(id)
	# La garde de la cour change de place d'une île à l'autre et peut se trouver sur la ligne
	# d'essai : les règles des armes se mesurent sans habitants.
	for c in sim.population.list.duplicate():
		sim.population.remove(c)
	for f in sim.fighters:
		f.alive = f.id <= 16
		if f.id > 4:
			_put(sim, f, -40.0 + (f.id - 5) * 6.0, -40.0)
		else:
			_put(sim, f, -40.0 + f.id * 3.0, -30.0)
	sim.alive_count = 16
	sim.tick = 400
	sim.time = 400 * Rules.TICK
	return sim


func _put(sim: MatchSim, f: Fighter, x: float, z: float) -> void:
	f.pos = Vector3(x, sim.ground.ground_y(x, z), z)


func _give(f: Fighter, weapon: String, arrows := 0) -> void:
	f.weapons = [weapon if weapon != "fists" else "", ""]
	f.active_slot = 0
	f.arrows = arrows
	f.cooldown = 0.0
	f.swing = ""
	f.windup_left = 0.0
	f.recover_left = 0.0
	f.stamina = Rules.MAX_STAMINA


## Tics entre le départ d'un coup et son impact.
func _windup(f: Fighter) -> int:
	var key := f.weapon()
	if Rules.WEAPONS[key].speed > 0.0 and f.arrows <= 0:
		key = "fists"
	return roundi(Rules.WEAPONS[key].windup / Rules.TICK)


## Une attaque de a, puis on laisse voler les flèches. Rend les dégâts subis par b.
func _strike(sim: MatchSim, a: Fighter, b: Fighter, aim: Vector3, ticks := 50) -> float:
	var before := b.hp
	b.heading = atan2(b.pos.x - a.pos.x, b.pos.z - a.pos.z) # face à a : dans le dos, le coup vaudrait plus
	a.intent.aim = aim.normalized()
	a.intent.attack = true
	var windup := _windup(a)
	sim.step()
	if a.weapon() == "bow" and a.arrows > 0: # bandé à fond avant de relâcher
		for k in roundi(Rules.DRAW_FULL / Rules.TICK):
			sim.step()
	a.intent.attack = false
	for k in ticks + windup:
		sim.step()
	return before - b.hp


func _test_weapons() -> void:
	for key: String in Rules.WEAPONS:
		var stats: Dictionary = Rules.WEAPONS[key]
		if Rules.is_instrument(key): # ne frappe pas : son absence d'effet est jugée par music_test
			continue
		if Rules.is_weaponless(key): # un outil ne frappe ni ne garde
			_check(stats.damage == 0.0 and not Rules.can_guard(key, 0) and not Rules.can_charge(key)
					and not Rules.can_aim(key), "%s : un outil qui se bat" % key)
			continue
		var ranged: bool = stats.speed > 0.0
		var reach: float = stats.range
		for offset: float in [-0.5 if ranged else -0.05, 3.0 if ranged else 0.05]:
			var sim := _arena()
			var a := sim.fighters[0]
			var b := sim.fighters[1]
			_give(a, key, 10)
			var start := -reach * 0.5 - 1.0 if ranged else 30.0
			_put(sim, a, start, LINE_Z)
			_put(sim, b, start + reach + offset, LINE_Z)
			# La flèche tombe : on vise assez haut pour toucher la poitrine.
			var aim := Vector3.RIGHT
			if ranged:
				var pitch := Rules.launch_pitch(reach + offset, 1.0 - Rules.SHOT_HEIGHT, stats.speed)
				aim = Rules.unzeroed(Vector3(cos(pitch), sin(pitch), 0.0), stats.speed)
			var hurt := _strike(sim, a, b, aim, 80 if ranged else 0)
			var expected: float = stats.damage if offset < 0.0 else 0.0
			_check(is_equal_approx(hurt, expected), "%s à %.2f m : %.1f dégâts au lieu de %.1f" % [
					key, reach + offset, hurt, expected])
		# Angle : demi-angle en mêlée, écart à la trajectoire pour les tirs.
		for k in 2:
			var sim := _arena()
			var a := sim.fighters[0]
			var b := sim.fighters[1]
			_give(a, key, 10)
			_put(sim, a, 0.0, LINE_Z)
			if ranged:
				_put(sim, b, 20.0, LINE_Z + (0.5 if k == 0 else 0.75))
			else:
				var angle: float = deg_to_rad(stats.angle + (-2.0 if k == 0 else 2.0))
				var at := Vector2(1.2, 0).rotated(angle)
				_put(sim, b, at.x, LINE_Z + at.y)
			var hurt := _strike(sim, a, b, Vector3.RIGHT, 30 if ranged else 0)
			_check((hurt > 0.0) == (k == 0), "%s : angle ou largeur, cas %d, %.1f dégâts" % [key, k, hurt])
		# Délai entre deux attaques, bouton maintenu.
		var sim := _arena()
		var a := sim.fighters[0]
		_give(a, key, 10)
		a.intent.attack = true
		var at_ticks: Array[int] = []
		for t in 130:
			# L'arc se relâche une fois bandé, puis on le reprend aussitôt.
			a.intent.attack = a.draw < Rules.DRAW_FULL - 0.001
			sim.step()
			for e in sim.events:
				if e.t == "attack" and e.id == a.id:
					at_ticks.append(sim.tick)
		var gap := roundi(stats.cooldown / Rules.TICK)
		if key == "bow": # bander, lâcher, puis la reprise
			gap = maxi(gap, roundi((Rules.DRAW_FULL + Rules.RECOVERY) / Rules.TICK) + 1)
		_check(at_ticks.size() >= 2 and at_ticks[1] - at_ticks[0] == gap,
				"%s : délai de %s tics au lieu de %d" % [key,
				at_ticks[1] - at_ticks[0] if at_ticks.size() >= 2 else -1, gap])
	# Dénivelé, et poings quand les flèches manquent.
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "spear")
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 32.0, LINE_Z)
	b.pos.y += 2.1
	_check(_strike(sim, a, b, Vector3.RIGHT, 0) == 0.0, "coup porté malgré 2,1 m de dénivelé")
	_put(sim, b, 31.0, LINE_Z)
	_give(a, "bow", 0)
	_check(is_equal_approx(_strike(sim, a, b, Vector3.RIGHT, 0), 8.0), "arc sans flèche : pas un coup de poing")
	_give(a, "crossbow", 3)
	_strike(sim, a, b, Vector3.RIGHT, 0)
	_check(a.arrows == 2, "un tir ne consomme pas une flèche")


func _test_armor_and_truce() -> void:
	for level in 4:
		for key: String in ["sword", "bow"]:
			var sim := _arena()
			var a := sim.fighters[0]
			var b := sim.fighters[1]
			_give(a, key, 5)
			b.armor = level
			_put(sim, a, 30.0, LINE_Z)
			_put(sim, b, 32.0, LINE_Z)
			var expected: float = Rules.WEAPONS[key].damage * Rules.ARMOR_FACTOR[level]
			var hurt := _strike(sim, a, b, Vector3.RIGHT, 10)
			_check(is_equal_approx(hurt, expected), "armure %d contre %s : %.2f au lieu de %.2f" % [
					level, key, hurt, expected])
	var sim := _arena()
	sim.tick = 100
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "sword")
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 32.0, LINE_Z)
	_check(_strike(sim, a, b, Vector3.RIGHT, 0) == 0.0, "dégâts pendant la trêve")


func _test_walls() -> void:
	# Le donjon entre le tireur et la cible.
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "bow", 5)
	_put(sim, a, -30.0, 0.0)
	_put(sim, b, 30.0, 0.0)
	_check(_strike(sim, a, b, Vector3.RIGHT) == 0.0, "une flèche traverse le donjon")
	_check(not sim.ground.line_clear(a.pos + Vector3.UP, b.pos + Vector3.UP), "vue à travers le donjon")
	# Un rempart de village, mince, entre deux combattants à portée de lance.
	var walls := _data.buildings.filter(func(w: Dictionary) -> bool: return w.kind == "town_wall")
	_check(not walls.is_empty(), "aucun rempart sur l'île")
	var tried := 0
	for wall: Dictionary in walls:
		var out := Vector3(0, 0, 1).rotated(Vector3.UP, wall.rot)
		var from: Vector3 = wall.pos + out * 1.3
		var to: Vector3 = wall.pos - out * 1.3
		if absf(sim.ground.ground_y(from.x, from.z) - sim.ground.ground_y(to.x, to.z)) > 1.0:
			continue
		sim = _arena()
		a = sim.fighters[0]
		b = sim.fighters[1]
		_put(sim, a, from.x, from.z)
		_put(sim, b, to.x, to.z)
		_give(a, "spear")
		_check(_strike(sim, a, b, -out, 0) == 0.0, "un coup de lance traverse un rempart")
		_give(a, "bow", 5)
		_check(_strike(sim, a, b, -out, 10) == 0.0, "une flèche traverse un rempart")
		tried += 1
		if tried == 3:
			break
	_check(tried > 0, "aucun rempart à terrain égal")


func _test_heal() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	a.hp = 50.0
	a.bandages = 2
	a.intent.heal = true
	for k in 59:
		sim.step()
	_check(a.hp == 50.0 and a.bandages == 2, "soin rendu avant 3 s")
	sim.step()
	sim.step()
	_check(a.hp == 90.0 and a.bandages == 1, "soin : %.0f PV, %d bandage(s)" % [a.hp, a.bandages])
	a.intent.heal = true
	sim.step()
	a.intent.attack = true
	sim.step()
	a.intent.attack = false
	for k in 70:
		sim.step()
	_check(a.hp == 90.0 and a.bandages == 1, "attaquer n'annule pas le soin")
	a.intent.heal = true
	for k in 62:
		sim.step()
	_check(a.hp == 100.0 and a.bandages == 0, "les PV dépassent 100 ou le bandage reste")
	# On marche sans courir pendant le soin (mouvement d'un bot).
	var bot := sim.fighters[4]
	_put(sim, bot, 0.0, LINE_Z)
	bot.hp = 50.0
	bot.bandages = 1
	bot.intent.heal = true
	bot.intent.run = true
	bot.intent.move_dir = Vector3.RIGHT
	for k in 40:
		sim.step()
	_check(bot.pos.x > 0.0 and bot.pos.x <= Rules.WALK_SPEED * 2.0 + 0.01,
			"bot en soin : %.1f m en 2 s" % bot.pos.x)


## Chaque objet de soin : durée, PV rendus, choix sans préciser.
func _test_supplies() -> void:
	for kind: String in Rules.CONSUMABLES:
		var sim := _arena()
		var a := sim.fighters[0]
		var item: Dictionary = Rules.CONSUMABLES[kind]
		a.hp = 10.0
		a.supplies = {kind: 1}
		a.intent.heal = true
		var ticks := roundi(float(item.seconds) / Rules.TICK)
		for k in ticks - 1:
			sim.step()
		_check(a.hp == 10.0 and a.supplies[kind] == 1, "%s : rendu trop tôt" % kind)
		for k in 2:
			sim.step()
		_check(a.hp == minf(10.0 + item.heal, Rules.MAX_HP) and a.supplies[kind] == 0,
				"%s : %.0f PV, reste %d" % [kind, a.hp, a.supplies[kind]])
	var all := {"bandage": 1, "food": 1, "potion": 1}
	_check(Rules.best_supply(all, 15.0) == "food" and Rules.best_supply(all, 35.0) == "bandage"
			and Rules.best_supply(all, 95.0) == "potion" and Rules.best_supply({}, 10.0) == "",
			"choix du soin")


## Un coup reçu ou une course annule sans consommer ; la brume et la marche non.
func _test_heal_interrupted() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "dagger")
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 31.0, LINE_Z)
	b.hp = 50.0
	b.supplies = {"bandage": 1}
	b.intent.heal = true
	sim.step()
	_check(b.heal_left > 0.0, "soin pas commencé")
	_strike(sim, a, b, Vector3.RIGHT)
	_check(b.hp < 50.0 and b.heal_left == 0.0 and b.bandages == 1, "frappé : soin pas annulé")
	# Humain qui marche : le soin continue ; qui court : annulé.
	for run: bool in [false, true]:
		sim = _arena()
		a = sim.fighters[0]
		_put(sim, a, -20.0, LINE_Z)
		a.hp = 50.0
		a.supplies = {"bandage": 1}
		a.intent.aim = Vector3.RIGHT
		a.intent.heal = true
		sim.step()
		var speed := Rules.RUN_SPEED if run else Rules.WALK_SPEED
		a.intent.run = run
		for k in 30:
			var to := a.pos + Vector3(speed * Rules.TICK, 0, 0)
			to.y = sim.ground.ground_y(to.x, to.z)
			_claim(sim, a, to)
		_check((a.heal_left == 0.0) == run and a.bandages == 1,
				"%s pendant un soin : reste %.1f s" % ["course" if run else "marche", a.heal_left])
	# La brume blesse sans interrompre.
	sim = _arena()
	a = sim.fighters[0]
	a.hp = 50.0
	a.supplies = {"bandage": 1}
	sim.tick = roundi(1300.0 / Rules.TICK)
	_put(sim, a, 600.0, 0.0)
	a.intent.heal = true
	for k in 30:
		sim.step()
	_check(a.hp < 50.0 and a.heal_left > 0.0, "la brume annule le soin")


## Sac limité, objets jetés, messages du serveur et objets du mort.
func _test_bag() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, 30.0, LINE_Z)
	var take := func(kind: String, amount: int) -> int:
		var id := sim.add_loot(kind, "", amount, a.pos + Vector3(1.0, 0, 0))
		a.intent.pickup = id
		sim.step()
		return id
	take.call("bandage", 3)
	take.call("food", 2)
	# Sac plein : une nourriture est lâchée pour la seconde potion, meilleure.
	var rest: int = take.call("potion", 2)
	_check(Rules.bag_count(a.supplies) == Rules.BAG_SIZE and a.supplies.potion == 2 and a.supplies.food == 1
			and not sim.loot.has(rest), "sac plein : %s" % [a.supplies])
	rest = take.call("food", 1)
	_check(sim.loot.has(rest) and a.supplies.food == 1, "objet moins bon pris malgré le sac plein")
	var server := MatchServer.new()
	server.sim = sim
	server.receive(1, {"k": "act", "a": "drop", "v": 2}) # un bandage
	sim.step()
	# La nourriture laissée là est reprise toute seule dans la place libre ; pas ce qu'on jette.
	sim.step()
	_check(a.bandages == 2 and a.supplies.food == 2 and Rules.bag_count(a.supplies) == Rules.BAG_SIZE,
			"bandage pas jeté : %s" % [a.supplies])
	# En passant, sans touche : un soin libre est pris, pas celui de quelqu'un.
	a.supplies = {}
	var free := sim.add_loot("food", "", 1, a.pos + Vector3(1.0, 0, 0))
	var owned := sim.add_loot("potion", "", 1, a.pos + Vector3(-1.0, 0, 0), 0)
	sim.step()
	_check(not sim.loot.has(free) and sim.loot.has(owned), "ramassage en passant : %s" % [a.supplies])
	sim.remove_loot(owned)
	_give(a, "bow", 5)
	server.receive(1, {"k": "act", "a": "drop", "v": 0})
	sim.step()
	_check(a.weapons == ["", ""] and a.arrows == 5 and sim.loot.values().any(
			func(l: Dictionary) -> bool: return l.item == "bow"), "arme pas jetée")
	for v: int in [-1, 2 + Rules.CONSUMABLES.size(), 99]:
		server.receive(1, {"k": "act", "a": "drop", "v": v})
		server.receive(1, {"k": "act", "a": "heal", "v": v if v != 2 + Rules.CONSUMABLES.size() else 4})
		_check(a.intent.drop == -1 and not a.intent.heal, "valeur %d acceptée" % v)
	a.hp = 10.0
	server.receive(1, {"k": "act", "a": "heal", "v": 2}) # la nourriture, demandée
	sim.step()
	_check(a.heal_item == "food" and a.heal_left > 0.0, "soin choisi : %s" % a.heal_item)


## Le butin de soin suit la zone : potions seulement vers le centre.
func _test_supply_zones() -> void:
	var sim := MatchSim.new()
	sim.setup(_data, _match_seed, 0)
	var seen := {}
	var poor := 0
	for item: Dictionary in sim.loot.values():
		if not Rules.CONSUMABLES.has(item.kind):
			continue
		seen[item.kind] = true
		for v in _data.villages:
			if v.tier == 1 and item.kind == "potion" \
					and Vector2(item.pos.x - v.pos.x, item.pos.z - v.pos.y).length() < v.radius * 0.9:
				poor += 1
	_check(seen.size() == Rules.CONSUMABLES.size() and poor == 0,
			"soins au sol : %s, %d potion(s) au niveau 1" % [seen.keys(), poor])


func _test_pickup() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, 30.0, LINE_Z)
	var take := func(kind: String, item: String, amount: int, away := 1.0) -> int:
		var id := sim.add_loot(kind, item, amount, a.pos + Vector3(away, 0, 0))
		a.intent.pickup = id
		sim.step()
		return id
	take.call("weapon", "dagger", 0)
	take.call("weapon", "bow", 12)
	_check(a.weapons == ["dagger", "bow"] and a.arrows == 12, "deux cases : %s, %d" % [a.weapons, a.arrows])
	take.call("weapon", "axe", 0)
	var dropped := sim.loot.values().filter(func(l: Dictionary) -> bool: return l.item == "dagger")
	_check(a.weapons == ["axe", "bow"] and dropped.size() == 1, "échange de l'arme active : %s" % [a.weapons])
	a.intent.slot = 1
	sim.step()
	_check(a.weapon() == "bow", "changement de case")
	for id in sim.loot.keys():
		sim.remove_loot(id)
	var far: int = take.call("weapon", "sword", 0, 2.6)
	_check(sim.loot.has(far), "objet pris à plus de 2,5 m")
	take.call("armor", "", 2)
	var weak: int = take.call("armor", "", 1)
	_check(a.armor == 2 and sim.loot.has(weak), "armure moins bonne prise")
	take.call("bandage", "", 4)
	var rest: int = take.call("bandage", "", 3)
	_check(a.bandages == 5 and sim.loot[rest].amount == 2, "maximum de bandages")
	a.arrows = 35
	rest = take.call("arrows", "", 10)
	_check(a.arrows == 40 and sim.loot[rest].amount == 5, "maximum de flèches")
	for id in sim.loot.keys():
		sim.remove_loot(id)
	sim.add_loot("armor", "", 1, a.pos + Vector3(0.2, 0, 0)) # pas meilleure : à ignorer
	sim.add_loot("armor", "", 3, a.pos + Vector3(1.5, 0, 0))
	a.intent.pickup = Rules.PICK_NEAREST
	sim.step()
	_check(a.armor == 3, "le plus proche objet utile n'est pas pris")


func _test_death_drops() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "sword")
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 32.0, LINE_Z)
	b.hp = 5.0
	b.weapons = ["bow", "axe"]
	b.armor = 1
	b.bandages = 3
	b.arrows = 9
	_strike(sim, a, b, Vector3.RIGHT, 0)
	_check(not b.alive and a.kills == 1 and b.rank == 16 and sim.alive_count == 15,
			"mort : rang %d, %d vivant(s)" % [b.rank, sim.alive_count])
	var found := {}
	for item: Dictionary in sim.loot_near(b.pos, 3.0):
		found[item.kind + item.item] = item.amount
	_check(found == {"weaponbow": 0, "weaponaxe": 0, "armor": 1, "bandage": 3, "arrows": 9},
			"objets du corps : %s" % [found])


func _test_loot() -> void:
	var sim := MatchSim.new()
	sim.setup(_data, _match_seed, 0)
	var reach := _data.walk_field()
	var total := 0
	for v in _data.villages:
		total += Rules.LOOT[v.tier].count
	total += Rules.LOOT[-1].count * _data.spawns.size() + Rules.LOOT[4].count
	for place in _data.places:
		var loot: Dictionary = PlaceCatalog.PLACES[place.kind].loot
		total += loot.each.size() + int(loot.random)
	for cave in _data.caves:
		total += CaveCatalog.LOOT[cave.tier].each.size() + int(CaveCatalog.LOOT[cave.tier].random)
	_check(sim.loot.size() == total, "%d objets au lieu de %d" % [sim.loot.size(), total])
	var courtyard := 0
	var unreachable := 0
	var indoors := 0
	for item: Dictionary in sim.loot.values():
		var p: Vector3 = item.pos
		var cell := _data.index_at(p.x, p.z)
		var from_centre := Vector2(p.x, p.z).length()
		if from_centre < 46.0: # salle du trône : dedans, sur une case libre
			courtyard += 1
			if _data.blocked[cell] == 1 or not ThroneHall.inside(p.x, p.z, 1.0):
				unreachable += 1
		elif not sim.ground.homes.at(p.x, p.z).is_empty():
			# Dans une maison : la porte doit être accessible et l'objet hors des meubles, à son étage.
			var home := sim.ground.homes.at(p.x, p.z)
			indoors += 1
			if sim.ground.homes.open_cell(_data, home.outside, reach) < 0 \
					or not sim.ground.is_free(p.x, p.z, p.y):
				unreachable += 1
		elif reach[cell] < 0:
			unreachable += 1
	_check(courtyard == Rules.LOOT[4].count, "%d objets dans la salle du trône" % courtyard)
	_check(unreachable == 0, "%d objet(s) inaccessible(s)" % unreachable)
	_check(indoors >= 60, "%d objet(s) seulement dans les maisons" % indoors)
	for v in _data.villages:
		var near := sim.loot_near(Vector3(v.pos.x, 0, v.pos.y), v.radius)
		_check(near.size() >= Rules.LOOT[v.tier].count, "village de niveau %d : %d objets" % [v.tier, near.size()])
	var armed := 0
	for spawn in _data.spawns:
		if sim.loot_near(spawn, 40.5).any(func(l: Dictionary) -> bool:
				return (l.item in Rules.LOOT[-1].weapons
						and Vector2(l.pos.x - spawn.x, l.pos.z - spawn.z).length() >= 14.5)):
			armed += 1
	_check(armed == _data.spawns.size(), "%d départs avec une arme à 15-40 m" % armed)


func _test_mist() -> void:
	# [temps, ouverture, rayon, dégâts]
	var cases := [
		[0.0, -1.0, 1000.0, 1.0], [179.9, -1.0, 1000.0, 1.0], [270.0, -1.0, 900.0, 1.0],
		[360.0, -1.0, 800.0, 2.0], [480.0, -1.0, 800.0, 2.0], [660.0, -1.0, 550.0, 3.0],
		[780.0, -1.0, 550.0, 4.0], [960.0, -1.0, 320.0, 5.0], [1050.0, -1.0, 320.0, 6.0],
		[1199.999, -1.0, 150.0, 6.0],
		[1200.0, 1200.0, 150.0, 8.0], [1380.0, 1200.0, 60.0, 10.0], [1440.0, 1200.0, 60.0, 12.0],
		[1500.0, 1200.0, 30.0, 12.0], [1560.0, 1200.0, 0.0, 12.0], [600.0, 600.0, 633.33, 8.0],
	]
	for c: Array in cases:
		var mist := Rules.mist_at(c[0], c[1])
		_check(absf(mist.radius - c[2]) < 0.1 and mist.damage == c[3],
				"brume à %.1f s (portes %.0f) : rayon %.1f, %.0f PV/s" % [c[0], c[1], mist.radius, mist.damage])
	var sim := _arena()
	var a := sim.fighters[0]
	a.armor = 3
	sim.tick = 3600 * 2
	a.pos = Vector3(0, 0, 900) # hors du disque de 800 m
	for k in 20:
		sim.step()
	_check(is_equal_approx(a.hp, 98.0), "brume : %.2f PV après 1 s à 2 PV/s, armure 3" % a.hp)


func _test_gates() -> void:
	var sim := _arena()
	for f in sim.fighters:
		f.alive = f.id <= 11
	sim.alive_count = 11
	sim.step()
	_check(sim.gate_time < 0.0 and not sim.ground.gates_open, "portes ouvertes à 11 vivants")
	sim.fighters[10].pos = Vector3(2000, 0, 0)
	sim.fighters[10].hp = 0.01
	var opened := false
	for k in 8:
		sim.step()
		opened = opened or sim.events.any(func(e: Dictionary) -> bool: return e.t == "gates")
	_check(opened and sim.alive_count == 10 and sim.ground.gates_open, "portes fermées à 10 vivants")
	_check(sim.ground.is_free(0.0, 55.0) and sim.ground.is_free(-52.0, 3.0), "passage des portes bloqué")
	_check(not sim.ground.is_free(8.0, 55.0), "le mur à côté de la porte est libre")
	sim = _arena()
	_check(not sim.ground.is_free(0.0, 55.0), "passage libre portes fermées")
	sim.tick = roundi(Rules.GATE_TIME / Rules.TICK) - 2
	sim.step()
	_check(sim.gate_time < 0.0, "portes ouvertes avant 20 min")
	sim.step()
	_check(absf(sim.gate_time - Rules.GATE_TIME) < 0.001, "portes à 20 min : %.2f" % sim.gate_time)


## Deux derniers combattants qui se tuent au même tic.
func _duel(hp_a: float, hp_b: float, kills_b: int) -> int:
	var sim := _arena()
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.alive_count = 2
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	_give(a, "sword")
	_give(b, "sword")
	a.hp = hp_a
	b.hp = hp_b
	b.kills = kills_b
	_put(sim, a, 30.0, LINE_Z)
	_put(sim, b, 32.0, LINE_Z)
	a.intent.aim = Vector3.RIGHT
	b.intent.aim = Vector3.LEFT
	a.intent.attack = true
	b.intent.attack = true
	sim.step()
	a.intent.attack = false
	b.intent.attack = false
	for k in _windup(a):
		sim.step()
	var alive := sim.fighters.filter(func(f: Fighter) -> bool: return f.alive)
	_check(alive.size() == 1 and sim.alive_count == 1 and alive[0].id == sim.winner_id
			and alive[0].rank == 1 and sim.fighters[2 - sim.winner_id].rank == 2,
			"égalité : pas un gagnant et un seul")
	return sim.winner_id


func _test_tie() -> void:
	_check(_duel(10.0, 20.0, 0) == 2, "égalité : les PV d'avant le tic")
	_check(_duel(10.0, 10.0, 3) == 2, "égalité : puis les éliminations")
	_check(_duel(10.0, 10.0, 0) == 1, "égalité : puis le plus petit numéro")
	# Rayon nul : la brume tue tout le monde, il reste un gagnant.
	var sim := _arena()
	sim.gate_time = 0.0
	sim.tick = 10000 # finale terminée : ouverte à 0 s, elle part de 1 000 m et dure 493 s
	for f in sim.fighters:
		f.pos = Vector3(30, 0, 30)
		f.hp = 0.05 if f.id != 9 else 0.3
		f.awake = true
	sim.step()
	_check(sim.winner_id == 9 and sim.alive_count == 1, "brume finale : gagnant %d, %d vivant(s)" % [
			sim.winner_id, sim.alive_count])


func _test_boots() -> void:
	var best := Rules.BOOT_PACE.size() - 1
	var slowest_run := INF
	var slowest_walk := INF
	for kind: String in Catalog.KINDS:
		var ride: Dictionary = Catalog.KINDS[kind].get("ride", {})
		if not ride.is_empty():
			slowest_run = minf(slowest_run, ride.run)
			slowest_walk = minf(slowest_walk, ride.walk)
	var run := Rules.move_speed(true, false, false, false, false, false, false, false,
			Rules.MAX_HP, best)
	_check(run <= slowest_run * 0.92 and Rules.walk_speed(best) < slowest_walk,
			"bottes : %.2f m/s à pied pour %.2f au plus lent des chevaux" % [run, slowest_run])
	_check(Rules.move_speed(true, false, true, false, false, false, false, false, Rules.MAX_HP,
			best) == Rules.GUARD_SPEED, "bottes : la garde n'accélère pas")
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, -30.0, LINE_Z)
	for level: int in [1, 3, 2]:
		sim.add_loot("boots", "", level, a.pos)
		sim.take(a, Rules.PICK_NEAREST)
	_check(a.boots == 3, "bottes ramassées : niveau %d au lieu de 3" % a.boots)
	_check(sim.loot.values().filter(func(i: Dictionary) -> bool:
			return i.kind == "boots").size() == 2, "les anciennes bottes restent au sol")
	for id in sim.loot.keys():
		sim.remove_loot(id)
	sim._die(a, 0, "mist")
	_check(a.boots == 0 and sim.loot.values().any(func(i: Dictionary) -> bool:
			return i.kind == "boots" and i.amount == 3), "les bottes ne tombent pas à la mort")
	for zone: int in [1, 2, 3]:
		var low: Array = Rules.LOOT[zone].boots
		var high: Array = Rules.LOOT[zone + 1].boots
		_check(low.max() <= high.max() and low.min() <= high.min(), "bottes : pas meilleures vers le centre")


## La brume finale reste plus lente qu'un marcheur, même blessé, et finit par tout couvrir.
func _test_finale_pace() -> void:
	for gate: float in [200.0, 600.0, 900.0, Rules.GATE_TIME]:
		var fastest := 0.0
		var t := gate
		var radius: float = Rules.mist_at(t, gate).radius
		while radius > 0.0 and t < gate + 900.0:
			t += 1.0
			var next: float = Rules.mist_at(t, gate).radius
			fastest = maxf(fastest, radius - next)
			radius = next
		_check(fastest <= Rules.FINALE_SPEED + 0.01 and radius == 0.0
				and Rules.FINALE_SPEED < Rules.WALK_SPEED * Rules.HURT_SLOWEST,
				"portes à %.0f s : brume à %.2f m/s, rayon final %.1f" % [gate, fastest, radius])


## Le serveur juge à la vitesse des bottes portées : acceptée avec, refusée sans.
func _test_boot_claims() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	var best := Rules.BOOT_PACE.size() - 1
	var step := Rules.RUN_SPEED * Rules.boot_pace(best) * Rules.TICK
	for boots: int in [best, 0]:
		_put(sim, a, -30.0, LINE_Z)
		a.boots = boots
		sim._budget.erase(a.id)
		var refusals := 0
		for k in 300:
			var dir := Vector3.RIGHT if (k / 40) % 2 == 0 else Vector3.LEFT
			a.intent.aim = dir
			a.intent.run = true
			a.stamina = Rules.MAX_STAMINA
			a.winded = false
			sim.refused.clear()
			_claim(sim, a, a.pos + dir * step)
			refusals += int(a.id in sim.refused)
		_check(refusals == 0 if boots > 0 else refusals > 5,
				"vitesse des meilleures bottes, niveau %d porté : %d refus" % [boots, refusals])


func _claim(sim: MatchSim, f: Fighter, to: Vector3) -> bool:
	f.intent.has_claim = true
	f.intent.claim = to
	sim.step()
	return f.pos == to


func _test_claims() -> void:
	_test_boot_claims()
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, -30.0, LINE_Z)
	var step := Rules.RUN_SPEED * Rules.TICK
	a.intent.aim = Vector3.RIGHT # il regarde où il court
	a.intent.run = true
	var accepted := 0
	for k in 60:
		accepted += int(_claim(sim, a, a.pos + Vector3(step, 0, 0)))
	_check(accepted == 60, "course normale : %d pas sur 60 acceptés" % accepted)
	var before := a.pos
	_check(not _claim(sim, a, a.pos + Vector3(8, 0, 0)) and a.pos == before and 1 in sim.refused,
			"saut de 8 m accepté")
	# Un tricheur qui court deux fois trop vite finit refusé.
	var refusals := 0
	for k in 60:
		_claim(sim, a, a.pos - Vector3(step * 2.0, 0, 0))
		refusals += int(1 in sim.refused)
	_check(refusals > 10, "vitesse double : %d refus sur 60" % refusals)
	_put(sim, a, -30.0, LINE_Z)
	_check(not _claim(sim, a, a.pos + Vector3(0.1, 20, 0)), "20 m au-dessus du sol accepté")
	_check(not _claim(sim, a, a.pos + Vector3(0.1, -3, 0)), "3 m sous le sol accepté")
	_put(sim, a, 54.8, 30.0)
	_check(not _claim(sim, a, a.pos + Vector3(0.4, 0, 0)), "enceinte fermée franchie")
	a.pos = Vector3(IslandData.HALF - 4.0, 0, 0)
	_check(not _claim(sim, a, a.pos + Vector3(0.3, 0, 0)), "sortie du monde acceptée")


## Une roulade acceptée n'est pas corrigée ; courir garde levée l'est.
func _test_claims_combat() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, -30.0, LINE_Z)
	for k in 20:
		sim.step()
	a.intent.roll = true
	a.intent.roll_dir = Vector3.RIGHT
	var accepted := 0
	for k in 9:
		accepted += int(_claim(sim, a, a.pos + Vector3(Rules.ROLL_SPEED * Rules.TICK, 0, 0)))
	_check(accepted == 9, "roulade d'un humain : %d pas sur 9 acceptés" % accepted)
	_put(sim, a, -30.0, LINE_Z)
	a.intent.block = true
	a.intent.run = true
	var refusals := 0
	for k in 40:
		_claim(sim, a, a.pos + Vector3(Rules.RUN_SPEED * Rules.TICK, 0, 0))
		refusals += int(1 in sim.refused)
	_check(refusals > 10, "course garde levée : %d refus sur 40" % refusals)
	a.intent.block = false
	_put(sim, a, -30.0, LINE_Z)
	for k in 20:
		sim.step()
	a.intent.block = true
	refusals = 0
	for k in 40:
		_claim(sim, a, a.pos + Vector3(Rules.GUARD_SPEED * Rules.TICK, 0, 0))
		refusals += int(1 in sim.refused)
	_check(refusals == 0, "marche garde levée : %d refus" % refusals)


## Positions groupées (deux messages par tic) : mentir sur la visée intermédiaire ne fait
## pas reculer à pleine vitesse ; une vraie volte-face dans une rafale passe.
func _test_trail_aim() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	_put(sim, a, -30.0, LINE_Z)
	var step := Rules.RUN_SPEED * Rules.TICK
	a.intent.run = true
	var from := a.pos.x
	var refusals := 0
	for k in 100: # il recule vers -x en regardant l'ennemi en +x
		a.intent.trail.append([a.pos + Vector3(-step, 0, 0), Vector3.LEFT])
		a.intent.aim = Vector3.RIGHT
		refusals += int(not _claim(sim, a, a.pos + Vector3(-step, 0, 0)))
		if a.pos.x < -40.0:
			from += 20.0
			a.pos.x += 20.0
	var pace := (from - a.pos.x) / (100.0 * Rules.TICK)
	_check(refusals > 10 and pace < Rules.RUN_SPEED * 0.85,
			"recul en mentant sur la visée : %.1f m/s, %d refus" % [pace, refusals])
	# Honnête : 0,3 s de course en une seule rafale, puis il se retourne.
	_put(sim, a, -30.0, LINE_Z)
	sim._budget.erase(a.id)
	sim._turn.clear()
	a.intent.aim = Vector3.RIGHT
	for k in 20:
		sim.step()
	for k in 6:
		a.intent.trail.append([a.pos + Vector3(step * (k + 1), 0, 0), Vector3.RIGHT])
	var turned := a.pos + Vector3(step * 6, 0, 0)
	a.intent.aim = Vector3.LEFT
	sim.refused.clear()
	_check(_claim(sim, a, turned) and a.pos == turned and not a.id in sim.refused,
			"volte-face honnête dans une rafale refusée")


## La course se paie au mètre accepté : ni une direction nulle, ni des positions
## groupées, ni la demande de course coupée au moment de l'envoi ne l'évitent.
func _test_run_cost() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	var speed := Rules.RUN_SPEED * Rules.TICK
	# [tics entre deux positions, course coupée à l'envoi, vitesse, coût attendu en 4 s]
	var full := Rules.RUN_DRAIN * 4.0
	for case: Array in [[1, false, speed, full], [1, false, 0.0, 0.0], [4, false, speed, full],
			[8, false, speed, full], [2, true, speed, full]]:
		_put(sim, a, -30.0, LINE_Z)
		sim._budget.erase(a.id)
		sim._ran_until.clear()
		a.intent.aim = Vector3.RIGHT
		a.intent.move_dir = Vector3.ZERO
		a.intent.run = true
		for k in 20:
			sim.step()
		a.stamina = Rules.MAX_STAMINA
		var sign := 1.0
		var refusals := 0
		for k in 80:
			if (k + 1) % int(case[0]) == 0:
				if absf(a.pos.x + 30.0) > 8.0:
					sign = -signf(a.pos.x + 30.0)
					a.intent.aim = Vector3.RIGHT * sign
				a.intent.run = not case[1]
				a.intent.has_claim = true
				a.intent.claim = a.pos + Vector3(sign * float(case[2]) * int(case[0]), 0, 0)
				sim.step()
				refusals += int(a.id in sim.refused)
				a.intent.run = true
			else:
				sim.step()
		var spent := Rules.MAX_STAMINA - a.stamina
		_check(refusals == 0 and absf(spent - float(case[3])) < 1.5,
				"course %s : %.1f d'endurance au lieu de %.1f, %d refus" % [case, spent, case[3], refusals])


## En réseau, l'accueil ne porte que le numéro public : un invité ne recalcule ni le butin
## ni les départs, et voit le même ciel que l'hôte. Sans numéro public, rien ne change.
func _test_secret_seed() -> void:
	var seeds := MatchServer.draw_seeds()
	_check(seeds != MatchServer.draw_seeds() and seeds[1] > 0, "numéros non tirés au sort")
	var host := MatchServer.new()
	host.start(_data, seeds[0], 1, "solo", "", seeds[1])
	var welcome: Dictionary = host.take_messages(1)[0]
	_check(welcome.match_seed == seeds[1] and not seeds[0] in welcome.values(), "secret envoyé")
	# Un hasard tiré par hash() du secret n'aurait que 32 bits : passer par sim.seed_for().
	for file in DirAccess.get_files_at("res://src/creatures"):
		if file.ends_with(".gd"):
			var code := FileAccess.get_file_as_string("res://src/creatures/" + file)
			for line in code.split("\n"):
				_check(not ("hash(" in line and "match_seed" in line), "%s tire son hasard du secret" % file)
	var caves := FileAccess.get_file_as_string("res://src/game/cave_loot.gd")
	_check(not "match_seed, \"" in caves and "seed_for(" in caves, "le butin des grottes tire son hasard du secret")
	var guess := MatchSim.new()
	guess.setup(_data, welcome.match_seed, 1)
	_check(hash(guess.loot) != hash(host.sim.loot), "butin deviné")
	var spawns := func(sim: MatchSim) -> Array:
		return sim.fighters.map(func(f: Fighter) -> Vector3: return f.pos)
	_check(spawns.call(guess) != spawns.call(host.sim), "départs devinés")
	var sky := Weather.new()
	sky.setup(_data.seed_value, welcome.match_seed, _data.settings)
	for t: float in [0.0, 300.0, 900.0]:
		_check(sky.at(t) == host.sim.weather.at(t), "météo différente à %.0f s" % t)
	var other := MatchSim.new()
	other.setup(_data, seeds[0] + 2, 1, "solo", seeds[1])
	_check(hash(other.loot) != hash(host.sim.loot), "le secret ne change pas le butin")
	var plain := MatchSim.new()
	plain.setup(_data, 7, 1)
	_check(plain.public_seed == 7 and plain.seed_for() == hash([_data.seed_value, 7]),
			"hors ligne, la graine a changé")


## Même île et même numéro de partie, sans humain : même gagnant, même durée.
func _test_replay() -> void:
	var runs: Array = []
	for k in 2:
		var server := MatchServer.new()
		server.start(_data, _match_seed, 0)
		var sim := server.sim
		while sim.winner_id == 0 and sim.time < 1700.0:
			server.tick()
		var state := []
		for f in sim.fighters:
			state.append([f.rank, f.kills, f.pos])
		runs.append([sim.winner_id, sim.tick, hash(state)])
	print("Rejeu : gagnant %d, %d tics puis gagnant %d, %d tics" % [runs[0][0], runs[0][1],
			runs[1][0], runs[1][1]])
	_check(runs[0][0] != 0 and runs[0] == runs[1], "la même partie rejouée diffère : %s / %s" % [runs[0], runs[1]])


func _test_separation() -> void:
	# Deux bots au même point s'écartent.
	var sim := _arena()
	var a := sim.fighters[4]
	var b := sim.fighters[5]
	a.awake = true
	b.awake = true
	_put(sim, a, 0.0, LINE_Z)
	_put(sim, b, 0.0, LINE_Z)
	for k in 8:
		sim.step()
	var gap := Vector2(a.pos.x - b.pos.x, a.pos.z - b.pos.z).length()
	_check(gap >= Rules.MIN_SEPARATION - 0.01, "deux bots à %.2f m" % gap)
	# Contre un humain, seul le bot bouge, et pas dans un mur.
	sim = _arena()
	var h := sim.fighters[0]
	a = sim.fighters[4]
	_put(sim, h, 30.0, LINE_Z)
	_put(sim, a, 30.3, LINE_Z)
	var before := h.pos
	for k in 8:
		sim.step()
	gap = Vector2(a.pos.x - h.pos.x, a.pos.z - h.pos.z).length()
	_check(h.pos == before and gap >= Rules.MIN_SEPARATION - 0.01 and sim.ground.is_free(a.pos.x, a.pos.z),
			"humain et bot à %.2f m, humain déplacé de %.2f m" % [gap, h.pos.distance_to(before)])


func _test_human_respite() -> void:
	var sim := _arena()
	var h := sim.fighters[0]
	var bot := sim.fighters[4]
	_give(bot, "sword")
	_put(sim, h, 30.0, LINE_Z)
	_put(sim, bot, 32.0, LINE_Z)
	h.heading = -PI * 0.5 # face au bot : dans le dos, le coup vaudrait plus (techniques.gd)
	bot.awake = true
	bot.intent.aim = Vector3.LEFT
	bot.intent.attack = true
	var windup := _windup(bot)
	sim.step()
	bot.intent.attack = false
	for k in windup:
		sim.step()
	_check(is_equal_approx(Rules.MAX_HP - h.hp, 28.0 * Rules.BOT_VS_HUMAN),
			"coup d'un bot sur un humain : %.1f dégâts" % (Rules.MAX_HP - h.hp))
	# Conduit par son cerveau, pendant et après la trêve.
	for start: float in [0.0, 30.0]:
		var server := MatchServer.new()
		server.start(_data, _match_seed, 1)
		sim = server.sim
		for id in sim.loot.keys():
			sim.remove_loot(id)
		for f in sim.fighters:
			f.alive = f.id <= 2
		sim.alive_count = 2
		sim.tick = roundi(start / Rules.TICK)
		sim.time = start
		h = sim.fighters[0]
		bot = sim.fighters[1]
		_give(bot, "sword")
		_put(sim, h, 30.0, LINE_Z)
		_put(sim, bot, 31.5, LINE_Z)
		bot.last_hurt_time = start + Rules.TRUCE
		var first := -1.0
		while first < 0.0 and sim.time < start + 40.0:
			server.tick()
			if h.hp < Rules.MAX_HP:
				first = sim.time
		var earliest := maxf(start, Rules.TRUCE) + Rules.HUMAN_GRACE
		_check(first >= earliest - 0.001, "premier coup sur l'humain à %.2f s, avant %.2f" % [first, earliest])


func _test_turrets() -> void:
	var sim := _arena()
	var turrets := _data.keep_turrets()
	_check(turrets.size() == 4, "%d tourelle(s)" % turrets.size())
	var radius := IslandData.TURRET_RADIUS
	for turret in turrets:
		var c: Vector2 = turret.pos
		var out := c.normalized()
		for k in 24:
			var p := c + Vector2.from_angle(k * TAU / 24.0) * (radius - 0.05)
			_check(not sim.ground.is_free(p.x, p.y), "tourelle traversable en %s" % p)
		# Une ligne de vue qui frôle le donjon sans toucher sa boîte carrée.
		var side := out.orthogonal()
		var middle := c + out * 2.0
		var from := middle + side * 8.0
		var to := middle - side * 8.0
		var y := _data.castle_y + 1.4
		_check(not sim.ground.line_clear(Vector3(from.x, y, from.y), Vector3(to.x, y, to.y)),
				"vue à travers une tourelle")
	for match_number in 20:
		var full := MatchSim.new()
		full.setup(_data, match_number, 0)
		for item: Dictionary in full.loot.values():
			for turret in turrets:
				var d := Vector2(item.pos.x, item.pos.z).distance_to(turret.pos)
				_check(d > radius, "objet à %.1f m du centre d'une tourelle" % d)


## Une partie abandonnée se libère, île comprise (aucun cycle de références).
func _test_release() -> void:
	var refs := _abandoned_match()
	for k in refs.size():
		_check(refs[k].get_ref() == null, "partie abandonnée : référence %d toujours en mémoire" % k)


func _abandoned_match() -> Array[WeakRef]:
	var island := IslandGenerator.generate(_island_seed)
	var server := MatchServer.new()
	server.start(island, _match_seed, 0)
	for k in 40:
		server.tick()
	return [weakref(island), weakref(server), weakref(server.sim), weakref(server.bots),
			weakref(server.nav)]
