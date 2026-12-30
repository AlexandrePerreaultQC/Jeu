extends RefCounted
## Maillage des bâtiments où l'on entre, tiré de leur plan (building_plan.gd) : ce que
## l'on voit correspond aux murs que la simulation connaît.

const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")
const HomeGreenery := preload("res://src/world/home_greenery.gd")
const HomeFittings := preload("res://src/view/home_fittings.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")

const FLOOR := BuildingPlan.FLOOR
const STONE := Color(0.66, 0.63, 0.58, Surface.STONE)
const STONE_DARK := Color(0.50, 0.47, 0.45, Surface.STONE)
const POT := Color(0.56, 0.33, 0.23, Surface.PLASTER) ## terre cuite, sur les cheminées
const POT_HIGH := 0.34
const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const PLANK := Color(0.55, 0.39, 0.24)
const LINEN := Color(0.85, 0.80, 0.70)
const LAMP := Color(1.0, 0.80, 0.42)
const IRON := Color(0.30, 0.30, 0.33)
const MODEL_DEPTH := 0.45 ## les maisons au modèle entier ont leur propre pied jusque-là sous le sol (m)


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
	if style.get("made", false): # murs, toit et porte : voir view/site_model.gd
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
	_door(mb, xf, plan, plan.door_z, trim)
	FacadeMesh.build(mb, detail, xf, b, plan, style, wall, roof)
	if style.has("greenery"):
		HomeGreenery.build(detail, xf, b, plan, style.greenery)
	if style.get("sign", false):
		_sign(mb, glow, xf, plan)
	if plan.has("hearth"):
		_chimney(mb, xf, plan, s.y)
	if style.get("worn", false):
		_wear(mb, xf, plan, s.x * 0.5, s.z * 0.5, tint)


## Ce qu'un modèle entier (view/prop_looks.gd, HOUSES) laisse à dessiner : le pied des murs, jusque sous la pente.
static func around_model(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, depth: float) -> void:
	if depth > MODEL_DEPTH:
		for wing: Dictionary in plan.wings:
			var r: Rect2 = wing.rect
			mb.box(xf, Vector3(r.position.x, -depth, r.position.y), Vector3(r.end.x, -MODEL_DEPTH, r.end.y), STONE_DARK)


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


static func _door(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, hz: float, trim: Color) -> void:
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


## Un coffre dans le repère de la maison : son milieu au sol, x le long, z vers la face avant.
static func chest_place(item: Dictionary) -> Transform3D:
	var box: AABB = item.box
	var front: Vector3 = item.front
	var at := box.get_center()
	at.y = box.position.y
	return Transform3D(Basis(Vector3.UP.cross(front), Vector3.UP, front), at)


static func _chimney(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, height: float) -> void:
	var parts := RoofPlan.chimney(plan, height)
	if not parts.is_empty(): # la hotte du modèle de l'âtre monte jusque-là (view/home_fittings.gd)
		var top := HomeFittings.hood(plan)
		parts[0].size.y -= top - parts[0].position.y
		parts[0].position.y = top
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
	var top := Vector3(cap.get_center().x, cap.end.y, cap.get_center().z)
	mb.cone(xf, top, 0.2, 0.15, POT_HIGH, 8, POT)
	mb.cone(xf, top + Vector3(0, POT_HIGH, 0), 0.18, 0.18, 0.05, 8, POT.darkened(0.25))
