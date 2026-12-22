extends RefCounted
## Plan des bâtiments où l'on entre : murs percés, porte, meubles, points de butin.
## Une seule description pour la simulation, les bots, la collision et l'affichage.
## Repère local : porte du côté +z, sol du terrain à y = 0.

const KINDS := ["hut", "house", "manor"]
const FLOOR := 0.1           ## dessus du plancher
const SILL := 1.1            ## bas des fenêtres : on tire par-dessus, on n'y passe pas
const DOOR_OUT := 2.0        ## point d'approche, devant la porte
const DOOR_IN := 1.0         ## point d'arrivée, derrière la porte
const PORCH := 3.6           ## devant la porte, espace gardé libre par le générateur
const ITEM_GAP := 2.3        ## du butin à la face extérieure des murs : hors de portée du dehors
const STYLE := {
	"hut": {"wall": 0.25, "door_w": 1.5, "door_h": 2.2, "window_h": 0.8, "roof": 0.95},
	"house": {"wall": 0.3, "door_w": 1.6, "door_h": 2.4, "window_h": 0.95, "roof": 0.85},
	"manor": {"wall": 0.45, "door_w": 2.0, "door_h": 2.8, "window_h": 1.3, "roof": 0.95},
}


static func enterable(kind: String) -> bool:
	return kind in KINDS


## {door_x, door_w, door_h, wall, rise, walls: Array[AABB], windows: Array[Dictionary],
## furniture: Array[Dictionary] ({kind, box, face}), spots: PackedVector2Array, hearth: Vector3}
static func make(b: Dictionary) -> Dictionary:
	var kind: String = b.kind
	var style: Dictionary = STYLE[kind]
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var t: float = style.wall
	var door_x := -hx * 0.25 if kind == "hut" else 0.0
	var windows: Array[Dictionary] = []
	var columns: Array = {"hut": [0.55], "house": [-0.6, 0.6], "manor": [-0.6, 0.6]}[kind]
	for u: float in columns:
		windows.append({"side": 0, "at": u * hx})
	for u: float in {"hut": [], "house": [-0.6], "manor": [-0.6, 0.0]}[kind]:
		windows.append({"side": 1, "at": u * hx})
	windows.append({"side": 2, "at": hz * 0.3 if kind == "house" else 0.0})
	if kind != "manor":
		windows.append({"side": 3, "at": hz * 0.25})
	for w in windows:
		w.w = 1.0
		w.lo = SILL
		w.hi = SILL + float(style.window_h)
	var walls: Array[AABB] = []
	for side in 4:
		# Façade et dos sur toute la longueur ; les côtés s'arrêtent à leurs faces internes.
		var half := hx if side < 2 else hz - t
		var holes: Array[Dictionary] = []
		if side == 0:
			holes.append({"at": door_x, "w": style.door_w, "lo": -1.0, "hi": style.door_h})
		for w in windows:
			if w.side == side:
				holes.append(w)
		for r in _pierced(half, s.y, holes):
			var box: AABB
			match side:
				0: box = AABB(Vector3(r.position.x, r.position.y, hz - t), Vector3(r.size.x, r.size.y, t))
				1: box = AABB(Vector3(r.position.x, r.position.y, -hz), Vector3(r.size.x, r.size.y, t))
				2: box = AABB(Vector3(hx - t, r.position.y, r.position.x), Vector3(t, r.size.y, r.size.x))
				3: box = AABB(Vector3(-hx, r.position.y, r.position.x), Vector3(t, r.size.y, r.size.x))
			walls.append(box)
	var out := {"door_x": door_x, "door_w": style.door_w, "door_h": style.door_h, "wall": t,
			"rise": hz * float(style.roof), "walls": walls, "windows": windows}
	_furnish(out, kind, hx - t, hz - t)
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
static func _furnish(plan: Dictionary, kind: String, ix: float, iz: float) -> void:
	var list: Array[Dictionary] = []
	match kind:
		"hut":
			_put(list, "bed", -ix, -iz, 2.1, 0.55, 1.0)
			_put(list, "hearth", ix - 1.3, -iz, 1.1, 1.1, 0.7)
			_put(list, "barrel", ix - 0.75, iz - 0.75, 0.7, 0.9, 0.7)
		"house":
			_put(list, "hearth", ix - 2.3, -iz, 1.5, 1.3, 0.8)
			_put(list, "bed", -ix, -iz, 1.1, 0.55, 2.1)
			_put(list, "table", ix - 1.0, -0.9, 1.0, 0.8, 1.8)
			_put(list, "chest", -ix, iz - 0.7, 1.1, 0.6, 0.7)
			_put(list, "barrel", ix - 0.75, iz - 0.75, 0.7, 0.9, 0.7)
		"manor":
			_put(list, "hearth", -ix, -1.0, 0.9, 1.6, 2.0)
			_put(list, "table", ix - 1.2, -1.6, 1.2, 0.8, 3.2)
			_put(list, "bed", -ix, -iz, 1.3, 0.6, 2.2)
			_put(list, "shelf", ix - 1.9, -iz, 1.8, 2.1, 0.45)
			_put(list, "chest", -ix, iz - 0.8, 1.2, 0.65, 0.8)
			_put(list, "barrel", ix - 0.8, iz - 0.8, 0.75, 0.95, 0.75)
	plan.furniture = list
	for item in list:
		if item.kind == "hearth":
			var box: AABB = item.box
			plan.hearth = box.get_center()
			plan.hearth_side = 3 if kind == "manor" else 1


static func _put(list: Array[Dictionary], kind: String, x: float, z: float, w: float, h: float,
		d: float) -> void:
	list.append({"kind": kind, "box": AABB(Vector3(x, FLOOR, z), Vector3(w, h, d))})
