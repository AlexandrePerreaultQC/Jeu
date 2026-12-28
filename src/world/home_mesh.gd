extends RefCounted
## Maillage des bâtiments où l'on entre, tiré de leur plan (building_plan.gd) : ce que
## l'on voit correspond aux murs que la simulation connaît.

const BuildingPlan := preload("res://src/world/building_plan.gd")
const StableCatalog := preload("res://src/world/stable_catalog.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const SurfaceSettings := preload("res://src/view/surface_settings.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const HomeGreenery := preload("res://src/world/home_greenery.gd")
const LairMesh := preload("res://src/world/lair_mesh.gd")
const DecorMesh := preload("res://src/world/decor_mesh.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")

const FLOOR := BuildingPlan.FLOOR
const STONE := Color(0.66, 0.63, 0.58, Surface.STONE)
const STONE_DARK := Color(0.50, 0.47, 0.45, Surface.STONE)
const POT := Color(0.56, 0.33, 0.23, Surface.PLASTER) ## terre cuite, sur les cheminées
const POT_HIGH := 0.34
const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const PLANK := Color(0.55, 0.39, 0.24)
const TILE := Color(0.72, 0.31, 0.19)
const GLASS := Color(0.16, 0.19, 0.24)
const LINEN := Color(0.85, 0.80, 0.70)
const FLAME := Color(1.0, 0.55, 0.15)
const HAY := Color(0.82, 0.66, 0.26)
const LAMP := Color(1.0, 0.80, 0.42)
const IRON := Color(0.30, 0.30, 0.33)
const LID := 0.2              ## épaisseur du couvercle d'un coffre


## mb : maillage éclairé ; glow : maillage qui brille seul (flammes, lanternes) ; detail :
## menu dessin des façades et des toits, affiché de près seulement ; inner : l'intérieur
## (lames du plancher, charpente, meubles), affiché de plus près encore.
static func build(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, b: Dictionary,
		plan: Dictionary, depth: float, detail: MeshBuilder, inner: MeshBuilder) -> void:
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var tint: float = b.tint
	var style: Dictionary = HomeCatalog.style_of(b)
	if plan.get("open", false):
		_site(mb, glow, xf, style, plan, tint, depth)
		return
	if style.get("made", false): # murs, toit et porte : voir view/site_model.gd
		for item: Dictionary in plan.furniture:
			_furniture(inner, glow, xf, item, plan, tint)
		if plan.has("stage"):
			_stage(inner, glow, xf, plan.stage)
		return
	var wall: Color = (style.wall_colors[0] as Color).lerp(style.wall_colors[1], tint)
	var roof: Color = (style.roof_colors[0] as Color).lerp(style.roof_colors[1], tint)
	wall = Color(FacadeMesh.shade(wall, tint), Surface.FACADES.get(style.get("facade", ""), Surface.PLASTER))
	roof = Color(FacadeMesh.shade(roof, 1.0 - tint), Surface.COVERS.get(style.get("cover", ""), Surface.PLANKS))
	var trim: Color = style.trim
	# « detail » : le menu dessin (sans ombre, caché au loin). Tout ce qui ne se voit que de près
	# y va ; l'intérieur va dans « inner » : les grandes maisons ne coûtent presque rien de plus au loin.
	# Fondations et plancher, aile par aile.
	for wing: Dictionary in plan.wings:
		var r: Rect2 = wing.rect
		mb.box(xf, Vector3(r.position.x, -depth, r.position.y), Vector3(r.end.x, FLOOR - 0.03, r.end.y), STONE_DARK)
		mb.box(xf, Vector3(r.position.x + 0.02, FLOOR - 0.03, r.position.y + 0.02),
				Vector3(r.end.x - 0.02, FLOOR, r.end.y - 0.02), PLANK)
		var boards := int(r.size.x / 1.1)
		for k in range(1, boards):
			var x := r.position.x + k * r.size.x / boards
			inner.box(xf, Vector3(x - 0.02, FLOOR, r.position.y + 0.1), Vector3(x + 0.02, FLOOR + 0.006, r.end.y - 0.1), WOOD)
	for box: AABB in plan.walls:
		mb.box(xf, box.position, box.end, Color(wall, Surface.PLASTER))
	_corners(mb, xf, style, plan, trim)
	for face: Dictionary in plan.faces:
		_side(mb, detail, xf, plan, style, face, trim)
	_roof(mb, xf, style, plan, roof, wall)
	_beams(inner, xf, style, plan)
	_door(mb, glow, xf, plan, plan.door_z, trim, style.get("lamp", true))
	FacadeMesh.build(mb, detail, xf, b, plan, style, wall, roof)
	if style.has("greenery"):
		HomeGreenery.build(detail, xf, b, plan, style.greenery)
	for item: Dictionary in plan.furniture + plan.above:
		_furniture(inner, glow, xf, item, plan, tint)
	if plan.has("stage"):
		_stage(inner, glow, xf, plan.stage)
	if style.get("hitch", false):
		_hitch(mb, xf)
	if style.get("sign", false):
		_sign(mb, glow, xf, plan)
	if plan.has("hearth"):
		_chimney(mb, xf, plan, s.y)
	if style.get("worn", false):
		_wear(mb, xf, plan, s.x * 0.5, s.z * 0.5, tint)


## Lieu à ciel ouvert : un sol usé, les blocs du plan selon leur matière, puis les meubles.
## Ce qui est dessiné tient dans les boîtes que connaît la simulation ; seuls le fanion, la
## voile et les touffes (hauts ou plats) en sortent.
static func _site(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, style: Dictionary,
		plan: Dictionary, tint: float, depth: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(tint * 100000.0)
	var half := Vector2(style.size_min.x, style.size_min.z) * 0.5
	var floor_color: Color = style.floor_color
	if style.get("floor", "") == "earth": # sans quoi la terre battue prend le veinage du bois
		floor_color.a = SurfaceSettings.RAW_ROCK
	_ground(mb, xf, half, floor_color, style.get("outline", []), depth, rng)
	for k in plan.walls.size():
		var box: AABB = plan.walls[k]
		match plan.materials[k]:
			"stone":
				_masonry(mb, xf, box, rng)
			"rubble":
				_rubble(mb, xf, box, rng)
			"hull":
				_planking(mb, xf, box, rng)
			"deck":
				mb.box(xf, box.position, box.end, PLANK.darkened(0.2))
				for x in range(1, int(box.size.x / 0.45)):
					mb.box(xf, Vector3(box.position.x + x * 0.45, box.end.y, box.position.z),
							Vector3(box.position.x + x * 0.45 + 0.03, box.end.y + 0.008, box.end.z), WOOD_DARK)
			"beam":
				mb.box(xf, box.position, box.end, WOOD_DARK)
			"flagpole": # le mât du fanion des bandits
				mb.box(xf, box.position, box.end, WOOD_DARK)
				_flag(mb, xf, Vector3(box.end.x, box.end.y, box.get_center().z), 3.2, 1.8, Color(0.72, 0.09, 0.07))
			"mast":
				var c := box.get_center()
				mb.cone(xf, Vector3(c.x, box.position.y, c.z), box.size.x * 0.55, box.size.x * 0.38,
						box.size.y, 7, WOOD)
				mb.box(xf, Vector3(c.x - 1.9, box.end.y - 0.9, c.z - 0.06), Vector3(c.x + 1.9, box.end.y - 0.74, c.z + 0.06), WOOD_DARK)
				# Voile en lambeaux sous la vergue.
				for n in 6:
					var x := c.x - 1.8 + n * 0.6
					var low := box.end.y - 1.6 - rng.randf() * 1.4
					mb.box(xf, Vector3(x, low, c.z - 0.02), Vector3(x + 0.52, box.end.y - 0.9, c.z + 0.02),
							LINEN.darkened(0.12 + 0.12 * rng.randf()))
			"wood":
				_stakes(mb, xf, box, rng)
			"tent":
				if box.position.y < 0.01: # une tente par pile de boîtes
					_tent(mb, xf, box, rng)
	for item: Dictionary in plan.furniture:
		_furniture(mb, glow, xf, item, plan, tint)


## Sol foulé au niveau du plancher : le contour donné, sinon un rectangle aux bords irréguliers.
static func _ground(mb: MeshBuilder, xf: Transform3D, half: Vector2, color: Color, outline: Array,
		depth: float, rng: RandomNumberGenerator) -> void:
	const SIDES := 20
	var ring: Array = outline.duplicate()
	for k in (SIDES if ring.is_empty() else 0):
		var v := Vector2.from_angle(k * TAU / SIDES)
		var reach := 1.0 / maxf(absf(v.x), absf(v.y)) # jusqu'au rectangle
		ring.append(v * reach * half * rng.randf_range(0.93, 1.02))
	var centre := Vector3(0, FLOOR - 0.01, 0)
	var down := Vector3.DOWN * minf(depth, 0.6)
	for k in ring.size():
		var p: Vector2 = ring[k]
		var q: Vector2 = ring[(k + 1) % ring.size()]
		var a := Vector3(p.x, FLOOR - 0.01, p.y)
		var b := Vector3(q.x, FLOOR - 0.01, q.y)
		mb.tri(xf * centre, xf * b, xf * a, color)
		mb.quad(xf * a, xf * b, xf * (b + down), xf * (a + down), color.darkened(0.25))
	# Dalles cassées, planches ou terre tassée au ras du sol.
	for n in 26:
		var p := Vector2(rng.randf_range(-0.65, 0.65), rng.randf_range(-0.65, 0.65)) * half
		var s := Vector2(rng.randf_range(0.12, 0.45), rng.randf_range(0.12, 0.45))
		mb.box(xf, Vector3(p.x - s.x, FLOOR - 0.03, p.y - s.y), Vector3(p.x + s.x, FLOOR + 0.004 * (n % 3), p.y + s.y),
				color.lightened(rng.randf_range(0.03, 0.14)))


## Mur de pierres : assises de teintes différentes, sommet moussu et ébréché.
static func _masonry(mb: MeshBuilder, xf: Transform3D, box: AABB, rng: RandomNumberGenerator) -> void:
	const COURSE := 0.45
	var lo := box.position
	var hi := box.end
	var along_x := box.size.x >= box.size.z
	var length := box.size.x if along_x else box.size.z
	var count := maxi(roundi(box.size.y / COURSE), 1)
	var step := box.size.y / count
	for row in count:
		var y := lo.y + row * step
		var from := 0.0
		while from < length - 0.01:
			var to := minf(from + rng.randf_range(0.7, 1.5), length)
			if length - to < 0.4:
				to = length
			# Chaque pierre ressort un peu ou pas : les joints se voient.
			var out := 0.035 * rng.randf()
			var a := Vector3(lo.x + from, y, lo.z - out) if along_x else Vector3(lo.x - out, y, lo.z + from)
			var b := Vector3(lo.x + to - 0.02, y + step - 0.025, hi.z + out) if along_x \
					else Vector3(hi.x + out, y + step - 0.025, lo.z + to - 0.02)
			mb.box(xf, a, b, STONE_DARK.lerp(STONE, rng.randf()))
			from = to
	mb.box(xf, lo + Vector3(0.02, 0, 0.02), hi - Vector3(0.02, 0.03, 0.02), STONE_DARK.darkened(0.3))
	if hi.y < 1.0 or lo.y > 1.0:
		return
	for n in int(length / 0.9):
		var t := rng.randf_range(0.2, length - 0.2)
		var at := Vector3(lo.x + t, hi.y, box.get_center().z) if along_x else Vector3(box.get_center().x, hi.y, lo.z + t)
		mb.blob(at, Vector3(0.28, 0.1, 0.28) , Color(0.27, 0.38, 0.17) if n % 2 == 0 else STONE, 0.3, rng.randi())


## Éboulis : des blocs empilés qui remplissent la boîte.
static func _rubble(mb: MeshBuilder, xf: Transform3D, box: AABB, rng: RandomNumberGenerator) -> void:
	var lo := box.position
	var size := box.size
	for row in 3:
		var h := size.y / 3.0
		var across := 3 - row / 2
		for i in across:
			for j in 2:
				var w := Vector3(size.x / across, h, size.z / 2.0)
				var at := lo + Vector3(i * w.x, row * h, j * w.z)
				if row == 2 and rng.randf() < 0.4:
					continue
				var cut := Vector3(rng.randf_range(0.0, 0.12), 0, rng.randf_range(0.0, 0.12))
				mb.box(xf, at + cut, at + w - cut - Vector3(0, rng.randf_range(0.0, 0.08), 0),
						STONE_DARK.lerp(STONE, rng.randf()))


## Bordé d'une coque : virures sombres, une planche sur deux plus claire.
static func _planking(mb: MeshBuilder, xf: Transform3D, box: AABB, rng: RandomNumberGenerator) -> void:
	var lo := box.position
	var hi := box.end
	var count := maxi(roundi(box.size.y / 0.3), 1)
	var step := box.size.y / count
	for row in count:
		var y := lo.y + row * step
		var tone := Color(0.34, 0.22, 0.13).lerp(Color(0.47, 0.33, 0.20), fposmod(row * 0.62 + rng.randf() * 0.2, 1.0))
		if row == count - 1:
			tone = WOOD_DARK
		mb.box(xf, Vector3(lo.x, y, lo.z), Vector3(hi.x, y + step - 0.025, hi.z), tone)
		mb.box(xf, Vector3(lo.x + 0.03, y + step - 0.025, lo.z + 0.03), Vector3(hi.x - 0.03, y + step, hi.z - 0.03),
				WOOD_DARK.darkened(0.4))


## Palissade : des pieux pointus, côte à côte.
static func _stakes(mb: MeshBuilder, xf: Transform3D, box: AABB, rng: RandomNumberGenerator) -> void:
	var along_x := box.size.x >= box.size.z
	var length := box.size.x if along_x else box.size.z
	var count := maxi(roundi(length / 0.34), 1)
	var step := length / count
	var c := box.get_center()
	for k in count:
		var t := (k + 0.5) * step
		var at := Vector3(box.position.x + t, box.position.y, c.z) if along_x \
				else Vector3(c.x, box.position.y, box.position.z + t)
		var h := box.size.y - rng.randf_range(0.0, 0.18)
		var tone := WOOD.lerp(Color(0.52, 0.38, 0.22), rng.randf())
		mb.cone(xf, at, 0.175, 0.16, h - 0.25, 6, tone)
		mb.cone(xf, at + Vector3(0, h - 0.25, 0), 0.16, 0.0, 0.25, 6, tone.lightened(0.15))
	for y: float in [0.45, box.size.y - 0.65]:
		var r := Vector3(0, 0, 0.19) if along_x else Vector3(0.19, 0, 0)
		var a := Vector3(box.position.x, y, c.z) if along_x else Vector3(c.x, y, box.position.z)
		var b := Vector3(box.end.x, y + 0.1, c.z) if along_x else Vector3(c.x, y + 0.1, box.end.z)
		mb.box(xf, a - r, b + r, WOOD_DARK)


## Tente de toile : parois basses et deux pans jusqu'au faîte. low : sa boîte du bas.
static func _tent(mb: MeshBuilder, xf: Transform3D, low: AABB, rng: RandomNumberGenerator) -> void:
	var cloth := Color(0.62, 0.53, 0.38).lerp(Color(0.45, 0.40, 0.30), rng.randf())
	var along_z := low.size.z >= low.size.x
	var c := low.get_center()
	# Repère de la tente : x en travers, z le long du faîte.
	var f := xf * Transform3D(Basis.IDENTITY if along_z else Basis(Vector3.UP, PI * 0.5), Vector3(c.x, 0, c.z))
	var w := (low.size.x if along_z else low.size.z) * 0.5
	var l := (low.size.z if along_z else low.size.x) * 0.5
	var eaves := BuildingPlan.TENT_STEPS[1] * 0.6
	var top: float = BuildingPlan.TENT_STEPS[-1] + 0.15
	mb.box(f, Vector3(-w, 0, -l), Vector3(w, eaves, l), cloth.darkened(0.12))
	for s: float in [-1.0, 1.0]:
		var a := f * Vector3(s * w, eaves, -l)
		var b := f * Vector3(s * w, eaves, l)
		var d := f * Vector3(0, top, l)
		var e := f * Vector3(0, top, -l)
		if s > 0.0:
			mb.quad(a, e, d, b, cloth)
		else:
			mb.quad(a, b, d, e, cloth.darkened(0.08))
	for z: float in [-l, l]:
		var a := f * Vector3(-w, eaves, z)
		var b := f * Vector3(w, eaves, z)
		var p := f * Vector3(0, top, z)
		if z > 0.0:
			mb.tri(a, b, p, cloth.darkened(0.16))
		else:
			mb.tri(b, a, p, cloth.darkened(0.16))
	# Ouverture sombre d'un bout, faîtière et bande rouge.
	mb.tri(f * Vector3(-w * 0.45, 0.02, l + 0.012), f * Vector3(w * 0.45, 0.02, l + 0.012),
			f * Vector3(0, top * 0.72, l + 0.012), Color(0.09, 0.07, 0.05))
	mb.box(f, Vector3(-0.05, top - 0.03, -l - 0.2), Vector3(0.05, top + 0.07, l + 0.2), WOOD_DARK)
	mb.box(f, Vector3(-w - 0.015, eaves - 0.14, -l - 0.015), Vector3(w + 0.015, eaves - 0.04, l + 0.015),
			Color(0.55, 0.12, 0.09))


## Fanion en pointe, visible des deux côtés.
static func _flag(mb: MeshBuilder, xf: Transform3D, top: Vector3, length: float, height: float,
		color: Color) -> void:
	var a := xf * top
	var b := xf * (top + Vector3(length, -height * 0.55, 0))
	var c := xf * (top + Vector3(0, -height, 0))
	mb.tri(a, c, b, color)
	mb.tri(a, b, c, color)


## Chalet abandonné : mousse sur le toit, coulures au mur, volet tombé.
static func _wear(mb: MeshBuilder, xf: Transform3D, plan: Dictionary,
		hx: float, hz: float, tint: float) -> void:
	const MOSS := Color(0.27, 0.36, 0.16)
	for k in 5:
		var side := 1.0 if k % 2 == 0 else -1.0
		var x := lerpf(-hx + 0.5, hx - 0.5, fposmod(tint * 7.3 + k * 0.37, 1.0))
		var t := 0.12 + 0.5 * fposmod(tint * 3.1 + k * 0.53, 1.0) # du bord vers le faîte
		var w := 0.28 + 0.3 * fposmod(tint * 5.7 + k * 0.29, 1.0)
		var pan := RoofPlan.slope(plan, 0, side)
		var at := func(px: float, u: float) -> Vector3:
			var z: float = pan.mid + side * pan.reach * (1.0 - u)
			return xf * Vector3(px, RoofPlan.height(pan, px, z) + 0.04, z)
		var a: Vector3 = at.call(x - w, t)
		var b: Vector3 = at.call(x + w * 0.7, t + 0.04)
		var c: Vector3 = at.call(x + w, t + 0.22)
		var e: Vector3 = at.call(x - w * 0.6, t + 0.18)
		for tri: Array in [[a, b, c], [a, c, e], [a, c, b], [a, e, c]]: # visible des deux côtés
			mb.tri(tri[0], tri[1], tri[2], MOSS)
	for k in 3:
		var x := lerpf(-hx + 0.3, hx - 0.3, fposmod(tint * 4.4 + k * 0.41, 1.0))
		mb.box(xf, Vector3(x - 0.14, 0.0, -hz - 0.012), Vector3(x + 0.14, 0.5 + 0.3 * k, -hz), MOSS.darkened(0.25))
	# Un volet tombé contre le mur.
	var fallen := xf * Transform3D(Basis(Vector3.RIGHT, -0.35), Vector3(-hx * 0.55, 0.05, hz + 0.3))
	mb.box(fallen, Vector3(-0.25, 0, -0.04), Vector3(0.25, 0.75, 0.04), WOOD_DARK)


## Décor d'un lieu (PlaceCatalog.PROPS), dessiné à l'intérieur de sa boîte de collision.
const GATE_STONE := Color(0.52, 0.50, 0.49, Surface.STONE)
const GATE_DARK := Color(0.36, 0.34, 0.34)
const GATE_ROOF := Color(0.30, 0.24, 0.30)
const GATE_WOOD := Color(0.45, 0.29, 0.16)
const GATE_IRON := Color(0.20, 0.20, 0.23)
const TownMesh := preload("res://src/world/town_mesh.gd")
const GATE_DEEP := 4.0 ## m : la maçonnerie descend d'autant sous le sol du bourg
const GATE_SILL := 0.7 ## m : les battants aussi, sur un sol inégal


## L'arche d'une porte de ville, portée par son premier pilier : d'un pilier à l'autre, sur
## « span » mètres de passage.
static func gate_arch(mb: MeshBuilder, xf: Transform3D, post: Vector3, span: float, look: Dictionary) -> void:
	var a := post.x * 0.5
	mb.box(xf, Vector3(a, 4.7, -0.7), Vector3(a + span, 5.6, 0.7), look.dark)
	var teeth := int(span / 1.5)
	for k in teeth:
		var x := a + (k + 0.5) * span / teeth
		mb.box(xf, Vector3(x - 0.35, 5.6, -0.7), Vector3(x + 0.35, 6.1, 0.7), look.stone)


static func build_prop(mb: MeshBuilder, xf: Transform3D, shape: String, size: Vector3, tint: float,
		look := TownMesh.PLAIN) -> void:
	const BARK := Color(0.33, 0.22, 0.13)
	const CUT := Color(0.83, 0.66, 0.42)
	var h := size * 0.5
	match shape:
		"crag", "rockwall", "boulder", "menhir", "ruinwall", "grave", "bones", "relic", "deadtree", "mound":
			LairMesh.build(mb, xf, shape, size, tint, look.get("rock", LairMesh.ROCK))
		"cart", "hay", "barrels", "crates", "firewood", "stall", "rack":
			DecorMesh.build(mb, xf, shape, size, tint)
		"gatepost": # pilier de porte, débord et chaperon
			mb.box(xf, Vector3(-h.x, -GATE_DEEP, -h.z), Vector3(h.x, size.y - 0.5, h.z), look.stone)
			mb.box(xf, Vector3(-h.x - 0.15, -GATE_DEEP, -h.z - 0.15), Vector3(h.x + 0.15, 0.9, h.z + 0.15), look.dark)
			mb.box(xf, Vector3(-h.x - 0.2, size.y - 0.5, -h.z - 0.2), Vector3(h.x + 0.2, size.y - 0.15, h.z + 0.2), look.dark)
			TownMesh.gate_turret(mb, xf, size, look)
		"gatewing": # courtine entre la porte et le rempart
			mb.box(xf, Vector3(-h.x, -GATE_DEEP, -h.z), Vector3(h.x, size.y, h.z), look.stone)
			mb.box(xf, Vector3(-h.x, -GATE_DEEP, -h.z - 0.2), Vector3(h.x, 0.9, h.z + 0.2), look.dark)
			var teeth := maxi(int(size.x / 1.5), 1)
			for k in teeth:
				var x := -h.x + (k + 0.5) * size.x / teeth
				mb.box(xf, Vector3(x - 0.35, size.y, -h.z), Vector3(x + 0.35, size.y + 0.55, h.z), look.stone)
		"gateleaf": # battant ouvert, contre le passage : planches et pentures de fer
			mb.box(xf, Vector3(-h.x, -GATE_SILL, -h.z), Vector3(h.x, size.y, h.z), GATE_WOOD)
			for k in range(1, 6):
				var z := -h.z + k * size.z / 6.0
				mb.box(xf, Vector3(-h.x - 0.02, -GATE_SILL, z - 0.03), Vector3(h.x + 0.02, size.y, z + 0.03), GATE_WOOD.darkened(0.3))
			for y: float in [0.7, size.y * 0.5, size.y - 0.6]:
				mb.box(xf, Vector3(-h.x - 0.05, y, -h.z), Vector3(h.x + 0.05, y + 0.22, h.z), GATE_IRON)
		"logs": # rondins couchés le long de z, en tas
			var across := 4
			var r := size.x / across * 0.5
			for row in 3:
				for k in across - row:
					var x := -h.x + r * (1 + row) + k * r * 2.0
					var y := r + row * (size.y - r * 2.0) * 0.5
					var short := 0.18 * fposmod(tint * 9.0 + k * 0.43 + row * 0.71, 1.0)
					var lie := xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(x, y, -h.z + 0.08 + short))
					var length := size.z - 0.16 - short * 1.5
					mb.cone(lie, Vector3.ZERO, r * 0.98, r * 0.98, length, 8, BARK.lightened(0.05 * ((k + row) % 2)))
					for end: float in [-0.015, length - 0.01]:
						mb.cone(lie, Vector3(0, end, 0), r * 0.78, r * 0.78, 0.025, 8, CUT)
			for z: float in [-h.z * 0.6, h.z * 0.6]:
				for x: float in [-h.x, h.x - 0.1]:
					mb.box(xf, Vector3(x, 0, z - 0.06), Vector3(x + 0.1, size.y * 0.6, z + 0.06), WOOD_DARK)
		"rubble":
			var rng := RandomNumberGenerator.new()
			rng.seed = int(tint * 100000.0)
			_rubble(mb, xf, AABB(Vector3(-h.x, 0, -h.z), size), rng)
		"mast": # mât couché : un fût, sa hune, des cordages et la voile affalée
			var lie := xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0, size.y * 0.45, -h.z))
			mb.cone(lie, Vector3.ZERO, h.x * 0.95, h.x * 0.6, size.z, 8, WOOD)
			mb.cone(lie, Vector3(0, size.z * 0.62, 0), h.x * 1.1, h.x * 1.1, 0.25, 8, WOOD_DARK)
			for z: float in [-h.z * 0.6, -h.z * 0.1]:
				mb.box(xf, Vector3(-h.x, 0, z), Vector3(h.x, size.y * 0.95, z + 0.12), WOOD_DARK)
			mb.box(xf, Vector3(-h.x, 0, h.z * 0.05), Vector3(h.x, 0.3, h.z * 0.6), LINEN.darkened(0.2))
		"planks": # planches empilées sur des cales
			var layers := 6
			var step := (size.y - 0.12) / layers
			for z: float in [-h.z * 0.7, 0.0, h.z * 0.7]:
				mb.box(xf, Vector3(-h.x, 0, z - 0.08), Vector3(h.x, 0.12, z + 0.08), WOOD_DARK)
			for row in layers:
				var y := 0.12 + row * step
				for k in 4:
					var x := -h.x + k * size.x / 4.0
					var slide := 0.14 * fposmod(tint * 5.0 + row * 0.37 + k * 0.61, 1.0)
					mb.box(xf, Vector3(x + 0.015, y, -h.z + slide), Vector3(x + size.x / 4.0 - 0.015, y + step - 0.02,
							h.z - 0.14 + slide), CUT.darkened(0.05 + 0.05 * ((row + k) % 3)))
		"sawhorse": # un tronc sur deux chevalets, la scie plantée dedans
			for x: float in [-h.x + 0.45, h.x - 0.45]:
				for z: float in [-1.0, 1.0]:
					mb.box(xf * Transform3D(Basis(Vector3.RIGHT, z * 0.5), Vector3(x, 0.3, -z * 0.02)),
							Vector3(-0.07, -0.34, -0.07), Vector3(0.07, 0.34, 0.07), WOOD_DARK)
				mb.box(xf, Vector3(x - 0.08, 0.5, -h.z * 0.8), Vector3(x + 0.08, 0.62, h.z * 0.8), WOOD)
			var lie := xf * Transform3D(Basis(Vector3.BACK, -PI * 0.5), Vector3(-h.x, 0.8, 0))
			mb.cone(lie, Vector3.ZERO, 0.2, 0.19, size.x, 8, BARK)
			for end: float in [-0.015, size.x - 0.01]:
				mb.cone(lie, Vector3(0, end, 0), 0.16, 0.16, 0.025, 8, CUT)
			mb.box(xf, Vector3(0.05, 0.78, -h.z), Vector3(0.07, 0.98, h.z), Color(0.70, 0.72, 0.76))
			for z: float in [-h.z, h.z - 0.07]:
				mb.box(xf, Vector3(0.02, 0.74, z), Vector3(0.10, 1.0, z + 0.07), WOOD)


