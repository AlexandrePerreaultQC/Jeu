extends RefCounted
## Habillage des façades et des toits des maisons : planches, colombages, pierres
## taillées, chaume, tuiles, lucarnes, bannières. Affichage seul : rien ici ne change la
## collision, tout est plaqué à quelques centimètres des murs et des toits du plan.
## Le style de chaque sorte de maison est dans HomeCatalog (« facade », « cover »...).
## mb reçoit ce qui doit se voir de loin ; detail, le menu dessin (vu de près seulement).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")

## Sens, le long d'un mur, de l'axe x de son repère : côtés +z, -z, +x, -x.
const TURN: Array[float] = [1.0, -1.0, -1.0, 1.0]
const ANGLE: Array[float] = [0.0, PI, PI * 0.5, -PI * 0.5]

const LIFT := 0.045        ## du menu dessin à la surface (sinon il scintille au loin)
const TIMBER_LIFT := 0.06  ## colombages, un peu plus saillants que le menu dessin
const JOINT := 0.035       ## largeur d'un joint ou d'une fente
const SHADE := 0.08        ## écart de clarté d'une maison à l'autre
const BOARD := 0.4         ## largeur d'une planche
const BAY := 1.7           ## écart visé entre deux poteaux de colombage
const BEAM := 0.16         ## largeur d'une poutre de colombage
const RAIL_Y := 1.04       ## lisse basse du colombage, à hauteur d'appui
const COURSE := 0.55       ## hauteur d'une assise de pierre
const STONE_LONG := 1.1    ## longueur moyenne d'une pierre
const LOG := 0.32          ## hauteur d'un rondin
const QUOIN_DEEP := 0.2    ## profondeur d'une pierre d'angle sous la face du mur
## Couvertures : rangs par pan, largeur d'une tuile, part de tuiles d'une autre teinte ; ridge : de combien le faîtage dépasse le toit (m).
const COVERS := {
	"thatch": {"rows": 4, "tile": 0.3, "odd": 0.0, "ridge": 0.2},
	"tiles": {"rows": 7, "tile": 0.55, "odd": 0.22, "ridge": 0.11},
	"slate": {"rows": 8, "tile": 0.6, "odd": 0.2, "ridge": 0.11},
	"shingle": {"rows": 6, "tile": 0.5, "odd": 0.3, "ridge": 0.11},
}
## Écarts de clarté d'une pièce à l'autre. Discrets : la matière vient des textures, et des
## rectangles trop marqués donnent un air de jeu de blocs.
const TONES := {
	"stone_dark": [0.03, 0.08], "stone_light": 0.05,
	"tile_dark": [0.05, 0.12], "tile_light": [0.03, 0.08],
	"row_dark": 0.03, "row_light": 0.025,
	"patch": 0.05,
}
const BANNERS: Array[Color] = [Color(0.68, 0.10, 0.10), Color(0.12, 0.24, 0.55),
		Color(0.13, 0.40, 0.22), Color(0.45, 0.14, 0.45)]
## Ombre peinte dans les couleurs des sommets : bande sous l'avant-toit et au pied du mur.
const EAVE_SHADE := {"from": 0.38, "size": 0.6, "dark": 0.30}  ## from : sous le haut du mur
const FOOT_SHADE := {"from": 0.5, "size": 0.45, "dark": 0.20}  ## from : au-dessus du sol
const SHADE_LIFT := 0.012
## Les planches couvrent tout le mur : la bande passerait derrière.
const SHADED: Array[String] = ["timber", "ashlar", "logs"]
const GOLD := Color(0.93, 0.72, 0.22)


## Teinte de la maison : un peu plus claire ou plus sombre que ses voisines.
static func shade(color: Color, tint: float) -> Color:
	var k := 1.0 + (fposmod(tint * 13.7, 1.0) - 0.5) * 2.0 * SHADE
	return Color(color.r * k, color.g * k, color.b * k)


