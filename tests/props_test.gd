extends SceneTree
## Les objets du décor et les coffres au modèle choisi (view/prop_looks.gd, view/chest_view.gd) : chaque lieu a son
## style, chaque modèle tient dans sa boîte de collision, rien ne disparaît avec la distance, et les râteliers de la salle
## du trône laissent la place du butin (la simulation ne les connaît pas : simple décor, où le joueur ne fait que buter). Chaque meuble emplit la boîte que connaissent les règles, et
## chaque feu brûle à sa place.
## godot --headless --path . -s tests/props_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const Themes := preload("res://src/world/lair_themes.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const PropField := preload("res://src/view/prop_field.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const LootTable := preload("res://src/game/loot_table.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const HomeFamilies := preload("res://src/world/home_families.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const CoastHomes := preload("res://src/world/coast_homes.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const CountrysideView := preload("res://src/view/countryside_view.gd")

const ISLANDS := [1, 2, 3]
const OUT := 0.5        ## ce qui peut sortir de la boîte sans gêner : bout d'un tronc, manche posé contre (m)
const HEAD := 2.0       ## … sous cette hauteur ; une toile au-dessus des têtes déborde davantage
const ROOT := 1.0        ## de combien une pierre levée ou un rocher s'enfonce en terre (m)
const STEP := 0.45       ## … et au-dessus de celle-ci, un ouvrage arrête : on n'enjambe plus (m)
const BY := 0.35         ## ce qui peut dépasser d'un bloc plein sans tromper personne (m)
const LOOSE := 0.05      ## la part d'un ouvrage qui peut se dresser hors des blocs : une herbe, un bout d'étoffe
const PASSAGE := 2.9     ## demi-largeur libre sous un étai et à l'entrée d'une grotte (m)
const LOW := 0.65       ## part de la hauteur de la boîte que l'objet remplit au moins
const AIR := 2.6        ## hauteur au plus au-dessus de la boîte : montants d'un étal, pointes d'un râtelier (m)
const FAR_FILL := 0.65  ## part de la boîte que la forme de loin remplit au moins : sans les brancards, trop minces
const BESIDE := 0.34    ## … ou cette part de la longueur d'un meuble : le tisonnier et les bûches posés à côté d'un grand âtre
const SUNK := 0.4       ## ce qui peut s'enfoncer sous le plancher, où rien ne se voit : les os plantés d'un âtre (m)
const FILL := 0.8       ## part de sa boîte qu'un meuble occupe au moins, dans chaque sens
const CEILING := 0.02   ## ce qu'il peut rester à une hotte pour toucher le plafond (m)
const JOINT := 0.2      ## d'une travée de clôture au poteau suivant (m)
const GRAZE := 0.02     ## ce qu'un coin de coffre peut mordre dans une plinthe ou un chambranle, sans que ça se voie (m)
const AROUND := 1.3     ## on regarde les murs jusqu'à cette distance d'un coffre (m)
const DOWN := 40.0      ## de quelle hauteur on regarde un toit (m)
const PATH := 0.7       ## de combien, de part et d'autre d'un mur, on regarde à travers une ouverture (m)
const FRAME := 0.12     ## place d'un cadre autour d'une ouverture : le reste doit être libre (m)
const TREAD := 0.35     ## écart permis entre le toit dessiné et celui où l'on marche (m)
const RIM := 0.2        ## le bord d'un toit, dont les ardoises et les pierres d'angle ne suivent pas le tracé au plus juste (m)
const PARAPET := 0.6    ## le mur à redans qui borde un toit au pignon, plus haut que lui (m)
const DORMERS := 0.12   ## la part d'un toit que ses lucarnes, simple décor, peuvent relever
const TREAD_FAR := 0.5  ## … et de loin
const OPENED := 0.9     ## un couvercle se relève au moins de cet angle : on voit dans le coffre

var _failed := 0


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	_styles()
	_models()
	_lairs()
	_bridges()
	_houses()
	_field()
	_furniture()
	_fires()
	_fences()
	_chests()
	_lids()
	_racks()
	print("%s objets du décor" % ("OK" if _failed == 0 else "%d échec(s)" % _failed))
	quit(1 if _failed > 0 else 0)


func _check(good: bool, what: String) -> void:
	if not good:
		_failed += 1
		printerr("ÉCHEC : " + what)


