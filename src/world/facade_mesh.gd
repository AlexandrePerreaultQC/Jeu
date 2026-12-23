extends RefCounted
## Habillage des façades et des toits des maisons : planches, colombages, pierres
## taillées, chaume, tuiles, lucarnes, bannières. Affichage seul : rien ici ne change la
## collision, tout est plaqué à quelques centimètres des murs et des toits du plan.
## Le style de chaque sorte de maison est dans HomeCatalog (« facade », « cover »...).
## mb reçoit ce qui doit se voir de loin ; detail, le menu dessin (vu de près seulement).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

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
## Couvertures : rangs par pan, largeur d'une tuile, part de tuiles d'une autre teinte.
const COVERS := {
	"thatch": {"rows": 4, "tile": 0.45, "odd": 0.0},
	"tiles": {"rows": 7, "tile": 0.55, "odd": 0.22},
	"slate": {"rows": 8, "tile": 0.6, "odd": 0.2},
	"shingle": {"rows": 6, "tile": 0.5, "odd": 0.3},
}
const BANNERS: Array[Color] = [Color(0.68, 0.10, 0.10), Color(0.12, 0.24, 0.55),
		Color(0.13, 0.40, 0.22), Color(0.45, 0.14, 0.45)]
const GOLD := Color(0.93, 0.72, 0.22)


## Teinte de la maison : un peu plus claire ou plus sombre que ses voisines.
static func shade(color: Color, tint: float) -> Color:
	var k := 1.0 + (fposmod(tint * 13.7, 1.0) - 0.5) * 2.0 * SHADE
	return Color(color.r * k, color.g * k, color.b * k)


static func build(mb: MeshBuilder, detail: MeshBuilder, xf: Transform3D, b: Dictionary,
		plan: Dictionary, style: Dictionary, wall: Color, roof: Color) -> void:
	var s: Vector3 = b.size
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var rng := RandomNumberGenerator.new()
	rng.seed = int(float(b.tint) * 1000003.0)
	for side in 4:
		var f := _face(xf, side, hx, hz)
		var half := hx if side < 2 else hz
		var spans := _spans(plan, side, hx, hz)
		var gable: float = plan.rise if side >= 2 else 0.0
		match style.get("facade", ""):
			"boards": _boards(detail, f, spans, half, s.y, gable, wall, rng)
			"logs": _logs(detail, f, spans, half, s.y, gable, wall, rng)
			"timber": _timber(mb, detail, f, spans, half, s.y, gable, style.timber, wall, rng)
			"ashlar": _ashlar(detail, f, spans, half, s.y, gable, wall, rng)
	if style.get("quoins", false):
		_quoins(mb, xf, hx, hz, s.y, style.post, wall)
	if style.has("cover"):
		_cover(mb, detail, xf, style, hx, hz, s.y, plan.rise, roof, rng)
	if style.get("banner", false):
		_banner(mb, xf, plan, style, hz, s.y, BANNERS[int(rng.randf() * BANNERS.size())])


## Repère d'un mur : x le long, z vers le dehors, origine au milieu de la face extérieure.
static func _face(xf: Transform3D, side: int, hx: float, hz: float) -> Transform3D:
	match side:
		0: return xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, hz))
		1: return xf * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -hz))
		2: return xf * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(hx, 0, 0))
	return xf * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(-hx, 0, 0))


## Les parties pleines d'un mur, en (x le long de la face, y) : portes et fenêtres exclues.
static func _spans(plan: Dictionary, side: int, hx: float, hz: float) -> Array[Rect2]:
	var t: float = plan.wall
	var out: Array[Rect2] = []
	for box: AABB in plan.walls:
		var lo := box.position
		var hi := box.end
		var from: float
		var to: float
		match side:
			0:
				if not (is_equal_approx(hi.z, hz) and is_equal_approx(box.size.z, t)):
					continue
				from = lo.x
				to = hi.x
			1:
				if not (is_equal_approx(lo.z, -hz) and is_equal_approx(box.size.z, t)):
					continue
				from = -hi.x
				to = -lo.x
			_:
				var mine := is_equal_approx(hi.x, hx) if side == 2 else is_equal_approx(lo.x, -hx)
				if not (mine and is_equal_approx(box.size.x, t) and lo.z > -hz + 0.01 and hi.z < hz - 0.01):
					continue
				from = -hi.z if side == 2 else lo.z
				to = -lo.z if side == 2 else hi.z
				# Jusqu'aux coins : l'épaisseur des murs voisins fait partie de la face.
				if from <= -hz + t + 0.01:
					from = -hz
				if to >= hz - t - 0.01:
					to = hz
		out.append(Rect2(from, lo.y, to - from, box.size.y))
	return out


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
					rng.randf_range(0.25, 0.6), rng.randf_range(0.15, 0.4)), wall.darkened(0.12))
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
				var tone := wall.darkened(rng.randf_range(0.07, 0.17)) if rng.randf() < 0.6 \
						else wall.lightened(0.14)
				var area := Rect2(x, y + JOINT, w - JOINT, COURSE - JOINT)
				if y < height:
					_clipped(mb, f, spans, area, tone)
				else:
					_flat(mb, f, area.position.x, area.position.y, area.end.x, area.end.y, tone)
			x += w
		y += COURSE
		row += 1


