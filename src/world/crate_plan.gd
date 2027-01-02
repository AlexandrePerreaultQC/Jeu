extends RefCounted
## Caisses empilées en marches contre l'arrière de quelques maisons, pour monter sur leur
## toit : quelles maisons (choisies à la génération), et leur forme pour deck_plan.gd (on y
## monte en marchant, comme à un escalier). Repère du bâtiment : porte vers +z, les caisses
## sont côté -z, le long du mur, juste après le débord du toit. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")

const CRATES := {
	## maisons des villages qui peuvent en avoir (de plain-pied ; les étages sont trop hauts)
	"kinds": ["hut", "hut_long", "hut_ell", "house", "house_long", "house_ell"],
	"high": 4.5,           ## bord de toit le plus haut qu'on atteint par des caisses
	"pace": 1.2,           ## écart des points de passage des bots sur les autres ailes
	"share": 0.3,          ## part des maisons de chaque village
	"width": 1.2,          ## profondeur de la pile
	"run": 1.2,            ## longueur au sol par mètre monté (environ 40 degrés)
	"landing": 1.3,        ## dessus plat, au bord du toit
	"apron": 1.3,          ## terrain libre devant la première caisse
	"entry": 0.9,          ## point d'approche des bots, devant elle
	"low": 0.45,           ## longueur du pied que les chemins des bots ignorent
	"column": 0.62,        ## largeur d'une colonne de caisses (dessin)
	"box": 0.62,           ## hauteur d'une caisse (dessin)
	"sunk": 0.2,           ## ce que la plus basse a sous terre, au moins (m, dessin)
	"rows": 2,             ## caisses l'une derrière l'autre (dessin)
	"skew": 0.05,          ## écart au hasard d'une caisse à l'autre (m, dessin)
	"clear": 0.8,          ## écart gardé avec les autres bâtiments
	"road": 2.0,           ## écart aux routes
	"rampart": 8.0,        ## dans une ville close, écart au rempart : plus près, les bots s'y coincent
	"river": 3.0,          ## écart aux rivières
	"trees": 1.5,          ## arbres retirés autour
	"chimney": 0.8,        ## écart, en x, entre la cheminée et la montée sur le toit
	"floor": "wood",       ## bruit de pas (clé de SoundCatalog.STEP_SURFACES)
}


## Mesures de la pile d'une maison (repère de la maison) ; {} sans toit, ou si le bord est
## trop haut. « b.crates » vaut 1 ou -1 : de quel côté est le pied. home : son plan, s'il
## est déjà fait.
static func shape(b: Dictionary, way := 0, home := {}) -> Dictionary:
	if home.is_empty():
		home = BuildingPlan.make(b)
	# Le pan arrière du corps principal : derrière lui, ni porte, ni aile, ni cour.
	var pane := RoofPlan.slope(home, 0, -1.0)
	if pane.is_empty() or pane.axis != 0:
		return {}
	var top := RoofPlan.eave_edge(pane)
	if top > float(CRATES.high):
		return {}
	var m := float(way if way != 0 else int(b.crates))
	var run: float = top * float(CRATES.run)
	var length: float = run + float(CRATES.landing)
	var z1: float = float(pane.mid) - float(pane.reach) + 0.02
	var foot := -m * length * 0.5
	var wing: Rect2 = home.wings[0].rect
	return {"pane": pane, "way": m, "top": top, "foot": foot, "head": foot + m * run,
			"end": m * length * 0.5, "z0": z1 - float(CRATES.width), "z1": z1,
			"wall": wing.position.y, "depth": wing.size.y}


## Ajoute au plan de la maison la volée, le dessus et les points de passage des bots,
## jusqu'au faîte, puis sur le faîte de chaque autre aile.
static func build(plan: Dictionary, b: Dictionary, home: Dictionary) -> void:
	var s := shape(b, 0, home)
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
	var ridge_z: float = pane.mid
	var edge: float = ridge_z - (float(pane.reach) - 0.7)
	var back: float = ridge_z - float(s.depth) * 0.25
	var front: float = ridge_z + float(s.depth) * 0.25
	var first: int = plan.nodes.size()
	for p: Vector3 in [
			Vector3(float(s.foot) - m * float(CRATES.entry), 0.0, mid), # 0 : approche
			Vector3(s.foot, 0.0, mid), Vector3(land, top, mid),         # 1, 2 : la volée
			_on(home, land, edge),                                      # 3 : sur le débord
			_on(home, land, back), _on(home, 0.0, back),                # 4, 5 : pan arrière
			_on(home, -land, back), _on(home, 0.0, ridge_z),            # 6, 7 : et faîte
			_on(home, 0.0, front)]:                                     # 8 : pan avant
		plan.nodes.append(p)
	for link: Vector2i in [Vector2i(0, 1), Vector2i(1, 2), Vector2i(2, 3), Vector2i(3, 4),
			Vector2i(4, 5), Vector2i(5, 6), Vector2i(5, 7), Vector2i(7, 8)]:
		plan.links.append(link + Vector2i(first, first))
	plan.entries.append(first)
	# Les autres ailes : du faîte principal, par la noue, jusqu'au bout de leur faîte.
	for k in range(1, home.wings.size()):
		var room: Rect2 = home.wings[k].rect
		var x := room.get_center().x
		var last := _walk(plan, home, first + 7, Vector2(0.0, ridge_z), Vector2(x, ridge_z))
		_walk(plan, home, last, Vector2(x, ridge_z), Vector2(x, room.end.y - 0.6))


