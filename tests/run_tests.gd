extends SceneTree
## Vérifie les données de nombreuses îles. Options après « -- » : --count=100 --first=1 --size=90

const GroundStyle := preload("res://src/world/ground_style.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Homes := preload("res://src/world/homes.gd")
const StartPlaces := preload("res://src/world/start_places.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const CoastCatalog := preload("res://src/world/coast_catalog.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const GameRules := preload("res://src/game/rules.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SPAWN_COUNT := 50
const SPAWN_GAP := 30.0
const LOOT_RUN_MAX := 20.0  ## secondes de course au plus d'un départ à un lieu avec du butin
const SEA_REACH := 60.0      ## un départ doit avoir la mer à moins de cette distance
const SHORE_INLAND := 0.12   ## et rester dans la bande côtière
const FLAT_TOLERANCE := 0.5  ## dénivelé permis sous le château et devant ses portes
const VILLAGES := {1: 7, 2: 5, 3: 3}

var _errors := ErrorCounter.new()
var _started := false
var _failures := 0
var _failed_islands := {}
var _seed := 0
var _cave_count := 0
var _warren_count := 0
var _walks: Array[float] = [] ## marche de chaque départ jusqu'au butin (m)


func _process(_delta: float) -> bool:
	if _started:
		# _run s'est interrompu sans appeler quit : erreur de script.
		quit(1)
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	var count := 100
	var first := 1
	var size := 100
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--count="):
			count = arg.substr(8).to_int()
		elif arg.begins_with("--first="):
			first = arg.substr(8).to_int()
		elif arg.begins_with("--size="):
			size = arg.substr(7).to_int()
	if count < 1:
		printerr("ÉCHEC : --count doit être au moins 1")
		quit(1)
		return

	var start := Time.get_ticks_msec()
	var prints := {}
	var again := [first, first + count / 2, first + count - 1]
	for s in range(first, first + count):
		_seed = s
		var d := IslandGenerator.generate(s, {"map_size": size})
		_check_island(d)
		var print_now := _fingerprint(d)
		var relief := hash(d.heights)
		if prints.has(relief):
			_fail("relief identique à celui de l'île %d" % prints[relief])
		prints[relief] = s
		if s in again and _fingerprint(IslandGenerator.generate(s, {"map_size": size})) != print_now:
			_fail("le même numéro ne redonne pas les mêmes données")
		if (s - first + 1) % 10 == 0:
			print("… %d/%d" % [s - first + 1, count])

	print("grottes : %d, dont %d terriers de gobelins" % [_cave_count, _warren_count])
	var errors := _errors.count
	_walks.sort()
	if not _walks.is_empty():
		print("marche d'un départ au butin : médiane %.0f m, pire %.0f m" % [
				_walks[_walks.size() / 2], _walks[-1]])
	print("RÉSUMÉ : %d île(s), %d en échec, %d échec(s), %d erreur(s) de script, %.0f s" % [
			count, _failed_islands.size(), _failures, errors,
			(Time.get_ticks_msec() - start) / 1000.0])
	quit(0 if _failures == 0 and errors == 0 else 1)


func _fail(message: String) -> void:
	_failures += 1
	_failed_islands[_seed] = true
	print("ÉCHEC île %d : %s" % [_seed, message])


func _fingerprint(d: IslandData) -> int:
	var all := [d.heights, d.inland, d.river_dist, d.road_dist, d.blocked, d.castle_y,
			d.rivers, d.roads, d.villages, d.buildings, d.bridges, d.trees, d.bushes, d.grass, d.crops, d.spawns]
	return hash(var_to_bytes(all))


func _check_island(d: IslandData) -> void:
	var next := d.walk_field()
	_check_spawns(d, next)
	_check_starts(d, next)
	_check_castle(d)
	_check_border(d)
	_check_rivers(d)
	_check_villages(d, next)
	_check_homes(d, next)
	_check_caves(d, next)


## Au moins une grotte ; on entre à pied dans chacune par chaque entrée (elles traversent
## toutes), on y gagne chaque salle, et personne ne monte sur sa montagne.
func _check_caves(d: IslandData, next: PackedInt32Array) -> void:
	for cave: Dictionary in d.caves:
		_cave_count += 1
		_warren_count += int(cave.kind == "goblin_warren")
		var spots: Array[Vector2] = []
		for room: Dictionary in cave.net.rooms:
			spots.append(CaveNet.spot(cave, Vector2(room.at)))
		for mouth: Dictionary in cave.net.mouths:
			spots.append(CaveNet.mouth_spot(cave, mouth))
			spots.append(CaveNet.mouth_spot(cave, mouth, float(CaveNet.SHAPE.approach) * IslandData.CELL))
		for p in spots:
			if not _reaches_gate(d, next, d.index_at(p.x, p.y)):
				_fail("%s : salle ou entrée inaccessible en %s" % [cave.kind, p])
		if cave.net.mouths.size() < 2:
			_fail("%s ne traverse pas" % cave.kind)
		for k in cave.net.kind.size():
			var i: int = int(cave.net.first) + (k / int(cave.net.size.x)) * IslandData.N + k % int(cave.net.size.x)
			if cave.net.kind[k] in [CaveNet.ROCK, CaveNet.NOOK] and next[i] >= 0:
				_fail("%s : on monte sur la montagne" % cave.kind)
	if d.caves.is_empty():
		_fail("aucune grotte traversante")


## Ce pilier est-il un de ceux de ce pont, à sa hauteur ?
func _on_bridge(bridge: Dictionary, post: Dictionary) -> bool:
	return BridgeCatalog.solids(bridge).any(func(solid: Array) -> bool:
		var at: Vector2 = Vector2(bridge.pos.x, bridge.pos.z) + (solid[0] as Vector2).rotated(-bridge.rot)
		return at.distance_to(Vector2(post.pos.x, post.pos.z)) < 0.01 and absf(post.pos.y - bridge.pos.y) < 0.01)


## Vrai si le chemin partant de la case i finit à une porte.
func _reaches_gate(d: IslandData, next: PackedInt32Array, i: int) -> bool:
	var gates := {}
	for g in d.gate_fronts():
		gates[d.index_at(g.x, g.y)] = true
	for step in IslandData.N * IslandData.N:
		if i < 0 or next[i] < 0:
			return false
		if gates.has(i):
			return true
		i = next[i]
	return false


func _near_sea(d: IslandData, p: Vector3) -> bool:
	var cells := ceili(SEA_REACH / IslandData.CELL)
	for dz in range(-cells, cells + 1):
		for dx in range(-cells, cells + 1):
			var offset := Vector2(dx, dz) * IslandData.CELL
			if offset.length() <= SEA_REACH \
					and d.height_at(p.x + offset.x, p.z + offset.y) < 0.0:
				return true
	return false


func _check_spawns(d: IslandData, next: PackedInt32Array) -> void:
	if d.spawns.size() != SPAWN_COUNT:
		_fail("%d départs au lieu de %d" % [d.spawns.size(), SPAWN_COUNT])
	var dry := 0
	var far := 0
	var stuck := 0
	for p in d.spawns:
		if d.height_at(p.x, p.z) <= 0.0 or absf(p.y - d.height_at(p.x, p.z)) > 0.01:
			dry += 1
		if d.inland[d.index_at(p.x, p.z)] > SHORE_INLAND or not _near_sea(d, p):
			far += 1
		if not _reaches_gate(d, next, d.index_at(p.x, p.z)):
			stuck += 1
	if dry > 0:
		_fail("%d départ(s) hors de la terre ferme" % dry)
	if far > 0:
		_fail("%d départ(s) loin du rivage" % far)
	if stuck > 0:
		_fail("%d départ(s) sans chemin à pied jusqu'à une porte" % stuck)
	var closest := INF
	for a in d.spawns.size():
		for b in range(a + 1, d.spawns.size()):
			var pa := d.spawns[a]
			var pb := d.spawns[b]
			closest = minf(closest, Vector2(pa.x - pb.x, pa.z - pb.z).length())
	if closest < SPAWN_GAP:
		_fail("deux départs à %.1f m l'un de l'autre" % closest)


## Du butin à courte course de chaque départ, et pas de plage derrière un grand détour.
func _check_starts(d: IslandData, next: PackedInt32Array) -> void:
	var walk := d.walk_distances(StartPlaces.goal_cells(d))
	var limit := minf(StartPlaces.START.walk_max, LOOT_RUN_MAX * GameRules.RUN_SPEED)
	var worst := 0.0
	var detour := 0.0
	for p in d.spawns:
		var i := d.index_at(p.x, p.z)
		_walks.append(walk[i])
		worst = maxf(worst, walk[i])
		var length := 0.0
		while next[i] >= 0 and next[i] != i:
			length += d.cell_pos(i).distance_to(d.cell_pos(next[i]))
			i = next[i]
		detour = maxf(detour, length / (Vector2(p.x, p.z).length() - IslandData.CASTLE_HALF - 10.0))
	if worst > limit:
		_fail("un départ à %.0f m de marche de tout butin" % worst)
	if detour > StartPlaces.START.detour_max:
		_fail("un départ au chemin %.2f fois plus long que tout droit" % detour)


func _check_castle(d: IslandData) -> void:
	var keeps := d.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "castle_keep")
	if keeps.size() != 1 or Vector2(keeps[0].pos.x, keeps[0].pos.z).length() > 1.0:
		_fail("pas de donjon unique au centre")
	var reach := IslandData.CASTLE_HALF + 10.0
	var lo := INF
	var hi := -INF
	var x := -reach
	while x <= reach:
		var z := -reach
		while z <= reach:
			var h := d.height_at(x, z)
			lo = minf(lo, h)
			hi = maxf(hi, h)
			z += IslandData.CELL * 0.5
		x += IslandData.CELL * 0.5
	if hi - lo > FLAT_TOLERANCE or lo <= 0.0:
		_fail("terrain du château non plat (de %.2f à %.2f m)" % [lo, hi])


func _check_border(d: IslandData) -> void:
	var n := IslandData.N
	var land := 0
	for k in n:
		for i: int in [k, n * (n - 1) + k, k * n, k * n + n - 1]:
			if d.heights[i] >= 0.0:
				land += 1
	if land > 0:
		_fail("%d point(s) du bord hors de la mer" % land)


## Une rivière atteint la mer si elle y finit, ou rejoint une rivière qui l'atteint.
func _check_rivers(d: IslandData) -> void:
	var reaching := {}
	for k in d.rivers.size():
		var points: PackedVector3Array = d.rivers[k].points
		var end := points[points.size() - 1]
		if d.height_at(end.x, end.z) < 0.0:
			reaching[k] = true
		for m in points.size() - 1:
			if points[m + 1].y > points[m].y + 0.001:
				_fail("la surface de la rivière %d remonte" % k)
				break
	var changed := true
	while changed:
		changed = false
		for k in d.rivers.size():
			if reaching.has(k):
				continue
			var points: PackedVector3Array = d.rivers[k].points
			var end := points[points.size() - 1]
			for other: int in reaching.keys():
				if _distance_to_line(d.rivers[other].points, end) <= d.rivers[other].width:
					reaching[k] = true
					changed = true
					break
	if reaching.size() < 3:
		_fail("%d rivière(s) jusqu'à la mer (%d tracées), 3 attendues" % [
				reaching.size(), d.rivers.size()])


## Chaque maison s'ouvre sur un sol accessible, et son plancher n'est pas percé.
func _check_homes(d: IslandData, next: PackedInt32Array) -> void:
	var homes := Homes.new()
	homes.setup(d)
	var shut := 0
	var pierced := 0
	for home in homes.list:
		if homes.open_cell(d, home.outside, next) < 0 or not homes.walk_clear(home.outside, home.inside):
			shut += 1
		var high := absf(d.height_at(home.outside.x, home.outside.y) - home.floor_y) > 0.35
		for i in 5:
			for j in 5:
				var p: Vector3 = home.xf * Vector3((i - 2) * 0.5 * home.half.x, 0, (j - 2) * 0.5 * home.half.y)
				high = high or d.height_at(p.x, p.z) > home.floor_y - 0.05
		pierced += int(high)
	if homes.list.size() < 130:
		_fail("%d maisons seulement" % homes.list.size())
	if shut > 0:
		_fail("%d maison(s) à la porte bouchée" % shut)
	if pierced > 0:
		_fail("%d maison(s) au plancher percé ou trop haut" % pierced)
	for plant: Dictionary in d.bushes + d.grass:
		var flat := Vector2(plant.pos.x, plant.pos.z)
		if d.villages.any(func(v: Dictionary) -> bool: return GroundStyle.paved(v, flat)) \
				or d.road_dist[d.index_at(flat.x, flat.y)] < 3.3:
			_fail("plante où se cacher sur les pavés ou la route en %s" % flat)
			break
	if d.bushes.size() < 800:
		_fail("%d buissons seulement" % d.bushes.size())


func _distance_to_line(line: PackedVector3Array, p: Vector3) -> float:
	var best := INF
	var q := Vector2(p.x, p.z)
	for m in line.size() - 1:
		var near := Geometry2D.get_closest_point_to_segment(q,
				Vector2(line[m].x, line[m].z), Vector2(line[m + 1].x, line[m + 1].z))
		best = minf(best, near.distance_to(q))
	return best


func _check_villages(d: IslandData, next: PackedInt32Array) -> void:
	var found := {1: 0, 2: 0, 3: 0}
	var lo := {1: INF, 2: INF, 3: INF}
	var hi := {1: -INF, 2: -INF, 3: -INF}
	var radius_sum := {1: 0.0, 2: 0.0, 3: 0.0}
	for k in d.villages.size():
		var v: Dictionary = d.villages[k]
		var pos: Vector2 = v.pos
		var i := d.index_at(pos.x, pos.y)
		found[v.tier] += 1
		lo[v.tier] = minf(lo[v.tier], d.inland[i])
		hi[v.tier] = maxf(hi[v.tier], d.inland[i])
		radius_sum[v.tier] += pos.length()
		if d.height_at(pos.x, pos.y) <= 0.0 or d.river_dist[i] <= 0.0:
			_fail("village %d (niveau %d) dans l'eau" % [k, v.tier])
		if not _reaches_gate(d, next, i):
			_fail("village %d (niveau %d) non relié à pied au château" % [k, v.tier])
	for b in d.buildings:
		if b.kind.begins_with("castle"):
			continue
		var foot: Vector3 = b.pos
		var deck: Dictionary = CoastCatalog.DECKS.get(b.kind, {})
		if deck.has("level"): # un ponton se tient dans l'eau : son pied est au sec, relié à l'île, et son bout au large
			var turn := Basis(Vector3.UP, b.rot)
			foot += turn * Vector3(deck.walk[0].x, 0, deck.walk[0].y)
			var tip: Vector3 = b.pos + turn * Vector3(deck.walk[-1].x, 0, deck.walk[-1].y)
			if d.height_at(tip.x, tip.z) >= 0.0 or not _reaches_gate(d, next, d.index_at(foot.x, foot.z)):
				_fail("ponton %s hors de l'eau, ou coupé de l'île, en (%.0f, %.0f)" % [b.kind, b.pos.x, b.pos.z])
		if b.kind == BridgeCatalog.SOLID: # un pilier de pont se tient au-dessus de la rivière : il est au bord d'un tablier
			if not d.bridges.any(func(bridge: Dictionary) -> bool: return _on_bridge(bridge, b)):
				_fail("pilier sans pont en (%.0f, %.0f)" % [b.pos.x, b.pos.z])
			continue
		var i := d.index_at(foot.x, foot.z)
		if d.height_at(foot.x, foot.z) <= 0.0 or d.river_dist[i] <= 0.0:
			_fail("bâtiment %s dans l'eau en (%.0f, %.0f)" % [b.kind, b.pos.x, b.pos.z])
	if found != VILLAGES:
		_fail("villages par niveau %s au lieu de %s" % [found, VILLAGES])
		return
	for kind: String in CoastCatalog.VILLAGES:
		var count := d.villages.filter(func(v: Dictionary) -> bool: return v.get("coast", "") == kind).size()
		if count != 1:
			_fail("%d village côtier « %s » au lieu d'un" % [count, kind])
	for tier: int in [1, 2]:
		if hi[tier] >= lo[tier + 1]:
			_fail("un village de niveau %d est aussi loin du rivage qu'un de niveau %d" % [
					tier, tier + 1])
		if radius_sum[tier] / found[tier] <= radius_sum[tier + 1] / found[tier + 1]:
			_fail("les villages de niveau %d ne sont pas plus près du centre que ceux de niveau %d" % [
					tier + 1, tier])
