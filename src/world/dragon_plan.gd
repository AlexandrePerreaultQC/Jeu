extends RefCounted
## La montagne du Dragon de brume : un plateau au plus haut de l'île, des falaises tout autour
## et un seul sentier, une corniche qui s'enroule autour du piton, le vide d'un côté, verglacée
## par plaques, fermée en bas par la porte de l'énigme. Bâtie après le reste de l'île, sans
## tirage : rien d'autre n'est déplacé. Aucun nœud de scène.
##
## d.dragon : {kind (lequel dort ici, clé de KINDS), pos (milieu du plateau), y, turn0, hand (sens où tourne la corniche), foot
## (longueur du sentier, m), depth et turns (par mètre de sentier : descente sous le plateau,
## angle parcouru), court (milieu de la placette) et court_y, gate, statues, stele, ice:
## [{pos, radius, dir}], rocks, egg}. Tout se lit par les fonctions d'ici : le sentier se
## repère par « s », les mètres parcourus depuis le plateau, et « across », l'écart au milieu
## (positif : vers le vide).

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")
const LairCatalog := preload("res://src/world/lair_catalog.gd")
const LairPlan := preload("res://src/world/lair_plan.gd")
const Versions := preload("res://src/world/boss_versions.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const HALF := IslandData.HALF
const COURT := 14.0      ## rayon de la placette des statues, au pied du sentier
const COURT_RELIEF := 6.0 ## elle n'est perchée nulle part de plus que cela (m)
const COURT_BLEND := 12.0 ## largeur de son raccord au terrain
const HOME_GAP := 24.0   ## le sentier passe au moins à cette distance d'un bâtiment (m)
const TRIES := 400       ## sommets essayés, du plus haut au plus bas
const SPACING := 24.0    ## écart entre deux sommets essayés
const HIGH := 0.45       ## on ne cherche qu'au-dessus de cette part du plus haut relief
const BUILDS := 40       ## montagnes bâties puis défaites, au plus, avant de renoncer (rarement plus de quelques-unes)
const PER_SUMMIT := 2    ## corniches essayées par sommet, de la plus courte à la plus longue
const GATE_DEPTH := 7.0  ## épaisseur de la bande fermée par la porte
const GATE_BACK := 1.0   ## elle finit à cette distance du pied du sentier
const TURN_MAX := 5.3    ## la corniche fait moins d'un tour (radians)
const MOVED := 0.5       ## le sol a bougé d'autant : la végétation n'y reste pas
const START_SLACK := 0.18 ## le départ de la corniche déborde d'autant (radians) : plus d'une case, sinon une encoche coupe l'arrivée au sommet
const SPARE_DEFAULT := 10.0 ## taille prêtée à un bâtiment qui n'en dit rien (m)
const SPARE_MARGIN := 8.0 ## autour d'un bâtiment, porte comprise, le sol ne bouge pas
const SPARE_ROAD := 4.0   ## ni à cette distance d'une route
const SPARE_MOVED := 0.05
const TOP_RIM := 8.0     ## le haut de la falaise : à moins de cela du plateau (deux cases)
const TOP_DROP := 4.0    ## et moins que cela sous lui
const ON_PATH := 3.0     ## à moins de cela au-dessus ou au-dessous du sentier, on y est


## walk : IslandData.walk_field() de l'île telle qu'elle est, avant la montagne (le pied du
## sentier doit s'y rejoindre). Rend les chemins refaits si le relief a changé : [walk_obstacles(),
## walk_field()], sinon [].
static func place(d: IslandData, walk: PackedInt32Array) -> Array:
	var top := 0.0
	for h in d.heights:
		top = maxf(top, h)
	var y := top + Catalog.SUMMIT_RISE
	var built := 0
	var homes_near := _homes_by_cell(d)
	for spot in _summits(d, top):
		var ways: Array[Dictionary] = []
		for k in Catalog.DIRECTIONS * 2:
			@warning_ignore("integer_division")
			var way := _trace(d, spot, (k / 2) * TAU / Catalog.DIRECTIONS, 1.0 if k % 2 == 0 else -1.0, y, walk, homes_near)
			if not way.is_empty():
				ways.append(way)
		ways.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.foot < b.foot)
		# On bâtit, puis on vérifie que rien de bâti n'a bougé et qu'on vient bien à pied
		# jusqu'au pied du sentier (au-delà, la corniche est praticable par construction) ;
		# sinon on défait et on essaie la corniche suivante.
		for best: Dictionary in ways.slice(0, PER_SUMMIT):
			var before := [d.heights.duplicate(), d.blocked.duplicate(), d.trees, d.bushes, d.grass]
			_shape(d, best)
			built += 1
			var obstacles := []
			if _spares(d, before[0]):
				_clear(d, best, before[0])
				obstacles = d.walk_obstacles()
			if not obstacles.is_empty() and _reached(d, best, obstacles):
				# Meublée, porte close : le sommet ne doit se rejoindre par aucun autre côté.
				var homes := d.buildings.size()
				best["kind"] = Versions.pick(d.seed_value, "dragon", Catalog.KINDS)
				d.dragon = best
				_furnish(d, best)
				var after := d.walk_field(obstacles) # la porte ne change ni les pentes ni les troncs
				if after[d.index_at(best.pos.x, best.pos.y)] < 0:
					return [obstacles, after]
				d.dragon = {}
				d.buildings.resize(homes)
			d.heights = before[0]
			d.blocked = before[1]
			d.trees = before[2]
			d.bushes = before[3]
			d.grass = before[4]
			if built >= BUILDS:
				return []
	return []


