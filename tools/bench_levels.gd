extends SceneTree
## Deux niveaux de bots dans les mêmes parties, une équipe sur deux chacun : le plus haut
## doit finir mieux placé. Rang moyen : 0 = premier, 1 = dernier.
## godot --headless --path . -s tools/bench_levels.gd -- --matches=6 --first=1 --a=2 --b=1
## (niveaux de src/bots/bot_levels.gd : 0 Facile, 1 Normal, 2 Difficile)

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")

const MAX_GAME := 28.0 * 60.0

var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	var opts := {"matches": 6, "first": 1, "a": 2, "b": 1}
	for arg in OS.get_cmdline_user_args():
		for key: String in opts:
			if arg.begins_with("--%s=" % key):
				opts[key] = arg.get_slice("=", 1).to_int()
	var ranks := {opts.a: Vector2.ZERO, opts.b: Vector2.ZERO} ## niveau -> (somme, nombre)
	var kills := {opts.a: 0, opts.b: 0}
	var wins := {opts.a: 0, opts.b: 0}
	for k in int(opts.matches):
		var number: int = opts.first + k
		var server := MatchServer.new()
		server.start(IslandGenerator.generate(number), number, 0, "solo")
		var sim := server.sim
		for f in sim.fighters: # on inverse d'une partie à l'autre
			server.bots.levels[f.id] = opts.a if (f.team + k) % 2 == 0 else opts.b
		while sim.winner_id == 0 and sim.time < MAX_GAME:
			server.tick()
			for e in sim.events:
				if e.t == "died" and e.by > 0 and e.by <= sim.fighters.size():
					kills[server.bots.levels[e.by]] += 1
		var teams := ceilf(float(sim.fighters.size()) / sim.team_size)
		for f in sim.fighters:
			var level: int = server.bots.levels[f.id]
			ranks[level] += Vector2((f.rank - 1) / (teams - 1.0), 1)
			if f.rank == 1:
				wins[level] += 1
	for level: int in ranks:
		print("%s : rang moyen %.3f, %d victimes, %d gagnant(s)" % [BotLevels.LEVELS[level].name,
				ranks[level].x / maxf(ranks[level].y, 1.0), kills[level], wins[level]])
	quit(0)
