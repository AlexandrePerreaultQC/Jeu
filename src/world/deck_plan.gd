extends RefCounted
## Escaliers, chemins de ronde et étages : une seule description pour la simulation, les
## bots, la collision et l'affichage. Repère du bâtiment : sol à y = 0, x le long, z vers
## le dehors (rempart) ou vers la porte (maison). Aucun nœud de scène.
##
## Plan : {floors: [{box, draw}], ramps: [{x0, x1, z0, z1, y0, y1, base, draw}] (montée le
## long de x, pleine dessous), rails: [{box, draw, solid}], nodes (points de passage des
## bots), links, entries (nœuds où l'on arrive à pied), spots (butin en hauteur),
## roofs (les pans de roof_plan.gd, praticables), wings (les ailes, sous ces toits)}. « outside » sur une volée : hors des murs.
## « draw » : matière à dessiner (DeckMesh), "" si le bâtiment le dessine déjà, MADE si c'est du bois déjà
## dessiné par un modèle.

const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const HomeFamilies := preload("res://src/world/home_families.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const CoastDecks := preload("res://src/world/coast_decks.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")

const STEP_RISE := 0.26   ## hauteur d'une marche visible
const MADE := CoastDecks.MADE

## Rempart de bourg : le haut du mur, élargi vers l'intérieur par une galerie.
const WALL := {
	"height": 4.5,      ## hauteur du chemin de ronde
	"thick": 1.6,       ## épaisseur du mur
	"sides": 20,        ## pans d'une enceinte
	"ledge": 0.9,       ## largeur ajoutée du côté du bourg
	"slab": 0.3,        ## épaisseur des planchers de pierre
	"parapet": 0.3,     ## épaisseur du parapet
	"parapet_h": 0.9,   ## sa hauteur pleine
	"merlon": 0.75,     ## largeur d'un créneau
	"merlon_h": 0.55,
	"walk_z": -0.45,    ## ligne que suivent les bots
}

## Escalier du sol au chemin de ronde, le long de la face intérieure.
const STAIR := {
	"x0": -4.0,         ## pied de l'escalier
	"run": 6.4,         ## longueur de la volée (pente d'environ 35 degrés)
	"landing": 1.6,     ## palier en haut
	"width": 1.5,
	"apron": 2.5,       ## terrain praticable devant le pied
	"apron_depth": 8.5, ## jusqu'où il s'étend vers le bourg
	"entry": Vector2(-5.5, -7.5), ## point d'approche (x, z), hors des cases pleines
}

## Main courante du côté ouvert de l'escalier d'une maison (tools/blender/poser_rampe.gd la met dans les modèles).
const BANISTER := {
	"height": 0.92,     ## au-dessus de la pente
	"thick": 0.06,      ## barrière : épaisseur…
	"parts": 6,         ## … et boîtes qui la suivent en montant,
	"free": 1,          ## sauf les premières : au pied, les bots tournent court
}

## Tour de rempart : galerie ouverte au niveau du chemin de ronde, plateforme au sommet.
const TOWER := {
	"side": 5.5,        ## largeur (carrée)
	"height": 8.5,      ## hauteur de la plateforme du sommet
	"pillar": 0.5,
	"stair_x0": -4.25,  ## pied de l'escalier du sommet
	"stair_x1": 1.35,
	"width": 1.3,
}

## Escalier des maisons à étage (sorte, ou « stair » de HomeCatalog -> réglages). Il longe le
## mur du fond du corps principal ; x0, x1, spot : depuis le milieu de ce corps.
const UPSTAIRS := {
	"manor": {
		"slab": 0.2,
		"x0": -2.6,        ## pied de l'escalier, contre le mur du fond
		"x1": 1.8,
		"width": 1.3,
		"rail": 0.9,       ## hauteur du garde-corps
		"spot": Vector2(0.0, 1.0), ## butin posé à l'étage
	},
	"timber": { # maisons à étage des bourgs, plus étroites
		"slab": 0.2,
		"x0": -2.5,
		"x1": 1.7,
		"width": 1.3,
		"rail": 0.9,
		"spot": Vector2(0.0, 0.8),
	},
}


## Ouvrages pleins dont le dessus se foule (le bâtiment les dessine et porte leur collision).
const TOPS: Array[String] = ["terrace_wall", "terrace_rail", "terrace_turret"]


static func make(b: Dictionary) -> Dictionary:
	if b.kind == "town_wall":
		return _wall(b)
	if b.kind == "town_tower":
		return _tower(b)
	if b.kind in TOPS:
		return _top(b)
	if CoastDecks.makes(b.kind):
		var coast := _empty()
		CoastDecks.build(coast, b)
		return coast
	if TownCatalog.PORCHES.has(b.kind):
		var porch := _empty()
		for box: AABB in TownCatalog.porches(b):
			_rail(porch, box, "") # dans son modèle
		return porch
	var spec: Dictionary = HomeCatalog.HOMES.get(b.kind, {})
	if not spec.has("roof") and not spec.has("upstairs"):
		return {}
	var home := BuildingPlan.make(b)
	var plan := _house(b, home) if spec.has("upstairs") else _empty()
	plan.roofs = home.roof
	plan.wings = home.wings
	if not spec.get("made", false):
		for part: AABB in RoofPlan.chimney(home, b.size.y):
			_rail(plan, part, "") # dessinée par home_mesh.gd
	for part: Array in HomeFamilies.parts(b):
		for box in _outside(part[1], home.wings, b.size.y):
			_rail(plan, box, "") # dans le modèle de la maison
	if b.has("crates"):
		CratePlan.build(plan, b, home)
	return plan


## Ce qui, de cette boîte, n'est pas dans les pièces : entier au-dessus des murs (wall_height), et dehors plus bas.
static func _outside(box: AABB, wings: Array, wall_height: float) -> Array[AABB]:
	var out: Array[AABB] = []
	if box.end.y > wall_height:
		var from := maxf(box.position.y, wall_height)
		out.append(_box(box.position.x, from, box.position.z, box.end.x, box.end.y, box.end.z))
	if box.position.y >= wall_height:
		return out
	var left: Array[Rect2] = [Rect2(box.position.x, box.position.z, box.size.x, box.size.z)]
	for wing: Dictionary in wings:
		var room: Rect2 = wing.rect
		var next: Array[Rect2] = []
		for area in left:
			if not area.intersects(room):
				next.append(area)
				continue
			var a := maxf(area.position.x, room.position.x)
			var z := minf(area.end.x, room.end.x)
			for piece: Rect2 in [Rect2(area.position, Vector2(a - area.position.x, area.size.y)),
					Rect2(Vector2(z, area.position.y), Vector2(area.end.x - z, area.size.y)),
					Rect2(a, area.position.y, z - a, room.position.y - area.position.y),
					Rect2(a, room.end.y, z - a, area.end.y - room.end.y)]:
				if piece.size.x > 0.01 and piece.size.y > 0.01:
					next.append(piece)
		left = next
	for area in left:
		out.append(_box(area.position.x, box.position.y, area.position.y, area.end.x, minf(box.end.y, wall_height), area.end.y))
	return out


static func _top(b: Dictionary) -> Dictionary:
	var plan := _empty()
	var h: Vector3 = b.size * 0.5
	_floor(plan, _box(-h.x, b.size.y, -h.z, h.x, b.size.y, h.z))
	return plan


static func _empty() -> Dictionary:
	return {"floors": [], "ramps": [], "rails": [], "nodes": PackedVector3Array(), "links": [],
			"entries": [], "spots": [], "roofs": [], "wings": []}


static func _box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> AABB:
	return AABB(Vector3(x0, y0, z0), Vector3(x1 - x0, y1 - y0, z1 - z0))


static func _floor(plan: Dictionary, box: AABB, draw := "") -> void:
	plan.floors.append({"box": box, "draw": draw})


## solid : la vue doit en faire une collision (faux si le bâtiment s'en charge).
## open : des barreaux, on n'y passe pas mais les flèches et le regard si.
static func _rail(plan: Dictionary, box: AABB, draw: String, solid := true, open := false) -> void:
	plan.rails.append({"box": box, "draw": draw, "solid": solid, "open": open})


static func _ramp(plan: Dictionary, x0: float, x1: float, z0: float, z1: float, y0: float,
		y1: float, base: float, draw := "stone") -> void:
	plan.ramps.append({"x0": x0, "x1": x1, "z0": z0, "z1": z1, "y0": y0, "y1": y1,
			"base": base, "draw": draw})


## Chaîne de points de passage, reliés dans l'ordre. Rend l'indice du premier.
static func _chain(plan: Dictionary, points: Array) -> int:
	var first: int = plan.nodes.size()
	for k in points.size():
		plan.nodes.append(points[k])
		if k > 0:
			plan.links.append(Vector2i(first + k - 1, first + k))
	return first


## Parapet crénelé le long de x, entre z0 et z1, à la hauteur y.
static func _parapet(plan: Dictionary, x0: float, x1: float, z0: float, z1: float, y: float) -> void:
	_rail(plan, _box(x0, y, z0, x1, y + WALL.parapet_h, z1), "stone")
	var count := maxi(int((x1 - x0) / (WALL.merlon * 2.0)), 1)
	var step := (x1 - x0) / count
	for k in count:
		var x := x0 + (k + 0.5) * step
		var w: float = minf(WALL.merlon, step) * 0.5
		var low: float = y + WALL.parapet_h
		_rail(plan, _box(x - w, low, z0, x + w, low + WALL.merlon_h, z1), "stone")


## b.stair : un escalier monte à ce pan ; b.towered : une tour l'enjambe.
static func _wall(b: Dictionary) -> Dictionary:
	var plan := _empty()
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var top := s.y
	var inner: float = -hz - WALL.ledge
	_rail(plan, _box(-hx, -1.0, -hz, hx, top - WALL.slab, hz), "", false) # le mur lui-même
	_floor(plan, _box(-hx, top - WALL.slab, inner, hx, top, -hz), "stone")
	_floor(plan, _box(-hx, top - WALL.slab, -hz, hx, top, hz))
	var z0: float = hz - WALL.parapet
	if b.get("towered", false):
		var gap: float = TOWER.side * 0.5
		_parapet(plan, -hx, -gap, z0, hz, top)
		_parapet(plan, gap, hx, z0, hz, top)
	else:
		_parapet(plan, -hx, hx, z0, hz, top)
	var walk: float = WALL.walk_z
	var x_top: float = STAIR.x0 + STAIR.run + STAIR.landing * 0.5
	_chain(plan, [Vector3(-hx, top, walk), Vector3(TOWER.stair_x0 + 0.2, top, walk),
			Vector3(0, top, walk), Vector3(x_top, top, walk), Vector3(hx, top, walk)])
	if not b.get("stair", false):
		return plan
	var x0: float = STAIR.x0
	var x1: float = x0 + STAIR.run
	var x2: float = x1 + STAIR.landing
	var z_out: float = inner - STAIR.width
	var mid: float = inner - STAIR.width * 0.5
	_ramp(plan, x0, x1, z_out, inner, 0.0, top, -1.0)
	_ramp(plan, x1, x2, z_out, inner, top, top, -1.0)
	_floor(plan, _box(x0 - STAIR.apron, 0.0, -STAIR.apron_depth, x0, 0.0, -hz))
	var entry: Vector2 = STAIR.entry
	var first := _chain(plan, [Vector3(entry.x, 0, entry.y), Vector3(x0 - 0.55, 0, mid),
			Vector3(x_top, top, mid), Vector3(x_top, top, walk)])
	plan.entries.append(first)
	return plan


static func _tower(b: Dictionary) -> Dictionary:
	var plan := _empty()
	var s: Vector3 = b.size
	var h := s.x * 0.5
	var top := s.y
	var walk: float = b.walk # hauteur des remparts qu'elle enjambe
	var under := top - 0.35
	var p: float = TOWER.pillar
	var strip := -h + float(TOWER.width)
	_rail(plan, _box(-h, -1.0, -h, h, walk - WALL.slab, h), "", false) # la base pleine
	_floor(plan, _box(-h, walk - WALL.slab, -h, h, walk, h))
	for x: float in [-h, h - p]:
		for z: float in [strip, h - p]:
			_rail(plan, _box(x, walk, z, x + p, under, z + p), "stone")
	_rail(plan, _box(-h + p, walk, h - 0.3, h - p, walk + WALL.parapet_h, h), "stone")
	# Sommet : la trémie de l'escalier reste ouverte du côté du bourg.
	_floor(plan, _box(-h, under, strip, h, top, h), "wood")
	var x0: float = TOWER.stair_x0
	var x1: float = TOWER.stair_x1
	_ramp(plan, x0, x1, -h, strip, walk, top, walk - 0.35)
	_ramp(plan, x1, h, -h, strip, top, top, walk)
	_parapet(plan, -h, h, h - 0.3, h, top)
	_parapet(plan, x1, h, -h, -h + 0.3, top)
	for x: float in [-h, h - 0.3]: # côtés
		_rail(plan, _box(x, top, strip if x < 0.0 else -h + 0.3, x + 0.3, top + WALL.parapet_h, h - 0.3), "stone")
	_rail(plan, _box(-h + 0.3, top, strip, x1, top + WALL.parapet_h, strip + 0.1), "wood")
	var mid := -h + float(TOWER.width) * 0.5 + 0.05
	_chain(plan, [Vector3(x0 + 0.2, walk, WALL.walk_z), Vector3(x0 + 0.2, walk + 0.14, mid),
			Vector3(1.9, top, mid), Vector3(1.9, top, -0.3), Vector3(0, top, 0.8)])
	return plan


static func _house(b: Dictionary, home: Dictionary) -> Dictionary:
	var plan := _empty()
	var style: Dictionary = HomeCatalog.HOMES[b.kind]
	var spec: Dictionary = UPSTAIRS[style.get("stair", b.kind)]
	var t: float = home.wall
	var main: Rect2 = home.wings[0].rect
	var c := main.get_center()
	var inner := main.grow(-t)
	var up: float = home.split
	var low: float = up - float(spec.slab)
	var x0: float = c.x + float(spec.x0)
	var x1: float = c.x + float(spec.x1)
	var back: float = inner.position.y
	var edge := back + float(spec.width)
	for box: AABB in home.walls:
		_rail(plan, box, "", false)
	_floor(plan, _box(inner.position.x, low, edge, inner.end.x, up, inner.end.y), "plank")
	_floor(plan, _box(x1, low, back, inner.end.x, up, edge), "plank")
	_floor(plan, _box(inner.position.x, low, back, x0, up, edge), "plank")
	_ramp(plan, x0, x1, back, edge, BuildingPlan.FLOOR, up, 0.0, "wood")
	_banister(plan, plan.ramps[-1], low)
	_rail(plan, _box(x0, up, edge, x1, up + float(spec.rail), edge + 0.1), "wood")
	_rail(plan, _box(x0 - 0.1, up, back, x0, up + float(spec.rail), edge), "wood")
	for item: Dictionary in home.above: # dessinés avec la maison
		_rail(plan, item.box, "")
	var mid := back + float(spec.width) * 0.5
	var out := edge + 0.8
	var first := _chain(plan, [Vector3(x0 - 0.6, BuildingPlan.FLOOR, mid),
			Vector3(x0 + 0.1, BuildingPlan.FLOOR + 0.06, mid), Vector3(x1 + 0.5, up, mid),
			Vector3(x1 + 0.5, up, out), Vector3(x0 - 0.9, up, out)])
	plan.entries.append(first)
	var spot: Vector2 = c + spec.spot
	var at := _chain(plan, [Vector3(spot.x, up, spot.y)])
	plan.links.append_array([Vector2i(first + 3, at), Vector2i(first + 4, at)])
	plan.spots.append(Vector3(spot.x, up, spot.y))
	# Les ailes à étage : un palier entre elles et le corps principal, puis leur milieu.
	for k in range(1, home.wings.size()):
		var wing: Dictionary = home.wings[k]
		if wing.floors < 2:
			continue
		var room: Rect2 = wing.rect
		var centre := room.get_center()
		# Le raccord, sur la largeur commune aux deux intérieurs.
		_floor(plan, _box(maxf(room.position.x + t, inner.position.x), low, main.end.y - t,
				minf(room.end.x - t, inner.end.x), up, main.end.y + t), "plank")
		var deep := room.grow(-t)
		_floor(plan, _box(deep.position.x, low, main.end.y + t, deep.end.x, up, deep.end.y), "plank")
		var door := _chain(plan, [Vector3(centre.x, up, maxf(c.y, out)), Vector3(centre.x, up, centre.y)])
		plan.links.append_array([Vector2i(first + 3, door), Vector2i(first + 4, door)])
		plan.spots.append(Vector3(centre.x, up, centre.y))
	return plan


## La main courante d'une volée, du poteau du bas au plafond (low) : son départ et sa fin, au bord ouvert.
static func banister(ramp: Dictionary, low: float) -> PackedVector3Array:
	var slope: float = (ramp.y1 - ramp.y0) / (ramp.x1 - ramp.x0)
	var from := Vector3(ramp.x0, ramp.y0 + BANISTER.height, ramp.z1)
	return PackedVector3Array([from, Vector3(from.x + (low - from.y) / slope, low, from.z)])


## On ne passe pas à travers.
static func _banister(plan: Dictionary, ramp: Dictionary, low: float) -> void:
	var run: float = (ramp.x1 - ramp.x0) / BANISTER.parts
	for k: int in range(BANISTER.free, BANISTER.parts):
		var foot: float = lerpf(ramp.y0, ramp.y1, float(k) / BANISTER.parts)
		_rail(plan, _box(ramp.x0 + k * run, foot, ramp.z1, ramp.x0 + (k + 1) * run, minf(foot + BANISTER.height, low),
				ramp.z1 + BANISTER.thick), "", true, true)


## Marches d'une volée, en boîtes, pour les flèches et l'affichage.
static func steps(ramp: Dictionary) -> Array[AABB]:
	var out: Array[AABB] = []
	var rise: float = absf(ramp.y1 - ramp.y0)
	var count := maxi(ceili(rise / STEP_RISE), 1)
	var run: float = (ramp.x1 - ramp.x0) / count
	for k in count:
		var top: float = lerpf(ramp.y0, ramp.y1, (k + 0.5) / count)
		out.append(_box(ramp.x0 + k * run, ramp.base, ramp.z0, ramp.x0 + (k + 1) * run, top, ramp.z1))
	return out
