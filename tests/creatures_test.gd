extends SceneTree
## Animaux et habitants : placement, caractères, vols, gardes, butin et messages.
## godot --headless --path . -s tests/creatures_test.gd -- --seed=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Folk := preload("res://src/creatures/folk.gd")
const Archery := preload("res://src/creatures/archery.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const CaveCatalog := preload("res://src/world/cave_catalog.gd")
const Massif := preload("res://src/world/massif.gd")
const BossVersions := preload("res://src/world/boss_versions.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const CLEAR_WAYS := 24 ## directions où le terrain des essais doit être dégagé
const START := 100.0 ## secondes : la trêve est finie, il fait jour
const START_REACH := 40.0 ## m autour d'un départ : son arme attend au pied d'un arbre

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _seed := 1
var _data: IslandData
var _server: MatchServer
var _place := Vector2.INF ## milieu d'un grand terrain dégagé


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
			_seed = arg.substr(7).to_int()
	_data = IslandGenerator.generate(_seed)
	_tests()
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _tests() -> void:
	_test_catalog()
	_test_placement()
	_test_population()
	_test_archers()
	_test_arrows()
	_test_shy()
	_test_hunter()
	_test_far_from_home()
	_test_defender()
	_test_guards()
	_test_wall()
	_test_leash()
	_test_theft()
	_test_forgiven()
	_test_loot_places()
	_test_player_kill_is_no_crime()
	_test_death_and_food()
	_test_messages()


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, message])


# --- Scène d'essai -----------------------------------------------------------

## Une partie dont il ne reste que deux combattants, sans créature, sur un terrain plat.
func _arena(humans := 2) -> Fighter:
	_server = MatchServer.new()
	_server.start(_data, 1, humans)
	var sim := _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	if _place == Vector2.INF:
		_place = _find_place()
	_put(sim.fighters[1], Vector2(400, 0)) # hors de portée de tout
	return sim.fighters[0]


func _find_place() -> Vector2:
	for i in range(0, IslandData.N * IslandData.N, 7):
		var p := _data.cell_pos(i)
		if _data.inland[i] < 0.1 or p.length() < 150.0:
			continue
		var ok := true
		for k in CLEAR_WAYS:
			var side := p + Vector2.from_angle(k * TAU / CLEAR_WAYS) * 28.0
			ok = ok and _server.nav.straight_clear(p, side) and not _server.sim.ground.in_bush(
					Vector3(p.x, _data.height_at(p.x, p.y), p.y)) \
					and _server.sim.ground.line_clear(_at(p) + Vector3.UP, _at(side) + Vector3.UP) \
					and not _server.sim.ground.crops_between(_at(p) + Vector3.UP, _at(side) + Vector3.UP) # on s'y voit
		if ok:
			return p
	_check(false, "aucun terrain dégagé")
	return Vector2.ZERO


func _at(p: Vector2) -> Vector3:
	return Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)


## offset : depuis le milieu du terrain.
func _put(f: Fighter, offset: Vector2) -> void:
	f.pos = _at(_place + offset)


## Tournée vers le milieu du terrain.
func _spawn(kind: String, offset: Vector2) -> Creature:
	var pop := _server.sim.population
	var c := pop._add(_server.sim, kind, _place + offset, 500, 0 if Catalog.is_resident(kind) else -1)
	c.heading = atan2(offset.x, offset.y)
	c.span_ticks = 1
	c.rest_until = 1e9 # pas de promenade pendant l'essai
	return c


