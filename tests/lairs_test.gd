extends SceneTree
## Mini-boss : repaires, attaques annoncées et esquivables, butin, fracas, bots.
## godot --headless --path . -s tests/lairs_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const LairCatalog := preload("res://src/world/lair_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const BossView := preload("res://src/view/boss_view.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const START := 100.0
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
	_data = IslandGenerator.generate(1)
	for kind: String in ["troll", "sorcerer", "cursed_knight"]:
		_test_fight(kind)
		_test_drop(kind)
		_test_bot_dodges(kind)
	_test_din()
	_test_bots_contest()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _test_data() -> void:
	for lair: String in LairCatalog.LAIRS:
		var kind: String = LairCatalog.LAIRS[lair].boss
		var stats: Dictionary = Catalog.KINDS.get(kind, {})
		_check(stats.get("boss", false), "%s : boss inconnu" % lair)
		_check(BossView.SHAPES.has(stats.get("figure", "")), "%s : pas de silhouette" % kind)
		for key: String in stats.moves:
			var move: Dictionary = Moves.MOVES[key]
			_check(Rules.ATTACKS.has(move.cause), "%s : cause inconnue" % key)
			# Le temps d'annonce suffit à sortir à pied, ou à rouler.
			_check(float(move.windup) >= 0.8 or move.shape == "", "%s : annonce trop courte" % key)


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
func _arena(kind: String, humans := 1) -> Creature:
	_server = MatchServer.new()
	_server.start(_data, 1, humans)
	var sim := _server.sim
	var boss: Creature
	for c in sim.population.list:
		if c.kind == kind:
			boss = c
		else:
			c.alive = false
			c.span_ticks = 0
	sim.population._cells.clear()
	sim.population._cells[boss.cell] = [boss]
	for f in sim.fighters:
		f.alive = f.id <= humans
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	return boss


## Pose un combattant à « gap » m du boss, vers une entrée.
func _put(f: Fighter, boss: Creature, gap: float) -> void:
	var lair: Dictionary
	for l in _data.lairs:
		if LairCatalog.LAIRS[l.kind].boss == boss.kind:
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
	for k in roundi(20.0 / Rules.TICK):
		_server.tick()
		for e in _server.sim.events:
			if e.t == "hurt" and e.id == f.id:
				hurts += 1
			elif e.t == "warn" and e.id == boss.id:
				warns += 1
				_step_out(f, e.zones)
	_check(warns >= 3 and hurts == 0, "%s : inesquivable (%d annonces, %d coups)" % [kind, warns, hurts])
	_check(Vector2(boss.pos.x, boss.pos.z).distance_to(boss.home) <= float(boss.stats.arena) + 3.0,
			"%s a quitté son repaire" % kind)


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
	var wanted: String = {"troll": "troll_club", "sorcerer": "leech_blade", "cursed_knight": "shield"}[kind]
	print("Butin %s : %s" % [kind, found.keys()])
	_check(sim.loot.size() > before and str(found).contains(wanted), "%s : pas de butin (%s)" % [kind, found.keys()])


## Un bot en état sous une attaque en sort le plus souvent.
func _test_bot_dodges(kind: String) -> void:
	var boss := _arena(kind, 0)
	var sim := _server.sim
	sim.fighters[0].alive = true
	var f: Fighter = sim.fighters[0]
	f.weapons[0] = "sword"
	f.armor = 3
	f.shield = 2
	_put(f, boss, 4.0)
	var warned := 0
	var caught := 0
	var due: Array = []
	for k in roundi(40.0 / Rules.TICK):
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
	_check(warned >= 4 and caught * 2 < warned, "%s : le bot n'esquive pas (%d sur %d)" % [kind, caught, warned])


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
