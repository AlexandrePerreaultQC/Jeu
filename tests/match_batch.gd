extends SceneTree
## Lot de parties complètes, tics enchaînés. Les parties 5, 10, 15 et 20 ont un
## humain fictif, qui passe par MatchServer.receive comme un vrai client.
## godot --headless --path . -s tests/match_batch.gd -- --matches=20 --first=1
## --mode=duo : en équipes. Mesures imprimées dans les deux modes : temps de calcul par
## tic, part du temps où un bot veut avancer sans le pouvoir et, en équipes, distance
## entre coéquipiers bots.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MAX_GAME := 28.0 * 60.0
const SAMPLE_TICKS := 100      ## une mesure des bots toutes les 5 s de jeu
const STUCK_MOVE := 3.0        ## m : moins en 5 s en voulant avancer, c'est bloqué
const EARLY := 180.0           ## « début de partie » pour les temps de calcul
const MAX_REAL := 30.0       ## secondes, génération comprise
const HUMAN_EVERY := 5
const MAX_TICK_MEAN := 4.0    ## ms, server.tick()
const MAX_TICK_WORST := 12.0
const GUARDED_LOW := 0.10     ## part des impacts de mêlée gardés ou parés, sur le lot
const GUARDED_HIGH := 0.50
const GESTURES := {"guards": "coups gardés", "parries": "parades", "breaks": "gardes brisées",
		"rolls": "roulades", "swaps": "échanges"}

var _errors := ErrorCounter.new()
var _started := false
var _failures := 0
var _free_clock := false      ## --chrono-libre : le contrôle avant livraison juge les temps contre la version d'avant
var _seed := 0
var _causes := {}
var _ticks_ms := 0.0         ## coût de server.tick() avec un humain
var _ticks := 0
var _worst_ms := 0.0
var _goal := 0               ## destination du humain fictif
var _goal_since := 0.0
var _counts := {}            ## compteurs de combat du lot
var _human := {}             ## gestes du humain fictif, sur la partie
var _mode := Rules.DEFAULT_MODE
var _spots := {}             ## id -> place à la mesure précédente
var _stuck := {}             ## rôle -> [mesures bloquées, mesures]
var _mate_gap := Vector3.ZERO ## (somme des distances, mesures, mesures à plus de 20 m)
var _all_ms := Vector2.ZERO  ## (ms, tics) de server.tick(), toutes les parties
var _early_ms := Vector2.ZERO


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var matches := 20
	var first := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--matches="):
			matches = arg.substr(10).to_int()
		elif arg.begins_with("--first="):
			first = arg.substr(8).to_int()
		elif arg == "--chrono-libre":
			_free_clock = true
		elif arg.begins_with("--mode=") and Rules.MODES.has(arg.substr(7)):
			_mode = arg.substr(7)
	if matches < 1:
		printerr("ÉCHEC : --matches doit être au moins 1")
		quit(1)
		return
	var start := Time.get_ticks_msec()
	var failed := 0
	var slowest := 0.0
	var longest := 0.0
	for k in matches:
		var before := _failures
		var result := _play(first + k, (k + 1) % HUMAN_EVERY == 0)
		slowest = maxf(slowest, result.real)
		longest = maxf(longest, result.time)
		failed += int(_failures > before)

	var weapon_deaths := 0
	var total := 0
	for cause: String in _causes:
		total += _causes[cause]
		if cause != "mist":
			weapon_deaths += _causes[cause]
	_seed = 0
	if weapon_deaths * 2 < total:
		_fail("%d morts par arme sur %d : moins de la moitié" % [weapon_deaths, total])
	if _ticks > 0:
		print("Fluidité (avec un humain) : server.tick() %.2f ms en moyenne, %.1f ms au pire, %d tics" % [
				_ticks_ms / _ticks, _worst_ms, _ticks])
	var guarded: int = _counts.get("guards", 0) + _counts.get("parries", 0)
	var melee: int = _counts.get("melee", 0)
	var share := float(guarded) / maxi(melee, 1)
	print("Combat : %d impacts de mêlée, %.1f %% gardés ou parés, %s" % [melee, share * 100.0, _counts])
	if share < GUARDED_LOW or share > GUARDED_HIGH:
		_fail("%.1f %% des impacts de mêlée gardés ou parés" % (share * 100.0))
	if not _free_clock and _ticks > 0 and (_ticks_ms / _ticks > MAX_TICK_MEAN or _worst_ms > MAX_TICK_WORST):
		_fail("server.tick() trop lent : %.2f ms en moyenne, %.1f ms au pire" % [
				_ticks_ms / _ticks, _worst_ms])
	print("Morts par cause : %s" % [_causes])
	var stuck := []
	for role: String in _stuck:
		stuck.append("%s %.2f %% de %d" % [role, 100.0 * _stuck[role][0] / _stuck[role][1], _stuck[role][1]])
	print("Mesures %s : tic %.2f ms (%.2f ms les %d premières secondes), mesures bloquées : %s" % [_mode,
			_all_ms.x / maxf(_all_ms.y, 1.0), _early_ms.x / maxf(_early_ms.y, 1.0), int(EARLY),
			", ".join(stuck)])
	if _mate_gap.y > 0.0:
		print("Coéquipiers bots : %.1f m en moyenne, %.1f %% du temps à plus de 20 m (%d mesures)" % [
				_mate_gap.x / _mate_gap.y, 100.0 * _mate_gap.z / _mate_gap.y, int(_mate_gap.y)])
	print("RÉSUMÉ : %d partie(s), %d en échec, %d échec(s), %d erreur(s) de script, %d/%d morts par arme, plus longue %s, plus lente %.1f s, total %.0f s" % [
			matches, failed, _failures, _errors.count, weapon_deaths, total, _clock(longest), slowest,
			(Time.get_ticks_msec() - start) / 1000.0])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _fail(message: String) -> void:
	_failures += 1
	# _seed vaut 0 pour les contrôles sur tout le lot.
	var where := "lot" if _seed == 0 else "île %d partie %d" % [_seed, _seed]
	print("ÉCHEC %s : %s" % [where, message])