func _run_for(seconds: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for k in roundi(seconds / Rules.TICK):
		_server.tick()
		events.append_array(_server.sim.events)
	return events


# --- Données et placement ----------------------------------------------------

func _test_catalog() -> void:
	for kind: String in Catalog.KINDS:
		var stats: Dictionary = Catalog.KINDS[kind]
		_check(stats.temper in ["shy", "tame", "defend", "hunter", "meek", "guard", "escort"], "%s : caractère inconnu" % kind)
		var weapon: String = stats.get("weapon", "fists")
		_check(Rules.WEAPONS.has(weapon) and Rules.WEAPONS[weapon].speed == 0.0, "%s : arme %s" % [kind, weapon])
		_check(Catalog.is_resident(kind) != Folk.of(kind).is_empty(), "%s : un modèle pour chaque habitant, et pour eux seuls" % kind)
		_check(Catalog.is_resident(kind) or stats.has("cart") or AnimalView.SHAPES.has(kind) or BossView.SHAPES.has(stats.get("figure", ""))
				or CreaturesView.VIEWS.has(stats.get("view", "")),
				"%s : pas de forme" % kind)
		if stats.temper == "defend":
			_check(stats.has("close"), "%s : distance de charge manquante" % kind)


func _test_placement() -> void:
	var server := MatchServer.new()
	server.start(_data, 1, 0)
	var sim := server.sim
	var found := {}
	var threat := {"Plage": 0.0, "Côte": 0.0, "Arrière-pays": 0.0, "Hautes terres": 0.0}
	for c in sim.population.list:
		found[c.kind] = found.get(c.kind, 0) + 1
		_check(sim.ground.is_free(c.pos.x, c.pos.z), "%s dans un obstacle" % c.kind)
		_check(absf(c.pos.y - sim.ground.ground_y(c.pos.x, c.pos.z)) < 0.01, "%s hors du sol" % c.kind)
		var zone := _data.zone_name(c.pos.x, c.pos.z)
		if threat.has(zone) and c.stats.has("weapon"):
			var arm: Dictionary = Rules.WEAPONS[c.weapon()]
			threat[zone] += c.hp * float(arm.damage) * c.strength / float(arm.cooldown)
		if c.stats.temper in ["hunter", "defend"]:
			for s in _data.spawns:
				_check(s.distance_to(c.pos) > 40.0, "%s à côté d'un départ" % c.kind)
	var in_caves := {}
	for cave: Dictionary in _data.caves:
		for line: Array in cave.spec.crew[cave.tier]:
			in_caves[line[0]] = true
	var cave_only := {}
	for spec: Dictionary in CaveCatalog.CAVES.values():
		for crew: Array in spec.crew.values():
			for line: Array in crew:
				cave_only[line[0]] = true
	var absent := BossVersions.absent(_data)
	for kind: String in Catalog.KINDS:
		if Catalog.KINDS[kind].has("convoy"): # n'arrive qu'à l'événement (convoy_test.gd)
			_check(not found.has(kind), "%s présent avant le convoi" % kind)
		elif Catalog.KINDS[kind].get("summoned", false): # n'existe qu'une fois appelé (dragon_test.gd)
			_check(not found.has(kind), "%s présent sans avoir été appelé" % kind)
		elif kind in cave_only: # une sorte des grottes : là exactement où leur niveau la demande
			_check(found.has(kind) == (kind in in_caves), "%s : présent %s, attendu %s" % [kind, found.has(kind), kind in in_caves])
		elif kind in absent: # une autre version de ce boss habite l'île
			_check(not found.has(kind), "%s présent, alors qu'une autre version a été tirée" % kind)
		else:
			_check(found.has(kind), "aucun %s" % kind)
	_check(threat["Plage"] + threat["Côte"] < threat["Arrière-pays"]
			and threat["Arrière-pays"] < threat["Hautes terres"], "le danger ne croît pas vers le centre : %s" % threat)
	var again := MatchServer.new()
	again.start(_data, 1, 0)
	var same := again.sim.population.list.size() == sim.population.list.size()
	for k in sim.population.list.size():
		same = same and again.sim.population.list[k].pos == sim.population.list[k].pos
	_check(same, "deux parties de même numéro ont des créatures différentes")


# --- Habitants et tireurs ----------------------------------------------------

## Sur plusieurs îles : autant de gardes qu'avant (VILLAGERS et CASTLE), deux fois plus de
## civils que les premiers installés, et une part des gardes armés selon le lieu.
func _test_population() -> void:
	for seed_value in [_seed, 2, 3, 5, 8]:
		var server := MatchServer.new()
		var data: IslandData = _data if seed_value == _seed else IslandGenerator.generate(seed_value)
		server.start(data, 1, 0)
		var sim := server.sim
		var guards := {} ## village -> gardes
		var civils := 0
		var first := 0 ## civils de l'ancienne population : VILLAGERS et habitués
		var newcomers := 0
		var expected := 0
		for v in data.villages:
			for kind: String in Catalog.VILLAGERS[v.tier]:
				expected += int(Catalog.VILLAGERS[v.tier][kind]) if Catalog.KINDS[kind].temper == "guard" else 0
				first += int(Catalog.VILLAGERS[v.tier][kind]) if Catalog.KINDS[kind].temper == "meek" else 0
		var archers := {}
		var garrison := 0
		for c in sim.population.list:
			if c.stats.temper == "guard":
				if not guards.has(c.village):
					guards[c.village] = []
				guards[c.village].append(c)
			elif c.stats.temper == "meek" and not c.stats.has("plays"):
				civils += 1
				first += int(c.kind == "patron")
				newcomers += int(c.kind in ["villager", "burgher"])
			garrison += int(c.kind in ["castle_guard", "lord"])
		var count := 0
		for village: int in guards:
			count += guards[village].size()
			var tier: int = data.villages[village].tier
			var armed: Array = guards[village].filter(func(c: Creature) -> bool: return c.stats.has("archery"))
			var rule: Dictionary = Catalog.ARCHERS[tier]
			_check(armed.size() == maxi(roundi(guards[village].size() * float(rule.share)), 1),
					"île %d : %d tireurs au village %d" % [seed_value, armed.size(), village])
			for c: Creature in armed:
				_check(c.weapon() == rule.weapon and c.shield == 0, "île %d : %s armé de %s" % [
						seed_value, c.kind, c.weapon()])
				archers[c.weapon()] = archers.get(c.weapon(), 0) + 1
		_check(count == expected, "île %d : %d gardes au lieu de %d" % [seed_value, count, expected])
		_check(garrison == Catalog.CASTLE.crew.size(), "île %d : garnison de %d" % [seed_value, garrison])
		_check(civils == roundi(first * float(Catalog.CIVILIANS.factor)),
				"île %d : %d civils pour %d avant" % [seed_value, civils, first])
		_check(newcomers > 0 and archers.has("bow") and archers.has("crossbow"),
				"île %d : %s" % [seed_value, archers])
		var lord_guards: Array = sim.population.list.filter(func(c: Creature) -> bool:
			return c.kind == "castle_guard" and c.stats.has("archery"))
		_check(lord_guards.is_empty(), "île %d : %d tireur(s) dans la salle du trône" % [seed_value, lord_guards.size()])
		print("île %d : %d gardes, %d civils (avant : %d), tireurs %s" % [seed_value, count, civils,
				first, archers])
	_check(not Catalog.KINDS.militia.has("archery") and Catalog.KINDS.militia.weapon == "spear",
			"armer un garde a changé le catalogue")


## Un tireur face à un combattant recherché ; « offset » : place du garde.
func _archer(kind: String, weapon: String, offset: Vector2) -> Creature:
	var c := _spawn(kind, offset)
	Archery.arm(c, weapon)
	return c


func _arrows_of(events: Array[Dictionary], id: int) -> int:
	return events.filter(func(e: Dictionary) -> bool: return e.t == "arrow" and e.by == id).size()


func _test_archers() -> void:
	for weapon: String in Catalog.RANGED:
		# Sans droit d'attaquer : il ne tire pas.
		var f := _arena()
		_put(f, Vector2.ZERO)
		var c := _archer("soldier", weapon, Vector2(18, 0))
		_check(_arrows_of(_run_for(6.0), c.id) == 0 and f.hp == Rules.MAX_HP, "%s : tire sur un innocent" % weapon)
		# Recherché : il tire de loin, sans approcher, avec sa cadence.
		f.wanted = true
		var events := _run_for(12.0)
		var shots := _arrows_of(events, c.id)
		_check(shots >= 2 and shots <= 7, "%s : %d traits en 12 s" % [weapon, shots])
		_check(f.hp < Rules.MAX_HP, "%s : jamais touché" % weapon)
		_check(c.pos.distance_to(f.pos) > 12.0, "%s : il vient au corps à corps" % weapon)
		var info: Array = _server.sim.population.infos(f.pos, 60.0)
		_check(info.size() == 1 and info[0].weapon == weapon, "%s : arme absente du message" % weapon)

		# Un passant sur la trajectoire : il retient son trait.
		f = _arena()
		_put(f, Vector2.ZERO)
		var other := _server.sim.fighters[1]
		other.alive = true
		_put(other, Vector2(9, 0))
		c = _archer("soldier", weapon, Vector2(18, 0))
		c.stats["pace"] = 0.0
		c.pace = 0.0
		f.wanted = true
		_check(_arrows_of(_run_for(6.0), c.id) == 0 and other.hp == Rules.MAX_HP,
				"%s : tire à travers un passant" % weapon)

		# À la mort, il laisse son arme.
		var left := false
		for attempt in 20:
			f = _arena()
			c = _archer("militia", weapon, Vector2(3, 0))
			var before := _server.sim.loot.size()
			_server.sim.population.kill(c, 1)
			left = left or _server.sim.loot.values().any(func(item: Dictionary) -> bool:
				return item.kind == "weapon" and item.item == weapon)
			_check(not _server.sim.loot.values().slice(before).any(func(item: Dictionary) -> bool:
				return item.kind == "shield" or item.item == "spear"), "%s : butin de corps à corps" % weapon)
			if left:
				break
		_check(left, "%s : jamais lâchée" % weapon)


## Pas à travers les murs : derrière un mur, ni tir ni dégâts ; et l'écart se règle.
func _test_arrows() -> void:
	var wall := {}
	for b: Dictionary in _data.buildings:
		if b.kind == "castle_wall" and b.size.x > 8.0:
			wall = b
			break
	var f := _arena()
	var c := _archer("soldier", "crossbow", Vector2(5, 0))
	var out := Vector3(0, 0, 1).rotated(Vector3.UP, wall.rot)
	f.pos = _at(Vector2(wall.pos.x + out.x * 7.0, wall.pos.z + out.z * 7.0))
	c.pos = _at(Vector2(wall.pos.x - out.x * 7.0, wall.pos.z - out.z * 7.0))
	_check(not Archery.can_shoot(_server.sim, c, f, 6.0), "il vise à travers un mur")
	_put(f, Vector2.ZERO)
	c.pos = _at(_place + Vector2(15, 0))
	f.wanted = true
	_check(Archery.can_shoot(_server.sim, c, f, 6.0), "il ne vise pas en terrain dégagé")
	var exact := Archery.aim(c, f)
	c.aim_error = Vector2(deg_to_rad(10.0), 0.0)
	_check(exact.angle_to(Archery.aim(c, f)) > deg_to_rad(8.0), "l'écart de visée ne change rien")


# --- Caractères --------------------------------------------------------------

func _test_shy() -> void:
	for kind: String in ["rabbit", "deer"]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		# Immobile, on se fait remarquer de moins loin (Catalog.SNEAK_NOTICE).
		var c := _spawn(kind, Vector2(6, 0))
		_server.sim.population.update_awake(_server.sim)
		_run_for(2.5)
		_check(c.pos.distance_to(f.pos) > 15.0, "%s ne fuit pas (%.1f m)" % [kind, c.pos.distance_to(f.pos)])
		_check(c.foe == 0 and f.hp == Rules.MAX_HP, "%s attaque" % kind)


func _test_hunter() -> void:
	for kind: String in ["wolf", "bear"]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		_spawn(kind, Vector2(7, 0))
		var mate := _spawn(kind, Vector2(20, 12))
		mate.heading = 0.0
		_run_for(0.5)
		_check(mate.foe == f.id, "%s : la bande ne vient pas en renfort" % kind)
		_run_for(4.0)
		_check(f.hp < Rules.MAX_HP, "%s n'attaque pas" % kind)
		_server.sim.population._cells.clear()
	# Trop loin de chez lui, il renonce.
	var prey := _arena()
	_put(prey, Vector2.ZERO)
	var wolf := _spawn("wolf", Vector2(8, 0))
	_run_for(1.0)
	_check(wolf.foe == prey.id, "le loup ne chasse pas")
	wolf.home += Vector2(float(wolf.stats.leash) + 5.0, 0)
	_run_for(0.5)
	_check(wolf.foe == 0, "le loup poursuit sans fin")


## Frappé loin de chez lui, il se défend quand même.
func _test_far_from_home() -> void:
	for kind: String in ["wolf", "bear", "boar", "soldier"]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		var c := _spawn(kind, Vector2(1.5, 0))
		c.home += Vector2(float(c.stats.leash) + 6.0, 0)
		c.last_hurt_by = f.id
		c.last_hurt_time = _server.sim.time
		_run_for(4.0)
		_check(f.hp < Rules.MAX_HP, "%s ne riposte pas loin de chez lui" % kind)


func _test_defender() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	var boar := _spawn("boar", Vector2(12, 0))
	_run_for(3.0)
	_check(boar.foe == 0, "le sanglier charge un passant à 12 m")
	f.pos = boar.pos + Vector3(3, 0, 0)
	f.speed = Rules.RUN_SPEED
	_run_for(3.0)
	_check(f.hp < Rules.MAX_HP, "le sanglier ne se défend pas à 3 m")


func _test_guards() -> void:
	for kind: String in ["militia", "soldier"]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		var guard := _spawn(kind, Vector2(5, 0))
		_run_for(3.0)
		_check(guard.foe == 0 and f.hp == Rules.MAX_HP, "%s attaque un innocent" % kind)
		f.wanted = true
		_run_for(4.0)
		_check(f.hp < Rules.MAX_HP, "%s n'attaque pas un hors-la-loi" % kind)
	# Hors de vue, il cherche le hors-la-loi.
	var outlaw := _arena()
	_put(outlaw, Vector2.ZERO)
	outlaw.wanted = true
	var seeker := _spawn("soldier", Vector2(27, 0))
	seeker.heading += PI
	_run_for(6.0)
	_check(outlaw.hp < Rules.MAX_HP, "le soldat ne cherche pas le hors-la-loi")
	# Dans un buisson, il le perd.
	var hider := _arena()
	_put(hider, Vector2.ZERO)
	hider.wanted = true
	_server.sim.ground._covers.bushes[Vector2i((_place / 16.0).floor())] = [Vector3(_place.x, _place.y, 2.0)]
	var tracker := _spawn("soldier", Vector2(15, 0))
	tracker.foe = hider.id
	_run_for(2.0)
	_check(tracker.foe == 0 and hider.hp == Rules.MAX_HP, "le soldat trouve un hors-la-loi caché")
	# Frapper un habitant devant un garde.
	var thug := _arena()
	_put(thug, Vector2.ZERO)
	var farmer := _spawn("farmer", Vector2(1.2, 0))
	var witness := _spawn("soldier", Vector2(9, 0))
	thug.intent.aim = Vector3.RIGHT
	thug.intent.attack = true
	_server.sim.step()
	thug.intent.attack = false
	var events := _run_for(1.0)
	_check(farmer.hp < float(farmer.stats.hp), "le fermier n'est pas touché")
	_check(thug.wanted and events.any(func(e: Dictionary) -> bool: return e.t == "crime" and e.crime == "assault"),
			"frapper un fermier n'est pas un crime")
	_check(witness.foe == thug.id, "le soldat laisse faire")
	_run_for(2.0)
	_check(farmer.foe == 0 and farmer.pos.distance_to(thug.pos) > 5.0, "le fermier ne fuit pas")


## La laisse (leash.gd) : au-delà de la distance au village, le garde abandonne, ne tire
## plus et rentre ; l'avis de recherche demeure et il reprend quand on revient.
func _test_leash() -> void:
	var slack: float = Catalog.VILLAGE_LEASH.slack
	var beyond: float = Catalog.VILLAGE_LEASH.beyond
	# Les gardes des villages sont attachés, pas la garnison ni les habitants paisibles.
	var server := MatchServer.new()
	server.start(_data, 1, 0)
	for c in server.sim.population.list:
		var guard: bool = c.stats.temper == "guard" and c.village >= 0
		_check((c.ward != Vector2.INF) == guard, "%s : laisse à tort ou à raison" % c.kind)
		if guard:
			var v: Dictionary = _data.villages[c.village]
			_check(c.ward == v.pos and is_equal_approx(c.ward_reach, float(v.radius) + beyond),
					"%s : mauvaise laisse" % c.kind)
	for weapon: String in ["", "bow", "crossbow"]:
		var f := _arena()
		_put(f, Vector2(5, 0))
		var c := _spawn("soldier", Vector2.ZERO)
		if weapon != "":
			Archery.arm(c, weapon)
		c.ward = _place
		c.ward_reach = 20.0
		c.steady_until = INF
		f.wanted = true
		f.hp = 10000.0
		_run_for(1.0)
		_check(c.foe == f.id, "%s : le garde attaché n'engage pas" % weapon)
		# Le garde s'est avancé ; le hors-la-loi part au loin : il abandonne et rentre.
		c.pos = _at(_place + Vector2(14, 0))
		_server.sim.population.moved(c)
		_put(f, Vector2(0, 24))
		var events: Array[Dictionary] = []
		var nearest := INF
		var hp := 0.0
		var dropped := false
		for k in 270:
			events.append_array(_run_for(Rules.TICK))
			nearest = minf(nearest, Vector2(c.pos.x, c.pos.z).distance_to(c.home))
			dropped = dropped or (k < 10 and c.foe == 0)
			if k == 30: # le temps qu'un carreau déjà parti retombe
				events.clear()
				hp = f.hp
		_check(dropped and f.wanted, "%s : il poursuit au-delà de la laisse" % weapon)
		_check(_arrows_of(events, c.id) == 0 and f.hp == hp and c.foe == 0, "%s : il frappe hors de la laisse" % weapon)
		_check(nearest < 3.0 and not c.returning, "%s : il ne rentre pas à son poste (%.1f m)" % [weapon, nearest])
		# Dans la marge : pas encore.
		_put(f, Vector2(20.0 - slack * 0.5, 0))
		_run_for(2.0)
		_check(c.foe == 0, "%s : aller-retour au bord" % weapon)
		_put(f, Vector2(20.0 - slack - 1.0, 0))
		_run_for(1.0)
		_check(c.foe == f.id, "%s : il ne reprend pas près du village" % weapon)
	# Frappé au contact au-delà de la laisse : il riposte sans avancer.
	var f := _arena()
	var c := _spawn("soldier", Vector2(10, 0))
	c.ward = _place
	c.ward_reach = 9.0
	c.steady_until = INF
	_put(f, Vector2(11.4, 0))
	c.last_hurt_by = f.id
	c.last_hurt_time = _server.sim.time
	var from := c.pos
	_run_for(2.0)
	_check(f.hp < Rules.MAX_HP, "au contact, il ne se défend pas")
	_check(c.pos.distance_to(from) < 0.5, "au contact, il avance au-delà de la laisse")
	# Frappé de loin au-delà : rien.
	_put(f, Vector2(20, 0))
	c.last_hurt_time = _server.sim.time
	_run_for(0.5)
	_check(c.foe == 0, "frappé de loin, il sort de sa laisse")


## Voleur collé au mur dans une maison, garde de l'autre côté : il passe par la porte.
func _test_wall() -> void:
	var tried := 0
	for kind: String in ["soldier", "militia"]:
		var f := _arena()
		var sim := _server.sim
		for home: Dictionary in sim.ground.homes.list:
			var xf: Transform3D = home.xf
			var spots := []
			for z: float in [0.0, 0.8, -0.8, 1.6, -1.6]:
				for side: float in [-1.0, 1.0]:
					var into: Vector3 = xf * Vector3(side * (home.half.x - 0.75), 0, z)
					var out: Vector3 = xf * Vector3(side * (home.half.x + 0.6), 0, z)
					if spots.is_empty() and sim.ground.is_free(into.x, into.z) and sim.ground.is_free(out.x, out.z) \
							and into.distance_to(out) < 1.6 and not sim.ground.line_clear(into + Vector3.UP, out + Vector3.UP):
						spots = [Vector2(into.x, into.z), Vector2(out.x, out.z)]
			var way := PackedVector2Array() if spots.is_empty() else _server.nav.path(spots[1], spots[0])
			if way.is_empty():
				continue
			var length := 0.0 # le tour jusqu'à la porte, qui peut passer par le pont d'un canal
			for k in way.size() - 1:
				length += way[k].distance_to(way[k + 1])
			tried += 1
			f.pos = _at(spots[0])
			f.wanted = true
			var guard := _spawn(kind, spots[1] - _place)
			_run_for(maxf(12.0, length / Rules.WALK_SPEED + 6.0))
			_check(f.hp < Rules.MAX_HP, "%s reste derrière le mur (%.1f m)" % [kind, guard.pos.distance_to(f.pos)])
			break
	_check(tried == 2, "aucune maison pour l'essai du mur")


func _test_theft() -> void:
	# [témoin tourné vers le voleur, objet du village, crime attendu]
	for case: Array in [[true, true, true], [false, true, false], [true, false, false]]:
		var f := _arena()
		_put(f, Vector2.ZERO)
		var witness := _spawn("farmer", Vector2(8, 0))
		if not case[0]:
			witness.heading += PI
		var id := _server.sim.add_loot("bandage", "", 1, f.pos, 0 if case[1] else -1)
		f.intent.pickup = id
		var events := _run_for(0.1)
		_check(f.bandages == 1, "objet non ramassé")
		_check(f.wanted == case[2], "vol %s : recherché = %s" % [case, f.wanted])
		var told := events.filter(func(e: Dictionary) -> bool: return e.t == "crime").size()
		_check(told == int(case[2]), "vol %s : %d annonce(s)" % [case, told])
	var owned := _server.sim.loot.values().filter(func(i: Dictionary) -> bool: return i.owner >= 0)
	_check(owned.size() > 30, "seulement %d objets appartiennent aux villages" % owned.size())
	for item: Dictionary in owned:
		var home := _server.sim.ground.homes.at(item.pos.x, item.pos.z)
		_check(not home.is_empty() and home.village == item.owner, "objet du village hors d'une maison")


## L'avis de recherche s'efface, sauf si un nouveau crime est vu ; les gardes renoncent.
func _test_forgiven() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	_server.sim.population._accuse(f, "theft")
	var span := Catalog.WANTED_SECONDS
	f.wanted_until = _server.sim.time + 5.0 # presque oublié
	_spawn("farmer", Vector2(8, 0))
	f.intent.pickup = _server.sim.add_loot("bandage", "", 1, f.pos, 0)
	_run_for(0.1)
	_check(f.wanted_until > _server.sim.time + span - 1.0, "un nouveau vol ne repousse pas l'oubli")
	f = _arena()
	_put(f, Vector2.ZERO)
	f.hp = 10000.0
	_server.sim.population._accuse(f, "theft")
	f.wanted_until = _server.sim.time + 3.0
	var guard := _spawn("soldier", Vector2(9, 0))
	_run_for(2.0)
	_check(f.wanted and guard.foe == f.id and f.hp < 10000.0, "le garde n'attaque pas le voleur")
	var events := _run_for(1.5)
	_check(not f.wanted and events.any(func(e: Dictionary) -> bool: return e.t == "forgiven" and e.id == f.id), "crime jamais oublié")
	var hp := f.hp
	_run_for(3.0)
	_check(guard.foe == 0 and f.hp == hp, "le garde poursuit encore après l'oubli")


## Ni arme ni armure dans la rue, du butin libre partout, et des maisons abandonnées.
func _test_loot_places() -> void:
	for match_seed in [1, 2, 3]:
		var server := MatchServer.new()
		server.start(_data, match_seed, 0)
		var sim := server.sim
		var free := {}
		var vacant := 0
		var caved := 0 # butin des grottes, en plus de celui dont on mesure ici le partage
		for home: Dictionary in sim.ground.homes.list:
			vacant += int(home.vacant)
		_check(vacant > 0 and vacant < sim.ground.homes.list.size(), "%d maisons abandonnées" % vacant)
		for item: Dictionary in sim.loot.values():
			var p := Vector2(item.pos.x, item.pos.z)
			if p.length() < IslandData.CASTLE_HALF:
				continue
			var home := sim.ground.homes.at(p.x, p.y)
			if Massif.under_rock(_data, item.pos) > 0.0: # une grotte (caves_test.gd), pas une rue
				caved += 1
				continue
			_check(not home.is_empty() or not item.kind in ["armor", "shield"], "%s dehors" % item.kind)
			# Hors départs (une arme au pied d'un arbre) : dans un village, les armes sont dedans.
			if item.kind == "weapon" and home.is_empty() and not Array(_data.spawns).any(
					func(s: Vector3) -> bool: return Vector2(s.x, s.z).distance_to(p) <= START_REACH):
				_check(not _data.villages.any(func(v: Dictionary) -> bool:
						return p.distance_to(v.pos) < float(v.radius)), "arme dehors au village %s" % p)
			_check((item.owner >= 0) == (not home.is_empty() and not home.vacant), "propriétaire de %s" % item.kind)
			if item.owner < 0:
				for k in _data.villages.size():
					if p.distance_to(_data.villages[k].pos) < float(_data.villages[k].radius):
						free[k] = free.get(k, 0) + 1
		for c in sim.population.list:
			# Les bandits, eux, campent dans des lieux qui ne sont à personne.
			if c.is_resident() and not c.stats.get("outlaw", false):
				var home := sim.ground.homes.at(c.pos.x, c.pos.z)
				_check(home.is_empty() or not home.vacant, "%s dans une maison abandonnée" % c.kind)
		var total := 0
		for k in _data.villages.size():
			total += free.get(k, 0)
			_check(free.get(k, 0) >= 1, "village %d : rien à prendre sans voler" % k)
		_check(total >= (sim.loot.size() - caved) * 0.25, "seulement %d objets libres dans les villages" % total)


## Tuer un autre joueur n'est pas un crime, même devant un garde.
func _test_player_kill_is_no_crime() -> void:
	var f := _arena()
	var other := _server.sim.fighters[1]
	_server.sim.alive_count = 5
	_put(f, Vector2.ZERO)
	_put(other, Vector2(1.2, 0))
	other.hp = 5.0
	var guard := _spawn("soldier", Vector2(6, 0))
	f.intent.aim = Vector3.RIGHT
	f.intent.attack = true
	_run_for(1.0)
	_check(not other.alive, "l'autre joueur n'est pas mort")
	_check(not f.wanted and guard.foe == 0, "tuer un joueur a été pris pour un crime")


# --- Mort, viande et messages ------------------------------------------------

func _test_death_and_food() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	var alive := _server.sim.alive_count
	var rabbit := _spawn("rabbit", Vector2(1.0, 0))
	rabbit.hp = 1.0
	rabbit.span_ticks = 0
	f.intent.aim = Vector3.RIGHT
	f.intent.attack = true
	_server.sim.step()
	f.intent.attack = false
	var events: Array[Dictionary] = []
	for k in 10:
		_server.sim.step()
		events.append_array(_server.sim.events)
	_check(not rabbit.alive, "le lapin survit")
	_check(events.any(func(e: Dictionary) -> bool: return e.t == "slain" and e.id == rabbit.id and e.by == f.id),
			"mort du lapin non annoncée")
	_check(_server.sim.alive_count == alive and f.kills == 0, "un lapin compte comme un joueur")
	_check(_server.sim.population.near(rabbit.pos, 5.0).is_empty(), "le lapin mort est encore là")
	var meat := _server.sim.loot_near(f.pos, 4.0).filter(func(i: Dictionary) -> bool: return i.kind == "food")
	_check(meat.size() == 1, "pas de viande")
	if meat.is_empty():
		return
	# La viande va dans le sac ; elle se mange ensuite, avec un temps d'utilisation.
	f.pos = meat[0].pos
	f.hp = 50.0
	f.intent.pickup = meat[0].id
	_server.sim.step()
	_check(f.supplies.get("food", 0) == 1 and f.hp == 50.0 and not _server.sim.loot.has(meat[0].id),
			"la viande ne va pas dans le sac : %s, %.0f PV" % [f.supplies, f.hp])
	var eat: float = Rules.CONSUMABLES.food.seconds
	f.intent.heal = true
	_run_for(eat * 0.5)
	_check(f.heal_left > 0.0 and f.hp == 50.0 and f.supplies.food == 1, "mangée sans délai")
	_run_for(eat)
	_check(is_equal_approx(f.hp, 50.0 + float(Rules.CONSUMABLES.food.heal)) and f.supplies.food == 0,
			"la viande ne nourrit pas (%.0f)" % f.hp)
	# Un coup de bête interrompt le repas, sans le consommer.
	f.supplies["food"] = 1
	f.hp = 90.0
	var wolf := _spawn("wolf", Vector2(f.pos.x + 1.0, f.pos.z) - _place)
	wolf.foe = f.id
	f.intent.heal = true
	_server.tick()
	_check(f.heal_left > 0.0, "le repas ne commence pas")
	var hit := _run_for(eat * 0.9)
	_check(hit.any(func(e: Dictionary) -> bool: return e.t == "interrupted" and e.id == f.id)
			and f.hp < 90.0 and f.supplies.food == 1, "le loup n'interrompt pas le repas (%.0f PV)" % f.hp)


func _test_messages() -> void:
	var f := _arena()
	_put(f, Vector2.ZERO)
	f.wanted = true
	var near := _spawn("deer", Vector2(30, 0))
	_server.take_messages(1)
	_run_for(0.2)
	var snaps := _server.take_messages(1).filter(func(m: Dictionary) -> bool: return m.k == "snap")
	_check(not snaps.is_empty(), "aucun instantané")
	if snaps.is_empty():
		return
	var seen: Array = snaps[-1].creatures
	_check(seen.size() == 1 and seen[0].id == near.id and seen[0].kind == "deer", "créature absente de l'instantané")
	_check(snaps[-1].me.wanted, "le joueur ne sait pas qu'il est recherché")
	# La visée et les collisions du joueur en tiennent compte.
	var client := MatchClient.new()
	client._read(snaps[-1])
	_check(near.pos in client.bodies(), "on ne peut pas viser le cerf")
	_check(client.creature_title(near.id) == "Un cerf", "nom du cerf : %s" % client.creature_title(near.id))
	# Tué par une bête : le message dit laquelle.
	var wolf := _spawn("wolf", Vector2(1.0, 0))
	f.hp = 1.0
	wolf.foe = f.id
	_server.sim.alive_count = 5
	var events := _run_for(3.0)
	_check(events.any(func(e: Dictionary) -> bool: return e.t == "died" and e.get("by_kind", "") == "wolf"),
			"la mort ne nomme pas le loup")
