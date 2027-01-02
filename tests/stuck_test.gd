extends "res://tests/team_test.gd"
## Un bot pris contre un obstacle mince d'un plancher (île 5) s'en dégage.
## godot --headless --path . -s tests/stuck_test.gd

const IslandGen := preload("res://src/world/island_generator.gd")
const TRAP := Vector2(294.2, 360.0) ## +x barré à 30 cm, alors que la grille y fait passer


func _tests() -> void:
	var island: IslandData = IslandGen.generate(5)
	var server: MatchServer = MatchServer.new()
	server.start(island, 5, 0, "eight")
	var sim: MatchSim = server.sim
	var ground: RefCounted = sim.ground
	var at := Vector3(TRAP.x, 0.0, TRAP.y)
	at.y = ground.ground_y(at.x, at.z)
	_check(ground.is_free(at.x, at.z, at.y) and not ground.can_move(at, at + Vector3(0.3, 0, 0)),
			"le piège de l'île 5 n'est plus là : choisir un autre endroit")
	server.tick()
	var f: RefCounted = sim.fighters[0]
	var brain: RefCounted = server.bots.brains[f.id]
	for attempt in 5:
		f.pos = at
		brain._move = brain.Move.PATH
		brain.mode = brain.Mode.FOLLOW
		brain._anchor = TRAP
		brain._anchor_time = -100.0
		brain._check_stuck(sim, server.nav, TRAP)
		_check(brain._move != brain.Move.NONE and _walks(ground, at, brain._path),
				"le détour %d repart dans l'obstacle : %s" % [attempt, brain._path])
	_test_altar(server, f, brain)


## Île 9 : le chemin vers l'autel s'en éloigne d'abord, au-delà des 70 m où on le choisit.
func _test_altar(server: MatchServer, f: RefCounted, brain: RefCounted) -> void:
	var sim: MatchSim = server.sim
	var altar: Vector3 = sim.powers.altars[0].pos
	var spot := Vector2(altar.x, altar.z)
	sim.powers.rest_until.fill(INF)
	sim.powers.rest_until[0] = 0.0
	f.power = ""
	brain.team.leader = null
	var near := spot + Vector2(69.5, 0.0)
	f.pos = Vector3(near.x, altar.y, near.y)
	_check(brain.powers.seek(sim, brain, server.nav, near, INF), "l'autel à 69,5 m n'est pas visé")
	var far := spot + Vector2(72.0, 0.0)
	f.pos = Vector3(far.x, altar.y, far.y)
	_check(brain.powers.seek(sim, brain, server.nav, far, INF),
			"l'autel est abandonné dès que le chemin s'en éloigne")
	f.power = "dash"
	brain.powers.seek(sim, brain, server.nav, far, INF)
	f.power = ""
	_check(not brain.powers.seek(sim, brain, server.nav, far, INF),
			"un autel à 72 m, jamais choisi ou oublié, ne doit pas être visé")


## Le premier vrai pas de ce chemin est-il faisable, sur 2 m au plus ?
func _walks(ground: RefCounted, at: Vector3, path: PackedVector2Array) -> bool:
	var goal := Vector2.INF
	for p in path:
		if p.distance_to(TRAP) > 0.3:
			goal = p
			break
	if goal == Vector2.INF:
		return false
	var from := at
	var reach := minf(TRAP.distance_to(goal), 2.0)
	for k in range(1, ceili(reach / 0.3) + 1):
		var flat := TRAP + TRAP.direction_to(goal) * minf(k * 0.3, reach)
		var next := Vector3(flat.x, ground.walk_y(from, Vector3(flat.x, from.y, flat.y)), flat.y)
		if not ground.can_move(from, next):
			return false
		from = next
	return true
