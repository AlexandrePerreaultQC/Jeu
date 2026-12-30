extends RefCounted
## Toits des maisons : la seule description, lue par le dessin (home_mesh.gd,
## facade_mesh.gd), la collision à l'écran (island_view.gd), les flèches (homes.gd), la
## marche sur les toits (decks.gd), les cheminées et les caisses (deck_plan.gd,
## crate_plan.gd). Repère du bâtiment (x le long, z vers la façade, sol à y = 0). Aucun
## nœud de scène.
##
## Un bâtiment (BuildingPlan.make(b).roof) a un à deux pans par aile. Chaque pan est un
## polygone plan et convexe : {corners: PackedVector3Array (sens direct vu du dessus),
## outline: PackedVector2Array (les mêmes en x, z), area: Rect2 qui l'entoure, eave: hauteur
## du haut des murs (le débord descend un peu plus bas), ridge: hauteur du faîte, from, to:
## bouts du pan entier de l'aile le long du faîte, pitch: pente (m par m), wing, side (+1 ou
## -1), axis (faîte le long de x : 0, de z : 1), mid: place du faîte en travers, reach: du
## faîte au bord du débord}. Entre ailes, les pans sont découpés en noues : ils ne se
## couvrent pas. Un lieu à ciel ouvert n'a aucun pan. Une couverture épaisse (« thick » du
## style, en m : le chaume) relève pans, faîte et pignons d'autant : on marche dessus, et une
## flèche s'y plante. « verge » : le débord au pignon, s'il n'est pas celui de l'égout.

const SURFACE := "wood" ## bruit de pas sur un toit (clé de SoundCatalog.STEP_SURFACES)
const FAR := 100.0      ## plus loin que toute maison (m)
const EDGE := 0.002     ## un point sur le bord d'un pan est dessus : pas de fente aux noues

## Conduit de l'âtre qui traverse le toit, et son chapeau : mêmes boîtes pour le dessin
## (home_mesh.gd) et la collision (deck_plan.gd).
const CHIMNEY := {
	"half": 0.38,       ## demi-largeur du conduit
	"over": 0.7,        ## dépassement au-dessus du plus haut faîte
	"cap": 0.16,        ## épaisseur du chapeau
	"cap_over": 0.08,   ## débord du chapeau
}


## Hauteur du plan d'un pan en (x, z) ; vérifier d'abord « covers ».
static func height(pan: Dictionary, x: float, z: float) -> float:
	var q := z if pan.axis == 0 else x
	return pan.ridge - pan.pitch * pan.side * (q - pan.mid)


## Ce point (x, z) est-il sous ou sur ce pan ?
static func covers(pan: Dictionary, x: float, z: float) -> bool:
	if not (pan.area as Rect2).has_point(Vector2(x, z)):
		return false
	var outline: PackedVector2Array = pan.outline
	var a := outline[outline.size() - 1]
	for b in outline:
		var edge := b - a
		if edge.cross(Vector2(x, z) - a) < -EDGE * edge.length():
			return false
		a = b
	return true


## Hauteur du toit en (x, z) ; NAN hors des toits.
static func top(pans: Array, x: float, z: float) -> float:
	var best := NAN
	for pan: Dictionary in pans:
		if covers(pan, x, z):
			var h := height(pan, x, z)
			if is_nan(best) or h > best:
				best = h
	return best


## Un morceau du pan de cette aile, de ce côté (+1 ou -1) : ses mesures valent pour tout le
## pan (ridge, mid, reach, pitch, from, to) ; {} sans toit.
static func slope(plan: Dictionary, wing: int, side: float) -> Dictionary:
	for pan: Dictionary in plan.roof:
		if pan.wing == wing and pan.side == side:
			return pan
	return {}


## Hauteur du bord du toit, au bout du débord (un pan, ou une ligne de faîte).
static func eave_edge(pan: Dictionary) -> float:
	return pan.ridge - pan.pitch * pan.reach


## Où monte le conduit d'un âtre adossé à ce mur (1 : fond, 2 : droite, 3 : gauche).
static func flue(box: AABB, side: int) -> Vector2:
	var c := box.get_center()
	var r: float = CHIMNEY.half
	if side == 1:
		return Vector2(c.x, box.position.z + r)
	return Vector2(box.position.x + r if side == 3 else box.end.x - r, c.z)


