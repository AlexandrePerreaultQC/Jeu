extends RefCounted
## La montagne du dragon : un plateau au plus haut de l'île, des falaises tout autour et un seul
## sentier, une corniche balayée par le vent (dragon_wind.gd) qui s'enroule autour du piton, fermée en
## bas par la porte de l'énigme. Chaque dragon a la sienne, tirée de son modèle (dragon_layouts.gd) : elle se
## pose telle quelle, à un quart de tour près, là où le relief de l'île lui ressemble le plus, après
## tout le reste et sans tirage : rien d'autre n'est déplacé. Aucun nœud de scène.
## Réglages : dragon_catalog.gd ; sol exact : peak_ground.gd ; dessin : view/dragon_site_view.gd.
##
## d.dragon : {kind (lequel dort ici, clé de KINDS), layout (sa montagne, clé de PEAKS), quarter (quarts
## de tour), pos (milieu du plateau), y, turn0, hand (sens où tourne la corniche), foot (longueur du
## sentier, m), depth et turns (par mètre de sentier : descente sous le plateau, angle parcouru),
## court (milieu de la placette) et court_y, gate, statues, stele, rocks, rock_reach (jusqu'où va chacun
## depuis son milieu, m) et rock_closed (derrière lui, une pierre du bord ferme le passage), egg, gusts (ce qui
## change d'une île à l'autre dans la durée des rafales, 0 à 1)}.
## Tout se lit par les fonctions d'ici : le sentier se repère par « s », les mètres parcourus depuis le
## plateau, et « across », l'écart au milieu (positif : vers le vide).