## Chaque lieu a son style : la côte, les riches, le château, le reste ; et une île a les quatre.
func _styles() -> void:
	for seed_value: int in ISLANDS:
		var data := IslandGenerator.generate(seed_value)
		var seen := {}
		for k in data.villages.size():
			var village: Dictionary = data.villages[k]
			var style := Styles.of_village(data, k)
			seen[style] = true
			_check(not village.has("coast") or style == Styles.SEA, "île %d : le village côtier %d n'a pas le style de la plage" % [seed_value, k])
			_check(style != Styles.GUILD or int(village.tier) >= Styles.RICH, "île %d : le village %d, de niveau %d, a le style des riches" % [seed_value, k, village.tier])
			_check(Styles.at(data, village.pos.x, village.pos.y) == style, "île %d : le milieu du village %d n'a pas son style" % [seed_value, k])
		_check(Styles.at(data, 0.0, IslandData.CASTLE_HALF - 4.0) == Styles.CASTLE, "île %d : la cour du château n'a pas le sien" % seed_value)
		_check(seen.size() == 3, "île %d : %d styles de village, 3 attendus" % [seed_value, seen.size()])
		for spawn: Vector3 in data.spawns:
			_check(Styles.at(data, spawn.x, spawn.z) == Styles.SEA, "île %d : un départ n'est pas à la plage" % seed_value)


## Chaque modèle existe, tient dans la boîte que connaissent les règles, et sa forme de loin a la même silhouette.
func _models() -> void:
	PropModel.prepare(PropLooks.all())
	for kind: String in PropLooks.PROPS:
		_check(not PlaceCatalog.PROPS[kind].has("shape"), "%s : deux dessins, une forme et un modèle" % kind)
		for style: int in [Styles.MIST, Styles.GUILD, Styles.SEA, Styles.CASTLE]:
			_fits(PropLooks.of(kind, style), PlaceCatalog.PROPS[kind].size)


func _fits(name: String, size: Vector3, root := 0.3) -> void:
	var points := _points(name)
	var box := _box(points)
	var low := _box(Array(points).filter(func(p: Vector3) -> bool: return p.y < HEAD))
	for axis: int in [0, 2]:
		_check(low.position[axis] > -size[axis] * 0.5 - OUT and low.end[axis] < size[axis] * 0.5 + OUT,
				"%s : sort de sa boîte de %.2f m" % [name, maxf(-size[axis] * 0.5 - low.position[axis], low.end[axis] - size[axis] * 0.5)])
	_check(box.position.y > -root and box.end.y > size.y * LOW and box.end.y < size.y + AIR,
			"%s : de %.2f à %.2f m de haut pour une boîte de %.2f m" % [name, box.position.y, box.end.y, size.y])
	var far := PropModel.new_far()
	PropModel.append_far(far, name, Transform3D.IDENTITY)
	var away := _box(far[Mesh.ARRAY_VERTEX])
	for axis: int in [0, 2]:
		_check(away.size[axis] > size[axis] * FAR_FILL,
				"%s : de loin, il n'occupe que %s d'une boîte de %s" % [name, away, size])
	_check(away.end.y > size.y * LOW, "%s : de loin, il n'a que %.2f m de haut" % [name, away.end.y])


## Les repaires des boss et les grottes : chaque objet tient dans sa boîte ; ce qu'un ouvrage dresse à hauteur d'homme est
## dans un bloc que connaissent les règles, et chaque bloc est dessiné. Un étai laisse passer.
func _lairs() -> void:
	PropModel.prepare(Themes.models())
	for theme: Dictionary in Themes.THEMES.values():
		for table: Dictionary in [theme.props, theme.get("low", {})]:
			for kind: String in table:
				if kind != "share":
					for name: String in table[kind]:
						_fits(name, PlaceCatalog.PROPS[kind].size, ROOT)
		var works: Array = theme.get("scene", []).map(func(piece: Array) -> String: return piece[0])
		if theme.has("fire"):
			works.append(theme.fire)
		for name: String in works:
			_stands(name)
		for name: String in [theme.get("frame", ""), theme.get("porch", "")]:
			if name != "":
				var inside := Array(_points(name)).filter(func(p: Vector3) -> bool: return absf(p.x) < PASSAGE and p.y > STEP and p.y < HEAD)
				_check(inside.is_empty(), "%s : le passage est encombré en %s" % [name, inside.slice(0, 2)])


