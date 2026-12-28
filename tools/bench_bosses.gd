extends SceneTree
## Cadence des mini-boss et durée d'un combat contre un joueur simulé qui lit les annonces
## (épée, armure 3, bouclier 2, île 1).
## godot --headless --path . -s tools/bench_bosses.gd -- troll|sorcerer|cursed_knight|mist_dragon
const Gen := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
var data

func _initialize() -> void:
	data = Gen.generate(1)
	var kind := "troll"
	for a in OS.get_cmdline_user_args():
		kind = a
	# Cadence : joueur immortel, à quelques mètres.
	var gaps := []
	var idle := 0.0
	var total := 0.0
	for s in 6:
		var r := _fight(kind, s, false)
		gaps.append_array(r.gaps)
		idle += r.idle
		total += r.seconds
	var mean := 0.0
	for g in gaps:
		mean += g / gaps.size()
	print("cadence %s : %.2f s entre deux annonces (%d), disponible sans attaquer %.0f %%" % [kind, mean, gaps.size(), 100.0 * idle / total])
	var wins := 0
	var dur := 0.0
	var hp := 0.0
	var left := 0.0
	var deaths := 0
	for s in 16:
		var r := _fight(kind, s, true)
		wins += int(r.won)
		if r.won:
			dur += r.seconds
			hp += r.hp
		left += r.left
		deaths += int(r.dead)
	print("combat %s : %d/16 victoires, %d morts, %.1f s, %.0f PV restants ; vie du boss restante %.0f %%" % [kind, wins, deaths, dur / maxi(wins, 1), hp / maxi(wins, 1), 100.0 * left / 16])
	quit()

func _fight(kind: String, s: int, real: bool) -> Dictionary:
	var server := MatchServer.new()
	server.start(data, s + 1, 1)
	var sim = server.sim
	var boss = null
	for c in sim.population.list:
		if c.kind == kind:
			boss = c
		else:
			c.alive = false
			c.span_ticks = 0
	sim.population._cells.clear()
	sim.tick = roundi(100.0 / Rules.TICK)
	sim.time = 100.0
	var turn := 0.0
	var home: Vector2
	if boss == null: # le boss caché : il arrive du ciel une fois son œuf brisé
		sim.dragon.hatch(sim)
		boss = sim.dragon.beast
		home = data.dragon.pos
	else:
		sim.population._cells[boss.cell] = [boss]
		turn = data.lairs[sim.population.bosses.find(boss)].rot
		home = Vector2(boss.pos.x, boss.pos.z)
	var f = sim.fighters[0]
	f.human = false
	var p := home + Vector2.from_angle(turn + s * 0.1) * 6.0
	f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)
	f.weapons[0] = "sword"
	f.active_slot = 0
	f.armor = 3
	f.shield = 2
	var zones: Array = []
	var impact := 0.0
	var react := 0.0
	var last := -1.0
	var gaps := []
	var idle := 0.0
	var blockable := false
	while f.alive and boss.alive and sim.time < (340.0 if real else 160.0):
		var to := Vector2(boss.pos.x - f.pos.x, boss.pos.z - f.pos.z)
		var pos := Vector2(f.pos.x, f.pos.z)
		var i = f.intent
		i.aim = Vector3(to.x, 0, to.y).normalized()
		i.attack = false
		i.roll = false
		i.block = false
		i.run = false
		var dir := Vector2.ZERO
		var reach: float = float(Rules.WEAPONS.sword.range) + boss.girth - 0.25
		var caught: bool = real and sim.time >= react and zones.any(func(z): return BossMoves.inside(z, f.pos, 0.6))
		if caught:
			i.run = true
			var out := _way(sim, zones, f, pos)
			dir = out[0]
			if (out[1] > (impact - sim.time) * Rules.RUN_SPEED * 0.8 or impact - sim.time <= 0.22) and f.stamina >= Rules.ROLL_COST:
				i.roll = true
				i.roll_dir = Vector3(dir.x, 0, dir.y)
			elif blockable and out[1] > (impact - sim.time) * Rules.RUN_SPEED * 0.8 and f.stamina > 10.0:
				i.block = true
				i.aim = Vector3(to.x, 0, to.y).normalized()
				dir = Vector2.ZERO
		elif to.length() > reach:
			dir = to.normalized()
			i.run = f.stamina > 60.0
		elif f.cooldown < 0.001 and not f.busy() and (not real or (f.stamina > 55.0 and not zones.any(func(z): return BossMoves.inside(z, f.pos, 0.6)))):
			i.attack = true
		i.move_dir = Vector3(dir.x, 0, dir.y)
		if not real:
			f.hp = Rules.MAX_HP
			boss.hp = boss.stats.hp
			i.attack = false
		server.creatures.update()
		sim.step()
		if not boss.boss.has("cast") and sim.time >= float(boss.boss.get("busy_until", 0.0)):
			idle += Rules.TICK
		for e in sim.events:
			if e.t == "warn" and e.id == boss.id:
				zones = e.zones
				impact = sim.time + float(e.seconds) + BossMoves.last_delay(e.zones)
				react = sim.time + 0.25
				blockable = not Rules.cause(Moves.MOVES[e.move].cause).get("unblockable", false)
				if last >= 0.0:
					gaps.append(sim.time - last)
				last = sim.time
		if sim.time > impact + Rules.TICK:
			zones = []
	return {"dead": not f.alive, "won": not boss.alive, "seconds": sim.time - 100.0, "hp": f.hp, "left": maxf(boss.hp, 0.0) / boss.stats.hp, "gaps": gaps, "idle": idle}

func _way(sim, zones: Array, f, pos: Vector2) -> Array:
	for step in range(1, 12):
		for k in 16:
			var p := pos + Vector2.from_angle(k * TAU / 16.0) * step
			if sim.ground.is_free(p.x, p.y) and not zones.any(func(z): return BossMoves.inside(z, Vector3(p.x, f.pos.y, p.y), 0.6)):
				return [pos.direction_to(p), float(step)]
	return [Vector2.RIGHT, 9.0]