## Vient-on à pied jusqu'au pied du sentier et sur la placette ?
static func _reached(d: IslandData, dragon: Dictionary, ways: Array) -> bool:
	var low := point(dragon, float(dragon.foot) - 2.0, 0.0)
	var goals: Array[int] = [d.index_at(low.x, low.y)]
	var court := d.index_at(dragon.court.x, dragon.court.y)
	if not court in goals:
		goals.append(court)
	var walk := d.walk_field(ways, goals)
	return goals.all(func(c: int) -> bool: return walk[c] >= 0)


## Le relief n'a bougé ni sous un bâtiment ou devant sa porte, ni sur une route.
static func _spares(d: IslandData, old: PackedFloat32Array) -> bool:
	for b: Dictionary in d.buildings:
		var size: Vector3 = b.get("size", Vector3.ONE * SPARE_DEFAULT)
		var reach := maxf(size.x, size.z) * 0.75 + SPARE_MARGIN
		@warning_ignore("integer_division")
		for iz in range(d.index_at(0, b.pos.z - reach) / N, d.index_at(0, b.pos.z + reach) / N + 1):
			for ix in range(d.index_at(b.pos.x - reach, 0) % N, d.index_at(b.pos.x + reach, 0) % N + 1):
				if absf(d.heights[iz * N + ix] - old[iz * N + ix]) > SPARE_MOVED:
					return false
	for i in old.size():
		if d.road_dist[i] < SPARE_ROAD and absf(d.heights[i] - old[i]) > SPARE_MOVED:
			return false
	return true


## Les places les plus hautes où tient le plateau, à l'écart des villages, routes et repaires.
static func _summits(d: IslandData, top: float) -> Array[Vector2]:
	var cells: Array = []
	for iz in range(8, N - 8, 3):
		for ix in range(8, N - 8, 3):
			if d.heights[iz * N + ix] > top * HIGH:
				cells.append([d.heights[iz * N + ix], iz * N + ix])
	cells.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var out: Array[Vector2] = []
	var tried: Array[Vector2] = []
	for cell: Array in cells:
		var p := d.cell_pos(cell[1])
		if tried.any(func(q: Vector2) -> bool: return q.distance_to(p) < SPACING):
			continue
		tried.append(p)
		if LairPlan.fits(d, p, Catalog.PLATEAU + Catalog.MOAT / Catalog.CLIFF, [0.0, 2.0],
				LairCatalog.GAP):
			out.append(p)
		if tried.size() >= TRIES:
			break
	return out