## Montants aux coins sortants.
static func _corners(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary,
		trim: Color) -> void:
	var r: float = style.post
	for corner: Dictionary in plan.corners:
		var at: Vector2 = corner.at
		var out: Vector2 = corner.out
		# Le montant dépasse surtout vers le dehors.
		var c := Vector3(at.x - out.x * r * 0.6, 0, at.y - out.y * r * 0.6)
		var low: float = corner.lo - 0.3 if corner.lo == 0.0 else corner.lo
		mb.box(xf, c + Vector3(-r, low, -r), c + Vector3(r, corner.hi - 0.15, r), trim)


## Soubassement, bandeaux, encadrements et volets d'un pan de mur.
static func _side(mb: MeshBuilder, detail: MeshBuilder, xf: Transform3D, plan: Dictionary, style: Dictionary,
		face: Dictionary, trim: Color) -> void:
	var f := FacadeMesh.frame(xf, face)
	var turn: float = FacadeMesh.TURN[face.side]
	var mid: float = (face.from + face.to) * 0.5
	var half: float = (face.to - face.from) * 0.5
	var t: float = plan.wall
	var spans := [[-half, half]]
	if face.door:
		var d: float = plan.door_w * 0.5 + 0.12
		var x: float = plan.door_x - mid
		spans = [[-half, x - d], [x + d, half]]
	if style.plinth and face.lo == 0.0:
		for span: Array in spans:
			mb.box(f, Vector3(span[0], -0.2, 0), Vector3(span[1], 0.5, 0.08), STONE_DARK)
	var height: float = face.hi
	if height >= float(plan.wings[face.wing].eave) - 0.01: # sablière, sous le toit
		mb.box(f, Vector3(-half, height - 0.38, -0.04), Vector3(half, height - 0.12, 0.09), trim)
	else: # bandeau au niveau du plancher de l'étage
		mb.box(f, Vector3(-half, height - 0.22, 0), Vector3(half, height, 0.1), trim)
	for w: Dictionary in face.windows:
		var x: float = (w.at - mid) * turn
		var r: float = w.w * 0.5
		var lo: float = w.lo
		var hi: float = w.hi
		for s: float in [-1.0, 1.0]:
			var edge := x + s * r
			mb.box(f, Vector3(edge - 0.07, lo - 0.07, -t - 0.05), Vector3(edge + 0.07, hi + 0.07, 0.07), trim)
			# Volet rabattu contre le mur, dehors (pas au-delà d'un coin).
			var out := x + s * (r + 0.33)
			if absf(out) + 0.24 > half + 0.05:
				continue
			mb.box(f, Vector3(out - 0.24, lo - 0.02, 0.02), Vector3(out + 0.24, hi + 0.02, 0.10), WOOD)
			for y: float in [lo + 0.15, hi - 0.15]:
				detail.box(f, Vector3(out - 0.24, y - 0.05, 0.10), Vector3(out + 0.24, y + 0.05, 0.125), WOOD_DARK)
		mb.box(f, Vector3(x - r - 0.1, lo - 0.1, -t - 0.08), Vector3(x + r + 0.1, lo, 0.14), trim)
		mb.box(f, Vector3(x - r - 0.07, hi, -t - 0.05), Vector3(x + r + 0.07, hi + 0.1, 0.07), trim)


