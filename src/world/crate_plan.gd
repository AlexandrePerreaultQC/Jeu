extends RefCounted
## Caisses empilées en marches contre l'arrière de quelques maisons, pour monter sur leur
## toit : quelles maisons (choisies à la génération), et leur forme pour deck_plan.gd (on y
## monte en marchant, comme à un escalier). Repère du bâtiment : porte vers +z, les caisses
## sont côté -z, le long du mur, juste après le débord du toit. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")

const CRATES := {
	"kinds": ["hut", "house"], ## maisons des villages qui peuvent en avoir
	"share": 0.3,          ## part des maisons de chaque village
	"width": 1.2,          ## profondeur de la pile
	"run": 1.2,            ## longueur au sol par mètre monté (environ 40 degrés)
	"landing": 1.3,        ## dessus plat, au bord du toit
	"apron": 1.3,          ## terrain libre devant la première caisse
	"entry": 0.9,          ## point d'approche des bots, devant elle
	"low": 0.45,           ## longueur du pied que les chemins des bots ignorent
	"column": 0.45,        ## largeur d'une colonne de caisses (dessin)
	"box": 0.65,           ## hauteur d'une caisse au plus (dessin)
	"clear": 0.8,          ## écart gardé avec les autres bâtiments
	"road": 2.0,           ## écart aux routes
	"river": 3.0,          ## écart aux rivières
	"trees": 1.5,          ## arbres retirés autour
	"chimney": 0.8,        ## écart, en x, entre la cheminée et la montée sur le toit
	"floor": "wood",       ## bruit de pas (clé de SoundCatalog.STEP_SURFACES)
}


## Mesures de la pile d'une maison (repère de la maison) ; {} sans toit. « b.crates » vaut
## 1 ou -1 : de quel côté est le pied.
static func shape(b: Dictionary, way := 0) -> Dictionary:
	var panes := RoofPlan.panes(b)
	if panes.is_empty():
		return {}
	var pane := panes[0]
	var m := float(way if way != 0 else int(b.crates))
	var top := RoofPlan.eave(pane)
	var run: float = top * float(CRATES.run)
	var length: float = run + float(CRATES.landing)
	var z1: float = -float(pane.hz) + 0.02
	var foot := -m * length * 0.5
	return {"pane": pane, "way": m, "top": top, "foot": foot, "head": foot + m * run,
			"end": m * length * 0.5, "z0": z1 - float(CRATES.width), "z1": z1}


## Ajoute au plan de la maison la volée, le dessus et les points de passage des bots,
## jusqu'au faîte.
static func build(plan: Dictionary, b: Dictionary) -> void:
	var s := shape(b)
	if s.is_empty():
		return
	var pane: Dictionary = s.pane
	var m: float = s.way
	var top: float = s.top
	for part: Array in [[s.foot, s.head, 0.0, top], [s.head, s.end, top, top]]:
		var forward: bool = part[0] < part[1]
		plan.ramps.append({"x0": minf(part[0], part[1]), "x1": maxf(part[0], part[1]),
				"z0": s.z0, "z1": s.z1, "y0": part[2] if forward else part[3],
				"y1": part[3] if forward else part[2], "base": -1.0, "draw": "crate",
				"outside": true})
	var mid: float = (float(s.z0) + float(s.z1)) * 0.5
	var land: float = (float(s.head) + float(s.end)) * 0.5
	var edge: float = float(pane.hz) - 0.7
	var half: float = float(pane.wz) * 0.5
	var high := RoofPlan.height(pane, half)
	var first: int = plan.nodes.size()
	for p: Vector3 in [
			Vector3(float(s.foot) - m * float(CRATES.entry), 0.0, mid), # 0 : approche
			Vector3(s.foot, 0.0, mid), Vector3(land, top, mid),         # 1, 2 : la volée
			Vector3(land, RoofPlan.height(pane, edge), -edge),          # 3 : sur le débord
			Vector3(land, high, -half), Vector3(0, high, -half),        # 4, 5 : pan arrière
			Vector3(-land, high, -half), Vector3(0, pane.ridge, 0),     # 6, 7 : et faîte
			Vector3(0, high, half)]:                                    # 8 : pan avant
		plan.nodes.append(p)
	for link: Vector2i in [Vector2i(0, 1), Vector2i(1, 2), Vector2i(2, 3), Vector2i(3, 4),
			Vector2i(4, 5), Vector2i(5, 6), Vector2i(5, 7), Vector2i(7, 8)]:
		plan.links.append(link + Vector2i(first, first))
	plan.entries.append(first)


