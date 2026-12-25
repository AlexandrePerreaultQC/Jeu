extends RefCounted
## La montagne d'une caverne (« massif » de lair_catalog.gd et de cave_catalog.gd) : le relief relevé autour d'une
## salle au sol plat, une gorge jusqu'à l'entrée, et la roche de la voûte pour la simulation.
## Le terrain ne permet pas de surplomb : la voûte est à part (cave_mesh.gd la dessine), et
## une falaise tout autour empêche de monter dessus. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const HALF := IslandData.HALF

const RAY_STEP := 0.8
const WAY_GAP := 8.0      ## route ou rivière : à cette distance au moins du pied
const SURROUND := 120.0   ## à cette distance, un terrain haut vaut mieux (flanc d'un massif)
const DIRECTIONS := 24    ## orientations essayées pour l'entrée
const UNDER_FADE := 6.0   ## m sur lesquels la pénombre s'installe à l'entrée
const TOP_RIM := 5.0      ## le sommet dépasse la voûte d'autant et s'enfonce dans la paroi
const TOP_RISE := 6.0     ## la pointe est à cette hauteur au moins au-dessus de la paroi
const RAIN_REACH := 120.0


## Ni route ni rivière sous la montagne.
static func clear_of_ways(d: IslandData, p: Vector2, massif: Dictionary) -> bool:
	var reach: float = massif.foot + WAY_GAP
	var step := CELL * 2.0
	var count := ceili(reach / step)
	for iz in range(-count, count + 1):
		for ix in range(-count, count + 1):
			var q := p + Vector2(ix, iz) * step
			if q.distance_to(p) > reach:
				continue
			var i := d.index_at(q.x, q.y)
			if d.road_dist[i] < WAY_GAP or d.river_dist[i] < WAY_GAP:
				return false
	return true


## {pos, y (sol de la salle), turn (vers l'entrée), relief, score} ; {} si la mer est là.
static func survey(d: IslandData, p: Vector2, massif: Dictionary, walk: PackedInt32Array) -> Dictionary:
	if walk[d.index_at(p.x, p.y)] < 0:
		return {}
	var sum := 0.0
	var count := 0
	var low := INF
	var high := -INF
	for ring: float in [0.0, 0.2, 0.35, 0.5, 0.75, 1.0]:
		for s in 16:
			var q := p + Vector2.from_angle(s * TAU / 16.0) * float(massif.foot) * ring
			var h := d.height_at(q.x, q.y)
			low = minf(low, h)
			high = maxf(high, h)
			if ring <= 0.35:
				sum += h
				count += 1
	if low < 2.0:
		return {}
	var y := sum / count
	var around := 0.0
	for s in 16:
		var q := p + Vector2.from_angle(s * TAU / 16.0) * SURROUND
		around += d.height_at(q.x, q.y) / 16.0
	# L'entrée du côté où le terrain naturel est au plus près du sol de la salle.
	var turn := 0.0
	var worst := INF
	for k in DIRECTIONS:
		var dir := Vector2.from_angle(k * TAU / DIRECTIONS)
		var gap := 0.0
		for r in range(36, int(massif.foot + massif.approach) + 12, 6):
			var q := p + dir * float(r)
			var h := d.height_at(q.x, q.y)
			gap = maxf(gap, absf(h - y) + (100.0 if h < 1.5 else 0.0))
		var door := p + dir * (float(massif.foot + massif.approach) + 6.0)
		if walk[d.index_at(door.x, door.y)] < 0:
			continue
		if gap < worst:
			worst = gap
			turn = k * TAU / DIRECTIONS
	if worst == INF:
		return {}
	var score := (high - low) + worst - 0.6 * clampf(around - y, -10.0, 40.0)
	return {"pos": p, "y": y, "turn": turn, "relief": high - low, "score": score}