static func build(mb: MeshBuilder, detail: MeshBuilder, xf: Transform3D, b: Dictionary,
		plan: Dictionary, style: Dictionary, wall: Color, roof: Color) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(float(b.tint) * 1000003.0)
	for face: Dictionary in plan.faces:
		# Chaque niveau est habillé depuis son plancher.
		var f := frame(xf, face).translated_local(Vector3(0, face.lo, 0))
		var mid: float = (face.from + face.to) * 0.5
		var half: float = (face.to - face.from) * 0.5
		var turn: float = TURN[face.side]
		var spans: Array[Rect2] = []
		for r: Rect2 in face.spans:
			var x := (r.position.x - mid) if turn > 0.0 else (mid - r.end.x)
			spans.append(Rect2(x, r.position.y - face.lo, r.size.x, r.size.y))
		_dress(mb, detail, f, spans, half, face.hi - face.lo, 0.0, style, wall, rng)
		if style.get("facade", "") in SHADED:
			var height: float = face.hi - face.lo
			if face.hi >= float(plan.wings[face.wing].eave) - 0.01:
				var top: float = height - EAVE_SHADE.from
				_band(mb, f, spans, half, top, top - EAVE_SHADE.size, wall.darkened(EAVE_SHADE.dark), wall)
			if face.lo == 0.0:
				var foot: float = FOOT_SHADE.from
				_band(mb, f, spans, half, foot, foot + FOOT_SHADE.size, wall.darkened(FOOT_SHADE.dark), wall)
	var none: Array[Rect2] = []
	for gable: Dictionary in plan.gables:
		_dress(mb, detail, gable_frame(xf, gable), none, gable.half, gable.base, gable.rise, style, wall, rng)
	if style.get("quoins", false):
		_quoins(mb, xf, plan, style.post, wall)
	if style.has("cover"):
		_cover(mb, detail, xf, style, plan, roof, rng)
	var color: Color = BANNERS[int(rng.randf() * BANNERS.size())]
	if style.get("banner", false):
		var front := xf * Transform3D(Basis.IDENTITY, Vector3(plan.door_x, 0, plan.door_z))
		_banner(mb, front, style, plan.wings[0].eave, color)
	if style.get("banners", false):
		for gable: Dictionary in plan.gables:
			if gable.side == 0:
				_banner(mb, gable_frame(xf, gable), style, gable.base, color)


## Dégradé sur les parties pleines d'un mur, de dark (à la hauteur at) au mur (à fade).
static func _band(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], half: float,
		at: float, fade: float, dark: Color, wall: Color) -> void:
	var low := minf(at, fade)
	var high := maxf(at, fade)
	for span in spans:
		var r := span.intersection(Rect2(-half, low, half * 2.0, high - low))
		if r.size.x <= 0.005 or r.size.y <= 0.005:
			continue
		var below := dark.lerp(wall, (r.position.y - at) / (fade - at))
		var above := dark.lerp(wall, (r.end.y - at) / (fade - at))
		var a := f * Vector3(r.position.x, r.position.y, SHADE_LIFT)
		var b := f * Vector3(r.end.x, r.position.y, SHADE_LIFT)
		var c := f * Vector3(r.end.x, r.end.y, SHADE_LIFT)
		var d := f * Vector3(r.position.x, r.end.y, SHADE_LIFT)
		mb.shaded_tri(a, b, c, below, below, above)
		mb.shaded_tri(a, c, d, below, above, above)


static func _dress(mb: MeshBuilder, detail: MeshBuilder, f: Transform3D, spans: Array[Rect2],
		half: float, height: float, gable: float, style: Dictionary, wall: Color,
		rng: RandomNumberGenerator) -> void:
	match style.get("facade", ""):
		"boards": _boards(detail, f, spans, half, height, gable, wall, rng)
		"logs": _logs(detail, f, spans, half, height, gable, wall, rng)
		"timber": _timber(mb, detail, f, spans, half, height, gable, style.timber, wall, rng)
		"ashlar": _ashlar(detail, f, spans, half, height, gable, wall, rng)


