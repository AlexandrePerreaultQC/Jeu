extends RefCounted
## Plan des bâtiments où l'on entre : murs percés, porte, meubles, points de butin.
## Une seule description pour la simulation, les bots, la collision et l'affichage.
## Repère local : porte du côté +z, sol du terrain à y = 0.

const HomeCatalog := preload("res://src/world/home_catalog.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")

const FLOOR := 0.1           ## dessus du plancher
const SILL := 1.1            ## bas des fenêtres : on tire par-dessus, on n'y passe pas
const DOOR_OUT := 2.0        ## point d'approche, devant la porte
const DOOR_IN := 1.0         ## point d'arrivée, derrière la porte
const PORCH := 3.6           ## devant la porte, espace gardé libre par le générateur
const ITEM_GAP := 2.3        ## du butin à la face extérieure des murs : hors de portée du dehors
const WINDOW_W := 1.0
const UPPER_SILL := 0.9       ## bas des fenêtres de l'étage, au-dessus de son plancher


static func enterable(kind: String) -> bool:
	return HomeCatalog.HOMES.has(kind)


## Décor plein d'un lieu (tas de rondins, chevalet) : une seule boîte, aux mêmes
## dimensions pour la simulation et à l'écran.
static func is_prop(kind: String) -> bool:
	return PlaceCatalog.PROPS.has(kind)


static func prop_box(b: Dictionary) -> AABB:
	var s: Vector3 = b.size
	return AABB(Vector3(-s.x * 0.5, 0.0, -s.z * 0.5), s)


## Côté par lequel s'ouvre un coffre : le petit côté tourné vers la pièce.
static func chest_front(box: AABB) -> Vector3:
	var c := box.get_center()
	if box.size.x >= box.size.z:
		return Vector3(0, 0, -1.0 if c.z > 0.0 else 1.0)
	return Vector3(-1.0 if c.x > 0.0 else 1.0, 0, 0)


## {door_x, door_w, door_h, wall, rise, walls: Array[AABB], windows: Array[Dictionary],
## furniture: Array[Dictionary] ({kind, box}), spots: PackedVector2Array ; avec un âtre seulement :
## hearth: Vector3, hearth_side}
static func make(b: Dictionary) -> Dictionary:
	var style: Dictionary = HomeCatalog.HOMES[b.kind]
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var t: float = style.wall
	var door_x: float = hx * style.door_at
	var windows: Array[Dictionary] = []
	for side in 4:
		for u: float in style[["front", "back", "right", "left"][side]]:
			windows.append({"side": side, "at": u * (hx if side < 2 else hz), "w": WINDOW_W,
					"lo": SILL, "hi": SILL + float(style.window_h)})
	var split := s.y ## hauteur du plancher de l'étage, s'il y en a un
	if style.has("upstairs"):
		split = style.upstairs
		for w: Dictionary in windows.duplicate():
			windows.append({"side": w.side, "at": w.at, "w": w.w, "lo": split + UPPER_SILL,
					"hi": split + UPPER_SILL + float(style.window_h) * 0.8})
	var walls: Array[AABB] = []
	for side in 4:
		# Façade et dos sur toute la longueur ; les côtés s'arrêtent à leurs faces internes.
		var half := hx if side < 2 else hz - t
		var holes: Array[Dictionary] = []
		var high: Array[Dictionary] = [] # fenêtres de l'étage
		if side == 0:
			holes.append({"at": door_x, "w": style.door_w, "lo": -1.0, "hi": style.door_h})
		for w in windows:
			if w.side == side:
				(high if w.lo > split else holes).append(w)
		var rects := _pierced(half, split, holes)
		if split < s.y:
			var raised: Array[Dictionary] = []
			for w in high:
				raised.append({"at": w.at, "w": w.w, "lo": w.lo - split, "hi": w.hi - split})
			for r in _pierced(half, s.y - split, raised):
				rects.append(Rect2(r.position + Vector2(0, split), r.size))
		for r in rects:
			var box: AABB
			match side:
				0: box = AABB(Vector3(r.position.x, r.position.y, hz - t), Vector3(r.size.x, r.size.y, t))
				1: box = AABB(Vector3(r.position.x, r.position.y, -hz), Vector3(r.size.x, r.size.y, t))
				2: box = AABB(Vector3(hx - t, r.position.y, r.position.x), Vector3(t, r.size.y, r.size.x))
				3: box = AABB(Vector3(-hx, r.position.y, r.position.x), Vector3(t, r.size.y, r.size.x))
			walls.append(box)
	var out := {"door_x": door_x, "door_w": style.door_w, "door_h": style.door_h, "wall": t,
			"rise": hz * float(style.roof), "walls": walls, "windows": windows}
	out.hearth_side = style.get("hearth_side", 0) # 0 : pas d'âtre
	out.furniture = _furnish(style.furniture, Vector2(hx - t, hz - t))
	for item: Dictionary in out.furniture:
		if item.kind == "hearth":
			out.hearth = item.box.get_center()
	# Le butin reste au milieu : on ne l'attrape pas à travers un mur.
	var lx := maxf(hx - ITEM_GAP, 0.3)
	var lz := maxf(hz - ITEM_GAP, 0.3)
	out.spots = PackedVector2Array([Vector2(-lx, 0), Vector2(lx, 0), Vector2(0, -lz), Vector2(lx * 0.5, lz)])
	return out


## Rectangles pleins (x le long du mur, y en hauteur) d'un mur percé.
static func _pierced(half: float, height: float, holes: Array[Dictionary]) -> Array[Rect2]:
	holes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at < b.at)
	var out: Array[Rect2] = []
	var x := -half
	for hole in holes:
		var x0: float = hole.at - hole.w * 0.5
		var x1: float = hole.at + hole.w * 0.5
		if x0 > x:
			out.append(Rect2(x, 0, x0 - x, height))
		if hole.lo > 0.0:
			out.append(Rect2(x0, 0, hole.w, hole.lo))
		out.append(Rect2(x0, hole.hi, hole.w, height - hole.hi))
		x = x1
	if half > x:
		out.append(Rect2(x, 0, half - x, height))
	return out


## Meubles le long des murs seulement : le milieu de la pièce reste libre pour se
## battre, et pour que les bots y marchent en ligne droite.
static func _furnish(items: Array, inner: Vector2) -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	for item: Array in items:
		var at: Vector2 = item[1] * inner + item[2]
		list.append({"kind": item[0], "box": AABB(Vector3(at.x, FLOOR, at.y), item[3])})
	return list