## Pierres d'angle : de gros blocs clairs, longs et courts en alternance.
static func _quoins(mb: MeshBuilder, xf: Transform3D, hx: float, hz: float, height: float,
		post: float, wall: Color) -> void:
	var tone := wall.lightened(0.22)
	var r := post * 0.4 + 0.05 # dépasse du montant d'angle
	var count := int((height - 0.4) / COURSE)
	for corner: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
		for k in count:
			var long := 0.85 if k % 2 == 0 else 0.5
			var short := 0.5 if k % 2 == 0 else 0.85
			var y := 0.05 + k * COURSE
			var out := Vector2(corner.x * (hx + r), corner.y * (hz + r))
			var into := Vector2(corner.x * (hx - long), corner.y * (hz - short))
			mb.box(xf, Vector3(minf(out.x, into.x), y, minf(out.y, into.y)),
					Vector3(maxf(out.x, into.x), y + COURSE - 0.06, maxf(out.y, into.y)),
					tone if k % 2 == 0 else tone.darkened(0.08))


## Couverture d'un toit : rangs, faîtage et ornements de pignon selon la sorte.
static func _cover(mb: MeshBuilder, detail: MeshBuilder, xf: Transform3D, style: Dictionary,
		hx: float, hz: float, y: float, rise: float, roof: Color, rng: RandomNumberGenerator) -> void:
	var cover: String = style.cover
	var spec: Dictionary = COVERS[cover]
	var over: float = style.overhang
	var ox := hx + over
	var oz := hz + over
	var low := y - over * rise / hz
	var top := y + rise
	var rows: int = spec.rows
	for side: float in [-1.0, 1.0]:
		var base := roof if side > 0.0 else roof.darkened(0.08) # comme MeshBuilder.gable
		# Point du pan : x le long, u de l'égout (0) au faîte (1).
		var at := func(x: float, u: float, lift := LIFT) -> Vector3:
			return xf * Vector3(x, lerpf(low, top, u) + lift, side * oz * (1.0 - u))
		var strip := func(x0: float, x1: float, u0: float, u1: float, color: Color, lift: float) -> void:
			var a: Vector3 = at.call(x0, u0, lift)
			var b: Vector3 = at.call(x1, u0, lift)
			var c: Vector3 = at.call(x1, u1, lift)
			var d: Vector3 = at.call(x0, u1, lift)
			if side > 0.0:
				detail.quad(a, b, c, d, color)
			else:
				detail.quad(b, a, d, c, color)
		var count := maxi(roundi(ox * 2.0 / float(spec.tile)), 1)
		var w := ox * 2.0 / count
		for row in rows:
			var u0 := float(row) / rows
			var u1 := float(row + 1) / rows
			var tone := base.lightened(0.06) if row % 2 == 0 else base.darkened(0.07)
			strip.call(-ox, ox, u0, u1, tone, LIFT)
			if cover == "thatch":
				# Bord effiloché : des brins qui pendent sur le rang du dessous.
				for k in count:
					var x := -ox + k * w
					var fall := rng.randf_range(0.03, 0.11)
					var tip := maxf(u0 - fall, -0.04)
					var a: Vector3 = at.call(x, u0 + 0.015, LIFT + 0.02)
					var b: Vector3 = at.call(x + w, u0 + 0.015, LIFT + 0.02)
					var c: Vector3 = at.call(x + w * rng.randf_range(0.2, 0.8), tip, LIFT + 0.02)
					var straw := tone.darkened(rng.randf_range(0.0, 0.22))
					if side > 0.0:
						detail.tri(a, c, b, straw)
					else:
						detail.tri(b, c, a, straw)
				continue
			strip.call(-ox, ox, u0, u0 + 0.16 / rows, base.darkened(0.3), LIFT + 0.008)
			for k in count:
				if rng.randf() >= float(spec.odd):
					continue
				var x := -ox + k * w + (row % 2) * w * 0.5
				var odd := base.darkened(rng.randf_range(0.14, 0.26)) if rng.randf() < 0.55 \
						else base.lightened(rng.randf_range(0.12, 0.22))
				strip.call(x, minf(x + w - 0.04, ox), u0 + 0.16 / rows, u1, odd, LIFT + 0.008)
	# Faîtage.
	var ridge := roof.darkened(0.25) if cover != "thatch" else roof.darkened(0.15)
	var thick := 0.2 if cover == "thatch" else 0.11
	mb.box(xf, Vector3(-ox - 0.04, top - 0.06, -thick), Vector3(ox + 0.04, top + thick, thick), ridge)
	for end: float in [-1.0, 1.0]:
		var x := end * (ox + 0.03)
		if cover == "thatch": # perches croisées au-dessus des pignons
			for side: float in [-1.0, 1.0]:
				var lean := xf * Transform3D(Basis(Vector3.RIGHT, side * atan2(oz, top - low)), Vector3(x, top, 0))
				mb.box(lean, Vector3(-0.07, -0.7, -0.07), Vector3(0.07, 0.75, 0.07), Color(0.29, 0.18, 0.10))
		else: # planches de rive
			for side: float in [-1.0, 1.0]:
				var a := Vector3(x, low, side * oz)
				var b := Vector3(x, top, 0)
				var drop := Vector3(0, -0.2, 0)
				var rim := style.get("trim", ridge) as Color
				var p: Array[Vector3] = [xf * (a + drop), xf * (b + drop), xf * (b + Vector3(0, 0.05, 0)),
						xf * (a + Vector3(0, 0.05, 0))]
				mb.quad(p[0], p[1], p[2], p[3], rim)
				mb.quad(p[3], p[2], p[1], p[0], rim)
		if style.get("finials", false): # épis de faîtage dorés
			mb.cone(xf, Vector3(end * (ox - 0.1), top, 0), 0.14, 0.05, 0.75, 6, ridge)
			mb.blob(xf * Vector3(end * (ox - 0.1), top + 0.95, 0), Vector3.ONE * 0.24, GOLD)
	if style.get("dormers", false):
		for side: float in [-1.0, 1.0]:
			for x: float in [-hx * 0.45, hx * 0.45]:
				_dormer(mb, xf, x, side, oz, low, top, roof, style)


