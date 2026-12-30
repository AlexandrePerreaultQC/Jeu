extends RefCounted
## Grille de navigation des bots : les pas permis (mêmes critères que walk_field(),
## dans les deux sens), des champs partagés par destination et un A* court.
##
## Un champ donne, pour chaque case, la case suivante vers l'arrivée (-1 :
## inaccessible). Il est calculé par tranches (advance) pour ne pas geler un tic.

const IslandData := preload("res://src/world/island_data.gd")
const Homes := preload("res://src/world/homes.gd")
const Decks := preload("res://src/world/decks.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonCatalog := preload("res://src/world/dragon_catalog.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF

const MAX_FIELDS := 24
const LEDGE_HALF := 5.0   ## la grille garde les cases à moins de cela du milieu de la corniche
const LEDGE_LEVEL := 1.5  ## et à la hauteur du sentier
const COURT := 28.0      ## points de la cour visés, sur les axes, hors du donjon
const DOOR_REACH := 9.0  ## au plus près, on vise la porte sans repasser par la grille
const END_REACH := 6.0   ## dernier pas hors grille vers le point demandé
const NOOK_STEP := 0.2    ## pas de recherche pour sortir d'un recoin de maison
const KEY_COURT := -2    ## champ vers la cour du château (4 sources)
const KEY_GATES := -3    ## champ vers les quatre portes, gardé hors des 24
const KEY_HALL := -4     ## champ vers le milieu de la salle du trône

var data: IslandData
var gates_open := false
var dragon_open := false   ## le passage de la porte du sentier du dragon est ajouté
var homes := Homes.new()
var decks := Decks.new()

var _walk := PackedByteArray()     ## 1 : case praticable
var _moves := PackedByteArray()    ## bit k : le pas dans la direction k est permis
var _offsets := PackedInt32Array([1, -1, N, -N, N + 1, N - 1, -N + 1, -N - 1])
var _steps: Array[PackedInt32Array] = [] ## « _moves » -> décalages des pas permis
var _ways := PackedInt32Array()    ## décalage + N + 1 -> début de ligne dans « _fresh »
var _fresh := PackedByteArray()    ## sens d'arrivée, pas permis de la case d'avant -> pas à essayer
var _steep := PackedByteArray()
var _closed := PackedByteArray()
var _blocked := PackedByteArray()
var _fields := {}                  ## clé -> PackedInt32Array
var _gate_field := PackedInt32Array()
var _pending: Array[int] = []      ## clés à calculer, la première est en cours
var _next := PackedInt32Array()
var _queue := PackedInt32Array()
var _head := 0
var _tail := 0
var _building := false


func setup(island: IslandData) -> void:
	data = island
	gates_open = false
	dragon_open = false
	_steps.resize(256)
	for mask in 256:
		var steps := PackedInt32Array()
		for k in 8:
			if mask & (1 << k):
				steps.append(_offsets[k])
		_steps[mask] = steps
	_sort_fresh()
	_fields.clear()
	_pending.clear()
	_building = false
	_steep = data._steep_faces()
	_closed = data._closed_steps()
	homes.setup(data)
	decks.setup(data)
	_blocked = data.blocked.duplicate()
	_walk.resize(N * N)
	_walk.fill(0)
	_moves.resize(N * N)
	_moves.fill(0)
	var heights := data.heights
	for iz in range(1, N - 1):
		for n in range(iz * N + 1, iz * N + N - 1):
			if _blocked[n] == 0 and heights[n] >= -IslandData.MAX_WADE and not (_steep[n] & 1
					or _steep[n - 1] or _steep[n - N] or _steep[n - N - 1] & 2):
				_walk[n] = 1
	for cave in data.caves:
		for c in CaveNet.edge_cells(cave.net):
			_walk[c] = 0
	for c in range(N, N * (N - 1)):
		if _walk[c] == 1:
			_link(c)
	_start(KEY_GATES)
	_expand(N * N)
	_gate_field = _next.duplicate()
	_building = false
	for home in homes.list:
		home.cell = homes.open_cell(data, home.outside, _gate_field)


## Pour _expand : arrivé sur une case, inutile d'essayer celles que la précédente a déjà
## atteintes, ni la précédente elle-même. Dernière ligne : un point de départ, tout est neuf.
func _sort_fresh() -> void:
	_ways.resize(N * 2 + 3)
	_ways.fill(8 * 256)
	_fresh.resize(9 * 256)
	_fresh.fill(255)
	for k in 8:
		_ways[_offsets[k] + N + 1] = k * 256
		for mask in 256:
			var keep := 255
			for j in 8:
				var back := _offsets[k] + _offsets[j]
				var seen := _offsets.find(back)
				if back == 0 or (seen >= 0 and mask & (1 << seen)):
					keep &= ~(1 << j)
			_fresh[k * 256 + mask] = keep


## Relie la case c à ses voisines « en avant » (+x, +z et les deux diagonales +z).
## Passe sur toute l'île au chargement : peu d'appels, les murs et les ponts ne sont
## regardés (_beside_ok) que près d'un bâtiment.
func _link(c: int) -> void:
	var heights := data.heights
	var homes_near := homes.touch
	var decks_near := decks.touch
	var hc := heights[c]
	var flat := IslandData.MAX_WALK_SLOPE * CELL
	var slant := flat * 1.41421
	var built := homes_near[c] | decks_near[c]
	var n := c + 1
	if _walk[n] == 1 and not _closed[c] & 1 and absf(heights[n] - hc) <= flat \
			and (built | homes_near[n] | decks_near[n] == 0 or _beside_ok(c, n)):
		_moves[c] |= 1
		_moves[n] |= 2
	n = c + N
	if _walk[n] == 1 and not _closed[c] & 2 and absf(heights[n] - hc) <= flat \
			and (built | homes_near[n] | decks_near[n] == 0 or _beside_ok(c, n)):
		_moves[c] |= 4
		_moves[n] |= 8
	n = c + N + 1
	if _walk[n] == 1 and not _closed[c] & 4 and absf(heights[n] - hc) <= slant \
			and _blocked[c + 1] == 0 and _blocked[c + N] == 0 \
			and (built | homes_near[n] | decks_near[n] == 0 or _beside_ok(c, n)):
		_moves[c] |= 16
		_moves[n] |= 128
	n = c + N - 1
	if _walk[n] == 1 and not _closed[c - 1] & 8 and absf(heights[n] - hc) <= slant \
			and _blocked[c - 1] == 0 and _blocked[c + N] == 0 \
			and (built | homes_near[n] | decks_near[n] == 0 or _beside_ok(c, n)):
		_moves[c] |= 32
		_moves[n] |= 64


## Un pas entre deux cases ne coupe ni le coin d'une maison ni le bout d'un rempart.
func _beside_ok(a: int, b: int) -> bool:
	if (decks.touches(a) or decks.touches(b)) and not _rails_clear(data.cell_pos(a), data.cell_pos(b)):
		return false
	return (homes.touch[a] == 0 and homes.touch[b] == 0) \
			or homes.walk_clear(data.cell_pos(a), data.cell_pos(b), true)


## Au sol, rien de dur entre ces deux points (murets, escaliers) : plus mince qu'une
## case, la grille ne le verrait pas.
func _rails_clear(from: Vector2, to: Vector2) -> bool:
	return decks.segment_free(Vector3(from.x, data.height_at(from.x, from.y), from.y),
			Vector3(to.x, data.height_at(to.x, to.y), to.y))


## Ajoute le passage des quatre portes (la cour est déjà praticable, mais close).
func open_gates() -> void:
	if gates_open:
		return
	gates_open = true
	var passage := PackedInt32Array()
	for d: float in [52.0, 56.0]:
		for p: Vector2 in [Vector2(0, d), Vector2(d, 0), Vector2(0, -d), Vector2(-d, 0)]:
			passage.append(data.index_at(p.x, p.y))
	passage.append(data.index_at(0.0, ThroneHall.HALF + ThroneHall.WALL * 0.5))
	for c in passage:
		_blocked[c] = 0
		_walk[c] = 1
	for c in passage:
		for dz in range(-1, 2):
			for dx in range(-1, 2):
				var n := c + dz * N + dx
				if _walk[n] == 1:
					_link(n)
	# Le champ de la cour (et tout champ visant le château) est à refaire.
	for key: int in _fields.keys():
		if key < 0 or _in_castle(data.cell_pos(key)):
			_fields.erase(key)
	_building = false
	_pending.erase(KEY_COURT)
	_pending.erase(KEY_HALL)


## Ajoute la porte et la corniche du dragon, l'énigme résolue. La corniche, praticable par
## construction, échappe au critère des faces raides : entre ses falaises, la grille de 4 m la
## croit coupée. On n'en prend que le milieu (LEDGE_HALF).
func open_dragon() -> void:
	if dragon_open or data.dragon.is_empty():
		return
	dragon_open = true
	var dragon := data.dragon
	var heights := data.heights
	var centre := data.index_at(dragon.pos.x, dragon.pos.y)
	var reach := ceili((DragonPlan._radius(dragon.depth[int(dragon.foot)]) + DragonCatalog.RAMP_HALF) / CELL)
	var ledge := {}
	for dz in range(-reach, reach + 1):
		for dx in range(-reach, reach + 1):
			var n := centre + dz * N + dx
			var p := data.cell_pos(n)
			var up := p.distance_to(dragon.pos) <= DragonCatalog.PLATEAU + CELL * 0.5
			var where := DragonPlan.locate(dragon, p)
			var along := where.x >= 0.0 and where.x <= float(dragon.foot) and absf(where.y) <= LEDGE_HALF
			if not up and not along:
				continue
			# Une pierre qui n'en prend qu'un coin ne ferme pas la case : les traits l'évitent (_ledge_clear).
			if _blocked[n] == 2 and homes.is_free(p.x, p.y):
				_blocked[n] = 0
			# Le bord du plateau aussi : la corniche doit s'y raccorder.
			if up:
				if _blocked[n] == 0 and homes.is_free(p.x, p.y):
					_walk[n] = 1
					ledge[n] = true
				continue
			if DragonPlan.in_gate(dragon, p):
				_blocked[n] = 0
			if _blocked[n] == 0 and absf(heights[n] - DragonPlan.ramp_y(dragon, where.x)) < LEDGE_LEVEL:
				_walk[n] = 1
				ledge[n] = true
	var flat := IslandData.MAX_WALK_SLOPE * CELL
	for c: int in ledge:
		for k in 8:
			var n: int = c + _offsets[k]
			# En biais, sans couper le coin d'une case pleine.
			if k >= 4 and (_blocked[c + (1 if posmod(n, N) > posmod(c, N) else -1)] != 0
					or _blocked[c + (N if n > c else -N)] != 0):
				continue
			if _walk[n] == 1 and _blocked[c] == 0 and _blocked[n] == 0 and _ledge_clear(c, n) \
					and absf(heights[n] - heights[c]) <= flat * (1.0 if k < 4 else 1.41421):
				_moves[c] |= 1 << k
				_moves[n] |= 1 << _offsets.find(c - n)
	# Tout champ calculé porte close ignore ce passage.
	_fields.clear()
	_building = false


## D'une case de la corniche à l'autre : rien autour, ou des pierres que le trait évite.
func _ledge_clear(from: int, to: int) -> bool:
	if homes.touch[from] == 0 and homes.touch[to] == 0:
		return true
	var a := data.cell_pos(from)
	var b := data.cell_pos(to)
	return homes.is_free(a.x, a.y) and homes.is_free(b.x, b.y) and homes.walk_clear(a, b, true)


func is_walkable(cell: int) -> bool:
	return cell >= 0 and cell < N * N and _walk[cell] == 1


## Debout hors des cases praticables et hors d'une maison (un talus trop raide, le bord d'une
## falaise) : straight_clear n'y voit rien, quoi qu'il y ait devant.
func off_grid(p: Vector2) -> bool:
	var cell := data.index_at(p.x, p.y)
	return _walk[cell] == 0 and _blocked[cell] != 2


func can_step(from: int, to: int) -> bool:
	if from < 0 or from >= N * N:
		return false
	var k := _offsets.find(to - from)
	return k >= 0 and _moves[from] & (1 << k) != 0


## Case praticable la plus proche du point (-1 si aucune à 5 cases à la ronde).
## Dans une maison, c'est celle devant sa porte.
func nearest_walkable(p: Vector2, field := PackedInt32Array()) -> int:
	var c := data.index_at(p.x, p.y)
	if homes.touch[c] == 1:
		var home := homes.at(p.x, p.y)
		var near: int = home.cell if not home.is_empty() \
				else homes.open_cell(data, p, _gate_field if field.is_empty() else field)
		if near >= 0 and (field.is_empty() or field[near] >= 0):
			return near
	if _walk[c] == 1 and (field.is_empty() or field[c] >= 0):
		return c
	var cx := c % N
	@warning_ignore("integer_division")
	var cz := c / N
	for ring in range(1, 6):
		var best := -1
		var best_d := INF
		for dz in range(-ring, ring + 1):
			for dx in range(-ring, ring + 1):
				if maxi(absi(dx), absi(dz)) != ring:
					continue
				var x := cx + dx
				var z := cz + dz
				if x < 0 or z < 0 or x >= N or z >= N:
					continue
				var n := z * N + x
				if _walk[n] == 0 or (not field.is_empty() and field[n] < 0):
					continue
				var dist := data.cell_pos(n).distance_squared_to(p)
				if dist < best_d:
					best_d = dist
					best = n
		if best >= 0:
			return best
	return -1


## Point à viser depuis `p` en suivant le champ ; Vector2.INF si le champ n'aide pas.
func follow(field: PackedInt32Array, p: Vector2) -> Vector2:
	if field.is_empty():
		return Vector2.INF
	var c := data.index_at(p.x, p.y)
	if homes.touch[c] == 1:
		var home := homes.at(p.x, p.y)
		if not home.is_empty(): # d'abord sortir
			return _way_out(home, p)[0]
		if field[c] >= 0 and not homes.walk_clear(p, data.cell_pos(field[c]), true):
			var beside := homes.open_cell(data, p, field)
			if beside >= 0 and (beside != c or p.distance_to(data.cell_pos(c)) > 0.5):
				return data.cell_pos(beside)
	if field[c] >= 0:
		return data.cell_pos(field[c])
	var near := nearest_walkable(p, field)
	return data.cell_pos(near) if near >= 0 else Vector2.INF


func gate_field() -> PackedInt32Array:
	return _gate_field


## Champ complet vers `target`, calculé tout de suite s'il le faut.
func field_to(target: Vector2) -> PackedInt32Array:
	var key := _key(target)
	if not _fields.has(key):
		if _pending.is_empty() or _pending[0] != key:
			_building = false
			_pending.erase(key)
			_pending.push_front(key)
		while not _fields.has(key):
			advance(N * N)
	return _fields[key]


## Comme field_to, sans bloquer : rend un tableau vide tant que le champ n'est
## pas prêt, et le met en file d'attente.
func ready_field(target: Vector2) -> PackedInt32Array:
	var key := _key(target)
	if _fields.has(key):
		return _fields[key]
	if not _pending.has(key):
		if key == KEY_COURT or key == KEY_HALL:
			# La cour passe devant : à l'ouverture, tout le monde l'attend.
			_building = false
			_pending.push_front(key)
		else:
			_pending.append(key)
	return PackedInt32Array()


## Avance le calcul du champ en attente d'au plus `budget` cases.
func advance(budget: int) -> void:
	if _pending.is_empty():
		return
	if not _building:
		_start(_pending[0])
	if not _expand(budget):
		return
	if _fields.size() >= MAX_FIELDS:
		_fields.erase(_fields.keys()[0])
	_fields[_pending.pop_front()] = _next.duplicate()
	_building = false


func _key(target: Vector2) -> int:
	if ThroneHall.inside(target.x, target.y):
		return KEY_HALL
	if _in_castle(target):
		return KEY_COURT
	var c := nearest_walkable(target)
	return c if c >= 0 else data.index_at(target.x, target.y)


func _in_castle(p: Vector2) -> bool:
	return maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF


func _start(key: int) -> void:
	_building = true
	_next.resize(N * N)
	_next.fill(-1)
	_queue.resize(N * N)
	_head = 0
	_tail = 0
	var seeds: PackedVector2Array
	if key == KEY_GATES:
		seeds = data.gate_fronts()
	elif key == KEY_COURT:
		seeds = PackedVector2Array([Vector2(0, COURT), Vector2(COURT, 0),
				Vector2(0, -COURT), Vector2(-COURT, 0)])
	elif key == KEY_HALL:
		seeds = PackedVector2Array([Vector2.ZERO])
	else:
		seeds = PackedVector2Array([data.cell_pos(key)])
	for p in seeds:
		var c := data.index_at(p.x, p.y)
		_next[c] = c
		_queue[_tail] = c
		_tail += 1


## Parcours en largeur ; vrai quand le champ est terminé.
func _expand(budget: int) -> bool:
	var head := _head
	var tail := _tail
	var stop := head + budget
	while head < tail and head < stop:
		var c := _queue[head]
		head += 1
		var before := _next[c]
		for offset: int in _steps[_moves[c] & _fresh[_ways[c - before + N + 1] | _moves[before]]]:
			var n := c + offset
			if _next[n] == -1:
				_next[n] = c
				_queue[tail] = n
				tail += 1
	_head = head
	_tail = tail
	return head >= tail


## Chemin court, portes des maisons comprises : points à suivre puis `to` ; vide si
## inaccessible avec `max_cells` cases explorées au plus.
func path(from: Vector2, to: Vector2, max_cells := 400) -> PackedVector2Array:
	var pile := homes.pile_foot(to)
	if not pile.is_empty():
		# But sur le bas d'une pile : par son approche, puis tout droit dans l'axe.
		if homes.pile_foot(from) == pile:
			return PackedVector2Array([to])
		var points := _around_piles(from, _path(from, pile.entry, max_cells))
		if not points.is_empty():
			points.append(to)
		return points
	return _around_piles(from, _path(from, to, max_cells))


## Les points des cases ignorent les piles de caisses : on les contourne par leurs coins.
func _around_piles(from: Vector2, points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	var at := from
	# Sur les premières caisses, on redescend d'abord par le pied : de côté, on reste
	# coincé contre la pile.
	if not points.is_empty() and homes.pile_exit(from) != from:
		at = homes.pile_exit(from)
		out.append(at)
	for k in points.size():
		var p := points[k]
		if k < points.size() - 1 and homes.in_pile(p):
			continue
		out.append_array(homes.skirt(at, p))
		out.append(p)
		at = p
	return out


func _path(from: Vector2, to: Vector2, max_cells: int) -> PackedVector2Array:
	var out := _home_at(from)
	var into := _home_at(to)
	if out.is_empty() and into.is_empty():
		return _cell_path(from, to, max_cells)
	if not out.is_empty() and not into.is_empty() and out.id == into.id:
		return _through(out, from, to)
	var points := PackedVector2Array()
	var start := from
	if not out.is_empty():
		points = _way_out(out, from)
		start = out.outside
	var goal := to
	if not into.is_empty():
		goal = into.outside
		# Déjà devant la porte : on entre.
		if start.distance_to(into.inside) < DOOR_REACH and homes.walk_clear(start, into.inside, true):
			points.append(into.sill)
			points.append(into.inside)
			points.append_array(_through(into, into.inside, to))
			return points
	var middle := _cell_path(start, goal, max_cells)
	if middle.is_empty():
		return middle
	points.append_array(middle)
	if not into.is_empty():
		points.append(into.outside)
		points.append(into.sill)
		points.append(into.inside)
		points.append_array(_through(into, into.inside, to))
	return points


## Milieu du corps principal d'une maison, toujours libre de meubles.
static func home_middle(home: Dictionary) -> Vector2:
	return home.middle


## Points à suivre pour sortir d'une maison, le dernier étant devant sa porte.
func _way_out(home: Dictionary, p: Vector2) -> PackedVector2Array:
	# Arrivé derrière la porte, on sort (l'embrasure est étroite).
	if homes.wide_clear(home, p, home.outside) or (p.distance_to(home.inside) < 0.3
			and homes.walk_clear(p, home.outside, true)):
		return PackedVector2Array([home.outside])
	# Par le seuil : qui coupe un peu avant « inside » ne s'accroche pas au montant.
	if homes.wide_clear(home, p, home.inside):
		return PackedVector2Array([home.inside, home.sill, home.outside])
	var points := _through(home, p, home.inside)
	points.append(home.sill)
	points.append(home.outside)
	return points


## Points à suivre de a à b dans une maison, b compris : tout droit, sinon par les passages
## entre les ailes, sinon en contournant un meuble à petits pas.
func _through(home: Dictionary, a: Vector2, b: Vector2) -> PackedVector2Array:
	if homes.wide_clear(home, a, b):
		return PackedVector2Array([b])
	var nodes: PackedVector2Array = home.nodes
	# Distance de chaque passage à b, puis le suivant sur le chemin (-1 : b).
	var cost := PackedFloat32Array()
	var next := PackedInt32Array()
	cost.resize(nodes.size())
	cost.fill(INF)
	next.resize(nodes.size())
	next.fill(-1)
	for k in nodes.size():
		if homes.wide_clear(home, nodes[k], b):
			cost[k] = nodes[k].distance_to(b)
	if Array(cost).min() == INF: # b est près d'un mur : sans marge
		for k in nodes.size():
			if homes.walk_clear(nodes[k], b, true):
				cost[k] = nodes[k].distance_to(b)
	var tail := PackedVector2Array([b])
	if Array(cost).min() == INF: # b est derrière un meuble : on part de lui
		tail = _nook(home, b, nodes)
		if tail.is_empty():
			return PackedVector2Array([home.middle, b])
		var seen := tail[-1]
		tail.reverse() # du passage le plus proche jusqu'à b
		tail.remove_at(0)
		tail.append(b)
		cost[nodes.find(seen)] = 0.0
	var changed := true
	while changed:
		changed = false
		for link: Vector2i in home.links:
			for pair: Vector2i in [link, Vector2i(link.y, link.x)]:
				var total := cost[pair.y] + nodes[pair.x].distance_to(nodes[pair.y])
				if total < cost[pair.x] - 0.001:
					cost[pair.x] = total
					next[pair.x] = pair.y
					changed = true
	var first := -1
	var best := INF
	for k in nodes.size():
		var far := a.distance_to(nodes[k])
		# Un passage déjà atteint ne compte pas : on ne piétine pas dessus.
		if far > 0.05 and far + cost[k] < best and homes.walk_clear(a, nodes[k], true):
			best = far + cost[k]
			first = k
	var points := PackedVector2Array()
	if first < 0: # derrière un meuble : rejoindre d'abord un passage à petits pas
		points = _nook(home, a, nodes)
		if points.is_empty():
			points.append(home.middle)
		first = nodes.find(points[-1])
		points.remove_at(points.size() - 1)
	while first >= 0:
		points.append(nodes[first])
		first = next[first]
	points.append_array(tail)
	return points


## Du recoin p à un passage : parcours en largeur par petits pas, jusqu'au premier point d'où
## l'on en voit un (le dernier rendu) ; vide sinon. Rare : seulement derrière un meuble.
func _nook(home: Dictionary, p: Vector2, nodes: PackedVector2Array) -> PackedVector2Array:
	# Pas alignés sur les murs : les fentes entre meubles le sont aussi.
	var side: Vector3 = home.xf.basis.x * NOOK_STEP
	var turn := Transform2D(Vector2(side.x, side.z), Vector2(-side.z, side.x), p)
	var came := {Vector2i.ZERO: Vector2i.ZERO}
	var queue: Array[Vector2i] = [Vector2i.ZERO]
	var head := 0
	while head < queue.size() and head < 600:
		var c := queue[head]
		head += 1
		var at := turn * Vector2(c)
		for node in nodes:
			if homes.walk_clear(at, node, true):
				var points := PackedVector2Array([node])
				while c != Vector2i.ZERO:
					points.insert(0, turn * Vector2(c))
					c = came[c]
				return points
		for way: Vector2i in [Vector2i.RIGHT, Vector2i.LEFT, Vector2i.DOWN, Vector2i.UP]:
			var n := c + way
			if not came.has(n) and homes.walk_clear(at, turn * Vector2(n), true):
				came[n] = c
				queue.append(n)
	return PackedVector2Array()


func indoors(p: Vector2) -> bool:
	return not _home_at(p).is_empty()


func _home_at(p: Vector2) -> Dictionary:
	return homes.at(p.x, p.y) if homes.touch[data.index_at(p.x, p.y)] == 1 else {}


## A* sur la grille. Rend les centres de cases à suivre puis `to`.
func _cell_path(from: Vector2, to: Vector2, max_cells: int) -> PackedVector2Array:
	var start := nearest_walkable(from)
	var goal := nearest_walkable(to)
	if goal >= 0 and data.index_at(to.x, to.y) != goal and not _reaches(data.cell_pos(goal), to):
		goal = _cell_reaching(to, goal)
	if start < 0 or goal < 0:
		return PackedVector2Array()
	var goal_x := goal % N
	@warning_ignore("integer_division")
	var goal_z := goal / N
	var came := {start: start}
	var cost := {start: 0.0}
	var heap: Array[Vector2] = [Vector2(0.0, start)]   # (estimation, case)
	var done := {}
	var expanded := 0
	while not heap.is_empty() and expanded < max_cells:
		var c := int(_pop(heap).y)
		if done.has(c):
			continue
		if c == goal:
			var cells := PackedInt32Array([c])
			while c != start:
				c = came[c]
				cells.append(c)
			var out := PackedVector2Array()
			# La case de départ est gardée si l'on en est loin du centre et qu'elle
			# n'est pas derrière nous.
			for i in range(cells.size() - 1, -1, -1):
				out.append(data.cell_pos(cells[i]))
			if out.size() > 1 and (out[1] - from).dot(out[0] - from) <= 0.0:
				out.remove_at(0)
			if data.index_at(to.x, to.y) == goal:
				out.append(to)
			else:
				# Case du point demandé impraticable : on le rejoint depuis la voisine,
				# s'il est libre (approche des caisses au ras d'une maison).
				var beside := data.cell_pos(goal)
				out.append(beside)
				if _reaches(beside, to):
					out.append(to)
			return out
		done[c] = true
		expanded += 1
		var m := _moves[c]
		for k in 8:
			if not m & (1 << k):
				continue
			var n := c + _offsets[k]
			var g: float = cost[c] + (1.0 if k < 4 else 1.41421)
			if done.has(n) or g >= cost.get(n, INF):
				continue
			cost[n] = g
			came[n] = c
			var dx := absi(n % N - goal_x)
			@warning_ignore("integer_division")
			var dz := absi(n / N - goal_z)
			_push(heap, Vector2(g + maxi(dx, dz) + 0.41421 * mini(dx, dz), n))
	return PackedVector2Array()


## La case praticable la plus proche d'où l'on rejoint « to » tout droit ; sinon « otherwise ».
func _cell_reaching(to: Vector2, otherwise: int) -> int:
	var c := data.index_at(to.x, to.y)
	var span := ceili(END_REACH / CELL) + 1
	var best := otherwise
	var best_d := INF
	for dz in range(-span, span + 1):
		for dx in range(-span, span + 1):
			var n := c + dz * N + dx
			if not is_walkable(n) or _gate_field[n] < 0:
				continue
			var dist := data.cell_pos(n).distance_squared_to(to)
			if dist < best_d and _reaches(data.cell_pos(n), to):
				best_d = dist
				best = n
	return best


## « to », hors de la grille praticable, est-il libre et joignable tout droit depuis
## « from », centre d'une case voisine ?
func _reaches(from: Vector2, to: Vector2) -> bool:
	if from.distance_to(to) > END_REACH:
		return false
	var cell := data.index_at(to.x, to.y)
	var height := data.height_at(to.x, to.y)
	return _blocked[cell] != 1 and height >= -IslandData.MAX_WADE \
			and absf(height - data.height_at(from.x, from.y)) \
					<= IslandData.MAX_WALK_SLOPE * maxf(from.distance_to(to), 0.5) \
			and homes.is_free(to.x, to.y) and homes.walk_clear(from, to, true) \
			and not Homes._across_wall(data, from, to) and _rails_clear(from, to)


func _push(heap: Array[Vector2], item: Vector2) -> void:
	var i := heap.size()
	heap.append(item)
	while i > 0:
		var up := (i - 1) >> 1
		if heap[up].x <= item.x:
			break
		heap[i] = heap[up]
		i = up
	heap[i] = item


func _pop(heap: Array[Vector2]) -> Vector2:
	var top := heap[0]
	var last: Vector2 = heap.pop_back()
	var size := heap.size()
	if size > 0:
		var i := 0
		while true:
			var child := i * 2 + 1
			if child >= size:
				break
			if child + 1 < size and heap[child + 1].x < heap[child].x:
				child += 1
			if heap[child].x >= last.x:
				break
			heap[i] = heap[child]
			i = child
		heap[i] = last
	return top


## Vrai si la ligne droite ne traverse que des pas permis. Contre une maison ou dedans,
## les murs exacts remplacent la grille.
func straight_clear(from: Vector2, to: Vector2) -> bool:
	var cell := data.index_at(from.x, from.y)
	var beside := homes.touch[cell] == 1
	if _walk[cell] == 0 and _blocked[cell] != 2:
		return false
	if decks.touches(cell) or decks.touches(data.index_at(to.x, to.y)):
		if not _rails_clear(from, to):
			return false
	var count := ceili(from.distance_to(to))
	for i in range(1, count + 1):
		var p := from.lerp(to, float(i) / count)
		var n := data.index_at(p.x, p.y)
		if n == cell:
			continue
		beside = beside or homes.touch[n] == 1
		if _blocked[n] == 2:
			if _walk[cell] == 0 and _blocked[cell] != 2:
				return false
		elif _blocked[cell] == 2:
			if _walk[n] == 0:
				return false
		elif not can_step(cell, n):
			return false
		cell = n
	return not beside or homes.walk_clear(from, to, true)