func _clock(seconds: float) -> String:
	@warning_ignore("integer_division")
	return "%d:%02d" % [int(seconds) / 60, int(seconds) % 60]


## Île et partie portent le même numéro.
func _play(number: int, with_human: bool) -> Dictionary:
	_seed = number
	_goal = number
	_goal_since = 0.0
	_human = {"guard": 0, "roll": 0, "swap": 0}
	var errors := _errors.count
	var start := Time.get_ticks_msec()
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(number), number, int(with_human), _mode)
	var sim := server.sim
	_spots.clear()
	var causes := {}
	var winners: Array[int] = []
	var gate_alive := -1
	var bad_gates := false
	var fixes := 0
	var moves := 0
	if with_human:
		server.take_messages(1)
	while sim.winner_id == 0 and sim.time < MAX_GAME:
		if with_human and sim.fighters[0].alive:
			_drive(server)
			moves += 1
		var before := Time.get_ticks_usec()
		server.tick()
		var ms := (Time.get_ticks_usec() - before) / 1000.0
		_all_ms += Vector2(ms, 1)
		if sim.time <= EARLY:
			_early_ms += Vector2(ms, 1)
		if with_human:
			_ticks_ms += ms
			_ticks += 1
			_worst_ms = maxf(_worst_ms, ms)
			for msg in server.take_messages(1):
				fixes += int(msg.k == "fix")
		if sim.tick % SAMPLE_TICKS == 0:
			_sample(server)
		for e in sim.events:
			match e.t:
				"died":
					causes[e.cause] = causes.get(e.cause, 0) + 1
					_causes[e.cause] = _causes.get(e.cause, 0) + 1
				"over":
					winners.append(e.winner)
				"gates":
					gate_alive = sim.alive_count
		if sim.winner_id == 0:
			# Les portes s'ouvrent à 10 vivants ou à 20 min, ni avant ni après.
			var due := sim.alive_count <= Rules.GATE_SURVIVORS or sim.time >= Rules.GATE_TIME - 0.001
			bad_gates = bad_gates or due != (sim.gate_time >= 0.0)
		if _errors.count > errors:
			_fail("erreur de script à %s" % _clock(sim.time))
			break
	var real := (Time.get_ticks_msec() - start) / 1000.0

	var ranks := {}
	for f in sim.fighters:
		ranks[f.rank] = true
	var alive := sim.fighters.filter(func(f: Fighter) -> bool: return f.alive)
	if sim.team_size > 1:
		var bad := _team_problem(sim, winners)
		if bad != "":
			_fail(bad)
	elif winners.size() != 1 or alive.size() != 1 or alive[0].id != sim.winner_id or alive[0].rank != 1:
		_fail("pas de gagnant unique (%d annonce(s), %d vivant(s))" % [winners.size(), alive.size()])
	elif ranks.size() != Rules.FIGHTERS or ranks.has(0):
		_fail("rangs en double ou manquants")
	if sim.time >= MAX_GAME:
		_fail("partie non finie après 28 min")
	if bad_gates:
		_fail("portes ouvertes au mauvais moment (%.1f s, %d vivants)" % [sim.gate_time, gate_alive])
	if not _free_clock and real > MAX_REAL:
		_fail("%.1f s réelles, plus de %.0f" % [real, MAX_REAL])
	var mist_dead: int = causes.get("mist", 0)
	var weapon_dead := 0
	for cause: String in causes:
		if cause != "mist":
			weapon_dead += causes[cause]
	var gestures := []
	for key: String in GESTURES:
		gestures.append("%s %d" % [GESTURES[key], sim.counts[key]])
		if sim.counts[key] == 0:
			_fail("aucun geste : %s" % GESTURES[key])
	for key: String in sim.counts:
		_counts[key] = _counts.get(key, 0) + sim.counts[key]
	var extra := ""
	if with_human:
		var h := sim.fighters[0]
		extra = ", humain : rang %d, %d élim., %d position(s) refusée(s) sur %d, %d garde(s), %d roulade(s), %d échange(s)" % [
				h.rank, h.kills, fixes, moves, _human.guard, _human.roll, _human.swap]
		if fixes > moves / 20:
			_fail("trop de positions refusées au humain fictif (%d sur %d)" % [fixes, moves])
	print("Partie %2d : île %2d, gagnant %2d, durée %s, portes %s, morts %d par arme et %d par brume, %.1f s%s" % [
			number, number, sim.winner_id, _clock(sim.time),
			("à %s (%d vivants)" % [_clock(sim.gate_time), gate_alive]) if sim.gate_time >= 0.0 else "fermées",
			weapon_dead, mist_dead, real, extra])
	print("           %s" % ", ".join(gestures))
	return {"real": real, "time": sim.time}