## Comme survey(), pour une grotte creusée dans le relief tel qu'il est : le sol de la salle est
## au niveau du terrain devant l'entrée (ou à mi-hauteur des deux), la montagne peut s'élever
## derrière. {} si rien ne convient.
static func survey_flank(d: IslandData, p: Vector2, massif: Dictionary, walk: PackedInt32Array) -> Dictionary:
	var ground := PackedFloat32Array()
	for ring: float in [0.0, 0.3, 0.6, 0.9]:
		for s in 12:
			var q := p + Vector2.from_angle(s * TAU / 12.0) * float(massif.foot) * ring
			ground.append(d.height_at(q.x, q.y))
	var low := INF
	var high := -INF
	var mean := 0.0
	for h in ground:
		low = minf(low, h)
		high = maxf(high, h)
		mean += h / ground.size()
	if low < 2.0:
		return {}
	var end: float = massif.foot + massif.approach
	var doors := PackedFloat32Array() # altitude devant chaque entrée possible, NAN sans accès
	for k in DIRECTIONS:
		var dir := Vector2.from_angle(k * TAU / DIRECTIONS)
		var ok := true
		for r: float in [end + 2.0, end + 8.0]:
			ok = ok and walk[d.index_at(p.x + dir.x * r, p.y + dir.y * r)] >= 0
		var q := p + dir * end
		doors.append(d.height_at(q.x, q.y) if ok else NAN)
	var best := {}
	@warning_ignore("integer_division")
	var half := DIRECTIONS / 2
	var through: bool = massif.get("through", false)
	for k in (half if through else DIRECTIONS):
		var y := doors[k]
		var other := doors[k + half] if through else y
		if is_nan(y) or is_nan(other):
			continue
		var gap := absf(y - other) * 0.5
		y = (y + other) * 0.5
		if y < 2.0 or gap > float(massif.max_gap) or low < y - float(massif.max_fill) \
				or high > y + float(massif.max_dig):
			continue
		var score := gap * 2.0 - 0.6 * clampf(mean - y, -10.0, 25.0)
		if best.is_empty() or score < best.score:
			best = {"pos": p, "y": y, "turn": k * TAU / DIRECTIONS, "score": score}
	return best


## Relève le terrain autour de la salle et repose la végétation.
static func raise(d: IslandData, rng: RandomNumberGenerator, massif: Dictionary, at: Vector2, y: float,
		turn: float) -> void:
	shape(d, rng, massif, at, y, turn)
	plant(d, rng, massif, at, Vector2.from_angle(turn))


