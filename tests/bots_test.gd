extends SceneTree
## Navigation et comportement des bots.
## godot --headless --path . -s tests/bots_test.gd -- --seeds=1,2,3,4,5 --matches=2

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SETUP_LIMIT := 1.5      ## secondes
const IDLE_LIMIT := 60.0      ## secondes sans progrès alors qu'on veut avancer
const IDLE_DIST := 3.0
const MATCH_LIMIT := 1680.0   ## 28 min de jeu

var _errors := ErrorCounter.new()
var _failures := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		# _run s'est interrompu sans appeler quit : erreur de script.
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var seeds: Array[int] = [1, 2, 3, 4, 5]
	var matches := 2
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds.clear()
			for s in arg.substr(8).split(",", false):
				seeds.append(s.to_int())
		elif arg.begins_with("--matches="):
			matches = arg.substr(10).to_int()
	for s in seeds:
		var data := IslandGenerator.generate(s)
		_check_navigation(s, data)
		_check_kill(s, data)
	for s in seeds.slice(0, matches):
		_check_match(s, IslandGenerator.generate(s))
	print("RÉSUMÉ : %d île(s), %d échec(s), %d erreur(s) de script" % [
			seeds.size(), _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 and not seeds.is_empty() else 1)


func _fail(message: String) -> void:
	_failures += 1
	print("ÉCHEC " + message)


## Vrai si, depuis la case c, le champ mène à l'arrivée par des pas permis.
func _arrives(nav: NavGrid, field: PackedInt32Array, c: int) -> bool:
	if c < 0 or field[c] < 0:
		return false
	for i in IslandData.N * IslandData.N:
		if field[c] == c:
			return true
		if not nav.can_step(c, field[c]):
			return false
		c = field[c]
	return false


func _check_navigation(s: int, data: IslandData) -> void:
	var start := Time.get_ticks_usec()
	var nav := NavGrid.new()
	nav.setup(data)
	var setup_time := (Time.get_ticks_usec() - start) / 1e6
	if setup_time >= SETUP_LIMIT:
		_fail("île %d : NavGrid.setup en %.2f s" % [s, setup_time])
	var spawn_cells := PackedInt32Array()
	for p in data.spawns:
		spawn_cells.append(nav.nearest_walkable(Vector2(p.x, p.z)))
	var reached := {}
	for v in data.villages:
		var field := nav.field_to(v.pos)
		for i in spawn_cells.size():
			if _arrives(nav, field, spawn_cells[i]):
				reached[i] = true
	if reached.size() != spawn_cells.size():
		_fail("île %d : %d départ(s) sans chemin vers un village" % [s, spawn_cells.size() - reached.size()])
	var court := nav.field_to(Vector2.ZERO)
	for i in spawn_cells.size():
		if court[spawn_cells[i]] >= 0:
			_fail("île %d : la cour est atteinte avant l'ouverture (départ %d)" % [s, i + 1])
			break
	nav.open_gates()
	court = nav.field_to(Vector2.ZERO)
	var lost := 0
	for c in spawn_cells:
		if not _arrives(nav, court, c):
			lost += 1
	if lost > 0:
		_fail("île %d : %d départ(s) sans chemin vers la cour après l'ouverture" % [s, lost])
	print("île %d : NavGrid.setup %.2f s, navigation vérifiée" % [s, setup_time])


## Un bot armé tue une cible immobile à 12 m, en terrain dégagé.
func _check_kill(s: int, data: IslandData) -> void:
	for weapon: String in ["sword", "bow"]:
		var sim := MatchSim.new()
		sim.setup(data, s, 1)
		var nav := NavGrid.new()
		nav.setup(data)
		var director := BotDirector.new()
		director.setup(sim, nav)
		for f in sim.fighters:
			if f.id > 2:
				f.alive = false
		sim.alive_count = 2
		for id: int in sim.loot.keys():
			sim.remove_loot(id)
		# Devant un départ : la plage est dégagée.
		var from := data.spawns[0]
		var to := from
		for k in 16:
			var p := from + Vector3(12, 0, 0).rotated(Vector3.UP, k * TAU / 16.0)
			if nav.straight_clear(Vector2(from.x, from.z), Vector2(p.x, p.z)) \
					and sim.ground.line_clear(from + Vector3.UP * 1.4, Vector3(p.x, sim.ground.ground_y(p.x, p.z) + 1.4, p.z)):
				to = Vector3(p.x, sim.ground.ground_y(p.x, p.z), p.z)
				break
		var target := sim.fighters[0]
		var bot := sim.fighters[1]
		target.pos = to
		bot.pos = from
		bot.weapons[0] = weapon
		bot.active_slot = 0
		bot.arrows = 40
		for i in int(60.0 / Rules.TICK):
			director.update()
			sim.step()
			if not target.alive:
				break
		if target.alive:
			_fail("île %d : cible immobile encore à %.0f PV après 60 s (%s)" % [s, target.hp, weapon])


func _check_match(s: int, data: IslandData) -> void:
	var sim := MatchSim.new()
	sim.setup(data, s, 0)
	var nav := NavGrid.new()
	nav.setup(data)
	var director := BotDirector.new()
	director.setup(sim, nav)
	var anchors := {}   # id -> [position, instant]
	var worst := 0.0
	var causes := {"armes": 0, "brume": 0}
	var spent := 0
	var peak := 0
	var ticks := 0
	while sim.winner_id == 0 and sim.time < MATCH_LIMIT:
		var before := Time.get_ticks_usec()
		director.update()
		var cost := Time.get_ticks_usec() - before
		spent += cost
		peak = maxi(peak, cost)
		ticks += 1
		for f in sim.fighters:
			if not f.alive:
				continue
			var a: Array = anchors.get(f.id, [])
			if a.is_empty() or f.intent.move_dir.length() < 0.1 or f.pos.distance_to(a[0]) > IDLE_DIST:
				anchors[f.id] = [f.pos, sim.time]
			elif sim.time - a[1] > IDLE_LIMIT:
				_fail("île %d, partie %d : bot %d sans progrès depuis %.0f s en %s (%.0f s)" % [
						s, s, f.id, IDLE_LIMIT, f.pos, sim.time])
				anchors[f.id] = [f.pos, sim.time]
			else:
				worst = maxf(worst, sim.time - a[1])
		sim.step()
		for e in sim.events:
			if e.t == "died":
				causes["brume" if e.cause == "mist" else "armes"] += 1
	if sim.winner_id == 0:
		_fail("île %d, partie %d : pas de gagnant après %.0f s" % [s, s, sim.time])
	print("île %d, partie %d : gagnant %d en %.0f s, portes %.0f s, morts %d par arme et %d par brume, "
			% [s, s, sim.winner_id, sim.time, sim.gate_time, causes.armes, causes.brume]
			+ "bots %.2f ms par tic (pire %.1f ms), pire surplace %.0f s" % [
			spent / 1000.0 / ticks, peak / 1000.0, worst])