func _stands(name: String) -> void:
	var body := Array(_points(name)).filter(func(p: Vector3) -> bool: return p.y > STEP and p.y < HEAD)
	var loose := body
	for post in Themes.solids(name, Transform3D.IDENTITY):
		var into := Transform3D(Basis(Vector3.UP, post.rot), post.pos).affine_inverse()
		var half: Vector3 = (post.size as Vector3) * 0.5
		var near := func(p: Vector3) -> bool:
			var q := into * p
			return absf(q.x) < half.x + BY and absf(q.z) < half.z + BY
		_check(body.any(near), "%s : rien n'est dessiné dans le bloc de %s" % [name, post.pos])
		loose = loose.filter(func(p: Vector3) -> bool: return not near.call(p))
	_check(loose.size() <= body.size() * LOOSE, "%s : %d points sur %d dressés hors des blocs, comme %s" % [name, loose.size(), body.size(), loose.slice(0, 3)])


## Un pont va d'une rive à l'autre, son tablier est là où l'on marche, et rien n'encombre le passage.
func _bridges() -> void:
	PropModel.prepare(BridgeCatalog.models())
	for style: int in BridgeCatalog.KINDS:
		var spec: Dictionary = BridgeCatalog.KINDS[style]
		for length: float in spec.lengths:
			var name := "pont%d_%d" % [int(length), spec.family]
			var points := _points(name)
			_check(_box(points).size.x > length, "%s : %.1f m de long" % [name, _box(points).size.x])
			var faces := _faces(_soup(name))
			for i in 9:
				var x := (i - 4) * length * 0.115
				var floor_y := BridgeCatalog.arch(spec.rise * length * 0.5, x / (length * 0.5))
				for z: float in [-1.0, 0.0, 1.0]:
					var hit := {}
					for foot: float in [0.0, 0.12, -0.12]: # un pied couvre le jour entre deux planches
						if hit.is_empty():
							hit = faces.intersect_segment(Vector3(x + foot, floor_y + HEAD, z), Vector3(x + foot, floor_y - 1.0, z))
					_check(not hit.is_empty() and absf(hit.position.y - floor_y) < TREAD,
							"%s : en %.1f, %.1f, le tablier est à %s, on marche à %.2f" % [name, x, z, hit.get("position"), floor_y])


## Une maison au modèle entier montre ce que connaissent les règles, de près comme de loin : on voit par ses ouvertures,
## ses murs cachent, et son toit est là où l'on marche.
func _houses() -> void:
	for kind: String in PropLooks.HOUSES:
		var home: Dictionary = HomeCatalog.HOMES[kind]
		_check(home.size_min.is_equal_approx(home.size_max), "%s : un modèle, mais plusieurs tailles" % kind)
		for family: int in PropLooks.HOUSES[kind]:
			var b := {"kind": kind, "size": home.size_min, "tint": 0.5, "look": HomeFamilies.look(kind, family)}
			var plan := BuildingPlan.make(b)
			var name := PropLooks.house(b)
			var far := PropModel.new_far()
			PropModel.append_far(far, name, Transform3D.IDENTITY)
			_house(kind, name, plan, HomeFamilies.parts(b), _faces(_soup(name)), TREAD)
			_house(kind, name + " de loin", plan, HomeFamilies.parts(b), _faces(_flat(far)), TREAD_FAR)


func _plot(box: AABB) -> Rect2:
	return Rect2(box.position.x, box.position.z, box.size.x, box.size.z)