## Les pans du toit (dessus et dessous) et les pignons, vus du dehors et du dedans.
static func _roof(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary,
		roof: Color, wall: Color) -> void:
	for pan: Dictionary in plan.roof:
		var color := roof if pan.side > 0.0 else roof.darkened(0.08)
		var points := PackedVector3Array()
		for p: Vector3 in pan.corners:
			points.append(xf * p)
		FacadeMesh.flat_roof(mb, points, color, roof.darkened(0.4))
	for gable: Dictionary in plan.gables:
		var f := FacadeMesh.gable_frame(xf, gable)
		var half: float = gable.half
		var y: float = gable.base
		var rise: float = gable.rise
		mb.tri(f * Vector3(-half, y, 0), f * Vector3(half, y, 0), f * Vector3(0, y + rise, 0), wall.darkened(0.1))
		mb.tri(f * Vector3(half, y, 0), f * Vector3(-half, y, 0), f * Vector3(0, y + rise, 0), wall.darkened(0.2))


## Charpente : entraits, poinçons et panne faîtière de chaque aile. Aux raccords des ailes,
## une poutre marque le passage.
static func _beams(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary) -> void:
	var r: float = style.beam
	for k in plan.wings.size():
		var wing: Dictionary = plan.wings[k]
		var room: Rect2 = wing.rect
		var axis: int = wing.axis
		var f := FacadeMesh.wing_frame(xf, axis)
		var lo := room.position[axis]
		var hi := room.end[axis]
		var across := 1 - axis
		var mid: float = room.get_center()[across] * (1.0 if axis == 0 else -1.0)
		var half: float = room.size[across] * 0.5
		var y: float = wing.eave
		var rise: float = plan.ridges[k].ridge - y
		var frames := maxi(int((hi - lo) / 2.6), 2)
		for n in range(1, frames):
			var x := lo + n * (hi - lo) / frames
			mb.box(f, Vector3(x - r, y - 0.26, mid - half + 0.05), Vector3(x + r, y - 0.02, mid + half - 0.05), WOOD_DARK)
			mb.box(f, Vector3(x - r, y - 0.02, mid - r), Vector3(x + r, y + rise - 0.1, mid + r), WOOD_DARK)
		mb.box(f, Vector3(lo, y + rise - 0.3, mid - 0.1), Vector3(hi, y + rise - 0.12, mid + 0.1), WOOD_DARK)
		if k > 0:
			var joint: float = plan.wings[0].rect.end.y
			mb.box(xf, Vector3(room.position.x, minf(y, plan.split) - 0.3, joint - 0.14),
					Vector3(room.end.x, minf(y, plan.split) - 0.04, joint + 0.14), WOOD_DARK)


