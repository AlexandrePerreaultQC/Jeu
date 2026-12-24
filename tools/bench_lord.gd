extends SceneTree
## Difficulté de la salle du trône contre les joueurs simulés (tests/boss_duel.gd).
## godot --headless --path . -s tools/bench_lord.gd -- --seed=1 --runs=12

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Duel := preload("res://tests/boss_duel.gd")


func _init() -> void:
	var seed_value := 1
	var runs := 12
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--runs="):
			runs = arg.get_slice("=", 1).to_int()
	var data := IslandGenerator.generate(seed_value)
	for guards: bool in [false, true]:
		for dodges: bool in [false, true]:
			var wins := 0
			var left := 0.0
			var seconds := 0.0
			var hp := 0.0
			for run in runs:
				var server := Duel.arena(data, run)
				var result := Duel.fight(server, dodges, guards)
				wins += int(result.won)
				left += result.left
				seconds += result.seconds
				hp += maxf(result.hp, 0.0)
			print("%s, %s : %d/%d victoires, seigneur à %.0f %%, %.0f s, %.0f PV restants" % [
					"avec la garde" if guards else "seigneur seul",
					"esquive" if dodges else "frappe et recule", wins, runs,
					left / runs * 100.0, seconds / runs, hp / runs])
	quit()
