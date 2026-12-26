extends SceneTree
## Parties où une équipe sur deux joue sans ruse (src/bots/tactics.gd coupé) : les ruses
## servent-elles à quelque chose, et que coûtent-elles ?
## godot --headless --path . -s tools/bench_bots.gd -- --matches=6 --first=1 --mode=solo
## --tous : ruses pour tous ; --aucun : pour personne (coût et part du corps à corps).
## Rang moyen : 0 = premier, 1 = dernier ; à armes égales, 0,5 pour les deux camps.

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")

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
	var matches := 6
	var first := 1
	var mode := "solo"
	var who := "moitié"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--matches="):
			matches = arg.substr(10).to_int()
		elif arg.begins_with("--first="):
			first = arg.substr(8).to_int()
		elif arg.begins_with("--mode=") and Rules.MODES.has(arg.substr(7)):
			mode = arg.substr(7)
		elif arg in ["--tous", "--aucun"]:
			who = arg.substr(2)
	var ranks := {true: Vector2.ZERO, false: Vector2.ZERO} ## ruse -> (somme, nombre)
	var wins := {true: 0, false: 0}
	var counts := {}
	var tempers := {} ## tempérament -> (somme des rangs, nombre)
	var hits := {"mêlée": 0.0, "tir": 0.0}
	var spent := Vector2.ZERO ## µs dans bots.update, tics
	var length := 0.0
	for k in matches:
		var number := first + k
		var server := MatchServer.new()
		server.start(IslandGenerator.generate(number), number, 0, mode)
		var sim := server.sim
		for f in sim.fighters:
			# On inverse d'une partie à l'autre : aucune place de départ n'avantage un camp.
			if who == "aucun" or (who == "moitié" and (f.team + k) % 2 == 0):
				server.bots.plain[f.id] = true
		while sim.winner_id == 0 and sim.time < MAX_GAME:
			var before := Time.get_ticks_usec()
			server.tick()
			spent += Vector2(Time.get_ticks_usec() - before, 1)
			for e in sim.events:
				if e.t == "hurt" and e.by > 0 and e.by <= sim.fighters.size():
					var by := sim.being(e.by)
					hits["tir" if Rules.WEAPONS[by.weapon()].speed > 0.0 else "mêlée"] += float(e.get("damage", 1.0))
		var teams := ceilf(float(sim.fighters.size()) / sim.team_size)
		for f in sim.fighters:
			var smart: bool = not server.bots.plain.has(f.id)
			var place := (f.rank - 1) / (teams - 1.0)
			ranks[smart] += Vector2(place, 1)
			if f.rank == 1:
				wins[smart] += 1
			var brain: RefCounted = server.bots.brains.get(f.id)
			if brain == null or not smart:
				continue
			tempers[brain.tactics.temper] = tempers.get(brain.tactics.temper, Vector2.ZERO) + Vector2(place, 1)
			for key: String in brain.tactics.counts:
				counts[key] = counts.get(key, 0) + brain.tactics.counts[key]
		length += sim.time
	print("%s, %s : durée moyenne %.0f s, server.tick() %.3f ms en moyenne" % [mode, who,
			length / matches, spent.x / spent.y / 1000.0])
	for smart: bool in [true, false]:
		if ranks[smart].y > 0.0:
			print("  %s : rang moyen %.3f, %d gagnant(s)" % ["avec ruses" if smart else "sans ruse ",
					ranks[smart].x / ranks[smart].y, wins[smart]])
	for temper: String in tempers:
		print("  %s : rang moyen %.3f (%d bots)" % [temper, tempers[temper].x / tempers[temper].y,
				int(tempers[temper].y)])
	print("  ruses : %s" % counts)
	print("  coups portés : %s" % hits)
	quit(0)