static func _door(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, plan: Dictionary,
		hz: float, trim: Color, lamp: bool) -> void:
	var x: float = plan.door_x
	var r: float = plan.door_w * 0.5
	var h: float = plan.door_h
	var t: float = plan.wall
	for s: float in [-1.0, 1.0]:
		mb.box(xf, Vector3(x + s * r - 0.1, 0, hz - t - 0.05), Vector3(x + s * r + 0.1, h, hz + 0.1), trim)
	mb.box(xf, Vector3(x - r - 0.18, h, hz - t - 0.05), Vector3(x + r + 0.18, h + 0.16, hz + 0.12), trim)
	mb.box(xf, Vector3(x - r, -0.2, hz), Vector3(x + r, FLOOR * 0.6, hz + 0.45), STONE)
	# Battant ouvert vers l'intérieur, contre lequel on ne bute pas.
	var hinge := x - r - 0.02
	mb.box(xf, Vector3(hinge - 0.04, FLOOR + 0.02, hz - t - plan.door_w * 0.92),
			Vector3(hinge + 0.04, h - 0.04, hz - t), WOOD)
	for y: float in [0.5, h - 0.5]:
		mb.box(xf, Vector3(hinge - 0.06, y - 0.07, hz - t - plan.door_w * 0.88),
				Vector3(hinge + 0.06, y + 0.07, hz - t), WOOD_DARK)
	if not lamp:
		return
	# Lanterne à droite de la porte.
	var at := Vector3(x + r + 0.32, h - 0.25, hz + 0.3)
	mb.box(xf, Vector3(at.x - 0.03, at.y + 0.2, hz), Vector3(at.x + 0.03, at.y + 0.26, at.z + 0.03), WOOD_DARK)
	mb.box(xf, at + Vector3(-0.12, 0.13, -0.12), at + Vector3(0.12, 0.2, 0.12), WOOD_DARK)
	glow.box(xf, at + Vector3(-0.09, -0.13, -0.09), at + Vector3(0.09, 0.13, 0.09), LAMP)
	mb.box(xf, at + Vector3(-0.12, -0.18, -0.12), at + Vector3(0.12, -0.13, 0.12), WOOD_DARK)