## Lucarne posée sur un pan : sa fenêtre regarde du même côté que le pan.
static func _dormer(mb: MeshBuilder, xf: Transform3D, x: float, side: float, oz: float,
		low: float, top: float, roof: Color, style: Dictionary) -> void:
	const FOOT := 0.24 ## sa place sur le pan, de l'égout (0) au faîte (1)
	const TALL := 0.85
	const WIDE := 0.55 ## demi-largeur
	var y := lerpf(low, top, FOOT)
	var front := oz * (1.0 - FOOT)
	var back := oz * (1.0 - clampf((y + TALL + 0.45 - low) / (top - low), 0.0, 1.0))
	# Repère tourné : x en travers, z vers le dehors.
	var f := xf * Transform3D(Basis(Vector3.UP, 0.0 if side > 0.0 else PI), Vector3(x, 0, 0))
	mb.box(f, Vector3(-WIDE, y - 0.1, back), Vector3(WIDE, y + TALL, front), (style.wall_colors[0] as Color))
	mb.quad(f * Vector3(-0.3, y + 0.14, front + 0.02), f * Vector3(0.3, y + 0.14, front + 0.02),
			f * Vector3(0.3, y + 0.68, front + 0.02), f * Vector3(-0.3, y + 0.68, front + 0.02),
			Color(0.16, 0.19, 0.24))
	mb.box(f, Vector3(-0.035, y + 0.14, front), Vector3(0.035, y + 0.68, front + 0.04), GOLD)
	var turned := f * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0, 0, (front + back) * 0.5))
	mb.gable(turned, (front - back) * 0.5, WIDE, y + TALL, 0.5, roof, style.wall_colors[0], 0.14)


## Bannière à blason au-dessus de la porte, entre les fenêtres de l'étage.
static func _banner(mb: MeshBuilder, xf: Transform3D, plan: Dictionary, style: Dictionary,
		hz: float, height: float, color: Color) -> void:
	var x: float = plan.door_x
	var high := height - 0.55
	var low := maxf(float(style.get("upstairs", 3.0)) + 0.35, high - 2.0)
	if high - low < 0.9:
		return
	var f := xf * Transform3D(Basis.IDENTITY, Vector3(x, 0, hz))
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
