extends SceneTree
## Mesures des maisons, sans affichage : temps de génération d'une île, temps de server.tick()
## avec 50 combattants, et nombre de maisons et de coffres par niveau de village.
## godot --headless --path . -s tools/bench_homes.gd -- [--seeds=4] [--ticks=1200]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")


func _initialize() -> void:
	var seeds := 4
	var ticks := 1200
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--ticks="):
			ticks = arg.get_slice("=", 1).to_int()
	var generation := PackedFloat64Array()
	var tick := 0.0
	for s in range(1, seeds + 1):
		var start := Time.get_ticks_usec()
		var data := IslandGenerator.generate(s)
		generation.append((Time.get_ticks_usec() - start) / 1000.0)
		var server := MatchServer.new()
		server.start(data, s, 0)
		start = Time.get_ticks_usec()
		for k in ticks:
			server.tick()
		tick += (Time.get_ticks_usec() - start) / 1000.0 / ticks
		var houses := {1: 0, 2: 0, 3: 0}
		var kinds := {}
		var chests := {1: 0, 2: 0, 3: 0}
		for b in data.buildings:
			if b.has("village") and b.has("kind") and not b.kind.begins_with("town"):
				var tier: int = data.villages[b.village].tier
				houses[tier] += 1
				kinds["%d:%s" % [tier, b.kind]] = int(kinds.get("%d:%s" % [tier, b.kind], 0)) + 1
		for chest in server.sim.chests.list:
			var home: Dictionary = server.sim.ground.homes.list[chest.home]
			if home.village >= 0:
				chests[data.villages[home.village].tier] += 1
		print("île %d : maisons %s, coffres %s, sortes %s" % [s, houses, chests, kinds])
	generation.sort()
	@warning_ignore("integer_division")
	print("génération médiane %.0f ms, server.tick moyen %.3f ms" % [generation[generation.size() / 2], tick / seeds])
	quit()