static func _furniture(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, item: Dictionary,
		plan: Dictionary, tint: float) -> void:
	var kind: String = item.kind
	var box: AABB = item.box
	var lo := box.position
	var hi := box.end
	var c := box.get_center()
	match kind:
		"bed":
			var cover := Color(0.55, 0.20, 0.17).lerp(Color(0.22, 0.34, 0.48), roundf(tint))
			mb.box(xf, lo, Vector3(hi.x, lo.y + 0.25, hi.z), WOOD)
			mb.box(xf, Vector3(lo.x + 0.05, lo.y + 0.25, lo.z + 0.05), Vector3(hi.x - 0.05, hi.y, hi.z - 0.05), LINEN)
			# Oreiller contre le mur, couverture sur le reste.
			if box.size.x > box.size.z:
				mb.box(xf, Vector3(lo.x, lo.y, lo.z), Vector3(lo.x + 0.1, hi.y + 0.35, hi.z), WOOD_DARK)
				mb.box(xf, Vector3(lo.x + 0.65, lo.y + 0.3, lo.z), Vector3(hi.x, hi.y + 0.05, hi.z), cover)
			else:
				mb.box(xf, Vector3(lo.x, lo.y, lo.z), Vector3(hi.x, hi.y + 0.35, lo.z + 0.1), WOOD_DARK)
				mb.box(xf, Vector3(lo.x, lo.y + 0.3, lo.z + 0.65), Vector3(hi.x, hi.y + 0.05, hi.z), cover)
		"table":
			mb.box(xf, Vector3(lo.x, hi.y - 0.09, lo.z), hi, PLANK.darkened(0.1))
			for x: float in [lo.x + 0.1, hi.x - 0.1]:
				for z: float in [lo.z + 0.12, hi.z - 0.12]:
					mb.box(xf, Vector3(x - 0.06, lo.y, z - 0.06), Vector3(x + 0.06, hi.y - 0.09, z + 0.06), WOOD_DARK)
			# Écuelles et chandelle.
			for z: float in [lerpf(lo.z, hi.z, 0.22), lerpf(lo.z, hi.z, 0.8)]:
				mb.cone(xf, Vector3(c.x, hi.y, z), 0.10, 0.15, 0.08, 7, LINEN.darkened(0.25))
			mb.cone(xf, Vector3(c.x, hi.y, c.z), 0.04, 0.04, 0.16, 5, LINEN)
			glow.cone(xf, Vector3(c.x, hi.y + 0.16, c.z), 0.035, 0.0, 0.11, 5, LAMP)
		"chest":
			_chest(mb, xf, box, item.front)
		"crate":
			mb.box(xf, lo, hi, PLANK)
			for x: float in [lo.x, hi.x]:
				for z: float in [lo.z, hi.z]:
					mb.box(xf, Vector3(x - 0.05, lo.y, z - 0.05), Vector3(x + 0.05, hi.y + 0.01, z + 0.05), WOOD_DARK)
			for y: float in [lo.y + 0.05, hi.y - 0.1]:
				mb.box(xf, Vector3(lo.x - 0.02, y, lo.z - 0.02), Vector3(hi.x + 0.02, y + 0.07, hi.z + 0.02), WOOD)
		"counter":
			# Comptoir : caisson à panneaux, plateau qui dépasse, chopes et cruche.
			mb.box(xf, lo, Vector3(hi.x, hi.y - 0.1, hi.z), WOOD_DARK)
			mb.box(xf, Vector3(lo.x - 0.12, hi.y - 0.1, lo.z - 0.1), Vector3(hi.x + 0.06, hi.y, hi.z + 0.1), PLANK)
			for k in 4:
				var z := lerpf(lo.z + 0.1, hi.z - 0.75, k / 3.0)
				mb.box(xf, Vector3(lo.x - 0.03, lo.y + 0.12, z), Vector3(lo.x, hi.y - 0.22, z + 0.62), WOOD)
			for k in 3:
				_mug(mb, xf, Vector3(c.x - 0.12, hi.y, lerpf(lo.z + 0.45, hi.z - 0.45, k / 2.0)))
			mb.cone(xf, Vector3(c.x + 0.1, hi.y, lerpf(lo.z, hi.z, 0.34)), 0.13, 0.07, 0.34, 7, TILE.darkened(0.2))
		"bench":
			mb.box(xf, Vector3(lo.x, hi.y - 0.1, lo.z), hi, WOOD.darkened(0.15))
			for x: float in [lo.x + 0.15, hi.x - 0.3]:
				mb.box(xf, Vector3(x, lo.y, lo.z + 0.05), Vector3(x + 0.15, hi.y - 0.1, hi.z - 0.05), WOOD_DARK)
		"altar":
			mb.box(xf, Vector3(lo.x + 0.15, lo.y, lo.z + 0.1), Vector3(hi.x - 0.15, hi.y - 0.18, hi.z - 0.1), STONE_DARK)
			mb.box(xf, Vector3(lo.x, hi.y - 0.18, lo.z), hi, STONE)
			mb.box(xf, Vector3(c.x - 0.05, hi.y, c.z - 0.05), Vector3(c.x + 0.05, hi.y + 0.55, c.z + 0.05), STONE)
			mb.box(xf, Vector3(c.x - 0.22, hi.y + 0.28, c.z - 0.05), Vector3(c.x + 0.22, hi.y + 0.38, c.z + 0.05), STONE)
		"campfire":
			for k in 8:
				var a := k * TAU / 8.0
				var p := Vector3(c.x + cos(a) * box.size.x * 0.4, lo.y + 0.1, c.z + sin(a) * box.size.z * 0.4)
				mb.box(xf, p - Vector3(0.14, 0.1, 0.14), p + Vector3(0.14, 0.09, 0.14), STONE_DARK.lerp(STONE, (k % 3) / 2.0))
			for k in 3:
				var lie := xf * Transform3D(Basis(Vector3.UP, k * PI / 3.0), Vector3(c.x, lo.y + 0.08, c.z))
				mb.box(lie, Vector3(-0.45, 0, -0.07), Vector3(0.45, 0.14, 0.07), WOOD_DARK)
			for k in 3:
				var at := Vector3(c.x + (k - 1) * 0.16, lo.y + 0.15, c.z + 0.08 * (k % 2))
				glow.cone(xf, at, 0.2, 0.0, 0.7 + 0.4 * float(k == 1), 5, FLAME.lightened(0.25 * float(k == 1)), k * 0.7)
		"barrel":
			var r := box.size.x * 0.5
			var mid := lo.y + box.size.y * 0.5
			mb.cone(xf, Vector3(c.x, lo.y, c.z), r * 0.82, r, box.size.y * 0.5, 8, WOOD.lightened(0.05))
			mb.cone(xf, Vector3(c.x, mid, c.z), r, r * 0.82, box.size.y * 0.5, 8, WOOD.lightened(0.05))
			mb.cone(xf, Vector3(c.x, mid - 0.05, c.z), r * 1.03, r * 1.03, 0.1, 8, Color(0.30, 0.30, 0.33))
		"shelf":
			mb.box(xf, lo, Vector3(hi.x, hi.y, lo.z + 0.06), WOOD_DARK)
			for x: float in [lo.x, hi.x - 0.08]:
				mb.box(xf, Vector3(x, lo.y, lo.z), Vector3(x + 0.08, hi.y, hi.z), WOOD)
			for k in 4:
				var y := lerpf(lo.y + 0.1, hi.y - 0.05, k / 3.0)
				mb.box(xf, Vector3(lo.x, y - 0.04, lo.z), Vector3(hi.x, y, hi.z), WOOD)
				for j in 3 if k < 3 else 0:
					var x := lerpf(lo.x + 0.3, hi.x - 0.3, j / 2.0)
					mb.cone(xf, Vector3(x, y, c.z), 0.1, 0.07, 0.2 + 0.06 * ((j + k) % 3), 6,
							[TILE, LINEN, Color(0.30, 0.42, 0.34)][(j + k) % 3])
		"hearth":
			_hearth(mb, glow, xf, box, plan.hearth_side)
		"stall": # cloison : deux montants et trois planches
			for z: float in [lo.z, hi.z - 0.14]:
				mb.box(xf, Vector3(lo.x - 0.02, lo.y, z), Vector3(hi.x + 0.02, hi.y + 0.12, z + 0.14), WOOD_DARK)
			for k in 3:
				var y := lo.y + 0.25 + k * 0.45
				mb.box(xf, Vector3(lo.x, y, lo.z), Vector3(hi.x, y + 0.24, hi.z), WOOD)
		"hay": # botte liée de deux cordes, quelques brins par-dessus
			mb.box(xf, lo, Vector3(hi.x, hi.y - 0.06, hi.z), HAY)
			mb.box(xf, Vector3(lo.x + 0.08, hi.y - 0.06, lo.z + 0.08), Vector3(hi.x - 0.12, hi.y, hi.z - 0.1),
					HAY.lightened(0.15))
			for x: float in [lerpf(lo.x, hi.x, 0.28), lerpf(lo.x, hi.x, 0.72)]:
				mb.box(xf, Vector3(x - 0.02, lo.y, lo.z - 0.01), Vector3(x + 0.02, hi.y - 0.04, hi.z + 0.01), WOOD_DARK)
		"trough": # auge pleine d'eau
			mb.box(xf, Vector3(lo.x, hi.y - 0.3, lo.z), hi, WOOD_DARK)
			mb.box(xf, Vector3(lo.x + 0.07, hi.y - 0.02, lo.z + 0.07), Vector3(hi.x - 0.07, hi.y + 0.005, hi.z - 0.07),
					Color(0.24, 0.45, 0.55))
			for z: float in [lo.z + 0.15, hi.z - 0.27]:
				mb.box(xf, Vector3(lo.x + 0.05, lo.y, z), Vector3(hi.x - 0.05, hi.y - 0.3, z + 0.12), WOOD)


