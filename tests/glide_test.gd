extends "res://tests/team_test.gd"
## Ailes de brume : laissées par le dragon, une par membre d'équipe, et jamais vers le château.
## godot --headless --path . -s tests/glide_test.gd -- --seed=1

const GlideRules := preload("res://src/powers/glide_rules.gd")


func _tests() -> void:
	_test_castle_rule()
	_test_drop_and_claims()


func _test_castle_rule() -> void:
	var edge := IslandData.CASTLE_HALF + float(GlideRules.GLIDE.keep_out)
	var out := Vector3(edge + 1.0, 80.0, 0.0)
	_check(GlideRules.enters(out, out + Vector3(-3, 0, 0)), "on entre chez le château en planant")
	_check(not GlideRules.enters(out, out + Vector3(0, 0, 3)), "impossible de longer le château")
	_check(not GlideRules.enters(Vector3(10, 0, 0), Vector3(20, 0, 0)), "impossible d'en sortir")
	var kept := GlideRules.keep_out(out, Vector2(-13, 13), 0.2)
	_check(kept.x == 0.0 and kept.y == 13.0, "le vol ne glisse pas le long de la limite : %s" % kept)


func _test_drop_and_claims() -> void:
	var server: MatchServer = MatchServer.new()
	server.start(_data, 1, 1, "duo")
	var sim: MatchSim = server.sim
	var f: RefCounted = sim.fighters[0]
	sim.dragon.hatch(sim)
	sim.dragon.beast.alive = false
	sim.dragon.step(sim)
	var wings: Array = sim.loot.values().filter(func(l: Dictionary) -> bool: return l.kind == "wings")
	_check(wings.size() == 2, "%d paires d'ailes en duo" % wings.size())
	f.power = "fire"
	f.pos = wings[0].pos
	sim._gather(f)
	_check(f.glide and f.power == "fire", "ailes non prises, ou pouvoir perdu")
	sim._gather(f)
	_check(sim.loot.values().filter(func(l: Dictionary) -> bool: return l.kind == "wings").size() == 1,
			"un joueur ailé en prend une seconde paire")

	# Haut dans le ciel, au-dessus d'un terrain nu, loin du château.
	var at := Vector2(IslandData.CASTLE_HALF + 100.0, 0.0)
	var floor_y := maxf(sim.ground.ground_y(at.x, at.y), 0.0)
	var start := Vector3(at.x, floor_y + 60.0, at.y)
	_put_high(sim, f, start)
	f.intent.glide = true
	var p := start
	var taken := 0
	for k in 40:
		sim.time += 0.1
		sim._budget[f.id] = 5.0
		p += Vector3(0, -float(GlideRules.GLIDE.sink) * 0.1, float(GlideRules.GLIDE.speed) * 0.1)
		taken += int(sim._apply_claim(f, p))
	_check(taken == 40, "vol plané : %d positions sur 40 admises" % taken)
	# Rester en l'air sans descendre finit par être refusé.
	var hung := 0
	for k in 300:
		sim.time += 0.1
		sim._budget[f.id] = 5.0
		hung += int(not sim._apply_claim(f, Vector3(p.x, p.y, p.z + (0.5 if k % 2 == 0 else 0.0))))
	_check(hung > 0, "on peut rester suspendu avec les ailes")
	# Près du sol non plus : sans descendre, on perd la vitesse du vol.
	var low := Vector3(at.x, floor_y + 8.0, at.y)
	_put_high(sim, f, low)
	for k in 30:
		sim.time += 0.1
		sim._budget[f.id] = 5.0
		sim._apply_claim(f, low + Vector3(0, 0, 0.5 if k % 2 == 0 else 0.0))
	_check(not sim.gliding(f), "vol sans descendre près du sol")
	# Tomber d'en haut vers le château sans ouvrir les ailes reste permis.
	var rim := IslandData.CASTLE_HALF + float(GlideRules.GLIDE.keep_out) - 5.0
	var drop := Vector3(rim, 75.0, 0.0)
	_put_high(sim, f, drop)
	sim.gate_time = sim.time
	f.intent.glide = false
	sim._budget[f.id] = 5.0
	sim.time += 0.1
	_check(sim._apply_claim(f, drop + Vector3(-0.3, -1.0, 0)), "une simple chute est refusée au porteur d'ailes")
	f.intent.glide = true
	# Vers le château : refusé à la limite.
	var edge := IslandData.CASTLE_HALF + float(GlideRules.GLIDE.keep_out)
	var near := Vector3(edge + 0.5, 70.0, 0.0)
	_put_high(sim, f, near)
	sim.gate_time = sim.time
	sim._budget[f.id] = 5.0
	_check(not sim._apply_claim(f, near + Vector3(-1.5, -0.3, 0)), "un vol entre chez le château")
	# Sans les ailes, la même descente lente est refusée.
	f.glide = false
	_put_high(sim, f, start)
	p = start
	var slow := 0
	for k in 40:
		sim.time += 0.1
		sim._budget[f.id] = 5.0
		p.y -= 0.3
		slow += int(not sim._apply_claim(f, p))
	_check(slow > 0, "sans ailes, la chute lente passe")


func _put_high(sim: MatchSim, f: RefCounted, at: Vector3) -> void:
	sim._aloft.erase(f.id)
	f.pos = at
	sim._footing[f.id] = at.y
	sim._fall[f.id] = Vector2(at.y, sim.time)