## [conduit, chapeau] d'après le plan du bâtiment (building_plan.gd) et la hauteur de ses
## murs ; vide sans âtre ou sans toit.
static func chimney(plan: Dictionary, wall_height: float) -> Array[AABB]:
	var out: Array[AABB] = []
	if plan.roof.is_empty():
		return out
	for item: Dictionary in plan.furniture:
		if item.kind != "hearth":
			continue
		var box: AABB = item.box
		var r: float = CHIMNEY.half
		var over: float = CHIMNEY.cap_over
		var high: float = wall_height + float(plan.rise) + float(CHIMNEY.over)
		var spot := flue(box, plan.hearth_side)
		out.append(AABB(Vector3(spot.x - r, box.end.y, spot.y - r), Vector3(r * 2.0, high - box.end.y, r * 2.0)))
		out.append(AABB(Vector3(spot.x - r - over, high, spot.y - r - over),
				Vector3((r + over) * 2.0, CHIMNEY.cap, (r + over) * 2.0)))
	return out


## Le haut d'un pignon à cette distance de son milieu (m, dans le repère de la maison) : il suit le toit, même bombé.
static func gable_top(gable: Dictionary, off: float) -> float:
	for strip: Dictionary in gable.strips:
		if off <= strip.far:
			return strip.ridge - strip.pitch * off
	return gable.base


static func _area_of(poly: PackedVector2Array) -> Rect2:
	var out := Rect2(poly[0], Vector2.ZERO)
	for p in poly:
		out = out.expand(p)
	return out.grow(EDGE)


## Les pans d'un versant, du faîte au débord : {near, far (m depuis le faîte), ridge, pitch}. Un seul, sauf si
## « knee » bombe le toit comme une coque retournée : (place de la cassure, ce qu'elle dépasse la pente droite), en
## parts de la demi-largeur.
static func _strips(half: float, reach: float, eave: float, top: float, pitch: float, knee: Vector2) -> Array[Dictionary]:
	if knee.x <= 0.0:
		return [{"near": 0.0, "far": reach, "ridge": top, "pitch": pitch}]
	var at := half * knee.x
	var high := top - pitch * at + half * knee.y
	var steep := (high - eave) / (half - at)
	return [{"near": 0.0, "far": at, "ridge": top, "pitch": (top - high) / at},
			{"near": at, "far": reach, "ridge": eave + steep * half, "pitch": steep}]


## Toits : un à deux pans par aile. Aux raccords, seul reste ce qui dépasse des autres
## toits (les noues d'un toit en L). plan.gables : les pignons {side, at: Vector2 (milieu, sur
## la face du mur), half, base, rise, strips (_strips)}.
static func build(out: Dictionary, style: Dictionary, height: float) -> void:
	var wings: Array[Dictionary] = out.wings
	var pitch: float = style.roof
	var over: float = style.overhang
	var verge: float = style.get("verge", over)
	var thick: float = style.get("thick", 0.0)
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
		var eave: float = wing.eave + thick
		var ends := [r.position[axis], r.end[axis]] # bords des pans
		var ridge := ends.duplicate()              # bouts du faîte
		var open := [false, false]                 # pignon visible à ce bout
		var top := eave + half * pitch
		var reach := half + over
		var strips := _strips(half, reach, eave, top, pitch, style.get("knee", Vector2.ZERO))
		var into: Array[int] = []                  # les ailes où il pénètre
		for k in 2:
			var sign_k := 1.0 if k == 1 else -1.0
			var beyond := Vector2.ZERO
			beyond[axis] = ends[k] + sign_k * 0.05
			beyond[across] = mid
			var next := {}
			for o in wings.size():
				if o != w and (wings[o].rect as Rect2).has_point(beyond):
					next = wings[o]
			if not next.is_empty() and next.eave >= wing.eave - 0.01:
				if next.axis != axis and is_equal_approx(next.eave, wing.eave):
					# Le toit pénètre dans le voisin jusqu'à son faîte.
					var other: Rect2 = next.rect
					ends[k] = other.get_center()[axis]
					ridge[k] = (other.position if k == 1 else other.end)[axis] \
							+ sign_k * minf(half, other.size[axis] * 0.5)
					into.append(wings.find(next))
			else:
				open[k] = true
				ends[k] += sign_k * verge
				ridge[k] = ends[k]
				var at := Vector2.ZERO
				at[axis] = r.end[axis] if k == 1 else r.position[axis]
				at[across] = mid
				var side := (2 if k == 1 else 3) if axis == 0 else (0 if k == 1 else 1)
				gables.append({"wing": w, "side": side, "at": at, "half": half, "base": wing.eave,
						"rise": half * pitch + thick, "strips": strips})
		var from := minf(ends[0], ends[1])
		var to := maxf(ends[0], ends[1])
		for side: float in [1.0, -1.0]:
			for strip: Dictionary in strips:
				var lo := Vector2.ZERO
				var hi := Vector2.ZERO
				lo[axis] = from
				hi[axis] = to
				lo[across] = mid + (strip.near if side > 0.0 else -strip.far)
				hi[across] = mid + (strip.far if side > 0.0 else -strip.near)
				pans.append({"wing": w, "side": side, "axis": axis, "mid": mid, "reach": reach,
						"eave": eave, "ridge": strip.ridge, "pitch": strip.pitch, "from": from, "to": to, "into": into,
						"poly": PackedVector2Array([lo, Vector2(hi.x, lo.y), hi, Vector2(lo.x, hi.y)])})
		ridges.append({"wing": w, "axis": axis, "mid": mid, "from": ridge[0], "to": ridge[1],
				"eave": eave, "ridge": top, "pitch": pitch, "reach": reach, "open": open})
	var roof: Array[Dictionary] = []
	for pan in pans:
		var pieces: Array = [pan.poly]
		for other in pans:
			if other.wing == pan.wing or not is_equal_approx(other.eave, pan.eave):
				continue
			var cut := _above(pan, _endless(other) if other.wing in pan.into else other)
			if cut.size() >= 3:
				pieces = _subtract(pieces, cut)
		for piece: PackedVector2Array in pieces:
			var corners := PackedVector3Array()
			for p in piece:
				corners.append(Vector3(p.x, height(pan, p.x, p.y), p.y))
			var part: Dictionary = pan.duplicate()
			part.erase("poly")
			part.erase("into")
			part.corners = corners
			part.outline = piece
			part.area = _area_of(piece)
			roof.append(part)
	out.roof = roof
	out.overhang = over
	out.verge = verge
	out.gables = gables
	out.ridges = ridges
	var top := height
	for ridge_line in ridges:
		top = maxf(top, ridge_line.ridge)
	out.rise = top - height


