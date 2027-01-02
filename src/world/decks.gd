extends RefCounted
## Hauteurs praticables au-dessus du sol (deck_plan.gd) vues par la simulation et les bots :
## où l'on marche, ce qui bloque, ce qui arrête les flèches, et comment monter.

const IslandData := preload("res://src/world/island_data.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const CountrysideCatalog := preload("res://src/world/countryside_catalog.gd")

const HASH := 32.0
const BODY := 0.35    ## rayon d'un combattant
const KNEE := 0.5
const HEAD := 1.8
const STEP := 0.7     ## un plancher plus haut que cela au-dessus des pieds n'est pas le sien
const ON := 0.8       ## écart de hauteur en deçà duquel on est « dessus »
const OFF_LINK := 0.15       ## m : au-delà, on n'est plus sur le passage
const REACHED := 0.12        ## m : un point plus proche est atteint, on vise plus loin
const LINE_STEP := 0.1       ## pas de vérification d'une ligne sur un plancher
const ON_STEPS := 0.2  ## au-delà du plancher du rez-de-chaussée : sur les marches
const RAISED := 0.8   ## au-delà, au-dessus du relief : en hauteur
const DROP := 0.9     ## un bot ne descend pas de plus que cela d'un pas
const JOIN := 1.6     ## points de passage de deux pans voisins reliés
const NEAR := 0.6     ## à cette distance d'un passage, un bot le suit

var list: Array[Dictionary] = []
var clusters := {}    ## clé -> {nodes, links, entries}
## Par case de la grille de l'île : 1 si un plan (élargi du corps) peut la toucher. Presque
## partout 0 : on répond alors tout de suite.
var touch := PackedByteArray()
var _cells := {}
var _data: IslandData


func setup(data: IslandData) -> void:
	_data = data
	list.clear()
	clusters.clear()
	_cells.clear()
	touch.resize(IslandData.N * IslandData.N)
	touch.fill(0)
	for k in data.buildings.size():
		var b := data.buildings[k]
		var plan := DeckPlan.make(b)
		if plan.is_empty():
			continue
		var key: String = "v%d" % b.ring if b.has("ring") else "b%d" % k
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var hard: Array[AABB] = []
		var rays: Array[AABB] = []
		for rail: Dictionary in plan.rails:
			hard.append(rail.box)
			if not rail.get("open", false):
				rays.append(rail.box)
		for floor_part: Dictionary in plan.floors:
			if floor_part.box.size.y > 0.0:
				rays.append(floor_part.box)
		for ramp: Dictionary in plan.ramps:
			rays.append_array(DeckPlan.steps(ramp))
		var deck := {"index": k, "key": key, "xf": xf, "inv": xf.affine_inverse(), "plan": plan,
				"hard": hard, "rays": rays, "bounds": _bounds(rays).grow(0.01)}
		list.append(deck)
		_mark(deck)
		_register(deck)
		_join(key, xf, plan)
	_lay_planks()


## Les passerelles des marais : chaque tronçon est un plancher où l'on marche.
func _lay_planks() -> void:
	var box := plank_box()
	var plan := {"floors": [{"box": box, "draw": "boardwalk"}], "rails": [], "ramps": [], "roofs": [],
			"nodes": [], "links": [], "entries": []}
	for k in _data.details.size():
		var item := _data.details[k]
		if item.kind != "plank":
			continue
		var xf := Transform3D(Basis(Vector3.UP, item.rot), item.pos)
		var rays: Array[AABB] = [box]
		var hard: Array[AABB] = []
		var deck := {"index": _data.buildings.size() + k, "key": "planks", "xf": xf,
				"inv": xf.affine_inverse(), "plan": plan, "hard": hard, "rays": rays,
				"bounds": box.grow(0.01)}
		# Pas dans « list » : ce sont les ouvrages des bâtiments, et leur « index » en est un.
		_mark(deck)
		_register(deck)


## Un tronçon de passerelle, autour de sa position.
static func plank_box() -> AABB:
	var planks: Dictionary = CountrysideCatalog.SWAMP.planks
	var half: Vector2 = planks.half
	return AABB(Vector3(-half.x, planks.bottom, -half.y),
			Vector3(half.x * 2.0, planks.top - planks.bottom, half.y * 2.0))


## Boîte qui contient toutes les autres.
static func _bounds(boxes: Array[AABB]) -> AABB:
	var out := AABB() if boxes.is_empty() else boxes[0]
	for box in boxes:
		out = out.merge(box)
	return out


## Note les cases que le plan peut toucher.
func _mark(deck: Dictionary) -> void:
	var zone := Rect2()
	var parts: Array[Rect2] = []
	for part: Dictionary in deck.plan.floors + deck.plan.rails:
		var box: AABB = part.box
		parts.append(Rect2(box.position.x, box.position.z, box.size.x, box.size.z))
	for ramp: Dictionary in deck.plan.ramps:
		parts.append(Rect2(ramp.x0, ramp.z0, ramp.x1 - ramp.x0, ramp.z1 - ramp.z0))
	for pan: Dictionary in deck.plan.roofs:
		parts.append(pan.area)
	for k in parts.size():
		zone = parts[k] if k == 0 else zone.merge(parts[k])
	# Demi-diagonale d'une case : au-delà, elle ne peut pas toucher le plan.
	zone = zone.grow(BODY + IslandData.CELL * 0.7072)
	var middle: Vector3 = deck.xf * Vector3(zone.get_center().x, 0, zone.get_center().y)
	var reach := zone.size.length() * 0.5 + IslandData.CELL
	var low := _data.index_at(middle.x - reach, middle.z - reach)
	var high := _data.index_at(middle.x + reach, middle.z + reach)
	const N := IslandData.N
	@warning_ignore("integer_division")
	for iz in range(low / N, high / N + 1):
		for ix in range(low % N, high % N + 1):
			var at := _data.cell_pos(iz * N + ix)
			var local: Vector3 = deck.inv * Vector3(at.x, 0, at.y)
			if zone.has_point(Vector2(local.x, local.z)):
				touch[iz * N + ix] = 1
	# La même zone vue de l'île : hors de ce rectangle, le plan est écarté sans calcul.
	var area: AABB = deck.xf * AABB(Vector3(zone.position.x, 0, zone.position.y),
			Vector3(zone.size.x, 0, zone.size.y))
	deck.area = Rect2(area.position.x, area.position.z, area.size.x, area.size.z)


func _register(deck: Dictionary) -> void:
	var reach := 0.0
	for part: Dictionary in deck.plan.floors + deck.plan.rails:
		var box: AABB = part.box
		for p: Vector3 in [box.position, box.end]:
			reach = maxf(reach, Vector2(p.x, p.z).length())
	for ramp: Dictionary in deck.plan.ramps:
		for x: float in [ramp.x0, ramp.x1]:
			for z: float in [ramp.z0, ramp.z1]:
				reach = maxf(reach, Vector2(x, z).length())
	for pan: Dictionary in deck.plan.roofs:
		var area: Rect2 = pan.area
		for corner: Vector2 in [area.position, area.end]:
			reach = maxf(reach, Vector2(corner.x, corner.y).length())
	reach += 2.0
	var at: Vector3 = deck.xf.origin
	for cx in range(floori((at.x - reach) / HASH), floori((at.x + reach) / HASH) + 1):
		for cz in range(floori((at.z - reach) / HASH), floori((at.z + reach) / HASH) + 1):
			var cell := Vector2i(cx, cz)
			if not _cells.has(cell):
				_cells[cell] = []
			_cells[cell].append(deck)


## Ajoute les passages d'un plan à son ensemble et les relie à ceux des voisins.
func _join(key: String, xf: Transform3D, plan: Dictionary) -> void:
	if not clusters.has(key):
		clusters[key] = {"nodes": PackedVector3Array(), "links": [], "entries": []}
	var c: Dictionary = clusters[key]
	var nodes: PackedVector3Array = c.nodes
	var base := nodes.size()
	for local: Vector3 in plan.nodes:
		var p := xf * local
		for k in nodes.size(): # y compris ceux du même plan au même endroit
			if absf(nodes[k].y - p.y) < 0.3 and nodes[k].distance_to(p) < JOIN:
				c.links.append(Vector2i(k, nodes.size()))
		nodes.append(p)
	c.nodes = nodes
	for link: Vector2i in plan.links:
		c.links.append(link + Vector2i(base, base))
	for k: int in plan.entries:
		c.entries.append(base + k)


## Un plan peut-il toucher cette case de la grille de l'île ?
func touches(cell: int) -> bool:
	return touch[cell] == 1


func _near(x: float, z: float) -> Array:
	if touch[_data.index_at(x, z)] == 0:
		return []
	return _cells.get(Vector2i(floori(x / HASH), floori(z / HASH)), [])


static func _inside(box: AABB, x: float, z: float, grow := 0.0) -> bool:
	return x >= box.position.x - grow and x <= box.end.x + grow \
			and z >= box.position.z - grow and z <= box.end.z + grow


static func _ramp_y(ramp: Dictionary, x: float) -> float:
	return lerpf(ramp.y0, ramp.y1, clampf((x - ramp.x0) / (ramp.x1 - ramp.x0), 0.0, 1.0))


## [hauteur, plan, matière] du plus haut plancher que des pieds à « from » peuvent occuper
## ici ; matière : le « draw » du plan, « roof » sur un toit.
func _surface(x: float, z: float, from: float) -> Array:
	var best := NAN
	var found := {}
	var draw := ""
	var here := Vector2(x, z)
	for deck: Dictionary in _near(x, z):
		if not (deck.area as Rect2).has_point(here):
			continue
		var local: Vector3 = deck.inv * Vector3(x, 0, z)
		var base: float = deck.xf.origin.y
		for part: Dictionary in deck.plan.floors:
			var box: AABB = part.box
			var h := base + box.end.y
			if h <= from + STEP and (is_nan(best) or h > best) and _inside(box, local.x, local.z):
				best = h
				found = deck
				draw = part.draw
		for ramp: Dictionary in deck.plan.ramps:
			if local.x < ramp.x0 or local.x > ramp.x1 or local.z < ramp.z0 or local.z > ramp.z1:
				continue
			var h := base + _ramp_y(ramp, local.x)
			if h <= from + STEP and (is_nan(best) or h > best):
				best = h
				found = deck
				draw = ramp.draw
		for pan: Dictionary in deck.plan.roofs:
			if not RoofPlan.covers(pan, local.x, local.z):
				continue
			var h := base + RoofPlan.height(pan, local.x, local.z)
			if h <= from + STEP and (is_nan(best) or h > best):
				best = h
				found = deck
				draw = "roof"
	return [best, found, draw]


## Hauteur du plancher ou de la marche sous des pieds à « from » ; NAN s'il n'y en a pas.
func height(x: float, z: float, from: float) -> float:
	if touch[_data.index_at(x, z)] == 0: # le cas courant
		return NAN
	return _surface(x, z, from)[0]


## Matière du plancher sous les pieds à cette position ; « » si l'on n'est sur aucun.
func material(pos: Vector3) -> String:
	var found := _surface(pos.x, pos.z, pos.y)
	return found[2] if absf(found[0] - pos.y) < ON else ""


## L'ensemble (« » : aucun) sur lequel se tient quelqu'un à cette position.
func holds(pos: Vector3) -> String:
	if touch[_data.index_at(pos.x, pos.z)] == 0:
		return ""
	var found := _surface(pos.x, pos.z, pos.y)
	return found[1].key if not found[1].is_empty() and absf(found[0] - pos.y) < ON else ""


## Sur un plancher et nettement au-dessus du relief.
func raised(pos: Vector3) -> bool:
	return touch[_data.index_at(pos.x, pos.z)] == 1 \
			and pos.y - _data.height_at(pos.x, pos.z) > RAISED and holds(pos) != ""


## Une position qui passerait à travers un toit : de dessus à dessous entre les murs (on
## ne tombe pas dans une maison), ou de sous le toit à dessus. Un bout hors du débord est
## ramené au point où le pas franchit le bord : on n'entre pas par la tranche.
func through_roof(from: Vector3, to: Vector3) -> bool:
	var seen := {}
	for deck: Dictionary in _near(from.x, from.z) + _near(to.x, to.z):
		if seen.has(deck.index) or deck.plan.roofs.is_empty():
			continue
		seen[deck.index] = true
		var a: Vector3 = deck.inv * from
		var b: Vector3 = deck.inv * to
		var indoors: bool = deck.plan.wings.any(func(w: Dictionary) -> bool:
				return (w.rect as Rect2).has_point(Vector2(b.x, b.z)))
		for pan: Dictionary in deck.plan.roofs:
			var part := _within_pan(a, b, pan)
			if part.is_empty():
				continue
			var p: Vector3 = part[0]
			var q: Vector3 = part[1]
			var was_over := p.y >= RoofPlan.height(pan, p.x, p.z) - STEP
			var is_over := q.y >= RoofPlan.height(pan, q.x, q.z) - STEP
			if was_over and not is_over and indoors:
				return true
			if is_over and not was_over:
				return true
	return false


## Les deux bouts de la part du pas a-b qui est au-dessus ou au-dessous du pan (débords
## compris) ; vide s'il le manque.
static func _within_pan(a: Vector3, b: Vector3, pan: Dictionary) -> Array[Vector3]:
	var enter := 0.0
	var leave := 1.0
	var from := Vector2(a.x, a.z)
	var step := Vector2(b.x, b.z) - from
	var outline: PackedVector2Array = pan.outline
	for k in outline.size():
		var corner := outline[k]
		var edge := outline[(k + 1) % outline.size()] - corner
		# Dedans : edge.cross(p - corner) >= 0.
		var at := edge.cross(from - corner) + RoofPlan.EDGE * edge.length()
		var gain := edge.cross(step)
		if is_zero_approx(gain):
			if at < 0.0:
				return []
		elif gain > 0.0:
			enter = maxf(enter, -at / gain)
		else:
			leave = minf(leave, -at / gain)
	if enter > leave:
		return []
	return [a.lerp(b, enter), a.lerp(b, leave)]


## Rien de dur ici pour un corps dont les pieds sont à la hauteur « level » ?
func is_free(x: float, z: float, level: float) -> bool:
	var here := Vector2(x, z)
	for deck: Dictionary in _near(x, z):
		if not (deck.area as Rect2).has_point(here):
			continue
		var local: Vector3 = deck.inv * Vector3(x, 0, z)
		var feet: float = level - deck.xf.origin.y
		for box: AABB in deck.hard:
			if box.position.y < feet + HEAD and box.end.y > feet + KNEE and _inside(box, local.x, local.z, BODY):
				return false
		for ramp: Dictionary in deck.plan.ramps:
			if local.x < ramp.x0 - BODY or local.x > ramp.x1 + BODY or local.z < ramp.z0 - BODY \
					or local.z > ramp.z1 + BODY:
				continue
			if ramp.base < feet + HEAD and _ramp_y(ramp, local.x) > feet + KNEE:
				return false
	return true


## Comme is_free le long d'un segment au sol, sans échantillonnage : un muret plus
## mince qu'un pas n'est pas manqué.
func segment_free(a: Vector3, b: Vector3) -> bool:
	var seen := {}
	var span := Rect2(a.x, a.z, 0.0, 0.0).expand(Vector2(b.x, b.z))
	for cx in range(floori(minf(a.x, b.x) / HASH), floori(maxf(a.x, b.x) / HASH) + 1):
		for cz in range(floori(minf(a.z, b.z) / HASH), floori(maxf(a.z, b.z) / HASH) + 1):
			for deck: Dictionary in _cells.get(Vector2i(cx, cz), []):
				if not span.intersects(deck.area, true) or seen.has(deck.index):
					continue
				seen[deck.index] = true
				var from: Vector3 = deck.inv * a
				var to: Vector3 = deck.inv * b
				var feet := minf(from.y, to.y)
				from.y = 0.0
				to.y = 0.0
				for box: AABB in deck.hard:
					if box.position.y < feet + HEAD and box.end.y > feet + KNEE \
							and not _clip(box.position.x, box.position.z, box.end.x, box.end.z, from, to).is_empty():
						return false
				for ramp: Dictionary in deck.plan.ramps:
					if ramp.base >= feet + HEAD:
						continue
					for p: Vector3 in _clip(ramp.x0, ramp.z0, ramp.x1, ramp.z1, from, to):
						if _ramp_y(ramp, p.x) > feet + KNEE:
							return false
	return true


## Les deux bouts de la part du segment (à y = 0) dans ce rectangle élargi du corps ;
## vide s'il le manque.
static func _clip(x0: float, z0: float, x1: float, z1: float, from: Vector3, to: Vector3) -> Array:
	var zone := AABB(Vector3(x0 - BODY, -1.0, z0 - BODY), Vector3(x1 - x0 + BODY * 2.0, 2.0, z1 - z0 + BODY * 2.0))
	var first: Variant = from if zone.has_point(from) else zone.intersects_segment(from, to)
	if first == null:
		return []
	var last: Variant = to if zone.has_point(to) else zone.intersects_segment(to, from)
	return [first, first if last == null else last]


## Fraction du segment avant un plancher, un muret ou une marche ; 1 s'il n'y en a pas.
func ray_hit(a: Vector3, b: Vector3) -> float:
	var best := 1.0
	var seen := {}
	for cx in range(floori(minf(a.x, b.x) / HASH), floori(maxf(a.x, b.x) / HASH) + 1):
		for cz in range(floori(minf(a.z, b.z) / HASH), floori(maxf(a.z, b.z) / HASH) + 1):
			for deck: Dictionary in _cells.get(Vector2i(cx, cz), []):
				if seen.has(deck.index) or deck.rays.is_empty():
					continue
				seen[deck.index] = true
				var from: Vector3 = deck.inv * a
				var to: Vector3 = deck.inv * b
				var bounds: AABB = deck.bounds
				if not bounds.has_point(from) and bounds.intersects_segment(from, to) == null:
					continue
				for box: AABB in deck.rays:
					if box.has_point(from):
						return 0.0
					var hit: Variant = box.intersects_segment(from, to)
					if hit != null:
						best = minf(best, from.distance_to(hit) / from.distance_to(to))
	return best


# --- Chemins des bots -------------------------------------------------------

## Comment aller de « from » vers « to » quand il faut monter ou descendre :
## {} rien de spécial ; {"to": point au sol à rejoindre d'abord} ; {"step": prochain point,
## à suivre en ligne droite}.
func route(from: Vector3, to: Vector3) -> Dictionary:
	var mine := holds(from)
	var goal := holds(to)
	var up := mine != "" and from.y - _data.height_at(from.x, from.z) > RAISED
	var goal_up := goal != "" and to.y - _data.height_at(to.x, to.z) > RAISED
	var key := mine
	if goal_up and (not up or mine == goal):
		key = goal
	elif not up and not goal_up:
		# Sur les premières marches, ou au pied d'un rempart : la grille ne sait pas en sortir.
		if mine == "" or (_data.blocked[_data.index_at(from.x, from.z)] != 1
				and from.y - _data.height_at(from.x, from.z) < ON_STEPS):
			return {}
	if not clusters.has(key): # une passerelle : la grille suffit
		return {}
	var c: Dictionary = clusters[key]
	if c.links.is_empty(): # un toit sans caisses : aucun chemin pour un bot
		return {}
	var nodes: PackedVector3Array = c.nodes
	var inward := goal_up and goal == key
	var cost := PackedFloat32Array()
	cost.resize(nodes.size())
	cost.fill(INF)
	var last := Vector2i(-1, -1)
	if inward:
		last = _closest(c, to)[0]
		cost[last.x] = nodes[last.x].distance_to(to)
		cost[last.y] = nodes[last.y].distance_to(to)
	else:
		if c.entries.is_empty():
			return {}
		for k: int in c.entries:
			if not up and nodes[k].distance_to(from) < 0.7:
				return {}
			cost[k] = Vector2(nodes[k].x - to.x, nodes[k].z - to.z).length()
	_spread(c, cost)
	var close := _closest(c, from)
	if mine != key and close[1] > NEAR:
		var best := -1
		for k: int in c.entries:
			if best < 0 or nodes[k].distance_to(from) + cost[k] < nodes[best].distance_to(from) + cost[best]:
				best = k
		return {} if best < 0 else {"to": Vector2(nodes[best].x, nodes[best].z)}
	var target := Vector3.INF
	var score := INF
	for link: Vector2i in c.links:
		var on := Geometry3D.get_closest_point_to_segment(from, nodes[link.x], nodes[link.y])
		if on.distance_to(from) > float(close[1]) + 0.15:
			continue
		if inward and link == last and from.distance_to(to) < score:
			score = from.distance_to(to)
			target = to
		for k: int in [link.x, link.y]:
			var far := nodes[k].distance_to(from)
			# À coût égal, le plus loin : on ne piétine pas sur un point atteint.
			if far > REACHED and far + cost[k] - far * 0.001 < score:
				score = far + cost[k] - far * 0.001
				target = nodes[k]
	if target == Vector3.INF:
		return {}
	# Écarté du passage (poussé, roulade) : la ligne droite accrochait le coin d'un escalier et
	# le bot restait figé là-haut. Il se replace d'abord sur le passage.
	if float(close[1]) > OFF_LINK and not _walkable(from, target):
		var link: Vector2i = close[0]
		target = Geometry3D.get_closest_point_to_segment(from, nodes[link.x], nodes[link.y])
		# Déjà au-dessus (l'escalier passe un peu plus bas que ses pieds) : il suit le passage jusqu'au
		# bout, sinon un garde attendrait là pour toujours.
		if Vector2(target.x - from.x, target.z - from.z).length() < REACHED:
			var ahead := func(k: int) -> float: return nodes[k].distance_to(from) + cost[k]
			target = nodes[link.x if ahead.call(link.x) < ahead.call(link.y) else link.y]
	return {"step": Vector2(target.x, target.z)}


## La ligne droite au sol de a vers b reste-t-elle sur des appuis libres ?
func _walkable(a: Vector3, b: Vector3) -> bool:
	var y := a.y
	var count := maxi(ceili(Vector2(b.x - a.x, b.z - a.z).length() / LINE_STEP), 1)
	for k in range(1, count + 1):
		var p := a.lerp(b, float(k) / count)
		var deck := height(p.x, p.z, y)
		if is_nan(deck):
			continue
		y = deck
		if not is_free(p.x, p.z, y):
			return false
	return true


## [passage le plus proche de p, sa distance].
static func _closest(c: Dictionary, p: Vector3) -> Array:
	var best := Vector2i(0, 0)
	var dist := INF
	var nodes: PackedVector3Array = c.nodes
	for link: Vector2i in c.links:
		var d := Geometry3D.get_closest_point_to_segment(p, nodes[link.x], nodes[link.y]).distance_to(p)
		if d < dist:
			dist = d
			best = link
	return [best, dist]


## Coût depuis chaque point jusqu'à l'arrivée (quelques dizaines de points au plus).
static func _spread(c: Dictionary, cost: PackedFloat32Array) -> void:
	var nodes: PackedVector3Array = c.nodes
	var changed := true
	while changed:
		changed = false
		for link: Vector2i in c.links:
			var d := nodes[link.x].distance_to(nodes[link.y])
			if cost[link.x] + d < cost[link.y] - 0.001:
				cost[link.y] = cost[link.x] + d
				changed = true
			elif cost[link.y] + d < cost[link.x] - 0.001:
				cost[link.x] = cost[link.y] + d
				changed = true