func _house(kind: String, name: String, plan: Dictionary, parts: Array, faces: TriangleMesh, tread: float) -> void:
	var flue := RoofPlan.chimney(plan, 0.0)
	var added := flue.duplicate() # tourelle, vigie : le toit est dessous
	for part: Array in parts:
		added.append(part[1])
	var holes: Array[Dictionary] = []
	holes.assign(plan.windows)
	holes.append({"side": 0, "line": plan.door_z, "at": plan.door_x, "w": plan.door_w, "lo": BuildingPlan.FLOOR, "hi": plan.door_h})
	for hole in holes:
		if hole.side == 1 and flue.any(func(box: AABB) -> bool: return box.position.x < hole.at and hole.at < box.end.x):
			continue # derrière le conduit de l'âtre
		var shut := 0
		for u: float in [-1.0, 0.0, 1.0]:
			for v: float in [0.0, 0.5, 1.0]:
				var along: float = hole.at + u * (hole.w * 0.5 - FRAME)
				var up := lerpf(hole.lo + FRAME, hole.hi - FRAME, v)
				var out := Vector3(0, 0, PATH) if hole.side < 2 else Vector3(PATH, 0, 0)
				var at := Vector3(along, up, hole.line) if hole.side < 2 else Vector3(hole.line, up, along)
				if faces.intersect_segment(at - out, at + out):
					shut += 1
		_check(shut == 0, "%s : l'ouverture en %.1f du côté %d est bouchée en %d points sur 9" % [name, hole.at, hole.side, shut])
	var rects := {"tent": [], "deck": []}
	for block: Array in HomeCatalog.HOMES[kind].get("blocks", []):
		if rects.has(block[0]):
			rects[block[0]].append(Rect2(block[1], block[2], block[3] - block[1], block[4] - block[2]).grow(0.01))
	for box: AABB in plan.walls:
		var thin := 0 if box.size.x < box.size.z else 2
		var tent: Array = rects.tent.filter(func(rect: Rect2) -> bool: return rect.encloses(_plot(box)))
		if box.position.y > 0.0 and rects.deck.any(func(rect: Rect2) -> bool: return rect.encloses(_plot(box))):
			thin = 1 # un plancher se traverse de haut en bas
		var out := Vector3.ZERO
		out[thin] = PATH if tent.is_empty() else (tent[0].size.x if thin == 0 else tent[0].size.y) * 0.5 # une tente est creuse : on regarde d'un pan à l'autre
		_check(not faces.intersect_segment(box.get_center() - out, box.get_center() + out).is_empty(),
				"%s : on voit à travers le mur %s" % [name, box])
	var deep := 0.0
	var seen := 0
	var above := 0
	for pan: Dictionary in plan.roof:
		var area: Rect2 = pan.area.grow(-RIM)
		for i in 9:
			for j in 5:
				var p := area.position + area.size * Vector2(i / 8.0, j / 4.0)
				if not RoofPlan.covers(pan, p.x, p.y) or added.any(func(box: AABB) -> bool:
						return _plot(box).grow(TREAD).has_point(p)):
					continue
				var hit := faces.intersect_segment(Vector3(p.x, DOWN, p.y), Vector3(p.x, 0.0, p.y))
				var off := -INF if hit.is_empty() else float(hit.position.y - RoofPlan.top(plan.roof, p.x, p.y))
				deep = minf(deep, off)
				seen += 1
				var q := p[pan.axis]
				above += int(off > tread and (plan.verge >= plan.overhang or minf(q - pan.from, pan.to - q) > PARAPET))
	_check(deep > -tread, "%s : le toit dessiné est à %.2f m sous celui où l'on marche" % [name, -deep])
	_check(above <= seen * DORMERS, "%s : %d points sur %d du toit dépassent de celui où l'on marche" % [name, above, seen])


static func _faces(soup: PackedVector3Array) -> TriangleMesh:
	var out := TriangleMesh.new()
	out.create_from_faces(soup)
	return out


## Les triangles d'un modèle, de près, à la file.
func _soup(name: String) -> PackedVector3Array:
	var holder := Node3D.new()
	var out := PackedVector3Array()
	for piece in PropModel.build(holder, name):
		out.append_array(_flat(piece.mesh.surface_get_arrays(0)))
	holder.free()
	return out


static func _flat(arrays: Array) -> PackedVector3Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var out := PackedVector3Array()
	for k: int in arrays[Mesh.ARRAY_INDEX]:
		out.append(points[k])
	return out


func _points(name: String) -> PackedVector3Array:
	var holder := Node3D.new()
	var out := PackedVector3Array()
	for piece in PropModel.build(holder, name):
		out.append_array(piece.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])
	holder.free()
	return out


func _box(points: Variant) -> AABB:
	var out := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		out = out.expand(p)
	return out


