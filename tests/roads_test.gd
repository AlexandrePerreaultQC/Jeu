extends SceneTree
## Les chemins sont toujours praticables : sur plusieurs îles, tous les 2 m le long de
## chaque chemin et de part et d'autre, la pente reste sous celle qu'on monte à pied.
## godot --headless --path . -s tests/roads_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS: Array[int] = [345674, 531010, 1, 2, 4, 7, 8, 12, 99, 2024]
const ALONG := 0.7      ## dénivelé par mètre dans le sens de la marche (35 degrés)
const SIDES: Array[float] = [-2.0, 0.0, 2.0] ## m de part et d'autre du milieu

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	OS.add_logger(_errors)
	for seed_value in SEEDS:
		_test_island(IslandGenerator.generate(seed_value), seed_value)
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


func _test_island(data: IslandData, seed_value: int) -> void:
	var worst := 0.0
	var where := Vector2.ZERO
	var bad := 0
	var steps := 0
	for road: PackedVector2Array in data.roads:
		for k in road.size() - 1:
			var count := ceili(road[k].distance_to(road[k + 1]) / 2.0)
			for j in count:
				var a := road[k].lerp(road[k + 1], float(j) / count)
				var b := road[k].lerp(road[k + 1], float(j + 1) / count)
				var across := (b - a).normalized().orthogonal()
				for side in SIDES:
					var p := a + across * side
					var q := b + across * side
					# Sur l'eau, on passe par le pont ; le château a ses portes.
					if data.river_dist[data.index_at(p.x, p.y)] < 7.0 \
							or data.river_dist[data.index_at(q.x, q.y)] < 7.0 \
							or maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 8.0 \
							or a.distance_to(b) < 0.5:
						continue
					steps += 1
					var slope := absf(data.height_at(q.x, q.y) - data.height_at(p.x, p.y)) / p.distance_to(q) \
							if p.distance_to(q) > 0.5 else 0.0
					if slope > ALONG:
						bad += 1
					if slope > worst:
						worst = slope
						where = p
	_checks += 1
	if bad > 0 or steps == 0:
		_failures += 1
		print("ÉCHEC : île %d : %d pas trop raides sur %d, le pire %.2f en %s" % [
				seed_value, bad, steps, worst, where])
	else:
		print("  île %d : %d pas, pente la plus forte %.2f" % [seed_value, steps, worst])