## Repère d'un pan de mur : x le long, z vers le dehors, origine au milieu de sa face.
static func frame(xf: Transform3D, face: Dictionary) -> Transform3D:
	var mid: float = (face.from + face.to) * 0.5
	var at := Vector3(mid, 0, face.line) if face.side < 2 else Vector3(face.line, 0, mid)
	return xf * Transform3D(Basis(Vector3.UP, ANGLE[face.side]), at)


static func gable_frame(xf: Transform3D, gable: Dictionary) -> Transform3D:
	var at: Vector2 = gable.at
	return xf * Transform3D(Basis(Vector3.UP, ANGLE[gable.side]), Vector3(at.x, 0, at.y))


## Repère d'un toit : x le long du faîte. Pour un faîte le long de z, z vaut alors -x.
static func wing_frame(xf: Transform3D, axis: int) -> Transform3D:
	return xf if axis == 0 else xf * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3.ZERO)


## Un polygone plan de toit : sa face tournée vers le ciel, et son dessous.
static func flat_roof(mb: MeshBuilder, points: PackedVector3Array, top: Color, under: Color) -> void:
	for k in range(1, points.size() - 1):
		var a := points[0]
		var b := points[k]
		var c := points[k + 1]
		if (b - a).cross(c - a).y < 0.0:
			var swap := b
			b = c
			c = swap
		mb.tri(a, b, c, top)
		mb.tri(a, c, b, under)


static func _skyward(mb: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, color: Color) -> void:
	if (b - a).cross(c - a).y < 0.0:
		mb.tri(a, c, b, color)
	else:
		mb.tri(a, b, c, color)


## Quadrilatère plat face au dehors, dans le repère d'une face.
static func _flat(mb: MeshBuilder, f: Transform3D, x0: float, y0: float, x1: float, y1: float,
		color: Color, lift := LIFT) -> void:
	mb.quad(f * Vector3(x0, y0, lift), f * Vector3(x1, y0, lift), f * Vector3(x1, y1, lift),
			f * Vector3(x0, y1, lift), color)


## Le même, limité aux parties pleines.
static func _clipped(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], area: Rect2,
		color: Color, lift := LIFT) -> void:
	for span in spans:
		var r := span.intersection(area)
		if r.size.x > 0.005 and r.size.y > 0.005:
			_flat(mb, f, r.position.x, r.position.y, r.end.x, r.end.y, color, lift)


## Demi-largeur d'un pignon à la hauteur y.
static func _gable_half(half: float, base: float, rise: float, y: float) -> float:
	return half * (1.0 - clampf((y - base) / rise, 0.0, 1.0))


## Planches verticales disjointes, quelques réparations, de la boue au pied.
static func _boards(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], half: float,
		height: float, gable: float, wall: Color, rng: RandomNumberGenerator) -> void:
	var count := maxi(roundi(half * 2.0 / BOARD), 1)
	var w := half * 2.0 / count
	var dark := wall.darkened(0.45)
	for k in count:
		var x := -half + k * w
		var tone := wall.darkened(rng.randf_range(-0.06, 0.2))
		if rng.randf() < 0.07: # planche remplacée, plus claire
			tone = wall.lightened(0.25)
		_clipped(mb, f, spans, Rect2(x + JOINT, 0.0, w - JOINT, height), tone)
		_clipped(mb, f, spans, Rect2(x, 0.0, JOINT, height), dark)
		if gable > 0.0:
			var x0 := x + JOINT
			var x1 := x + w
			var top0 := height + gable * clampf(1.0 - absf(x0) / half, 0.0, 1.0)
			var top1 := height + gable * clampf(1.0 - absf(x1) / half, 0.0, 1.0)
			mb.quad(f * Vector3(x0, height, LIFT), f * Vector3(x1, height, LIFT),
					f * Vector3(x1, top1, LIFT), f * Vector3(x0, top0, LIFT), tone)
			_flat(mb, f, x, height, x + JOINT, top0, dark)
		# Éclaboussures de boue.
		_clipped(mb, f, spans, Rect2(x, 0.0, w, rng.randf_range(0.1, 0.45)),
				wall.darkened(0.38), LIFT + 0.005)