## Rayon du milieu de la corniche quand elle est descendue de « depth » sous le plateau.
static func _radius(depth: float) -> float:
	return Catalog.PLATEAU + depth / Catalog.CLIFF + Catalog.RAMP_HALF


static func _on_landing(s: float) -> bool:
	return s > 20.0 and fposmod(s, Catalog.LANDING_EVERY) > Catalog.LANDING_EVERY - Catalog.LANDING_LENGTH


## La corniche qui partirait à cet angle et tournerait dans ce sens ; {} si elle ne rejoint pas
## à temps un sol où l'on vient à pied (plus haut, elle traverse les crêtes en tranchée), ou
## si elle croise une route, une rivière ou un bâtiment.
static func _trace(d: IslandData, at: Vector2, turn0: float, hand: float, y: float,
		walk: PackedInt32Array, homes_near: Dictionary) -> Dictionary:
	var depth := PackedFloat32Array()
	var turns := PackedFloat32Array()
	var z := 0.0
	var a := 0.0
	var foot := -1
	for s in int(Catalog.RAMP_MAX) + 1:
		depth.append(z)
		turns.append(a)
		var rc := _radius(z)
		var out := Vector2.from_angle(turn0 + hand * a)
		var p := at + out * rc
		var ground := INF
		for side: float in [-1.0, 0.0, 1.0]:
			var q := p + out * side * Catalog.RAMP_HALF
			ground = minf(ground, d.height_at(q.x, q.y))
		if ground < 2.0 or a > TURN_MAX:
			return {}
		if s % 8 == 0 and not _free(d, p, homes_near):
			return {}
		var court := p + Vector2.from_angle(turn0 + hand * (a + PI * 0.5)) * Catalog.STATUE_BACK
		if s > 20 and y - z <= ground and walk[d.index_at(p.x, p.y)] >= 0 \
				and walk[d.index_at(court.x, court.y)] >= 0:
			foot = s
			break
		if not _on_landing(s):
			z += Catalog.RAMP_SLOPE
		a += 1.0 / rc
	if foot < Catalog.RAMP_MIN:
		return {}
	depth.append(z) # un point de plus : on lit entre deux
	turns.append(a)
	var dragon := {"pos": at, "y": y, "turn0": turn0, "hand": hand, "foot": float(foot),
			"depth": depth, "turns": turns}
	# La placette des statues : à l'écart de tout, ni perchée ni au fond d'un trou (le flanc
	# du piton peut la dominer d'un côté).
	dragon.court = point(dragon, foot + Catalog.STATUE_BACK, 0.0)
	dragon.court_y = ramp_y(dragon, foot)
	if not _free(d, dragon.court, homes_near):
		return {}
	for k in 8:
		var q: Vector2 = dragon.court + Vector2.from_angle(k * TAU / 8.0) * COURT
		if d.height_at(q.x, q.y) < float(dragon.court_y) - COURT_RELIEF:
			return {}
	return dragon


## Ni route, ni rivière, ni bâtiment ici.
static func _free(d: IslandData, p: Vector2, homes_near: Dictionary) -> bool:
	var i := d.index_at(p.x, p.y)
	if d.road_dist[i] < 10.0 or d.river_dist[i] < 10.0:
		return false
	for at: Vector2 in homes_near.get(Vector2i((p / HOME_GAP).floor()), []):
		if at.distance_squared_to(p) < HOME_GAP * HOME_GAP:
			return false
	return true


## Case de HOME_GAP mètres -> les bâtiments de cette case et des huit voisines.
static func _homes_by_cell(d: IslandData) -> Dictionary:
	var out := {}
	for b: Dictionary in d.buildings:
		var at := Vector2(b.pos.x, b.pos.z)
		var cell := Vector2i((at / HOME_GAP).floor())
		for dz in range(-1, 2):
			for dx in range(-1, 2):
				out.get_or_add(cell + Vector2i(dx, dz), []).append(at)
	return out