const IslandData := preload("res://src/world/island_data.gd")
const Catalog := preload("res://src/world/dragon_catalog.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")
const PeakGround := preload("res://src/world/peak_ground.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const Versions := preload("res://src/world/boss_versions.gd")

const CELL := IslandData.CELL
const N := IslandData.N
const HALF := IslandData.HALF
const COURT := 14.0      ## rayon de la placette des statues, au pied du sentier
const GATE_DEPTH := 7.0  ## épaisseur de la bande fermée par la porte
const GATE_BACK := 1.0   ## elle finit à cette distance du pied du sentier
const START_SLACK := 0.18 ## le départ de la corniche déborde d'autant (radians) : plus d'une case, sinon une encoche coupe l'arrivée au sommet
const TOP_RIM := 13.0    ## le haut de la falaise, sa couronne comprise : à moins de cela du plateau
const TOP_DROP := 4.0    ## et moins que cela sous lui
const BEHIND := 1.6      ## m qu'il faut derrière un rocher pour y passer ou s'y cacher
const ON_PATH := 3.0     ## à moins de cela au-dessus ou au-dessous du sentier, on y est
const REACH := 54        ## la montagne et son raccord tiennent dans ce rayon (cases)
const GUST_STEP := 0.131 ## d'une île à la suivante, la suite des rafales change
const SPREAD := 37       ## les points d'une forme se lisent en sautant d'autant : ce qui gêne se trouve tout de suite


## Rend les chemins refaits si le relief a changé : [walk_obstacles(), walk_field()], sinon [].
static func place(d: IslandData) -> Array:
	var kind := Versions.pick(d.seed_value, "dragon", Catalog.KINDS)
	var layout: String = Layouts.PEAKS.keys().filter(func(name: String) -> bool: return Layouts.PEAKS[name].kind == kind)[0]
	var kept := _kept(d)
	var tried: Array[Vector2] = []
	for site in _sites(d, kept):
		if tried.any(func(p: Vector2) -> bool: return p.distance_to(site.pos) < float(Catalog.SITE.apart)):
			continue
		tried.append(site.pos)
		# On bâtit, puis on vérifie qu'on vient bien à pied jusqu'au pied du sentier (au-delà, la
		# corniche est praticable par construction), et que le sommet, porte close, ne se rejoint par
		# aucun autre côté ; sinon on défait et on essaie la place suivante.
		var before := [d.heights.duplicate(), d.blocked.duplicate(), d.trees, d.bushes, d.grass, d.buildings.size()]
		d.dragon = _site(site, kind, layout, fposmod(d.seed_value * GUST_STEP, 1.0))
		_shape(d, kept)
		_furnish(d)
		_clear(d)
		var ways := d.walk_obstacles()
		var walk := d.walk_field(ways)
		if _reached(d, walk):
			return [ways, walk]
		d.dragon = {}
		d.peak = null
		d.peak_box = Rect2()
		d.sunk = {}
		d.heights = before[0]
		d.blocked = before[1]
		d.trees = before[2]
		d.bushes = before[3]
		d.grass = before[4]
		d.buildings.resize(before[5])
		if tried.size() >= int(Catalog.SITE.tries):
			break
	return []


## Vient-on à pied jusqu'au pied du sentier et sur la placette, mais pas au sommet ?
static func _reached(d: IslandData, walk: PackedInt32Array) -> bool:
	var low := point(d.dragon, float(d.dragon.foot) - GATE_BACK * 0.5, 0.0)
	return walk[d.index_at(d.dragon.court.x, d.dragon.court.y)] >= 0 and walk[d.index_at(low.x, low.y)] >= 0 \
			and walk[d.index_at(d.dragon.pos.x, d.dragon.pos.y)] < 0


# --- Où ? ---------------------------------------------------------------------

## Ce que la montagne ne doit ni couvrir ni déplacer : 1 par case.
static func _kept(d: IslandData) -> PackedByteArray:
	var gaps: Dictionary = Catalog.SITE.gaps
	var kept := PackedByteArray()
	kept.resize(N * N)
	var road: float = gaps.road
	var river: float = gaps.river
	var shore: float = gaps.shore
	for i in N * N:
		if d.heights[i] < shore or d.road_dist[i] < road or d.river_dist[i] < river:
			kept[i] = 1
	for i: int in d.rock_cells:
		kept[i] = 1
	var discs: Array[Vector3] = [Vector3(0.0, 0.0, gaps.castle)] # x, z, rayon
	for v in d.villages:
		discs.append(Vector3(v.pos.x, v.pos.y, float(v.radius) + float(gaps.village)))
	for p in d.places:
		discs.append(Vector3(p.pos.x, p.pos.y, float(PlaceCatalog.PLACES[p.kind].clear) + float(gaps.place)))
	for lair in d.lairs + d.caves:
		discs.append(Vector3(lair.pos.x, lair.pos.y, maxf(lair.radius, lair.clear) + float(gaps.lair)))
	for s in d.spawns:
		discs.append(Vector3(s.x, s.z, gaps.spawn))
	for b in d.buildings: # porte comprise
		discs.append(Vector3(b.pos.x, b.pos.z, maxf(b.size.x, b.size.z) * 0.75 + float(gaps.home)))
	for disc in discs:
		var centre := Vector2(disc.x, disc.y)
		for i in _box(centre, disc.z):
			if d.cell_pos(i).distance_squared_to(centre) <= disc.z * disc.z:
				kept[i] = 1
	return kept


## Les cases du carré de côté 2 x reach autour de p.
static func _box(p: Vector2, reach: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	for iz in range(maxi(ceili((p.y - reach + HALF) / CELL), 0), mini(floori((p.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((p.x - reach + HALF) / CELL), 0), mini(floori((p.x + reach + HALF) / CELL), N - 1) + 1):
			out.append(iz * N + ix)
	return out


## Les places possibles {pos, quarter, y, score}, de celle où le relief lui va le mieux à la pire.
static func _sites(d: IslandData, kept: PackedByteArray) -> Array[Dictionary]:
	var spec: Dictionary = Catalog.SITE
	var tall := _tallest(d, float(spec.high))
	var out: Array[Dictionary] = []
	for quarter in 4:
		var near := _stencil(quarter, 0.0, spec.clear)
		var rim := _stencil(quarter, 1.0, spec.clear, spec.samples)
		var under := _under(quarter, Layouts.BLEND * float(spec.hides))
		for i in tall:
			@warning_ignore("integer_division")
			var row := i / N
			var col := i % N
			if row % int(spec.hop) != 0 or col % int(spec.hop) != 0 \
					or mini(row, col) < REACH or maxi(row, col) >= N - REACH:
				continue
			var free := true
			for o: int in near.offsets:
				if kept[i + o] == 1:
					free = false
					break
			if free:
				out.append(_judge(d, i, quarter, rim, _highest(d, tall, i, under)))
	var better := func(a: Dictionary, b: Dictionary) -> bool: return a.score < b.score
	out.sort_custom(better)
	# Les meilleures, revues selon la place qu'il y a pour se raccorder.
	out = out.slice(0, int(spec.best))
	var aprons := range(4).map(func(quarter: int) -> Dictionary:
			return _stencil(quarter, float(spec.clear) + 1.0, Layouts.BLEND, spec.samples))
	for site in out:
		site.score *= sqrt(Layouts.BLEND / _room(kept, d.index_at(site.pos.x, site.pos.y), aprons[site.quarter]))
	out.sort_custom(better)
	return out


## Cette place : à quelle hauteur y poser le sommet, et ce que le raccord aurait à rattraper.
static func _judge(d: IslandData, i: int, quarter: int, rim: Dictionary, highest: float) -> Dictionary:
	var spec: Dictionary = Catalog.SITE
	var count: int = rim.offsets.size()
	var gaps := PackedFloat32Array()
	var sum := 0.0
	for k in count:
		gaps.append(d.heights[i + rim.offsets[k]] - rim.heights[k])
		sum += gaps[k]
	var y := maxf(sum / count, highest + float(spec.over))
	var spread := 0.0
	var gate := 0.0 # du côté par où l'on vient
	var gates := 0
	for k in count:
		spread += (gaps[k] - y) * (gaps[k] - y)
		if rim.courts[k] < float(spec.exit):
			gate += gaps[k] - y
			gates += 1
	return {"pos": d.cell_pos(i), "quarter": quarter, "y": y,
			"score": sqrt(spread / count) + absf(gate / maxi(gates, 1)) * float(spec.exit_cost)}


## À quelle distance de la montagne, posée en i, commence ce qui ne bouge pas.
static func _room(kept: PackedByteArray, i: int, apron: Dictionary) -> float:
	var room := Layouts.BLEND
	for k in apron.offsets.size():
		if apron.edges[k] < room and kept[i + apron.offsets[k]] == 1:
			room = apron.edges[k]
	return room


## Les cases au-dessus de cette part du plus haut relief, de la plus haute à la plus basse.
static func _tallest(d: IslandData, share: float) -> PackedInt32Array:
	var top := 0.0
	for h in d.heights:
		top = maxf(top, h)
	var keys := PackedInt64Array()
	for i in N * N:
		if d.heights[i] > top * share:
			keys.append(int(d.heights[i] * 1000.0) * N * N + i)
	keys.sort()
	keys.reverse()
	var out := PackedInt32Array()
	for key in keys:
		out.append(key % (N * N))
	return out


## Le plus haut relief que la montagne, posée en i, ne cacherait pas.
static func _highest(d: IslandData, tall: PackedInt32Array, i: int, under: PackedByteArray) -> float:
	var side := REACH * 2 + 1
	for at in tall:
		@warning_ignore("integer_division")
		var dz := at / N - i / N + REACH
		var dx := at % N - i % N + REACH
		if dx < 0 or dz < 0 or dx >= side or dz >= side or under[dz * side + dx] == 0:
			return d.heights[at]
	return 0.0


# --- La forme -----------------------------------------------------------------

## Un point du plan (en cases, depuis le milieu du plateau) après « quarter » quarts de tour.
static func _turned(x: int, z: int, quarter: int) -> Vector2i:
	match quarter:
		1: return Vector2i(z, -x)
		2: return Vector2i(-x, -z)
		3: return Vector2i(-z, x)
	return Vector2i(x, z)


## Le k-ième point du plan, tourné, en cases depuis le milieu du plateau.
static func _node(k: int, quarter: int) -> Vector2i:
	@warning_ignore("integer_division")
	return _turned(k % int(Layouts.GRID.wide) + int(Layouts.GRID.x0) / int(CELL), k / int(Layouts.GRID.wide) + int(Layouts.GRID.z0) / int(CELL), quarter)


## Les points du plan à cette distance de ce que la montagne recouvre : {offsets (en indices de case),
## heights (m sous le plateau), edges (cette distance), courts (distance à la placette)}. « most » : pas
## plus que ce nombre, semés partout.
static func _stencil(quarter: int, low: float, high: float, most := N * N) -> Dictionary:
	var found := PackedInt32Array()
	for k in Layouts.EDGE.size():
		if Layouts.EDGE[k] >= low and Layouts.EDGE[k] <= high:
			found.append(k)
	var offsets := PackedInt32Array()
	var heights := PackedFloat32Array()
	var edges := PackedFloat32Array()
	var courts := PackedFloat32Array()
	for start in SPREAD:
		for j in range(start, found.size(), SPREAD):
			if offsets.size() >= most:
				break
			var k := found[j]
			var at := _node(k, quarter)
			offsets.append(at.y * N + at.x)
			heights.append(Layouts.HEIGHTS[k] * 0.01)
			edges.append(Layouts.EDGE[k])
			courts.append((Vector2(_node(k, 0)) * CELL).distance_to(Layouts.COURT))
	return {"offsets": offsets, "heights": heights, "edges": edges, "courts": courts}


## Le carré de REACH cases autour du milieu : 1 là où le relief de l'île disparaît.
static func _under(quarter: int, reach: float) -> PackedByteArray:
	var side := REACH * 2 + 1
	var out := PackedByteArray()
	out.resize(side * side)
	for k in Layouts.EDGE.size():
		if Layouts.EDGE[k] <= reach:
			var at := _node(k, quarter)
			out[(at.y + REACH) * side + at.x + REACH] = 1
	return out


## Pour chaque case du carré de REACH cases autour de i, la distance (m) à ce qui ne doit pas bouger.
static func _rooms(kept: PackedByteArray, i: int) -> PackedFloat32Array:
	var side := REACH * 2 + 1
	var out := PackedFloat32Array()
	out.resize(side * side)
	for z in side:
		for x in side:
			out[z * side + x] = 0.0 if kept[i + (z - REACH) * N + x - REACH] == 1 else INF
	var slant := CELL * sqrt(2.0)
	for j in side * side: # deux passages : du haut vers le bas, puis en revenant
		_nearer(out, j, side, 1, slant)
	for j in range(side * side - 1, -1, -1):
		_nearer(out, j, side, -1, slant)
	return out


static func _nearer(out: PackedFloat32Array, j: int, side: int, back: int, slant: float) -> void:
	@warning_ignore("integer_division")
	var z := j / side - back
	var x := j % side
	if x - back >= 0 and x - back < side:
		out[j] = minf(out[j], out[j - back] + CELL)
	if z < 0 or z >= side:
		return
	out[j] = minf(out[j], out[z * side + x] + CELL)
	if x > 0:
		out[j] = minf(out[j], out[z * side + x - 1] + slant)
	if x < side - 1:
		out[j] = minf(out[j], out[z * side + x + 1] + slant)


## Ce qui décrit la montagne posée là (en tête de ce fichier).
static func _site(site: Dictionary, kind: String, layout: String, gusts: float) -> Dictionary:
	var way: Dictionary = Layouts.WAY
	var dragon := {"kind": kind, "layout": layout, "quarter": site.quarter, "pos": site.pos, "y": site.y,
			"turn0": float(way.turn0) - int(site.quarter) * PI * 0.5, "hand": way.hand, "foot": way.foot,
			"depth": PackedFloat32Array(way.depth), "turns": PackedFloat32Array(way.turns), "gusts": gusts}
	dragon.court = to_world(dragon, Layouts.COURT)
	dragon.court_y = float(site.y) + Layouts.COURT_Y
	return dragon


static func rot_of(dragon: Dictionary) -> float:
	return int(dragon.quarter) * PI * 0.5


## Le repère de la montagne : le milieu du plateau, à sa hauteur.
static func frame(dragon: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rot_of(dragon)), Vector3(dragon.pos.x, dragon.y, dragon.pos.y))


## Un point du plan, sur l'île.
static func to_world(dragon: Dictionary, local: Vector2) -> Vector2:
	return (dragon.pos as Vector2) + local.rotated(-rot_of(dragon))


## Distance (m) de ce point à ce que la montagne recouvre, à une case près ; INF hors de son plan.
static func gap_to(dragon: Dictionary, p: Vector2) -> float:
	if dragon.is_empty():
		return INF
	var local := ((p - (dragon.pos as Vector2)).rotated(rot_of(dragon)) - Vector2(Layouts.GRID.x0, Layouts.GRID.z0)) / CELL
	var ix := roundi(local.x)
	var iz := roundi(local.y)
	if ix < 0 or iz < 0 or ix >= int(Layouts.GRID.wide) or iz >= int(Layouts.GRID.deep):
		return INF
	return Layouts.EDGE[iz * int(Layouts.GRID.wide) + ix]


## Ce point est-il sur la montagne, ou à moins de « margin » mètres ? Personne n'y bâtit plus.
static func covers(d: IslandData, p: Vector2, margin := 0.0) -> bool:
	return gap_to(d.dragon, p) <= margin


## Le relief du plan, fondu dans celui de l'île sur Layouts.BLEND mètres, moins s'il y a plus près
## un chemin, une rivière ou une maison.
static func _shape(d: IslandData, kept: PackedByteArray) -> void:
	var dragon := d.dragon
	var centre := d.index_at(dragon.pos.x, dragon.pos.y)
	var side := REACH * 2 + 1
	var rooms := _rooms(kept, centre)
	for k in Layouts.EDGE.size():
		var at := _node(k, dragon.quarter)
		var i := centre + at.y * N + at.x
		var edge: float = Layouts.EDGE[k]
		var weight := 1.0
		if edge > 0.0:
			var left := minf(rooms[(at.y + REACH) * side + at.x + REACH], Layouts.BLEND - edge)
			if left <= 0.0:
				continue
			weight = 1.0 - smoothstep(0.0, 1.0, edge / (edge + left))
		d.heights[i] = lerpf(d.heights[i], float(dragon.y) + Layouts.HEIGHTS[k] * 0.01, weight)
	for k: int in Layouts.FULL:
		var at := _node(k, dragon.quarter)
		d.blocked[centre + at.y * N + at.x] = 1
	d.sunk = {}
	for k: int in Layouts.SUNK:
		var at := _node(k, dragon.quarter)
		d.sunk[centre + at.y * N + at.x] = Layouts.SUNK[k] * 0.01
	d.peak = PeakGround.new(dragon.layout, frame(dragon))
	d.peak_box = d.peak.box


## Plus de végétation sur la montagne ni sur ce que son raccord a rendu trop raide ; le reste est
## reposé sur le relief définitif à la fin de la génération.
static func _clear(d: IslandData) -> void:
	var dragon := d.dragon
	var keep := func(item: Dictionary) -> bool:
		var p := Vector2(item.pos.x, item.pos.z)
		var gap := gap_to(dragon, p)
		return gap > CELL and (gap > Layouts.BLEND or d.slope_at(p.x, p.y) < Catalog.BARE_SLOPE)
	d.trees = d.trees.filter(keep)
	d.bushes = d.bushes.filter(keep)
	d.grass = d.grass.filter(keep)
	for t: Array in Layouts.PEAKS[dragon.layout].trees: # ceux du modèle
		var p := to_world(dragon, Vector2(t[1], t[2]))
		d.trees.append({"kind": t[0], "pos": Vector3(p.x, d.height_at(p.x, p.y), p.y),
				"rot": deg_to_rad(t[3]) + rot_of(dragon), "scale": float(t[4])})


## La porte, les statues, la stèle, les colonnes et tout ce qui arrête : le modèle le dessine, des
## boîtes invisibles l'imitent.
static func _furnish(d: IslandData) -> void:
	var dragon := d.dragon
	var foot: float = dragon.foot
	dragon.gate = point(dragon, foot - GATE_BACK - GATE_DEPTH * 0.5, 0.0)
	dragon.egg = Vector3(dragon.pos.x, dragon.y, dragon.pos.y)
	# La porte : une bande de cases pleines en travers du sentier, que l'énigme ouvre
	# (SimGround.dragon_open). Ni butin, ni bête, ni bot au-delà avant cela.
	for i in _box(dragon.gate, GATE_DEPTH + Catalog.RAMP_HALF + CELL):
		if in_gate(dragon, d.cell_pos(i)):
			d.blocked[i] = 1
	# Les statues en ligne au fond de la placette, tournées vers la porte ; la stèle à côté d'elle.
	var statues: Array[Vector2] = []
	var count := Catalog.ECHOES.size()
	for k in count:
		statues.append(point(dragon, foot + Catalog.STATUE_BACK + Catalog.STATUE_DEEP,
				(k - (count - 1) * 0.5) * Catalog.STATUE_SIDE))
	dragon.statues = statues
	dragon.stele = point(dragon, foot + float(Catalog.STELE[0]), Catalog.STELE[1])
	var rocks: Array[Vector2] = [] # aucun devant l'arrivée du sentier
	var reach: Array[float] = []
	var closed: Array[bool] = []
	for k in Catalog.ROCKS:
		rocks.append((dragon.pos as Vector2) + Vector2.from_angle(float(dragon.turn0) + (k + 0.5) * TAU / Catalog.ROCKS) * Catalog.ROCK_RING)
		var far := 0.0
		for box: Array in Layouts.PEAKS[dragon.layout].solids.rock[k]:
			var middle := to_world(dragon, Vector2(box[0], box[1]))
			for corner: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
				var out := (corner * Vector2(box[3].x, box[3].z) * 0.5).rotated(-deg_to_rad(box[2]) - rot_of(dragon))
				far = maxf(far, (middle + out).distance_to(rocks[k]))
		reach.append(far)
		closed.append(Layouts.PEAKS[dragon.layout].solids.loose.any(func(heap: Array) -> bool:
			return heap.any(func(box: Array) -> bool: return _gap(dragon, box, rocks[k]) < far + BEHIND)))
	dragon.rocks = rocks
	dragon.rock_reach = reach
	dragon.rock_closed = closed
	for groups: Array in Layouts.PEAKS[dragon.layout].solids.values():
		for group: Array in groups:
			for box: Array in group: # [x, z, cap, taille, bas]
				var p := to_world(dragon, Vector2(box[0], box[1]))
				d.buildings.append({"kind": Catalog.SOLID, "rot": deg_to_rad(box[2]) + rot_of(dragon), "size": box[3],
						"tint": 0.5, "lair": true, "pos": Vector3(p.x, float(dragon.y) + float(box[4]), p.y)})


## Distance (m) de ce point à une boîte du plan ; 0 : dedans.
static func _gap(dragon: Dictionary, box: Array, p: Vector2) -> float:
	var local := (p - to_world(dragon, Vector2(box[0], box[1]))).rotated(deg_to_rad(box[2]) + rot_of(dragon))
	return Vector2(maxf(absf(local.x) - box[3].x * 0.5, 0.0), maxf(absf(local.y) - box[3].z * 0.5, 0.0)).length()


# --- Le sentier -----------------------------------------------------------------

## Rayon du milieu de la corniche quand elle est descendue de « depth » sous le plateau.
static func _radius(depth: float) -> float:
	return Catalog.PLATEAU + depth / Catalog.CLIFF + Catalog.RAMP_HALF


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


## Vers où l'on descend quand on suit le sentier, à cet écart de son milieu : il s'éloigne du piton à
## mesure qu'il descend, donc un peu vers le vide.
static func along(dragon: Dictionary, s: float, across: float) -> Vector2:
	return point(dragon, s - 0.5, across).direction_to(point(dragon, s + 0.5, across))


## Le sentier et la placette ne sortent pas de ce rayon (m) autour du milieu du plateau.
static func path_reach(dragon: Dictionary) -> float:
	return _radius(dragon.depth[dragon.depth.size() - 1]) + Catalog.RAMP_HALF + 1.0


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