## Rondins couchés.
static func _logs(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], half: float,
		height: float, gable: float, wall: Color, rng: RandomNumberGenerator) -> void:
	var y := 0.0
	while y < height + gable - LOG:
		var reach := half if y < height else _gable_half(half, height, gable, y + LOG)
		var tone := wall.darkened(rng.randf_range(-0.08, 0.15))
		var area := Rect2(-reach, y + JOINT, reach * 2.0, LOG - JOINT)
		var joint := Rect2(-reach, y, reach * 2.0, JOINT)
		if y < height:
			_clipped(mb, f, spans, area, tone)
			_clipped(mb, f, spans, joint, wall.darkened(0.5))
		else:
			_flat(mb, f, area.position.x, area.position.y, area.end.x, area.end.y, tone)
			_flat(mb, f, joint.position.x, y, joint.end.x, joint.end.y, wall.darkened(0.5))
		y += LOG


## Colombages : poteaux, lisse, écharpes entre les ouvertures et au pignon.
static func _timber(mb: MeshBuilder, detail: MeshBuilder, f: Transform3D, spans: Array[Rect2],
		half: float, height: float, gable: float, wood: Color, wall: Color,
		rng: RandomNumberGenerator) -> void:
	var bays := maxi(roundi(half * 2.0 / BAY), 2)
	var w := half * 2.0 / bays
	_clipped(mb, f, spans, Rect2(-half, RAIL_Y - BEAM, half * 2.0, BEAM), wood, TIMBER_LIFT)
	for k in bays + 1:
		var x := clampf(-half + k * w, -half + BEAM * 0.5, half - BEAM * 0.5)
		_clipped(mb, f, spans, Rect2(x - BEAM * 0.5, 0.45, BEAM, height - 0.6), wood, TIMBER_LIFT)
	var low := RAIL_Y
	var high := height - 0.38
	for k in bays:
		var x0 := -half + k * w + BEAM * 0.5
		var x1 := x0 + w - BEAM
		# Une écharpe seulement dans une travée sans ouverture.
		if spans.any(func(r: Rect2) -> bool:
				return r.position.x <= x0 and r.end.x >= x1 and r.position.y <= low and r.end.y >= high):
			var up := k < bays / 2.0
			_beam(mb, f, Vector2(x0, low if up else high), Vector2(x1, high if up else low), wood)
		# Enduit taché, par endroits.
		if rng.randf() < 0.5:
			var px := rng.randf_range(x0, x1 - 0.4)
			_clipped(detail, f, spans, Rect2(px, rng.randf_range(0.5, high - 0.4),
					rng.randf_range(0.25, 0.6), rng.randf_range(0.15, 0.4)), wall.darkened(TONES.patch))
	if gable > 0.0:
		_beam(mb, f, Vector2(0, height), Vector2(0, height + gable - 0.2), wood)
		var mid := height + gable * 0.45
		var reach := _gable_half(half, height, gable, mid)
		_beam(mb, f, Vector2(-reach, mid), Vector2(reach, mid), wood)
		for side: float in [-1.0, 1.0]:
			_beam(mb, f, Vector2(side * half * 0.55, height), Vector2(0, mid), wood)


## Une poutre plate d'un point à l'autre d'une face.
static func _beam(mb: MeshBuilder, f: Transform3D, a: Vector2, b: Vector2, color: Color) -> void:
	var n := (b - a).normalized().orthogonal() * BEAM * 0.45
	if n.x + n.y < 0.0:
		n = -n
	var p: Array[Vector2] = [a - n, b - n, b + n, a + n]
	if (p[1] - p[0]).cross(p[2] - p[0]) < 0.0:
		p.reverse()
	mb.quad(f * Vector3(p[0].x, p[0].y, TIMBER_LIFT), f * Vector3(p[1].x, p[1].y, TIMBER_LIFT),
			f * Vector3(p[2].x, p[2].y, TIMBER_LIFT), f * Vector3(p[3].x, p[3].y, TIMBER_LIFT), color)


