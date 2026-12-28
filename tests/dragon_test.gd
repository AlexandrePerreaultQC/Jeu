extends SceneTree
## Le Dragon de brume : la montagne, l'énigme des trois échos, la porte, le verglas, l'œuf,
## l'arrivée du ciel, les envols, le gel, la lame de givre, et ce qu'on en voit et entend.
## godot --headless --path . -s tests/dragon_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
const DragonHunt := preload("res://src/bots/dragon_hunt.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const DragonView := preload("res://src/view/dragon_view.gd")
const DragonGestures := preload("res://src/view/dragon_gestures.gd")
const DragonSiteView := preload("res://src/view/dragon_site_view.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS := [1, 2, 8]
const START := 100.0

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _data: IslandData
var _server: MatchServer
var _heard: Array = []       ## événements depuis le dernier _begin


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_test_data()
	for seed_value: int in SEEDS:
		_test_mountain(seed_value)
	_data = IslandGenerator.generate(SEEDS[0])
	_test_riddle()
	_test_gate_and_ice()
	_test_egg_and_arrival()
	_test_flights()
	_test_reach_and_reward()
	_test_frost()
	_test_mark()
	_test_reach_of_news()
	_test_cliff()
	_test_wall_foot()
	_test_bots_path()
	_test_island_print()
	_test_views()
	_test_follower()
	_test_around_rock()
	_test_bot_quest()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


## Une partie neuve où seul le joueur 1 vit.
func _begin() -> Fighter:
	_server = MatchServer.new()
	_server.start(_data, 1, 1)
	var sim := _server.sim
	for f in sim.fighters:
		f.alive = f.id == 1
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	_heard.clear()
	var f: Fighter = sim.fighters[0]
	f.weapons[0] = "sword"
	f.active_slot = 0
	return f


func _ticks(seconds: float, each := Callable()) -> void:
	for k in roundi(seconds / Rules.TICK):
		if each.is_valid():
			each.call(k)
		_server.tick()
		_heard.append_array(_server.sim.events)


func _events(kind: String) -> Array:
	return _heard.filter(func(e: Dictionary) -> bool: return e.t == kind)


## Le joueur va se planter devant ce point et le frappe une fois.
func _strike(f: Fighter, target: Vector3, from: Vector2) -> void:
	var side := (from - Vector2(target.x, target.z)).normalized()
	var p := Vector2(target.x, target.z) + side * 2.2
	f.pos = Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)
	f.stamina = Rules.MAX_STAMINA
	f.hp = Rules.MAX_HP
	var before := _heard.size()
	_ticks(1.6, func(k: int) -> void:
		f.intent.aim = Vector3(-side.x, 0.0, -side.y)
		f.intent.attack = k < 2 and _heard.size() == before)
	f.intent.attack = false
	_ticks(DragonCatalog.STRIKE_PAUSE + 0.5)


func _statue(k: int) -> Vector3:
	var at: Vector2 = _data.dragon.statues[k]
	return Vector3(at.x, _data.dragon.court_y, at.y)


func _solve(f: Fighter) -> void:
	for k: int in _server.sim.dragon.order:
		_strike(f, _statue(k), _data.dragon.court)


## Un bot en état, parti pour la quête : il lit la stèle, ouvre la porte, monte et brise l'œuf.
## Derrière un rocher, le bot blessé en fait le tour au lieu de pousser contre lui.
func _test_around_rock() -> void:
	var rocks: Array = _data.dragon.rocks
	for rock: Vector2 in rocks:
		for k in 8:
			var side := Vector2.from_angle(TAU * k / 8.0)
			var pos := rock + side * 2.4
			var goal := rock - side * DragonHunt.COVER
			var nearest := INF
			for step in 200:
				pos = pos.move_toward(DragonHunt.around(rocks, pos, goal), 0.2)
				nearest = minf(nearest, pos.distance_to(rock))
			_check(pos.distance_to(goal) < 0.5 and nearest > DragonCatalog.ROCK_SIZE.x / 2.0,
					"rocher %s, côté %d : arrivé à %.1f m, passé à %.1f m" % [rock, k, pos.distance_to(goal), nearest])


func _test_bot_quest() -> void:
	var server := MatchServer.new()
	server.start(_data, 1, 0, "solo")
	var sim := server.sim
	for f in sim.fighters:
		f.alive = f.id == 1
	for c in sim.population.list.duplicate():
		sim.population.remove(c)
	var bot := sim.fighters[0]
	var court: Vector2 = _data.dragon.court
	bot.pos = Vector3(court.x, sim.ground.ground_y(court.x, court.y), court.y)
	bot.weapons[0] = "sword"
	bot.armor = 3
	sim.alive_count = Rules.FIGHTERS
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	server.tick()
	var hunt: RefCounted = server.bots.brains[bot.id].dragon
	hunt.step = hunt.Step.READ
	hunt._since = sim.time
	hunt._asked = true
	server.bots.hunters[bot.id] = true
	while sim.time < 280.0 and sim.dragon.state < DragonQuest.AWAKE:
		server.tick()
	_check(sim.dragon.state == DragonQuest.AWAKE, "un bot n'arrive pas à réveiller le dragon (état %d, étape %d)"
			% [sim.dragon.state, hunt.step])


func _test_data() -> void:
	for name: String in DragonCatalog.KINDS:
		var kind: Dictionary = Catalog.KINDS[name]
		for key: String in Catalog.moves_of(kind):
			_check(Moves.MOVES.has(key), "attaque inconnue : %s" % key)
			var gesture: String = Moves.MOVES[key].get("gesture", "")
			_check(gesture == "" or DragonGestures.GESTURES.has(gesture), "%s : pas de geste" % key)
			_check(Rules.ATTACKS.has(Moves.MOVES[key].cause), "%s : cause inconnue" % key)
		_check(DragonCatalog.PLATEAU >= float(kind.arena), "plateau plus petit que l'arène de %s" % name)
		_check(not kind.get("din", true), "%s : son fracas attirerait tous les bots" % name)
		_check(DragonView.LOOKS.has(name), "%s : pas d'apparence" % name)
	for gesture: Dictionary in DragonGestures.GESTURES.values():
		_check(DragonGestures.POSES.has(gesture.wind) and DragonGestures.POSES.has(gesture.strike), "geste sans attitude")
	_check(Moves.MOVES.has(DragonCatalog.RAIN) and Moves.MOVES.has(DragonCatalog.LANDING), "attaques d'envol inconnues")
	_check(Rules.WEAPONS.frost_blade.chill > 0.0 and Rules.cause("frost_breath").chill > 0.0, "ni la lame ni le souffle ne gèlent")
	_check("dragon_cry" in MatchServer.PUBLIC_EVENTS, "le cri du dragon n'est pas pour toute l'île")
	for what: String in Sounds.DRAGON_SOUNDS:
		_check(Sounds.SOUNDS.has(Sounds.DRAGON_SOUNDS[what]), "son inconnu : %s" % what)
	_check(float(Sounds.SOUNDS[Sounds.DRAGON_SOUNDS.dragon_cry].range) <= 0.0, "le cri d'arrivée a une portée")
	_check(float(Sounds.SOUNDS[Sounds.DRAGON_SOUNDS.dragon_roar].range) >= DragonCatalog.ROAR_HEAR, "le rugissement porte moins loin que sa nouvelle")
	for what: String in Hud.DRAGON_NEWS:
		_check(Sounds.DRAGON_SOUNDS.has(what), "annonce sans son : %s" % what)
	_check(LootView.weapon_mesh("frost_blade") != null, "la lame de givre n'a pas de forme")
	_check(DragonCatalog.ICE.any(func(patch: Array) -> bool: return float(patch[2]) >= DragonCatalog.RAMP_HALF), "aucun verglas ne barre le sentier")


## La montagne : toujours la même pour un numéro d'île, un plateau assez grand, la placette
## accessible, le sommet fermé tant que la porte l'est.
func _test_mountain(seed_value: int) -> void:
	var d := IslandGenerator.generate(seed_value)
	var site: Dictionary = d.dragon
	_check(not site.is_empty(), "île %d : pas de montagne du dragon" % seed_value)
	if site.is_empty():
		return
	var again: Dictionary = IslandGenerator.generate(seed_value).dragon
	_check(again.pos == site.pos and again.statues == site.statues and again.foot == site.foot, "île %d : la montagne change" % seed_value)
	var top: float = site.y
	var flat := true
	var highest := -INF
	for a in 12:
		for r: float in [0.0, DragonCatalog.PLATEAU * 0.5, DragonCatalog.PLATEAU - 4.0]:
			var p: Vector2 = site.pos + Vector2.from_angle(a * TAU / 12.0) * r
			flat = flat and absf(d.height_at(p.x, p.y) - top) < 0.6
	for i in d.heights.size():
		highest = maxf(highest, d.heights[i])
	_check(flat, "île %d : le plateau n'est pas plat" % seed_value)
	_check(top >= highest - 0.6, "île %d : le sommet du dragon n'est pas le plus haut (%.1f pour %.1f)" % [seed_value, top, highest])
	_check(site.kind in DragonCatalog.KINDS and again.kind == site.kind, "île %d : dragon inconnu ou changeant" % seed_value)
	var walk := d.walk_field()
	var court: Vector2 = site.court
	_check(walk[d.index_at(court.x, court.y)] >= 0, "île %d : la placette est inaccessible" % seed_value)
	_check(walk[d.index_at(site.pos.x, site.pos.y)] < 0, "île %d : on monte au sommet sans ouvrir la porte" % seed_value)
	for k in site.statues.size():
		var at: Vector2 = site.statues[k]
		_check(at.distance_to(court) <= DragonPlan.COURT + 4.0, "île %d : statue hors de la placette" % seed_value)
	# La corniche monte sans marche infranchissable, du pied au plateau.
	var steep := 0.0
	var s := 2.0
	while s < float(site.foot) - 2.0:
		var a := DragonPlan.point(site, s, 0.0)
		var b := DragonPlan.point(site, s + 2.0, 0.0)
		steep = maxf(steep, absf(d.height_at(a.x, a.y) - d.height_at(b.x, b.y)) / maxf(a.distance_to(b), 0.01))
		s += 2.0
	_check(steep < IslandData.MAX_WALK_SLOPE, "île %d : sentier trop raide (%.2f)" % [seed_value, steep])
	_check(d.buildings.filter(func(b: Dictionary) -> bool:
		return b.kind == "boulder" and Vector2(b.pos.x, b.pos.z).distance_to(site.pos) < DragonCatalog.PLATEAU).size() == DragonCatalog.ROCKS,
			"île %d : pas de rochers où se couvrir" % seed_value)
	print("Île %d : sommet à %.0f m, sentier de %.0f m, pente au plus %.2f" % [seed_value, top, float(site.foot), steep])


## Les trois échos : une erreur remet à zéro et réveille des gobelins, le bon ordre ouvre.
func _test_riddle() -> void:
	var f := _begin()
	var sim := _server.sim
	var quest: DragonQuest = sim.dragon
	var order: Array[int] = quest.order
	var sorted := order.duplicate()
	sorted.sort()
	_check(sorted == [0, 1, 2], "l'ordre n'est pas un mélange des trois statues : %s" % [order])
	var other := MatchServer.new()
	other.start(_data, 2, 1)
	var orders := {}
	for match_seed in 12:
		var probe := MatchServer.new()
		probe.start(_data, match_seed + 1, 1)
		orders[str(probe.sim.dragon.order)] = true
	_check(orders.size() >= 3, "l'ordre ne change pas d'une partie à l'autre (%d sur 12)" % orders.size())
	# Une flèche ne compte pas ; un coup à côté non plus.
	var loot_before := sim.population.list.size()
	_strike(f, _statue(order[0]), _data.dragon.court)
	_check(quest.lit == 1 and _events("echo").size() == 1 and _events("echo")[0].ok, "le premier écho juste ne répond pas")
	_strike(f, _statue(order[2]), _data.dragon.court)
	_check(quest.lit == 0 and quest.state == DragonQuest.SEALED, "une erreur ne remet pas l'énigme à zéro")
	_check(_events("echo_wake").size() == 1, "une erreur ne réveille rien")
	var woken := sim.population.list.filter(func(c: RefCounted) -> bool: return c.alive and c.group == DragonCatalog.WAKE_GROUP)
	_check(woken.size() == DragonCatalog.WAKE_COUNT and sim.population.list.size() == loot_before + DragonCatalog.WAKE_COUNT,
			"%d gobelin(s) réveillé(s) au lieu de %d" % [woken.size(), DragonCatalog.WAKE_COUNT])
	for c in woken:
		c.alive = false
	_check(not sim.ground.dragon_open, "la porte est ouverte avant l'énigme")
	_solve(f)
	_check(quest.state == DragonQuest.OPEN and sim.ground.dragon_open, "le bon ordre n'ouvre pas la porte")
	_check(_events("dragon_gate").size() == 1, "la porte s'ouvre sans le dire")
	var gate: Vector2 = _data.dragon.gate
	_check(sim.ground.is_free(gate.x, gate.y), "la porte ouverte barre encore le sentier")
	# Ouverte, les statues ne répondent plus.
	var echoes := _events("echo").size()
	_strike(f, _statue(0), _data.dragon.court)
	_check(_events("echo").size() == echoes, "une statue répond encore, la porte ouverte")


## Les positions des joueurs : pas à travers la porte close, pas debout en remontant le verglas.
func _test_gate_and_ice() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	var middle: float = float(site.foot) - DragonPlan.GATE_BACK - DragonPlan.GATE_DEPTH * 0.5
	var low := DragonPlan.point(site, middle + 0.6, 0.0)
	var high := DragonPlan.point(site, middle - 0.6, 0.0)
	f.pos = Vector3(low.x, _data.height_at(low.x, low.y), low.y)
	var claim := Vector3(high.x, _data.height_at(high.x, high.y), high.y)
	_check(not sim.dragon.claim_ok(sim, f, claim), "un joueur traverse la porte close")
	_check(not sim.ground.is_free(site.gate.x, site.gate.y), "la porte close ne barre pas les bots")
	sim.dragon.open(sim)
	_check(sim.dragon.claim_ok(sim, f, claim), "un joueur ne passe pas la porte ouverte")
	var patch: Dictionary = site.ice.filter(func(p: Dictionary) -> bool: return float(p.radius) >= DragonCatalog.RAMP_HALF)[0]
	var down := Vector3(patch.dir.x, 0.0, patch.dir.y)
	f.pos = Vector3(patch.pos.x, _data.height_at(patch.pos.x, patch.pos.y), patch.pos.y)
	_check(DragonPlan.slide(_data, f.pos, false).normalized().dot(down) > 0.99, "le verglas ne pousse pas vers le bas du sentier")
	_check(DragonPlan.slide(_data, f.pos, true) == Vector3.ZERO, "accroupi, on glisse quand même")
	_check(DragonPlan.slide(_data, f.pos + Vector3.UP * 3.0, false) == Vector3.ZERO, "on glisse en l'air")
	f.crouched = false
	f.intent.crouch = false
	_check(not sim.dragon.claim_ok(sim, f, f.pos - down * (DragonCatalog.ICE_SLACK + 0.5)), "on remonte le verglas debout")
	_check(sim.dragon.claim_ok(sim, f, f.pos + down * 2.0), "on ne peut pas redescendre le verglas")
	_check(sim.dragon.run_bonus(sim, f) >= DragonCatalog.SLIDE_SPEED, "le verglas emporte sans que le serveur l'accepte")
	f.crouched = true
	_check(sim.dragon.claim_ok(sim, f, f.pos - down * (DragonCatalog.ICE_SLACK + 0.5)), "accroupi, on ne remonte pas le verglas")
	_check(DragonCatalog.SLIDE_SPEED > Rules.RUN_SPEED, "on remonte le verglas en courant")
	# Le joueur debout ne remonte pas, même plus vite que la glissade (bottes, monture) ;
	# et se dire accroupi tout en courant ne trompe pas le serveur.
	var fast := Vector2(-down.x, -down.z) * 13.0
	_check(DragonPlan.no_climb(_data, f.pos, fast).dot(Vector2(down.x, down.z)) >= -0.001, "une monture remonte le verglas")
	_check(DragonPlan.no_climb(_data, f.pos, -fast).is_equal_approx(-fast), "le verglas freine la descente")
	f.crouched = false
	f.intent.crouch = true
	sim.dragon.claim_ok(sim, f, f.pos + down * 5.0) # remet le compte à zéro
	_check(not sim.dragon.claim_ok(sim, f, f.pos - down * (DragonCatalog.ICE_SLACK + 0.5)), "se dire accroupi suffit à remonter le verglas")
	f.intent.crouch = false
	# Un bot debout y est emporté.
	f.crouched = false
	var before := f.pos
	sim.dragon.carry(sim, f, 0.5)
	_check((f.pos - before).dot(down) > 1.0, "le verglas n'emporte pas un bot")


## L'œuf : trois coups, puis le dragon paraît loin dans le ciel, crie, descend et se pose.
func _test_egg_and_arrival() -> void:
	var f := _begin()
	var sim := _server.sim
	var quest: DragonQuest = sim.dragon
	var site: Dictionary = _data.dragon
	var egg: Vector3 = site.egg
	_check(sim.population.list.all(func(c: RefCounted) -> bool: return not c.kind in DragonCatalog.KINDS), "le dragon est là avant l'œuf")
	_strike(f, egg, site.pos + Vector2(6, 0))
	_check(quest.egg_hits == 0, "l'œuf se frappe avant que la porte soit ouverte")
	quest.open(sim)
	for k in DragonCatalog.EGG_HITS:
		_check(quest.state == DragonQuest.OPEN, "l'œuf se brise en %d coup(s)" % k)
		_strike(f, egg, site.pos + Vector2(6, 0))
	_check(quest.state == DragonQuest.AWAKE and quest.beast != null, "trois coups ne brisent pas l'œuf")
	_check(_events("egg").size() == DragonCatalog.EGG_HITS and _events("dragon_cry").size() == 1, "l'œuf ou le cri ne s'annoncent pas")
	var cry: Dictionary = _events("dragon_cry")[0]
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	_check(cry.pos.y - top.y > DragonCatalog.ARRIVE_HEIGHT * 0.5 and Vector2(cry.pos.x - top.x, cry.pos.z - top.z).length() > DragonCatalog.ARRIVE_FAR * 0.5,
			"il ne paraît pas loin dans le ciel")
	var beast: RefCounted = quest.beast
	_heard.clear()
	# Le dernier coup sur l'œuf a déjà laissé passer un peu de sa descente.
	var seen := {"lowest": INF} # un dictionnaire : une lambda ne change pas une variable d'ici
	_ticks(DragonCatalog.ARRIVE_SECONDS - 4.0, func(_k: int) -> void:
		f.hp = Rules.MAX_HP
		seen.lowest = minf(seen.lowest, beast.pos.y - top.y))
	_check(beast.boss.get("aloft", false) and seen.lowest > 0.2, "il se pose avant la fin de sa descente")
	_check(_events("warn").is_empty(), "il attaque pendant son arrivée")
	_check(_events("hurt").is_empty(), "il blesse pendant son arrivée")
	_ticks(6.0, func(_k: int) -> void: f.hp = Rules.MAX_HP)
	_check(not beast.boss.get("aloft", false) and beast.pos.distance_to(top) < 1.0, "il ne se pose pas au milieu du plateau")
	_check(_events("warn").any(func(e: Dictionary) -> bool: return e.move == DragonCatalog.LANDING), "son atterrissage ne s'annonce pas")
	_check(not _events("dragon_roar").is_empty() or beast.foe != 0, "il ne s'en prend à personne")


## Blessé, il reprend son vol et fait pleuvoir le givre, puis se repose : un long moment pour frapper.
func _test_flights() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.hatch(sim)
	var beast: RefCounted = sim.dragon.beast
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	f.pos = top + Vector3(9, 0, 0)
	var safe := func(_k: int) -> void:
		f.hp = Rules.MAX_HP
		f.pos = top + Vector3(9, 0, 0)
	_ticks(DragonCatalog.ARRIVE_SECONDS + 5.0, safe)
	_check(not beast.boss.get("aloft", false), "il ne s'est pas posé")
	for share: float in DragonCatalog.TAKEOFF_AT:
		beast.hp = float(beast.stats.hp) * share - 1.0
		_heard.clear()
		var seen := {"flew": false, "high": 0.0}
		_ticks(DragonCatalog.FLIGHT_SECONDS + 9.0, func(k: int) -> void:
			safe.call(k)
			beast.hp = float(beast.stats.hp) * share - 1.0
			seen.flew = seen.flew or beast.boss.get("aloft", false)
			seen.high = maxf(seen.high, beast.pos.y - top.y))
		_check(seen.flew and seen.high > DragonCatalog.FLIGHT_HEIGHT * 0.8, "à %d %% de sa vie, il ne s'envole pas" % roundi(share * 100.0))
		_check(not beast.boss.get("aloft", false), "il ne revient pas de son envol")
		_check(_events("warn").any(func(e: Dictionary) -> bool: return e.move == DragonCatalog.RAIN), "pas de pluie de givre pendant l'envol")
		_check(_events("warn").any(func(e: Dictionary) -> bool: return e.move == DragonCatalog.LANDING), "il se repose sans prévenir")
	# Emporté hors du plateau par un élan ou un bond, il y est ramené (sur la corniche, il
	# n'en remontait jamais).
	beast.hp = float(beast.stats.hp)
	var out := (site.pos as Vector2) + Vector2.from_angle(1.0) * (DragonCatalog.PLATEAU + 9.0)
	beast.pos = Vector3(out.x, site.y - 10.0, out.y)
	sim.population.moved(beast)
	_ticks(Rules.TICK, safe)
	_check(DragonPlan.on_plateau(site, beast.pos) and absf(beast.pos.y - float(site.y)) < 0.5,
			"tombé sur la corniche, il y reste")
	# En vol, hors d'atteinte des lames.
	beast.boss.aloft = true
	beast.pos = top + Vector3(0, DragonCatalog.FLIGHT_HEIGHT, 0)
	_check(absf(beast.pos.y - f.pos.y) >= Rules.MELEE_HEIGHT, "en vol, une épée l'atteint")
	beast.boss.erase("aloft")


## Une épée le touche malgré sa taille, et sa mort laisse la lame de givre.
func _test_reach_and_reward() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.hatch(sim)
	var beast: RefCounted = sim.dragon.beast
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	beast.boss.erase("aloft")
	sim.dragon._flight.since = -1000.0
	beast.pos = top
	sim.population.moved(beast)
	var reach: float = float(Rules.WEAPONS.sword.range) + beast.girth - 0.15
	_check(beast.girth > 1.0, "le dragon n'a pas de carrure")
	var before: float = beast.hp
	f.pos = top + Vector3(reach, 0, 0)
	f.stamina = Rules.MAX_STAMINA
	_ticks(1.2, func(k: int) -> void:
		f.hp = Rules.MAX_HP
		f.pos = top + Vector3(reach, 0, 0)
		f.intent.aim = Vector3(-1, 0, 0)
		f.intent.attack = k < 2)
	f.intent.attack = false
	_check(beast.hp < before, "une épée au bout de sa portée ne touche pas le dragon (à %.1f m)" % reach)
	beast.hp = 1.0
	_ticks(3.0, func(k: int) -> void:
		f.hp = Rules.MAX_HP
		f.stamina = Rules.MAX_STAMINA
		f.pos = top + Vector3(reach - 0.5, 0, 0)
		f.intent.aim = Vector3(-1, 0, 0)
		f.intent.attack = k % 2 == 0)
	_check(not beast.alive and sim.dragon.state == DragonQuest.DONE, "le dragon ne meurt pas")
	var prize: Array = beast.stats.drops[0]
	var found := sim.loot.values().filter(func(item: Dictionary) -> bool:
		return item.kind == prize[0] and item.item == prize[1] and item.pos.distance_to(top) < 8.0)
	_check(found.size() == 1 and (prize[0] == "weapon" or found[0].amount == prize[2]),
			"%s : sa mort ne laisse pas « %s %s %d »" % [beast.kind, prize[0], prize[1], prize[2]])
	# Ce qu'on prend à un boss ne traîne nulle part ailleurs.
	var fresh := MatchServer.new()
	fresh.start(_data, 3, 1)
	var prizes := Catalog.boss_weapons()
	_check(fresh.sim.loot.values().all(func(item: Dictionary) -> bool: return not (item.kind == "weapon" and item.item in prizes)),
			"une arme de boss traîne dans le butin")
	_check(fresh.sim.loot.values().all(func(item: Dictionary) -> bool: return item.kind != "shield" or int(item.amount) < Rules.SHIELD_NAMES.find("Écu maudit")),
			"un bouclier de boss traîne dans le butin")
	_check(fresh.sim.loot.values().all(func(item: Dictionary) -> bool: return not DragonPlan.on_plateau(site, item.pos)),
			"du butin attend sur le plateau fermé")


## Le souffle et la lame de givre gèlent : on avance moins vite, un moment.
func _test_frost() -> void:
	var f := _begin()
	var sim := _server.sim
	var court: Vector2 = _data.dragon.court
	var victim: Fighter = sim.fighters[1]
	victim.alive = true
	victim.hp = Rules.MAX_HP
	victim.armor = 0
	victim.shield = 0
	f.weapons[0] = "frost_blade"
	var here := Vector3(court.x, sim.ground.ground_y(court.x, court.y), court.y)
	_ticks(2.5, func(k: int) -> void:
		f.pos = here
		victim.pos = here + Vector3(1.6, 0, 0)
		victim.hp = Rules.MAX_HP
		f.stamina = Rules.MAX_STAMINA
		f.intent.aim = Vector3(1, 0, 0)
		f.intent.attack = k % 2 == 0)
	f.intent.attack = false
	_check(victim.chill_until > sim.time, "la lame de givre ne gèle pas")
	_check(_server._snapshot(victim).me.chill > 0.0, "le joueur gelé ne le sait pas")
	_check(Rules.CHILL_PACE < 1.0 and Rules.CHILL_PACE > 0.3, "gel sans effet ou paralysant")
	var until: float = victim.chill_until
	_ticks(float(Rules.WEAPONS.frost_blade.chill) + 0.5, func(_k: int) -> void: f.pos = here + Vector3(0, 0, 30))
	_check(sim.time > until, "le gel ne finit pas")


## L'ordre des statues n'est donné qu'à qui peut lire la stèle ; le dragon se voit de partout.
func _test_mark() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	var stele := Vector3(site.stele.x, 0, site.stele.y)
	_check(sim.dragon.mark(sim, stele + Vector3(5, 0, 0)).get("order", []) == sim.dragon.order, "la stèle ne montre pas l'ordre")
	_check(not sim.dragon.mark(sim, stele + Vector3(DragonCatalog.FRESCO_SIGHT + 20.0, 0, 0)).has("order"), "l'ordre se lit de loin")
	_check(not sim.dragon.mark(sim, stele).has("c"), "le dragon se voit avant l'œuf")
	sim.dragon.hatch(sim)
	var far := Vector3(-IslandData.HALF * 0.8, 0, -IslandData.HALF * 0.8)
	var mark: Dictionary = sim.dragon.mark(sim, far)
	_check(mark.has("c") and mark.c.kind == site.kind and mark.c.aloft, "le dragon ne se voit pas de toute l'île")
	_check(not mark.has("order"), "l'ordre reste donné après l'ouverture")
	f.pos = far
	_ticks(0.2)
	var snap: Dictionary = _server._snapshot(f)
	_check(snap.dragon.has("c"), "l'instantané d'un joueur lointain n'a pas le dragon")
	var client := MatchClient.new()
	_check(client.dragon.is_empty(), "le client croit connaître un dragon")


## L'avancement de l'énigme ne part qu'à qui peut le percevoir, et le joueur reste juste en
## entrant et sortant de portée.
func _test_reach_of_news() -> void:
	_begin()
	var sim := _server.sim
	var quest: DragonQuest = sim.dragon
	var site: Dictionary = _data.dragon
	var far := Vector3(site.gate.x + DragonCatalog.GATE_HEAR + 30.0, 0, site.gate.y)
	var court := Vector3(site.court.x, site.court_y, site.court.y)
	var middle := Vector3(site.gate.x + DragonCatalog.FRESCO_SIGHT + 40.0, 0, site.gate.y)
	quest.lit = 1
	_check(quest.mark(sim, far).is_empty(), "l'avancement de l'énigme part à toute l'île")
	_check(int(quest.mark(sim, court).lit) == 1, "sur la placette, l'écho juste ne se sait pas")
	_check(int(quest.mark(sim, middle).lit) == 0, "les échos se comptent hors de portée de voix")
	var client := MatchClient.new()
	var view := DragonSiteView.new()
	root.add_child(view)
	view.setup(_data, client)
	client.dragon = quest.mark(sim, court)
	view._process(0.1)
	_check(view._crystals[quest.order[0]].visible, "le cristal ne s'allume pas sur la placette")
	client.dragon = quest.mark(sim, far)
	view._process(0.1)
	_check(not view._crystals[quest.order[0]].visible and not view._figures[0].visible,
			"sorti de portée, le joueur garde un écho périmé")
	quest.open(sim)
	quest.egg_hits = 2
	_check(quest.mark(sim, far).is_empty(), "la porte ouverte se sait de toute l'île")
	_check(int(quest.mark(sim, middle).s) == DragonQuest.OPEN, "à portée de voix, la porte reste dite close")
	_check(int(quest.mark(sim, middle).lit) == 0 and int(quest.mark(sim, middle).egg) == 0,
			"échos ou coups sur l'œuf perçus de trop loin")
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	_check(int(quest.mark(sim, top).s) == DragonQuest.OPEN and int(quest.mark(sim, top).egg) == 2,
			"du sommet, la montagne ne se sait pas")
	client.dragon = quest.mark(sim, court)
	view._process(0.1)
	client.dragon = quest.mark(sim, far)
	view._process(0.1)
	_check(view._open and view._egg.visible and view._crystals.all(func(n: Node3D) -> bool: return n.visible),
			"une porte vue ouverte se referme en s'éloignant")
	quest.hatch(sim)
	_check(int(quest.mark(sim, far).s) == DragonQuest.AWAKE, "le dragon éveillé n'est plus public")
	view.queue_free()


## Porte ouverte : le sommet se gagne par la corniche, pas par la falaise.
func _test_cliff() -> void:
	var f := _begin()
	var sim := _server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.open(sim)
	var out := Vector2.from_angle(float(site.turn0) + PI)
	var low: Vector2 = site.pos + out * (DragonCatalog.PLATEAU + DragonPlan.TOP_RIM + 6.0)
	var edge: Vector2 = site.pos + out * (DragonCatalog.PLATEAU - 1.0)
	var top := Vector3(edge.x, site.y, edge.y)
	f.pos = Vector3(low.x, _data.height_at(low.x, low.y), low.y)
	_check(not sim.dragon.claim_ok(sim, f, top), "on entre sur le plateau depuis la falaise")
	var ledge := DragonPlan.point(site, 6.0, 0.0)
	f.pos = Vector3(ledge.x, DragonPlan.ramp_y(site, 6.0), ledge.y)
	var arrival := DragonPlan.point(site, 0.0, -DragonCatalog.RAMP_HALF)
	_check(sim.dragon.claim_ok(sim, f, Vector3(arrival.x, site.y, arrival.y)), "la corniche ne mène plus au sommet")
	var rim: Vector2 = site.pos + out * (DragonCatalog.PLATEAU + 3.0)
	f.pos = Vector3(rim.x, site.y - 2.0, rim.y)
	_check(sim.dragon.claim_ok(sim, f, top), "du bord du plateau, on ne revient pas")


## Au pied de la paroi, le relief affiché passe sous le sol calculé : la position est admise.
## L'endroit dépend de l'île : on prend la première où l'écart se voit, au-dessus de la porte.
func _test_wall_foot() -> void:
	var gap := 0.0
	var home := _data
	for seed_value: int in SEEDS:
		_data = home if seed_value == SEEDS[0] else IslandGenerator.generate(seed_value)
		var site: Dictionary = _data.dragon
		var s := float(site.foot) - 14.0
		while gap <= 2.0 and s > 8.0:
			var wall := DragonPlan.point(site, s, -4.9)
			var path := DragonPlan.ramp_y(site, s)
			gap = _data.height_at(wall.x, wall.y) - path
			s -= 1.0
			if gap > 2.0:
				var f := _begin()
				var sim := _server.sim
				sim.dragon.open(sim)
				f.pos = Vector3(wall.x, path, wall.y)
				sim._budget.erase(f.id)
				sim._footing.erase(f.id)
				_check(sim._apply_claim(f, f.pos), "île %d : un joueur au pied de la paroi est refusé" % seed_value)
		if gap > 2.0:
			break
	_data = home
	_check(gap > 2.0, "aucun endroit d'essai au pied de la paroi (%.1f m)" % gap)


## La porte ouverte, les bots trouvent le chemin du sommet, sur chaque île, pas à pas permis.
func _test_bots_path() -> void:
	for seed_value: int in SEEDS:
		var d: IslandData = _data if seed_value == SEEDS[0] else IslandGenerator.generate(seed_value)
		var server := MatchServer.new()
		server.start(d, 1, 1)
		var nav: RefCounted = server.nav
		var court: int = nav.nearest_walkable(d.dragon.court)
		var top: int = d.index_at(d.dragon.pos.x, d.dragon.pos.y)
		_check(nav.field_to(d.dragon.pos)[court] < 0, "île %d : les bots montent porte close" % seed_value)
		server.sim.dragon.open(server.sim)
		server.tick()
		var field: PackedInt32Array = nav.field_to(d.dragon.pos)
		_check(nav.dragon_open and field[court] >= 0, "île %d : porte ouverte, les bots ne trouvent pas le sommet" % seed_value)
		var c := court
		var walked := true
		while field[court] >= 0 and c != field[c] and walked:
			var a := d.cell_pos(c)
			var b := d.cell_pos(field[c])
			for k in range(1, 9):
				var p := a.lerp(b, k / 8.0)
				walked = walked and server.sim.ground.is_free(p.x, p.y)
			c = field[c]
		_check(walked, "île %d : le chemin des bots traverse un obstacle" % seed_value)
		_check(field[court] < 0 or d.cell_pos(c).distance_to(d.cell_pos(top)) < 8.0, "île %d : le chemin n'arrive pas" % seed_value)


## L'accueil porte une empreinte de l'île : le joueur dont l'île diffère le sait.
func _test_island_print() -> void:
	_begin()
	var welcome: Dictionary = _server.take_messages(1)[0]
	_check(welcome.k == "welcome" and welcome.island is PackedFloat64Array, "pas d'empreinte dans l'accueil")
	var client := MatchClient.new()
	client._read(welcome)
	client.data = _data
	_check(client.island_matches(), "la même île passe pour différente")
	client.data = IslandGenerator.generate(SEEDS[1])
	_check(not client.island_matches(), "une autre île passe pour la même")
	client.data = _data
	var kept := _data.blocked.duplicate()
	for k in 40:
		_data.blocked[k] = 1 - mini(_data.blocked[k], 1)
	_check(not client.island_matches(), "des passages différents ne se voient pas")
	_data.blocked = kept


## Les vues se montent et s'animent sans erreur, pour chaque attaque et jusqu'à la mort.
func _test_views() -> void:
	var f := _begin()
	var sim := _server.sim
	var client := MatchClient.new()
	client.dragon = {"s": DragonQuest.SEALED, "lit": 1, "egg": 0, "order": sim.dragon.order}
	var site := DragonSiteView.new()
	root.add_child(site)
	site.setup(_data, client)
	client.dragon_news.emit("echo", {"k": sim.dragon.order[0], "ok": true, "n": 1, "pos": Vector3.ZERO})
	site._process(0.1)
	_check(site._crystals[sim.dragon.order[0]].visible and not site._crystals[sim.dragon.order[1]].visible, "le cristal de l'écho juste ne s'allume pas")
	_check(site._figures.all(func(n: Node3D) -> bool: return n.visible), "la stèle ne montre pas les trois bêtes")
	_check(site._figures[0].mesh == site._statues[sim.dragon.order[0]].mesh, "la stèle ne montre pas le bon ordre")
	_check(is_instance_valid(site._wall), "rien ne barre la porte close chez le joueur")
	client.dragon = {"s": DragonQuest.OPEN, "lit": 3, "egg": 1}
	site._process(0.1)
	_check(site._open and site._egg.visible, "la porte reste close à l'écran, ou l'œuf a disparu")
	sim.dragon.hatch(sim)
	var info: Dictionary = sim.dragon.mark(sim, f.pos).c
	client.dragon = {"s": DragonQuest.AWAKE, "lit": 3, "egg": 3, "c": info}
	client.creatures = {info.id: info}
	site._process(0.1)
	_check(not site._egg.visible and site._shell.visible and site._storm.emitting, "l'œuf brisé ou la tourmente ne se voient pas")
	site.queue_free()
	for kind: String in DragonCatalog.KINDS: # chacun a sa vue, et un geste pour chaque attaque
		_check_dragon_view(client, sim, f, (info as Dictionary).merged({"kind": kind}, true))


func _check_dragon_view(client: MatchClient, sim: RefCounted, f: Fighter, info: Dictionary) -> void:
	client.creatures = {info.id: info}
	var views := CreaturesView.new()
	root.add_child(views)
	views.setup(client)
	views._process(0.1)
	var view: Node3D = views._views.get(info.id)
	_check(view is DragonView, "%s n'a pas sa vue" % info.kind)
	if view is DragonView:
		for step in 20:
			view._process(0.1)
		_check(float(view._pose.flap) > 0.9, "%s : en vol, il ne bat pas des ailes" % info.kind)
		info.aloft = false
		for key: String in Catalog.moves_of(Catalog.KINDS[info.kind]):
			var zones := BossMoves.zones_for(sim, sim.dragon.beast, Moves.MOVES[key], f, Vector2(1, 0))
			client.boss_warned.emit(info.id, key, zones, float(Moves.MOVES[key].windup))
			for step in maxi(40, roundi((float(Moves.MOVES[key].windup) + 2.5) / 0.1)):
				view.apply(info)
				view._process(0.1)
				if key == "dragon_breath" and step == roundi(float(Moves.MOVES[key].windup) / 0.1) + 2:
					_check(view._mist.emitting, "%s : le souffle ne se voit pas" % info.kind)
			_check(view._gesture == "", "%s : le geste ne finit pas" % key)
		_check(absf(float(view._pose.twist)) < 0.2 and float(view._pose.flap) < 0.1, "%s ne revient pas à son attitude de repos" % info.kind)
		client.creature_slain.emit(info.id, 1, info.kind)
		_check(view.dying, "%s ne meurt pas à l'écran" % info.kind)
		view._process(0.1)
	views.queue_free()


## Meneur parti sur la montagne : son coéquipier l'attend au pied, au lieu d'osciller à la
## porte.
func _test_follower() -> void:
	var server := MatchServer.new()
	server.start(_data, 1, 0, "duo")
	var sim := server.sim
	var site: Dictionary = _data.dragon
	sim.dragon.open(sim)
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	server.tick()
	var mate: Fighter = null
	for f in sim.fighters:
		var brain: RefCounted = server.bots.brains.get(f.id)
		if mate == null and brain != null and brain.team.leader != null:
			mate = f
	_check(mate != null, "aucun coéquipier à suivre")
	if mate == null:
		return
	var leader: Fighter = server.bots.brains[mate.id].team.leader
	for f in sim.fighters:
		f.alive = f == mate or f == leader
	# Il part de loin, dans le prolongement du sentier : il doit venir à la placette.
	var start := DragonPlan.point(site, float(site.foot) + 45.0, 0.0)
	_check(sim.ground.is_free(start.x, start.y), "le départ d'essai du coéquipier n'est pas libre")
	mate.pos = Vector3(start.x, sim.ground.ground_y(start.x, start.y), start.y)
	var top := Vector3(site.pos.x, site.y, site.pos.y)
	var went_up := false
	for k in roundi(20.0 / Rules.TICK):
		leader.pos = top
		leader.hp = Rules.MAX_HP
		mate.hp = Rules.MAX_HP
		server.tick()
		went_up = went_up or DragonPlan.beyond_gate(site, mate.pos)
	var foot := DragonPlan.point(site, float(site.foot) + 10.0, 0.0)
	_check(not went_up, "le coéquipier s'engage au-delà de la porte")
	_check(Vector2(mate.pos.x, mate.pos.z).distance_to(foot) < 9.0,
			"le coéquipier n'attend pas au pied du sentier (%.0f m)" % Vector2(mate.pos.x, mate.pos.z).distance_to(foot))

