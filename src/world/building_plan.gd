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
const TENT_STEPS: Array[float] = [0.0, 0.9, 1.35, 1.8] ## hauteurs des marches d'une tente


static func enterable(kind: String) -> bool:
	return HomeCatalog.HOMES.has(kind)


## Décor plein d'un lieu (tas de rondins, chevalet) : une seule boîte, aux mêmes
## dimensions pour la simulation et à l'écran.
static func is_prop(kind: String) -> bool:
	return PlaceCatalog.PROPS.has(kind)


static func prop_box(b: Dictionary) -> AABB:
	var s: Vector3 = b.size
	return AABB(Vector3(-s.x * 0.5, 0.0, -s.z * 0.5), s)


## {door_x, door_z (face extérieure du mur de la porte), door_w, door_h, wall, rise (du plus
## haut faîte au-dessus des murs), split (haut du rez-de-chaussée), wings: Array[Dictionary]
## ({rect: Rect2 (x, z), floors, axis, eave}), walls: Array[AABB], faces: Array[Dictionary],
## corners: Array[Dictionary], windows, roof (roof_pans), gables, furniture (rez-de-chaussée),
## above (meubles de l'étage) : Array[Dictionary] ({kind, box, front}), spots: PackedVector2Array,
## nodes: PackedVector2Array (passages entre les ailes, le premier derrière la porte) ; avec un
## âtre seulement : hearth: Vector3, hearth_side}
static func make(b: Dictionary) -> Dictionary:
	var style: Dictionary = HomeCatalog.HOMES[b.kind]
	if style.has("blocks"):
		return _site(style)
	var s: Vector3 = b.size
	var t: float = style.wall
	var split := float(style.upstairs) if style.has("upstairs") else s.y
	var wings := _wings(style, s, split)
	var out := {"door_w": style.door_w, "door_h": style.door_h, "wall": t, "split": split,
			"wings": wings, "hearth_side": style.get("hearth_side", 0)} # 0 : pas d'âtre
	out.furniture = _furnish(style.furniture, wings, t, FLOOR)
	out.above = _furnish(style.get("above", []), wings, t, split)
	for item: Dictionary in out.furniture:
		if item.kind == "hearth":
			out.hearth = item.box.get_center()
	# Le contour de chaque niveau : le rez-de-chaussée, puis l'étage.
	var faces: Array[Dictionary] = _faces(wings, 1, 0.0, split)
	if split < s.y:
		faces.append_array(_faces(wings, 2, split, s.y))
	_door(out, faces, style)
	_windows(out, faces, style, split)
	var walls: Array[AABB] = []
	var corners: Array[Dictionary] = []
	for face in faces:
		_wall_boxes(face, t, walls, corners)
	out.faces = faces
	out.walls = walls
	out.corners = corners
	out.windows = []
	for face in faces:
		out.windows.append_array(face.windows)
	_roof(out, style, s.y)
	_places(out, t)
	return out


## La porte seule (x, z de la face extérieure), sans le reste du plan : le générateur la
## demande pour chaque emplacement essayé.
static func door_of(kind: String, size: Vector3) -> Vector2:
	var style: Dictionary = HomeCatalog.HOMES[kind]
	if style.has("blocks"):
		var site := _site(style) # à ciel ouvert : rien à calculer
		return Vector2(site.door_x, site.door_z)
	var split := float(style.upstairs) if style.has("upstairs") else size.y
	var out := {}
	_door(out, _faces(_wings(style, size, split), 1, 0.0, split), style)
	return Vector2(out.door_x, out.door_z)


## Les pans du toit d'une maison, dans son repère (x le long, z vers la façade, sol à y = 0) :
## c'est la seule description, lue par le dessin et par la collision. Chaque pan est un
## polygone plan et convexe : {corners: PackedVector3Array (dans le sens direct vu du dessus),
## eave: hauteur du bord des murs (le débord descend un peu plus bas), ridge: hauteur du
## faîte, from, to: bouts du pan entier de l'aile le long du faîte, pitch: pente (m par m), wing, side (+1 ou -1), axis (faîte le long de x : 0, de z :
## 1), mid: place du faîte en travers, reach: du faîte au bord du débord}. La hauteur du pan
## en (x, z) est pan_height(pan, x, z). Vide pour un lieu à ciel ouvert.
static func roof_pans(b: Dictionary) -> Array:
	return make(b).roof


static func pan_height(pan: Dictionary, x: float, z: float) -> float:
	var q := z if pan.axis == 0 else x
	return pan.ridge - pan.pitch * pan.side * (q - pan.mid)