## Pierre de taille : des assises marquées et quelques blocs d'une autre teinte.
static func _ashlar(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], half: float,
		height: float, gable: float, wall: Color, rng: RandomNumberGenerator) -> void:
	var y := 0.5
	var row := 0
	while y < height + gable - COURSE:
		var reach := half if y < height else _gable_half(half, height, gable, y + COURSE)
		if y < height:
			_clipped(mb, f, spans, Rect2(-reach, y, reach * 2.0, JOINT), wall.darkened(0.22))
		else:
			_flat(mb, f, -reach, y, reach, y + JOINT, wall.darkened(0.22))
		var x := -reach + (row % 2) * STONE_LONG * 0.5
		while x < reach - 0.3:
			var w := minf(rng.randf_range(0.7, 1.4), reach - x)
			if rng.randf() < 0.22:
				var tone := wall.darkened(rng.randf_range(TONES.stone_dark[0], TONES.stone_dark[1])) if rng.randf() < 0.6 \
						else wall.lightened(TONES.stone_light)
				var area := Rect2(x, y + JOINT, w - JOINT, COURSE - JOINT)
				if y < height:
					_clipped(mb, f, spans, area, tone)
				else:
					_flat(mb, f, area.position.x, area.position.y, area.end.x, area.end.y, tone)
			x += w
		y += COURSE
		row += 1


## Pierres d'angle : de gros blocs clairs, longs et courts en alternance. Chaque bloc est
## fait de deux dalles minces, une par façade : rien ne traverse le mur jusqu'à l'intérieur.
static func _quoins(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, post: float, wall: Color) -> void:
	var tone := wall.lightened(0.22)
	var r := post * 0.4 + 0.05 # dépasse du montant d'angle
	var deep: float = minf(QUOIN_DEEP, float(plan.wall) - 0.05)
	for corner: Dictionary in plan.corners:
		var at: Vector2 = corner.at
		var away: Vector2 = corner.out
		# Du coin : « x » vers le dedans le long de la façade avant, « z » le long du côté.
		var slab := func(y: float, x0: float, z0: float, x1: float, z1: float, color: Color) -> void:
			var a := at - away * Vector2(x0, z0)
			var b := at - away * Vector2(x1, z1)
			mb.box(xf, Vector3(minf(a.x, b.x), y, minf(a.y, b.y)),
					Vector3(maxf(a.x, b.x), y + COURSE - 0.06, maxf(a.y, b.y)), color)
		for k in int((corner.hi - corner.lo - 0.4) / COURSE):
			var long := 0.85 if k % 2 == 0 else 0.5
			var short := 0.5 if k % 2 == 0 else 0.85
			var y: float = corner.lo + 0.05 + k * COURSE
			var color := tone if k % 2 == 0 else tone.darkened(0.08)
			slab.call(y, -r, -r, long, deep, color)
			slab.call(y, -r, deep, deep, short, color)


