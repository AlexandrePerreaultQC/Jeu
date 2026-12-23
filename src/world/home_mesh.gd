extends RefCounted
## Maillage des bâtiments où l'on entre, tiré de leur plan (building_plan.gd) : ce que
## l'on voit correspond aux murs que la simulation connaît.

const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const FLOOR := BuildingPlan.FLOOR
const STONE := Color(0.66, 0.63, 0.58)
const STONE_DARK := Color(0.50, 0.47, 0.45)
const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const PLANK := Color(0.55, 0.39, 0.24)
const TILE := Color(0.72, 0.31, 0.19)
const GLASS := Color(0.16, 0.19, 0.24)
const LINEN := Color(0.85, 0.80, 0.70)
const FLAME := Color(1.0, 0.55, 0.15)
const LAMP := Color(1.0, 0.80, 0.42)
const IRON := Color(0.30, 0.30, 0.33)
const LID := 0.2              ## épaisseur du couvercle d'un coffre


## mb : maillage éclairé ; glow : maillage qui brille seul (flammes, lanternes).
static func build(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, b: Dictionary,
		plan: Dictionary, depth: float) -> void:
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var tint: float = b.tint
	var style: Dictionary = HomeCatalog.HOMES[b.kind]
	var wall: Color = (style.wall_colors[0] as Color).lerp(style.wall_colors[1], tint)
	var roof: Color = (style.roof_colors[0] as Color).lerp(style.roof_colors[1], tint)
	var trim: Color = style.trim
	# Fondations et plancher.
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, FLOOR - 0.03, hz), STONE_DARK)
	mb.box(xf, Vector3(-hx + 0.02, FLOOR - 0.03, -hz + 0.02), Vector3(hx - 0.02, FLOOR, hz - 0.02), PLANK)
	var boards := int(s.x / 1.1)
	for k in range(1, boards):
		var x := -hx + k * s.x / boards
		mb.box(xf, Vector3(x - 0.02, FLOOR, -hz + 0.1), Vector3(x + 0.02, FLOOR + 0.006, hz - 0.1), WOOD)
	for box: AABB in plan.walls:
		mb.box(xf, box.position, box.end, wall)
	_corners(mb, xf, style, hx, hz, s.y, trim)
	for side in 4:
		_side(mb, xf, style, plan, side, hx, hz, s.y, trim)
	_roof(mb, xf, style, plan, hx, hz, s.y, roof, wall)
	_door(mb, glow, xf, plan, hz, trim, style.get("lamp", true))
	for item: Dictionary in plan.furniture:
		_furniture(mb, glow, xf, item.kind, item.box, plan, tint)
	if plan.has("hearth"):
		_chimney(mb, xf, plan, s.y)
	if style.get("worn", false):
		_wear(mb, xf, style, plan, hx, hz, s.y, tint)


## Chalet abandonné : mousse sur le toit, coulures au mur, volet tombé.
static func _wear(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary,
		hx: float, hz: float, y: float, tint: float) -> void:
	const MOSS := Color(0.27, 0.36, 0.16)
	var rise: float = plan.rise
	var over: float = style.overhang
	var out := hz + over
	for k in 5:
		var side := 1.0 if k % 2 == 0 else -1.0
		var x := lerpf(-hx + 0.5, hx - 0.5, fposmod(tint * 7.3 + k * 0.37, 1.0))
		var t := 0.12 + 0.5 * fposmod(tint * 3.1 + k * 0.53, 1.0) # du bord vers le faîte
		var w := 0.28 + 0.3 * fposmod(tint * 5.7 + k * 0.29, 1.0)
		var at := func(px: float, u: float) -> Vector3:
			return xf * Vector3(px, lerpf(y - over * rise / hz, y + rise, u) + 0.04, side * out * (1.0 - u))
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
static func build_prop(mb: MeshBuilder, xf: Transform3D, shape: String, size: Vector3, tint: float) -> void:
	const BARK := Color(0.33, 0.22, 0.13)
	const CUT := Color(0.83, 0.66, 0.42)
	var h := size * 0.5
	match shape:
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


## Repère d'un mur : x le long, z vers le dehors, origine au milieu de la face extérieure.
## Rend aussi le sens dans lequel compter la position « at » du plan.
static func _face(xf: Transform3D, side: int, hx: float, hz: float) -> Array:
	match side:
		0: return [xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, hz)), 1.0, hx]
		1: return [xf * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -hz)), -1.0, hx]
		2: return [xf * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(hx, 0, 0)), -1.0, hz]
	return [xf * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(-hx, 0, 0)), 1.0, hz]


static func _corners(mb: MeshBuilder, xf: Transform3D, style: Dictionary, hx: float, hz: float,
		height: float, trim: Color) -> void:
	var r: float = style.post
	for x: float in [-hx, hx]:
		for z: float in [-hz, hz]:
			# Le montant dépasse surtout vers le dehors.
			var c := Vector3(x - signf(x) * r * 0.6, 0, z - signf(z) * r * 0.6)
			mb.box(xf, c + Vector3(-r, -0.3, -r), c + Vector3(r, height - 0.15, r), trim)