## Le terrain seul, et ses cases pleines.
static func shape(d: IslandData, rng: RandomNumberGenerator, massif: Dictionary, at: Vector2, y: float,
		turn: float) -> void:
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi() & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 1.0 / 24.0
	var dir := Vector2.from_angle(turn)
	var foot: float = massif.foot
	var end: float = foot + massif.approach
	var reach := end + CELL * 2.0
	for iz in range(maxi(ceili((at.y - reach + HALF) / CELL), 0), mini(floori((at.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((at.x - reach + HALF) / CELL), 0), mini(floori((at.x + reach + HALF) / CELL), N - 1) + 1):
			var p := Vector2(ix * CELL - HALF, iz * CELL - HALF)
			var to := p - at
			var r := to.length()
			var i := iz * N + ix
			var ground := d.heights[i]
			var h := ground
			if r < foot:
				h = _profile(massif, noise, p, to, r, ground, y, dir)
			var along := _toward(massif, to.dot(dir))
			if along > 0.0 and along < end:
				var floor_y := lerpf(y, ground, smoothstep(foot, end, along))
				h = lerpf(floor_y, h, smoothstep(massif.half, massif.bank, absf(to.cross(dir))))
			if r <= float(massif.floor):
				h = y
			d.heights[i] = h
			# La paroi et la crête sont de la roche pleine : rien ni personne n'y est posé.
			if r > float(massif.floor) + 0.5 and r < float(massif.crest) \
					and (along < 0.0 or absf(to.cross(dir)) >= float(massif.bank)):
				d.blocked[i] = 1


## Va-t-on à pied du milieu de la salle jusqu'au terrain devant chaque entrée, sur le relief
## qui vient d'être posé ?
static func gorge_open(d: IslandData, massif: Dictionary, at: Vector2, turn: float) -> bool:
	var end: float = massif.foot + massif.approach
	for way: float in ([1.0, -1.0] if massif.get("through", false) else [1.0]):
		var dir := Vector2.from_angle(turn) * way
		var goals: Array[int] = []
		for r: float in [massif.mouth, end]:
			goals.append(d.index_at(at.x + dir.x * r, at.y + dir.y * r))
		var start := d.index_at(at.x, at.y)
		var seen := {start: true}
		var queue: Array[int] = [start]
		while not queue.is_empty():
			var c: int = queue.pop_back()
			for step: int in IslandData.STEPS:
				var n := c + step
				var to := d.cell_pos(n) - at
				if seen.has(n) or absf(to.cross(dir)) > float(massif.bank) or to.dot(dir) < -CELL \
						or to.dot(dir) > end + CELL * 2.0 or not _gentle(d, n):
					continue
				seen[n] = true
				queue.append(n)
		for goal in goals:
			if not seen.has(goal):
				return false
	return true


## Peut-on se tenir sur cette case ? Aucun des six triangles autour n'est trop raide (comme
## IslandData.walk_field).
static func _gentle(d: IslandData, n: int) -> bool:
	if d.blocked[n] != 0:
		return false
	var h := d.heights
	var limit := pow(IslandData.MAX_WALK_SLOPE * CELL, 2.0)
	for corner: Array in [[n, 1, N], [n - 1, 1, N], [n - N, 1, N], [n, -1, -N], [n + 1, -1, -N], [n + N, -1, -N]]:
		var a: int = corner[0]
		if pow(h[a + int(corner[1])] - h[a], 2.0) + pow(h[a + int(corner[2])] - h[a], 2.0) > limit:
			return false
	return true


static func _profile(massif: Dictionary, noise: FastNoiseLite, p: Vector2, to: Vector2, r: float,
		ground: float, y: float, dir: Vector2) -> float:
	# Plus haut au fond ; sur les flancs quand la grotte traverse.
	var behind := absf(to.normalized().cross(dir)) if massif.get("through", false) else -to.normalized().dot(dir)
	var back := maxf(0.0, behind) if r > 0.0 else 0.0
	var rough := 1.0 + float(massif.rugged) * clampf(noise.get_noise_2dv(p) * 2.0, -1.0, 1.0)
	var a := dir.angle_to(to)
	var spurs := 0.5 + 0.5 * sin(a * 5.0 + 2.0 * sin(a * 2.0))
	var crest: float = (float(massif.height) + float(massif.back) * back * spurs) * rough
	if massif.has("max_fill"): # creusée dans la pente : la paroi couvre toujours la voûte
		crest = maxf(crest, y + float(massif.height) * rough - ground)
	if r < float(massif.rim):
		return lerpf(y, ground + crest, smoothstep(massif.floor, massif.rim, r))
	if r < float(massif.crest):
		return ground + crest
	var talus: float = massif.talus
	if r < float(massif.cliff):
		return ground + lerpf(crest, talus, (r - float(massif.crest)) / (float(massif.cliff) - float(massif.crest)))
	return ground + talus * (1.0 - smoothstep(massif.cliff, massif.foot, r))


## La clairière de la gorge et de la salle, et la forêt et les rochers des versants.
static func plant(d: IslandData, rng: RandomNumberGenerator, massif: Dictionary, at: Vector2,
		dir: Vector2) -> void:
	var foot: float = massif.foot
	var end: float = foot + massif.approach
	var on_way := func(p: Vector2) -> bool:
		var along := _toward(massif, (p - at).dot(dir))
		return along > 0.0 and along < end + CELL and absf((p - at).cross(dir)) < float(massif.bank) + 2.0
	var lists: Array = [d.trees, d.bushes, d.grass]
	for k in lists.size():
		var kept: Array[Dictionary] = []
		for item: Dictionary in lists[k]:
			var p := Vector2(item.pos.x, item.pos.z)
			var r := p.distance_to(at)
			if r < float(massif.cliff) or on_way.call(p) or (k > 0 and r < foot):
				continue
			if r < end:
				item.pos.y = d.height_at(p.x, p.y) - (0.15 if k == 0 else 0.0)
			kept.append(item)
		match k:
			0: d.trees = kept
			1: d.bushes = kept
			2: d.grass = kept
	for pair: Array in [["pine", massif.trees, float(massif.cap) + 2.0], ["rock", massif.rocks, float(massif.crest)]]:
		for k in int(pair[1]):
			var p: Vector2 = at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(pair[2], foot)
			var turn := rng.randf() * TAU
			var size := rng.randf_range(0.75, 1.35)
			if on_way.call(p):
				continue
			d.trees.append({"kind": pair[0], "pos": Vector3(p.x, d.height_at(p.x, p.y) - 0.15, p.y),
					"rot": turn, "scale": size})


## Ce point tombe-t-il sur la paroi ou la crête d'une montagne (cases pleines posées par
## raise) ? Le serveur y refuse les humains venus d'à côté (match_sim.gd).
static func is_wall(d: IslandData, p: Vector3) -> bool:
	var i := d.index_at(p.x, p.z)
	if d.blocked[i] != 1:
		return false
	for lair: Dictionary in d.mountains:
		var r: float = d.cell_pos(i).distance_to(lair.pos)
		if r > float(lair.spec.massif.floor) + 0.5 and r < float(lair.spec.massif.crest):
			return true
	return false


## Versants à peindre en roche (le sol trop pentu l'est déjà partout).
static func is_rocky(massif: Dictionary, lair: Dictionary, p: Vector2, up: float) -> bool:
	var r := p.distance_to(lair.pos)
	if r < float(massif.cliff) and up < 0.93:
		return true
	var local := _facing_entry(massif, lair, Vector3(p.x, 0.0, p.y)) # le sol de la galerie, jusqu'au seuil
	return local.x > 0.0 and local.x < float(massif.mouth) + 3.0 and absf(local.y) < float(massif.bank)


## [dans le repère de la caverne] vers l'entrée et en travers.
static func _local(lair: Dictionary, p: Vector3) -> Vector2:
	var to := Vector2(p.x, p.z) - (lair.pos as Vector2)
	var dir := Vector2.from_angle(lair.rot)
	return Vector2(to.dot(dir), to.cross(dir))


## Distance vers l'entrée, la plus proche des deux quand la grotte traverse.
static func _toward(massif: Dictionary, along: float) -> float:
	return absf(along) if massif.get("through", false) else along


static func _facing_entry(massif: Dictionary, lair: Dictionary, p: Vector3) -> Vector2:
	var local := _local(lair, p)
	return Vector2(_toward(massif, local.x), local.y)


## Point du monde d'une place [vers l'entrée, en travers] de la salle.
static func point(lair: Dictionary, local: Vector2) -> Vector2:
	var dir := Vector2.from_angle(lair.rot)
	return (lair.pos as Vector2) + dir * local.x + dir.orthogonal() * local.y


## Direction vers chaque entrée.
static func entries(lair: Dictionary) -> Array[Vector2]:
	var dir := Vector2.from_angle(lair.rot)
	var out: Array[Vector2] = [dir]
	if lair.spec.massif.get("through", false):
		out.append(-dir)
	return out


## Note une montagne dans l'île, et les cases dont elle peint le sol.
static func register(d: IslandData, lair: Dictionary) -> void:
	d.mountains.append(lair)
	# Le sommet couvre la paroi la plus haute.
	var top: float = lair.spec.massif.peak
	for k in 36:
		var q: Vector2 = lair.pos + Vector2.from_angle(k * TAU / 36.0) * (float(lair.spec.massif.cap) + TOP_RIM)
		top = maxf(top, d.height_at(q.x, q.y) - float(lair.y) + TOP_RISE)
	lair.peak = top
	var reach: float = lair.spec.massif.cliff
	for iz in range(maxi(ceili((lair.pos.y - reach + HALF) / CELL), 0), mini(floori((lair.pos.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((lair.pos.x - reach + HALF) / CELL), 0), mini(floori((lair.pos.x + reach + HALF) / CELL), N - 1) + 1):
			d.rock_cells[iz * N + ix] = lair


## Dessous de la roche au-dessus de ce point, en mètres au-dessus du sol de la salle ;
## INF à ciel ouvert.
static func ceiling(massif: Dictionary, local: Vector2) -> float:
	var out := INF
	var r := local.length()
	if r < float(massif.cap):
		out = float(massif.ceiling) - float(massif.drop) * pow(r / float(massif.cap), 2.0)
	if local.x > float(massif.floor) and local.x < float(massif.mouth) and absf(local.y) < float(massif.bank):
		out = minf(out, massif.tunnel)
	return out


## Fraction du segment parcourue avant la roche d'une voûte ; 1 s'il n'en rencontre pas.
static func ray_hit(d: IslandData, a: Vector3, b: Vector3) -> float:
	for lair: Dictionary in d.mountains:
		var massif: Dictionary = lair.spec.massif
		var near := Geometry2D.get_closest_point_to_segment(lair.pos, Vector2(a.x, a.z), Vector2(b.x, b.z))
		if near.distance_to(lair.pos) > float(massif.mouth) + float(massif.bank):
			continue
		var steps := maxi(ceili(a.distance_to(b) / RAY_STEP), 1)
		for k in steps + 1:
			var p := a.lerp(b, float(k) / steps)
			var high: float = p.y - lair.y
			if high < float(lair.peak) and high >= ceiling(massif, _facing_entry(massif, lair, p)):
				return float(maxi(k - 1, 0)) / steps
	return 1.0


## 0 dehors, 1 au fond d'une caverne.
static func under_rock(d: IslandData, p: Vector3) -> float:
	for lair: Dictionary in d.mountains:
		var massif: Dictionary = lair.spec.massif
		var local := _facing_entry(massif, lair, p)
		var top := ceiling(massif, local)
		if top == INF or p.y - lair.y > top + 1.0:
			continue
		var side := absf(local.y) < float(massif.bank) and local.x > 0.0
		return clampf((float(massif.mouth) - local.x) / UNDER_FADE, 0.0, 1.0) if side else 1.0
	return 0.0


## Boîtes à l'abri de la pluie (voir shaders/rain.gdshader) des cavernes proches : la salle
## et la galerie.
static func shelters(d: IslandData, eye: Vector3) -> Array[Projection]:
	var out: Array[Projection] = []
	for lair: Dictionary in d.mountains:
		if Vector2(eye.x, eye.z).distance_to(lair.pos) > RAIN_REACH:
			continue
		var massif: Dictionary = lair.spec.massif
		var inward := Transform3D(Basis(Vector3.UP, -float(lair.rot)),
				Vector3(lair.pos.x, lair.y, lair.pos.y)).affine_inverse()
		var room := float(massif.cap)
		var gallery := (float(massif.mouth) - float(massif.floor)) * 0.5
		var boxes: Array = [[0.0, Vector3(room, lair.peak, room)]]
		for way: float in ([1.0, -1.0] if massif.get("through", false) else [1.0]):
			boxes.append([way * (float(massif.floor) + gallery), Vector3(gallery, massif.height, massif.bank)])
		for box: Array in boxes:
			out.append(Projection(Transform3D(Basis.from_scale(Vector3.ONE / (box[1] as Vector3)), Vector3.ZERO)
					* Transform3D(Basis.IDENTITY, Vector3(-float(box[0]), 0, 0)) * inward))
	return out