## Couverture des toits : rangs, faîtage et ornements de pignon selon la sorte.
static func _cover(mb: MeshBuilder, detail: MeshBuilder, xf: Transform3D, style: Dictionary,
		plan: Dictionary, roof: Color, rng: RandomNumberGenerator) -> void:
	var cover: String = style.cover
	for ridge_line: Dictionary in plan.ridges:
		for side: float in [-1.0, 1.0]:
			# Les morceaux de ce pan, en (le long du faîte, de l'égout 0 au faîte 1).
			var pieces: Array[PackedVector2Array] = []
			var pan := {}
			for part: Dictionary in plan.roof:
				if part.wing != ridge_line.wing or part.side != side:
					continue
				pan = part
				var piece := PackedVector2Array()
				for p: Vector3 in part.corners:
					var q := p.z if part.axis == 0 else p.x
					piece.append(Vector2(p.x if part.axis == 0 else p.z, 1.0 - part.side * (q - part.mid) / part.reach))
				pieces.append(piece)
			if not pieces.is_empty():
				_tiles(detail, xf, pan, pieces, style, roof if side > 0.0 else roof.darkened(0.08), rng)
		_ridge(mb, xf, style, ridge_line, roof)
	var main: Rect2 = plan.wings[0].rect
	var spots: Array = [] # [x, côté, grandeur]
	if style.get("dormers", false):
		for side: float in [-1.0, 1.0]:
			for share: float in [-0.45, 0.45]:
				spots.append([main.get_center().x + share * main.size.x * 0.5, side, 1.0])
	if style.get("pediment", false):
		spots.append([float(plan.door_x), 1.0, 1.7])
	for spot: Array in spots:
		var ridge_line: Dictionary = plan.ridges[0]
		var wide: float = DORMER_WIDE * spot[2]
		# Pas de lucarne là où un autre toit s'accroche.
		var clear := true
		for x: float in [spot[0] - wide - 0.2, spot[0] + wide + 0.2]:
			var z: float = ridge_line.mid + spot[1] * ridge_line.reach * (1.0 - DORMER_FOOT)
			clear = clear and plan.roof.any(func(p: Dictionary) -> bool:
					return p.wing == 0 and p.side == spot[1] and RoofPlan.covers(p, x, z))
		if clear:
			var low := RoofPlan.eave_edge(ridge_line)
			_dormer(mb, xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, ridge_line.mid)), spot[0], spot[1],
					ridge_line.reach, low, ridge_line.ridge, roof, style, spot[2])


