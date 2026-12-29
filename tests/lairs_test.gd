extends SceneTree
## Mini-boss : repaires, attaques annoncées et esquivables, butin, fracas, bots.
## godot --headless --path . -s tests/lairs_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const BossStrength := preload("res://src/creatures/boss_strength.gd")
const LairCatalog := preload("res://src/world/lair_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const LairRaid := preload("res://src/bots/lair_raid.gd")
const BossView := preload("res://src/view/boss_view.gd")
const Gestures := preload("res://src/view/boss_gestures.gd")
const Hud := preload("res://src/ui/hud.gd")
const Versions := preload("res://src/world/boss_versions.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const Wounds := preload("res://src/game/wounds.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const START := 100.0
## L'esquive : trois duels de parties différentes, comptés ensemble. D'une partie à l'autre, la part des coups reçus
## va du simple au quadruple : un seul duel, même long, ne juge que son tirage.
const DODGE_DUELS := 3
const DODGE_SECONDS := 60.0
const SEEDS := [1, 2, 3, 8, 15, 42]

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _data: IslandData
var _server: MatchServer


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
	_test_places()
	_test_versions()
	_data = IslandGenerator.generate(1)
	for kind in _lair_bosses():
		_test_fight(kind)
		_test_own_moves(kind)
		_test_drop(kind)
		_test_bot_dodges(kind)
	_test_life_drain()
	_test_linger_sight()
	_test_wake()
	_test_strength()
	_test_team_raid()
	_test_outside(40.0)
	_test_outside(62.0)
	_test_no_blind_spot()
	_test_charge_view()
	_test_gestures()
	_test_roof()
	_test_din()
	_test_bots_contest()
	_test_raid()
	_test_raid_limits()
	_test_raid_truce()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


## Toutes les versions de tous les boss des repaires.
func _lair_bosses() -> Array[String]:
	var out: Array[String] = []
	for lair: String in LairCatalog.LAIRS:
		out.append_array(LairCatalog.LAIRS[lair].bosses)
	return out


func _test_data() -> void:
	for kind in _lair_bosses():
		var stats: Dictionary = Catalog.KINDS.get(kind, {})
		_check(stats.get("boss", false), "%s : boss inconnu" % kind)
		_check(BossView.SHAPES.has(stats.get("figure", "")), "%s : pas de silhouette" % kind)
		for key: String in Catalog.moves_of(stats):
			var move: Dictionary = Moves.MOVES[key]
			_check(Rules.ATTACKS.has(move.cause), "%s : cause inconnue" % key)
			# Le temps d'annonce suffit à sortir à pied, ou à rouler.
			_check(float(move.windup) >= 0.8 or move.shape == "", "%s : annonce trop courte" % key)
	_test_variety()


## Les versions d'un même boss ont la même force et les mêmes attaques communes, chacune avec
## des attaques à elle et un butin que nul autre boss ne laisse ; l'île en choisit une, et
## chacune sort quelque part.
func _test_versions() -> void:
	var families: Array[Array] = [DragonCatalog.KINDS]
	for lair: String in LairCatalog.LAIRS:
		families.append(LairCatalog.LAIRS[lair].bosses)
	var taken := {} # attaque propre ou butin -> qui l'a
	for family in families:
		var first: Dictionary = Catalog.KINDS[family[0]]
		for kind: String in family:
			var stats: Dictionary = Catalog.KINDS[kind]
			for key: String in ["hp", "pace", "armor", "arena", "keep", "moves"]:
				_check(stats.get(key) == first.get(key), "%s : « %s » diffère d'une version à l'autre" % [kind, key])
			var own: Array = stats.get("own", [])
			_check(family.size() == 1 or own.size() >= 5, "%s : %d attaques à lui" % [kind, own.size()])
			var prize := "%s %s %s" % [stats.drops[0][0], stats.drops[0][1], stats.drops[0][2]]
			for thing: String in own + [prize]:
				_check(not taken.has(thing), "%s : aussi chez %s (%s)" % [thing, taken.get(thing, ""), kind])
				taken[thing] = kind
	for lair: String in LairCatalog.LAIRS:
		var bosses: Array = LairCatalog.LAIRS[lair].bosses
		var drawn := {}
		for seed_value in 60:
			var kind := Versions.pick(seed_value, lair, bosses)
			_check(kind == Versions.pick(seed_value, lair, bosses), "%s : tirage instable" % lair)
			drawn[kind] = int(drawn.get(kind, 0)) + 1
		_check(drawn.size() == bosses.size(), "%s : des versions ne sortent jamais (%s)" % [lair, drawn])


## Un boss dort, est absent ou siège tant qu'on ne l'approche pas ; accroupi, il faut venir tout
## près ; frappé, il se lève ; il ne se rendort jamais.
func _test_wake() -> void:
	for kind in _lair_bosses():
		var stats: Dictionary = Catalog.KINDS[kind]
		var sleep: Dictionary = stats.sleep
		var boss := _arena(kind)
		var sim := _server.sim
		var f: Fighter = sim.fighters[0]
		var hidden: bool = sleep.how in ["buried", "vanished"]
		_put(f, boss, float(sleep.range) + 4.0)
		_run_for(3.0)
		_check(boss.boss.has("asleep"), "%s : réveillé de loin" % kind)
		_check(sim.population.near(boss.pos, 5.0).has(boss) != hidden, "%s : présence avant son réveil" % kind)
		if float(sleep.sneak) < float(sleep.range) - 3.0:
			f.crouched = true
			f.intent.crouch = true
			_put(f, boss, float(sleep.sneak) + 3.0)
			_run_for(2.0)
			_check(boss.boss.has("asleep"), "%s : réveillé par qui s'approche accroupi" % kind)
			f.crouched = false
			f.intent.crouch = false
		_put(f, boss, 5.0)
		var events := _run_for(float(sleep.rise) * 0.5)
		_check(not boss.boss.has("asleep") and boss.boss.has("risen"), "%s : ne se lève pas" % kind)
		_check(sim.population.near(boss.pos, 5.0).has(boss), "%s : toujours absent" % kind)
		_check(events.filter(func(e: Dictionary) -> bool: return e.t == "warn").is_empty(),
				"%s attaque avant d'être debout" % kind)
		_put(f, boss, 200.0)
		_run_for(30.0)
		_check(not boss.boss.has("asleep") and not boss.boss.has("risen"), "%s : rendormi" % kind)
	_test_absent_stays_absent()
	_test_archers_wait()
	var troll := _arena("troll")
	_put(_server.sim.fighters[0], troll, 40.0)
	troll.last_hurt_by = _server.sim.fighters[0].id
	_run_for(0.2)
	_check(not troll.boss.has("asleep"), "frappé, le troll dort encore")


## Une bête qui passe sur un boss absent ne le pousse pas et ne le fait pas paraître ; réveillé,
## il n'est rangé qu'une fois.
func _test_absent_stays_absent() -> void:
	var boss := _arena("cursed_knight")
	var sim := _server.sim
	_put(sim.fighters[0], boss, 60.0)
	var beast: Creature
	for c in sim.population.list:
		if not c.alive and not c.stats.has("moves") and c.kind != "":
			beast = c
			break
	beast.alive = true
	beast.span_ticks = 1
	var at := boss.pos
	for k in 20:
		beast.pos = boss.pos + Vector3(0.6, 0.0, 0.0)
		sim.population._enter(beast)
		_run_for(Rules.TICK)
		sim.population._cells.get(beast.cell, []).erase(beast)
	_check(boss.pos.distance_to(at) < 0.01, "boss absent poussé par une bête")
	_check(not sim.population.near(boss.pos, 5.0).has(boss), "boss absent devenu touchable")
	boss.last_hurt_by = sim.fighters[0].id
	_run_for(0.2)
	_check(sim.population.near(boss.pos, 5.0).count(boss) == 1, "boss réveillé rangé deux fois")


## Les bots ne visent pas un boss absent : ils vont d'abord sur son repaire.
func _test_archers_wait() -> void:
	var boss := _arena("cursed_knight")
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	_put(f, boss, 20.0)
	f.hp = 100.0
	var raid := LairRaid.new()
	raid.parties = {boss.id: {f.id: true}}
	raid._boss = boss
	raid._arrived = sim.time - LairRaid.RALLY_SECONDS - 1.0
	_check(raid.quarry(sim, f) == null, "les bots visent un boss absent")
	_check(raid._ready_for(sim, f) == boss, "les bots n'avancent pas sur le repaire")


## En solo, le boss est déjà renforcé ; la taille d'équipe du mode le renforce bien davantage,
## même face au dernier survivant.
func _test_strength() -> void:
	var boss := _arena("troll")
	var sim := _server.sim
	_check(float(boss.stats.hp) > float(Catalog.KINDS.troll.hp) * 1.2
			and float(boss.stats.pace) > float(Catalog.KINDS.troll.pace), "troll pas renforcé")
	_put(sim.fighters[0], boss, 4.0)
	sim.team_size = 1
	_run_for(0.2)
	var alone := BossStrength.toughness(boss)
	_check(alone == 1.0, "solo : %d adversaires" % BossStrength.size(boss))
	sim.team_size = 4
	_run_for(0.2)
	_check(BossStrength.size(boss) == 4 and BossStrength.toughness(boss) < alone * 0.5
			and BossStrength.haste(boss) < BossStrength.COOLDOWN and BossStrength.fury(boss) > 1.0,
			"équipe de quatre : pas plus fort, seul devant lui")


## En équipe de quatre, les coéquipiers comptent, et l'on n'attaque pas à moins.
func _test_team_raid() -> void:
	var boss := _arena("troll", 4)
	var sim := _server.sim
	sim.team_size = 4
	for k in 4:
		sim.fighters[k].team = 0
		_put(sim.fighters[k], boss, 20.0 + k)
	var leader: Fighter = sim.fighters[0]
	leader.armor = 2
	var raid := LairRaid.new()
	raid.parties = {boss.id: {leader.id: true}}
	raid._boss = boss
	raid._since = sim.time
	boss.unseen = false
	_check(raid._ready_for(sim, leader) == boss, "équipe complète : n'attaque pas")
	sim.fighters[3].alive = false
	_check(raid._ready_for(sim, leader) == null, "à trois sur quatre : attaque")
	raid._arrived = sim.time - LairRaid.RALLY_SECONDS - 1.0
	_check(raid._ready_for(sim, leader) == null, "trop peu après l'attente : attaque quand même")
	raid.update(sim, leader, 0.9, true, 1000.0)
	_check(raid._boss == null, "trop peu : ne renonce pas")


## Chaque boss a au moins dix attaques qui blessent et qu'il lance de lui-même, et toute
## attaque enchaînée est des siennes.
func _test_variety() -> void:
	for kind: String in Catalog.KINDS:
		var moves: Array = Catalog.moves_of(Catalog.KINDS[kind])
		if moves.is_empty():
			continue
		# Ses attaques communes suffisent déjà.
		moves = Catalog.KINDS[kind].moves
		var own := moves.filter(func(k: String) -> bool:
				return Moves.MOVES[k].shape != "" and not Moves.MOVES[k].has("chain"))
		_check(own.size() >= 20, "%s : %d attaques seulement" % [kind, own.size()])
		moves = Catalog.moves_of(Catalog.KINDS[kind])
		for key: String in moves:
			var then: Variant = Moves.MOVES[key].get("then", "")
			for next: String in [then] if then is String else then.keys():
				_check(next == "" or next in moves, "%s : enchaîne sur %s, inconnue de %s" % [key, next, kind])


func _test_places() -> void:
	for seed_value: int in SEEDS:
		var data := IslandGenerator.generate(seed_value)
		_check(data.lairs.size() == LairCatalog.LAIRS.size(), "île %d : %d repaires" % [seed_value, data.lairs.size()])
		var server := MatchServer.new()
		server.start(data, 1, 0)
		_check(server.sim.population.bosses.size() == LairCatalog.LAIRS.size(), "île %d : il manque des boss" % seed_value)
		for i in data.lairs.size():
			var a: Dictionary = data.lairs[i]
			_check(a.pos.length() > 150.0, "île %d : %s trop près du château" % [seed_value, a.kind])
			for j in i:
				var gap: float = a.pos.distance_to(data.lairs[j].pos)
				_check(gap > 90.0, "île %d : repaires à %.0f m" % [seed_value, gap])
			for s in data.spawns:
				_check(Vector2(s.x, s.z).distance_to(a.pos) > float(a.radius) + 20.0,
						"île %d : départ près de %s" % [seed_value, a.kind])
		# On y entre à pied : un chemin depuis les portes du château jusqu'au boss.
		for c in server.sim.population.bosses:
			_check(server.sim.ground.is_free(c.pos.x, c.pos.z), "île %d : %s dans la pierre" % [seed_value, c.kind])
			var field := server.nav.gate_field()
			_check(field[data.index_at(c.pos.x, c.pos.z)] < 2147483647
					and field[data.index_at(c.pos.x, c.pos.z)] >= 0, "île %d : %s inaccessible" % [seed_value, c.kind])
		var again := IslandGenerator.generate(seed_value)
		for i in data.lairs.size():
			_check(again.lairs[i].pos == data.lairs[i].pos, "île %d : repaire déplacé" % seed_value)


# --- Combats -----------------------------------------------------------------

## Un boss seul avec ses visiteurs, le reste de l'île vidé.
func _arena(kind: String, humans := 1, number := 1) -> Creature:
	for lair in _data.lairs: # cette version-là attend sur l'île
		if kind in lair.spec.bosses:
			lair.boss = kind
	_server = MatchServer.new()
	_server.start(_data, number, humans)
	var sim := _server.sim
	var boss: Creature
	for c in sim.population.list:
		if c.kind == kind and boss == null:
			boss = c
		else:
			c.alive = false
			c.span_ticks = 0
	sim.population._cells.clear()
	# Un boss encore absent le reste (boss_wake.gd).
	sim.population._cells[boss.cell] = [] if boss.boss.has("asleep") \
			and boss.stats.sleep.how in ["buried", "vanished"] else [boss]
	for f in sim.fighters:
		f.alive = f.id <= humans
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	return boss


## Pose un combattant à « gap » m du boss, vers une entrée.
func _put(f: Fighter, boss: Creature, gap: float) -> void:
	var lair: Dictionary
	for l in _data.lairs:
		if l.boss == boss.kind:
			lair = l
	var p := Vector2(boss.pos.x, boss.pos.z) + Vector2.from_angle(lair.rot) * gap
	f.pos = Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)


func _run_for(seconds: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for k in roundi(seconds / Rules.TICK):
		_server.tick()
		events.append_array(_server.sim.events)
	return events


func _test_fight(kind: String) -> void:
	# Immobile : on est annoncé puis touché.
	var boss := _arena(kind)
	var f: Fighter = _server.sim.fighters[0]
	_put(f, boss, 5.0)
	var seen := {}
	var warned_before := false
	var first_hurt := -1.0
	var first_warn := -1.0
	for k in roundi(25.0 / Rules.TICK):
		_server.tick()
		for e in _server.sim.events:
			if e.t == "warn":
				seen[e.move] = true
				if first_warn < 0.0:
					first_warn = _server.sim.time
			elif e.t == "hurt" and e.id == f.id and first_hurt < 0.0:
				first_hurt = _server.sim.time
		f.hp = Rules.MAX_HP
		if not f.alive:
			break
	warned_before = first_warn >= 0.0 and first_hurt >= first_warn + 0.8
	_check(warned_before, "%s : coup sans annonce (%.1f / %.1f)" % [kind, first_warn, first_hurt])
	_check(seen.size() >= 2, "%s : une seule attaque (%s)" % [kind, seen.keys()])
	# Qui sort des zones annoncées n'est jamais touché.
	boss = _arena(kind)
	f = _server.sim.fighters[0]
	_put(f, boss, 5.0)
	var hurts := 0
	var warns := 0
	var kept := [] # les zones qui restent dangereuses après l'impact : [zone, jusqu'à quand]
	for k in roundi(20.0 / Rules.TICK):
		_server.tick()
		kept = kept.filter(func(h: Array) -> bool: return h[1] > _server.sim.time)
		for e in _server.sim.events:
			if e.t == "hurt" and e.id == f.id:
				hurts += 1
			elif e.t == "warn" and e.id == boss.id:
				warns += 1
				_step_out(f, e.zones + kept.map(func(h: Array) -> Dictionary: return h[0]))
				_keep(kept, e)
	_check(warns >= 3 and hurts == 0, "%s : inesquivable (%d annonces, %d coups)" % [kind, warns, hurts])
	_check(Vector2(boss.pos.x, boss.pos.z).distance_to(boss.home) <= float(boss.stats.arena) + 3.0,
			"%s a quitté son repaire" % kind)


## Retient les zones d'une annonce qui resteront après l'impact (« linger »).
func _keep(kept: Array, e: Dictionary) -> void:
	for zone: Dictionary in e.zones:
		if zone.has("linger"):
			kept.append([zone, _server.sim.time + float(e.seconds) + float(zone.delay) + float(zone.linger) + 0.1])


## Ses attaques à lui, lancées une par une contre qui se tient à portée : chacune annonce ses
## zones, touche qui y reste et laisse sortir qui bouge.
func _test_own_moves(kind: String) -> void:
	var boss := _arena(kind)
	var home := boss.pos
	boss.boss.erase("asleep")
	_server.sim.population.show(boss)
	for key: String in Catalog.KINDS[kind].get("own", []):
		var move: Dictionary = Moves.MOVES[key]
		if move.shape == "":
			continue
		var gap := clampf(4.5, float(move.near) + 0.5, float(move.far) - 0.5)
		for dodges: bool in [false, true]:
			boss.boss.clear()
			boss.pos = home
			var f: Fighter = _server.sim.fighters[0]
			f.hp = Rules.MAX_HP
			Wounds.close(f)
			_put(f, boss, gap)
			_cast_alone(boss, f, key, dodges)


## Le vole-vie du corbeau lui rend de la vie, sans jamais dépasser la sienne.
func _test_life_drain() -> void:
	var boss := _arena("sorcerer_raven")
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	var gain: float = Rules.ATTACKS.life_drain.leech
	var full: float = boss.stats.hp
	for case: Array in [[100.0, 100.0 + gain], [full - gain * 0.5, full]]:
		boss.hp = case[0]
		sim._damage.clear()
		sim._damage.append({"to": f, "by": boss.id, "amount": 5.0, "cause": "life_drain"})
		sim._resolve({f.id: f.hp})
		_check(is_equal_approx(boss.hp, case[1]), "vole-vie : %.0f PV au lieu de %.0f" % [boss.hp, case[1]])


## Une zone qui dure ne blesse pas qui s'abrite de l'attaque qui l'a posée.
func _test_linger_sight() -> void:
	var boss := _arena("sorcerer_raven")
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	_put(f, boss, 3.0)
	var zone := {"shape": "circle", "pos": f.pos, "dir": Vector2.DOWN, "radius": 3.0, "inner": 0.0,
			"angle": 60.0, "length": 0.0, "width": 0.0, "delay": 0.0, "linger": 5.0}
	for case: Array in [[Vector3.ZERO, true, 1], [Vector3.DOWN * 40.0, true, 0], [Vector3.DOWN * 40.0, false, 1]]:
		sim._hits.clear()
		boss.boss.hazards = [{"zone": zone, "cause": "life_drain", "until": sim.time + 5.0, "struck": {},
				"from": boss.pos + (case[0] as Vector3), "sight": case[1]}]
		BossMoves._linger(sim, boss)
		_check(sim._hits.size() == int(case[2]), "zone qui dure, posée de %s (à vue : %s) : %d coups" % [
				case[0], case[1], sim._hits.size()])
	sim._hits.clear()


func _cast_alone(boss: Creature, f: Fighter, key: String, dodges: bool) -> void:
	var sim := _server.sim
	boss.foe = f.id
	sim.events.clear()
	BossMoves._start(sim, boss, key)
	var warned: Array = sim.events.filter(func(e: Dictionary) -> bool: return e.t == "warn")
	_check(warned.size() == 1 and not warned[0].zones.is_empty(), "%s : aucune zone annoncée" % key)
	if warned.is_empty():
		return
	var zones: Array = warned[0].zones
	var under: bool = zones.any(func(z: Dictionary) -> bool: return BossMoves.inside(z, f.pos))
	if dodges:
		_step_out(f, zones)
	var hurts := 0
	for k in roundi((float(warned[0].seconds) + BossMoves.last_delay(zones) + 0.2) / Rules.TICK):
		boss.boss.busy_until = sim.time + 60.0 # rien d'autre que cette attaque
		_server.tick()
		for e in sim.events:
			hurts += int(e.t == "hurt" and e.id == f.id)
			if e.t == "warn": # la suivante d'un enchaînement : elle a son propre passage
				boss.boss.erase("cast")
	if dodges:
		_check(hurts == 0, "%s : touche qui est sorti (%d)" % [key, hurts])
	else:
		_check(hurts > 0 or not under, "%s : ne touche pas qui reste dessous" % key)


## Comme un joueur parfait : le point libre le plus proche hors des zones.
func _step_out(f: Fighter, zones: Array) -> void:
	for step in range(0, 60):
		for k in 16:
			var p := Vector2(f.pos.x, f.pos.z) + Vector2.from_angle(k * TAU / 16.0) * step * 0.5
			var at := Vector3(p.x, f.pos.y, p.y)
			var clear := _server.sim.ground.is_free(p.x, p.y)
			for zone: Dictionary in zones:
				clear = clear and not BossMoves.inside(zone, at, 0.6)
			if clear:
				_check(step * 0.5 <= 8.0, "sortie à %.1f m : trop loin pour s'en tirer" % (step * 0.5))
				f.pos = Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)
				return
	_check(false, "aucune sortie")


func _test_drop(kind: String) -> void:
	var boss := _arena(kind)
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	_put(f, boss, 3.0)
	var before: int = sim.loot.size()
	var at := boss.pos
	# Le dernier coup d'épée, porté pour de bon.
	boss.hp = 1.0
	f.weapons[0] = "sword"
	f.stamina = Rules.MAX_STAMINA
	_put(f, boss, 2.0)
	for k in roundi(3.0 / Rules.TICK):
		if not boss.alive:
			break
		var to := boss.pos - f.pos
		f.intent.aim = Vector3(to.x, 0.0, to.z).normalized()
		f.intent.attack = k % 2 == 0
		f.hp = Rules.MAX_HP
		_server.tick()
	_check(not boss.alive, "%s ne meurt pas" % kind)
	var found := {}
	for item: Dictionary in sim.loot.values():
		if item.pos.distance_to(at) < 5.0:
			found["%s %s %s" % [item.kind, item.item, item.amount]] = true
	print("Butin %s : %s" % [kind, found.keys()])
	_check(sim.loot.size() > before, "%s : pas de butin" % kind)
	for drop: Array in boss.stats.drops:
		var wanted := "%s %s " % [drop[0], drop[1]]
		if drop[0] in ["shield", "armor"]:
			wanted += str(drop[2])
		_check(found.keys().any(func(item: String) -> bool: return item.begins_with(wanted)),
				"%s : ne laisse pas « %s » (%s)" % [kind, wanted, found.keys()])


## Un bot en état sous une attaque en sort le plus souvent.
func _test_bot_dodges(kind: String) -> void:
	var warned := 0
	var caught := 0
	for number in range(1, DODGE_DUELS + 1):
		var duel := _duel(kind, number)
		warned += duel.x
		caught += duel.y
	_check(warned >= 12 * DODGE_DUELS and caught * 2 < warned, "%s : le bot n'esquive pas (%d sur %d)" % [kind, caught, warned])


## Un bot face à un boss, tous deux increvables : (attaques annoncées sur lui, coups reçus).
func _duel(kind: String, number: int) -> Vector2i:
	var boss := _arena(kind, 0, number)
	var sim := _server.sim
	sim.fighters[0].alive = true
	var f: Fighter = sim.fighters[0]
	f.weapons[0] = "sword"
	f.armor = 3
	f.shield = 2
	_put(f, boss, 4.0)
	# L'esquive se juge en plein combat : le réveil a son propre test.
	boss.boss.erase("asleep")
	sim.population.show(boss)
	var warned := 0
	var caught := 0
	var due: Array = []
	for k in roundi(DODGE_SECONDS / Rules.TICK):
		_server.tick()
		f.hp = Rules.MAX_HP
		boss.hp = boss.stats.hp
		for e in sim.events:
			if e.t == "warn":
				var under := false
				for zone: Dictionary in e.zones:
					under = under or BossMoves.inside(zone, f.pos, 0.0)
				if under:
					warned += 1
					due.append(boss.boss.cast.at)
			elif e.t == "hurt" and e.id == f.id and not due.is_empty():
				caught += 1
				due.pop_front()
	return Vector2i(warned, caught)


## Tireur dehors : ses carreaux portent à peine, il en est averti, et la vie du boss ne
## revient que si tout s'est tu.
func _test_outside(gap: float) -> void:
	var boss := _arena("troll")
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	_check(BossMoves.ward(boss, boss.pos) == 1.0 and gap > float(boss.stats.den), "repaire mal mesuré")
	f.weapons[0] = "crossbow"
	f.arrows = 20
	_put(f, boss, gap)
	var full: float = boss.stats.hp
	var warned := 0
	var hits := 0
	var worst := 0.0
	var k := 0
	while hits < 4 and k < roundi(30.0 / Rules.TICK):
		# Le carreau tombe : on vise d'autant plus haut que le boss est loin.
		var to := boss.pos + Vector3.UP * 1.8 - (f.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		var speed: float = Rules.WEAPONS.crossbow.speed
		var level := Vector2(to.x, to.z).length()
		to.y += 0.5 * Rules.ARROW_GRAVITY * pow(level / speed, 2.0) - level * Rules.zero_angle(speed)
		f.intent.aim = to.normalized()
		f.intent.attack = k % 2 == 0
		f.hp = Rules.MAX_HP
		var before := boss.hp
		_server.tick()
		k += 1
		if boss.hp < before:
			hits += 1
			worst = maxf(worst, before - boss.hp)
		for message: Dictionary in _server.take_messages(1):
			warned += int(message.k == "event" and message.e.t == "warded")
	var most: float = Rules.WEAPONS.crossbow.damage * Moves.OUTSIDE_FACTOR
	_check(hits >= 3, "à %.0f m : %d carreau(x) au but" % [gap, hits])
	_check(worst > 0.0 and worst <= most + 0.01, "à %.0f m : un carreau ôte %.1f PV" % [gap, worst])
	_check(warned >= hits, "à %.0f m : tireur pas averti (%d pour %d)" % [gap, warned, hits])
	var hurt := boss.hp
	_check(hurt < full, "à %.0f m : blessure effacée pendant les tirs" % gap)
	f.intent.attack = false
	f.pos = Vector3(f.pos.x + 300.0, f.pos.y, f.pos.z) # parti : plus un bruit
	sim.fighters[0].alive = true
	_put(f, boss, 70.0)
	_run_for(Moves.RESET_SECONDS * 0.5)
	_check(boss.hp == hurt, "à %.0f m : vie rendue trop tôt" % gap)
	_run_for(Moves.RESET_SECONDS * 0.7)
	_check(boss.hp == full, "à %.0f m : vie jamais rendue" % gap)


## Aucun angle mort : à chaque distance (jusqu'au fond de la galerie), ou bien une attaque
## atteint l'archer immobile, ou bien ses traits ne blessent pas le troll.
func _test_no_blind_spot() -> void:
	for r: float in [6.0, 10.0, 14.0, 17.0, 19.0, 19.5, 20.0, 20.3, 20.8, 21.3, 22.0, 26.0, 30.0]:
		var boss := _arena("troll")
		var sim := _server.sim
		var f: Fighter = sim.fighters[0]
		f.weapons[0] = "bow"
		f.arrows = 500
		_put(f, boss, r)
		var reached := false
		var wounded := false
		for k in roundi(40.0 / Rules.TICK):
			var to := boss.pos + Vector3.UP * 0.8 - f.pos - Vector3.UP * Rules.SHOT_HEIGHT
			f.intent.aim = to.normalized()
			f.intent.attack = k % 30 < 24
			f.hp = Rules.MAX_HP
			_server.tick()
			# Les premières secondes ne comptent pas : il est touché en chemin, avant de buter
			# au bord de son arène.
			var settled := k * Rules.TICK > 10.0
			wounded = wounded or (settled and boss.hp < float(boss.stats.hp))
			boss.hp = boss.stats.hp
			for e in sim.events:
				reached = reached or (settled and e.t == "hurt" and e.id == f.id)
			if reached:
				break
		_check(reached or not wounded, "troll blessé sans risque à %.1f m du centre" % r)


## La charge se voit : le chevalier passe par le milieu au lieu de sauter au bout.
func _test_charge_view() -> void:
	var view := BossView.new()
	root.add_child(view)
	view.setup({"id": 9, "kind": "cursed_knight", "pos": Vector3.ZERO, "health": 1.0})
	var seconds: float = Moves.MOVES.knight_charge.windup
	view.play_warn("knight_charge", [], seconds)
	view._process(seconds)
	view.apply({"pos": Vector3(0, 0, -15)})
	_check(view.position.length() < 0.1, "la charge saute au bout")
	view._process(BossView.DASH_SECONDS * 0.5)
	_check(view.charging() and view.position.z < -3.0 and view.position.z > -12.0,
			"on ne le voit pas foncer : %s" % view.position)
	view._process(BossView.DASH_SECONDS)
	_check(not view.charging() and view.position.distance_to(Vector3(0, 0, -15)) < 0.1, "il n'arrive pas")
	view.free()


## Chaque attaque a un geste : bras levé pendant l'élan, pose de frappe à l'impact.
func _test_gestures() -> void:
	for kind in _lair_bosses():
		for key: String in Catalog.moves_of(Catalog.KINDS[kind]):
			var move: Dictionary = Moves.MOVES[key]
			var name: String = move.get("gesture", "")
			_check(Gestures.GESTURES.has(name), "%s : pas de geste" % key)
			if not Gestures.GESTURES.has(name):
				continue
			var strike: Dictionary = Gestures.REST.merged(Gestures.GESTURES[name].strike, true)
			var hit := Gestures.sample(name, move.windup, move.windup, Gestures.REST)
			_check(hit.r.distance_to(strike.r) < 0.01, "%s : la frappe ne tombe pas à l'impact" % key)
			if kind != "troll":
				continue
			var high := Gestures.sample(name, move.windup - Gestures.swing_time(name, move.windup),
					move.windup, Gestures.REST)
			_check(high.r.x > 2.0, "%s : le bras n'est pas levé" % key)
	# Dans la vue : le troll finit son geste et revient au repos.
	var view := BossView.new()
	root.add_child(view)
	view.setup({"id": 8, "kind": "troll", "pos": Vector3.ZERO, "health": 1.0})
	var seconds: float = Moves.MOVES.troll_slam.windup
	view.play_warn("troll_slam", [], seconds)
	for k in roundi((Gestures.length("overhead", seconds) + 1.0) * 60.0):
		view._process(1.0 / 60.0)
	_check(view._gesture == "" and view._arms[0].rotation.length() < 0.1, "le geste ne finit pas")
	view.free()


## La caverne est dans une montagne : voûte haute sur toute la salle, roche qui arrête les
## traits venus du dessus, et personne ne monte à pied sur le massif.
func _test_roof() -> void:
	for kind: String in LairCatalog.LAIRS:
		var spec: Dictionary = LairCatalog.LAIRS[kind]
		if not spec.has("massif"):
			continue
		var massif: Dictionary = spec.massif
		for boss: String in spec.bosses:
			_check(float(massif.tunnel) > float(Catalog.KINDS[boss].tall) + 2.5, "%s : galerie trop basse" % kind)
		for seed_value: int in SEEDS:
			var data := IslandGenerator.generate(seed_value)
			var server := MatchServer.new()
			server.start(data, 1, 0)
			var ground := server.sim.ground
			for lair: Dictionary in data.lairs:
				if lair.kind != kind:
					continue
				var centre := Vector3(lair.pos.x, lair.y, lair.pos.y)
				var dir := Vector3(cos(lair.rot), 0, sin(lair.rot))
				for k in 12:
					var out := Vector3(cos(k * TAU / 12.0), 0, sin(k * TAU / 12.0))
					var p := centre + out * 17.0
					_check(absf(data.height_at(p.x, p.z) - lair.y) < 0.01, "île %d : sol de la salle inégal" % seed_value)
					var high := p + Vector3.UP * 9.0
					_check(ground.line_clear(centre + Vector3.UP * 2.0, high), "île %d : voûte basse" % seed_value)
					_check(not ground.line_clear(centre + out * 60.0 + Vector3.UP * 60.0, centre + Vector3.UP * 1.5),
							"île %d : on tire à travers la montagne (%d)" % [seed_value, k])
				_check(ground.line_clear(centre + dir * 62.0 + Vector3.UP * 2.0, centre + Vector3.UP * 2.0),
						"île %d : entrée bouchée" % seed_value)
				var field := server.nav.gate_field()
				var climbed := 0
				for i in data.heights.size():
					if field[i] >= 0 and data.cell_pos(i).distance_to(lair.pos) < float(massif.crest) \
							and data.heights[i] > lair.y + 8.0:
						climbed += 1
				_check(climbed == 0, "île %d : %d cases praticables sur la montagne" % [seed_value, climbed])
				var peak := 0.0
				for k in 36:
					var p: Vector2 = lair.pos + Vector2.from_angle(k * TAU / 36.0) * float(massif.crest) * 0.9
					peak += data.height_at(p.x, p.y) / 36.0
				_check(peak > lair.y + 14.0, "île %d : pas de montagne (%.0f m)" % [seed_value, peak - lair.y])


func _test_din() -> void:
	var boss := _arena("troll", 2)
	var sim := _server.sim
	_put(sim.fighters[0], boss, 4.0)
	_put(sim.fighters[1], boss, 250.0)
	var heard := {1: false, 2: false}
	for k in roundi(8.0 / Rules.TICK):
		_server.tick()
		sim.fighters[0].hp = Rules.MAX_HP
		for player: int in heard:
			for message: Dictionary in _server.take_messages(player):
				heard[player] = heard[player] or (message.k == "event" and message.e.t == "din")
	_check(heard[1] and heard[2], "le fracas n'arrive pas de loin : %s" % heard)
	_check(Hud.din_hint(Vector3.ZERO, Vector3(200, 0, -200), "Le troll").contains("au nord-est"), "indice : mauvaise direction")
	_check(Hud.din_hint(Vector3.ZERO, Vector3(10, 0, 0), "Le troll") == "", "indice inutile de près")


## Au fracas, un bot hardi et en état vient ; un prudent ou un blessé reste à l'écart.
func _test_bots_contest() -> void:
	for case: Array in [[0.9, 100.0, true], [0.1, 100.0, false], [0.9, 30.0, false]]:
		var boss := _arena("troll", 0)
		var sim := _server.sim
		var bot: Fighter = sim.fighters[0]
		bot.alive = true
		bot.weapons[0] = "sword"
		bot.armor = 3
		bot.shield = 2
		bot.hp = case[1]
		_put(bot, boss, 90.0)
		_run_for(0.5)
		var brain: RefCounted = _server.bots.brains[bot.id]
		brain._skill = case[0]
		brain.on_din(sim, boss.pos)
		_check((brain._din_until > sim.time) == case[2], "contester : niveau %.1f, vie %d" % [case[0], case[1]])
		if case[2]:
			var from := bot.pos.distance_to(boss.pos)
			_run_for(10.0)
			_check(bot.pos.distance_to(boss.pos) < from - 25.0, "le bot ne vient pas (%.0f m)" % bot.pos.distance_to(boss.pos))


## Des bots en état, loin de tout fracas, partent d'eux-mêmes, font troupe sans se battre
## entre eux, abattent le boss et vont au butin.
func _test_raid() -> void:
	var boss := _arena("troll", 0)
	var sim := _server.sim
	sim.dragon.active = false # une seule envie à la fois : l'expédition
	var party: Array = [sim.fighters[0], sim.fighters[1]]
	for f: Fighter in sim.fighters.slice(0, 20): # assez de vivants pour partir
		f.alive = true
	for k in range(2, 20):
		sim.fighters[k].human = true # ils comptent, sans bouger
	for k in 2:
		var f: Fighter = party[k]
		f.weapons[0] = "sword"
		f.armor = 2
		f.shield = 2
		f.supplies = {"potion": 2, "bandage": 3}
		_put(f, boss, 80.0 + 3.0 * k)
	var hit := {}
	var friendly := 0
	var looted := false
	for k in roundi(150.0 / Rules.TICK):
		_server.tick()
		if k == 0: # le niveau est tiré au sort, et les plus prudents n'y vont pas (LairRaid.SKILL)
			for f: Fighter in party:
				_server.bots.brains[f.id]._skill = LairRaid.SKILL + 0.15
		for e in sim.events:
			if e.t == "hurt" and e.id == boss.id:
				hit[e.by] = true
			elif e.t == "hurt" and boss.alive and e.id <= 2 and e.by >= 1 and e.by <= 2:
				friendly += 1
		for f: Fighter in party:
			looted = looted or "troll_club" in f.weapons
		if looted:
			break
	_check(hit.has(1) and hit.has(2), "expédition : ils n'attaquent pas à deux (%s)" % [hit.keys()])
	_check(friendly == 0, "expédition : %d coups entre compagnons" % friendly)
	_check(not boss.alive, "expédition : le boss tient toujours (%d PV)" % boss.hp)
	_check(looted, "expédition : personne ne prend la massue")


## Ni pendant la finale, ni blessé sans soin, ni prudent.
func _test_raid_limits() -> void:
	var boss := _arena("troll", 0)
	var sim := _server.sim
	var f: Fighter = sim.fighters[0]
	f.alive = true
	f.armor = 2
	_put(f, boss, 90.0)
	var safe := 1000.0
	var cases := [["en état", 0.9, 100.0, 50, -1.0, true], ["prudent", 0.05, 100.0, 50, -1.0, false],
			["blessé", 0.9, 50.0, 50, -1.0, false], ["peu de vivants", 0.9, 100.0, LairRaid.MIN_ALIVE - 1, -1.0, false],
			["portes ouvertes", 0.9, 100.0, 50, 90.0, false]]
	for case: Array in cases:
		var raid := LairRaid.new()
		f.hp = case[2]
		sim.alive_count = case[3]
		sim.gate_time = case[4]
		raid.update(sim, f, case[1], true, safe)
		_check((raid._boss != null) == case[5], "expédition : %s" % case[0])
	# Parti en état, il renonce à l'approche de la finale ou blessé sans soin.
	for case: Array in [[30.0, 50], [100.0, LairRaid.STAY_ALIVE - 1]]:
		var raid := LairRaid.new()
		f.hp = 100.0
		sim.alive_count = 50
		sim.gate_time = -1.0
		raid.update(sim, f, 0.9, true, safe)
		f.hp = case[0]
		sim.alive_count = case[1]
		raid.update(sim, f, 0.9, true, safe)
		_check(raid._boss == null, "expédition : continue avec %d PV et %d vivants" % [case[0], case[1]])


## La trêve ne vaut qu'aux abords du repaire ; désarmé, on quitte l'expédition.
func _test_raid_truce() -> void:
	var boss := _arena("troll", 0)
	var sim := _server.sim
	var parties := {}
	var raids: Array = []
	sim.alive_count = 50
	sim.gate_time = -1.0
	for k in 2:
		var f: Fighter = sim.fighters[k]
		f.alive = true
		f.hp = 100.0
		f.armor = 2
		f.weapons[0] = "sword"
		_put(f, boss, 30.0 + 3.0 * k)
		var raid := LairRaid.new()
		raid.parties = parties
		raid.update(sim, f, 0.9, true, 1000.0)
		raids.append(raid)
	var a: Fighter = sim.fighters[0]
	var b: Fighter = sim.fighters[1]
	_check(raids[0].friend(a, b), "trêve : pas entre compagnons près du repaire")
	_put(b, boss, LairRaid.TRUCE_NEAR + 10.0)
	_check(not raids[0].friend(a, b), "trêve : elle vaut loin du repaire")
	_put(b, boss, 33.0)
	_put(a, boss, LairRaid.TRUCE_NEAR + 10.0)
	_check(not raids[0].friend(a, b), "trêve : elle vaut pour qui est loin du repaire")
	raids[0].update(sim, a, 0.9, false, 1000.0)
	_check(raids[0]._boss == null and not parties[boss.id].has(a.id),
			"expédition : un bot désarmé y reste")