## Le même pan, sans bouts : une aile qui pénètre dans un toit s'arrête à la noue, même là où elle passerait devant son pignon.
static func _endless(pan: Dictionary) -> Dictionary:
	var out := pan.duplicate()
	var poly: PackedVector2Array = pan.poly.duplicate()
	for k in poly.size():
		poly[k][pan.axis] += FAR if is_equal_approx(poly[k][pan.axis], pan.to) else -FAR
	out.poly = poly
	return out


## La partie commune à deux pans où « other » passe au-dessus de « pan » (au-dessus ou à
## égalité s'il est d'une aile précédente).
static func _above(pan: Dictionary, other: Dictionary) -> PackedVector2Array:
	var common: PackedVector2Array = pan.poly
	var poly: PackedVector2Array = other.poly
	for k in poly.size():
		var a := poly[k]
		var edge := poly[(k + 1) % poly.size()] - a
		var n := Vector2(-edge.y, edge.x).normalized() # vers l'intérieur
		common = clip(common, n, n.dot(a))
	if common.size() < 3:
		return common
	var slack: float = -0.001 if other.wing < pan.wing else 0.001
	var h0 := height(other, 0, 0) - height(pan, 0, 0)
	var grad := Vector2(height(other, 1, 0) - height(pan, 1, 0) - h0,
			height(other, 0, 1) - height(pan, 0, 1) - h0)
	if grad.length_squared() < 0.000001:
		return common if h0 >= slack else PackedVector2Array()
	return clip(common, grad, slack - h0)


## Ce qui reste d'un polygone convexe du côté n.p >= d.
static func clip(poly: PackedVector2Array, n: Vector2, d: float) -> PackedVector2Array:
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


## La partie d'un polygone convexe que couvre un autre (sens direct).
static func _within(piece: PackedVector2Array, cut: PackedVector2Array) -> PackedVector2Array:
	var out := piece
	for k in cut.size():
		var edge := cut[(k + 1) % cut.size()] - cut[k]
		var n := Vector2(-edge.y, edge.x)
		out = clip(out, n, n.dot(cut[k]))
	return out


## Des polygones convexes moins un polygone convexe (sens direct), en polygones convexes.
static func _subtract(pieces: Array, cut: PackedVector2Array) -> Array:
	var out := []
	for piece: PackedVector2Array in pieces:
		var rest := piece
		if _area(_within(piece, cut)) < 0.01: # la coupe ne le touche pas : il reste entier
			out.append(piece)
			continue
		for k in cut.size():
			var a := cut[k]
			var edge := cut[(k + 1) % cut.size()] - a
			if edge.length_squared() < 0.000001:
				continue
			var n := Vector2(-edge.y, edge.x).normalized()
			var outside := clip(rest, -n, -n.dot(a))
			if outside.size() >= 3 and _area(outside) > 0.01:
				out.append(outside)
			rest = clip(rest, n, n.dot(a))
			if rest.size() < 3:
				break
	return out