## Altitude du sentier à « s » mètres du plateau.
static func ramp_y(dragon: Dictionary, s: float) -> float:
	return float(dragon.y) - _read(dragon.depth, clampf(s, 0.0, dragon.foot))


static func _read(table: PackedFloat32Array, s: float) -> float:
	var k := clampf(s, 0.0, table.size() - 1.001)
	return lerpf(table[int(k)], table[int(k) + 1], k - int(k))


## Vers où descend le sentier à cet endroit.
static func downhill(dragon: Dictionary, s: float) -> Vector2:
	var a := float(dragon.turn0) + float(dragon.hand) * _read(dragon.turns, clampf(s, 0.0, dragon.foot))
	return Vector2.from_angle(a + float(dragon.hand) * PI * 0.5)


## Point du monde à « s » mètres du plateau le long du sentier, « across » vers le vide. Passé
## le pied, on continue tout droit.
static func point(dragon: Dictionary, s: float, across: float) -> Vector2:
	var on := clampf(s, 0.0, dragon.foot)
	var a := float(dragon.turn0) + float(dragon.hand) * _read(dragon.turns, on)
	var out := Vector2.from_angle(a)
	return (dragon.pos as Vector2) + out * (_radius(_read(dragon.depth, on)) + across) \
			+ downhill(dragon, on) * (s - on)


## Où est ce point par rapport au sentier : (s, across). s = -1 hors de l'angle qu'il parcourt.
static func locate(dragon: Dictionary, p: Vector2) -> Vector2:
	var to: Vector2 = p - (dragon.pos as Vector2)
	var turns: PackedFloat32Array = dragon.turns
	var foot := int(dragon.foot)
	var phi := fposmod(float(dragon.hand) * (to.angle() - float(dragon.turn0)), TAU)
	if phi > TAU - START_SLACK:
		phi = 0.0
	if phi > turns[foot]:
		return Vector2(-1.0, 0.0)
	var low := 0
	var high := foot
	while high - low > 1:
		@warning_ignore("integer_division")
		var mid := (low + high) / 2
		if turns[mid] <= phi:
			low = mid
		else:
			high = mid
	var s := low + (phi - turns[low]) / maxf(turns[high] - turns[low], 0.000001)
	return Vector2(s, to.length() - _radius(_read(dragon.depth, s)))


