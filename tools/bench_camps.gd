extends SceneTree
## Banc d'essai des camps de bandits (le joueur simulé est décrit dans camp_fight.gd).
## godot --headless --path . -s tools/bench_camps.gd -- [--islands=5] [--fights=1]
##       [--only=moyen] [--set=bandit.strength=0.5] (répétable : essayer une valeur sans
##       toucher au catalogue ; « swing.cooldown » descend d'un niveau)

const IslandGenerator := preload("res://src/world/island_generator.gd")
const CampFight := preload("res://tools/camp_fight.gd")

var _overrides := {} ## sorte -> {chemin: valeur}


func _initialize() -> void:
	_run()


func _run() -> void:
	var islands := 5
	var fights := 1
	var only := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--islands="):
			islands = arg.substr(10).to_int()
		elif arg.begins_with("--fights="):
			fights = arg.substr(9).to_int()
		elif arg.begins_with("--only="):
			only = arg.substr(7)
		elif arg.begins_with("--set="):
			var parts := arg.substr(6).split("=")
			var key := parts[0].split(".", true, 1)
			if not _overrides.has(key[0]):
				_overrides[key[0]] = {}
			_overrides[key[0]][key[1]] = parts[1].to_float()
	var results := {}
	for s in range(1, islands + 1):
		var data := IslandGenerator.generate(s)
		for place in data.places:
			if place.kind != "bandit_camp":
				continue
			for match_seed in range(1, fights + 1):
				for profile: String in CampFight.PROFILES:
					if only != "" and not profile in only.split(","):
						continue
					if not results.has(profile):
						results[profile] = []
					results[profile].append(CampFight.fight(data, place, match_seed, CampFight.PROFILES[profile],
							_overrides))
	for profile: String in results:
		var list: Array = results[profile]
		var won := list.filter(func(r: Dictionary) -> bool: return r.won)
		var lost := list.filter(func(r: Dictionary) -> bool: return r.lost)
		var sum := func(all: Array, key: String) -> float:
			return all.reduce(func(total: float, r: Dictionary) -> float: return total + float(r[key]), 0.0)
		print("%-7s %d combats : %d gagnés, %d perdus, %d sans fin ; bandits tués %.1f sur %.1f ; vie perdue %.0f ; %d sans une égratignure" % [
				profile, list.size(), won.size(), lost.size(), list.size() - won.size() - lost.size(),
				sum.call(list, "killed") / list.size(), sum.call(list, "crew") / list.size(),
				sum.call(list, "harm") / list.size(), won.filter(func(r: Dictionary) -> bool: return r.harm == 0.0).size()])
	quit()