## Dans chaque sorte de bâtiment et chaque style, un meuble emplit sa boîte sans en sortir ni percer le plafond : les
## règles ne connaissent que cette boîte.
func _furniture() -> void:
	var boxes := {} # modèle -> [boîte entière, boîte sous le haut de celle des règles]
	var kinds := {}
	for b: Dictionary in IslandGenerator.generate(1).buildings:
		if kinds.has(b.kind) or not HomeCatalog.HOMES.has(b.kind) or HomeCatalog.style_of(b).get("made", false):
			continue
		var plan := BuildingPlan.make(b)
		for item: Dictionary in plan.furniture:
			if not HomeFittings.drawn(item.kind):
				continue
			kinds[b.kind] = true
			for style: int in PropLooks.TOWNS:
				var placed := AABB()
				for one: Array in HomeFittings.furniture(plan, item, style):
					var points: PackedVector3Array = boxes.get_or_add(one[0], _points(one[0]))
					var box := _box((one[1] as Transform3D) * points)
					placed = box if placed.size == Vector3.ZERO else placed.merge(box)
				var what := "%s, %s de style %d" % [b.kind, item.kind, style]
				var room: AABB = item.box
				for axis: int in [0, 2]:
					var out := maxf(OUT, room.size[axis] * BESIDE)
					_check(placed.position[axis] > room.position[axis] - out and placed.end[axis] < room.end[axis] + out,
							"%s : sort de sa boîte, %s pour %s" % [what, placed, room])
					_check(placed.size[axis] > room.size[axis] * FILL, "%s : trop petit, %s pour %s" % [what, placed, room])
				var foot := placed.position.y - room.position.y
				_check(foot < 0.1 and foot > -SUNK, "%s : ne pose pas au sol (%.2f m)" % [what, foot])
				_check(placed.end.y > room.position.y + room.size.y * FILL, "%s : trop bas (%.2f m)" % [what, placed.end.y])
				_check(plan.get("open", false) or placed.end.y < float(plan.split) - CEILING, "%s : perce le plafond (%.2f m)" % [what, placed.end.y])
	_check(kinds.size() > 6, "%d sortes de bâtiment meublées seulement" % kinds.size())


## Ce qui éclaire a sa lueur, ce qui brûle a sa flamme ; la lanterne d'une porte garde la sienne au même endroit, dehors,
## dans tous les styles.
func _fires() -> void:
	for kind: String in ["lantern", "street_lamp", "torch", "brazier", "hearth"]:
		for style: int in PropLooks.TOWNS:
			var name := PropLooks.of(kind, style)
			var fires := PropModel.fires(name)
			_check(not fires.get("halos", []).is_empty(), "%s n'a pas de lueur" % name)
			_check(kind in ["lantern", "street_lamp"] or not fires.get("flames", []).is_empty(), "%s n'a pas de flamme" % name)
	var b := {"kind": "house", "size": Vector3(9.6, 3.8, 7.6), "pos": Vector3.ZERO, "rot": 0.0, "tint": 0.3}
	var plan := BuildingPlan.make(b)
	for style: int in PropLooks.TOWNS:
		var one: Array = HomeFittings.outside(b, plan, style)[0]
		var halo: Array = PropModel.fires(one[0]).halos[0]
		var at: Vector3 = (one[1] as Transform3D) * Vector3(halo[0], halo[1], halo[2])
		_check(at.z > plan.door_z and absf(at.x - plan.door_x - plan.door_w * 0.5 - HomeFittings.LANTERN.x) < 0.01
				and absf(at.y - plan.door_h + HomeFittings.LANTERN.y) < 0.01, "lanterne de style %d mal accrochée : %s" % [style, at])


## Une travée de clôture va d'un poteau au suivant.
func _fences() -> void:
	for style: int in PropLooks.TOWNS:
		var box := _box(_points(PropLooks.of("fence", style)))
		_check(absf(box.position.x) < JOINT and absf(box.end.x - CountrysideView.BAY) < JOINT,
				"travée de style %d : de %.2f à %.2f m pour %.2f m" % [style, box.position.x, box.end.x, CountrysideView.BAY])


## D'où qu'on regarde, un objet est dessiné : à part, ou avec ceux de son carré.
func _field() -> void:
	var field := PropField.new()
	root.add_child(field)
	var spots := [Vector3(2, 0, 3), Vector3(30, 1, 30), Vector3(14, 0, 9), Vector3(200, 4, -70)]
	for at: Vector3 in spots:
		field.add("charrette_1", Transform3D(Basis(Vector3.UP, at.x), at))
	field.finish()
	var squares := field.get_children().filter(func(node: Node) -> bool: return node is MeshInstance3D)
	_check(squares.size() == 2, "%d mailles communes, 2 attendues" % squares.size())
	for holder: Node in field.get_children():
		if holder is MeshInstance3D:
			continue
		for piece: MeshInstance3D in holder.get_children():
			if piece.visibility_range_end < PropField.MERGED: # une touffe, un emblème peint
				continue
			var middle := piece.global_transform * piece.get_aabb().get_center()
			var covered := squares.any(func(square: MeshInstance3D) -> bool:
					var centre := square.global_transform * square.get_aabb().get_center()
					return square.visibility_range_begin + centre.distance_to(middle) <= piece.visibility_range_end + 0.01)
			_check(covered, "une pièce s'efface à %.1f m avant que la maille commune la remplace" % piece.visibility_range_end)
	field.free()