## Les ailes du catalogue, en mètres.
static func _wings(style: Dictionary, s: Vector3, split: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var half := Vector2(s.x, s.z) * 0.5
	var lines: Array = style.get("wings", [[-1.0, -1.0, 1.0, 1.0, 2 if style.has("upstairs") else 1, 0]])
	for line: Array in lines:
		var lo := Vector2(line[0], line[1]) * half
		var hi := Vector2(line[2], line[3]) * half
		out.append({"rect": Rect2(lo, hi - lo), "floors": line[4], "axis": line[5],
				"eave": s.y if line[4] >= 2 or split >= s.y else split})
	return out


## Dans une aile (bord compris) ?
static func _inside(wings: Array[Dictionary], p: Vector2, floors: int) -> bool:
	for wing in wings:
		var r: Rect2 = wing.rect
		if wing.floors >= floors and p.x > r.position.x and p.x < r.end.x and p.y > r.position.y and p.y < r.end.y:
			return true
	return false


## Sens « le long » et « vers le dehors » de chaque côté : +z, -z, +x, -x.
const NORMALS: Array[Vector2] = [Vector2(0, 1), Vector2(0, -1), Vector2(1, 0), Vector2(-1, 0)]


## Les pans de mur extérieurs d'un niveau : le bord de la réunion des ailes qui le portent.
## {side, wing, from, to (le long du mur), line (position du mur en travers), lo, hi (hauteurs),
## ends (-1 : coin rentrant, 0 : le mur continue, 1 : coin sortant, pour chaque bout)}
static func _faces(wings: Array[Dictionary], floors: int, lo: float, hi: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for w in wings.size():
		if wings[w].floors < floors:
			continue
		var r: Rect2 = wings[w].rect
		for side in 4:
			var across := 1 if side < 2 else 0
			var along := 1 - across
			var line: float = (r.end if side % 2 == 0 else r.position)[across]
			var spans := [Vector2(r.position[along], r.end[along])]
			# Ce qu'une aile voisine recouvre n'est pas un mur : on y passe.
			for o in wings.size():
				var other: Rect2 = wings[o].rect
				if o == w or wings[o].floors < floors \
						or not is_equal_approx((other.position if side % 2 == 0 else other.end)[across], line):
					continue
				var kept := []
				for span: Vector2 in spans:
					if other.position[along] > span.x + 0.01:
						kept.append(Vector2(span.x, minf(span.y, other.position[along])))
					if other.end[along] < span.y - 0.01:
						kept.append(Vector2(maxf(span.x, other.end[along]), span.y))
				spans = kept
			for span: Vector2 in spans:
				if span.y - span.x < 0.05:
					continue
				var ends: Array[int] = []
				for k in 2:
					var beyond := Vector2.ZERO
					beyond[along] = span[k] + (0.01 if k == 1 else -0.01)
					beyond[across] = line
					var n: Vector2 = NORMALS[side] * 0.01
					if _inside(wings, beyond + n, floors):
						ends.append(-1)
					else:
						ends.append(0 if _inside(wings, beyond - n, floors) else 1)
				out.append({"side": side, "wing": w, "from": span.x, "to": span.y, "line": line,
						"lo": lo, "hi": minf(hi, float(wings[w].eave)), "ends": ends,
						"windows": [], "door": false})
	return out


## La porte : sur la plus longue façade du corps principal.
static func _door(out: Dictionary, faces: Array[Dictionary], style: Dictionary) -> void:
	var front := {}
	for face in faces:
		if face.side == 0 and face.wing == 0 and face.lo == 0.0 \
				and (front.is_empty() or face.to - face.from > front.to - front.from):
			front = face
	front.door = true
	out.door_x = (front.from + front.to) * 0.5 + (front.to - front.from) * 0.5 * float(style.door_at)
	out.door_z = front.line
	front.door_hole = {"at": out.door_x, "w": style.door_w, "lo": -1.0, "hi": style.door_h}


## Fenêtres : aux places du catalogue (maisons d'un seul rectangle), sinon réparties.
static func _windows(out: Dictionary, faces: Array[Dictionary], style: Dictionary, split: float) -> void:
	var high := float(style.window_h)
	for face in faces:
		var upper: bool = face.lo > 0.0
		var lo: float = split + UPPER_SILL if upper else SILL
		var hi: float = lo + (high * 0.8 if upper else high)
		if hi > face.hi - 0.15:
			continue
		var at: Array[float] = []
		var from: float = face.from
		var to: float = face.to
		var mid := (from + to) * 0.5
		if style.has("front"):
			for u: float in style[["front", "back", "right", "left"][face.side]]:
				at.append(mid + u * (to - from) * 0.5)
		elif to - from >= 2.4:
			var count := maxi(roundi((to - from - 0.8) / float(style.window_gap)), 1)
			for k in count:
				var x := from + (k + 0.5) * (to - from) / count
				if _window_fits(out, style, face, x, lo):
					at.append(x)
		for x in at:
			face.windows.append({"side": face.side, "at": x, "w": WINDOW_W, "lo": lo, "hi": hi,
					"line": face.line})


## Une fenêtre répartie évite la porte, l'âtre, les hauts meubles, les coins et, à l'étage,
## le toit d'une aile basse.
static func _window_fits(out: Dictionary, style: Dictionary, face: Dictionary, x: float, lo: float) -> bool:
	var side: int = face.side
	if x - face.from < 0.95 or face.to - x < 0.95:
		return false
	var p := Vector2(x, face.line) if side < 2 else Vector2(face.line, x)
	if face.lo > 0.0:
		if style.get("banner", false) and side == 0 and face.wing == 0 and absf(x - float(out.door_x)) < 1.4:
			return false # la bannière
		return not _inside(out.wings, p + NORMALS[side] * 0.3, 1)
	if face.door and absf(x - float(out.door_x)) < float(out.door_w) * 0.5 + 1.0:
		return false
	for item: Dictionary in out.furniture:
		var box: AABB = item.box
		if box.end.y > lo + 0.2 and box.grow(0.3).has_point(Vector3(p.x, box.get_center().y, p.y) \
				- Vector3(NORMALS[side].x, 0, NORMALS[side].y) * (float(out.wall) + 0.1)):
			return false
	return true


## Les boîtes d'un pan de mur percé, et ses coins sortants (montants, pierres d'angle).
static func _wall_boxes(face: Dictionary, t: float, walls: Array[AABB], corners: Array[Dictionary]) -> void:
	var side: int = face.side
	var holes: Array[Dictionary] = []
	if face.door:
		holes.append(face.door_hole)
	for w: Dictionary in face.windows:
		holes.append({"at": w.at, "w": w.w, "lo": w.lo - face.lo, "hi": w.hi - face.lo})
	var spans := _pierced(face.from, face.to, face.hi - face.lo, holes)
	for k in spans.size():
		spans[k] = Rect2(spans[k].position + Vector2(0, face.lo), spans[k].size)
	face.spans = spans
	# Les murs en x vont jusqu'au bout et comblent les coins rentrants ; les murs en z
	# s'arrêtent à la face interne des premiers.
	var from: float = face.from
	var to: float = face.to
	if side < 2:
		if face.ends[0] == -1:
			from -= t
		if face.ends[1] == -1:
			to += t
	else:
		if face.ends[0] == 1:
			from += t
		if face.ends[1] == 1:
			to -= t
	var inward: float = face.line - (t if side % 2 == 0 else 0.0)
	for r in spans:
		var x0: float = from if is_equal_approx(r.position.x, face.from) else r.position.x
		var x1: float = to if is_equal_approx(r.end.x, face.to) else r.end.x
		x0 = clampf(x0, from, to)
		x1 = clampf(x1, from, to)
		if x1 - x0 < 0.001:
			continue
		if side < 2:
			walls.append(AABB(Vector3(x0, r.position.y, inward), Vector3(x1 - x0, r.size.y, t)))
		else:
			walls.append(AABB(Vector3(inward, r.position.y, x0), Vector3(t, r.size.y, x1 - x0)))
	if side < 2:
		return
	for k in 2:
		if face.ends[k] == 1:
			corners.append({"at": Vector2(face.line, face.from if k == 0 else face.to),
					"out": Vector2(NORMALS[side].x, -1.0 if k == 0 else 1.0), "lo": face.lo, "hi": face.hi})


## Toits : un à deux pans par aile. Aux raccords, seul reste ce qui dépasse des autres
## toits (les noues d'un toit en L). plan.gables : les pignons {side, at: Vector2 (milieu, sur
## la face du mur), half, base, rise}.
static func _roof(out: Dictionary, style: Dictionary, height: float) -> void:
	var wings: Array[Dictionary] = out.wings
	var pitch: float = style.roof
	var over: float = style.overhang
	var pans: Array[Dictionary] = []
	var gables: Array[Dictionary] = []
	var ridges: Array[Dictionary] = []
	for w in wings.size():
		var wing: Dictionary = wings[w]
		var r: Rect2 = wing.rect
		var axis: int = wing.axis
		var across := 1 - axis
		var mid: float = r.get_center()[across]
		var half: float = r.size[across] * 0.5
		var eave: float = wing.eave
		var ends := [r.position[axis], r.end[axis]] # bords des pans
		var ridge := ends.duplicate()              # bouts du faîte
		var open := [false, false]                 # pignon visible à ce bout
		for k in 2:
			var sign_k := 1.0 if k == 1 else -1.0
			var beyond := Vector2.ZERO
			beyond[axis] = ends[k] + sign_k * 0.05
			beyond[across] = mid
			var next := {}
			for o in wings.size():
				if o != w and (wings[o].rect as Rect2).has_point(beyond):
					next = wings[o]
			if not next.is_empty() and next.eave >= eave - 0.01:
				if next.axis != axis and is_equal_approx(next.eave, eave):
					# Le toit pénètre dans le voisin jusqu'à son faîte.
					var other: Rect2 = next.rect
					ends[k] = other.get_center()[axis]
					ridge[k] = (other.position if k == 1 else other.end)[axis] \
							+ sign_k * minf(half, other.size[axis] * 0.5)
			else:
				open[k] = true
				ends[k] += sign_k * over
				ridge[k] = ends[k]
				var at := Vector2.ZERO
				at[axis] = r.end[axis] if k == 1 else r.position[axis]
				at[across] = mid
				var side := (2 if k == 1 else 3) if axis == 0 else (0 if k == 1 else 1)
				gables.append({"wing": w, "side": side, "at": at, "half": half, "base": eave,
						"rise": half * pitch})
		var top := eave + half * pitch
		var reach := half + over
		var from := minf(ends[0], ends[1])
		var to := maxf(ends[0], ends[1])
		for side: float in [1.0, -1.0]:
			var lo := Vector2.ZERO
			var hi := Vector2.ZERO
			lo[axis] = from
			hi[axis] = to
			lo[across] = mid if side > 0.0 else mid - reach
			hi[across] = mid + reach if side > 0.0 else mid
			pans.append({"wing": w, "side": side, "axis": axis, "mid": mid, "reach": reach,
					"eave": eave, "ridge": top, "pitch": pitch, "from": from, "to": to,
					"poly": PackedVector2Array([lo, Vector2(hi.x, lo.y), hi, Vector2(lo.x, hi.y)])})
		ridges.append({"wing": w, "axis": axis, "mid": mid, "from": ridge[0], "to": ridge[1],
				"eave": eave, "ridge": top, "reach": reach, "open": open})
	var roof: Array[Dictionary] = []
	for pan in pans:
		var pieces: Array = [pan.poly]
		for other in pans:
			if other.wing == pan.wing or not is_equal_approx(other.eave, pan.eave):
				continue
			var cut := _above(pan, other)
			if cut.size() >= 3:
				pieces = _subtract(pieces, cut)
		for piece: PackedVector2Array in pieces:
			var corners := PackedVector3Array()
			for p in piece:
				corners.append(Vector3(p.x, pan_height(pan, p.x, p.y), p.y))
			var part: Dictionary = pan.duplicate()
			part.erase("poly")
			part.corners = corners
			roof.append(part)
	out.roof = roof
	out.gables = gables
	out.ridges = ridges
	var top := height
	for ridge_line in ridges:
		top = maxf(top, ridge_line.ridge)
	out.rise = top - height


## La partie commune à deux pans où « other » passe au-dessus de « pan » (au-dessus ou à
## égalité s'il est d'une aile précédente).
static func _above(pan: Dictionary, other: Dictionary) -> PackedVector2Array:
	var common: PackedVector2Array = pan.poly
	var poly: PackedVector2Array = other.poly
	for k in poly.size():
		var a := poly[k]
		var edge := poly[(k + 1) % poly.size()] - a
		var n := Vector2(-edge.y, edge.x).normalized() # vers l'intérieur
		common = _clip(common, n, n.dot(a))
	if common.size() < 3:
		return common
	var slack: float = -0.001 if other.wing < pan.wing else 0.001
	var h0 := pan_height(other, 0, 0) - pan_height(pan, 0, 0)
	var grad := Vector2(pan_height(other, 1, 0) - pan_height(pan, 1, 0) - h0,
			pan_height(other, 0, 1) - pan_height(pan, 0, 1) - h0)
	if grad.length_squared() < 0.000001:
		return common if h0 >= slack else PackedVector2Array()
	return _clip(common, grad, slack - h0)


## Ce qui reste d'un polygone convexe du côté n.p >= d.
static func _clip(poly: PackedVector2Array, n: Vector2, d: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for k in poly.size():
		var a := poly[k]
		var b := poly[(k + 1) % poly.size()]
		var da := n.dot(a) - d
		var db := n.dot(b) - d
		if da >= 0.0:
			out.append(a)
		if da * db < 0.0:
			out.append(a.lerp(b, da / (da - db)))
	return out


static func _area(poly: PackedVector2Array) -> float:
	var sum := 0.0
	for k in poly.size():
		sum += poly[k].cross(poly[(k + 1) % poly.size()])
	return absf(sum) * 0.5


## Des polygones convexes moins un polygone convexe (sens direct), en polygones convexes.
static func _subtract(pieces: Array, cut: PackedVector2Array) -> Array:
	var out := []
	for piece: PackedVector2Array in pieces:
		var rest := piece
		for k in cut.size():
			var a := cut[k]
			var edge := cut[(k + 1) % cut.size()] - a
			if edge.length_squared() < 0.000001:
				continue
			var n := Vector2(-edge.y, edge.x).normalized()
			var outside := _clip(rest, -n, -n.dot(a))
			if outside.size() >= 3 and _area(outside) > 0.01:
				out.append(outside)
			rest = _clip(rest, n, n.dot(a))
			if rest.size() < 3:
				break
	return out


## Points de butin et passages d'une aile à l'autre.
static func _places(out: Dictionary, t: float) -> void:
	var wings: Array[Dictionary] = out.wings
	var main: Rect2 = wings[0].rect
	var c := main.get_center()
	# Le butin reste au milieu : on ne l'attrape pas à travers un mur.
	var lx := maxf(main.size.x * 0.5 - ITEM_GAP, 0.3)
	var lz := maxf(main.size.y * 0.5 - ITEM_GAP, 0.3)
	var spots := PackedVector2Array([c + Vector2(-lx, 0), c + Vector2(lx, 0), c + Vector2(0, -lz),
			c + Vector2(lx * 0.5, lz)])
	var middle := c
	if wings[0].floors >= 2: # l'escalier longe le fond
		middle.y = maxf(c.y, main.position.y + t + 2.1)
	var nodes := PackedVector2Array([Vector2(out.door_x, float(out.door_z) - t - DOOR_IN), middle])
	for k in range(1, wings.size()):
		var r: Rect2 = wings[k].rect
		var at := r.get_center()
		nodes.append(Vector2(at.x, middle.y))
		nodes.append(at)
		spots.append(Vector2(at.x, minf(at.y, r.end.y - ITEM_GAP)))
	out.spots = spots
	out.nodes = nodes


## Distance d'un point au dehors de la maison (0 dehors), dans son repère.
static func depth(plan: Dictionary, p: Vector2) -> float:
	var best := INF
	for face: Dictionary in plan.faces:
		if face.lo > 0.0:
			continue
		var a := Vector2(face.from, face.line) if face.side < 2 else Vector2(face.line, face.from)
		var b := Vector2(face.to, face.line) if face.side < 2 else Vector2(face.line, face.to)
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
	return best if _inside(plan.wings, p, 1) else 0.0


## Lieu à ciel ouvert (ruine, épave, camp) : ni toit ni fenêtres. Ses murs sont les boîtes
## « blocks » du catalogue ; materials dit, pour chacune, comment la dessiner. La porte
## n'est qu'un passage laissé sur le devant : les bots y entrent comme dans une maison.
static func _site(style: Dictionary) -> Dictionary:
	var walls: Array[AABB] = []
	var materials := PackedStringArray()
	for block: Array in style.blocks:
		for box in _expand(block, float(style.wall)):
			walls.append(box)
			materials.append(block[0])
	var half := Vector2(style.size_min.x, style.size_min.z) * 0.5
	var whole: Array[Dictionary] = [{"rect": Rect2(-half, half * 2.0), "floors": 1, "axis": 0,
			"eave": style.size_min.y}]
	var out := {"open": true, "door_x": half.x * float(style.door_at), "door_z": half.y, "door_w": style.door_w,
			"wings": whole, "faces": [], "roof": [], "gables": [], "above": [], "split": style.size_min.y,
			"nodes": PackedVector2Array([Vector2(half.x * float(style.door_at), half.y - float(style.wall) - DOOR_IN),
					Vector2.ZERO]),
			"door_h": style.door_h, "wall": style.wall, "rise": 0.0, "walls": walls,
			"materials": materials, "windows": [], "hearth_side": 0,
			"spots": PackedVector2Array(style.spots), "outline": PackedVector2Array(style.get("outline", [])),
			"furniture": _furnish(style.furniture, whole, float(style.wall), FLOOR)}
	for item: Dictionary in out.furniture:
		if item.kind == "campfire": # le feu éclaire la nuit, comme un âtre
			out.hearth = item.box.get_center()
	return out


## Les boîtes d'un bloc du catalogue :
## [matière, x0, z0, x1, z1, haut] ou [matière, x0, z0, x1, z1, bas, haut] : une boîte ;
## [matière, Vector2 a, Vector2 b, n, haut] : une paroi en biais, en n petites boîtes ;
## une tente ("tent") : trois boîtes de plus en plus étroites, faîte selon sa longueur.
static func _expand(block: Array, thick: float) -> Array[AABB]:
	var out: Array[AABB] = []
	if block[1] is Vector2:
		var a: Vector2 = block[1]
		var b: Vector2 = block[2]
		var count: int = block[3]
		for k in count:
			var p := a.lerp(b, float(k) / count)
			var q := a.lerp(b, float(k + 1) / count)
			var lo := p.min(q) - Vector2(thick * 0.5, 0.0)
			var hi := p.max(q) + Vector2(thick * 0.5, 0.0)
			out.append(AABB(Vector3(lo.x, 0, lo.y), Vector3(hi.x - lo.x, block[4], hi.y - lo.y)))
		return out
	var x0: float = block[1]
	var z0: float = block[2]
	var x1: float = block[3]
	var z1: float = block[4]
	if block[0] == "tent":
		var narrow_x := x1 - x0 < z1 - z0 # le petit côté se resserre vers le faîte
		for k in TENT_STEPS.size() - 1:
			var cut := float(k) / (TENT_STEPS.size() - 1) * 0.5
			var dx := (x1 - x0) * cut if narrow_x else 0.0
			var dz := 0.0 if narrow_x else (z1 - z0) * cut
			out.append(AABB(Vector3(x0 + dx, TENT_STEPS[k], z0 + dz),
					Vector3(x1 - x0 - dx * 2.0, TENT_STEPS[k + 1] - TENT_STEPS[k], z1 - z0 - dz * 2.0)))
		return out
	var low: float = block[5] if block.size() > 6 else 0.0
	out.append(AABB(Vector3(x0, low, z0), Vector3(x1 - x0, float(block[-1]) - low, z1 - z0)))
	return out


## Rectangles pleins (x le long du mur, y en hauteur) d'un mur percé, de x = from à x = to.
static func _pierced(from: float, to: float, height: float, holes: Array[Dictionary]) -> Array[Rect2]:
	holes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at < b.at)
	var out: Array[Rect2] = []
	var x := from
	for hole in holes:
		var x0: float = hole.at - hole.w * 0.5
		var x1: float = hole.at + hole.w * 0.5
		if x0 > x:
			out.append(Rect2(x, 0, x0 - x, height))
		if hole.lo > 0.0:
			out.append(Rect2(x0, 0, hole.w, hole.lo))
		out.append(Rect2(x0, hole.hi, hole.w, height - hole.hi))
		x = x1
	if to > x:
		out.append(Rect2(x, 0, to - x, height))
	return out


## Meubles le long des murs seulement : le milieu de la pièce reste libre pour se
## battre, et pour que les bots y marchent en ligne droite. « front » : côté tourné vers la
## pièce (le petit côté), par où s'ouvre un coffre.
static func _furnish(items: Array, wings: Array[Dictionary], t: float, floor_y: float) -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	for item: Array in items:
		var room: Rect2 = wings[item[4] if item.size() > 4 else 0].rect
		var inner := room.size * 0.5 - Vector2.ONE * t
		var at: Vector2 = room.get_center() + item[1] * inner + item[2]
		var box := AABB(Vector3(at.x, floor_y, at.y), item[3])
		var centre := box.get_center()
		var front := Vector3(0, 0, -1.0 if centre.z > room.get_center().y else 1.0)
		if box.size.x < box.size.z:
			front = Vector3(-1.0 if centre.x > room.get_center().x else 1.0, 0, 0)
		list.append({"kind": item[0], "box": box, "front": front})
	return list