## Les piquets où l'on attache les chevaux, devant l'écurie (sans collision, comme les clôtures).
static func _hitch(mb: MeshBuilder, xf: Transform3D) -> void:
	for spot: Vector2 in StableCatalog.HITCH:
		var z := spot.y - 1.5
		for x: float in [spot.x - 0.8, spot.x + 0.8]:
			mb.box(xf, Vector3(x - 0.07, -0.1, z - 0.07), Vector3(x + 0.07, 1.05, z + 0.07), WOOD_DARK)
		mb.box(xf, Vector3(spot.x - 0.95, 0.9, z - 0.05), Vector3(spot.x + 0.95, 1.0, z + 0.05), WOOD)


## Chope d'étain ou de bois, posée en « at ».
static func _mug(mb: MeshBuilder, xf: Transform3D, at: Vector3) -> void:
	mb.cone(xf, at, 0.075, 0.07, 0.17, 7, IRON.lightened(0.35))
	mb.box(xf, at + Vector3(-0.015, 0.04, 0.07), at + Vector3(0.015, 0.13, 0.11), IRON.lightened(0.35))


## Estrade : planches, nez de bois sombre, deux lanternes aux coins du fond.
static func _stage(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, box: AABB) -> void:
	var lo := box.position
	var hi := box.end
	mb.box(xf, lo, Vector3(hi.x, hi.y - 0.04, hi.z), WOOD_DARK)
	mb.box(xf, Vector3(lo.x, hi.y - 0.04, lo.z), hi, PLANK.lightened(0.08))
	for k in range(1, int(box.size.x / 0.42)):
		var x := lo.x + k * 0.42
		mb.box(xf, Vector3(x - 0.012, hi.y, lo.z), Vector3(x + 0.012, hi.y + 0.005, hi.z), WOOD)
	# Tabouret et tenture derrière le musicien.
	mb.box(xf, Vector3(lo.x + 0.25, hi.y + 0.42, lo.z + 0.2), Vector3(lo.x + 0.7, hi.y + 0.5, lo.z + 0.65), WOOD)
	for x: float in [lo.x + 0.3, lo.x + 0.62]:
		mb.box(xf, Vector3(x, hi.y, lo.z + 0.38), Vector3(x + 0.05, hi.y + 0.42, lo.z + 0.45), WOOD_DARK)
	var mid := (lo.x + hi.x) * 0.5
	for k in 6:
		var x := mid - 1.2 + k * 0.4
		mb.box(xf, Vector3(x, 1.0 + 0.06 * (k % 2), lo.z), Vector3(x + 0.4, 2.7, lo.z + 0.04 + 0.03 * (k % 2)),
				TILE.darkened(0.25 + 0.08 * (k % 2)))
	mb.box(xf, Vector3(mid - 1.35, 2.7, lo.z), Vector3(mid + 1.35, 2.8, lo.z + 0.12), WOOD_DARK)
	for x: float in [lo.x + 0.1, hi.x - 0.1]:
		var at := Vector3(x, 2.1, lo.z + 0.16)
		mb.box(xf, Vector3(x - 0.02, 2.24, lo.z), Vector3(x + 0.02, 2.3, at.z), IRON)
		mb.box(xf, at + Vector3(-0.1, 0.11, -0.1), at + Vector3(0.1, 0.16, 0.1), IRON)
		glow.box(xf, at + Vector3(-0.08, -0.12, -0.08), at + Vector3(0.08, 0.11, 0.08), LAMP)
		mb.box(xf, at + Vector3(-0.1, -0.16, -0.1), at + Vector3(0.1, -0.12, 0.1), IRON)