## Soubassement, bandeaux, encadrements et volets d'un mur.
static func _side(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary, side: int,
		hx: float, hz: float, height: float, trim: Color) -> void:
	var face := _face(xf, side, hx, hz)
	var f: Transform3D = face[0]
	var turn: float = face[1]
	var half: float = face[2]
	var t: float = plan.wall
	var spans := [[-half, half]]
	if side == 0:
		var d: float = plan.door_w * 0.5 + 0.12
		spans = [[-half, plan.door_x - d], [plan.door_x + d, half]]
	if style.plinth:
		for span: Array in spans:
			mb.box(f, Vector3(span[0], -0.2, 0), Vector3(span[1], 0.5, 0.08), STONE_DARK)
	mb.box(f, Vector3(-half, height - 0.38, -0.04), Vector3(half, height - 0.12, 0.09), trim)
	if style.upper_windows:
		mb.box(f, Vector3(-half, height * 0.55, 0), Vector3(half, height * 0.55 + 0.22, 0.1), trim)
		# Fenêtres hautes, vitrées : décor seulement.
		for x: float in ([-0.6, 0.0, 0.6] if side < 2 else [0.0]):
			var y := height * 0.78
			mb.box(f, Vector3(x * half - 0.55, y - 0.6, 0), Vector3(x * half + 0.55, y + 0.55, 0.07), trim)
			mb.box(f, Vector3(x * half - 0.4, y - 0.45, 0), Vector3(x * half + 0.4, y + 0.4, 0.1), GLASS)
	for w: Dictionary in plan.windows:
		if w.side != side:
			continue
		var x: float = w.at * turn
		var r: float = w.w * 0.5
		var lo: float = w.lo
		var hi: float = w.hi
		for s: float in [-1.0, 1.0]:
			var edge := x + s * r
			mb.box(f, Vector3(edge - 0.07, lo - 0.07, -t - 0.05), Vector3(edge + 0.07, hi + 0.07, 0.07), trim)
			# Volet rabattu contre le mur, dehors.
			var out := x + s * (r + 0.33)
			mb.box(f, Vector3(out - 0.24, lo - 0.02, 0.02), Vector3(out + 0.24, hi + 0.02, 0.10), WOOD)
			for y: float in [lo + 0.15, hi - 0.15]:
				mb.box(f, Vector3(out - 0.24, y - 0.05, 0.10), Vector3(out + 0.24, y + 0.05, 0.125), WOOD_DARK)
		mb.box(f, Vector3(x - r - 0.1, lo - 0.1, -t - 0.08), Vector3(x + r + 0.1, lo, 0.14), trim)
		mb.box(f, Vector3(x - r - 0.07, hi, -t - 0.05), Vector3(x + r + 0.07, hi + 0.1, 0.07), trim)


static func _roof(mb: MeshBuilder, xf: Transform3D, style: Dictionary, plan: Dictionary, hx: float,
		hz: float, y: float, roof: Color, wall: Color) -> void:
	var rise: float = plan.rise
	mb.gable(xf, hx, hz, y, rise, roof, wall.darkened(0.1), style.overhang)
	# Pignons vus de l'intérieur.
	var inner := wall.darkened(0.2)
	mb.tri(xf * Vector3(hx, y, -hz), xf * Vector3(hx, y, hz), xf * Vector3(hx, y + rise, 0), inner)
	mb.tri(xf * Vector3(-hx, y, hz), xf * Vector3(-hx, y, -hz), xf * Vector3(-hx, y + rise, 0), inner)
	# Charpente : entraits, poinçons et panne faîtière.
	var frames := maxi(int(hx * 2.0 / 2.6), 2)
	var r: float = style.beam
	for k in range(1, frames):
		var x := -hx + k * hx * 2.0 / frames
		mb.box(xf, Vector3(x - r, y - 0.26, -hz + 0.05), Vector3(x + r, y - 0.02, hz - 0.05), WOOD_DARK)
		mb.box(xf, Vector3(x - r, y - 0.02, -r), Vector3(x + r, y + rise - 0.1, r), WOOD_DARK)
	mb.box(xf, Vector3(-hx, y + rise - 0.3, -0.1), Vector3(hx, y + rise - 0.12, 0.1), WOOD_DARK)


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


static func _furniture(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, kind: String,
		box: AABB, plan: Dictionary, tint: float) -> void:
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
			_chest(mb, xf, box)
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


## Caisse d'un coffre, sans son couvercle (chest_lid) : parois, fond sombre et ferrures.
static func _chest(mb: MeshBuilder, xf: Transform3D, box: AABB) -> void:
	var lo := box.position
	var hi := box.end
	var rim := hi.y - LID
	mb.box(xf, lo, Vector3(hi.x, lo.y + 0.08, hi.z), WOOD_DARK)
	const T := 0.07
	for wall: Array in [[lo.x, lo.z, hi.x, lo.z + T], [lo.x, hi.z - T, hi.x, hi.z],
			[lo.x, lo.z + T, lo.x + T, hi.z - T], [hi.x - T, lo.z + T, hi.x, hi.z - T]]:
		mb.box(xf, Vector3(wall[0], lo.y + 0.08, wall[1]), Vector3(wall[2], rim, wall[3]), WOOD)
	var along_x := box.size.x >= box.size.z
	var front := BuildingPlan.chest_front(box)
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
static func lid_hinge(box: AABB) -> Transform3D:
	var front := BuildingPlan.chest_front(box)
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
	var f := xf * (Transform3D(Basis.IDENTITY, Vector3(c.x, box.position.y, box.position.z)) if side == 1
			else Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(box.position.x, box.position.y, c.z)))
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
	var c: Vector3 = plan.hearth
	var top: float = height + plan.rise + 0.7
	var base := 0.0
	for item: Dictionary in plan.furniture:
		if item.kind == "hearth":
			base = item.box.end.y
			var box: AABB = item.box
			var r := 0.38
			var at := Vector3(box.position.x + r, 0, c.z) if plan.hearth_side == 3 \
					else Vector3(c.x, 0, box.position.z + r)
			mb.box(xf, at + Vector3(-r, base, -r), at + Vector3(r, top, r), STONE_DARK)
			mb.box(xf, at + Vector3(-r - 0.08, top, -r - 0.08), at + Vector3(r + 0.08, top + 0.16, r + 0.08), STONE)
