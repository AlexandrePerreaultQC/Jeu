extends SceneTree
## Le Dragon de brume : l'énigme des trois échos, la porte, l'œuf, l'arrivée du ciel, les envols, le gel, la
## lame de givre, et ce qu'on en voit et entend. Sa montagne et le vent de la montée : peak_test.gd.
## godot --headless --path . -s tests/dragon_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonQuest := preload("res://src/game/dragon_quest.gd")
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
const SiteModel := preload("res://src/view/site_model.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS := [1, 2]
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
	OS.add_logger(_errors)
	_run()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


func _run() -> void:
	_test_data()
	_data = IslandGenerator.generate(SEEDS[0])
	_test_riddle()
	_test_gate()
	_test_egg_and_arrival()
	_test_flights()
	_test_reach_and_reward()
	_test_frost()
	_test_mark()
	_test_reach_of_news()
	_test_island_print()
	_test_views()
	_test_follower()
	_test_bot_quest()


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
	for kind: String in DragonCatalog.KINDS:
		var voice: Dictionary = Sounds.DRAGON_VOICES[kind]
		for what: String in voice:
			_check(Sounds.SOUNDS.has(voice[what][0]), "%s : voix inconnue (%s)" % [kind, what])
			_check((voice[what][1] == "") == (what == "roar"), "%s : mot absent (%s)" % [kind, what])
		_check(float(Sounds.SOUNDS[voice.cry[0]].range) <= 0.0, "%s : son cri d'arrivée a une portée" % kind)
		_check(float(Sounds.SOUNDS[voice.roar[0]].range) >= DragonCatalog.ROAR_HEAR, "%s : son rugissement porte moins loin que sa nouvelle" % kind)
		# Un mot annonce ses attaques les plus lentes, et il a le temps de le dire ; chacun a le sien pour la plus grande.
		var shouted: Array = Catalog.moves_of(Catalog.KINDS[kind]).filter(func(key: String) -> bool: return Sounds.MOVE_SOUNDS.get(key, {}).has("shout"))
		_check(shouted.size() >= 5 and shouted.any(func(key: String) -> bool: return Sounds.MOVE_SOUNDS[key].shout == "might"), "%s se tait en attaquant" % kind)
		for key: String in shouted:
			var sound: Dictionary = Sounds.SOUNDS[voice[Sounds.MOVE_SOUNDS[key].shout][0]]
			_check(float(sound.len) <= float(Moves.MOVES[key].windup) + 0.6, "%s : %s finit trop tard" % [kind, key])
			_check(float(sound.range) >= float(Moves.MOVES[key].far), "%s : %s ne prévient pas ceux qu'elle vise" % [kind, key])
	for what: String in Hud.DRAGON_NEWS:
		_check(Sounds.DRAGON_SOUNDS.has(what) or Sounds.VOICE_NEWS.has(what), "annonce sans son : %s" % what)
	_check(LootView.weapon_mesh("frost_blade") != null, "la lame de givre n'a pas de forme")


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


## Les positions des joueurs : pas à travers la porte close.
func _test_gate() -> void:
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
	_check(cry.pos.y - top.y > 40.0 and Vector2(cry.pos.x - top.x, cry.pos.z - top.z).length() > 70.0,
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
	var plan: Dictionary = DragonCatalog.FLIGHTS[site.layout]
	var highest: float = plan.keys.map(func(key: Array) -> float: return key[2]).max()
	for share: float in DragonCatalog.TAKEOFF_AT:
		beast.hp = float(beast.stats.hp) * share - 1.0
		_heard.clear()
		var seen := {"flew": false, "high": 0.0}
		_ticks(float(plan.seconds) + 9.0, func(k: int) -> void:
			safe.call(k)
			beast.hp = float(beast.stats.hp) * share - 1.0
			seen.flew = seen.flew or beast.boss.get("aloft", false)
			seen.high = maxf(seen.high, beast.pos.y - top.y))
		_check(seen.flew and highest > 11.0 and seen.high > highest * 0.8, "à %d %% de sa vie, il ne s'envole pas" % roundi(share * 100.0))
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
	beast.pos = top + Vector3(0, highest, 0)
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
	for k in 10: # son feu s'éteint, il ne disparaît pas d'un coup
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
	var slots := SiteModel.slots(_data.dragon.layout)
	for rank in slots.size():
		var figure: Vector3 = site._figures[sim.dragon.order[rank]].position
		_check(figure.distance_to(DragonPlan.frame(_data.dragon) * slots[rank]) < 0.5, "la stèle ne montre pas le bon ordre (rang %d)" % rank)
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
	# Il part de loin, sur le chemin par où l'on arrive à la placette : il doit y venir.
	var walk := _data.walk_field()
	var from := _data.index_at(site.court.x, site.court.y)
	for k in 11:
		from = walk[from]
	var start := _data.cell_pos(from)
	_check(sim.ground.is_free(start.x, start.y) and start.distance_to(site.court) > 20.0, "le départ d'essai du coéquipier n'est pas libre, ou trop près")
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