## Enseigne de taverne : une potence à gauche de la porte et son panneau en travers de la rue
## (une chope et un luth sur les deux faces), une grande chope au-dessus de la porte.
static func _sign(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, plan: Dictionary) -> void:
	var z: float = plan.door_z
	var x: float = float(plan.door_x) - float(plan.door_w) * 0.5 - 0.7
	var top: float = float(plan.door_h) + 0.85
	var gold := Color(0.93, 0.72, 0.22)
	mb.box(xf, Vector3(x - 0.05, top, z), Vector3(x + 0.05, top + 0.09, z + 1.55), IRON)
	for at: float in [0.45, 1.4]:
		mb.box(xf, Vector3(x - 0.012, top - 0.24, z + at), Vector3(x + 0.012, top, z + at + 0.025), IRON)
	var lo := Vector3(x - 0.04, top - 1.3, z + 0.35)
	var hi := Vector3(x + 0.04, top - 0.24, z + 1.5)
	mb.box(xf, lo, hi, gold)
	mb.box(xf, lo + Vector3(-0.015, 0.07, 0.07), hi + Vector3(0.015, -0.07, -0.07), Color(0.20, 0.30, 0.22))
	for s: float in [-1.0, 1.0]:
		var face := x + s * 0.07
		var thin := Vector3(0.012, 0, 0)
		# Le luth : caisse ronde rang par rang, manche fin, chevillier coudé.
		var cz := z + 0.925
		var y := lo.y + 0.08
		for width: float in [0.34, 0.52, 0.60, 0.54, 0.40, 0.24]:
			mb.box(xf, Vector3(face, y, cz - width * 0.5) - thin,
					Vector3(face, y + 0.09, cz + width * 0.5) + thin, Color(0.86, 0.58, 0.26))
			y += 0.09
		mb.box(xf, Vector3(face, y, cz - 0.035) - thin, Vector3(face, y + 0.34, cz + 0.035) + thin, gold)
		mb.box(xf, Vector3(face, y + 0.28, cz + 0.035) - thin, Vector3(face, y + 0.36, cz + 0.22) + thin, gold)
		# La rose et le chevalet, en relief.
		var out := Vector3(s * 0.012, 0, 0)
		mb.box(xf, Vector3(face, lo.y + 0.30, cz - 0.075) + out - thin * 0.5,
				Vector3(face, lo.y + 0.45, cz + 0.075) + out + thin * 0.5, WOOD_DARK)
		mb.box(xf, Vector3(face, lo.y + 0.17, cz - 0.14) + out - thin * 0.5,
				Vector3(face, lo.y + 0.21, cz + 0.14) + out + thin * 0.5, WOOD_DARK)
	# La chope au-dessus de la porte, avec sa mousse.
	var mid := Vector3(plan.door_x, float(plan.door_h) + 0.24, z + 0.16)
	mb.box(xf, mid + Vector3(-0.5, -0.03, -0.06), mid + Vector3(0.5, 0.74, 0.0), WOOD_DARK)
	mb.box(xf, mid + Vector3(-0.22, 0.05, 0.0), mid + Vector3(0.16, 0.52, 0.09), gold)
	mb.box(xf, mid + Vector3(0.16, 0.14, 0.0), mid + Vector3(0.32, 0.22, 0.07), gold)
	mb.box(xf, mid + Vector3(0.16, 0.36, 0.0), mid + Vector3(0.32, 0.44, 0.07), gold)
	mb.box(xf, mid + Vector3(0.25, 0.14, 0.0), mid + Vector3(0.32, 0.44, 0.07), gold)
	mb.box(xf, mid + Vector3(-0.26, 0.50, 0.0), mid + Vector3(0.2, 0.64, 0.11), LINEN.lightened(0.2))
	glow.box(xf, mid + Vector3(-0.05, 0.78, -0.02), mid + Vector3(0.05, 0.88, 0.08), LAMP)