## Les caisses à dessiner d'une volée ou de son dessus : des colonnes, chacune à la hauteur de la volée en son milieu.
## Chacune : {box (AABB, repère de la maison), turn (quarts de tour)}.
static func pile(ramp: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var length: float = ramp.x1 - ramp.x0
	var count := maxi(roundi(length / float(CRATES.column)), 1)
	var rows: int = CRATES.rows
	var side := Vector2(length / count, (float(ramp.z1) - float(ramp.z0)) / rows)
	for k in count:
		var top: float = lerpf(ramp.y0, ramp.y1, (k + 0.5) / count)
		var tall: float = CRATES.box
		var high := ceili((top + float(CRATES.sunk)) / tall) # la plus basse s'enfonce : le sol n'est jamais tout à fait plat
		for row in rows:
			for level in high:
				if row == rows - 1 and k > 0 and k < count - 1 and level < high - 2:
					continue # côté mur, sous les autres : personne ne la voit
				var odd := fposmod(k * 0.37 + level * 0.61 + row * 0.43 + absf(float(ramp.x0)), 1.0)
				var slack := float(CRATES.skew) * odd
				out.append({"box": AABB(Vector3(ramp.x0 + k * side.x + slack * 0.5, top - tall * (high - level), ramp.z0 + row * side.y + slack * 0.5),
						Vector3(side.x - slack, tall, side.y - slack)), "turn": int(odd * 4.0)})
	return out


static func _on(home: Dictionary, x: float, z: float) -> Vector3:
	return Vector3(x, RoofPlan.top(home.roof, x, z), z)


## Points de passage sur le toit de a à b, assez serrés pour en suivre les creux ; rend
## l'indice du dernier.
static func _walk(plan: Dictionary, home: Dictionary, last: int, a: Vector2, b: Vector2) -> int:
	var count := maxi(ceili(a.distance_to(b) / float(CRATES.pace)), 1)
	for i in range(1, count + 1):
		var p := a.lerp(b, float(i) / count)
		plan.links.append(Vector2i(last, plan.nodes.size()))
		last = plan.nodes.size()
		plan.nodes.append(_on(home, p.x, p.y))
	return last


## Emprise au sol de la pile que les chemins des bots contournent (sans son pied, très bas).
## s : ses mesures (shape).
static func obstacle(s: Dictionary) -> AABB:
	var from: float = float(s.foot) + float(s.way) * float(CRATES.low)
	var x0 := minf(from, s.end)
	return AABB(Vector3(x0, 0.0, s.z0),
			Vector3(maxf(from, s.end) - x0, s.top, float(s.z1) - float(s.z0)))


## Terrain qu'il faut libre : la pile, l'approche devant son pied et le passage jusqu'au mur.
static func ground(b: Dictionary, way := 0) -> Rect2:
	var s := shape(b, way)
	var start: float = float(s.foot) - float(s.way) * float(CRATES.apron)
	var x0 := minf(start, s.end)
	return Rect2(x0, s.z0, maxf(start, s.end) - x0, float(s.wall) - float(s.z0))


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
					b.crate_zone = ground(b) # relu à chaque maison et décor posé ensuite
					chosen.append(b)
					wanted -= 1
					break
	d.trees = d.trees.filter(func(t: Dictionary) -> bool:
		return not chosen.any(func(b: Dictionary) -> bool:
			return _within(b, (b.crate_zone as Rect2).grow(CRATES.trees), t.pos)))


static func _within(b: Dictionary, rect: Rect2, p: Vector3) -> bool:
	var local: Vector3 = Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse() * p
	return rect.has_point(Vector2(local.x, local.z))


## Rien sur ce terrain : ni bâtiment, ni escalier, ni devant de porte, ni route, ni eau,
## et le relief y est celui de la maison.
static func _fits(d: IslandData, b: Dictionary, way: int) -> bool:
	if shape(b, way).is_empty():
		return false
	# La montée sur le toit ne bute pas contre la cheminée.
	var home := BuildingPlan.make(b)
	var s := shape(b, way, home)
	var land: float = (float(s.head) + float(s.end)) * 0.5
	for part: AABB in RoofPlan.chimney(home, b.size.y):
		var at := part.get_center()
		if at.z < float(s.pane.mid) and absf(at.x - land) < part.size.x * 0.5 + float(CRATES.chimney):
			return false
	var rect := ground(b, way)
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var village: Dictionary = d.villages[b.village]
	var reach: float = village.radius - float(CRATES.rampart) if TownCatalog.WORKS.has(village.tier) else INF
	var near := d.buildings.filter(func(o: Dictionary) -> bool:
			return o != b and o.kind != "field" and Vector2(o.pos.x - b.pos.x, o.pos.z - b.pos.z).length() < 30.0)
	var nx := ceili(rect.size.x / 0.5)
	var nz := ceili(rect.size.y / 0.5)
	for i in nx + 1:
		for j in nz + 1:
			var p := xf * Vector3(rect.position.x + rect.size.x * i / nx, 0,
					rect.position.y + rect.size.y * j / nz)
			var cell := d.index_at(p.x, p.z)
			if Vector2(p.x, p.z).distance_to(village.pos) > reach \
					or d.road_dist[cell] < CRATES.road or d.river_dist[cell] < CRATES.river \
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
	if o.has("crates") and (o.crate_zone as Rect2).grow(gap).has_point(Vector2(local.x, local.z)):
		return true
	return absf(local.x) <= half.x + back and local.z >= -half.y - back and local.z <= half.y + front