## Emprise au sol de la pile que les chemins des bots contournent (sans son pied, très bas).
static func obstacle(b: Dictionary) -> AABB:
	var s := shape(b)
	var from: float = float(s.foot) + float(s.way) * float(CRATES.low)
	var x0 := minf(from, s.end)
	return AABB(Vector3(x0, 0.0, s.z0),
			Vector3(maxf(from, s.end) - x0, s.top, float(s.z1) - float(s.z0)))


## Terrain qu'il faut libre : la pile, l'approche devant son pied et le passage jusqu'au mur.
static func ground(b: Dictionary, way := 0) -> Rect2:
	var s := shape(b, way)
	var start: float = float(s.foot) - float(s.way) * float(CRATES.apron)
	var x0 := minf(start, s.end)
	return Rect2(x0, s.z0, maxf(start, s.end) - x0, -float(s.pane.wz) - float(s.z0))


## Désigne les maisons à caisses de chaque village, sans toucher au hasard du reste de
## l'île, puis retire les arbres qui gêneraient.
static func place(d: IslandData) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([d.seed_value, "crates"])
	var chosen: Array[Dictionary] = []
	for village in d.villages.size():
		var homes := d.buildings.filter(func(b: Dictionary) -> bool:
				return b.get("village", -1) == village and CRATES.kinds.has(b.kind))
		var wanted := maxi(roundi(homes.size() * float(CRATES.share)), 1)
		while wanted > 0 and not homes.is_empty():
			var b: Dictionary = homes.pop_at(rng.randi_range(0, homes.size() - 1))
			var way := 1 if rng.randf() < 0.5 else -1
			for turn in [way, -way]:
				if _fits(d, b, turn):
					b.crates = turn
					chosen.append(b)
					wanted -= 1
					break
	d.trees = d.trees.filter(func(t: Dictionary) -> bool:
		return not chosen.any(func(b: Dictionary) -> bool:
			return _within(b, ground(b).grow(CRATES.trees), t.pos)))


static func _within(b: Dictionary, rect: Rect2, p: Vector3) -> bool:
	var local: Vector3 = Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse() * p
	return rect.has_point(Vector2(local.x, local.z))


## Rien sur ce terrain : ni bâtiment, ni escalier, ni devant de porte, ni route, ni eau,
## et le relief y est celui de la maison.
static func _fits(d: IslandData, b: Dictionary, way: int) -> bool:
	if shape(b, way).is_empty():
		return false
	# La montée sur le toit ne bute pas contre la cheminée.
	var s := shape(b, way)
	var land: float = (float(s.head) + float(s.end)) * 0.5
	for part: AABB in RoofPlan.chimney(BuildingPlan.make(b), b.size.y):
		var at := part.get_center()
		if at.z < 0.0 and absf(at.x - land) < part.size.x * 0.5 + float(CRATES.chimney):
			return false
	var rect := ground(b, way)
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var near := d.buildings.filter(func(o: Dictionary) -> bool:
			return o != b and o.kind != "field" and Vector2(o.pos.x - b.pos.x, o.pos.z - b.pos.z).length() < 30.0)
	var nx := ceili(rect.size.x / 0.5)
	var nz := ceili(rect.size.y / 0.5)
	for i in nx + 1:
		for j in nz + 1:
			var p := xf * Vector3(rect.position.x + rect.size.x * i / nx, 0,
					rect.position.y + rect.size.y * j / nz)
			var cell := d.index_at(p.x, p.z)
			if d.road_dist[cell] < CRATES.road or d.river_dist[cell] < CRATES.river \
					or absf(d.height_at(p.x, p.z) - b.pos.y) > 0.15:
				return false
			for o: Dictionary in near:
				if _covers(o, p):
					return false
	return true


## Ce point est-il trop près de ce bâtiment (porte, escalier et caisses compris) ?
static func _covers(o: Dictionary, p: Vector3) -> bool:
	var local: Vector3 = Transform3D(Basis(Vector3.UP, o.rot), o.pos).affine_inverse() * p
	var gap: float = CRATES.clear
	var half := Vector2(o.size.x, o.size.z) * 0.5 + Vector2(gap, gap)
	var front := BuildingPlan.PORCH if BuildingPlan.enterable(o.kind) else 0.0
	# Un rempart à escalier s'avance vers le bourg.
	var back := 3.0 if o.get("stair", false) else 0.0
	if o.has("crates") and ground(o).grow(gap).has_point(Vector2(local.x, local.z)):
		return true
	return absf(local.x) <= half.x + back and local.z >= -half.y - back and local.z <= half.y + front