## Caisse d'un coffre, sans son couvercle (chest_lid) : parois, fond sombre et ferrures.
static func _chest(mb: MeshBuilder, xf: Transform3D, box: AABB, front: Vector3) -> void:
	var lo := box.position
	var hi := box.end
	var rim := hi.y - LID
	mb.box(xf, lo, Vector3(hi.x, lo.y + 0.08, hi.z), WOOD_DARK)
	const T := 0.07
	for wall: Array in [[lo.x, lo.z, hi.x, lo.z + T], [lo.x, hi.z - T, hi.x, hi.z],
			[lo.x, lo.z + T, lo.x + T, hi.z - T], [hi.x - T, lo.z + T, hi.x, hi.z - T]]:
		mb.box(xf, Vector3(wall[0], lo.y + 0.08, wall[1]), Vector3(wall[2], rim, wall[3]), WOOD)
	var along_x := box.size.x >= box.size.z
	var c := box.get_center()
	var half := (box.size.z if along_x else box.size.x) * 0.5
	for share: float in [0.2, 0.8]:
		# Ferrures sur la face avant.
		var at := Vector3(lerpf(lo.x, hi.x, share), 0, c.z) if along_x \
				else Vector3(c.x, 0, lerpf(lo.z, hi.z, share))
		var side := Vector3(0.05, 0, 0) if along_x else Vector3(0, 0, 0.05)
		var a := at + front * (half - 0.01) - side + Vector3(0, lo.y, 0)
		var b := at + front * (half + 0.03) + side + Vector3(0, rim, 0)
		mb.box(xf, a.min(b), a.max(b), IRON)


## Charnière d'un coffre, dans le repère de la maison : x le long, z vers la face avant.
static func lid_hinge(item: Dictionary) -> Transform3D:
	var box: AABB = item.box
	var front: Vector3 = item.front
	var half := (box.size.x if front.x != 0.0 else box.size.z) * 0.5
	var at := box.get_center() - front * half
	at.y = box.end.y - LID
	return Transform3D(Basis(Vector3.UP.cross(front), Vector3.UP, front), at)


## Couvercle, dans le repère de sa charnière : il se relève en tournant autour de x.
static func chest_lid(box: AABB, material: Material) -> ArrayMesh:
	var along_x := box.size.x >= box.size.z
	var length := box.size.x if along_x else box.size.z
	var deep := box.size.z if along_x else box.size.x
	var mb := MeshBuilder.new()
	var xf := Transform3D.IDENTITY
	mb.box(xf, Vector3(-length * 0.5 - 0.03, 0, -0.01), Vector3(length * 0.5 + 0.03, LID, deep + 0.03),
			WOOD.darkened(0.2))
	for share: float in [-0.3, 0.3]:
		mb.box(xf, Vector3(share * length - 0.05, -0.01, -0.02), Vector3(share * length + 0.05, LID + 0.02,
				deep + 0.05), IRON)
	mb.box(xf, Vector3(-0.07, -0.08, deep + 0.03), Vector3(0.07, 0.06, deep + 0.07), LAMP.darkened(0.25))
	return mb.mesh(material)


## Âtre ouvert vers la pièce : deux jambages, un manteau, un feu.
static func _hearth(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, box: AABB, side: int) -> void:
	# Repère local : x en largeur, z vers la pièce, origine au sol contre le mur.
	var wide := box.size.x if side == 1 else box.size.z
	var deep := box.size.z if side == 1 else box.size.x
	var c := box.get_center()
	var f := xf * Transform3D(Basis.IDENTITY, Vector3(c.x, box.position.y, box.position.z))
	if side == 3:
		f = xf * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(box.position.x, box.position.y, c.z))
	elif side == 2:
		f = xf * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(box.end.x, box.position.y, c.z))
	var r := wide * 0.5
	var h := box.size.y
	mb.box(f, Vector3(-r, 0, 0), Vector3(r, 0.1, deep), STONE_DARK)
	mb.box(f, Vector3(-r, 0.1, 0), Vector3(r, h, 0.12), Color(0.17, 0.15, 0.15))
	for s: float in [-1.0, 1.0]:
		mb.box(f, Vector3(minf(s * r, s * (r - 0.2)), 0.1, 0), Vector3(maxf(s * r, s * (r - 0.2)), h, deep), STONE)
	mb.box(f, Vector3(-r - 0.06, h - 0.25, 0), Vector3(r + 0.06, h, deep + 0.06), STONE_DARK)
	for s: float in [-1.0, 1.0]:
		mb.box(f * Transform3D(Basis(Vector3.UP, s * 0.5), Vector3(0, 0.1, deep * 0.5)),
				Vector3(-r * 0.55, 0, -0.06), Vector3(r * 0.55, 0.12, 0.06), WOOD_DARK)
	for k in 3:
		var x := (k - 1) * r * 0.32
		glow.cone(f, Vector3(x, 0.18, deep * 0.5), 0.12, 0.0, 0.34 + 0.16 * float(k == 1), 5,
				FLAME.lightened(0.25 * float(k == 1)), k * 0.7)


static func _chimney(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, height: float) -> void:
	var parts := RoofPlan.chimney(plan, height)
	for k in parts.size():
		mb.box(xf, parts[k].position, parts[k].end, STONE_DARK if k == 0 else STONE)
	if parts.size() < 2:
		return
	# Un collier de pierre sous le chapeau, un pied plus large et un pot de terre cuite.
	var stack: AABB = parts[0]
	var cap: AABB = parts[1]
	var ring := Vector3(0.05, 0, 0.05)
	mb.box(xf, Vector3(stack.position.x, cap.position.y - 0.34, stack.position.z) - ring,
			Vector3(stack.end.x, cap.position.y - 0.2, stack.end.z) + ring, STONE)
	mb.box(xf, stack.position - ring * 2.0, Vector3(stack.end.x, height * 0.62, stack.end.z) + ring * 2.0, STONE_DARK)
	var top := Vector3(cap.get_center().x, cap.end.y, cap.get_center().z)
	mb.cone(xf, top, 0.2, 0.15, POT_HIGH, 8, POT)
	mb.cone(xf, top + Vector3(0, POT_HIGH, 0), 0.18, 0.18, 0.05, 8, POT.darkened(0.25))
