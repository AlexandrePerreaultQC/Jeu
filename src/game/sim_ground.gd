extends RefCounted
## Sol de la simulation : hauteurs, cases libres, lignes de vue.

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const Homes := preload("res://src/world/homes.gd")
const Decks := preload("res://src/world/decks.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const Massif := preload("res://src/world/massif.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const Obstacles := preload("res://src/game/obstacles.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")

const HASH := 64.0           ## côté des cases de recherche des bâtiments
const DEPTH := 6.0           ## fondations sous le pied d'un bâtiment
const WALK_SAMPLE := 0.3     ## pas d'échantillonnage d'une marche
const SIGHT_STEP := 2.0      ## pas d'échantillonnage du relief
const GATE_OPEN_X := 3.2     ## demi-ouverture des portes, comme à l'affichage
const GATE_OPEN_H := 8.0
const GATE_DOOR := Vector2(1.35, 1.85) ## battants fermés dans l'arche, comme à l'affichage

const CLAIM_SMALL := 3.0     ## en deçà, une boîte est un décor, pas un mur
const CLAIM_SKIN := 0.6      ## ce que les boîtes dépassent parfois de la collision affichée
const BRUSH := 0.5            ## autour du milieu du corps : le sol qu'il peut toucher (m)
const BRUSH_UNDER := 0.5      ## et jusqu'à combien sous ses pieds
const BRUSH_SIDES := 8        ## côtés regardés
const COVER_HASH := 16.0
const COVER_SHARE := 0.8      ## part du rayon d'une cachette où l'on est bien caché
## Cachettes : liste de l'île, rayon à l'échelle 1, et si elle couvre un homme debout.
const COVERS := {
	"bushes": {"radius": IslandData.BUSH_RADIUS, "standing": true},
	"grass": {"radius": IslandData.GRASS_RADIUS, "standing": false},
	"crops": {"radius": IslandData.CROP_RADIUS, "standing": true},
}

var gates_open := false
var dragon_open := false     ## la porte du sentier du dragon (dragon_plan.gd) est ouverte
var homes := Homes.new()     ## bâtiments où l'on entre
var decks := Decks.new()     ## escaliers, remparts, étages
var obstacles := Obstacles.new() ## troncs, rochers et décor que bots et bêtes contournent

var _data: IslandData
var _hall_y := NAN            ## sol de la salle du trône (throne_hall.gd), NAN sans donjon
var _hall_walls := ThroneHall.walls()
var _hall_claims := ThroneHall.shrunk_walls(CLAIM_SKIN)
var _bridges: Array[Dictionary] = []
var _boxes := {}             ## Vector2i -> Array des bâtiments proches
var _turrets: Array[Dictionary] = [] ## tours rondes du château
var _fields := {}            ## Vector2i (HASH) -> Array des champs proches {inv, half, top}
var _covers := {}            ## sorte -> (Vector2i -> Array de Vector3 : x, z, rayon)
## Par case de l'île : 1 si aucune maison, aucun plancher ni aucun pont ne peut la toucher.
## Le sol y est le relief seul : on répond sans rien chercher (la plupart des pas).
var _plain := PackedByteArray()
# Dernière marche calculée : le pas est jugé (can_move) puis fait, avec les mêmes bouts.
var _walk_from := Vector3.INF
var _walk_to := Vector2.INF
var _walk_end := 0.0


func setup(data: IslandData) -> void:
	_data = data
	_hall_y = NAN
	_walk_from = Vector3.INF
	_bridges.clear()
	_boxes.clear()
	_fields.clear()
	_turrets = data.round_towers()
	homes.setup(data)
	decks.setup(data)
	obstacles.setup(data)
	_covers.clear()
	for sort: String in COVERS:
		var cells := {}
		_covers[sort] = cells
		for patch: Dictionary in data.get(sort):
			var r: float = float(COVERS[sort].radius) * patch.scale * COVER_SHARE
			var p: Vector3 = patch.pos
			for cx in range(floori((p.x - r) / COVER_HASH), floori((p.x + r) / COVER_HASH) + 1):
				for cz in range(floori((p.z - r) / COVER_HASH), floori((p.z + r) / COVER_HASH) + 1):
					var key := Vector2i(cx, cz)
					if not cells.has(key):
						cells[key] = []
					cells[key].append(Vector3(p.x, p.z, r))
	for b in data.bridges:
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var low: Vector2 = data.bridge_ramp(b, -1.0)
		var high: Vector2 = data.bridge_ramp(b, 1.0)
		_bridges.append({"inv": xf.affine_inverse(), "half": b.length * 0.5, "low": low,
				"high": high, "y": b.pos.y, "rise": b.rise, "x": b.pos.x, "z": b.pos.z,
				"reach": b.length * 0.5 + maxf(low.x, high.x) + IslandData.BRIDGE_HALF_WIDTH})
	for index in data.buildings.size():
		var b: Dictionary = data.buildings[index]
		if b.kind == "field":
			_add_field(b, CropPlan.CROPS[CropPlan.sort_of(data, index)].height)
			continue
		if b.kind == "town_tower" or b.kind == "castle_tower" or BuildingPlan.enterable(b.kind) \
				or BuildingPlan.is_prop(b.kind) or DeckPlan.CoastDecks.makes(b.kind):
			# Les tours de rempart et les ouvrages de la côte : voir decks, celles du château : _turrets.
			continue
		if b.kind == "castle_keep":
			_hall_y = b.pos.y
			continue
		var box := {"inv": Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse(),
				"size": b.size, "gate": b.kind == "castle_gate"}
		var radius: float = Vector2(b.size.x, b.size.z).length() * 0.5
		for cx in range(floori((b.pos.x - radius) / HASH), floori((b.pos.x + radius) / HASH) + 1):
			for cz in range(floori((b.pos.z - radius) / HASH), floori((b.pos.z + radius) / HASH) + 1):
				var key := Vector2i(cx, cz)
				if not _boxes.has(key):
					_boxes[key] = []
				_boxes[key].append(box)
	_mark_plain()


func _add_field(b: Dictionary, top: float) -> void:
	var field := {"inv": Transform2D(-b.rot, Vector2(b.pos.x, b.pos.z)).affine_inverse(),
			"half": Vector2(b.size.x, b.size.z) * 0.5, "top": top}
	var radius: float = field.half.length()
	for cx in range(floori((b.pos.x - radius) / HASH), floori((b.pos.x + radius) / HASH) + 1):
		for cz in range(floori((b.pos.z - radius) / HASH), floori((b.pos.z + radius) / HASH) + 1):
			_fields.get_or_add(Vector2i(cx, cz), []).append(field)


## Des cultures bouchent-elles la vue entre ces deux points ? Pas les murs ni le relief : voir
## line_clear. Les flèches, elles, passent.
func crops_between(a: Vector3, b: Vector3) -> bool:
	var from := Vector2(a.x, a.z)
	var to := Vector2(b.x, b.z)
	var length := from.distance_to(to)
	if length < CropPlan.THICK:
		return false
	for cx in range(floori(minf(a.x, b.x) / HASH), floori(maxf(a.x, b.x) / HASH) + 1):
		for cz in range(floori(minf(a.z, b.z) / HASH), floori(maxf(a.z, b.z) / HASH) + 1):
			for field: Dictionary in _fields.get(Vector2i(cx, cz), []):
				var start: Vector2 = field.inv * from
				var way: Vector2 = field.inv * to - start
				var enter := 0.0
				var leave := 1.0
				for axis in 2:
					var half: float = field.half[axis]
					if absf(way[axis]) < 0.0001:
						if absf(start[axis]) > half:
							leave = -1.0
						continue
					var t0: float = (-half - start[axis]) / way[axis]
					var t1: float = (half - start[axis]) / way[axis]
					enter = maxf(enter, minf(t0, t1))
					leave = minf(leave, maxf(t0, t1))
				if (leave - enter) * length < CropPlan.THICK:
					continue
				var p := a.lerp(b, (enter + leave) * 0.5)
				if p.y < _data.height_at(p.x, p.z) + float(field.top):
					return true
	return false


## Range les cases où il n'y a que le relief (voir « _plain »).
func _mark_plain() -> void:
	const N := IslandData.N
	_plain.resize(N * N)
	for i in N * N:
		_plain[i] = 0 if homes.touch[i] == 1 or decks.touches(i) else 1
	for b in _bridges:
		var reach: float = b.reach + IslandData.CELL
		var low := _data.index_at(b.x - reach, b.z - reach)
		var high := _data.index_at(b.x + reach, b.z + reach)
		@warning_ignore("integer_division")
		for iz in range(low / N, high / N + 1):
			for ix in range(low % N, high % N + 1):
				_plain[iz * N + ix] = 0


## Dans le feuillage d'un buisson ?
func in_bush(pos: Vector3) -> bool:
	return _in(pos, "bushes")


## Dans une cachette qui couvre cette posture ?
func in_cover(pos: Vector3, crouched: bool) -> bool:
	for sort: String in COVERS:
		if (crouched or COVERS[sort].standing) and _in(pos, sort):
			return true
	return false


## Cachettes d'un homme accroupi autour d'un point : x, z, rayon. Une cachette à cheval sur
## deux cases peut revenir deux fois.
func covers_near(pos: Vector2, reach: float) -> Array[Vector3]:
	var found: Array[Vector3] = []
	for sort: String in COVERS:
		var cells: Dictionary = _covers[sort]
		for cx in range(floori((pos.x - reach) / COVER_HASH), floori((pos.x + reach) / COVER_HASH) + 1):
			for cz in range(floori((pos.y - reach) / COVER_HASH), floori((pos.y + reach) / COVER_HASH) + 1):
				for patch: Vector3 in cells.get(Vector2i(cx, cz), []):
					if pos.distance_squared_to(Vector2(patch.x, patch.y)) <= reach * reach:
						found.append(patch)
	return found


func _in(pos: Vector3, sort: String) -> bool:
	var near: Variant = _covers[sort].get(
			Vector2i(floori(pos.x / COVER_HASH), floori(pos.z / COVER_HASH)))
	if near == null:
		return false
	for patch: Vector3 in near:
		var dx := pos.x - patch.x
		var dz := pos.z - patch.y
		if dx * dx + dz * dz < patch.z * patch.z:
			return absf(pos.y - _data.height_at(pos.x, pos.z)) < 1.0
	return false


## Relief, plancher d'une maison, ou tablier et rampes de pont. from : hauteur des pieds, pour
## compter aussi les escaliers, remparts et étages ; sans elle, on reste au rez-de-chaussée.
func ground_y(x: float, z: float, from := NAN) -> float:
	if _plain[_data.index_at(x, z)] == 1:
		return _data.height_at(x, z)
	var h := _low_y(x, z)
	if not is_nan(from):
		var deck := decks.height(x, z, from)
		if not is_nan(deck):
			h = maxf(h, deck)
	return h


func _low_y(x: float, z: float) -> float:
	var h := _data.height_at(x, z)
	if homes.touch[_data.index_at(x, z)] == 1:
		var home := homes.at(x, z)
		if not home.is_empty():
			return maxf(h, home.floor_y)
	var bridge := _bridge_y(x, z)
	return h if is_nan(bridge) else maxf(h, bridge)


func on_bridge(x: float, z: float) -> bool:
	return not is_nan(_bridge_y(x, z))


## Hauteur du pont en (x, z), NAN hors des ponts.
func _bridge_y(x: float, z: float) -> float:
	for b in _bridges:
		if absf(x - b.x) > b.reach or absf(z - b.z) > b.reach:
			continue
		var local: Vector3 = b.inv * Vector3(x, b.y, z)
		if absf(local.z) > IslandData.BRIDGE_HALF_WIDTH:
			continue
		var over: float = absf(local.x) - b.half
		if over <= 0.0:
			return b.y + BridgeCatalog.arch(b.rise, local.x / b.half)
		var ramp: Vector2 = b.low if local.x < 0.0 else b.high
		if over <= ramp.x:
			return b.y + ramp.y * over / ramp.x
	return NAN


## Hauteur des pieds après avoir marché de « from » à « to » : suivie par petits pas, car le
## pas d'un bot endormi (1,5 m) saute plusieurs marches.
func walk_y(from: Vector3, to: Vector3) -> float:
	# Arrivée sur le relief seul : la hauteur ne dépend pas du chemin.
	if _plain[_data.index_at(to.x, to.z)] == 1:
		return _data.height_at(to.x, to.z)
	var goal := Vector2(to.x, to.z)
	if from == _walk_from and goal == _walk_to:
		return _walk_end
	var y := from.y
	var count := maxi(ceili(Vector2(to.x - from.x, to.z - from.z).length() / WALK_SAMPLE), 1)
	for k in range(1, count + 1):
		var p := from.lerp(to, float(k) / count)
		y = ground_y(p.x, p.z, y)
	_walk_from = from
	_walk_to = goal
	_walk_end = y
	return y


## Ce qui porte un joueur annoncé ici : le sol, ou un escalier ou un plancher sur le bord
## duquel repose sa capsule, le centre au-dessus du vide (pile de caisses, par exemple).
func support_y(x: float, z: float, from: float) -> float:
	var best := ground_y(x, z, from)
	for side: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		var deck := decks.height(x + side.x * Decks.BODY, z + side.y * Decks.BODY, from)
		if not is_nan(deck):
			best = maxf(best, deck)
	# Le sol exact de la montagne a des parois à pic : le corps pose sur leur arête, son milieu au-dessus du vide.
	if _data.peak_box.has_point(Vector2(x, z)):
		best = maxf(best, minf(_around(x, z), from))
	return best


## Le corps touche-t-il une paroi ou le bord d'un rocher, son milieu au-dessus du vide ? Il y frotte ou s'y appuie.
func brushes(pos: Vector3) -> bool:
	return _around(pos.x, pos.z) > pos.y - BRUSH_UNDER


## Le plus haut du sol que touche un corps qui se tient là.
func _around(x: float, z: float) -> float:
	var best := -INF
	for k in BRUSH_SIDES:
		var side := Vector2.from_angle(TAU * k / BRUSH_SIDES) * BRUSH
		best = maxf(best, _data.surface_at(x + side.x, z + side.y))
	return best


## y : hauteur des pieds ; sans elle, au niveau du sol.
func is_free(x: float, z: float, y := NAN) -> bool:
	var limit := IslandData.HALF - 4.0
	if absf(x) > limit or absf(z) > limit:
		return false
	var i := _data.index_at(x, z)
	if _plain[i] == 1 and _data.blocked[i] != 1:
		return _data.height_at(x, z) >= -IslandData.MAX_WADE
	var feet := _data.height_at(x, z) if is_nan(y) else y
	if decks.touches(i):
		var deck := decks.height(x, z, feet)
		if not is_nan(deck) and absf(deck - feet) < Decks.ON:
			return decks.is_free(x, z, deck) # sur un escalier ou un plancher
		if not decks.is_free(x, z, _data.height_at(x, z)):
			return false
	if gates_open and (_in_gateway(x, z) or ThroneHall.in_doorway(x, z)):
		return true
	# La case entière : la grille l'a bloquée d'après son coin, le point peut en déborder.
	if dragon_open and (DragonPlan.in_gate(_data.dragon, Vector2(x, z))
			or DragonPlan.in_gate(_data.dragon, _data.cell_pos(i))):
		return true
	if not is_nan(_bridge_y(x, z)):
		return true
	if _data.blocked[i] == 1 or (homes.touch[i] == 1 and not homes.is_free(x, z)):
		return false
	return _data.height_at(x, z) >= -IslandData.MAX_WADE


## Pas de `from` à `to` : arrivée libre, et aucun mur de maison enjambé (le pas d'un
## bot endormi fait 1,5 m).
func can_move(from: Vector3, to: Vector3) -> bool:
	if decks.raised(from): # en hauteur, un bot ne saute pas dans le vide
		var y := from.y
		var count := maxi(ceili(Vector2(to.x - from.x, to.z - from.z).length() / WALK_SAMPLE), 1)
		for k in range(1, count + 1):
			var p := from.lerp(to, float(k) / count)
			var next := ground_y(p.x, p.z, y)
			if absf(next - y) >= Decks.DROP or not is_free(p.x, p.z, next):
				return false
			y = next
		return true
	if not is_free(to.x, to.z, walk_y(from, to)):
		return false
	if homes.touch[_data.index_at(from.x, from.z)] == 0 and homes.touch[_data.index_at(to.x, to.z)] == 0:
		return true
	return homes.walk_clear(Vector2(from.x, from.z), Vector2(to.x, to.z))


## Passage d'une des quatre portes.
func _in_gateway(x: float, z: float) -> bool:
	var across := minf(absf(x), absf(z))
	var out := maxf(absf(x), absf(z))
	return across <= GATE_OPEN_X and out >= 49.0 and out <= 61.0


## Le pas d'un bot ou d'une bête, dévié autour des troncs, des rochers et du décor. S'il n'y a
## pas la place de passer (contre un mur), le pas reste celui qu'on demandait : jamais coincé.
func around(from: Vector3, to: Vector3, girth := 0.0, turn := 1.0) -> Vector3:
	var flat := Vector2(to.x, to.z)
	var p := obstacles.deflect(Vector2(from.x, from.z), flat, girth, turn)
	if p == flat or decks.raised(from): # en hauteur, rien de tout cela ne gêne
		return to
	var next := Vector3(p.x, to.y, p.y)
	return next if can_move(from, next) else to


## Ni relief ni boîte exacte de bâtiment entre les deux ; les arbres ne comptent pas.
func line_clear(a: Vector3, b: Vector3) -> bool:
	return ray_hit(a, b) >= 1.0


## Un mur, une porte close ou un rempart barre-t-il ce trait ? Pour juger les positions des
## joueurs : sans le relief ni le petit décor (on grimpe sur un puits), et avec les grandes
## boîtes rentrées de CLAIM_SKIN (tests/claims_test.gd veille aux faux refus).
func wall_between(a: Vector3, b: Vector3) -> bool:
	return ray_hit(a, b, true) < 1.0


## Fraction du segment parcourue avant le premier obstacle ; 1 s'il n'y en a pas.
## « walls » : seulement les murs (voir wall_between).
func ray_hit(a: Vector3, b: Vector3, walls := false) -> float:
	var length := a.distance_to(b)
	if length < 0.001:
		return 1.0
	var best := 1.0
	var steps := 0 if walls else ceili(length / SIGHT_STEP)
	var skin := CLAIM_SKIN if walls else 0.0
	for k in range(1, steps + 1):
		var t := float(k) / steps
		var p := a.lerp(b, t)
		if _data.height_at(p.x, p.z) > p.y:
			best = float(k - 1) / steps
			break
	const SPAN := IslandData.CASTLE_HALF + 8.0 # au-delà, aucune tour ronde
	if minf(a.x, b.x) < SPAN and maxf(a.x, b.x) > -SPAN and minf(a.z, b.z) < SPAN and maxf(a.z, b.z) > -SPAN:
		for turret in _turrets:
			best = minf(best, _hit_turret(turret, a, b))
	best = minf(best, homes.ray_hit(a, b, not walls))
	best = minf(best, decks.ray_hit(a, b))
	best = minf(best, _hit_hall(a, b, walls))
	if not walls: # comme le relief : on ne juge pas les positions là-dessus
		best = minf(best, Massif.ray_hit(_data, a, b))
	var end := a.lerp(b, best)
	for cx in range(floori(minf(a.x, end.x) / HASH), floori(maxf(a.x, end.x) / HASH) + 1):
		for cz in range(floori(minf(a.z, end.z) / HASH), floori(maxf(a.z, end.z) / HASH) + 1):
			var list: Variant = _boxes.get(Vector2i(cx, cz))
			if list == null:
				continue
			for box: Dictionary in list:
				var inv: Transform3D = box.inv
				var from := inv * a
				var to := inv * b
				var size: Vector3 = box.size
				if walls and minf(size.x, size.z) < CLAIM_SMALL:
					continue
				var thin := maxf(size.z - skin * 2.0, size.z * 0.5)
				if box.gate and (gates_open or walls):
					# Deux piédroits et le linteau ; le passage est libre, ou barré par les
					# seuls battants, au fond de l'arche.
					var side := size.x * 0.5 - GATE_OPEN_X
					for s: float in [-size.x * 0.5, GATE_OPEN_X]:
						best = minf(best, _hit_box(AABB(Vector3(s, -DEPTH, -size.z * 0.5),
								Vector3(side, size.y + DEPTH, size.z)), from, to))
					best = minf(best, _hit_box(AABB(Vector3(-GATE_OPEN_X, GATE_OPEN_H, -size.z * 0.5),
							Vector3(GATE_OPEN_X * 2.0, size.y - GATE_OPEN_H, size.z)), from, to))
					if not gates_open:
						best = minf(best, _hit_box(AABB(Vector3(-GATE_OPEN_X, -DEPTH, GATE_DOOR.x),
								Vector3(GATE_OPEN_X * 2.0, GATE_OPEN_H + DEPTH, GATE_DOOR.y - GATE_DOOR.x)),
								from, to))
				else:
					var wide := maxf(size.x - skin * 2.0, size.x * 0.5)
					best = minf(best, _hit_box(AABB(Vector3(-wide * 0.5, -DEPTH, -thin * 0.5),
							Vector3(wide, size.y + DEPTH, thin)), from, to))
	return best


## Les murs de la salle du trône, et sa porte tant qu'elle est close.
func _hit_hall(a: Vector3, b: Vector3, walls: bool) -> float:
	const SPAN := ThroneHall.OUTER
	if is_nan(_hall_y) or minf(a.x, b.x) > SPAN or maxf(a.x, b.x) < -SPAN \
			or minf(a.z, b.z) > SPAN or maxf(a.z, b.z) < -SPAN:
		return 1.0
	var from := a - Vector3.UP * _hall_y
	var to := b - Vector3.UP * _hall_y
	var skin := CLAIM_SKIN if walls else 0.0
	var best := 1.0
	for box in (_hall_claims if walls else _hall_walls):
		best = minf(best, _hit_box(box, from, to))
	if not gates_open: # elle couvre aussi ce que les pans voisins perdent en rentrant
		var door := ThroneHall.door()
		best = minf(best, _hit_box(AABB(door.position - Vector3(skin, 0.0, 0.0),
				door.size + Vector3(skin * 2.0, 0.0, 0.0)), from, to))
	return best


## Comme _hit_box, pour un cylindre vertical.
func _hit_turret(turret: Dictionary, a: Vector3, b: Vector3) -> float:
	var m: Vector2 = Vector2(a.x, a.z) - turret.pos
	var d := Vector2(b.x - a.x, b.z - a.z)
	var top: float = turret.top
	var radius: float = turret.radius
	var c := m.length_squared() - radius * radius
	var enter := 0.0
	var leave := 1.0
	if d.length_squared() > 0.000001:
		var half := m.dot(d)
		var disc := half * half - d.length_squared() * c
		if disc < 0.0:
			return 1.0
		enter = maxf((-half - sqrt(disc)) / d.length_squared(), 0.0)
		leave = minf((-half + sqrt(disc)) / d.length_squared(), 1.0)
	elif c > 0.0:
		return 1.0
	if enter > leave:
		return 1.0
	if lerpf(a.y, b.y, enter) <= top:
		return enter
	# Passe au-dessus du mur, mais peut plonger dedans avant de ressortir.
	return (top - a.y) / (b.y - a.y) if lerpf(a.y, b.y, leave) < top else 1.0


func _hit_box(box: AABB, from: Vector3, to: Vector3) -> float:
	if box.has_point(from):
		return 0.0
	var hit: Variant = box.intersects_segment(from, to)
	if hit == null:
		return 1.0
	return from.distance_to(hit) / from.distance_to(to)