## Rangs de tuiles, d'ardoises, de bardeaux ou de chaume d'un pan, limités à ses morceaux.
static func _tiles(mb: MeshBuilder, xf: Transform3D, pan: Dictionary, pieces: Array[PackedVector2Array],
		style: Dictionary, base: Color, rng: RandomNumberGenerator) -> void:
	var cover: String = style.cover
	var spec: Dictionary = COVERS[cover]
	var rows: int = spec.rows
	var low := RoofPlan.eave_edge(pan)
	var from: float = pan.from
	var to: float = pan.to
	var at := func(s: float, u: float, lift: float) -> Vector3:
		var q: float = pan.mid + pan.side * pan.reach * (1.0 - u)
		var y: float = lerpf(low, pan.ridge, u) + lift
		return xf * (Vector3(s, y, q) if pan.axis == 0 else Vector3(q, y, s))
	var strip := func(x0: float, x1: float, u0: float, u1: float, color: Color, lift: float) -> void:
		for piece in pieces:
			var p := RoofPlan.clip(piece, Vector2(1, 0), x0)
			p = RoofPlan.clip(p, Vector2(-1, 0), -x1)
			p = RoofPlan.clip(p, Vector2(0, 1), u0)
			p = RoofPlan.clip(p, Vector2(0, -1), -u1)
			for k in range(1, p.size() - 1):
				_skyward(mb, at.call(p[0].x, p[0].y, lift), at.call(p[k].x, p[k].y, lift),
						at.call(p[k + 1].x, p[k + 1].y, lift), color)
	var count := maxi(roundi((to - from) / float(spec.tile)), 1)
	var w := (to - from) / count
	for row in rows:
		var u0 := float(row) / rows
		var u1 := float(row + 1) / rows
		var tone := base.lightened(TONES.row_light) if row % 2 == 0 else base.darkened(TONES.row_dark)
		strip.call(from, to, u0, u1, tone, LIFT)
		if cover == "thatch":
			# Bord effiloché : des brins qui pendent sur le rang du dessous.
			for k in count:
				var x := from + k * w
				var fall := rng.randf_range(0.02, 0.06)
				var tip := maxf(u0 - fall, -0.04)
				var point := x + w * rng.randf_range(0.2, 0.8)
				var straw := tone.darkened(rng.randf_range(0.0, 0.10))
				var root := Vector2(x + w * 0.5, u0 + 0.015)
				if pieces.any(func(p: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(root, p)):
					_skyward(mb, at.call(x, u0 + 0.015, LIFT + 0.02), at.call(x + w, u0 + 0.015, LIFT + 0.02),
							at.call(point, tip, LIFT + 0.02), straw)
			continue
		strip.call(from, to, u0, u0 + 0.16 / rows, base.darkened(0.3), LIFT + 0.008)
		for k in count:
			if rng.randf() >= float(spec.odd):
				continue
			var x := from + k * w + (row % 2) * w * 0.5
			var odd := base.darkened(rng.randf_range(TONES.tile_dark[0], TONES.tile_dark[1])) if rng.randf() < 0.55 \
					else base.lightened(rng.randf_range(TONES.tile_light[0], TONES.tile_light[1]))
			strip.call(x, minf(x + w - 0.04, to), u0 + 0.16 / rows, u1, odd, LIFT + 0.008)


## Faîtage d'une aile, avec ses planches de rive (ou perches) et ses épis aux pignons.
static func _ridge(mb: MeshBuilder, xf: Transform3D, style: Dictionary, line: Dictionary, roof: Color) -> void:
	var cover: String = style.cover
	var f := wing_frame(xf, line.axis)
	var mid: float = line.mid * (1.0 if line.axis == 0 else -1.0)
	var top: float = line.ridge
	var reach: float = line.reach
	var low := RoofPlan.eave_edge(line)
	var color := roof.darkened(0.25) if cover != "thatch" else roof.darkened(0.15)
	var thick: float = COVERS[cover].ridge
	var x0: float = minf(line.from, line.to) - (0.04 if line.open[0] else 0.0)
	var x1: float = maxf(line.from, line.to) + (0.04 if line.open[1] else 0.0)
	mb.box(f, Vector3(x0, top - 0.06, mid - thick), Vector3(x1, top + thick, mid + thick), color)
	for k in 2:
		if not line.open[k]:
			continue
		var end := 1.0 if k == 1 else -1.0
		var x: float = (line.to if k == 1 else line.from) + end * 0.03
		if cover == "thatch": # perches croisées au-dessus des pignons
			for side: float in [-1.0, 1.0]:
				var lean := f * Transform3D(Basis(Vector3.RIGHT, side * atan2(reach, top - low)), Vector3(x, top, mid))
				mb.box(lean, Vector3(-0.07, -0.7, -0.07), Vector3(0.07, 0.75, 0.07), Color(0.29, 0.18, 0.10))
		else: # planches de rive
			for side: float in [-1.0, 1.0]:
				var a := Vector3(x, low, mid + side * reach)
				var b := Vector3(x, top, mid)
				var drop := Vector3(0, -0.2, 0)
				var rim := style.get("trim", color) as Color
				var p: Array[Vector3] = [f * (a + drop), f * (b + drop), f * (b + Vector3(0, 0.05, 0)),
						f * (a + Vector3(0, 0.05, 0))]
				mb.quad(p[0], p[1], p[2], p[3], rim)
				mb.quad(p[3], p[2], p[1], p[0], rim)
		if style.get("finials", false): # épis de faîtage dorés
			var tip := Vector3(x - end * 0.13, top, mid)
			mb.cone(f, tip, 0.14, 0.05, 0.75, 6, color)
			mb.blob(f * (tip + Vector3(0, 0.95, 0)), Vector3.ONE * 0.24, GOLD)


const DORMER_FOOT := 0.24 ## place d'une lucarne sur le pan, de l'égout (0) au faîte (1)
const DORMER_WIDE := 0.55 ## sa demi-largeur
const DORMER_TALL := 0.85 ## hauteur de sa façade
const DORMER_RISE := 0.5  ## hauteur de son petit pignon
const DORMER_OVER := 0.14 ## débord de son toit


## Lucarne posée sur un pan : sa fenêtre regarde du même côté que le pan. Tout s'arrête au
## plan du grand toit : le moindre morceau dessous se verrait depuis les combles.
static func _dormer(mb: MeshBuilder, xf: Transform3D, x: float, side: float, oz: float,
		low: float, top: float, roof: Color, style: Dictionary, grow: float) -> void:
	var wide := DORMER_WIDE * grow
	var rise := DORMER_RISE * grow
	var wall := style.wall_colors[0] as Color
	var y := lerpf(low, top, DORMER_FOOT)
	var high := y + DORMER_TALL
	var front := oz * (1.0 - DORMER_FOOT)
	# Où le grand toit passe à la hauteur h.
	var meet := func(h: float) -> float:
		return oz * clampf((top - h) / (top - low), 0.0, 1.0)
	# Repère tourné : x en travers, z vers le dehors.
	var f := xf * Transform3D(Basis(Vector3.UP, 0.0 if side > 0.0 else PI), Vector3(x, 0, 0))
	mb.quad(f * Vector3(-wide, y, front), f * Vector3(wide, y, front),
			f * Vector3(wide, high, front), f * Vector3(-wide, high, front), wall)
	mb.tri(f * Vector3(wide, y, front), f * Vector3(wide, high, meet.call(high)),
			f * Vector3(wide, high, front), wall.darkened(0.1))
	mb.tri(f * Vector3(-wide, y, front), f * Vector3(-wide, high, front),
			f * Vector3(-wide, high, meet.call(high)), wall.darkened(0.1))
	mb.tri(f * Vector3(-wide, high, front), f * Vector3(wide, high, front),
			f * Vector3(0, high + rise, front), wall)
	# Les deux pans de son toit, taillés en biais contre le grand.
	var eave := high - DORMER_OVER * rise / wide
	var lip := front + DORMER_OVER
	for s: float in [-1.0, 1.0]:
		var out := s * (wide + DORMER_OVER)
		flat_roof(mb, PackedVector3Array([f * Vector3(out, eave, lip), f * Vector3(0, high + rise, lip),
				f * Vector3(0, high + rise, meet.call(high + rise)), f * Vector3(out, eave, meet.call(eave))]),
				roof if s > 0.0 else roof.darkened(0.08), roof.darkened(0.4))
	mb.quad(f * Vector3(-0.3, y + 0.14, front + 0.02), f * Vector3(0.3, y + 0.14, front + 0.02),
			f * Vector3(0.3, y + 0.68, front + 0.02), f * Vector3(-0.3, y + 0.68, front + 0.02),
			Color(0.16, 0.19, 0.24))
	mb.box(f, Vector3(-0.035, y + 0.14, front), Vector3(0.035, y + 0.68, front + 0.04), GOLD)


## Bannière à blason contre un mur, sous le toit. f : repère du mur, x = 0 au milieu.
static func _banner(mb: MeshBuilder, f: Transform3D, style: Dictionary, height: float, color: Color) -> void:
	var high := height - 0.55
	var low := maxf(float(style.get("upstairs", 3.0)) + 0.35, high - 2.0)
	if high - low < 0.9:
		return
	mb.box(f, Vector3(-0.75, high, 0), Vector3(0.75, high + 0.09, 0.2), GOLD.darkened(0.25))
	var z := 0.13
	var fork := low + 0.35
	_flat(mb, f, -0.62, fork, 0.62, high, color, z)
	mb.tri(f * Vector3(-0.62, fork, z), f * Vector3(-0.62, low, z), f * Vector3(0, fork, z), color)
	mb.tri(f * Vector3(0, fork, z), f * Vector3(0.62, low, z), f * Vector3(0.62, fork, z), color)
	var mid := (high + fork) * 0.5
	var p: Array[Vector3] = [f * Vector3(-0.3, mid, z + 0.01), f * Vector3(0, mid - 0.4, z + 0.01),
			f * Vector3(0.3, mid, z + 0.01), f * Vector3(0, mid + 0.4, z + 0.01)]
	mb.quad(p[0], p[1], p[2], p[3], GOLD)
