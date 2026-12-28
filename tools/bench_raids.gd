extends SceneTree
## Mesure des mini-boss sur des parties entières de bots.
## godot --headless --path . -s tools/bench_raids.gd -- --matches=12 --first=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")

const MAX_GAME := 28.0 * 60.0


func _init() -> void:
	var matches := 12
	var first := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--matches="):
			matches = arg.substr(10).to_int()
		elif arg.begins_with("--first="):
			first = arg.substr(8).to_int()
	for number in range(first, first + matches):
		_play(number)
	quit()


func _play(number: int) -> void:
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(number), number, 0)
	var sim := server.sim
	var causes := {}
	for boss in sim.population.bosses:
		for key: String in preload("res://src/creatures/creature_catalog.gd").moves_of(boss.stats):
			causes[preload("res://src/creatures/boss_catalog.gd").MOVES[key].cause] = boss.kind
	var warns := 0
	var caught := 0
	var hitters := {}   ## boss -> {bot: instant du premier coup}
	var deaths := {}    ## boss -> morts sous ses attaques
	var near_deaths := 0 ## morts par un combattant dans un repaire
	var killed := []
	var ms_sum := 0.0
	var worst := 0.0
	var ticks := 0
	var gate_alive := -1
	var dead := {}
	var alive_at := {}  ## minute -> vivants
	var heeded := {}    ## bots qui répondent au fracas (chasseurs du même repaire compris)
	var trophies := {}  ## butin de boss porté par un combattant
	while sim.winner_id == 0 and sim.time < MAX_GAME:
		var before := Time.get_ticks_usec()
		server.tick()
		var ms := (Time.get_ticks_usec() - before) / 1000.0
		ms_sum += ms
		worst = maxf(worst, ms)
		ticks += 1
		for minute: int in [3, 5, 8, 12]:
			if not alive_at.has(minute) and sim.time >= minute * 60.0:
				alive_at[minute] = sim.alive_count
		for e in sim.events:
			match e.t:
				"warn":
					warns += 1
				"hurt":
					if e.id > 1000:
						var c: RefCounted = sim.being(e.id)
						if c.stats.has("moves") and e.by > 0 and e.by <= 1000:
							if not hitters.has(c.kind):
								hitters[c.kind] = {}
							if not hitters[c.kind].has(e.by):
								hitters[c.kind][e.by] = sim.time
				"died":
					if causes.has(e.cause):
						deaths[causes[e.cause]] = deaths.get(causes[e.cause], 0) + 1
					elif e.id <= 1000:
						var f := sim.being(e.id)
						for boss in sim.population.bosses:
							if Vector2(f.pos.x, f.pos.z).distance_to(boss.home) < 25.0:
								near_deaths += 1
								break
				"gates":
					gate_alive = sim.alive_count
		if ticks % 20 == 0:
			for f in sim.fighters:
				if not f.alive:
					continue
				for item: String in ["troll_club", "leech_blade"]:
					if item in f.weapons:
						trophies[item] = true
				if f.shield >= 3:
					trophies["ecu"] = true
				var brain: RefCounted = server.bots.brains.get(f.id)
				if brain != null and brain._din_until > sim.time:
					for boss in sim.population.bosses:
						if brain._din.distance_to(boss.home) < 30.0:
							heeded[f.id] = true
		for boss in sim.population.bosses:
			if not boss.alive and not dead.has(boss.kind):
				dead[boss.kind] = true
				killed.append("%s %d:%02d par %d" % [boss.kind, int(sim.time) / 60, int(sim.time) % 60,
						boss.last_hurt_by])
	var fighters := 0
	for kind: String in hitters:
		fighters += hitters[kind].size()
	var winner := sim.being(sim.winner_id) if sim.winner_id > 0 else null
	var gear := ""
	if winner != null:
		gear = "%s+%s a%d b%d" % [winner.weapons[0], winner.weapons[1], winner.armor, winner.shield]
	print("PARTIE %d : duree %.0f s, portes %.0f s (%d vivants), annonces %d, engages %d %s, tombes %s, vivants_min %s, morts_boss %s, morts_repaire %d, au_fracas %d, butin %s, tic %.2f ms (pire %.1f), gagnant %s" % [
			number, sim.time, sim.gate_time, gate_alive, warns, fighters,
			hitters.keys().map(func(k: String) -> String: return "%s:%d" % [k, hitters[k].size()]),
			killed, alive_at, deaths, near_deaths, heeded.size(), trophies.keys(), ms_sum / ticks, worst, gear])