## Les trois coffres, fermés puis ouverts, à la taille demandée.
func _chests() -> void:
	for style: int in ChestView.LOOKS:
		for size: Vector3 in [Vector3(1.1, 0.6, 0.7), Vector3(0.85, 0.55, 0.65), Vector3(1.2, 0.65, 0.8)]:
			var chest := ChestView.make(style, size)
			root.add_child(chest)
			var box := _box_of(chest)
			_check(absf(box.size.x - size.x) < 0.32 and absf(box.size.z - size.z) < 0.2 and absf(box.position.y) < 0.02,
					"coffre %d : %s pour une boîte de %s" % [chest.look, box.size, size])
			_check(not chest.is_open(), "un coffre neuf est ouvert")
			chest.set_open(true)
			_check(chest.is_open() and chest.find_children("*", "MeshInstance3D", true, false).filter(
					func(node: MeshInstance3D) -> bool: return node.visible).size() == 2, "coffre ouvert : ni caisse ni couvercle")
			chest.set_open(false)
			_check(not chest.is_open() and _box_of(chest).is_equal_approx(box), "coffre mal refermé")
			chest.free()


## Dans chaque sorte de maison, ni un coffre fermé ni son couvercle, en s'ouvrant, ne passe à travers ce qui est dessiné.
func _lids() -> void:
	var kinds := {}
	var ends := {} # maille -> ses points les plus avancés, de tous les côtés
	var data := IslandGenerator.generate(1)
	for b: Dictionary in data.buildings:
		if kinds.has(b.kind) or not BuildingPlan.enterable(b.kind):
			continue
		var plan := BuildingPlan.make(b)
		var chests: Array = (plan.furniture + plan.above).filter(func(item: Dictionary) -> bool: return item.kind == "chest")
		if chests.is_empty():
			continue
		kinds[b.kind] = true
		var drawn := {} # famille de la maison -> ses triangles
		for family: int in PropLooks.HOUSES.get(b.kind, [0]):
			var name := PropLooks.house({"kind": b.kind, "look": {"family": family}})
			drawn[family] = _drawn(data, b, plan) if name == "" else _soup(name)
		for item: Dictionary in chests:
			var place := HomeMesh.chest_place(item)
			var size: Vector3 = item.box.size
			for style: int in ([Styles.SEA] if b.kind in CoastHomes.HOMES else PropLooks.TOWNS):
				var walls: PackedVector3Array = drawn[style] if drawn.has(style) else drawn[drawn.keys()[0]]
				walls = _close(walls, place.origin)
				var chest := ChestView.make(style, Vector3(size.z, size.y, size.x) if item.front.x != 0.0 else size)
				chest.settle(Transform3D.IDENTITY, place, BuildingPlan.around(plan, item))
				root.add_child(chest)
				var heart := chest.transform * Vector3(0, size.y * 0.75, 0.15)
				var deep := _through(chest, heart, walls, ends)
				chest.set_open(true)
				var lid: MeshInstance3D = chest.find_children("*", "MeshInstance3D", true, false).back()
				for part: float in [0.5, 0.75, 1.0]:
					lid.rotation.x = chest.widest * part
					deep = maxf(deep, _through(chest, heart, walls, ends))
				_check(deep < GRAZE, "%s, coffre de style %d : traverse un mur de %.2f m" % [b.kind, style, deep])
				_check(chest.widest > OPENED, "%s, coffre de style %d : ne s'ouvre que de %.2f" % [b.kind, style, chest.widest])
				chest.free()
	_check(kinds.size() > 15, "%d sortes de maison à coffre seulement" % kinds.size())


