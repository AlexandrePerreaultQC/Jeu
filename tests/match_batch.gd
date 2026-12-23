extends SceneTree
## Lot de parties complètes, tics enchaînés. Les parties 5, 10, 15 et 20 ont un
## humain fictif, qui passe par MatchServer.receive comme un vrai client.
## godot --headless --path . -s tests/match_batch.gd -- --matches=20 --first=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const MAX_GAME := 28.0 * 60.0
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
var _seed := 0
var _causes := {}
var _ticks_ms := 0.0         ## coût de server.tick() avec un humain
var _ticks := 0
var _worst_ms := 0.0
var _goal := 0               ## destination du humain fictif
var _goal_since := 0.0
var _counts := {}            ## compteurs de combat du lot
var _human := {}             ## gestes du humain fictif, sur la partie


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
	if _ticks > 0 and (_ticks_ms / _ticks > MAX_TICK_MEAN or _worst_ms > MAX_TICK_WORST):
		_fail("server.tick() trop lent : %.2f ms en moyenne, %.1f ms au pire" % [
				_ticks_ms / _ticks, _worst_ms])
	print("Morts par cause : %s" % [_causes])
	print("RÉSUMÉ : %d partie(s), %d en échec, %d échec(s), %d erreur(s) de script, %d/%d morts par arme, plus longue %s, plus lente %.1f s, total %.0f s" % [
			matches, failed, _failures, _errors.count, weapon_deaths, total, _clock(longest), slowest,
			(Time.get_ticks_msec() - start) / 1000.0])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _fail(message: String) -> void:
	_failures += 1
	print("ÉCHEC île %d partie %d : %s" % [_seed, _seed, message])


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
	server.start(IslandGenerator.generate(number), number, int(with_human))
	var sim := server.sim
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
		if with_human:
			var before := Time.get_ticks_usec()
			server.tick()
			var ms := (Time.get_ticks_usec() - before) / 1000.0
			_ticks_ms += ms
			_ticks += 1
			_worst_ms = maxf(_worst_ms, ms)
			for msg in server.take_messages(1):
				fixes += int(msg.k == "fix")
		else:
			server.tick()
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
	if winners.size() != 1 or alive.size() != 1 or alive[0].id != sim.winner_id or alive[0].rank != 1:
		_fail("pas de gagnant unique (%d annonce(s), %d vivant(s))" % [winners.size(), alive.size()])
	elif ranks.size() != Rules.FIGHTERS or ranks.has(0):
		_fail("rangs en double ou manquants")
	if sim.time >= MAX_GAME:
		_fail("partie non finie après 28 min")
	if bad_gates:
		_fail("portes ouvertes au mauvais moment (%.1f s, %d vivants)" % [sim.gate_time, gate_alive])
	if real > MAX_REAL:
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
		if other != f and dist < nearest \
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
			server.receive(f.id, {"k": "act", "a": "roll",
					"v": posmod(roundi(rad_to_deg(atan2(-side.x, -side.z))), 360)})
			_human.roll += 1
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