## En équipes : un seul camp debout, un rang par équipe, de 1 au nombre d'équipes.
func _team_problem(sim: RefCounted, winners: Array[int]) -> String:
	var alive: Array = sim.fighters.filter(func(f: Fighter) -> bool: return f.alive)
	if winners.size() != 1 or alive.is_empty() \
			or alive.any(func(f: Fighter) -> bool: return f.team != sim.winner_team):
		return "pas d'équipe gagnante unique (%d annonce(s), %d debout)" % [winners.size(), alive.size()]
	var teams := ceili(float(Rules.FIGHTERS) / sim.team_size)
	var ranks := {}
	for team in teams:
		var mates: Array = sim.members(team)
		if mates.any(func(f: Fighter) -> bool: return f.rank != mates[0].rank):
			return "équipe %d : rangs différents" % team
		ranks[mates[0].rank] = true
	if ranks.size() != teams or ranks.has(0) or sim.members(sim.winner_team)[0].rank != 1:
		return "rangs d'équipe en double ou manquants"
	return ""


func _sample(server: MatchServer) -> void:
	var sim := server.sim
	for f in sim.fighters:
		var brain: RefCounted = server.bots.brains.get(f.id)
		if not f.alive or f.human or brain == null:
			_spots.erase(f.id)
			continue
		var at := Vector2(f.pos.x, f.pos.z)
		var lead: RefCounted = brain.team.leader
		if lead != null and lead.alive:
			var gap := at.distance_to(Vector2(lead.pos.x, lead.pos.z))
			_mate_gap += Vector3(gap, 1, int(gap > 20.0))
		# Veut avancer : ni à l'arrêt voulu, ni au combat.
		if _spots.has(f.id) and brain._move != brain.Move.NONE and brain.mode != brain.Mode.FIGHT:
			var role := "suiveurs" if lead != null else "meneurs et seuls"
			var count: Array = _stuck.get(role, [0, 0])
			_stuck[role] = [count[0] + int(at.distance_to(_spots[f.id]) < STUCK_MOVE), count[1] + 1]
		_spots[f.id] = at


# --- Humain fictif ----------------------------------------------------------