## Ceux de ces triangles qui passent près de là.
func _close(drawn: PackedVector3Array, at: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	for k in range(0, drawn.size(), 3):
		if AABB(drawn[k], Vector3.ZERO).expand(drawn[k + 1]).expand(drawn[k + 2]).grow(AROUND).has_point(at):
			out.append_array(drawn.slice(k, k + 3))
	return out


## Les triangles dessinés d'une maison, dans son repère : les siens, ou ceux du modèle de son village quand il la dessine.
func _drawn(data: IslandData, b: Dictionary, plan: Dictionary) -> PackedVector3Array:
	var out := PackedVector3Array()
	if not HomeCatalog.style_of(b).get("made", false):
		var parts: Array[MeshBuilder] = [MeshBuilder.new(), MeshBuilder.new(), MeshBuilder.new(), MeshBuilder.new()]
		HomeMesh.build(parts[0], parts[1], Transform3D.IDENTITY, b, plan, 0.0, parts[2], parts[3])
		for part in parts:
			out.append_array(part.verts)
		return out
	var village: Dictionary = data.villages[b.village]
	var into := Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse() * CoastPlan.frame(village)
	for cell: Dictionary in SiteModel.prepare(village.coast).lots[""]:
		if (into * (cell.mesh as Mesh).get_aabb()).intersects(AABB(b.size * -0.5, b.size)):
			var arrays: Array = cell.mesh.surface_get_arrays(0)
			var at: PackedVector3Array = into * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
			for k: int in arrays[Mesh.ARRAY_INDEX]:
				out.append(at[k])
	return out


## De combien ce qui se voit du coffre dépasse derrière ces triangles, vu de son cœur.
func _through(chest: Node3D, heart: Vector3, walls: PackedVector3Array, ends: Dictionary) -> float:
	var out := 0.0
	for node: MeshInstance3D in chest.find_children("*", "MeshInstance3D", true, false):
		if not node.visible:
			continue
		if not ends.has(node.mesh):
			ends[node.mesh] = _ends(node.mesh)
		for p: Vector3 in node.global_transform * (ends[node.mesh] as PackedVector3Array):
			for k in range(0, walls.size(), 3):
				var hit: Variant = Geometry3D.segment_intersects_triangle(heart, p, walls[k], walls[k + 1], walls[k + 2])
				if hit != null:
					out = maxf(out, p.distance_to(hit))
	return out


## Les points les plus avancés d'une maille, de tous les côtés.
func _ends(mesh: Mesh) -> PackedVector3Array:
	var points := PackedVector3Array()
	for k in mesh.get_surface_count():
		points.append_array(mesh.surface_get_arrays(k)[Mesh.ARRAY_VERTEX])
	var out := PackedVector3Array()
	for turn in 12:
		for tilt: float in [-60.0, -20.0, 15.0, 45.0, 75.0]:
			var way := Basis.from_euler(Vector3(deg_to_rad(tilt), turn * TAU / 12.0, 0.0)) * Vector3.FORWARD
			var best := points[0]
			for p in points:
				if p.dot(way) > best.dot(way):
					best = p
			out.append(best)
	return out


func _box_of(chest: Node3D) -> AABB:
	var out := AABB()
	for node: MeshInstance3D in chest.find_children("*", "MeshInstance3D", true, false):
		if node.visible:
			var box := node.global_transform * node.get_aabb()
			out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


## Les râteliers de la salle du trône : adossés aux murs, dans la salle, hors du butin et du trône.
func _racks() -> void:
	var size: Vector3 = PlaceCatalog.PROPS[ThroneHall.RACK].size
	var deep := size.z
	var walls := ThroneHall.walls()
	_check(ThroneHall.racks().size() == ThroneHall.BANNERS.size() * 3, "il manque un râtelier sous une bannière")
	for at: Transform3D in ThroneHall.racks():
		var box := at * AABB(Vector3(-size.x * 0.5, 0.0, -size.z * 0.5), size)
		for corner in 4:
			var p := Vector3(box.position.x if corner % 2 == 0 else box.end.x, 0, box.position.z if corner < 2 else box.end.z)
			_check(ThroneHall.inside(p.x, p.z), "un râtelier sort de la salle : %s" % p)
			_check(maxf(absf(p.x), absf(p.z)) > ThroneHall.HALF - deep - 0.2 and maxf(absf(p.x), absf(p.z)) > LootTable.HALL_RING[1],
					"un râtelier prend la place du butin : %s" % p)
		_check(not walls.any(func(wall: AABB) -> bool: return wall.grow(-0.01).intersects(box)), "un râtelier traverse un mur ou le trône : %s" % box)
