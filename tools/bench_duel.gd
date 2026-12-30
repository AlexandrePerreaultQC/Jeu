extends SceneTree
## Duels entre deux niveaux de bots, à armes égales : qui gagne ?
## godot --headless --path . -s tools/bench_duel.gd -- --duels=60 --a=2 --b=1 --weapon=sword
## (niveaux de src/bots/bot_levels.gd : 0 Facile, 1 Normal, 2 Difficile)

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")

const GAP := 6.0
const LIMIT := 90.0

var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	var opts := {"duels": "60", "a": "2", "b": "1", "weapon": "sword"}
	for arg in OS.get_cmdline_user_args():
		for key: String in opts:
			if arg.begins_with("--%s=" % key):
				opts[key] = arg.get_slice("=", 1)
	var levels := [String(opts.a).to_int(), String(opts.b).to_int()]
	var island := IslandGenerator.generate(1, {"players": 2, "truce": 0, "animals": 0,
			"guards": 0, "villagers": 0, "horses": 0, "golem": 0, "convoy": 0, "powers": 0})
	var wins := [0, 0]
	var draws := 0
	var spots := RandomNumberGenerator.new()
	spots.seed = 7
	var server: MatchServer
	for k in String(opts.duels).to_int():
		server = MatchServer.new()
		server.start(island, k + 1, 0, "solo")
		var sim := server.sim
		var at := Vector2.ZERO
		var along := Vector2.RIGHT
		while true:
			at = Vector2(spots.randf_range(-600, 600), spots.randf_range(-600, 600))
			along = Vector2.from_angle(spots.randf() * TAU)
			if island.height_at(at.x, at.y) > 2.0 and server.nav.straight_clear(at - along * 8.0, at + along * 8.0):
				break
		for i in 2: # on échange les places d'un duel à l'autre
			var f := sim.fighters[i]
			var side := -1.0 if (i + k) % 2 == 0 else 1.0
			var p := at + along * side * GAP * 0.5
			f.pos = Vector3(p.x, island.height_at(p.x, p.y), p.y)
			f.heading = atan2(along.x * side, along.y * side)
			f.weapons = [String(opts.weapon), ""]
			f.armor = 1
			f.shield = 1
			server.bots.levels[f.id] = levels[i]
		while sim.winner_id == 0 and sim.time < LIMIT:
			for f in sim.fighters:
				f.awake = true
			server.tick()
		if sim.winner_id == 0:
			draws += 1
		else:
			wins[sim.winner_id - 1] += 1
	print("%s %s contre %s : %d à %d, %d sans vainqueur" % [opts.weapon,
			BotLevels.LEVELS[levels[0]].name, BotLevels.LEVELS[levels[1]].name, wins[0], wins[1], draws])
	quit(0)