## Attaque ce qui est près, garde ou roule contre un coup, change d'ensemble,
## ramasse une arme, sinon visite les villages puis le château.
func _drive(server: MatchServer) -> void:
	var sim := server.sim
	var f := sim.fighters[0]
	var here := Vector2(f.pos.x, f.pos.z)
	var target := Vector2.INF
	var aim := Vector3.FORWARD
	var attack := false
	var stats: Dictionary = Rules.WEAPONS[f.weapon() if f.arrows > 0 or f.weapon() == "fists" \
			or Rules.WEAPONS[f.weapon()].speed == 0.0 else "fists"]

	var enemy: Fighter = null
	var nearest := 30.0
	for other in sim.fighters_near(f.pos, 30.0):
		var dist := f.pos.distance_to(other.pos)
		if other != f and not Fighter.allied(f, other) and dist < nearest \
				and sim.ground.line_clear(f.pos + Vector3.UP * 1.4, other.pos + Vector3.UP * 1.4):
			enemy = other
			nearest = dist
	if enemy != null:
		aim = (enemy.pos - f.pos).normalized()
		var reach: float = minf(stats.range, 30.0) * 0.8
		attack = nearest <= stats.range
		if nearest > reach:
			target = Vector2(enemy.pos.x, enemy.pos.z)
	# Contre un coup qui part : deux fois sur trois la garde, sinon la roulade.
	var block := false
	if enemy != null and nearest < 5.0:
		@warning_ignore("integer_division")
		var turn := (sim.tick / 40) % 3
		var threatened := enemy.swing != "" or (turn == 0 and f.cooldown > 0.0)
		block = threatened and turn != 2 and Rules.can_guard(f.weapon(), f.shield)
		if enemy.swing != "" and turn == 2 and not f.busy() and f.stamina >= Rules.ROLL_COST:
			var side := Vector3(-aim.z, 0.0, aim.x)
			_human.roll += 1
			server.receive(f.id, {"k": "act", "a": "roll", "n": _human.roll,
					"v": posmod(roundi(rad_to_deg(atan2(-side.x, -side.z))), 360)})
		attack = attack and not block
	# Change d'ensemble de temps en temps, quand les deux sont remplis.
	if sim.tick % 200 == 0 and not f.weapons.has(""):
		server.receive(f.id, {"k": "act", "a": "swap", "v": 0})
		_human.swap += 1
	if f.hp < 60.0 and Rules.bag_count(f.supplies) > 0 and f.heal_left <= 0.0 and nearest > 8.0:
		server.receive(f.id, {"k": "act", "a": "heal", "v": 0})

	if enemy == null:
		var best := 30.0
		for item in sim.loot_near(f.pos, 30.0):
			var useful: bool = (item.kind == "weapon" and f.weapons.has("")) \
					or (item.kind == "armor" and item.amount > f.armor) \
					or (Rules.CONSUMABLES.has(item.kind) and Rules.bag_room(f.supplies, item.kind) > 0)
			var at := Vector2(item.pos.x, item.pos.z)
			# Seulement en ligne droite, pour ne pas rester collé à un mur.
			if useful and at.distance_to(here) < best and server.nav.straight_clear(here, at):
				best = at.distance_to(here)
				target = at
		if best < Rules.PICKUP_RANGE - 0.3:
			server.receive(f.id, {"k": "act", "a": "pickup", "v": Rules.PICK_NEAREST})

	if target == Vector2.INF and enemy == null:
		var goal := Vector2(30, 30)
		if sim.gate_time < 0.0:
			var v: Dictionary = sim.data.villages[_goal % sim.data.villages.size()]
			goal = v.pos
			if here.distance_to(goal) < 20.0 or sim.time - _goal_since > 90.0 \
					or goal.length() > sim.mist.radius:
				_goal += 1
				_goal_since = sim.time
			if sim.time > 600.0:
				goal = sim.data.gate_fronts()[0]
		var next := server.nav.field_to(goal)
		var cell := sim.data.index_at(here.x, here.y)
		if next[cell] >= 0 and next[cell] != cell:
			target = sim.data.cell_pos(next[cell])
		else:
			target = goal

	var dir := Vector3.ZERO
	if target != Vector2.INF and here.distance_to(target) > 0.3:
		var d := (target - here).normalized()
		dir = Vector3(d.x, 0.0, d.y)
		if enemy == null:
			aim = dir
	# Mêlée : un clic par coup ; tenir chargerait.
	if f.swing != "":
		attack = false
	# L'arc se relâche une fois bandé.
	if f.draw >= Rules.DRAW_FULL:
		attack = false
	var guarding := block and f.stamina > 0.0
	_human.guard += int(f.guard)
	var step := dir * Rules.move_speed(not f.winded, f.heal_left > 0.0, guarding, f.swing != "",
			f.stagger_left > 0.0, false, f.draw >= 0.0, false, f.hp) * Rules.pace_factor(dir, aim) * Rules.TICK
	if f.roll_left > 0.0:
		step = f.roll_dir * Rules.ROLL_SPEED * Rules.TICK
	var to := f.pos + step
	if not sim.ground.is_free(to.x, to.z) and sim.ground.is_free(f.pos.x, f.pos.z):
		if sim.ground.is_free(to.x, f.pos.z):
			to.z = f.pos.z
		elif sim.ground.is_free(f.pos.x, to.z):
			to.x = f.pos.x
		else:
			to = f.pos
	to.y = sim.ground.ground_y(to.x, to.z)
	server.receive(f.id, {"k": "move", "dir": dir, "run": true, "aim": aim, "attack": attack, "pos": to,
			"block": block})