static func _shape(d: IslandData, dragon: Dictionary) -> void:
	var at: Vector2 = dragon.pos
	var y: float = dragon.y
	var foot: float = dragon.foot
	var court: Vector2 = dragon.court
	var court_y: float = dragon.court_y
	var noise := FastNoiseLite.new()
	noise.seed = hash([d.seed_value, "dragon"]) & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 1.0 / 30.0
	var moat := Catalog.PLATEAU + Catalog.MOAT / Catalog.CLIFF
	var reach := maxf(_radius(_read(dragon.depth, foot)) + Catalog.RAMP_HALF + Catalog.STATUE_BACK + COURT + COURT_BLEND,
			moat + Catalog.BLEND) + CELL
	for iz in range(maxi(ceili((at.y - reach + HALF) / CELL), 0), mini(floori((at.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((at.x - reach + HALF) / CELL), 0), mini(floori((at.x + reach + HALF) / CELL), N - 1) + 1):
			var i := iz * N + ix
			var p := Vector2(ix * CELL - HALF, iz * CELL - HALF)
			var r := p.distance_to(at)
			var ground := d.heights[i]
			var h := ground
			var solid := false
			var rough := Catalog.RUGGED * noise.get_noise_2dv(p) * clampf((r - Catalog.PLATEAU) / 12.0, 0.0, 1.0)
			if r <= Catalog.PLATEAU + CELL * 0.5:
				h = y
			else:
				# Le piton : une falaise de MOAT mètres au moins, puis le raccord au pied.
				var cliff := y - (r + rough - Catalog.PLATEAU) * Catalog.CLIFF
				if cliff >= ground or r <= moat:
					h = minf(maxf(cliff, minf(ground, y - Catalog.MOAT)), y)
					solid = true
				elif r <= moat + Catalog.BLEND:
					h = lerpf(minf(ground, y - Catalog.MOAT), ground, smoothstep(moat, moat + Catalog.BLEND, r))
			# La corniche : plate en travers, la falaise au-dessus, le vide en dessous.
			var on_path := false
			var where := locate(dragon, p)
			if where.x >= 0.0:
				var path := y - _read(dragon.depth, where.x)
				if absf(where.y) <= Catalog.RAMP_HALF:
					h = path
					solid = false
					on_path = true
				elif where.y < 0.0:
					h = maxf(h, path)
				else:
					var drop := path - (where.y - Catalog.RAMP_HALF + rough) * Catalog.CLIFF
					solid = drop > ground + 1.0
					h = maxf(ground, minf(drop, path))
					# En tranchée, une case de plus : sinon la pente de la berge pince le sentier.
					if where.y <= Catalog.RAMP_HALF + CELL:
						h = minf(h, path)
			# La placette des statues, de plain-pied avec le bas du sentier.
			var near := p.distance_to(court)
			if near < COURT + COURT_BLEND and not on_path:
				h = lerpf(court_y, h, smoothstep(COURT, COURT + COURT_BLEND, near))
				if near < COURT + 2.0:
					solid = false
			d.heights[i] = h
			if solid and absf(h - ground) > 1.0:
				d.blocked[i] = 1


## Retire la végétation là où le sol a bougé (le reste est reposé sur le relief définitif à la
## fin de la génération). old : les hauteurs d'avant.
static func _clear(d: IslandData, dragon: Dictionary, old: PackedFloat32Array) -> void:
	var court: Vector2 = dragon.court
	var keep := func(item: Dictionary) -> bool:
		var i := d.index_at(item.pos.x, item.pos.z)
		var p := Vector2(item.pos.x, item.pos.z)
		var where := locate(dragon, p)
		return absf(d.heights[i] - old[i]) < MOVED and p.distance_to(court) > COURT + 2.0 \
				and not (where.x >= 0.0 and absf(where.y) < Catalog.RAMP_HALF + 2.0)
	d.trees = d.trees.filter(keep)
	d.bushes = d.bushes.filter(keep)
	d.grass = d.grass.filter(keep)


## La porte, les statues, la stèle, le verglas et les rochers du plateau.
static func _furnish(d: IslandData, dragon: Dictionary) -> void:
	var foot: float = dragon.foot
	dragon.gate = point(dragon, foot - GATE_BACK - GATE_DEPTH * 0.5, 0.0)
	dragon.egg = Vector3(dragon.pos.x, dragon.y, dragon.pos.y)
	# La porte : une bande de cases pleines en travers du sentier, que l'énigme ouvre
	# (SimGround.dragon_open). Ni butin, ni bête, ni bot au-delà avant cela.
	var reach := GATE_DEPTH + Catalog.RAMP_HALF + CELL
	@warning_ignore("integer_division")
	for iz in range(d.index_at(0, dragon.gate.y - reach) / N, d.index_at(0, dragon.gate.y + reach) / N + 1):
		for ix in range(d.index_at(dragon.gate.x - reach, 0) % N, d.index_at(dragon.gate.x + reach, 0) % N + 1):
			if in_gate(dragon, Vector2(ix * CELL - HALF, iz * CELL - HALF)):
				d.blocked[iz * N + ix] = 1
	# Les statues en ligne au fond de la placette, tournées vers la porte ; la stèle à côté d'elle.
	var statues: Array[Vector2] = []
	var count := Catalog.ECHOES.size()
	for k in count:
		statues.append(point(dragon, foot + Catalog.STATUE_BACK + Catalog.STATUE_DEEP,
				(k - (count - 1) * 0.5) * Catalog.STATUE_SIDE))
	dragon.statues = statues
	dragon.stele = point(dragon, foot + float(Catalog.STELE[0]), Catalog.STELE[1])
	var ice: Array[Dictionary] = []
	for patch: Array in Catalog.ICE:
		var s: float = float(patch[0]) * foot
		ice.append({"pos": point(dragon, s, patch[1]), "radius": float(patch[2]), "dir": downhill(dragon, s)})
	dragon.ice = ice
	var rocks: Array[Vector2] = []
	for k in Catalog.ROCKS:
		# Aucun devant l'arrivée du sentier.
		var a: float = float(dragon.turn0) + (k + 0.5) * TAU / Catalog.ROCKS
		var p: Vector2 = dragon.pos + Vector2.from_angle(a) * Catalog.ROCK_RING
		rocks.append(p)
		# Un vrai rocher du décor : il arrête les regards, les flèches et le souffle. Sans hasard :
		# la montagne se pose après le tirage du reste de l'île.
		d.buildings.append({"kind": "boulder", "rot": k * 2.4, "size": Catalog.ROCK_SIZE, "tint": fposmod(k * 0.37, 1.0),
				"lair": true, "pos": Vector3(p.x, float(dragon.y), p.y)})
	dragon.rocks = rocks


## Dans la bande que ferme la porte ?
static func in_gate(dragon: Dictionary, p: Vector2) -> bool:
	if dragon.is_empty():
		return false
	var where := locate(dragon, p)
	var back: float = float(dragon.foot) - where.x
	return where.x >= 0.0 and back > GATE_BACK and back <= GATE_BACK + GATE_DEPTH \
			and absf(where.y) <= Catalog.RAMP_HALF + 0.5


## Sur le plateau du sommet ?
static func on_plateau(dragon: Dictionary, p: Vector3) -> bool:
	return not dragon.is_empty() and Vector2(p.x, p.z).distance_to(dragon.pos) < Catalog.PLATEAU + 2.0 \
			and p.y > float(dragon.y) - TOP_DROP


## Au sommet, rebord compris ? Plus large que le plateau : on n'y arrive que de la corniche
## ou du plateau, et qui en frôle le bord y revient.
static func at_top(dragon: Dictionary, p: Vector3) -> bool:
	return not dragon.is_empty() and Vector2(p.x, p.z).distance_to(dragon.pos) < Catalog.PLATEAU + TOP_RIM \
			and p.y > float(dragon.y) - TOP_DROP


## Au-delà de la porte : sur la corniche ou sur le sommet.
static func beyond_gate(dragon: Dictionary, p: Vector3) -> bool:
	if dragon.is_empty():
		return false
	if on_plateau(dragon, p):
		return true
	var where := locate(dragon, Vector2(p.x, p.z))
	return where.x >= 0.0 and where.x < float(dragon.foot) - GATE_BACK - GATE_DEPTH * 0.5 \
			and absf(where.y) <= Catalog.RAMP_HALF + 1.0 \
			and absf(p.y - ramp_y(dragon, where.x)) < ON_PATH + absf(where.y)


## Cette vitesse à plat, sans sa part qui remonte le verglas où l'on se tient debout.
static func no_climb(d: IslandData, p: Vector3, pace: Vector2) -> Vector2:
	var push := slide(d, p, false)
	if push == Vector3.ZERO:
		return pace
	var down := Vector2(push.x, push.z).normalized()
	return pace - down * minf(pace.dot(down), 0.0)


## La poussée du verglas sur qui se tient debout : vers le bas du sentier. ZERO ailleurs.
static func slide(d: IslandData, p: Vector3, crouched: bool) -> Vector3:
	if crouched or d.dragon.is_empty():
		return Vector3.ZERO
	for patch: Dictionary in d.dragon.ice:
		if Vector2(p.x, p.z).distance_squared_to(patch.pos) < pow(patch.radius, 2.0) \
				and absf(p.y - d.height_at(p.x, p.z)) < Catalog.SLIDE_HEIGHT:
			var dir: Vector2 = patch.dir
			return Vector3(dir.x, 0.0, dir.y) * Catalog.SLIDE_SPEED
	return Vector3.ZERO
